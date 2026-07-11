# Decoupled Action Router Framework — Developer & Architecture Guide

---

## 1. Architecture Diagram

The Action Router acts as the central OCP dispatcher. It decouples the AI brain (Intent classification) from the actual plugin execution engines.

```mermaid
graph TD
    UserQuery[User Input] --> IntentEngine[Intent Engine]
    IntentEngine --> IntentResult[IntentResult Pydantic Model]
    IntentResult --> ActionRouter[Action Router Dispatcher]
    ActionRouter --> PluginRegistry[Plugin Registry Lookup]
    PluginRegistry --> TargetPlugin[Resolved Plugin Instance]
    TargetPlugin --> Execute[plugin.execute]
    Execute --> ActionResult[ActionResult Pydantic Model]
```

---

## 2. Sequence Diagram

This sequence traces a web automation dispatch:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Application
    participant Engine as IntentEngine
    participant Router as ActionRouter
    participant Registry as PluginRegistry
    participant Plugin as BrowserPlugin

    User->>Application: "Open YouTube"
    Application->>Engine: analyze("Open YouTube")
    Engine->>Application: IntentResult(intent="open_website", parameters={"target": "youtube"})
    Application->>Router: dispatch(IntentResult)
    Router->>Registry: resolve("open_website")
    Registry-->>Router: BrowserPluginInstance
    Router->>Plugin: execute("open_website", {"target": "youtube"})
    Note over Plugin: Runs inside ThreadPoolExecutor<br/>Enforces timeout (e.g. 5.0s)
    Plugin-->>Router: {"success": true, "output": {"url": "https://www.youtube.com"}}
    Router-->>Application: ActionResult(success=true, output={...})
    Application-->>User: Feedback message printed/spoken
```

---

## 3. Plugin Guide

All plugins must subclass the abstract contract interface:

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, List

class INovaPlugin(ABC):
    @property
    @abstractmethod
    def plugin_id(self) -> str:
        """Unique reverse-DNS identifier string for the plugin."""
        pass

    @property
    @abstractmethod
    def supported_intents(self) -> List[str]:
        """List of intent names this plugin handles."""
        pass

    @abstractmethod
    def execute(self, action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute actions. Must return dict conforming to standard:
        {
            "success": bool,
            "output": Dict[str, Any],
            "error_message": Optional[str]
        }
        """
        pass
```

---

## 4. How to Add a New Plugin

Follow these simple steps to extend NOVA with a new integration (e.g. `SpotifyPlugin`):

### Step 1: Subclass `INovaPlugin`
Create your plugin file:

```python
# src/nova/plugins/spotify/spotify_plugin.py
from typing import Dict, Any, List
from nova.router.plugin_interface import INovaPlugin

class SpotifyPlugin(INovaPlugin):
    @property
    def plugin_id(self) -> str:
        return "com.nova.spotify"

    @property
    def supported_intents(self) -> List[str]:
        return ["play_music", "pause_music"]

    def execute(self, action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        track = parameters.get("track", "Unknown")
        if action == "play_music":
            # (Insert local API or automation controls here)
            return {"success": True, "output": {"playing": track}}
        return {"success": True, "output": {}}
```

### Step 2: Register it in the Registry
Initialize and register your new plugin during the bootstrap process:

```python
from nova.router.registry import PluginRegistry
from nova.plugins.spotify.spotify_plugin import SpotifyPlugin

# Instantiate registry
registry = PluginRegistry()

# Register your plugin
registry.register(SpotifyPlugin())
```

Once registered, the LLM prompt builder will automatically map inputs of topic `"play_music"` to this plugin without needing any modifications to the `ActionRouter` code!
