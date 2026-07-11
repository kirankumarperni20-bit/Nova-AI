from typing import Dict, Any, Optional
from loguru import logger

from nova.plugins.base import BasePlugin

class BrowserPlugin(BasePlugin):
    """
    Browser Automation Plugin utilizing Playwright sync APIs.
    Dispatches web page requests and click sequences safely.
    """

    def __init__(self, manifest: Dict[str, Any], config: Dict[str, Any]) -> None:
        super().__init__(manifest, config)
        self._playwright_context = None
        self._browser = None
        self._page = None
        self._initialized = False

    def initialize(self) -> bool:
        logger.info("Initializing Browser web automation plugin...")
        return True

    def _ensure_browser_active(self) -> None:
        """Lazy load and launch browser instance on first usage."""
        if self._initialized:
            return

        try:
            from playwright.sync_api import sync_playwright
            
            # Start sync playwright context
            self._playwright_context = sync_playwright().start()
            
            # Read headless preference from configurations (default: True for background safety)
            headless_opt = self.config.get("headless", True)
            
            # Launch Chromium instance
            self._browser = self._playwright_context.chromium.launch(headless=headless_opt)
            self._page = self._browser.new_page()
            self._initialized = True
            logger.info("Playwright Chromium browser active.")
        except ImportError as e:
            logger.error(f"Playwright library is not installed: {e}")
            raise RuntimeError("Playwright package missing: run 'pip install playwright' and 'playwright install'") from e
        except Exception as e:
            logger.error(f"Failed to launch Playwright browser: {e}")
            raise RuntimeError(f"Browser launch failure: {e}") from e

    def execute(self, action: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Map actions to Playwright automation calls.
        """
        try:
            self._ensure_browser_active()
        except Exception as e:
            return {
                "success": False,
                "output": {},
                "message": f"Browser context failed to start: {e}"
            }

        action_lower = action.strip().lower()

        if action_lower == "navigate_url":
            return self._navigate_url(arguments)
        elif action_lower == "extract_text":
            return self._extract_text()
        elif action_lower == "click_element":
            return self._click_element(arguments)
        else:
            return {
                "success": False,
                "output": {},
                "message": f"Action '{action}' not recognized in Browser plugin."
            }

    def _navigate_url(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        url = arguments.get("url", "").strip()
        if not url:
            return {"success": False, "output": {}, "message": "Missing 'url' parameter."}

        try:
            logger.info(f"Browser navigating to: {url}")
            self._page.goto(url, timeout=15000)  # 15s timeout limit
            return {
                "success": True,
                "output": {"url": self._page.url, "title": self._page.title()},
                "message": f"Successfully loaded page: {self._page.title()}"
            }
        except Exception as e:
            logger.error(f"Browser navigation failed: {e}")
            return {
                "success": False,
                "output": {},
                "message": f"Failed to navigate to {url}: {e}"
            }

    def _extract_text(self) -> Dict[str, Any]:
        try:
            # Extract main visible body text
            text = self._page.locator("body").inner_text()
            logger.debug(f"Browser extracted {len(text)} characters of text.")
            return {
                "success": True,
                "output": {"text": text},
                "message": "Text extracted successfully."
            }
        except Exception as e:
            logger.error(f"Browser text extraction failed: {e}")
            return {
                "success": False,
                "output": {},
                "message": f"Failed to extract text: {e}"
            }

    def _click_element(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        selector = arguments.get("selector", "").strip()
        if not selector:
            return {"success": False, "output": {}, "message": "Missing 'selector' parameter."}

        try:
            logger.info(f"Browser clicking element matching selector: {selector}")
            self._page.click(selector, timeout=5000)  # 5s click wait limit
            return {
                "success": True,
                "output": {"clicked": selector},
                "message": f"Successfully clicked element '{selector}'."
            }
        except Exception as e:
            logger.error(f"Browser click failed: {e}")
            return {
                "success": False,
                "output": {},
                "message": f"Failed to click element '{selector}': {e}"
            }

    def shutdown(self) -> None:
        """
        Close page and browser context cleanly.
        """
        logger.info("Shutting down Browser automation plugin...")
        try:
            if self._page:
                self._page.close()
            if self._browser:
                self._browser.close()
            if self._playwright_context:
                self._playwright_context.stop()
        except Exception as e:
            logger.error(f"Error during Browser shutdown: {e}")
        finally:
            self._page = None
            self._browser = None
            self._playwright_context = None
            self._initialized = False
