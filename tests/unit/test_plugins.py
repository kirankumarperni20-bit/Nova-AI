import unittest
import os
import shutil
import json
from nova.core.plugins.loader import PluginManager
from nova.plugins.explorer.explorer_plugin import ExplorerPlugin

class TestPluginSystem(unittest.TestCase):
    def setUp(self):
        self.plugins_root = "tests/unit/mock_plugins"
        # Reset mock plugins folder
        if os.path.exists(self.plugins_root):
            shutil.rmtree(self.plugins_root)
        os.makedirs(self.plugins_root)

        # Create a valid test plugin mock structure
        self.valid_plugin_dir = os.path.join(self.plugins_root, "valid_mock")
        os.makedirs(self.valid_plugin_dir)
        
        self.valid_manifest = {
            "plugin_id": "com.nova.test.valid",
            "display_name": "Valid Test Plugin",
            "version": "1.0.0",
            "entry_point": "valid_entry.py",
            "class_name": "ValidPlugin",
            "permissions": ["TEST_ACCESS"],
            "actions": [{"name": "mock_run", "description": "Mock action"}]
        }
        
        with open(os.path.join(self.valid_plugin_dir, "manifest.json"), "w") as f:
            json.dump(self.valid_manifest, f)

        # Write concrete class implementation for the valid mock plugin
        valid_code = """
from nova.plugins.base import BasePlugin
class ValidPlugin(BasePlugin):
    def initialize(self) -> bool:
        return True
    def execute(self, action: str, arguments: dict) -> dict:
        return {"success": True, "output": {"data": "test_ok"}}
"""
        with open(os.path.join(self.valid_plugin_dir, "valid_entry.py"), "w") as f:
            f.write(valid_code)

    def tearDown(self):
        # Cleanup mock plugins folder
        if os.path.exists(self.plugins_root):
            try:
                shutil.rmtree(self.plugins_root)
            except Exception:
                pass

    def test_dynamic_plugin_loader_success(self):
        # Point PluginManager to mock root directory
        pm = PluginManager(plugins_dir=self.plugins_root)
        pm.scan_and_load_plugins()

        # Verify discovery and registration
        self.assertIn("com.nova.test.valid", pm.plugins)
        plugin = pm.get_plugin("com.nova.test.valid")
        self.assertIsNotNone(plugin)
        self.assertEqual(plugin.display_name, "Valid Test Plugin")
        
        # Test direct execution of registered plugin
        res = plugin.execute("mock_run", {})
        self.assertTrue(res["success"])
        self.assertEqual(res["output"]["data"], "test_ok")

        pm.shutdown_all()
        self.assertEqual(len(pm.plugins), 0)

    def test_dynamic_plugin_loader_corrupt_manifest(self):
        # Create an invalid plugin with bad manifest format
        corrupt_plugin_dir = os.path.join(self.plugins_root, "corrupt_mock")
        os.makedirs(corrupt_plugin_dir)
        with open(os.path.join(corrupt_plugin_dir, "manifest.json"), "w") as f:
            f.write("invalid json format string {")

        pm = PluginManager(plugins_dir=self.plugins_root)
        
        # Ingestion must recover gracefully and complete without raising json errors
        try:
            pm.scan_and_load_plugins()
        except Exception as e:
            self.fail(f"PluginManager.scan_and_load_plugins crashed on corrupt manifest: {e}")

        # Verify only the valid mock registered
        self.assertEqual(len(pm.plugins), 1)
        self.assertIn("com.nova.test.valid", pm.plugins)

    def test_explorer_plugin_concrete_execution(self):
        manifest_data = {
            "plugin_id": "com.nova.explorer",
            "display_name": "Explorer Plugin",
            "permissions": ["FILESYSTEM_READ"]
        }
        explorer = ExplorerPlugin(manifest=manifest_data, config={})
        self.assertTrue(explorer.initialize())

        # Test listing directory items
        res_list = explorer.execute("list_dir", {"directory": "tests"})
        self.assertTrue(res_list["success"])
        self.assertIn("unit", res_list["output"]["items"])

        # Test listing non-existent directory (should return success=False and message)
        res_fail = explorer.execute("list_dir", {"directory": "non_existent_folder_abc"})
        self.assertFalse(res_fail["success"])
        self.assertIn("does not exist", res_fail["message"])

        # Test searching files recursively
        res_search = explorer.execute("search_files", {"directory": "tests/unit", "pattern": "test_plugins.py"})
        self.assertTrue(res_search["success"])
        # File must be located and mapped to outputs list
        files = res_search["output"]["files"]
        self.assertTrue(any("test_plugins.py" in f for f in files))
        
        explorer.shutdown()

if __name__ == "__main__":
    unittest.main()
