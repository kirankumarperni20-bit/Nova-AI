import sys
from typing import Dict, Any, Set
from loguru import logger

from nova.domain.router_interface import IConfirmationGate

class ConsoleConfirmationGate(IConfirmationGate):
    """
    Console implementation of IConfirmationGate.
    Intercepts dangerous command signatures and prompts the user in the CLI.
    """

    def __init__(self, bypass_for_tests: bool = False, force_approval: bool = True) -> None:
        self.bypass_for_tests = bypass_for_tests
        self.force_approval = force_approval
        # Whitelist of plugins/actions that represent dangerous operations
        self._dangerous_actions: Set[str] = {
            "execute_terminal",
            "run_command",
            "delete_file",
            "modify_registry",
            "system_shutdown"
        }

    def confirm_action(self, plugin_id: str, action: str, arguments: Dict[str, Any]) -> bool:
        """
        Evaluate if the action is dangerous and request user consent.
        """
        is_dangerous = action.lower() in self._dangerous_actions

        if not is_dangerous:
            return True

        logger.warning(f"Security Alert: Intercepted potentially dangerous action: {plugin_id}.{action}")

        if self.bypass_for_tests:
            logger.info(f"Test Bypass Active: Auto-responding with {self.force_approval}")
            return self.force_approval

        # Prompt the user via stdin/stdout
        print("\n" + "!" * 50)
        print("                SECURITY ALERT                  ")
        print(f"NOVA is requesting permission to execute:")
        print(f"Plugin: {plugin_id}")
        print(f"Action: {action}")
        print(f"Arguments: {arguments}")
        print("!" * 50)
        
        try:
            choice = input("Do you approve this execution? (yes/no): ").strip().lower()
            approved = choice in ["y", "yes"]
            logger.info(f"User confirmation choice: {choice} (Approved: {approved})")
            return approved
        except Exception as e:
            logger.error(f"Failed to read user confirmation: {e}. Defaulting to DENY.")
            return False
