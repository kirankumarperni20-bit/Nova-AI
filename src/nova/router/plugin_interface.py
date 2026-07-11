from abc import ABC, abstractmethod
from typing import Dict, Any, List

class INovaPlugin(ABC):
    """
    Standard interface contract for all NOVA plugins.
    Enables plug-and-play addition of new features without modifying the Action Router.
    """

    @property
    @abstractmethod
    def plugin_id(self) -> str:
        """Unique reverse-DNS identifier string for the plugin."""
        pass

    @property
    @abstractmethod
    def supported_intents(self) -> List[str]:
        """List of intent names this plugin is registered to handle."""
        pass

    @abstractmethod
    def execute(self, action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute target action with parsed parameters.

        Args:
            action: Specific action signature to run.
            parameters: Key-value parameters extracted from intent.

        Returns:
            Dict containing execution outputs, matching schema structure:
            {
                "success": bool,
                "output": Dict[str, Any],
                "error_message": Optional[str]
            }
        """
        pass
