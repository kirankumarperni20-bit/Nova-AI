import unittest
from nova.core.parser import IntentRouter

class TestIntentRouter(unittest.TestCase):
    def setUp(self):
        self.router = IntentRouter()

    def test_intent_router_hello(self):
        response = self.router.route("hello")
        self.assertEqual(response, "Hello! I am NOVA. How can I help you?")

    def test_intent_router_time(self):
        response = self.router.route("time")
        self.assertTrue(response.startswith("The current local time is"))
        self.assertTrue("AM" in response or "PM" in response)

    def test_intent_router_exit(self):
        response = self.router.route("exit")
        self.assertEqual(response, "Shutting down NOVA...")

    def test_intent_router_unknown(self):
        response = self.router.route("unknown_command")
        self.assertIn("I do not recognize the command 'unknown_command'", response)

    def test_intent_router_empty(self):
        response = self.router.route("")
        self.assertEqual(response, "")

if __name__ == "__main__":
    unittest.main()
