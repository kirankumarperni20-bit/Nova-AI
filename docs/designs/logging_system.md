# Subsystem Design Document — Logging & Telemetry Subsystem

---

## 1. Feature Overview

The **Logging & Telemetry Subsystem** provides unified, structured, and process-safe logging across all NOVA components. Since NOVA runs across multiple operating system processes (GUI Presentation, Core Orchestration, Voice capture/synthesis), the logging system uses an asynchronous, queue-based broker that serializes records from all sub-processes into a single rotating log file on disk while streaming live warnings and errors back to the UI.

---

## 2. Functional Requirements

- **FR-1**: Expose structured logging formats containing timestamp, process ID, thread ID, file/line context, log level, and message.
- **FR-2**: Enable process-safe concurrent writes from the Presentation, Core, and Voice processes without causing file access locks or race conditions.
- **FR-3**: Support log file rotation based on file size ($10\text{ MB}$) and time intervals (daily at midnight), keeping a maximum of 14 backup files.
- **FR-4**: Capture Correlation IDs from events to trace logs across the Event Bus.
- **FR-5**: Automatically scrub sensitive user details (credentials, passwords, API keys) from log messages before writing to disk.
- **FR-6**: Stream warning and error telemetry events to the Central Event Bus to trigger UI status notifications.

---

## 3. Non-Functional Requirements

- **NFR-1 (Latency)**: Logging calls must be asynchronous and non-blocking, completing in under $1\text{ms}$ on the calling thread.
- **NFR-2 (Local Storage)**: Telemetry and log files must remain strictly local, written to `%USERPROFILE%/AppData/Local/NOVA/logs/`.
- **NFR-3 (Process Safety)**: Multi-process log ingestion must not crash if one process becomes unresponsive.
- **NFR-4 (No Dependencies on UI)**: The logging backend must operate independently of the Presentation layer, ensuring database initialization errors are logged even if the GUI fails to launch.

---

## 4. User Flow

```
   [Auxiliary Voice Process]            [Core Orchestration Process]
               │                                      │
               ▼ (Logs voice timeout)                 ▼ (Logs plan starting)
        [Log Queue Client]                      [Log Queue Client]
               │                                      │
               ▼ (Multiprocessing Queue Event)         ▼ (Multiprocessing Queue Event)
     ┌────────────────────────────────────────────────────────┐
     │           Central Core Logging Queue Listener          │
     └──────────────────────────┬─────────────────────────────┘
                                │
                   ┌────────────┴────────────┐
                   ▼ (File Lock Safety)      ▼ (Filter Warning/Error)
             [Local Disk Log]         [Event Bus Telemetry] ──► [UI Notification]
```

---

## 5. Architecture

The Logging module resides in the Core layer. It provides concrete infrastructure handlers (using the `loguru` engine) while exposing generic logging protocols to the Domain and Application layers.

```
+-------------------------------------------------------------+
|                     Domain Layer (Interfaces)               |
|  - ILogger                                                  |
+------------------------------▲------------------------------+
                               │
+------------------------------┴------------------------------+
|                     Core Application Layer                  |
|  - LogQueueBroker (Centralizes Multiprocessing Queue)       |
|  - TelemetryStreamer (Pipes warnings/errors to Event Bus)   |
+------------------------------┬------------------------------+
                               │
+------------------------------▼------------------------------+
|                     Infrastructure Layer                    |
|  - Loguru Logger Wrapper                                    |
|  - Rotational File Handler                                  |
|  - LogScrubber (Pll/Secret masking filters)                 |
+-------------------------------------------------------------+
```

---

## 6. Folder Structure

```
src/nova/core/logging/
├── __init__.py
├── manager.py         # Ingests logs, sets up rotation, manages handlers
├── formatters.py      # Standard console and JSON formats
├── handlers.py        # Inter-process multiprocessing queue handlers
└── filters.py         # Log message secret-scrubbing filters
```

---

## 7. Classes

### `NovaLogger`
The primary logging client exposed to all modules. It captures local thread context and pushes log payloads to the central queue.

### `LogQueueListener`
Runs on a background thread in the primary process. It listens to a `multiprocessing.Queue`, extracts log events sent from auxiliary subprocesses, and writes them sequentially using a single thread handler.

### `LogScrubber`
A text filter that checks log strings against regex patterns (e.g. `API_KEY=[\w-]+`, `Bearer\s\w+`) and replaces them with `[REDACTED]`.

---

## 8. Interfaces

```python
from abc import ABC, abstractmethod
from typing import Any, Dict

class ILogger(ABC):
    @abstractmethod
    def debug(self, message: str, **kwargs: Any) -> None:
        """Log diagnostic information for developers."""
        pass

    @abstractmethod
    def info(self, message: str, **kwargs: Any) -> None:
        """Log key system checkpoints and successes."""
        pass

    @abstractmethod
    def warning(self, message: str, **kwargs: Any) -> None:
        """Log unexpected anomalies that do not block execution."""
        pass

    @abstractmethod
    def error(self, message: str, error: Exception | None = None, **kwargs: Any) -> None:
        """Log critical failures, capturing stack traces and contexts."""
        pass
```

---

## 9. Dependencies

- **loguru** (>=0.7.2): Provides thread-safe, structured, and customizable logging handlers out of the box.
- **multiprocessing**: Python standard library package for managing IPC queues.

---

## 10. Risks & Mitigations

### Risk A: Log Queue Overflow
- *Description*: If a loop generates millions of log lines rapidly, the memory consumption of the `multiprocessing.Queue` could spike, leading to system out-of-memory.
- *Mitigation*: Configure the queue with a maximum capacity (e.g., $10,000$ messages). If the queue is full, log messages are dropped or write directly to standard error (`sys.stderr`) in a synchronous backup block.

### Risk B: Redaction Bypass
- *Description*: Developers might accidentally log object structures or dictionaries containing secrets (e.g. `logger.info("Config values: {x}", x=settings_dict)`).
- *Mitigation*: The `LogScrubber` performs recursive string casting on keyword arguments and parses structured JSON logs for redactions.

---

## 11. Security Considerations

- The `LogScrubber` dynamically loads sensitive keys from the `ConfigManager` and appends them to the active redaction patterns.
- Log directories must have Windows DACL (Discretionary Access Control List) settings configured so that only the local OS user account running NOVA can read the log files.

---

## 12. Performance Considerations

- Pushing log payloads to an in-memory queue takes $<0.1\text{ms}$, separating disk I/O latency completely from execution tasks.
- The `LogQueueListener` thread writes logs in chunks to disk to reduce physical drive writes.

---

## 13. Logging Strategy

- **Self-logging**: If the logging queue itself fails, it falls back to standard file logging using a synchronous file writer.
- **Format**: `%(asctime)s | [PID:%(process)d] | [%(levelname)s] | (%(name)s) - %(message)s`

---

## 14. Error Handling Strategy

- **Disk Full Error**: If a write fails due to `OSError: [Errno 28] No space left on device`, the logger catches the exception, deactivates the file handler, and activates a console handler while publishing a notification to the event bus.
- **Corrupt Logs**: If the active log file is corrupted, it is automatically archived to `.corrupt` and a new file is started.

---

## 15. Testing Strategy

- **Unit Tests**:
  - Assert that logging levels are correctly filtered.
  - Verify that the `LogScrubber` successfully masks keys and tokens.
- **Integration Tests**:
  - Verify that log records pushed from a mock subprocess successfully arrive in the master log file.
  - Verify daily rotation triggers correctly by mocking system timestamps.

---

## 16. Future Improvements

- **Diagnostic Log Viewer**: Add a visual viewer in the Settings panel of the GUI to display real-time logs.
- **Local Metrics Aggregation**: Record system usage metrics (duration of steps, API latencies) into SQLite to produce local diagnostics dashboards.

---

## 17. Estimated Complexity

- **Rating**: **Low-Medium**
- **Justification**: Simple conceptually, but implementing multi-process queue ingestion requires careful IPC synchronization to avoid locks during startup.

---

## 18. API Design

```python
class NovaLogger(ILogger):
    def __init__(self, name: str, queue: Any) -> None:
        self.name = name
        self.queue = queue

    def debug(self, message: str, **kwargs: Any) -> None: ...
    def info(self, message: str, **kwargs: Any) -> None: ...
    def warning(self, message: str, **kwargs: Any) -> None: ...
    def error(self, message: str, error: Exception | None = None, **kwargs: Any) -> None: ...
```

---

## 19. Configuration Requirements

Logging parameters in `defaults.yaml`:
```yaml
logging:
  level: "INFO"
  log_directory: "logs/"
  max_size_mb: 10
  backup_count: 14
  enable_console: true
```

---

## 20. Acceptance Criteria

- **AC-1**: Logging calls do not cause visual lag or frame drops in the CustomTkinter GUI.
- **AC-2**: Logs generated inside the Voice process are written successfully to the single master log file.
- **AC-3**: Secret parameters (such as `AI_API_KEY`) are written as `[REDACTED]` in the log files.
- **AC-4**: A file size exceeding $10\text{MB}$ triggers file rotation, creating `nova.log.1` and keeping the system state intact.
