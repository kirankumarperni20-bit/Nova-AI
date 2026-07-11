import json
from typing import Any, Dict
from pydantic import ValidationError
from loguru import logger

from nova.brain.schemas import IntentResult

class ResponseParser:
    """
    Parses, cleans, and validates LLM generation strings into validated IntentResult instances.
    """

    def parse(self, response_str: str) -> IntentResult:
        """
        Clean markdown wrappers, load JSON, validate against Pydantic, and fallback gracefully.
        """
        cleaned = response_str.strip()
        
        # Strip potential markdown code fence wrappers
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()

        try:
            # 1. Parse JSON
            data = json.loads(cleaned)
            
            # 2. Validate against schema
            result = IntentResult(**data)
            logger.debug(f"Response successfully parsed: intent={result.intent}")
            return result

        except (json.JSONDecodeError, ValidationError) as e:
            logger.warning(
                f"Failed to parse and validate LLM output. Raw string: '{response_str}'. "
                f"Validation error: {e}. Recovering with fallback chitchat intent."
            )
            # Graceful recovery: return chitchat error reply
            fallback_reply = "I'm sorry, I had trouble understanding that command. Could you please rephrase?"
            return IntentResult(
                intent="chitchat",
                parameters={"reply": fallback_reply}
            )
        except Exception as e:
            logger.error(f"Unexpected parser failure: {e}")
            return IntentResult(
                intent="chitchat",
                parameters={"reply": "An unexpected error occurred during processing. Please try again."}
            )
