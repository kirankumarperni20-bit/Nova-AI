# System Architecture — NOVA

This document provides a detailed overview of the system architecture of NOVA, an AI Operating Layer for Microsoft Windows. The codebase conforms to Clean Architecture guidelines to ensure maintainability, scalability, and modular testability.

---

## 🏛️ Architectural Layers

NOVA is partitioned into four distinct layers, enforcing a unidirectional dependency flow from the outside inwards.

```
       +-------------------------------------------------+
       | Presentation Layer                              |
       | - CustomTkinter GUI Dashboard                   |
       | - FastAPI Local Host Server                     |
       +-----------------------+-------------------------+
                               |
                               | (Depends on Application Interface)
                               v
       +-------------------------------------------------+
       | Application Layer                               |
       | - Intent Classifier / Processor                 |
       | - AI Planner (Plan generator)                   |
       | - Action Router (Task dispatcher)               |
       | - Memory Orchestrator                           |
       +-----------------------+-------------------------+
                               |
                               | (Depends on Domain Models/Contracts)
                               v
       +-------------------------------------------------+
       | Domain Layer                                    |
       | - Core Entities (Plan, Step, Message)           |
       | - Abstract Contracts (BasePlugin, BaseMemory)   |
       +-----------------------+-------------------------+
                               ^
                               | (Implements Domain Contracts)
       +-----------------------+-------------------------+
       | Infrastructure Layer                            |
       | - SQLite & Local Vector Storage                 |
       | - OS Automation (pywin32, pyautogui)            |
       | - Vision Subsystem (MSS, OpenCV, OCR)           |
       | - Voice Engine (Whisper, Piper, OpenWakeWord)   |
       +-------------------------------------------------+
```

### 1. Presentation Layer
- **GUI (CustomTkinter)**: The primary visual desktop dashboard. Displays the voice wave, running workflows, past actions, and settings.
- **FastAPI**: Runs a local web server to expose endpoints and a WebSocket channel. This enables remote UI wrappers, browser automation hooks, and auxiliary client applications to talk to the core engine.

### 2. Application Layer
- Contains the application-specific business logic.
- **Intent Engine**: Parses user input (voice text or typed command) to determine if it is a direct action or requires multi-step planning.
- **AI Planner**: Coordinates with LLMs (e.g. Gemini) to generate structured multi-step plans.
- **Action Router**: Coordinates task execution, checks for permissions, prompts the user for verification if a step is flagged as dangerous, and dispatches commands to registered plugins.

### 3. Domain Layer
- The core of the application, representing enterprise business rules.
- Contains no dependencies on external libraries or frameworks (completely framework-independent).
- Defines pure structures (e.g., `Plan`, `Step`, `MemoryRecord`) and Interfaces (e.g., `BasePlugin`, `MemoryStoreInterface`).

### 4. Infrastructure Layer
- Houses concrete implementations of domain interfaces and details of low-level Windows APIs.
- Includes speech-to-text (Whisper), text-to-speech (Piper), SQLite databases, screen capture, OCR routines, and keyboard/mouse emulation.

---

## 🔄 Core Data & Control Flows

### Flow A: Voice Input to Plan Execution
1. The **Wake Word Listener** (Infrastructure) detects the wake word and activates transcription.
2. **Speech-to-Text** (Infrastructure) transcribes user audio.
3. The transcription string is passed to the **Intent Processor** (Application).
4. The Intent Processor detects that the request requires multiple steps and invokes the **AI Planner** (Application).
5. The Planner queries the LLM and creates a structured `Plan` containing multiple `Step` models.
6. The Plan is returned to the **Action Router** (Application).
7. The Action Router loops through the steps:
   - Evaluates security constraints.
   - If a step is dangerous (e.g., shell command execution), requests user approval via the **GUI** (Presentation).
   - If approved, executes the step via the corresponding **Plugin** (Infrastructure/Domain).
8. The result is saved to **Memory** (Infrastructure) and status is spoken back to the user via **Text-to-Speech** (Infrastructure).

---

## 🛠️ Error Isolation & Fault Tolerance

- **Isolated Process Isolation for Voice**: Speech models (STT/TTS) run on separate threads or subprocesses to prevent visual stuttering or UI freezes on the main GUI thread.
- **Graceful Degradation**: If local offline speech synthesis fails, the system falls back to a silent visual log in the GUI without crashing the core app.
- **Plugin Sandbox Boundaries**: Failure within a plugin is caught inside the Action Router. A failing plugin does not crash the host application; instead, the action router receives an error log, updates the step status to `Failed`, and queries the Planner for an alternative plan.
