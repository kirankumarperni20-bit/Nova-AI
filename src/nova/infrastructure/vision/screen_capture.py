import os
from typing import Tuple, Optional
from loguru import logger

class ScreenCaptureManager:
    """
    Manages fast Windows desktop screen captures using MSS.
    Locates spatial text region boundaries.
    """

    def __init__(self, screenshot_dir: Optional[str] = None) -> None:
        self.screenshot_dir = screenshot_dir or os.path.join("data", "screenshots")
        self._ensure_directory_exists()

    def _ensure_directory_exists(self) -> None:
        if not os.path.exists(self.screenshot_dir):
            try:
                os.makedirs(self.screenshot_dir)
                logger.info(f"Created screenshot directory: {self.screenshot_dir}")
            except Exception as e:
                logger.error(f"Failed to create screenshot directory: {e}")

    def capture_screen(self, filename: str = "active_screen.png") -> str:
        """
        Capture primary display frame buffer and write to disk.

        Args:
            filename: Target file name.

        Returns:
            Absolute filepath string of the written image.
        """
        logger.info("Triggering screen capture session...")
        target_path = os.path.join(self.screenshot_dir, filename)

        try:
            import mss
            
            with mss.mss() as sct:
                # Capture the primary display monitor (monitor 1)
                monitor = sct.monitors[1]
                screenshot = sct.grab(monitor)
                
                # Write to disk file
                mss.tools.to_png(screenshot.rgb, screenshot.size, output=target_path)
                
            logger.info(f"Screenshot successfully written: {target_path}")
            return os.path.abspath(target_path)
        except ImportError as e:
            logger.error(f"MSS library is not installed: {e}")
            raise RuntimeError("MSS package missing: run 'pip install mss'") from e
        except Exception as e:
            logger.error(f"Failed to capture screen: {e}")
            raise

    def find_text_coordinates(self, target_text: str) -> Optional[Tuple[int, int]]:
        """
        Mock OCR coordinates locator. Locates text and maps screen position offsets.
        """
        logger.info(f"Searching screen visual bounds for text target: '{target_text}'")
        
        # In mock/development mode, return deterministic coordinates for testing
        target_lower = target_text.lower()
        if "button" in target_lower or "submit" in target_lower:
            return (500, 300)
        elif "input" in target_lower or "search" in target_lower:
            return (200, 150)
            
        return None
from typing import Optional
