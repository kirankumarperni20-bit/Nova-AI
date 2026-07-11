import unittest
from unittest.mock import MagicMock, patch

from nova.core.config.manager import ConfigManager
from nova.brain.diagnostics import run_startup_diagnostics

class TestStartupDiagnostics(unittest.TestCase):
    def setUp(self):
        self.config = MagicMock(spec=ConfigManager)
        self.config.is_loaded.return_value = True

    def test_gemini_diagnostics_key_present(self):
        self.config.get.side_effect = lambda key, default=None: {
            "ai.provider": "gemini",
            "ai.model": "gemini-1.5-flash",
            "ai.gemini_api_key": "some-key"
        }.get(key, default)
        self.config.get_secret.return_value = "some-key"

        report = run_startup_diagnostics(self.config)
        self.assertTrue(report["config_loaded"])
        self.assertEqual(report["provider_selected"], "gemini")
        self.assertTrue(report["api_key_loaded"])
        self.assertEqual(len(report["errors"]), 0)

    def test_gemini_diagnostics_key_missing(self):
        self.config.get.side_effect = lambda key, default=None: {
            "ai.provider": "gemini",
            "ai.model": "gemini-1.5-flash",
            "ai.gemini_api_key": ""
        }.get(key, default)
        self.config.get_secret.return_value = ""

        with patch.dict("os.environ", {}, clear=True):
            report = run_startup_diagnostics(self.config)
            self.assertFalse(report["api_key_loaded"])
            self.assertGreater(len(report["errors"]), 0)
            self.assertIn("Gemini API key is completely missing", report["errors"][0])

    @patch("requests.get")
    def test_ollama_diagnostics_online(self, mock_get):
        self.config.get.side_effect = lambda key, default=None: {
            "ai.provider": "ollama",
            "ai.model": "llama3",
            "ai.ollama_host": "http://localhost:11434"
        }.get(key, default)

        # Mock online response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        report = run_startup_diagnostics(self.config)
        self.assertEqual(report["provider_selected"], "ollama")
        self.assertTrue(report["api_key_loaded"])
        self.assertEqual(len(report["errors"]), 0)

if __name__ == "__main__":
    unittest.main()
