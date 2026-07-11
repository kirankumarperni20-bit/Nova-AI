import uuid
import sys
from abc import ABC, abstractmethod
from typing import Dict, Any
from datetime import datetime
from loguru import logger

from nova.brain.schemas import IntentResult

class IntentHandler(ABC):
    """
    Abstract Interface for handling parsed intents.
    """

    @abstractmethod
    def execute(self, parameters: Dict[str, Any], context: Any) -> str:
        """
        Execute actions associated with this intent.

        Args:
            parameters: Key-value arguments compiled by the LLM.
            context: CLIApplication core context instance containing registries.

        Returns:
            Friendly response text message.
        """
        pass


class IntentActionRouter:
    """
    Open/Closed Principle compliant Action Router.
    Registers handlers dynamically, mapping intents without conditional branching.
    """

    def __init__(self) -> None:
        self._handlers: Dict[str, IntentHandler] = {}

    def register(self, intent: str, handler: IntentHandler) -> None:
        """
        Register a custom handler class for an intent tag.
        """
        self._handlers[intent] = handler
        logger.debug(f"Registered Intent Action Handler for intent key: '{intent}'")

    def route(self, intent_result: IntentResult, context: Any) -> str:
        """
        Route intent to the registered handler class.
        """
        intent = intent_result.intent
        handler = self._handlers.get(intent)
        
        if not handler:
            logger.error(f"Execution Error: No intent handler registered for key '{intent}'.")
            return f"Action Router Error: Unsupported intent '{intent}'."

        try:
            return handler.execute(intent_result.parameters, context)
        except Exception as e:
            logger.error(f"Exception raised during execution of handler for intent '{intent}': {e}")
            return f"Failed to execute intent action '{intent}': {e}"


# ---------------------------------------------------------
# Concrete Intent Handlers (Standard NOVA Routes)
# ---------------------------------------------------------

class OpenWebsiteHandler(IntentHandler):
    def execute(self, parameters: Dict[str, Any], context: Any) -> str:
        target = parameters.get("target", "")
        url = parameters.get("url", f"https://www.{target}.com" if target else "https://www.google.com")
        
        plan = {
            "plan_id": f"plan-{uuid.uuid4()}",
            "goal": f"Open browser to {url}",
            "steps": [
                {
                    "step_id": 1,
                    "description": f"Open browser and navigate to {url}",
                    "plugin_id": "com.nova.browser",
                    "action": "navigate_url",
                    "arguments": {"url": url},
                    "preconditions": {},
                    "postconditions": {}
                }
            ]
        }
        
        success = context.action_router.execute_plan(plan, context.plugin_registry)
        if not success:
            raise RuntimeError("Browser navigation plan execution failed.")
            
        return f"Successfully opened {target or 'website'} in your web browser."


class OpenApplicationHandler(IntentHandler):
    def execute(self, parameters: Dict[str, Any], context: Any) -> str:
        app = parameters.get("application", "")
        
        plan = {
            "plan_id": f"plan-{uuid.uuid4()}",
            "goal": f"Open application {app}",
            "steps": [
                {
                    "step_id": 1,
                    "description": f"Open explorer view for {app}",
                    "plugin_id": "com.nova.explorer",
                    "action": "list_dir",
                    "arguments": {"directory": "."},
                    "preconditions": {},
                    "postconditions": {}
                }
            ]
        }
        
        success = context.action_router.execute_plan(plan, context.plugin_registry)
        if not success:
            raise RuntimeError("Application launch plan execution failed.")
            
        return f"Successfully opened {app}."


class GetTimeHandler(IntentHandler):
    def execute(self, parameters: Dict[str, Any], context: Any) -> str:
        time_str = datetime.now().strftime("%I:%M %p")
        reply = f"The current local time is {time_str}."
        
        plan = {
            "plan_id": f"plan-{uuid.uuid4()}",
            "goal": "Output local time",
            "steps": [
                {
                    "step_id": 1,
                    "description": "Speak current local time",
                    "plugin_id": "com.nova.speech",
                    "action": "speak",
                    "arguments": {"text": reply},
                    "preconditions": {},
                    "postconditions": {}
                }
            ]
        }
        
        # Non-blocking voice execution via ActionRouter
        context.action_router.execute_plan(plan, context.plugin_registry)
        return reply


class TakeScreenshotHandler(IntentHandler):
    def execute(self, parameters: Dict[str, Any], context: Any) -> str:
        plan = {
            "plan_id": f"plan-{uuid.uuid4()}",
            "goal": "Take screen capture",
            "steps": [
                {
                    "step_id": 1,
                    "description": "Trigger screen capture",
                    "plugin_id": "com.nova.vision",
                    "action": "capture",
                    "arguments": {"filename": "active_screen.png"},
                    "preconditions": {},
                    "postconditions": {}
                }
            ]
        }
        
        success = context.action_router.execute_plan(plan, context.plugin_registry)
        if not success:
            raise RuntimeError("Screen capture plan execution failed.")
            
        return "Screenshot successfully captured and saved."


class ExitHandler(IntentHandler):
    def execute(self, parameters: Dict[str, Any], context: Any) -> str:
        reply = "Shutting down NOVA..."
        plan = {
            "plan_id": f"plan-{uuid.uuid4()}",
            "goal": "Shutdown sequence",
            "steps": [
                {
                    "step_id": 1,
                    "description": "Speak goodbye",
                    "plugin_id": "com.nova.speech",
                    "action": "speak",
                    "arguments": {"text": reply},
                    "preconditions": {},
                    "postconditions": {}
                }
            ]
        }
        
        context.action_router.execute_plan(plan, context.plugin_registry)
        return reply


class ChitchatHandler(IntentHandler):
    def execute(self, parameters: Dict[str, Any], context: Any) -> str:
        reply = parameters.get("reply", "Hello! I am NOVA, your Windows operating layer.")
        plan = {
            "plan_id": f"plan-{uuid.uuid4()}",
            "goal": "Output chitchat speech",
            "steps": [
                {
                    "step_id": 1,
                    "description": "Speak conversational response",
                    "plugin_id": "com.nova.speech",
                    "action": "speak",
                    "arguments": {"text": reply},
                    "preconditions": {},
                    "postconditions": {}
                }
            ]
        }
        
        context.action_router.execute_plan(plan, context.plugin_registry)
        return reply
