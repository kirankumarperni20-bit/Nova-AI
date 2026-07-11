import os
import sys
import yaml
from typing import Any, Dict, Optional
from pydantic import ValidationError

from nova.domain.interfaces import ISpeechEngine # Just for reference or future extensions
from nova.core.config.models import Settings
from nova.core.config.encryptor import DPAPICryptor

class ConfigManager:
    """
    Configuration Manager coordinating layered config structures:
    Defaults -> Workspace Config -> Environment Overrides -> Pydantic Validation.
    Includes DPAPI-based secret management.
    """
    _instance: Optional["ConfigManager"] = None

    def __new__(cls, *args: Any, **kwargs: Any) -> "ConfigManager":
        # Enforce Singleton pattern
        if not cls._instance:
            cls._instance = super(ConfigManager, cls).__new__(cls)
        return cls._instance

    def __init__(self, default_path: Optional[str] = None, config_path: Optional[str] = None) -> None:
        # Prevent re-initialization if already loaded
        if hasattr(self, "_initialized") and self._initialized:
            return

        # Setup baseline paths
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.default_path = default_path or os.path.join(base_dir, "defaults.yaml")
        self.config_path = config_path or "config.yaml"
        self._settings: Optional[Settings] = None
        self._secrets: Dict[str, str] = {}
        self._initialized = True

    def load(self) -> None:
        """
        Load configuration layers, merge settings, and validate schemas.
        """
        # Layer 1: Baseline Defaults
        merged: Dict[str, Any] = {}
        if os.path.exists(self.default_path):
            try:
                with open(self.default_path, "r") as f:
                    merged = yaml.safe_load(f) or {}
            except Exception as e:
                print(f"[Config Error] Failed to read default YAML: {e}", file=sys.stderr)

        # Layer 2: Workspace User Overrides
        user_overrides: Dict[str, Any] = {}
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r") as f:
                    user_overrides = yaml.safe_load(f) or {}
            except Exception as e:
                print(f"[Config Warning] Failed to read config overrides ({e}). Using default settings.", file=sys.stderr)
                # Create backup and clear corrupt file
                try:
                    os.rename(self.config_path, f"{self.config_path}.corrupt")
                except Exception:
                    pass

        self._merge_dicts(merged, user_overrides)

        # Layer 3: Environment Overrides (prefix: NOVA__)
        env_overrides = self._parse_env_overrides()
        self._merge_dicts(merged, env_overrides)

        # Layer 4: Schema Validation via Pydantic
        try:
            self._settings = Settings(**merged)
        except ValidationError as e:
            print(f"[Config Fatal] Configuration validation failed:\n{e}", file=sys.stderr)
            # Re-raise to prevent startup with corrupted state
            raise

        # Decrypt secrets and populate secrets cache
        self._load_secrets()

    def get(self, path: str, default: Any = None) -> Any:
        """
        Query settings via dot notation paths (e.g. 'ai.model').
        """
        if not self._settings:
            self.load()

        parts = path.split(".")
        current: Any = self._settings

        for part in parts:
            if hasattr(current, part):
                current = getattr(current, part)
            elif isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return default

        return current

    def is_loaded(self) -> bool:
        """
        Check if configuration settings have been loaded and validated.
        """
        return self._settings is not None

    def set(self, path: str, value: Any) -> None:
        """
        Modify a setting in-memory and write changes to config.yaml.
        """
        if not self._settings:
            self.load()

        # Update in-memory state
        parts = path.split(".")
        target_attr = parts[-1]
        parent_path = ".".join(parts[:-1])

        # Traverse to target parent
        parent = self._settings
        if parent_path:
            for part in parent_path.split("."):
                if hasattr(parent, part):
                    parent = getattr(parent, part)

        if hasattr(parent, target_attr):
            setattr(parent, target_attr, value)
        else:
            raise KeyError(f"Setting key '{path}' not found.")

        # Sync changes to user config file
        self._save_to_disk()

    def set_secret(self, key: str, value: str) -> None:
        """
        Encrypt a secret string and save to the secrets dictionary.
        """
        encrypted_val = DPAPICryptor.encrypt(value)
        self._secrets[key] = value

        # Read active user config, merge encrypted secret, and write
        user_config = {}
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r") as f:
                    user_config = yaml.safe_load(f) or {}
            except Exception:
                pass

        if "secrets" not in user_config:
            user_config["secrets"] = {}

        user_config["secrets"][key] = encrypted_val

        with open(self.config_path, "w") as f:
            yaml.safe_dump(user_config, f, default_flow_style=False)

    def get_secret(self, key: str) -> str:
        """
        Retrieve and decrypt a credential from memory cache.
        """
        return self._secrets.get(key, "")

    def _merge_dicts(self, target: Dict[str, Any], source: Dict[str, Any]) -> None:
        """Recursively merge source dictionary into target dictionary."""
        for k, v in source.items():
            if k in target and isinstance(target[k], dict) and isinstance(v, dict):
                self._merge_dicts(target[k], v)
            else:
                target[k] = v

    def _parse_env_overrides(self) -> Dict[str, Any]:
        """Scan OS environment variables for keys starting with 'NOVA__'."""
        overrides: Dict[str, Any] = {}
        for key, val in os.environ.items():
            if key.startswith("NOVA__"):
                parts = key.split("__")[1:]
                # Traverse structure and assign
                current = overrides
                for i, part in enumerate(parts):
                    part_lower = part.lower()
                    if i == len(parts) - 1:
                        current[part_lower] = self._cast_env_val(val)
                    else:
                        if part_lower not in current:
                            current[part_lower] = {}
                        current = current[part_lower]
        return overrides

    def _cast_env_val(self, val: str) -> Any:
        """Convert string environment variables to matching types."""
        if val.lower() == "true":
            return True
        if val.lower() == "false":
            return False
        try:
            if "." in val:
                return float(val)
            return int(val)
        except ValueError:
            return val

    def _load_secrets(self) -> None:
        """Scan config file for encrypted secrets and load them in-memory."""
        if not os.path.exists(self.config_path):
            return

        try:
            with open(self.config_path, "r") as f:
                config_data = yaml.safe_load(f) or {}
                secrets_dict = config_data.get("secrets", {})
                for key, encrypted_val in secrets_dict.items():
                    self._secrets[key] = DPAPICryptor.decrypt(encrypted_val)
        except Exception as e:
            print(f"[Config Warning] Failed to load secrets: {e}", file=sys.stderr)

    def _save_to_disk(self) -> None:
        """Write current Pydantic settings to user config.yaml, preserving secrets."""
        if not self._settings:
            return

        # Export settings schema to dictionary
        settings_dict = self._settings.model_dump(exclude_none=True)

        # Merge existing encrypted secrets block to keep them intact
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r") as f:
                    current_file_data = yaml.safe_load(f) or {}
                    if "secrets" in current_file_data:
                        settings_dict["secrets"] = current_file_data["secrets"]
            except Exception:
                pass

        try:
            # Create data folder if missing
            data_dir = os.path.dirname(self.config_path)
            if data_dir and not os.path.exists(data_dir):
                os.makedirs(data_dir)

            with open(self.config_path, "w") as f:
                yaml.safe_dump(settings_dict, f, default_flow_style=False)
        except Exception as e:
            print(f"[Config Error] Failed to flush settings to disk: {e}", file=sys.stderr)
