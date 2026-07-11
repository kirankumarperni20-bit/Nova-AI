import unittest
import os
import shutil
from unittest.mock import patch, MagicMock
from nova.infrastructure.vision.screen_capture import ScreenCaptureManager

class TestVisionSubsystem(unittest.TestCase):
    def setUp(self):
        self.test_dir = "tests/unit/test_screenshots"
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
        self.manager = ScreenCaptureManager(screenshot_dir=self.test_dir)

    def tearDown(self):
        if os.path.exists(self.test_dir):
            try:
                shutil.rmtree(self.test_dir)
            except Exception:
                pass

    def test_directory_initialization(self):
        self.assertTrue(os.path.exists(self.test_dir))

    def test_mock_ocr_coordinates(self):
        coords_input = self.manager.find_text_coordinates("search bar input box")
        self.assertEqual(coords_input, (200, 150))
        
        coords_btn = self.manager.find_text_coordinates("submit button widget")
        self.assertEqual(coords_btn, (500, 300))

        coords_none = self.manager.find_text_coordinates("random text that isn't mapped")
        self.assertIsNone(coords_none)

    @patch("mss.mss")
    def test_screen_capture_operation(self, mock_mss):
        # Mock mss screen grabs
        mock_sct = MagicMock()
        mock_mss.return_value.__enter__.return_value = mock_sct
        
        mock_sct.monitors = [None, {"left": 0, "top": 0, "width": 1920, "height": 1080}]
        mock_screenshot = MagicMock()
        mock_screenshot.rgb = b"fake-rgb-bytes"
        mock_screenshot.size = (1920, 1080)
        mock_sct.grab.return_value = mock_screenshot

        # Mock mss png saving utility
        with patch("mss.tools.to_png") as mock_to_png:
            filepath = self.manager.capture_screen("test_img.png")
            
            # Verify file path is returned
            self.assertTrue(filepath.endswith("test_img.png"))
            self.assertTrue(mock_sct.grab.called)
            self.assertTrue(mock_to_png.called)

if __name__ == "__main__":
    unittest.main()
