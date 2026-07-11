from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Type
from pydantic import BaseModel

class ILLMClient(ABC):
    """
    Contract for the Generative LLM client interfaces.
    """

    @abstractmethod
    def generate_response(
        self,
        prompt: str,
        system_instruction: Optional[str] = None
    ) -> str:
        """
        Query standard text output.

        Args:
            prompt: User context instruction.
            system_instruction: Global persona/system instructions.

        Returns:
            The raw text string response.
        """
        pass

    @abstractmethod
    def generate_structured_json(
        self,
        prompt: str,
        schema: Type[BaseModel],
        system_instruction: Optional[str] = None
    ) -> str:
        """
        Query and enforce responses that match a specific Pydantic schema structure.

        Args:
            prompt: User context instruction.
            schema: Pydantic model target.
            system_instruction: Global system instruction.

        Returns:
            A JSON-formatted string matching the schema.
        """
        pass


class IPlanner(ABC):
    """
    Contract for the AI Intent Parser and Multi-Step Action Planner.
    """

    @abstractmethod
    def classify_intent(self, user_input: str) -> str:
        """
        Determine if the user query requires chit-chat or multi-step execution.

        Args:
            user_input: Clean command string.

        Returns:
            Classification tag: 'CHITCHAT', 'DIRECT_COMMAND', or 'MULTI_STEP_PLAN'.
        """
        pass

    @abstractmethod
    def generate_plan(
        self,
        user_input: str,
        available_plugins: List[Dict[str, Any]],
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Formulate a validated JSON action plan array based on query goals.

        Args:
            user_input: Target user goal.
            available_plugins: Manifest schema properties of active tools.
            context: Injected semantic memory context strings.

        Returns:
            A dictionary conforming to the Plan schema format.
        """
        pass
