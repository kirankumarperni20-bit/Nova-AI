from datetime import datetime
import json
from uuid import uuid4
from typing import Dict, Any, List, Optional, Type
from pydantic import BaseModel, Field, ValidationError
from loguru import logger

from nova.domain.planner_interface import IPlanner, ILLMClient

# ---------------------------------------------------------
# Pydantic Schemas for Plan Validation
# ---------------------------------------------------------

class StepValidationModel(BaseModel):
    step_id: int = Field(description="Sequential 1-indexed ID of the execution step.")
    description: str = Field(description="Short readable text explaining what this step performs.")
    plugin_id: str = Field(description="Target plugin identifier (e.g., 'com.nova.explorer').")
    action: str = Field(description="Target action method name inside the plugin.")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Key-value parameters passed to the action.")
    preconditions: Dict[str, Any] = Field(default_factory=dict, description="Preconditions required before starting.")
    postconditions: Dict[str, Any] = Field(default_factory=dict, description="Expected postconditions to verify completion.")


class PlanValidationModel(BaseModel):
    plan_id: str = Field(description="Unique string identifier for the compiled plan.")
    goal: str = Field(description="The user's high-level goal.")
    steps: List[StepValidationModel] = Field(default_factory=list, description="Ordered list of steps to execute.")


# ---------------------------------------------------------
# Core AgentPlanner Subsystem
# ---------------------------------------------------------

class AgentPlanner(IPlanner):
    """
    Cognitive planner compiling context templates, querying LLMs,
    classifying intents, and validating structured plans.
    """

    def __init__(self, llm_client: ILLMClient) -> None:
        self.llm = llm_client

    def classify_intent(self, user_input: str) -> str:
        """
        Classify input using a structured prompt.
        """
        sanitized = user_input.strip()
        if not sanitized:
            return "CHITCHAT"

        system_instruction = (
            "You are the Intent Classifier for NOVA (The AI Operating System for Windows).\n"
            "Your task is to classify user inputs into one of three uppercase categories:\n"
            "- CHITCHAT: Basic greetings, questions about your identity, small talk, or random chat.\n"
            "- DIRECT_COMMAND: Simple, immediate single-action requests (e.g. 'exit', 'close app').\n"
            "- MULTI_STEP_PLAN: Complex goals requiring file operations, web lookups, or sequential actions.\n"
            "Respond with ONLY the category word (CHITCHAT, DIRECT_COMMAND, or MULTI_STEP_PLAN)."
        )

        prompt = f"Classify this user input: '{sanitized}'"

        try:
            response = self.llm.generate_response(prompt, system_instruction=system_instruction)
            category = response.strip().upper()
            if category in ["CHITCHAT", "DIRECT_COMMAND", "MULTI_STEP_PLAN"]:
                logger.info(f"Intent classified successfully: {category}")
                return category
        except Exception as e:
            logger.warning(f"LLM intent classification failed: {e}. Falling back to default rules.")

        # Fallback heuristic rules
        text_lower = sanitized.lower()
        if text_lower in ["hello", "hi", "hey", "who are you", "what is your name"]:
            return "CHITCHAT"
        if text_lower in ["exit", "quit", "shutdown"]:
            return "DIRECT_COMMAND"

        return "MULTI_STEP_PLAN"

    def generate_plan(
        self,
        user_input: str,
        available_plugins: List[Dict[str, Any]],
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Formulate a validated JSON plan based on query goals, plugin tools, and memory context.
        """
        system_instruction = (
            "You are the central AI Planner for NOVA (The AI Operating System for Windows).\n"
            "Your role is to compile a detailed, step-by-step action plan to achieve the user's goal.\n"
            "You MUST output a valid JSON object matching the Plan schema.\n"
            "Strictly adhere to these planning constraints:\n"
            "1. Plan steps must run sequentially. Use logical preconditions if step B depends on step A.\n"
            "2. Only assign actions to plugins declared in the available tools list.\n"
            "3. If arguments require results from prior steps, use variable interpolation syntax, e.g. '{{step_1.output.file_path}}'.\n"
            "4. Do not perform any execution actions; only output the logical structured plan."
        )

        # Structure available tools list
        tools_str = json.dumps(available_plugins, indent=2)
        current_time = datetime.now().strftime("%Y-%m-%d %I:%M %p")

        prompt = (
            f"Current Local Time: {current_time}\n"
            f"Available Plugin Tools:\n{tools_str}\n\n"
            f"Stored Context Knowledge:\n{context or 'No context memories found.'}\n\n"
            f"User Goal: {user_input}\n\n"
            f"Generate a Plan matching the schema."
        )

        logger.info(f"Sending planning request for goal: '{user_input}'")

        # Retry loop for model recovery
        retries = 2
        for attempt in range(retries + 1):
            try:
                json_str = self.llm.generate_structured_json(
                    prompt=prompt,
                    schema=PlanValidationModel,
                    system_instruction=system_instruction
                )
                
                # Parse and validate plan against Pydantic schema
                plan_data = json.loads(json_str)
                validated_plan = PlanValidationModel(**plan_data)
                
                logger.info(f"Plan compiled and validated successfully. Steps generated: {len(validated_plan.steps)}")
                return validated_plan.model_dump()

            except (ValidationError, json.JSONDecodeError) as e:
                logger.warning(f"Plan validation failed on attempt {attempt + 1}: {e}")
                if attempt == retries:
                    raise RuntimeError("Failed to generate a valid structured plan after multiple attempts.") from e
                # Append error message to prompt for correction guidance
                prompt += f"\n\nERROR on last attempt: The output failed validation with error: {e}. Re-generate a valid JSON."
            except Exception as e:
                logger.error(f"Planning call failed due to API connection error: {e}")
                raise
