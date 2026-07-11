# Subsystem Design Document — Intent & LLM Planner Subsystem

---

## 1. Feature Overview

The **Intent & LLM Planner Subsystem** serves as the cognitive "brain" of NOVA. It takes unstructured user natural language requests, evaluates whether they represent chat, immediate calls, or multi-step goals (Intent Classification), queries relevant context facts from semantic memory, and leverages Large Language Models (Gemini/OpenAI/Ollama) to compile a structured, sequential action plan (represented as validated JSON) to be executed by the Action Router.

---

## 2. Functional Requirements

- **FR-1**: Classify user input into three core intents: `CHITCHAT`, `DIRECT_COMMAND`, or `MULTI_STEP_PLAN`.
- **FR-2**: Dynamically format system prompt templates, injecting active time, system OS details, registered plugin schemas, and semantically retrieved context.
- **FR-3**: Interface with the Google Gemini API (Cloud) and fall back to local Ollama (Offline) models.
- **FR-4**: Enforce the output of a structured JSON response from the LLM containing a logical array of plan steps.
- **FR-5**: Validate the returned JSON against strict schema definitions (`Plan` and `Step` entities) on arrival.
- **FR-6**: Re-request or auto-heal plan outputs if the LLM emits malformed or illogical structures.

---

## 3. Non-Functional Requirements

- **NFR-1 (Decoupling)**: The Planner must only create plans; it must *never* execute actions or write directly to terminal sockets.
- **NFR-2 (Accuracy)**: Plan generation must map arguments correctly (e.g. matching folder paths or browser URL parameters from the user's request).
- **NFR-3 (Validation Latency)**: Validating JSON plan structures must complete in under $5\text{ms}$.
- **NFR-4 (Secure Credentials)**: Read API keys only via the `ConfigManager.get_secret` DPAPI pipeline.

---

## 4. User Flow

```
     [User Query: "Mute sound and open explorer"]
                         │
                         ▼
             [Intent Classifier Model]
                         │
        ┌────────────────┼────────────────┐
        ▼ (CHITCHAT)     ▼ (DIRECT)       ▼ (MULTI_STEP_PLAN)
  [Direct Reply]   [Trigger Command]   [Invoke LLM Planner]
                                          │
                                          ▼ (Injects Plugin Tools & Memory context)
                                     [LLM Brain] ──► Emits JSON Plan Array
                                          │
                                          ▼
                                     [Pydantic Plan Validator]
                                          │
                                          ▼
                                     [Action Router Queue]
```

---

## 5. Architecture

The Planner is decoupled from API clients. The `AgentPlanner` talks to an abstract `ILLMClient` contract, permitting easy model swapping at runtime.

```
+-------------------------------------------------------------+
|                     Domain Layer (Interfaces)               |
|  - IPlanner, ILLMClient                                     |
+------------------------------▲------------------------------+
                               │
+------------------------------┴------------------------------+
|                     Core Application Layer                  |
|  - AgentPlanner (Compiles prompts, coordinates LLMs)        |
|  - Plan & Step Pydantic Validation Models                   |
+------------------------------┬------------------------------+
                               │
+------------------------------▼------------------------------+
|                     Infrastructure Layer                    |
|  - GeminiClientAdapter (Rest client utilizing Gemini API)   |
|  - OllamaClientAdapter (Local endpoint caller)              |
+-------------------------------------------------------------+
```

---

## 6. Folder Structure

```
src/nova/core/brain/
├── __init__.py
└── llm_client.py     # Concrete LLM adapters (Gemini, Ollama)
src/nova/core/planner/
├── __init__.py
└── agent_planner.py  # Prompt compiler, Intent Classifier, and Schema Validator
```

---

## 7. Classes

### `GeminiClient`
Adapts the official Gemini API client.

### `OllamaClient`
Adapts the local Ollama HTTP client.

### `AgentPlanner`
Manages system prompt compilers, parses intent, queries semantic context from vector stores, and triggers structured LLM queries.

### `PlanValidator`
Verifies JSON structures against Pydantic definitions.

---

## 8. Interfaces

Exposed in the Domain layer (`src/nova/domain/planner_interface.py`):

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, List

class ILLMClient(ABC):
    @abstractmethod
    def generate_response(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        """Query standard text response from LLM."""
        pass

    @abstractmethod
    def generate_structured_json(self, prompt: str, schema: Type[BaseModel], system_instruction: Optional[str] = None) -> str:
        """Query and enforce structured JSON response conforming to a Pydantic schema."""
        pass

class IPlanner(ABC):
    @abstractmethod
    def classify_intent(self, user_input: str) -> str:
        """Determine if input is CHITCHAT, DIRECT_COMMAND, or MULTI_STEP_PLAN."""
        pass

    @abstractmethod
    def generate_plan(self, user_input: str, available_plugins: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Compile prompt details, call LLM, validate JSON structure, and return a plan dict."""
        pass
```

---

## 9. Dependencies

- **google-generativeai** (>=0.4.1): Cloud Gemini connectivity.
- **pydantic** (>=2.6.4): Structure validations.
- **requests / httpx**: Local Ollama HTTP connections.

---

## 10. Risks & Mitigations

### Risk A: LLM Hallucinations in Arguments
- *Description*: The LLM might invent arguments or reference parameters that do not exist (e.g. calling `explorer.open_folder` with argument `folder_name` instead of `path`).
- *Mitigation*: The `AgentPlanner` injects strict JSON schemas of registered plugin tools in the system prompt. If the returned plan fails Pydantic schema checking, it triggers a correction loop.

---

## 11. Security Considerations

- System prompts must instruct the LLM *never* to attempt bypassing safety constraints.
- Sensitive user memory context returned from `VectorStore` must be stripped of system credentials before being injected into cloud prompts.

---

## 12. Performance Considerations

- **Streaming / Async Calls**: Planning queries can take $1.5\text{s}$ to $4\text{s}$ over network connections. The presentation layer must show an active "Thinking" loader state to prevent user experience locks.

---

## 13. Logging Strategy

- Log raw prompt lengths (tokens count), model parameters used, inference durations, and schema validation flags.
- Never write conversation details or generated API keys in plain text to log archives.

---

## 14. Error Handling Strategy

- Catch connection timeouts, rate-limit responses (HTTP 429), and authorization blocks (HTTP 401/403).
- **Fallback Rule**: If the cloud API is offline or returns error states, log a warning and fallback automatically to Ollama on the local loopback interface.

---

## 15. Testing Strategy

- **Unit Tests**: Integrate `MockLLMClient` to output static, pre-formatted JSON plans matching the schema (avoiding API charges and network calls).
- **Integration Tests**: Execute real endpoints (Gemini sandbox / local Ollama) to check system prompts and verify structural compliance.

---

## 16. Future Improvements

- Support local Task Graph executions where steps can run in parallel if they do not share preconditions.

---

## 17. Estimated Complexity

- **Rating**: **Medium-High**
- **Justification**: Structuring prompt parameters and enforcing formatted JSON output requires rigorous prompt engineering and validation handlers.

---

## 18. API Design

```python
class AgentPlanner(IPlanner):
    def __init__(self, llm_client: ILLMClient, vector_store: Any) -> None: ...
    def classify_intent(self, user_input: str) -> str: ...
    def generate_plan(self, user_input: str, available_plugins: List[Dict[str, Any]]) -> Dict[str, Any]: ...
```

---

## 19. Configuration Requirements

YAML settings inside `defaults.yaml`:
```yaml
ai:
  provider: "gemini"
  model: "gemini-1.5-flash"
  fallback_provider: "ollama"
  fallback_model: "llama3"
```

---

## 20. Acceptance Criteria

- **AC-1**: Inputting chit-chat (e.g. `"Who are you?"`) returns classification `CHITCHAT` immediately, skipping plan generation.
- **AC-2**: Inputting complex goals returns a validated `Plan` JSON containing steps, tools, and arguments.
- **AC-3**: Invalid plans (e.g. containing missing fields) raise `ValidationError` and trigger plan correction retries.
- **AC-4**: Connection failures trigger automatic fallback to the secondary provider configuration.
