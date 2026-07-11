from typing import Dict, Any, List
from nova.domain.plugin_interface import IPlugin

class BasePlugin(IPlugin):
    """
    Standard Base Class for all dynamic NOVA plugins.
    Implements standard property wrappers around manifest records.
    """

    def __init__(self, manifest: Dict[str, Any], config: Dict[str, Any]) -> None:
        self._manifest = manifest
        self.config = config

    @property
    def plugin_id(self) -> str:
        """Unique reverse-DNS identifier string for the plugin."""
        return self._manifest.get("plugin_id", "com.nova.unknown")

    @property
    def display_name(self) -> str:
        """Display name of the plugin."""
        return self._manifest.get("display_name", "Unknown Plugin")

    @property
    def required_permissions(self) -> List[str]:
        """List of safety permissions requested by this plugin."""
        return self._manifest.get("permissions", [])

    @property
    def version(self) -> str:
        """Plugin version string."""
        return self._manifest.get("version", "1.0.0")

    def initialize(self) -> bool:
        """Default setup returns True. Subclasses override to load dependencies."""
        return True

    def shutdown(self) -> None:
        """Default cleanup performs no operations. Subclasses override if needed."""
        pass
