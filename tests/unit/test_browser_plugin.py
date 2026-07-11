import unittest
from unittest.mock import patch, MagicMock
from nova.plugins.browser.browser_plugin import BrowserPlugin

class TestBrowserPlugin(unittest.TestCase):
    def setUp(self):
        self.manifest = {
            "plugin_id": "com.nova.browser",
            "display_name": "Browser Plugin",
            "permissions": ["NETWORK_ACCESS"]
        }
        self.plugin = BrowserPlugin(self.manifest, config={"headless": True})

    def tearDown(self):
        self.plugin.shutdown()

    @patch("playwright.sync_api.sync_playwright")
    def test_browser_lazy_launch(self, mock_sync_playwright):
        # Configure playwright mock structure
        mock_playwright = MagicMock()
        mock_sync_playwright.return_value.start.return_value = mock_playwright
        
        mock_browser = MagicMock()
        mock_playwright.chromium.launch.return_value = mock_browser
        
        mock_page = MagicMock()
        mock_browser.new_page.return_value = mock_page
        
        # Trigger launch via execute check
        res = self.plugin.execute("navigate_url", {"url": "https://example.com"})
        
        self.assertTrue(res["success"])
        mock_playwright.chromium.launch.assert_called_once_with(headless=True)
        mock_page.goto.assert_called_with("https://example.com", timeout=15000)

    @patch("playwright.sync_api.sync_playwright")
    def test_extract_text_and_clicks(self, mock_sync_playwright):
        # Configure mock page return values
        mock_playwright = MagicMock()
        mock_sync_playwright.return_value.start.return_value = mock_playwright
        mock_browser = MagicMock()
        mock_playwright.chromium.launch.return_value = mock_browser
        mock_page = MagicMock()
        mock_browser.new_page.return_value = mock_page

        mock_page.locator.return_value.inner_text.return_value = "Page content parsed text."
        
        # Load browser
        self.plugin.execute("navigate_url", {"url": "https://example.com"})
        
        # Test text extraction
        res_text = self.plugin.execute("extract_text", {})
        self.assertTrue(res_text["success"])
        self.assertEqual(res_text["output"]["text"], "Page content parsed text.")

        # Test element clicking
        res_click = self.plugin.execute("click_element", {"selector": "button#login"})
        self.assertTrue(res_click["success"])
        mock_page.click.assert_called_with("button#login", timeout=5000)

    def test_browser_failure_fallback(self):
        # Force a failure (mocking ImportError for playwright)
        with patch("importlib.import_module", side_effect=ImportError("No module named 'playwright'")):
            res = self.plugin.execute("navigate_url", {"url": "https://example.com"})
            # Verification: should fail gracefully, returning success=False instead of crashing
            self.assertFalse(res["success"])
            self.assertIn("failed to start", res["message"])

if __name__ == "__main__":
    unittest.main()
