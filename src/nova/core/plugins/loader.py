import os
import sys
import json
import importlib.util
from typing import Dict, Any, List, Optional
from loguru import logger

from nova.domain.plugin_interface import IPlugin

class PluginManager:
    """
    Scans folders, validates schemas, dynamically loads and initializes plugins,
    and maintains the runtime active plugin registry.
    """

    def __init__(self, plugins_dir: Optional[str] = None) -> None:
        self.plugins_dir = plugins_dir or os.path.join("src", "nova", "plugins")
        self.plugins: Dict[str, IPlugin] = {}

    def scan_and_load_plugins(self) -> None:
        """
        Scan the plugins directory for folders containing manifest.json and load them.
        """
        logger.info(f"Scanning plugins directory: {self.plugins_dir}")
        if not os.path.exists(self.plugins_dir):
            logger.warning(f"Plugin directory does not exist: {self.plugins_dir}")
            return

        # List subdirectories
        for item in os.listdir(self.plugins_dir):
            item_path = os.path.join(self.plugins_dir, item)
            if os.path.isdir(item_path):
                # Avoid loading internal cache/mocks folders
                if item.startswith("__") or item == "mocks":
                    continue
                
                manifest_path = os.path.join(item_path, "manifest.json")
                if os.path.exists(manifest_path):
                    self._load_plugin_folder(item_path, manifest_path)

    def _load_plugin_folder(self, folder_path: str, manifest_path: str) -> None:
        """
        Parse manifest, validate attributes, import module, and instantiate plugin class.
        """
        # 1. Parse Manifest
        try:
            with open(manifest_path, "r") as f:
                manifest: Dict[str, Any] = json.load(f)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON manifest at {manifest_path}: {e}")
            return
        except Exception as e:
            logger.error(f"Failed to read manifest file {manifest_path}: {e}")
            return

        # 2. Validate manifest metadata
        plugin_id = manifest.get("plugin_id")
        entry_point = manifest.get("entry_point")
        class_name = manifest.get("class_name")

        if not plugin_id or not entry_point or not class_name:
            logger.error(f"Manifest at {manifest_path} is missing required fields (plugin_id, entry_point, class_name).")
            return

        module_file = os.path.join(folder_path, entry_point)
        if not os.path.exists(module_file):
            logger.error(f"Plugin entry file not found: {module_file}")
            return

        logger.info(f"Loading plugin '{plugin_id}' ({class_name}) from {module_file}...")

        # 3. Dynamic Import
        try:
            # Temporary append folder to path to enable local relative imports
            sys.path.insert(0, folder_path)
            
            spec = importlib.util.spec_from_file_location(class_name, module_file)
            if spec is None or spec.loader is None:
                raise ImportError(f"Failed to build spec from {module_file}")

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Retrieve class object
            plugin_class = getattr(module, class_name)
            
            # 4. Instantiate and initialize
            plugin_instance = plugin_class(manifest=manifest, config={})
            
            # Confirm class implements target IPlugin interface protocol
            if not isinstance(plugin_instance, IPlugin):
                raise TypeError(f"Class '{class_name}' does not implement the IPlugin contract interface.")

            if plugin_instance.initialize():
                self.plugins[plugin_id] = plugin_instance
                logger.info(f"Plugin '{plugin_id}' successfully registered and online.")
            else:
                logger.warning(f"Plugin '{plugin_id}' initialization returned False. Skipping registration.")

        except Exception as e:
            logger.error(f"Failed to dynamic import plugin package from {folder_path}: {e}")
        finally:
            # Cleanup sys.path to prevent namespace contamination
            if folder_path in sys.path:
                sys.path.remove(folder_path)

    def get_plugin(self, plugin_id: str) -> Optional[IPlugin]:
        """
        Fetch a loaded plugin instance by ID.
        """
        return self.plugins.get(plugin_id)

    def get_plugin_schemas(self) -> List[Dict[str, Any]]:
        """
        Return action capability listings for LLM prompt injections.
        """
        schemas: List[Dict[str, Any]] = []
        for plugin_id, plugin in self.plugins.items():
            # Check if plugin has manifest dictionary
            if hasattr(plugin, "_manifest"):
                manifest = getattr(plugin, "_manifest")
                schemas.append({
                    "plugin_id": plugin_id,
                    "display_name": manifest.get("display_name", plugin_id),
                    "description": manifest.get("description", ""),
                    "actions": manifest.get("actions", []),
                    "permissions": plugin.required_permissions
                })
        return schemas

    def shutdown_all(self) -> None:
        """
        Trigger cleanup on all active plugins.
        """
        logger.info("Deactivating all registered plugins...")
        for plugin_id, plugin in list(self.plugins.items()):
            try:
                plugin.shutdown()
            except Exception as e:
                logger.error(f"Error during shutdown of plugin '{plugin_id}': {e}")
        self.plugins.clear()
