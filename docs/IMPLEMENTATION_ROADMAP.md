# Implementation Roadmap — NOVA

This roadmap outlines the incremental milestones for developing NOVA. Each milestone is designed as a standalone, testable increment taking between 2 to 5 days of development, prioritizing the early deployment of a working MVP.

---

## 🗺️ Milestone Summary

```
   ┌──────────────────────────────────────────────┐
   │    Milestone 1: Minimal MVP Skeleton         │ <--- Start successfully, process simple CLI command
   └──────────────────────┬───────────────────────┘
                          │
                          ▼
   ┌──────────────────────────────────────────────┐
   │    Milestone 2: Configuration & Logging      │
   └──────────────────────┬───────────────────────┘
                          │
                          ▼
   ┌──────────────────────────────────────────────┐
   │    Milestone 3: Episodic Memory Database     │
   └──────────────────────┬───────────────────────┘
                          │
                          ▼
   ┌──────────────────────────────────────────────┐
   │    Milestone 4: Local Semantic Vector Memory │
   └──────────────────────┬───────────────────────┘
                          │
                          ▼
   ┌──────────────────────────────────────────────┐
   │    Milestone 5: Core Intent & LLM Planner    │
   └──────────────────────┬───────────────────────┘
                          │
                          ▼
   ┌──────────────────────────────────────────────┐
   │    Milestone 6: Action Router & Plan Repair  │
   └──────────────────────┬───────────────────────┘
                          │
                          ▼
   ┌──────────────────────────────────────────────┐
   │    Milestone 7: Dynamic Plugin System        │
   └──────────────────────┬───────────────────────┘
                          │
                          ▼
   ┌──────────────────────────────────────────────┐
   │    Milestone 8: Desktop GUI Shell & Local API│
   └──────────────────────┬───────────────────────┘
                          │
                          ▼
   ┌──────────────────────────────────────────────┐
   │    Milestone 9: Automation & Senses          │
   └──────────────────────┬───────────────────────┘
                          │
                          ▼
   ┌──────────────────────────────────────────────┐
   │    Milestone 10: Production Local Speech     │ <--- Standalone PyInstaller build with models
   └──────────────────────────────────────────────┘
```

---

## 🛠️ Milestone Details

### Milestone 1: Minimal MVP Skeleton (The Functional Loop)
- **Objective**: Establish the core bootstrap process and construct a simplified CLI loop that takes text commands, runs mock intent routing, and replies via terminal text or simple TTS.
- **User Value**: Demonstrates that NOVA can start, parse basic text requests, and deliver text-to-speech feedback.
- **Dependencies**: None.
- **Estimated Complexity**: **Low** (2 days).
- **Deliverables**:
  - `src/main.py` entry point.
  - Basic text input handler.
  - Mock intent router supporting 3 commands ("hello", "time", "exit").
  - Basic voice feedback driver (using Python's built-in `pyttsx3` wrapper as a temporary offline fallback before Piper).
- **Acceptance Criteria**:
  - Running `python src/main.py` starts a persistent loop.
  - Inputting `"hello"` prints `"Hello! I am NOVA. How can I help you?"` and speaks the response aloud.
  - Inputting `"time"` returns current local time via voice.
  - Inputting `"exit"` shuts down clean.
- **Required Technologies**: Python 3.11+, standard library, `pyttsx3`.
- **Risks**: Built-in speech library dependencies might crash on Windows machines without audio drivers configured.
  - *Mitigation*: Fallback silently to console-only output.
- **Suggested Folder Structure**:
  ```
  NOVA/
  ├── src/
  │   ├── main.py
  │   └── nova/
  │       ├── core/
  │       │   └── parser.py
  │       └── infrastructure/
  │           └── speech_stub.py
  ```
- **Suggested Git Branch Name**: `feature/milestone-1-mvp-skeleton`

---

### Milestone 2: Configuration & Logging (Foundations)
- **Objective**: Build the Pydantic v2 configuration manager, rotating file logs, and Windows local DPAPI secret encryption.
- **User Value**: Guarantees configuration files are type-safe and user API keys are encrypted securely on disk.
- **Dependencies**: Milestone 1.
- **Estimated Complexity**: **Low-Medium** (3 days).
- **Deliverables**:
  - `defaults.yaml` and schema validation models.
  - `ConfigManager` with DPAPI read/write bindings.
  - Asynchronous multi-process logger with rotational limits and secret redaction filters.
- **Acceptance Criteria**:
  - Invalid parameters in `config.yaml` block startup with a clear validation trace.
  - Storing a value using `config_manager.set_secret` writes an encrypted string to disk.
  - Log entries are generated in `logs/nova.log` asynchronously without thread blocking.
- **Required Technologies**: `pydantic`, `pyyaml`, `pywin32` (win32crypt), `loguru`.
- **Risks**: DPAPI fails if executed under administrative contexts and standard user contexts interchangeably.
  - *Mitigation*: Fail gracefully, fall back to requesting credentials.
- **Suggested Folder Structure**:
  ```
  NOVA/
  └── src/nova/core/
      ├── config/
      └── logging/
  ```
- **Suggested Git Branch Name**: `feature/milestone-2-core-plumbing`

---

### Milestone 3: Episodic Memory Database
- **Objective**: Implement local SQLite transactional wrappers to record conversation logs, system states, and process audit trails.
- **User Value**: Conversations are persisted, letting users resume previous exchanges after restarting the app.
- **Dependencies**: Milestone 2.
- **Estimated Complexity**: **Low-Medium** (3 days).
- **Deliverables**:
  - Database initialization, schema definition, and table migration engines.
  - Data Access Object (DAO) classes for `conversations` and `messages`.
  - Transactional logging hooks inside the core execution loop.
- **Acceptance Criteria**:
  - Intercepting text inputs saves them to SQLite in real-time.
  - Querying `message_repository.get_history(conversation_id)` returns conversation sequences.
- **Required Technologies**: SQLite, Python standard `sqlite3` driver.
- **Risks**: Database locked errors if multiple threads try writing concurrently.
  - *Mitigation*: Wrap the SQLite adapter in a single-connection worker thread or use Write-Ahead Logging (WAL) mode.
- **Suggested Folder Structure**:
  ```
  NOVA/
  └── src/nova/infrastructure/database/
      ├── sqlite_adapter.py
      └── repositories.py
  ```
- **Suggested Git Branch Name**: `feature/milestone-3-episodic-memory`

---

### Milestone 4: Local Semantic Vector Memory
- **Objective**: Set up local vector embeddings using `sentence-transformers` to index facts, user paths, and preferences, allowing context injection.
- **User Value**: Allows natural-language recall (e.g. *"Remember my workspace is in folder X"*).
- **Dependencies**: Milestone 3.
- **Estimated Complexity**: **Medium** (4 days).
- **Deliverables**:
  - Local `sentence-transformers` loader and vector mapping wrappers.
  - Vector database adapter (or binary similarity calculations on SQLite BLOBs).
  - Contextual lookup adapters returning relevant knowledge snippets based on queries.
- **Acceptance Criteria**:
  - Pushing fact records creates embedding vectors.
  - Passing query `"Python project"` retrieves facts containing similar terms (e.g. `"workspace directory is C:/Users/python_projects"`).
- **Required Technologies**: `sentence-transformers` (all-MiniLM-L6-v2), NumPy.
- **Risks**: Large neural model downloads are slow, and vector processing might bottleneck CPU.
  - *Mitigation*: Download model assets on-demand with progress tracking; cache computed embeddings.
- **Suggested Folder Structure**:
  ```
  NOVA/
  └── src/nova/infrastructure/database/
      └── vector_store.py
  ```
- **Suggested Git Branch Name**: `feature/milestone-4-semantic-memory`

---

### Milestone 5: Core Intent & LLM Planner
- **Objective**: Integrate Google Gemini API / OpenAI / Ollama clients and build the structured LLM Planner that generates multi-step plans in structured JSON formats.
- **User Value**: Allows complex multi-step instructions (e.g. *"Look up my notes, extract task list, and open my editor"*).
- **Dependencies**: Milestone 4.
- **Estimated Complexity**: **Medium-High** (4 days).
- **Deliverables**:
  - Unified Brain API client adapters.
  - YAML system prompts, dynamic templates, and variable compilers.
  - Plan parser validating JSON structure and outputs against strict schemas.
- **Acceptance Criteria**:
  - The planner processes input and returns a structured plan containing task steps, target tools, and arguments.
  - If the LLM response is unstructured or malformed, the validation engine detects errors and retries.
- **Required Technologies**: `google-generativeai`, `pydantic`.
- **Risks**: Network dropouts or API rate-limiting blocks.
  - *Mitigation*: Local fallback models (Ollama) and exponential backoff retries.
- **Suggested Folder Structure**:
  ```
  NOVA/
  └── src/nova/core/
      ├── brain/
      └── planner/
  ```
- **Suggested Git Branch Name**: `feature/milestone-5-ai-planner`

---

### Milestone 6: Action Router & Plan Repair
- **Objective**: Implement the sequential execution state machine (Action Router), ACL permission checks, confirmation prompts, and self-healing Plan Repair.
- **User Value**: Execution is safe (dangerous tasks prompt user confirm), and errors are resolved automatically.
- **Dependencies**: Milestone 5.
- **Estimated Complexity**: **Medium-High** (5 days).
- **Deliverables**:
  - Action Router state machine and loop dispatcher.
  - Security validation interceptor checking requested actions against ACLs.
  - Plan Repair module prompting LLM for correction on step failure.
- **Acceptance Criteria**:
  - A step flagged as dangerous (e.g., shell command) halts execution for user confirmation.
  - A step failing (e.g. missing dependency) triggers the Plan Repair logic, which dynamically returns a correction plan.
- **Required Technologies**: Standard libraries, custom state machines.
- **Risks**: Infinite loops during Plan Repair if an error remains unfixable.
  - *Mitigation*: Enforce a maximum repair limit (e.g., 3 retries) before failing gracefully.
- **Suggested Folder Structure**:
  ```
  NOVA/
  └── src/nova/core/
      └── router/
  ```
- **Suggested Git Branch Name**: `feature/milestone-6-action-router`

---

### Milestone 7: Dynamic Plugin System
- **Objective**: Build the dynamic module loader (scanning folders, verifying `manifest.json`, dynamically loading classes) and implement standard OS automation plugins (Explorer, Calculator).
- **User Value**: Extend NOVA capabilities modularly without editing core engine code.
- **Dependencies**: Milestone 6.
- **Estimated Complexity**: **Medium** (3 days).
- **Deliverables**:
  - `PluginManager` dynamic class scanning engine.
  - Base plugin class and validation schemas.
  - Concrete Explorer and System terminal plugins.
- **Acceptance Criteria**:
  - Placing a custom folder inside `src/nova/plugins/` with a valid manifest auto-registers the plugin on startup.
  - Dynamically loaded actions run successfully inside the execution router loop.
- **Required Technologies**: Python standard libraries (`importlib`, `pkgutil`, `json`).
- **Risks**: Malicious plugin classes could execute arbitrary system commands during loading.
  - *Mitigation*: Enforce strict permission matching and code verification.
- **Suggested Folder Structure**:
  ```
  NOVA/
  └── src/nova/plugins/
      ├── base.py
      ├── explorer/
      └── calculator/
  ```
- **Suggested Git Branch Name**: `feature/milestone-7-plugin-system`

---

### Milestone 8: Desktop GUI Shell & Local API
- **Objective**: Construct the modern CustomTkinter dashboard, system tray wrapper, and run the background FastAPI local WebSocket host.
- **User Value**: Clean GUI dashboard to check system states, view logs, update credentials, and verify actions.
- **Dependencies**: Milestone 7.
- **Estimated Complexity**: **Medium-High** (5 days).
- **Deliverables**:
  - CustomTkinter window shell layout.
  - Local FastAPI API router and WebSocket event synchronization channel.
  - System tray configuration class (allowing minimize-to-tray).
- **Acceptance Criteria**:
  - Launching the app opens the GUI. Minimizing hides it to the system tray.
  - State updates (Thinking, Executing, Waiting Confirm) sync to the GUI in real-time.
- **Required Technologies**: `customtkinter`, `fastapi`, `uvicorn`, `websockets`.
- **Risks**: Multi-threading UI blocks or cross-process socket connection delays.
  - *Mitigation*: Keep all network connections asynchronous, running Tkinter on the master thread.
- **Suggested Folder Structure**:
  ```
  NOVA/
  └── src/nova/presentation/
      ├── gui/
      └── api/
  ```
- **Suggested Git Branch Name**: `feature/milestone-8-gui-dashboard`

---

### Milestone 9: Automation & Senses (Browser & Vision)
- **Objective**: Integrate Playwright browser automation and MSS screen capture with local OpenCV/OCR engines to allow visual understanding.
- **User Value**: NOVA can locate buttons, read screens, and fill browser forms.
- **Dependencies**: Milestone 8.
- **Estimated Complexity**: **High** (5 days).
- **Deliverables**:
  - Playwright automation plugin wrapper.
  - Fast screen capture loop using MSS.
  - OCR text localization and element coordinate mapping helper classes.
- **Acceptance Criteria**:
  - Asking NOVA to open a site launches Playwright, extracts target elements, and returns page text.
  - Capture commands locate screen coordinates of text elements.
- **Required Technologies**: `playwright`, `mss`, `opencv-python`, PaddleOCR/Tesseract.
- **Risks**: Screen capture coordinates are offset on high-DPI Windows displays.
  - *Mitigation*: Detect and scale window DPI mappings using pywin32 API bindings.
- **Suggested Folder Structure**:
  ```
  NOVA/
  └── src/nova/infrastructure/
      ├── automation/
      └── vision/
  ```
- **Suggested Git Branch Name**: `feature/milestone-9-automation-senses`

---

### Milestone 10: Production Local Speech & Packaging
- **Objective**: Set up OpenWakeWord audio processing, Faster Whisper transcription, local Piper TTS voice generation, and package into a standalone Windows executable.
- **User Value**: Hands-free offline voice control, packaged into a single installable file.
- **Dependencies**: Milestone 9.
- **Estimated Complexity**: **High** (5 days).
- **Deliverables**:
  - Background wake word audio listening loop process.
  - Faster Whisper local CPU/GPU transcription thread.
  - Piper TTS offline synthesis compiler.
  - PyInstaller build configuration packaging the application.
- **Acceptance Criteria**:
  - Saying "Hey Nova" wakes the application, captures spoken commands, and routes them without GUI freeze.
  - Running the PyInstaller executable launches the application successfully with all assets.
- **Required Technologies**: `openwakeword`, `faster-whisper`, `piper`, `pyinstaller`.
- **Risks**: Standalone executable bundle size exceeds $1\text{ GB}$ due to heavy model binaries.
  - *Mitigation*: Exclude model files (`.onnx`, `.bin`) from the PyInstaller binary; download models on-demand to `%APPDATA%/NOVA/models/` during first startup.
- **Suggested Folder Structure**:
  ```
  NOVA/
  ├── src/nova/infrastructure/voice/
  └── pyproject.toml
  ```
- **Suggested Git Branch Name**: `feature/milestone-10-production-speech`
