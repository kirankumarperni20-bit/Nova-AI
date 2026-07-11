import unittest
import time
from typing import Dict, Any, List

from nova.brain.schemas import IntentResult
from nova.router.plugin_interface import INovaPlugin
from nova.router.registry import PluginRegistry
from nova.router.router import ActionRouter
from nova.router.exceptions import PluginNotFoundError
from nova.router.router_models import ActionResult

class MockBrowserPlugin(INovaPlugin):
    """
    Mock browser plugin to test standard routings.
    """
    @property
    def plugin_id(self) -> str:
        return "com.nova.browser"

    @property
    def supported_intents(self) -> List[str]:
        return ["open_website"]

    def execute(self, action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        url = parameters.get("url", "https://google.com")
        return {
            "success": True,
            "output": {"url": url, "browser": "chromium"},
            "error_message": None
        }


class MockSlowPlugin(INovaPlugin):
    """
    Slow mock plugin to test execution timeout limits.
    """
    @property
    def plugin_id(self) -> str:
        return "com.nova.slow"

    @property
    def supported_intents(self) -> List[str]:
        return ["slow_action"]

    def execute(self, action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        # Sleep to trigger timeout
        time.sleep(2.0)
        return {"success": True, "output": {}}


class MockCrashPlugin(INovaPlugin):
    """
    Plugin that throws exceptions to test crash protection layers.
    """
    @property
    def plugin_id(self) -> str:
        return "com.nova.crash"

    @property
    def supported_intents(self) -> List[str]:
        return ["crash_action"]

    def execute(self, action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        raise RuntimeError("Plugin database is locked.")


class TestDecoupledActionRouter(unittest.TestCase):
    def setUp(self):
        self.registry = PluginRegistry()
        # Enforce short timeout (0.5s) to keep unit tests fast
        self.router = ActionRouter(self.registry, default_timeout=0.5)

    def test_registry_registration_and_lookup(self):
        plugin = MockBrowserPlugin()
        self.registry.register(plugin)

        self.assertIn("com.nova.browser", self.registry.list_plugins())
        resolved = self.registry.resolve("open_website")
        self.assertEqual(resolved.plugin_id, "com.nova.browser")

        with self.assertRaises(PluginNotFoundError):
            self.registry.resolve("unmapped_intent")

    def test_dispatch_success_flow(self):
        plugin = MockBrowserPlugin()
        self.registry.register(plugin)

        intent_result = IntentResult(
            intent="open_website",
            parameters={"url": "https://youtube.com"}
        )
        
        result = self.router.dispatch(intent_result)
        
        self.assertTrue(result.success)
        self.assertEqual(result.output.get("url"), "https://youtube.com")
        self.assertIsNone(result.error_message)
        self.assertGreaterEqual(result.duration_ms, 0)

    def test_dispatch_unmapped_intent_error(self):
        intent_result = IntentResult(intent="unknown_intent", parameters={})
        result = self.router.dispatch(intent_result)

        # Must report failure with detail and NOT raise exceptions
        self.assertFalse(result.success)
        self.assertIn("No registered plugin handles intent", result.error_message)

    def test_dispatch_execution_timeout(self):
        slow_plugin = MockSlowPlugin()
        self.registry.register(slow_plugin)

        intent_result = IntentResult(intent="slow_action", parameters={})
        result = self.router.dispatch(intent_result)

        # Must intercept the slow execution, reporting timeout error
        self.assertFalse(result.success)
        self.assertIn("timeout", result.error_message.lower())

    def test_dispatch_execution_crash_safety(self):
        crash_plugin = MockCrashPlugin()
        self.registry.register(crash_plugin)

        intent_result = IntentResult(intent="crash_action", parameters={})
        result = self.router.dispatch(intent_result)

        # Must recover, returning a structured fail result
        self.assertFalse(result.success)
        self.assertIn("Plugin execution crash", result.error_message)
        self.assertIn("database is locked", result.error_message)

if __name__ == "__main__":
    unittest.main()
