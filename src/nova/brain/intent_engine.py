from loguru import logger

from nova.brain.llm_provider import BaseLLMProvider
from nova.brain.prompt_builder import PromptBuilder
from nova.brain.response_parser import ResponseParser
from nova.brain.schemas import IntentResult

class IntentEngine:
    """
    Core AI-powered Intent Engine of NOVA.
    Analyzes natural language queries to classify intents and extract arguments.
    """

    def __init__(self, provider: BaseLLMProvider) -> None:
        self.provider = provider
        self.prompt_builder = PromptBuilder()
        self.response_parser = ResponseParser()

    def analyze(self, user_input: str) -> IntentResult:
        """
        Analyze user input query, call the configured LLM provider,
        and return the parsed structured IntentResult.
        """
        logger.info(f"Application Startup: Beginning IntentEngine.analyze() for input: '{user_input}'")

        # 1. Compile instructions and prompts
        system_instruction = self.prompt_builder.build_system_instruction()
        user_prompt = self.prompt_builder.build_user_prompt(user_input)
        logger.debug(f"Prompt compiled.\n--- SYSTEM INSTRUCTION ---\n{system_instruction}\n--- USER PROMPT ---\n{user_prompt}")

        try:
            # 2. Invoke generative LLM client provider
            logger.info("Initialize LLM: Sending prompt to provider...")
            response_text = self.provider.generate(
                prompt=user_prompt,
                system_instruction=system_instruction
            )
            logger.info(f"Receive Response: Raw LLM output received (length {len(response_text) if response_text else 0}):\n{response_text}")
            
            # 3. Parse and validate JSON response
            logger.info("Parse JSON: Sanitizing and validating JSON structure...")
            result = self.response_parser.parse(response_text)
            logger.info(f"Return Intent: Successfully resolved intent '{result.intent}' with parameters: {result.parameters}")
            return result

        except Exception as e:
            logger.exception(f"Intent Engine Execution Failure! Real Traceback/Exception: {e}")
            # Include real exception message in parameters to help users diagnose
            err_reply = (
                f"I'm having trouble connecting to my brain right now. "
                f"Real exception: {e}. Please check your configurations."
            )
            return IntentResult(
                intent="chitchat",
                parameters={"reply": err_reply}
            )
