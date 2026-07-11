from abc import ABC, abstractmethod
from typing import Dict, Any, List

class IPlugin(ABC):
    """
    Core Contract Interface for all NOVA plugins.
    Ensures structural and execution compatibility inside the Action Router.
    """

    @property
    @abstractmethod
    def plugin_id(self) -> str:
        """Unique reverse-DNS identifier string for the plugin."""
        pass

    @property
    @abstractmethod
    def required_permissions(self) -> List[str]:
        """List of safety permissions requested by this plugin."""
        pass

    @abstractmethod
    def initialize(self) -> bool:
        """
        Setup database pipelines, files, or environment parameters.
        Must return True if setup succeeds, False otherwise.
        """
        pass

    @abstractmethod
    def execute(self, action: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run the requested action method.

        Args:
            action: Method name to execute.
            arguments: Execution parameters.

        Returns:
            Dict matching structure:
            {
                "success": bool,
                "output": Dict[str, Any],
                "message": Optional[str]
            }
        """
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """
        Release active file handles, close connection pools, and clean RAM caches.
        """
        pass
