# NOVA — The AI Operating System for Windows

> **NOVA is not a chatbot. NOVA is not an Alexa clone. NOVA is an intelligent AI Operating Layer that sits on top of Microsoft Windows.**

NOVA enables humans to control, automate, and interact with their computers using natural language. It combines local and cloud AI models with desktop automation, voice interfaces, visual understanding, and an extensible plugin architecture to provide a seamless agentic desktop operating experience.

---

## 🌟 Project Vision

To create the most advanced, secure, and developer-friendly open-source Windows AI assistant. NOVA shifts the paradigm from command-driven operating systems to language-driven operating layers:

- **Voice Conversations**: Near-zero latency wake word detection, text-to-speech, and speech-to-text.
- **Desktop & Browser Automation**: Deep operating system and browser control via Playwright, PyAutoGUI, and pywin32.
- **Cognitive Systems**: Memory (SQLite + Vector embeddings) and an AI Planner that reasons and creates step-by-step actions before executing them.
- **Security First**: Absolute protection against destructive actions (confirming shell, registry, delete operations).
- **Extensible Plugin Ecosystem**: Standardized plugin contracts allowing community-built extensions without core code modifications.

---

## 🏗️ Clean Architecture Overview

NOVA is built on Clean Architecture principles, ensuring that components are highly modular, decoupled, and testable.

```
                                            👤 USER
                              │
            ┌─────────────────┴─────────────────┐
            │                                   │
         🎤 Voice                           💬 Text
            │                                   │
            └───────────────┬───────────────────┘
                            ▼
                   Speech Recognition
                    (Faster Whisper)
                            │
                            ▼
                   Natural Language
                            │
                            ▼
                  AI Intent Engine (LLM)
                  Gemini / OpenAI / Ollama
                            │
                            ▼
                  Structured Intent (JSON)
                            │
                            ▼
                      Task Planner
                  (Multi-step Reasoning)
                            │
                            ▼
                     Action Router
                            │
      ┌───────────────┬───────────────┬───────────────┐
      ▼               ▼               ▼               ▼
 Browser        Windows API      VS Code       Future Plugins
  Plugin          Plugin          Plugin
      │               │               │
      └───────────────┴───────────────┘
                            │
                            ▼
                   Response Generator
                            │
                            ▼
                     Voice / Text Output
```

---

## 🛠️ Technology Stack

- **Core Language**: Python 3.11+
- **Frontend / GUI**: CustomTkinter (Sleek dark-mode desktop interface)
- **Local API Host**: FastAPI (Asynchronous message router)
- **Database**: SQLite (Episodic & Metadata), Local Vector DB (Semantic Memories)
- **Voice System**: Faster Whisper (STT), Piper (TTS), OpenWakeWord (Wake Word)
- **Automation**: PyAutoGUI, pywin32, Playwright
- **Vision**: MSS (Screenshots), OpenCV, OCR (PaddleOCR/Tesseract)
- **AI Integrations**: Google Gemini API, OpenAI Compatible APIs, Local Ollama

---

## 📁 Repository Structure

```
NOVA/
├── docs/                 # In-depth architectural & system docs
│   ├── ARCHITECTURE.md   # System-wide design & data flow
│   ├── PLUGINS.md        # Creating & sandboxing plugins
│   ├── MEMORY.md         # Database schema & embedding pipeline
│   ├── PLANNER.md        # Planner & Action Router mechanics
│   └── ROADMAP.md        # Development phases & milestones
├── src/
│   ├── nova/             # Main source package
│   │   ├── core/         # Core logic (Intent, Planner, Memory, Router)
│   │   ├── domain/       # Interfaces & enterprise business rules
│   │   ├── infrastructure/ # Low-level OS, DB, Voice, Vision drivers
│   │   ├── plugins/      # Dynamic plugins (Explorer, Chrome, etc.)
│   │   └── presentation/ # CustomTkinter desktop app & local API
│   └── main.py           # Application entry point
├── tests/                # Unit, integration, & mock suites
└── pyproject.toml        # Dependency management configuration
```

---

## 🚀 Getting Started (Future Instructions)

NOVA uses `uv` for lightning-fast Python dependency management.

```bash
# Clone the repository
git clone https://github.com/yourusername/NOVA.git
cd NOVA

# Install dependencies and setup virtual environment
uv sync

# Run tests to verify the setup
uv run pytest

# Launch NOVA
uv run python src/main.py
```

---

## 🛡️ Security Guidelines

To guarantee user safety, the **Action Router** enforces the following rules:
1. **No Destructive Commands**: Deletions, shutdowns, registry edits, or shell command executions must receive explicit user approval through the UI before running.
2. **Permission Declaration**: All plugins must declare needed permissions in their metadata; permissions are verified prior to execution.
3. **Local-First Processing**: Sensitive operations, speech synthesis/recognition, and memory indices default to local storage.

---

## 📄 License

This project is open-source and licensed under the MIT License.
