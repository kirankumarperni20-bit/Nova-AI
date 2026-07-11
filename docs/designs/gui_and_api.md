# Subsystem Design Document — Desktop GUI Shell & Local API

---

## 1. Feature Overview

The **Desktop GUI Shell & Local API Subsystem** provides the interface layer of NOVA. It comprises a modern, styled dark-mode desktop dashboard built on CustomTkinter and a background FastAPI loopback server. These two interfaces are synced using local WebSockets, letting user clients, browser add-ons, or voice monitors stream logs, check statuses, approve actions, and trigger planning workflows.

---

## 2. Functional Requirements

- **FR-1**: Expose local loopback REST endpoints (`127.0.0.1:8000`) to query status, load configs, and submit prompts.
- **FR-2**: Provide a WebSocket endpoint `/ws` to stream log trails and status changes to connected dashboard clients in real-time.
- **FR-3**: Render a CustomTkinter dashboard containing status metrics, a conversation console, and setting adjusters.
- **FR-4**: Implement a safety confirmation modal dialog in the UI that pops up and intercepts execution when dangerous actions are flagged.
- **FR-5**: Run Uvicorn/FastAPI in a background thread while CustomTkinter runs on the main thread to avoid GUI thread locking.

---

## 3. Non-Functional Requirements

- **NFR-1 (Responsive GUI)**: The CustomTkinter interface must run at $60\text{ fps}$, completely free of lag or pauses during backend calculations.
- **NFR-2 (Local Host Lock)**: FastAPI services must bind exclusively to `127.0.0.1` (localhost) to prevent external network nodes from triggering local OS automation calls.
- **NFR-3 (State Sync)**: UI visual indicators (e.g. status bulb, active progress bar) must update within $50\text{ms}$ of receiving WebSocket events.

---

## 4. User Flow

```
User launches main.py
        │
        ├──────────────────────────────────────┐
        ▼ (Main Thread)                        ▼ (Background Thread)
[CustomTkinter GUI Window]              [FastAPI / Uvicorn Server]
        │                                      │
        ▼ (Connects)                           │
[Local WebSocket Client] ◄────────[WS Link]──► [Local WebSocket Endpoint]
        │                                      │
        │ (Reads active status logs)           │ (Streams events from Event Bus)
        ▼                                      ▼
[GUI Console Updates]                  [Process Orchestrations]
```

---

## 5. Architecture

The presentation layer is decoupled: the CustomTkinter GUI acts as a frontend client communicating with the backend FastAPI service over WebSockets.

```
+-------------------------------------------------------------+
|                     Presentation Layer (Frontend)           |
|  - CustomTkinter Dashboard Window                           |
|  - WebSocket Client Connection Manager                      |
+------------------------------▲------------------------------+
                               │ (WebSockets / HTTP)
+------------------------------▼------------------------------+
|                     Presentation Layer (Backend Host)       |
|  - FastAPI Server & Uvicorn Runner                          |
|  - HTTP Router / WebSocket Ingest Router                    |
+------------------------------┬------------------------------+
                               │
+------------------------------▼------------------------------+
|                     Application Core Layer                  |
|  - ActionRouter, Event Bus, ConfigManager                   |
+-------------------------------------------------------------+
```

---

## 6. Folder Structure

```
src/nova/presentation/
├── __init__.py
├── api/
│   ├── __init__.py
│   └── server.py      # FastAPI server & route handlers
└── gui/
    ├── __init__.py
    └── dashboard.py   # CustomTkinter frame widgets & event clients
```

---

## 7. Classes

### `APIServer`
Manages the FastAPI application instantiation, registers HTTP route endpoints, and controls the background Uvicorn server thread.

### `DashboardApp`
Subclasses `customtkinter.CTk`. Boots the UI shell, creates grid panels, and initializes the Tkinter mainloop.

### `WebSocketClient`
Runs on a background thread inside the GUI process. Reads state payloads from the WebSocket socket and schedules Tkinter thread-safe callbacks to update UI widgets.

---

## 8. Interfaces

Interfaces are managed via API route definitions and WebSocket schemas.

---

## 9. Dependencies

- **customtkinter** (>=5.2.2): UI frame widgets.
- **fastapi** (>=0.110.0): REST and WS API routers.
- **uvicorn** (>=0.28.0): Web server execution engine.
- **websockets** (WebSocket client connectivity).

---

## 10. Risks & Mitigations

### Risk A: Tkinter Thread Crash
- *Description*: Tkinter is not thread-safe. Calling widget updates (e.g. `label.configure(...)`) directly from background socket threads will cause random memory crashes.
- *Mitigation*: Background threads must queue GUI updates using Tkinter's thread-safe `.after(0, callback)` method, directing execution back to the main GUI thread.

---

## 11. Security Considerations

- **CORS Constraints**: Restrict CORS origins to localhost to block malicious web pages in the browser from sending CSRF queries to the local automation endpoint.
- **DACL Tray indicator**: Ensure screen captures or automation activities activate high-visibility status icons in the desktop tray.

---

## 12. Performance Considerations

- Keep WebSocket JSON payloads small. Heavy log transfers must be truncated to prevent parsing overheads from lagging the GUI loop.

---

## 13. Logging Strategy

- Log server start events, WebSocket connections, client disconnects, and route access violations.

---

## 14. Error Handling Strategy

- Catch connection errors on WebSocket startup (e.g. if the API server hasn't finished booting yet). Implement an automatic retry handler with exponential delays.

---

## 15. Testing Strategy

- **Unit Tests**:
  - Test FastAPI endpoints using `fastapi.testclient.TestClient`.
  - Verify WebSocket endpoint routes connect and echo payload frames.
- **Manual Verification Checklist**:
  - Verify closing the GUI window triggers background API server termination and exits clean.

---

## 16. Future Improvements

- Create a browser extension (Chrome/Edge) connecting to the local WebSocket, letting users trigger NOVA on active web pages directly.

---

## 17. Estimated Complexity

- **Rating**: **Medium-High**
- **Justification**: Synchronizing FastAPI endpoints and CustomTkinter main loops asynchronously without thread collisions requires clean concurrency controls.

---

## 18. API Design

### HTTP Endpoints:
- `POST /api/prompt`: Submit a natural language command. Request: `{"text": str}`. Response: `{"success": bool, "response": str}`.
- `GET /api/status`: Query active FSM state. Response: `{"state": str, "memory_count": int}`.

### WebSocket Endpoint:
- `WS /ws`: Real-time JSON stream. Payload structure: `{"topic": str, "data": dict}`.

---

## 19. Configuration Requirements

YAML settings inside `defaults.yaml`:
```yaml
presentation:
  api_host: "127.0.0.1"
  api_port: 8000
  gui_width: 800
  gui_height: 600
```

---

## 20. Acceptance Criteria

- **AC-1**: Running `main.py` opens the GUI window and initializes the API server in under $200\text{ms}$.
- **AC-2**: Submitting a query to `POST /api/prompt` routes intent and returns the parsed result.
- **AC-3**: Events published in the core backend are received by the WebSocket client and update the GUI log viewer.
- **AC-4**: Exiting the GUI window closes the Uvicorn server thread and terminates the OS process with code 0.
