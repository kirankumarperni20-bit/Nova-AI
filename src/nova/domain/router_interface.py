from abc import ABC, abstractmethod
from typing import Dict, Any

class IConfirmationGate(ABC):
    """
    Contract for safety gates intercepting dangerous system commands.
    """

    @abstractmethod
    def confirm_action(self, plugin_id: str, action: str, arguments: Dict[str, Any]) -> bool:
        """
        Prompt the user to approve a dangerous operation.

        Args:
            plugin_id: Target plugin identifier.
            action: Method name inside the plugin.
            arguments: Execution parameters.

        Returns:
            True if user explicitly approved, False otherwise.
        """
        pass


class IActionRouter(ABC):
    """
    Contract for the sequential plan execution loops and repairs.
    """

    @abstractmethod
    def execute_plan(self, plan: Dict[str, Any], plugin_registry: Dict[str, Any]) -> bool:
        """
        Execute a complete validated plan sequentially.

        Args:
            plan: The parsed and validated plan dictionary.
            plugin_registry: Active dictionary mapping plugin_ids to objects.

        Returns:
            True if plan completed successfully (or repaired successfully), False otherwise.
        """
        pass
