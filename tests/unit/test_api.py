import unittest
import json
from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from nova.presentation.api.server import app, PromptRequest
import nova.presentation.api.server as server_module

class TestAPIServer(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        
        # Create a mock core application context
        self.mock_core_app = MagicMock()
        self.mock_router = MagicMock()
        self.mock_core_app.router = self.mock_router
        
        # Inject mock core app into the API server module
        server_module._core_app = self.mock_core_app

    def test_api_status(self):
        response = self.client.get("/api/status")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "online")
        self.assertTrue(data["core_active"])

    def test_api_prompt_success(self):
        # Configure mock router response
        self.mock_router.route.return_value = "Mock result output text"

        # Submit prompt post
        response = self.client.post(
            "/api/prompt",
            json={"text": "hello"}
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertTrue(data["success"])
        self.assertEqual(data["response"], "Mock result output text")
        
        # Verify core router was called
        self.mock_router.route.assert_called_with("hello")

    def test_api_prompt_empty(self):
        response = self.client.post(
            "/api/prompt",
            json={"text": "  "}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("cannot be empty", response.json()["detail"])

    def test_websocket_connect(self):
        # Test WebSocket handshake routing
        with self.client.websocket_connect("/ws") as websocket:
            data = websocket.receive_json()
            self.assertEqual(data["topic"], "system.status")
            self.assertEqual(data["data"]["state"], "connected")

if __name__ == "__main__":
    unittest.main()
