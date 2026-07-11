import unittest
from unittest.mock import MagicMock
from pydantic import ValidationError

from nova.brain.schemas import IntentResult
from nova.brain.llm_provider import BaseLLMProvider
from nova.brain.prompt_builder import PromptBuilder
from nova.brain.response_parser import ResponseParser
from nova.brain.intent_engine import IntentEngine

class MockProvider(BaseLLMProvider):
    """
    Mock LLM provider returning pre-formatted JSON structures.
    """
    def __init__(self, response_text: str = "") -> None:
        self.response_text = response_text
        self.last_prompt = None
        self.last_system = None

    def generate(self, prompt: str, system_instruction: str) -> str:
        self.last_prompt = prompt
        self.last_system = system_instruction
        return self.response_text


class TestIntentEngine(unittest.TestCase):
    def setUp(self):
        self.parser = ResponseParser()
        self.builder = PromptBuilder()

    def test_schema_instantiation(self):
        result = IntentResult(intent="get_time", parameters={})
        self.assertEqual(result.intent, "get_time")
        self.assertEqual(result.parameters, {})

    def test_parser_success_clean_json(self):
        json_str = '{"intent": "open_website", "parameters": {"target": "youtube"}}'
        result = self.parser.parse(json_str)
        self.assertEqual(result.intent, "open_website")
        self.assertEqual(result.parameters.get("target"), "youtube")

    def test_parser_success_markdown_wrapped(self):
        wrapped_str = (
            "```json\n"
            '{\n  "intent": "take_screenshot",\n  "parameters": {}\n}\n'
            "```"
        )
        result = self.parser.parse(wrapped_str)
        self.assertEqual(result.intent, "take_screenshot")
        self.assertEqual(result.parameters, {})

    def test_parser_graceful_recovery_malformed_json(self):
        # Malformed json containing dangling curly brace
        bad_str = '{"intent": "open_website", "parameters": {'
        result = self.parser.parse(bad_str)
        
        # Must fall back to chitchat with recovery reply parameters
        self.assertEqual(result.intent, "chitchat")
        self.assertIn("trouble understanding", result.parameters.get("reply"))

    def test_parser_graceful_recovery_validation_error(self):
        # Missing required 'intent' key
        bad_schema = '{"parameters": {"url": "https://google.com"}}'
        result = self.parser.parse(bad_schema)
        
        self.assertEqual(result.intent, "chitchat")
        self.assertIn("trouble understanding", result.parameters.get("reply"))

    def test_prompt_builder(self):
        sys_instructions = self.builder.build_system_instruction()
        self.assertIn("open_website", sys_instructions)
        self.assertIn("take_screenshot", sys_instructions)

        user_prompt = self.builder.build_user_prompt("Open YouTube")
        self.assertEqual(user_prompt, "User Input Query to classify: 'Open YouTube'")

    def test_intent_engine_e2e_mock(self):
        mock_output = '{"intent": "get_time", "parameters": {}}'
        provider = MockProvider(response_text=mock_output)
        engine = IntentEngine(provider)

        result = engine.analyze("What time is it?")
        self.assertEqual(result.intent, "get_time")
        self.assertEqual(result.parameters, {})
        self.assertEqual(provider.last_prompt, "User Input Query to classify: 'What time is it?'")

if __name__ == "__main__":
    unittest.main()
