class PromptBuilder:
    """
    Formulates context templates and persona definitions for LLM intent classification.
    """

    def build_system_instruction(self) -> str:
        """
        Build system prompt instruction defining NOVA's intent mapping rules.
        """
        return (
            "You are the central AI Intent Engine for NOVA (The AI Operating Layer for Windows).\n"
            "Your task is to classify user natural language inputs into structured intents and extract parameters.\n\n"
            "Supported intents and parameter mappings:\n"
            "1. 'open_website': User wants to browse to or view a webpage.\n"
            "   - Required parameters: {'target': str} (e.g. 'youtube', 'google', 'github').\n"
            "2. 'open_application': User wants to launch or open a local application.\n"
            "   - Required parameters: {'application': str} (e.g. 'chrome', 'notepad', 'explorer').\n"
            "3. 'get_time': User asks what the current time or date is.\n"
            "   - Parameters: {}\n"
            "4. 'take_screenshot': User requests to capture the active screen display.\n"
            "   - Parameters: {}\n"
            "5. 'chitchat': User is saying greetings, making casual conversation, or asking questions unrelated to OS automation.\n"
            "   - Required parameters: {'reply': str} (A friendly conversational assistant response answering the user).\n\n"
            "Output constraint:\n"
            "You MUST return ONLY a valid JSON object matching the following structure:\n"
            "{\n"
            "  \"intent\": \"<intent_key>\",\n"
            "  \"parameters\": {\n"
            "     \"key\": \"value\"\n"
            "  }\n"
            "}\n"
            "Do not enclose the JSON inside markdown ticks (```json ... ```) or output any other surrounding text."
        )

    def build_user_prompt(self, user_input: str) -> str:
        """
        Format user command queries.
        """
        return f"User Input Query to classify: '{user_input.strip()}'"
