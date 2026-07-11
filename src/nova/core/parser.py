from datetime import datetime

class IntentRouter:
    """
    Core Intent Router for parsing CLI commands.
    Provides simple, structured command mapping without external dependencies.
    """

    def route(self, command: str) -> str:
        """
        Evaluate text input and route to the corresponding action response.

        Args:
            command: Sanitized input string.

        Returns:
            The mapped response text.
        """
        sanitized = command.strip().lower()

        if not sanitized:
            return ""

        if sanitized == "hello":
            return "Hello! I am NOVA. How can I help you?"
        elif sanitized == "time":
            current_time = datetime.now().strftime("%I:%M %p")
            return f"The current local time is {current_time}."
        elif sanitized == "exit":
            return "Shutting down NOVA..."
        else:
            return f"I do not recognize the command '{command}'. Try 'hello', 'time', or 'exit'."
