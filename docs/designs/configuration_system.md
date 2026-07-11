# Subsystem Design Document — Configuration Management Module

---

## 1. Feature Overview

The **Configuration Management Module** (`ConfigManager`) provides a centralized, validated, and layered settings broker for all subsystems of NOVA. It reads default baselines, merges user-specific overrides, processes environment overrides, validates values at startup via Pydantic schemas, and secures credentials (like API keys) locally on disk using Windows Data Protection API (DPAPI).

---

## 2. Functional Requirements

- **FR-1**: Load baseline configuration values from a read-only `defaults.yaml` asset.
- **FR-2**: Read and merge user-specific modifications from a local `config.yaml` file.
- **FR-3**: Override loaded parameters using environment variables prefixed with `NOVA__` (e.g., `NOVA__AI__API_KEY` maps to `settings.ai.api_key`).
- **FR-4**: Perform strict type-safety, presence, and format validations on startup.
- **FR-5**: Automatically encrypt configuration keys marked as "sensitive" before saving to disk.
- **FR-6**: Decrypt sensitive fields transparently on-demand in-memory when accessed by authorized modules.
- **FR-7**: Rebuild a default user configuration file automatically if the existing `config.yaml` is corrupt or missing.

---

## 3. Non-Functional Requirements

- **NFR-1 (Startup Performance)**: Loading, parsing, merging, and validating configuration schemas must complete in under $15\text{ms}$.
- **NFR-2 (Local Security)**: No raw API keys or tokens may be stored in plain text inside config files.
- **NFR-3 (Memory Safety)**: Cached configurations in memory must not expose credentials to standard serialization dump utilities (e.g. preventing standard logs or JSON converters from writing decrypted keys).
- **NFR-4 (Robustness)**: Subsystem execution must survive missing configuration values by falling back to safe default parameters.

---

## 4. User Flow

```
[User Interface Settings Page]
             │
             ▼ (Inputs new API Key)
[API Router / GUI Controller]
             │
             ▼ (Calls config_manager.set_secret("gemini_key", raw_key))
[ConfigManager] ──► Encrypts via DPAPI ──► Saves encrypted string to config.yaml
             │
             ▼ (Subsystem requests key)
[ConfigManager] ──► Reads config.yaml ──► Decrypts in-memory ──► Returns raw key to Brain
```

---

## 5. Architecture

The Configuration subsystem belongs to the Core Application layer. All other application modules depend on `IConfigManager` (declared in the Domain layer) to extract settings, decoupling configuration storage formats (YAML, JSON, SQLite) from business logic.

```
+-------------------------------------------------------------+
|                     Domain Layer (Interfaces)               |
|  - IConfigManager                                           |
+------------------------------▲------------------------------+
                               │
+------------------------------┴------------------------------+
|                     Core Application Layer                  |
|  - ConfigManager (Singleton)                                |
|  - Pydantic Settings models (Validation)                    |
+------------------------------┬------------------------------+
                               │
+------------------------------▼------------------------------+
|                     Infrastructure Layer                    |
|  - DPAPICryptor (Calls win32crypt)                          |
|  - YAML File Reader                                         |
+-------------------------------------------------------------+
```

---

## 6. Folder Structure

```
src/nova/core/config/
├── __init__.py
├── manager.py         # Singleton ConfigManager implementation
├── models.py          # Pydantic schemas (Settings, AISettings, etc.)
└── encryptor.py       # DPAPI encryption engine (Windows-only adapter)
```

---

## 7. Classes

### `ConfigManager`
Coordinates load operations, config merges, validation checks, and state caching. It is implemented as a thread-safe Singleton.

### `Settings` (Pydantic model)
The root settings model containing sub-models matching system domains:
- `VoiceSettings` (STT rate, TTS voices, mic source)
- `DatabaseSettings` (DB filename, pool sizes)
- `AISettings` (Active model name, temperature, model provider)
- `SecuritySettings` (Safe folder list, confirmation prompt levels)

### `DPAPICryptor`
Handles direct calls to Windows binary encryption.

---

## 8. Interfaces

```python
from abc import ABC, abstractmethod
from typing import Any, Dict

class IConfigManager(ABC):
    @abstractmethod
    def load(self) -> None:
        """Parse configuration sources and validate them against models."""
        pass

    @abstractmethod
    def get(self, path: str, default: Any = None) -> Any:
        """Query settings via dot notation paths (e.g. 'ai.model')."""
        pass

    @abstractmethod
    def set(self, path: str, value: Any) -> None:
        """Modify a parameter value in memory and trigger write-out."""
        pass

    @abstractmethod
    def set_secret(self, key: str, value: str) -> None:
        """Encrypt value using system credentials and write to disk."""
        pass

    @abstractmethod
    def get_secret(self, key: str) -> str:
        """Retrieve and decrypt stored credential in-memory."""
        pass
```

---

## 9. Dependencies

- **pydantic** (>=2.6.4): Validates structure types and attributes.
- **pyyaml** (>=6.0.1): Parses input files.
- **pywin32** (>=306): Provides `win32crypt` for DPAPI encryption interfaces.

---

## 10. Risks & Mitigations

### Risk A: Windows User Context Changes
- *Description*: DPAPI keys are encrypted using the active Windows user context. If a user runs the application as a standard user and later runs it as Administrator, DPAPI decryption calls will fail.
- *Mitigation*: Catch decryption exceptions. If decryption fails, log a warning, prompt the user that their credentials could not be decrypted, and prompt them to re-enter their API keys.

### Risk B: Invalid Config File Format
- *Description*: Users manual edits to `config.yaml` may introduce formatting errors, preventing startup.
- *Mitigation*: If parsing fails, rename `config.yaml` to `config.yaml.corrupt`, load default fallback configurations, and show a notification to the user.

---

## 11. Security Considerations

- Decrypted secrets must never be stored in the root `Settings` properties. They must only be decrypted on-demand via the `get_secret` interface and kept in temporary local variables.
- Pydantic's `SecretStr` configuration parameter must wrap all credentials to prevent automatic leakage in stack traces and standard print logs.

---

## 12. Performance Considerations

- **Caching**: The parsed configuration object is cached in memory. DPAPI operations are only called during startup or when credentials are explicitly modified.
- **File writes**: Changes are flushed to disk asynchronously to prevent blocking the UI thread during settings updates.

---

## 13. Logging Strategy

- **Log Events**:
  - `INFO`: Successful configuration load events, showing loaded file locations.
  - `WARNING`: Schema validation warnings, parsing failures, and fallback triggers.
  - `ERROR`: Decryption failures or IO read permissions blocks.
- **Sensitive Guard**: Ensure no logs dump the raw contents of `SecretStr` parameters.

---

## 14. Error Handling Strategy

- **Validation Errors**: Wrapped in a custom `NovaConfigValidationError` class detailing the exact field and expected type.
- **Formatting Errors**: YAML parsing errors are captured, reporting the line and character column where the error occurred.
- **Decryption Errors**: Logged, prompting standard user re-authentication or resetting the specific credential without crashing the application.

---

## 15. Testing Strategy

- **Unit Tests**:
  - Assert configuration layering overrides (Defaults $\rightarrow$ Custom YAML $\rightarrow$ Environment Variables).
  - Verify invalid value formats raise correct Pydantic validation errors.
- **Integration Tests**:
  - Mock `win32crypt` to run tests on non-Windows development platforms.
  - Verify configuration load, modify, and flush workflows.

---

## 16. Future Improvements

- **Encrypted Profile Backups**: Allow exporting configurations encrypted with a user passphrase to ease migration between computers.
- **Plugin Configuration Isolation**: Provide sandbox sub-configurations, ensuring plugins can only read settings within their namespaces.

---

## 17. Estimated Complexity

- **Rating**: **Low-Medium**
- **Justification**: Pydantic handles validation, and `pyyaml` handles file IO. The primary complexity lies in managing DPAPI cross-platform fallbacks for development.

---

## 18. API Design

```python
class ConfigManager(IConfigManager):
    def __init__(self, default_path: str, config_path: str) -> None:
        self.default_path = default_path
        self.config_path = config_path
        self._settings: Settings | None = None
        self._secret_cache: dict[str, str] = {}

    def load(self) -> None: ...
    def get(self, path: str, default: Any = None) -> Any: ...
    def set(self, path: str, value: Any) -> None: ...
    def set_secret(self, key: str, value: str) -> None: ...
    def get_secret(self, key: str) -> str: ...
```

---

## 19. Configuration Requirements

Baseline defaults file (`defaults.yaml`):
```yaml
app:
  theme: "dark"
  dev_mode: false
database:
  db_path: "data/nova.sqlite"
ai:
  provider: "gemini"
  model: "gemini-1.5-flash"
voice:
  wake_word: "hey_nova"
  stt_enabled: true
```

---

## 20. Acceptance Criteria

- **AC-1**: Given a custom override in `config.yaml`, loading configurations returns the override values instead of baseline defaults.
- **AC-2**: Given the environment variable `NOVA__AI__MODEL="gemini-pro"`, the returned configuration maps this parameter value.
- **AC-3**: Given an invalid database pool size string, loading raises validation errors.
- **AC-4**: Verification that secrets stored in `config.yaml` are saved as base64-encoded encrypted strings, not plain text.
