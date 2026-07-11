import unittest
from unittest.mock import MagicMock

from nova.brain.schemas import IntentResult
from nova.core.router.intent_action_router import IntentActionRouter, IntentHandler

from typing import Any

class DummyHandler(IntentHandler):
    """
    Simple handler returning a custom string.
    """
    def execute(self, parameters: dict, context: Any) -> str:
        return f"Handled successfully. Parameters: {parameters}"


class TestIntentActionRouter(unittest.TestCase):
    def setUp(self):
        self.router = IntentActionRouter()
        self.context = MagicMock()

    def test_handler_registration_and_routing(self):
        handler = DummyHandler()
        self.router.register("test_intent", handler)

        # Route valid intent
        result = IntentResult(intent="test_intent", parameters={"key": "val"})
        response = self.router.route(result, context=self.context)
        
        self.assertEqual(response, "Handled successfully. Parameters: {'key': 'val'}")

    def test_unregistered_intent_routing_error(self):
        result = IntentResult(intent="unknown_intent", parameters={})
        response = self.router.route(result, context=self.context)
        
        # Router must catch missing handlers and return error description instead of crashing
        self.assertIn("Unsupported intent", response)

    def test_handler_exception_handling(self):
        # Create a handler that crashes during execution
        crash_handler = MagicMock()
        crash_handler.execute.side_effect = RuntimeError("Something went wrong")
        
        self.router.register("crash_intent", crash_handler)
        result = IntentResult(intent="crash_intent", parameters={})
        response = self.router.route(result, context=self.context)
        
        # Verify router catches runtime errors from handlers and formats feedback gracefully
        self.assertIn("Failed to execute intent", response)
        self.assertIn("Something went wrong", response)

if __name__ == "__main__":
    unittest.main()
