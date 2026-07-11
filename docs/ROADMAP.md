# Product Roadmap — NOVA

This roadmap outlines the milestones and releases for NOVA, charting its path from a local command router to an autonomous AI Operating Layer for Windows 11.

---

## 🗺️ Roadmap Overview

```
┌────────────────────────┐     ┌────────────────────────┐     ┌────────────────────────┐
│  Phase 1: Foundation   ├────>│   Phase 2: Cognitive   ├────>│   Phase 3: GUI & API   │
│  - Folder Layout       │     │   - AI Planner         │     │   - CustomTkinter UI   │
│  - Config & Logging    │     │   - Action Router      │     │   - FastAPI Server     │
│  - SQLite Database     │     │   - Plugin Discovery   │     │   - App Tray Icon      │
└────────────────────────┘     └────────────────────────┘     └────────────────────────┘
                                                                          │
                                                                          ▼
┌────────────────────────┐     ┌────────────────────────┐     ┌────────────────────────┐
│  Phase 5: Voice & Opt  │<────│  Phase 4: Automation   │<────┘                        │
│  - Wake Word Listener  │     │   - pywin32 & pykeyboard│                             │
│  - Whisper (STT)       │     │   - Playwright Engine  │                             │
│  - Piper (TTS)         │     │   - Vision & OCR MSS   │                             │
└────────────────────────┘     └────────────────────────┘                             │
```

---

## 🛠️ Phases & Deliverables

### Phase 1: Core Foundation & Configuration
**Goal**: Establish project plumbing, logging, database connections, and workspace rules.
- [x] Initial folder structure and repository configuration.
- [x] Architecture design documentation and plugin specifications.
- [ ] Centralized logging subsystem with file rotation and process tags.
- [ ] SQLite schema setup, transactional adapters, and database initialization.
- **Verification Gate**: `pytest tests/unit/core` successfully verifies log generation, database creation, and config parsing.

---

### Phase 2: Cognitive Engine & Plugin Loader
**Goal**: Design intent processing, the dynamic plugin loader, and the plan execution loop.
- [ ] Base plugin definitions, schema models, and permission verification interfaces.
- [ ] Dynamic plugin loader (`importlib` scanner and manifest checker).
- [ ] Structured JSON Planner component integrated with local/cloud LLMs.
- [ ] Action Router including safety confirmation queues and execution logs database storage.
- **Verification Gate**: Mock plugins dynamically load, register, and a mock plan is successfully routed, verified, and executed.

---

### Phase 3: GUI Shell & Local APIs
**Goal**: Create a beautiful, responsive user interface and backend WebSocket host.
- [ ] Modern dark-themed dashboard using CustomTkinter.
- [ ] System tray integration (allowing NOVA to run in the background).
- [ ] FastAPI host running local loopback endpoints (`127.0.0.1`).
- [ ] WebSocket channel syncing GUI state with backend router events.
- **Verification Gate**: Running `main.py` opens a GUI dashboard, connects to the local API socket, and streams logs in real-time.

---

### Phase 4: Automation & Visual Sensing
**Goal**: Allow NOVA to interact with Windows, read files, automate browsers, and capture screen states.
- [ ] Operating system automation library (window switching, mouse emulation via PyAutoGUI, shell executions with confirmation).
- [ ] Playwright browser manager plugin supporting headless and headful modes.
- [ ] Screen capture module utilizing MSS (fast screenshots) combined with OpenCV and OCR (PaddleOCR) for screen understanding.
- **Verification Gate**: Integration tests successfully launch Chrome, navigate to a page, extract text, and locate coordinates of a target element on screen.

---

### Phase 5: Voice Interfaces & Advanced Optimization
**Goal**: Enable hands-free voice control and zero-latency synthesis/wake word detection.
- [ ] Setup `openwakeword` engine for background audio monitoring.
- [ ] Integrate local `faster-whisper` for speech-to-text processing.
- [ ] Integrate `piper` for lightweight, human-like voice synthesis.
- [ ] End-to-end user evaluation of latency, plan accuracy, and memory retention.
- **Verification Gate**: Saying "Hey Nova" activates transcription, triggers a plan, executes it, and synthesizes the response in under 2 seconds.
