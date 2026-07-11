import unittest
import os
import shutil
from unittest.mock import patch
from nova.core.config.manager import ConfigManager
from nova.core.config.encryptor import DPAPICryptor

class TestConfigSystem(unittest.TestCase):
    def setUp(self):
        self.test_config_path = "tests/unit/temp_config.yaml"
        # Reset Singleton instance before each test
        ConfigManager._instance = None
        self.config = ConfigManager(config_path=self.test_config_path)

    def tearDown(self):
        # Cleanup temporary test files
        if os.path.exists(self.test_config_path):
            try:
                os.remove(self.test_config_path)
            except Exception:
                pass
        # Clear mock environment variables
        if "NOVA__AI__MODEL" in os.environ:
            del os.environ["NOVA__AI__MODEL"]
        if "NOVA__VOICE__STT_ENABLED" in os.environ:
            del os.environ["NOVA__VOICE__STT_ENABLED"]

    def test_default_config_load(self):
        self.config.load()
        # Verify baseline defaults matchdefaults.yaml values
        self.assertEqual(self.config.get("app.theme"), "dark")
        self.assertEqual(self.config.get("database.db_path"), "data/nova.sqlite")
        self.assertEqual(self.config.get("ai.provider"), "gemini")

    def test_user_yaml_override(self):
        # Pre-create a user config file with overrides
        with open(self.test_config_path, "w") as f:
            f.write("app:\n  theme: 'light'\nai:\n  provider: 'ollama'\n")
        
        self.config.load()
        self.assertEqual(self.config.get("app.theme"), "light")
        self.assertEqual(self.config.get("ai.provider"), "ollama")
        # Ensure non-overridden database settings stay as defaults
        self.assertEqual(self.config.get("database.db_path"), "data/nova.sqlite")

    def test_env_variable_overrides(self):
        os.environ["NOVA__AI__MODEL"] = "gemini-ultra"
        os.environ["NOVA__VOICE__STT_ENABLED"] = "false"
        
        self.config.load()
        self.assertEqual(self.config.get("ai.model"), "gemini-ultra")
        self.assertFalse(self.config.get("voice.stt_enabled"))

    def test_config_set_and_sync(self):
        self.config.load()
        self.config.set("app.theme", "blue")
        self.assertEqual(self.config.get("app.theme"), "blue")
        
        # Verify change was synced to disk file
        self.assertTrue(os.path.exists(self.test_config_path))
        with open(self.test_config_path, "r") as f:
            import yaml
            data = yaml.safe_load(f)
            self.assertEqual(data["app"]["theme"], "blue")

    def test_dpapi_secret_management(self):
        self.config.load()
        secret_key = "gemini_key"
        raw_secret = "test-api-token-123"
        
        self.config.set_secret(secret_key, raw_secret)
        
        # Verify secret cache returns plaintext
        self.assertEqual(self.config.get_secret(secret_key), raw_secret)
        
        # Verify secret is stored encrypted in yaml file
        with open(self.test_config_path, "r") as f:
            import yaml
            data = yaml.safe_load(f)
            encrypted_val = data["secrets"][secret_key]
            self.assertNotEqual(encrypted_val, raw_secret)
            
            # Verify decrypt matches raw value
            decrypted = DPAPICryptor.decrypt(encrypted_val)
            self.assertEqual(decrypted, raw_secret)

if __name__ == "__main__":
    unittest.main()
