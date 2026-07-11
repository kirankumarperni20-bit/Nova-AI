# Architecture Design Document (ADD) — NOVA

**Project Name**: NOVA  
**Tagline**: The AI Operating System for Windows  
**Document Version**: 1.0.0  
**Status**: APPROVED / ARCHITECTURAL BLUEPRINT  

---

## 1. Vision

NOVA is an intelligent AI Operating Layer designed to sit on top of Microsoft Windows 11. It moves the user interaction paradigm from manual keyboard/mouse steps to goal-oriented, natural language intent models. NOVA is not a chatbot; it is a persistent, cognitive desktop supervisor that enables humans to orchestrate, automate, and communicate with their systems hands-free or visually.

### Why this design exists:
Traditional operating systems are fragmented. Applications operate in siloes, forcing users to act as the manual integration layer (copying text, launching programs, clicking buttons). NOVA unifies application capabilities under a single natural language reasoning framework.

---

## 2. Product Goals

1. **Offline-First Security**: Crucial system tasks, database records, and core voice transcriptions must default to local CPU execution to protect user privacy.
2. **Sub-Second Voice Loop**: Voice interactions (Wake Word $\rightarrow$ transcription $\rightarrow$ execution start $\rightarrow$ speech response) must feel conversational.
3. **Pluggable Architecture**: Developers must be able to extend NOVA to control any desktop application or web API without modifying the core system.
4. **Resilient Autonomy**: The system must survive API dropouts, command execution errors, or missing application states by repairing its own plans.

---

## 3. User Personas

### Persona A: The Developer (Alex)
- **Goal**: Automate workspace setup, trigger CI/CD runs, and query local logs.
- **Pain Point**: Context switching between IDE, terminal, and browser.
- **NOVA Interaction**: Text/Voice-based automated orchestration ("Prepare workspace for project Alpha").

### Persona B: The Power User (Sarah)
- **Goal**: Standardize daily reporting pipelines and clean local files.
- **Pain Point**: Fragmented applications (Excel, Chrome, File Explorer).
- **NOVA Interaction**: Automated workflows ("Extract data from today's email attachment and graph it").

### Persona C: The Accessibility User (David)
- **Goal**: Fully navigate and control Windows hands-free.
- **Pain Point**: High-latency accessibility tools and difficulty using mouse/keyboard.
- **NOVA Interaction**: Direct local voice-control loops with screen-understanding visual guidance.

---

## 4. Functional Requirements

- **FR-1**: Detect local voice Wake Word (e.g. "Hey Nova") with $>90\%$ accuracy in background idle.
- **FR-2**: Parse unstructured language to classify intent (Direct, Planning, Chit-chat).
- **FR-3**: Formulate structured step-by-step plans for multi-app goals.
- **FR-4**: Execute system commands, manipulate the filesystem, and interact with desktop UI.
- **FR-5**: Capture and process active screen areas using computer vision and OCR.
- **FR-6**: Run web browser automation sessions (Playwright) to extract data and interact with web forms.
- **FR-7**: Support permission requests and explicit approval dialogs for dangerous commands.

---

## 5. Non-Functional Requirements

- **NFR-1 (Latency)**: Speech-to-Text transcription must begin within $50\text{ms}$ of wake detection. Voice synthesis must start within $600\text{ms}$ of response generation.
- **NFR-2 (Privacy)**: No conversational audio data or filesystem content may be sent to third-party servers unless explicit cloud-based LLM options are toggled.
- **NFR-3 (Modularity)**: Interface contracts must reside exclusively in the Domain layer, allowing Presentation and Infrastructure components to be replaced without affecting business logic.
- **NFR-4 (Reliability)**: The system must recover from plugin failures via a Self-Correction/Plan-Repair loop instead of crashing.

---

## 6. Overall System Architecture

NOVA uses a decoupled, event-driven topology. The system is split into two operating processes to bypass the Python Global Interpreter Lock (GIL) and prevent heavy AI model compute (speech transcription and synthesis) from blocking the GUI thread.

```mermaid
graph TB
    subgraph Presentation Process
        GUI[CustomTkinter GUI]
        API[FastAPI Local Server]
    end

    subgraph Core Orchestration Process
        EB[Central Event Bus]
        Intent[Intent Classifier]
        Planner[AI Planner]
        Router[Action Router]
        Memory[Memory Engine]
    end

    subgraph Auxiliary Workers
        STT[Whisper Subprocess]
        TTS[Piper Subprocess]
    end

    GUI <-->|WebSockets| API
    API <-->|RPC / Event Stream| EB
    EB <--> Intent
    EB <--> Planner
    EB <--> Router
    EB <--> Memory
    STT -->|Transcribed Text| EB
    EB -->|Response Text| TTS
```

### Why this design exists:
Python's GIL restricts execution of threads to a single CPU core. By running the presentation layer, voice ingestion, and execution router in separate processes communicating via IPC/WebSockets, we guarantee that the GUI remains responsive ($60\text{ fps}$) even when Whisper or OpenCV are consuming $100\%$ CPU/GPU.

### Alternatives considered:
A single-process multithreaded application.
- *Why rejected*: Large libraries like `faster-whisper` and `sentence-transformers` lock the GIL during tensor computation, causing GUI freezes and visual lag.

---

## 7. Layered Architecture Diagram

NOVA strictly follows the Clean Architecture dependency rule: code dependencies must only point inwards.

```
+-------------------------------------------------------------------------+
| PRESENTATION LAYER (GUI, API, WebSockets)                              |
| e.g. src/nova/presentation/gui/dashboard.py                             |
+----------------------------------+--------------------------------------+
                                   |
                                   | (Uses Application Interfaces)
                                   v
+-------------------------------------------------------------------------+
| APPLICATION LAYER (Intent Classifier, Planner, Router, Event Broker)    |
| e.g. src/nova/core/planner/agent_planner.py                             |
+----------------------------------+--------------------------------------+
                                   |
                                   | (Uses Domain Entities & Interfaces)
                                   v
+-------------------------------------------------------------------------+
| DOMAIN LAYER (BasePlugin Contract, Plan Entity, Step Entity)            |
| e.g. src/nova/domain/plugin_interface.py                                |
+----------------------------------+--------------------------------------+
                                   ^
                                   | (Implements Domain Contracts)
+----------------------------------+--------------------------------------+
| INFRASTRUCTURE LAYER (SQLite, Whisper Engine, PyAutoGUI, Playwright)    |
| e.g. src/nova/infrastructure/database/sqlite_adapter.py                 |
+-------------------------------------------------------------------------+
```

### Trade-offs:
- **Pros**: Complete decoupling. We can swap the database from SQLite to PostgreSQL, or the UI from CustomTkinter to Electron, by rewriting infrastructure modules without changing domain rules.
- **Cons**: Requires boilerplate mapping code (DTOs) between layers.

---

## 8. Data Flow Diagram

The diagram below tracks the data transformation flow when a user says: *"Search for Python files."*

```mermaid
sequenceDiagram
    User->>Microphone: "Search for Python files"
    Microphone->>WakeWordDetector: PCM Audio Buffer
    WakeWordDetector->>STTProcess: Raw Audio Chunk (Wake Triggered)
    Note over STTProcess: Whisper Transcription
    STTProcess->>EventBus: Event("voice.transcribed", text="Search for Python files")
    EventBus->>IntentClassifier: "Search for Python files"
    IntentClassifier->>Planner: Request Plan (Intent: FILE_SEARCH)
    Planner->>LLM: Prompt with System Context & User Input
    LLM-->>Planner: Structured JSON Plan
    Planner->>EventBus: Event("planner.plan_ready", plan_json)
    EventBus->>ActionRouter: Dispatches Plan
    ActionRouter->>ExplorerPlugin: execute("find_files", {"pattern": "*.py"})
    ExplorerPlugin->>OS Filesystem: Win32 File Search API
    OS Filesystem-->>ExplorerPlugin: List of file paths
    ExplorerPlugin-->>ActionRouter: Success(paths)
    ActionRouter->>EventBus: Event("router.step_completed", paths)
    EventBus->>TTSProcess: Synthesize("I found 5 Python files.")
    TTSProcess->>Speakers: Audio Output
```

---

## 9. Module Dependency Graph

```mermaid
graph TD
    %% Presentation Layer
    gui[presentation.gui] --> core_api[presentation.api]
    
    %% Application Core
    core_api --> router[core.router]
    core_api --> planner[core.planner]
    core_api --> event_bus[core.event_bus]
    
    router --> domain_plugin[domain.plugin_interface]
    planner --> domain_entities[domain.entities]
    
    %% Infrastructure Layer
    infra_db[infra.database] -.-> domain_entities
    infra_voice[infra.voice] -.-> event_bus
    infra_auto[infra.automation] -.-> domain_plugin
    
    %% Domain Layer
    domain_plugin --> domain_entities
```

---

## 10. Core Components

### A. Central Event Bus
- **Responsibility**: Orchestrate communication between modules asynchronously.
- **Why it exists**: Prevents direct coupling between components. Modules publish topics, and others subscribe.
- **Trade-off**: Harder to debug execution stacks sequentially. mitigated by embedding correlation IDs in all events.

### B. Configuration Manager
- **Responsibility**: Manage validated configurations, load environment overrides, and secure local credentials.
- **Why it exists**: Ensures centralized, consistent configuration behavior.

### C. Security Manager
- **Responsibility**: Enforce permission checking and validation gates.
- **Why it exists**: Serves as the primary defensive barrier protecting user directories from destructive scripts.

---

## 11. Plugin Architecture

NOVA implements a dynamic, manifest-driven plugin system. 

```
  Unloaded
     │
     ▼ (Scan folder and manifest.json)
 Registered ◄───[Verify Permissions]
     │
     ▼ (Load module and run initialize())
   Active ◄─────[Execute Task Actions]
     │
     ▼ (Suspended/Deactivated by User)
  Inactive
     │
     ▼ (App Shutdown)
 Terminated
```

### Manifest Schema & Class Registration:
Plugins declare metadata, requirements, and permissions in a JSON schema:
```json
{
  "plugin_id": "com.nova.system",
  "entry_point": "sys_plugin.py",
  "class_name": "SystemPlugin",
  "permissions": ["SYSTEM_EXECUTE", "FILE_READ"]
}
```
At startup, `PluginManager` reads this schema, validates it against user-defined permission rules, and instantiates the plugin via dynamic reflection (`importlib`).

### Sandboxing Trade-off:
Python runs inside a single interpreter; true sandbox memory isolation (like WebAssembly) is complex and impacts access to local Win32 APIs. Therefore, we use *Application-level Sandboxing*: plugins must request explicit permission tags, and the `ActionRouter` acts as an interceptor.

---

## 12. AI Brain Architecture

The AI Brain represents the interface wrapper surrounding LLMs (Large Language Models). It abstracts model APIs, prompt construction, and context injection.

```
       +---------------------------------------------+
       |                  AI Brain                   |
       +---------------------------------------------+
                              │
                              ▼
       +---------------------------------------------+
       |             Prompt Compiler                 |
       |  - Inject Semantic Memories                 |
       |  - Load System Prompt templates             |
       |  - Inject Active Desktop State              |
       +----------------------┬----------------------+
                              │
            ┌─────────────────┴─────────────────┐
            v                                   v
+───────────────────────+           +───────────────────────+
|     Gemini Adapter    |           |     Ollama Adapter    |
| (Cloud API Endpoint)  |           |  (Local Offline Host) |
+───────────────────────+           +───────────────────────+
```

### Architectural Decisions:
- **Decision**: Decouple prompts from code via YAML templates.
- **Alternative**: hardcoded f-strings.
- **Why better**: Allows prompt tuning, testing, and multi-language localized configuration without editing the application logic.

---

## 13. Planner Architecture

The AI Planner generates logical multi-step execution plans.

- **Planner != Executor**: The planner only emits a plan array (structured JSON). Execution is deferred to the Action Router. This maintains a clean boundary for safety checking.
- **Self-Correction & Plan Repair Loop**: If execution fails (e.g. a browser tab crashes), the Action Router sends the step failure context, active DOM, and error logs back to the Planner. The Planner evaluates the error and generates a replacement sub-plan.

---

## 14. Memory Architecture

NOVA uses a three-tiered memory architecture:

1. **Short-Term Context**: Saved in-memory. Stores the current message window, active system state, and active variables (e.g. `step_1.output.downloaded_file`).
2. **Episodic Database (SQLite)**: Saves conversations, messages, logs, and state.
3. **Semantic Memory (SQLite + Local Embeddings)**: Stores learned facts, paths, and preferences.

```
           +--------------------------------------------+
           |               User Query                   |
           +---------------------┬----------------------+
                                 │
                                 ▼
           +--------------------------------------------+
           |          Sentence-Transformers             |
           |           Vector Embedding                 |
           +---------------------┬----------------------+
                                 │
                                 ▼
           +--------------------------------------------+
           |                SQLite DB                   |
           |  (Calculate Cosine Similarity on BLOBs)     |
           +---------------------┬----------------------+
                                 │ (Retrieves top K facts)
                                 v
           +--------------------------------------------+
           |      Injected Context into Planner         |
           +--------------------------------------------+
```

### Why this design exists:
By using SQLite vector extensions (`sqlite-vss`) or manual math on small BLOB arrays (since the facts count is small, $<5000$ items), we run the semantic memory search entirely offline without needing a complex client-server database like ChromaDB or Milvus.

---

## 15. Voice Pipeline

The Voice Pipeline must run in a separate operating system process to prevent audio buffer underruns and GUI lag.

```
[Audio Mic In] 
      │ (PCM streaming, 16kHz)
      ▼
[OpenWakeWord (Thread A)] ──(Wake Detected)──► [Faster Whisper STT (Thread B)]
                                                     │
                                                     ▼ (Transcribed Text)
                                               [Central Event Bus]
                                                     │
                                                     ▼ (Output Text Response)
[Speakers Out] ◄─────────────────────────────── [Piper TTS (Thread C)]
```

- **Thread/Process Separation**: Thread A listens for audio. When the wake word is triggered, it signals Thread B to process the captured audio buffer. Thread C runs synthesis and writes output to sound devices.

---

## 16. Execution Pipeline

```
  Plan Received
        │
        ▼
  Verify Preconditions (Check dependencies, variable interpolation)
        │
        ▼
  Safety Validation (Is action dangerous?) ──► [Yes] ──► User Confirmation dialog
        │                                                     │
        ├────────────────◄───[Approved]───────────────────────┘
        │
        ▼
  Dispatch to Dynamic Plugin Action Handler
        │
        ▼
  Evaluate Postconditions (File created? Exit code 0?)
        │
        ├──[Passed]──► Check for more steps ──[No]──► Success Report
        │
        └──[Failed]──► Trigger Plan Repair
```

---

## 17. Event Bus Design

The event bus uses an asynchronous Publish/Subscribe broker based on Python's `asyncio.Queue` for intra-process routing.

### Event Schema:
```python
class Event(BaseModel):
    event_id: str
    topic: str              # e.g., "voice.wake", "plugin.executed", "system.error"
    correlation_id: str     # Tracing requests across components
    timestamp: datetime
    payload: Dict[str, Any]
```

### Scaling:
For future multi-agent configurations, the event broker can be mirrored to a Redis/RabbitMQ instance with zero modifications to consumer classes.

---

## 18. Configuration System

Configurations use strict **Pydantic models** to parse and validate settings files:

- **Config Layering**: System Defaults (`defaults.yaml`) $\rightarrow$ User Configuration (`config.yaml`) $\rightarrow$ Environment Variables (`NOVA_`).
- **Encrypted Keys**: Sensitive API keys (Gemini, OpenAI) are encrypted via Windows DPAPI (Data Protection API) and stored locally.

---

## 19. Logging Architecture

NOVA implements process-aware logging using the `loguru` engine.

- **Format**: `%(asctime)s | %(process)d | [%(levelname)s] | (%(filename)s:%(lineno)d) - %(message)s`
- **Rotation**: Logs rotate daily and when file size exceeds $10\text{MB}$. Log retention is limited to 14 days to preserve disk space.
- **Log Stream WebSocket**: Subscribing presentation wrappers can hook into the log stream WebSocket endpoint to display real-time terminal output on the dashboard.

---

## 20. Error Handling Strategy

NOVA uses structured exception hierarchies to ensure stability.

```
                  NovaException (Base Class)
                       │
         ┌─────────────┴─────────────┐
         ▼                           ▼
    PluginError               SecurityViolation
         │                           │
    (Retry / Repair)           (Immediate Halt)
```

- **Self-Healing Mechanics**: If an operations failure occurs, the system catches the exception, registers it in `execution_logs`, and applies fallback strategies (e.g. retrying once, switching directories, or requesting assistance).

---

## 21. Security Architecture

NOVA enforces a **Zero Trust** security posture at the desktop integration level.

### Threat Model Matrix:
| Threat | Target | Mitigation |
| :--- | :--- | :--- |
| Command Injection | OS / Terminal | Strict validation regex, parameter injection filters |
| Untrusted Plugins | Local Filesystem | Manifest declaration + Action Router Gate validation |
| Credential Theft | API Keys / Vault | Windows DPAPI local encryption keys |
| Data Leakage | Clipboard / Input | Local processing of STT/TTS and vector indexes |

---

## 22. Permission Model

Permissions are modeled as explicit Access Control Lists (ACL):

```
  SYSTEM_COMMAND_EXECUTE  ──► Prompt User (Always confirmation required)
  FILESYSTEM_READ_WRITE   ──► Allowed only within designated Workspace directories
  NETWORK_ACCESS          ──► Dynamic validation of host whitelist
  SCREEN_CAPTURE          ──► Continuous alert indicator displayed in status tray
```

---

## 23. State Management

A strict State Machine controls the execution flow of the application.

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> LISTENING : Wake Word Detected
    LISTENING --> THINKING : Audio Ingestion Ends
    THINKING --> CONFIRMING : Action requires user approval
    CONFIRMING --> EXECUTING : User Approved
    CONFIRMING --> IDLE : User Denied
    EXECUTING --> SPEAKING : Step execution complete
    SPEAKING --> IDLE : Speech feedback completed
    EXECUTING --> ERROR : Error encountered (no repair plan)
    ERROR --> IDLE : Error acknowledged
```

---

## 24. Folder Structure

```
NOVA/
├── docs/                      # Architectural designs, schemas, API guides
├── src/
│   ├── nova/
│   │   ├── core/              # Orchestration & application use cases
│   │   │   ├── config.py      # Pydantic Configuration loader
│   │   │   ├── event_bus.py   # Asynchronous pub/sub queue
│   │   │   ├── planner.py     # AI Planner logic & sub-plan generator
│   │   │   ├── router.py      # Action Router and safety filters
│   │   │   └── security.py    # Permission checker and DPAPI encryption
│   │   ├── domain/            # Models, Interfaces, Domain contracts
│   │   │   ├── entities.py    # Plan, Step, Message definitions
│   │   │   └── interfaces.py  # BasePlugin, DatabaseInterface, VoiceInterface
│   │   ├── infrastructure/    # Hardware and OS concrete adapters
│   │   │   ├── database/      # SQLite & Vector implementation
│   │   │   ├── automation/    # Playwright & pywin32 bindings
│   │   │   └── voice/         # Whisper, Piper wrappers
│   │   ├── plugins/           # Standard dynamic plugin folders
│   │   └── presentation/      # UI Shell and background API endpoints
│   └── main.py                # Process entry point
└── tests/                     # Test Suites (Unit, Integration, Mocks)
```

---

## 25. Coding Standards

- **Python Specification**: Strict PEP 8 format. Formatted via `black` and linted via `ruff`.
- **Type Safety**: Mandatory type hints on all public interfaces. Verified in CI using `mypy`.
- **Documentation**: Google-style docstrings are required for all classes, methods, and modules.
- **SOLID compliance**: Classes must have a single responsibility. Interfaces must define a minimal set of functions.

---

## 26. Testing Strategy

NOVA uses `pytest` for executing automated tests.

- **Unit Testing**: Tests are isolated from infrastructure. Filesystem calls, voice processing, and LLM endpoints are mocked using `pytest-mock`.
- **Integration Testing**: Verifies SQLite connection handling, memory creation, dynamic loading of mock plugins, and the Plan Repair loop.
- **E2E Automation Testing**: Runs Playwright and pywin32 mocks to verify GUI interaction boundaries.
- **Target Metrics**: Coverage must exceed $85\%$.

---

## 27. Deployment Strategy

NOVA targets Windows 11 environments.

- **Dependency Ingestion**: Handled via `uv` for reproducible, isolated packages.
- **Standalone Packaging**: Bound into a single executable using `PyInstaller`, bundling the Python runtime and configuration files. Large AI model binaries (Whisper, Piper) are downloaded on-demand to the user's local cache directory (`%APPDATA%/NOVA/models/`) to reduce initial package size.

---

## 28. Future Scaling Strategy

1. **Quantized Local Models**: Transition planning to run quantized local LLMs (e.g. LLaMA-3 8B Q4) via `llama.cpp` to ensure $100\%$ offline operational capabilities.
2. **Distributed Multi-Agent Architecture**: Support running background workers on external local machines, coordinating over Secure WebSockets via the local Event Bus.
3. **Database Migration**: Clean architecture ensures a straightforward transition from SQLite to PostgreSQL if data volumes or concurrent plugin executions scale beyond local transactional capacities.

---

## 29. Technology Decision Matrix

| Dimension | Option A | Option B | Selected | Justification |
| :--- | :--- | :--- | :--- | :--- |
| **Frontend UI** | PySide6 / Qt | CustomTkinter | **CustomTkinter** | Standard TKinter foundation, fast, clean styling defaults, light build size, native look. |
| **Database** | PostgreSQL | SQLite | **SQLite** | Local file database, zero setup, zero running resources, fits offline-first design. |
| **Package Tool** | Pip / SetupTools | UV | **UV** | Rust-based dependency compiler, fast environment resolution, reproducible lockfiles. |
| **Speech STT** | Cloud API (Whisper) | Faster Whisper | **Faster Whisper** | Quantized local execution, data privacy, works offline, low RAM requirements. |

---

## 30. Development Milestones

### Phase 1: Foundations (Core Plumbing)
- Build configurations, Event Bus, SQLite episodic databases, configurations.
- *Verification Gate*: All unit tests pass, and database transactions complete without errors.

### Phase 2: Cognitive loop (Intent, Planner, Router)
- Intent engine, dynamic plugin loader, JSON plan formulation, execution routing loop.
- *Verification Gate*: System loads a test plugin and routes a multi-step plan.

### Phase 3: GUI & API Shell
- CustomTkinter UI integration, FastAPI endpoints, WebSocket sync loops.
- *Verification Gate*: GUI displays stream logs and handles confirmation prompts asynchronously.

### Phase 4: OS Automation & Senses
- File system plugins, browser automation (Playwright), screen OCR processing.
- *Verification Gate*: Planner opens browser, extracts content, and writes to files successfully.

### Phase 5: Voice Processing (Voice Loop)
- Wake word listener, Faster Whisper processing, Piper synthesis.
- *Verification Gate*: End-to-end hands-free loop executes a simple command under 1.5 seconds.
