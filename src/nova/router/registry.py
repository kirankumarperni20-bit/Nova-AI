from typing import Dict, List, Optional
from loguru import logger

from nova.router.plugin_interface import INovaPlugin
from nova.router.exceptions import PluginNotFoundError

class PluginRegistry:
    """
    Manages registration and lookup resolutions of plugins.
    Maps intent keys to target plugin classes dynamically.
    """

    def __init__(self) -> None:
        # Maps intent_key -> INovaPlugin instance
        self._intent_map: Dict[str, INovaPlugin] = {}
        # Maps plugin_id -> INovaPlugin instance
        self._plugins: Dict[str, INovaPlugin] = {}

    def register(self, plugin: INovaPlugin) -> None:
        """
        Register a plugin instance and map its supported intents.
        """
        plugin_id = plugin.plugin_id
        if not plugin_id:
            raise ValueError("Plugin ID cannot be empty.")

        self._plugins[plugin_id] = plugin
        
        for intent in plugin.supported_intents:
            # Overwrites/updates intent mapping dynamically (follows OCP)
            self._intent_map[intent] = plugin
            logger.debug(f"Mapped intent '{intent}' to plugin '{plugin_id}'")

        logger.info(f"Successfully registered plugin: '{plugin_id}'")

    def unregister(self, plugin_id: str) -> None:
        """
        Unregister a plugin and clear its intent mappings.
        """
        if plugin_id not in self._plugins:
            return

        plugin = self._plugins.pop(plugin_id)
        for intent in list(self._intent_map.keys()):
            if self._intent_map[intent] == plugin:
                self._intent_map.pop(intent)
        
        logger.info(f"Successfully unregistered plugin: '{plugin_id}'")

    def resolve(self, intent: str) -> INovaPlugin:
        """
        Resolve which plugin handles a target intent.
        """
        plugin = self._intent_map.get(intent)
        if not plugin:
            raise PluginNotFoundError(f"No registered plugin handles intent: '{intent}'")
        return plugin

    def list_plugins(self) -> List[str]:
        """
        List IDs of all registered plugins.
        """
        return list(self._plugins.keys())
