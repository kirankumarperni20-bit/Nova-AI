import json
from typing import Optional, Type, Dict, Any
from pydantic import BaseModel
from nova.domain.planner_interface import ILLMClient

class MockLLMClient(ILLMClient):
    """
    Mock LLM client that returns deterministic responses and pre-structured plans.
    Avoids external API costs and internet dependencies in unit testing.
    """

    def __init__(self) -> None:
        self.response_dict = {
            "hello": "CHITCHAT",
            "exit": "DIRECT_COMMAND",
            "find python files": "MULTI_STEP_PLAN"
        }

    def generate_response(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        prompt_lower = prompt.lower()
        
        # Match intents
        for key, val in self.response_dict.items():
            if key in prompt_lower:
                return val

        # Fallback to standard chat response
        return "CHITCHAT"

    def generate_structured_json(
        self,
        prompt: str,
        schema: Type[BaseModel],
        system_instruction: Optional[str] = None
    ) -> str:
        prompt_lower = prompt.lower()

        # Simulate a validation failure on the first run, and pass on retry
        if "force_fail_validation" in prompt_lower and "error on last attempt" not in prompt_lower:
            return '{"malformed": "json", "missing": "steps"}'

        # Standard plan payload mock
        mock_plan: Dict[str, Any] = {
            "plan_id": "plan-mock-123",
            "goal": "Test goal compilation",
            "steps": [
                {
                    "step_id": 1,
                    "description": "Locate files matching pattern",
                    "plugin_id": "com.nova.explorer",
                    "action": "search_files",
                    "arguments": {"pattern": "*.txt"},
                    "preconditions": {},
                    "postconditions": {"files_found": True}
                },
                {
                    "step_id": 2,
                    "description": "Output list to speech",
                    "plugin_id": "com.nova.speech",
                    "action": "speak",
                    "arguments": {"text": "Process complete"},
                    "preconditions": {"step_1_success": True},
                    "postconditions": {}
                }
            ]
        }

        return json.dumps(mock_plan)
