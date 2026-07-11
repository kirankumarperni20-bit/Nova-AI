# AI Planner & Action Router — NOVA

NOVA separates reasoning from execution. The **AI Planner** compiles available tool schemas and stored memory context to produce a structured JSON action plan, which the **Action Router** validates and dispatches to dynamic plugins.

---

## 🏗️ Pydantic Plan Validation Schemas

All plans are validated against these models inside the core execution loop before any action dispatches.

```python
from pydantic import BaseModel, Field
from typing import Dict, Any, List

class Step(BaseModel):
    step_id: int = Field(description="Sequential 1-indexed execution ID.")
    description: str = Field(description="Human-readable summary of this step.")
    plugin_id: str = Field(description="Target plugin reverse-DNS identifier.")
    action: str = Field(description="Target action method name.")
    arguments: Dict[str, Any] = Field(default_factory=dict)
    preconditions: Dict[str, Any] = Field(default_factory=dict)
    postconditions: Dict[str, Any] = Field(default_factory=dict)

class Plan(BaseModel):
    plan_id: str = Field(description="Unique plan uuid.")
    goal: str = Field(description="The high-level user goal.")
    steps: List[Step] = Field(default_factory=list)
```

---

## 💻 Developer Usage Guide

### 1. Initializing and Running the Planner
```python
from nova.core.brain.llm_client import GeminiClient
from nova.core.planner.agent_planner import AgentPlanner

# 1. Setup Brain Client
llm_client = GeminiClient(api_key="GEMINI_API_KEY_HERE")

# 2. Setup Planner
planner = AgentPlanner(llm_client)

# 3. Classify Input Intent
intent = planner.classify_intent("Hello!")
# returns 'CHITCHAT', 'DIRECT_COMMAND', or 'MULTI_STEP_PLAN'

# 4. Generate Structured Plan
# Injects context facts and available tools schemas
mock_plugins = [
    {
        "plugin_id": "com.nova.explorer",
        "actions": ["search_files", "open_folder"]
    }
]
plan = planner.generate_plan(
    user_input="Find my text files",
    available_plugins=mock_plugins,
    context="User projects are stored in C:/Projects"
)

# Output is a validated Python dictionary matching the Plan schema
print(f"Plan ID: {plan['plan_id']}")
for step in plan["steps"]:
    print(f"Step {step['step_id']}: {step['description']} via {step['plugin_id']}.{step['action']}")
```

---

## 🔄 Self-Healing Prompt Retry Loop

If the LLM returns invalid JSON (violating types or schema structures), the `AgentPlanner` catches the `ValidationError`. Instead of crashing, it initiates a **Self-Healing Loop**:

1. Appends the exact Pydantic validation error stack trace to the prompt.
2. Instructs the LLM: *"Your last output failed validation with error: X. Re-generate a valid JSON object matching the schema."*
3. Queries the LLM again. 
4. Validates the second generation. If it fails twice, the execution degrades gracefully, logging a critical error.
