# Subsystem Design Document — Dynamic Plugin Subsystem

---

## 1. Feature Overview

The **Dynamic Plugin Subsystem** provides the core extensibility framework for NOVA. It dynamically discovers, validates, and loads third-party integration modules (such as Explorer, Chrome, or VS Code controllers) from the filesystem without modifying the main application source. Each plugin runs inside a metadata validation wrapper that enforces permission requests at the Action Router gate.

---

## 2. Functional Requirements

- **FR-1**: Discover plugin packages inside the `src/nova/plugins/` directory automatically on startup.
- **FR-2**: Parse and validate `manifest.json` files for each plugin, ensuring required metadata attributes are present.
- **FR-3**: Dynamically load Python classes from plugin files using reflection (`importlib`).
- **FR-4**: Register loaded plugin instances in a thread-safe central registry (`PluginManager`).
- **FR-5**: Verify that plugins implement the `BasePlugin` abstract lifecycle contract.
- **FR-6**: Expose a catalog of plugin action schemas to the AI Planner so they can be injected into LLM tools system prompts.

---

## 3. Non-Functional Requirements

- **NFR-1 (Stability)**: Failure during initialization or execution of a single plugin must not crash the master process or affect other active plugins.
- **NFR-2 (Startup performance)**: Scanning and registering 10 plugins must complete in under $50\text{ms}$.
- **NFR-3 (Extensibility)**: Third-party developers can create plugins by creating a subdirectory with a `manifest.json` and a matching Python file inheriting from `BasePlugin`.

---

## 4. User Flow

```
     [NOVA starts up]
            │
            ▼
    [PluginManager scans folders]
            │
            ▼
   [Read manifest.json] ──► Fails validation? ──► [Yes] ──► Log Error & Skip
            │
            ▼
   [Import Module & Instantiates] (importlib)
            │
            ▼
   [Check BasePlugin protocol] ──► Fails checks? ──► [Yes] ──► Log Warning & Skip
            │
            ▼
  [Register in Plugin Registry] ◄──► Exports tool schemas to AI Planner
```

---

## 5. Architecture

The Plugin system belongs to the Core layer, depending on the abstract plugin interface defined in the Domain layer.

```
+-------------------------------------------------------------+
|                     Domain Layer (Interfaces)               |
|  - BasePlugin (Abstract contract interface)                 |
+------------------------------▲------------------------------+
                               │
+------------------------------┴------------------------------+
|                     Core Application Layer                  |
|  - PluginManager (Dynamic scanner, registry repository)     |
+------------------------------┬------------------------------+
                               │
+------------------------------▼------------------------------+
|                     Infrastructure Layer                    |
|  - importlib dynamic module loader                          |
|  - JSON manifest parser                                     |
+-------------------------------------------------------------+
```

---

## 6. Folder Structure

```
src/nova/plugins/
├── __init__.py
├── base.py            # BasePlugin base class implementation
└── explorer/          # Concrete Explorer plugin
    ├── __init__.py
    ├── manifest.json  # Metadata & Permission configurations
    └── explorer_plugin.py
```

---

## 7. Classes

### `PluginManager`
Scans directories, validates manifests, dynamically loads modules, and maintains the active plugin instances registry.

### `BasePlugin` (in `src/nova/plugins/base.py`)
Base class for all plugins, inheriting from `IPlugin` (Domain).

### `ExplorerPlugin`
The first concrete plugin. Implements search and listing operations on the local file system.

---

## 8. Interfaces

Exposed in the Domain layer (`src/nova/domain/plugin_interface.py`):

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, List

class IPlugin(ABC):
    @property
    @abstractmethod
    def plugin_id(self) -> str: pass

    @property
    @abstractmethod
    def required_permissions(self) -> List[str]: pass

    @abstractmethod
    def initialize(self) -> bool:
        """Run initial connections, file loads, or requirements validation."""
        pass

    @abstractmethod
    def execute(self, action: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute target action method.

        Returns:
            Dict containing {'success': bool, 'output': {...}, 'message': str}
        """
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """Release open file handles or system channels."""
        pass
```

---

## 9. Dependencies

- **importlib / pkgutil** (Python standard library modules for dynamic packaging).
- **json** (for manifest parsing).

---

## 10. Risks & Mitigations

### Risk A: Missing Plugin Dependencies
- *Description*: A plugin requires a package (e.g. `playwright`) that is not installed in the active virtual environment, leading to `ImportError` on load.
- *Mitigation*: The `PluginManager` wraps module imports in try-except blocks. If an import fails, the specific plugin is logged as `Failed to Load`, and the application startup loop continues uninterrupted.

---

## 11. Security Considerations

- Plugins declare requested permissions in their manifest. The `ActionRouter` inspects these lists before calling `.execute()`.
- Future plugin managers should prevent plugins from running operations outside of verified namespaces unless explicitly approved.

---

## 12. Performance Considerations

- Do not perform heavy I/O or network connections inside a plugin's constructor (`__init__`). All setups must be deferred to the `initialize()` method, which can be run asynchronously.

---

## 13. Logging Strategy

- Log discovery results, manifest schema violations, successful module imports, registration timestamps, and execution errors.

---

## 14. Error Handling Strategy

- Catch `ModuleNotFoundError`, `AttributeError`, `JSONDecodeError`, and plugin-specific exceptions. Mark the target plugin as inactive and inform the Planner.

---

## 15. Testing Strategy

- **Unit Tests**:
  - Test the `PluginManager` scanning a directory containing a dummy mock plugin.
  - Verify manifest validation checks for missing metadata properties (e.g. missing `entry_point`).
  - Test registration limits and correct lifecycle state transitions.

---

## 16. Future Improvements

- Implement a plugin verification signature checking pipeline to prevent executing unsigned, malicious third-party plugin packages.

---

## 17. Estimated Complexity

- **Rating**: **Medium**
- **Justification**: Dynamic loading requires careful path injection (`sys.path`) to ensure module namespaces do not collide.

---

## 18. API Design

```python
class PluginManager:
    def __init__(self, plugins_directory: str) -> None: ...
    def scan_and_load_plugins(self) -> None: ...
    def get_plugin(self, plugin_id: str) -> Optional[IPlugin]: ...
    def get_plugin_schemas(self) -> List[Dict[str, Any]]: ...
```

---

## 19. Configuration Requirements

Plugin manifest configuration template (`manifest.json`):
```json
{
  "plugin_id": "com.nova.explorer",
  "display_name": "Windows File Explorer",
  "version": "1.0.0",
  "entry_point": "explorer_plugin.py",
  "class_name": "ExplorerPlugin",
  "permissions": ["FILESYSTEM_READ", "FILESYSTEM_WRITE"],
  "actions": [
    {
      "name": "search_files",
      "description": "Search local files matching patterns."
    }
  ]
}
```

---

## 20. Acceptance Criteria

- **AC-1**: Adding a valid plugin folder with manifest registers the plugin dynamically.
- **AC-2**: A plugin failing to import due to missing packages is bypassed cleanly without blocking startup.
- **AC-3**: Plugins can only execute actions declared in their manifests.
- **AC-4**: Releasing system resources triggers `shutdown()` successfully on exit.
