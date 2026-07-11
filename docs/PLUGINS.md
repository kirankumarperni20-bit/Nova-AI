# Plugin System Architecture — NOVA

NOVA is designed under the philosophy that **everything is a plugin**. The core system should remain lightweight, stable, and unmodified when adding support for third-party tools (like Chrome, Spotify, or the Command Line).

---

## 📁 Plugin Folder Structure

Each plugin resides in its own subdirectory inside `src/nova/plugins/`. A plugin must contain a manifest file (`manifest.json`) and an entry point module containing a subclass of `BasePlugin`.

Example structure for a Chrome controller plugin:

```
src/nova/plugins/chrome/
├── manifest.json       # Plugin metadata and permissions
├── __init__.py
└── chrome_plugin.py    # Implementation class
```

---

## 📄 The Plugin Manifest (`manifest.json`)

The manifest file defines the plugin's metadata, its entry points, its description, and the list of permissions it requests from the NOVA operating layer.

```json
{
  "plugin_id": "com.nova.chrome",
  "display_name": "Google Chrome Controller",
  "version": "1.0.0",
  "author": "NOVA Team",
  "entry_point": "chrome_plugin.py",
  "class_name": "ChromePlugin",
  "description": "Enables browser automation, tab control, and page reading via Playwright.",
  "permissions": [
    "network_access",
    "browser_control",
    "file_read"
  ]
}
```

---

## 🧩 The Plugin Contract (`BasePlugin`)

All plugins must subclass `BasePlugin` which resides in the Domain layer (`src/nova/domain/plugin_interface.py`). This guarantees class consistency and enables simple mock interfaces for testing.

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, List

class BasePlugin(ABC):
    """
    Abstract Base Class for all NOVA plugins.
    Ensures consistent interface for dynamic discovery and execution.
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        self.config = config

    @property
    @abstractmethod
    def plugin_id(self) -> str:
        """Unique reverse-DNS string identifier for the plugin."""
        pass

    @property
    @abstractmethod
    def required_permissions(self) -> List[str]:
        """List of permissions requested by this plugin."""
        pass

    @abstractmethod
    async def initialize(self) -> bool:
        """Set up connections, load files, or verify dependencies."""
        pass

    @abstractmethod
    async def execute(self, action: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a specific action requested by the Action Router.
        
        Args:
            action: The name of the method/action to run.
            arguments: Key-value parameters for execution.
            
        Returns:
            Dict containing output result, success state, and optional message.
        """
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """Clean up handles, close processes, and release memory resources."""
        pass
```

---

## 🔍 Dynamic Plugin Discovery

NOVA loads plugins dynamically on startup using Python's standard library packages `importlib` and `pkgutil`.

1. The plugin manager scans `src/nova/plugins/` for folders containing `manifest.json`.
2. It parses the manifest and checks if the requested permissions are approved by the user.
3. It imports the module dynamically:
   ```python
   import importlib.util
   import os
   
   spec = importlib.util.spec_from_file_location(module_name, file_path)
   module = importlib.util.module_from_spec(spec)
   spec.loader.exec_module(module)
   ```
4. It instantiates the plugin class and registers it in the `ActionRouter`.

---

## 🛡️ Security & Sandboxing

Because python does not provide an isolated system-level sandbox, security is enforced in the **Action Router Gate**:

- **Permission Checking**: When the AI Planner recommends a step like `execute(chrome, open_url, url="example.com")`, the `ActionRouter` inspects the registered plugin capabilities.
- **Verification Prompts**: If a plugin attempts an action involving restricted namespaces (e.g. `system_command`, `file_delete`), the Action Router halts execution and pops up a confirmation overlay in the Presentation Layer, forcing the user to approve the specific action.
