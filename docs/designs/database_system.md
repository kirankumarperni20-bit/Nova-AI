# Subsystem Design Document — SQLite Database & Episodic Memory Layer

---

## 1. Feature Overview

The **SQLite Database & Episodic Memory Layer** is responsible for structured long-term persistence of conversations, user messages, execution audit logs, and key-value user preferences. By utilizing SQLite with transactional safety controls, it serves as the transactional engine for episodic query lookups, plan logging, and historical context window extraction.

---

## 2. Functional Requirements

- **FR-1**: Initialize the SQLite database file at startup, creating folders and tables if missing.
- **FR-2**: Provide database migration and schema update scripts.
- **FR-3**: Create, read, update, and delete (CRUD) operations for `conversations` (session grouping) and `messages` (chronological entries).
- **FR-4**: Log steps of planning executions in `execution_logs` with statuses, duration, and error codes.
- **FR-5**: Read, write, and list key-value variables inside the `user_preferences` table.
- **FR-6**: Support transactional rolling and rollback operations.

---

## 3. Non-Functional Requirements

- **NFR-1 (Thread Safety)**: Support thread-safe connections in multi-threaded environments, preventing SQLite locked exceptions.
- **NFR-2 (Latency)**: Message writes and updates must complete in under $8\text{ms}$ to prevent execution thread blocks.
- **NFR-3 (Data Integrity)**: SQLite must run in WAL (Write-Ahead Logging) mode to optimize concurrency and crash survival.
- **NFR-4 (Local Privacy)**: Database files reside entirely locally at the path configured by `ConfigManager` (default: `data/nova.sqlite`).

---

## 4. User Flow

```
   [Active User Command]
             │
             ▼ (Processed through Intent/Planner)
    [Message Repository] ──► Writes to SQLite (messages table)
             │
             ▼ (Action Router executes plans)
   [Execution Logs Rep]  ──► Logs step starts/finishes (execution_logs)
             │
             ▼ (Application queries context)
   [Message Repository] ──► Loads top 20 oldest items in active conversation
```

---

## 5. Architecture

The Database module operates across the Domain, Application, and Infrastructure layers of the Clean Architecture.

```
+-------------------------------------------------------------+
|                     Domain Layer (Interfaces)               |
|  - IMessageRepository, IConversationRepository              |
|  - IExecutionLogRepository, IPreferenceRepository           |
+------------------------------▲------------------------------+
                               │
+------------------------------┴------------------------------+
|                     Core Application Layer                  |
|  - ConversationManager (Orchestrates queries & models)       |
+------------------------------┬------------------------------+
                               │
+------------------------------▼------------------------------+
|                     Infrastructure Layer                    |
|  - SQLiteConnectionManager (Manages single/pooled handles)  |
|  - SQLite repositories implementing Domain contracts        |
+-------------------------------------------------------------+
```

---

## 6. Folder Structure

```
src/nova/infrastructure/database/
├── __init__.py
├── connection.py      # SQLite connection and WAL settings
└── repositories.py    # Concrete SQLite repo implementations (Message, Log)
```

---

## 7. Classes

### `SQLiteConnectionManager`
Handles the database connection lifecycle, executing WAL statements, and providing cursor context managers.

### `SQLiteMessageRepository`
Implements message persistence, handling serialization of database queries to clean model entities.

### `SQLiteConversationRepository`
Manages conversation creation, metadata updates, and summary persistence.

### `SQLiteExecutionLogRepository`
Logs individual plan steps for audit and self-correction checks.

---

## 8. Interfaces

Exposed in the Domain layer (`src/nova/domain/memory_interfaces.py`):

```python
from abc import ABC, abstractmethod
from typing import List, Optional
from nova.domain.entities import Message, Conversation, ExecutionLog

class IMessageRepository(ABC):
    @abstractmethod
    def save(self, message: Message) -> None: pass
    @abstractmethod
    def get_by_conversation(self, conversation_id: str, limit: int = 50) -> List[Message]: pass

class IConversationRepository(ABC):
    @abstractmethod
    def save(self, conversation: Conversation) -> None: pass
    @abstractmethod
    def get(self, conversation_id: str) -> Optional[Conversation]: pass
    @abstractmethod
    def list_all(self) -> List[Conversation]: pass
    @abstractmethod
    def delete(self, conversation_id: str) -> None: pass
```

---

## 9. Dependencies

- **sqlite3** (Python Standard Library): Database driver.
- **pydantic** (Domain model validation).

---

## 10. Risks & Mitigations

### Risk A: SQLite locked database error
- *Description*: Python threads running automation steps, logging metrics, and writing conversations concurrently might lock the database file.
- *Mitigation*: Enable Write-Ahead Logging (`PRAGMA journal_mode=WAL`), set busy timeouts to $5000\text{ms}$ (`PRAGMA busy_timeout=5000`), and enforce thread-local connection caches.

---

## 11. Security Considerations

- Database paths must be secured via Windows permissions.
- SQL operations must *always* use parameterized queries (e.g. `execute("INSERT INTO Table VALUES (?, ?)", params)`) to completely prevent SQL injection attacks.

---

## 12. Performance Considerations

- **Write-Ahead Logging**: Increases write speeds, supporting concurrent reads during active writes.
- **Indexing**: Add indices to `messages.conversation_id` and `execution_logs.timestamp` to maintain sub-millisecond lookups.

---

## 13. Logging Strategy

- Log database initializations, schema upgrades, transaction rollbacks, and operational errors.
- Never log user-sensitive preference values or message contents to plaintext files.

---

## 14. Error Handling Strategy

- Wrap all SQL operations in try-except blocks. Catch `sqlite3.Error` subtypes, log critical warnings, trigger rollbacks for active transaction cursors, and throw custom domain exceptions like `DatabaseException`.

---

## 15. Testing Strategy

- **Unit Tests**: Test repository methods using in-memory databases (`:memory:`).
- **Integration Tests**: Verify database migrations, path creation, file lock survival, and data persistence under multithreaded loads.

---

## 16. Future Improvements

- Add database compression scripts to archive old logs.
- Provide PostgreSQL support if multi-user configurations are needed.

---

## 17. Estimated Complexity

- **Rating**: **Low-Medium**
- **Justification**: Uses standard SQLite libraries, but requires careful context-manager code to guarantee cleanup.

---

## 18. API Design

```python
class SQLiteConnectionManager:
    def __init__(self, db_path: str) -> None: ...
    def get_connection(self) -> sqlite3.Connection: ...
    def initialize_schema(self) -> None: ...
```

---

## 19. Configuration Requirements

Database configuration keys in `defaults.yaml`:
```yaml
database:
  db_path: "data/nova.sqlite"
```

---

## 20. Acceptance Criteria

- **AC-1**: Creating a new conversation generates a record in the database.
- **AC-2**: Injecting inputs containing SQL characters (e.g., `' OR '1'='1`) does not alter SQL schemas or query logics.
- **AC-3**: Simultaneous thread insertions do not raise locked exceptions.
- **AC-4**: Deleting a conversation cascades deletion to all child messages.
