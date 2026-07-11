import unittest
import os
import shutil
import re
from loguru import logger

from nova.core.logging.manager import LogManager
from nova.core.logging.filters import LogScrubber
from nova.core.config.manager import ConfigManager

class TestLoggingSystem(unittest.TestCase):
    def setUp(self):
        self.test_log_dir = "tests/unit/test_logs"
        # Reset log folder
        if os.path.exists(self.test_log_dir):
            shutil.rmtree(self.test_log_dir)

    def tearDown(self):
        # Shutdown logger handlers to unlock file handles
        logger.remove()
        # Cleanup log folder
        if os.path.exists(self.test_log_dir):
            try:
                shutil.rmtree(self.test_log_dir)
            except Exception:
                pass

    def test_logger_setup_and_write(self):
        # Setup logging inside test directory
        LogManager.setup_logging(
            log_dir=self.test_log_dir,
            level="DEBUG",
            enable_console=False
        )
        
        test_message = "NOVA Integration Logger Test Message"
        logger.info(test_message)

        # Force flush log files
        logger.remove()

        log_file = os.path.join(self.test_log_dir, "nova.log")
        self.assertTrue(os.path.exists(log_file))

        with open(log_file, "r") as f:
            content = f.read()
            self.assertIn(test_message, content)
            self.assertIn("INFO", content)

    def test_log_scrubber_redaction(self):
        scrubber = LogScrubber()

        # Test static regex rules
        self.assertEqual(
            scrubber.scrub("Connecting with api-key: AIzaSyD-12345"),
            "Connecting with api-key: [REDACTED]"
        )
        self.assertEqual(
            scrubber.scrub("Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"),
            "Bearer [REDACTED]"
        )
        self.assertEqual(
            scrubber.scrub("setting password='mysecretpassword' in configurations"),
            "setting password='[REDACTED]' in configurations"
        )

    def test_dynamic_scrubbing_from_config(self):
        # Mock ConfigManager secret cache values
        ConfigManager._instance = None
        config = ConfigManager(config_path="tests/unit/mock_secret_config.yaml")
        
        # Populate config secret cache
        config._secrets["mock_token"] = "super-secret-gemini-token-xyz"
        
        scrubber = LogScrubber()
        raw_msg = "Attempting execution with token super-secret-gemini-token-xyz on endpoint."
        
        scrubbed = scrubber.scrub(raw_msg)
        self.assertNotIn("super-secret-gemini-token-xyz", scrubbed)
        self.assertIn("[REDACTED]", scrubbed)

if __name__ == "__main__":
    unittest.main()
