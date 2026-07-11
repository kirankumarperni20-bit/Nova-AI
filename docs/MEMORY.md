# Memory System & Database API — NOVA

NOVA manages user memory, conversation history, plan logging, and semantic preferences locally on disk. The system uses a two-part storage strategy: SQLite for relational episodic records and binary BLOB vector arrays for local semantic lookup capabilities.

---

## 🏛️ Memory Architecture Layers

```
  +-------------------------------------------------------------+
  |                   Domain Layer (Interfaces)                 |
  |  - IMessageRepository, IConversationRepository, etc.       |
  |  - IVectorStore                                             |
  +------------------------------▲------------------------------+
                                 │
  +------------------------------┴------------------------------+
  |                 Infrastructure Layer (SQLite)               |
  |  - SQLiteConnectionManager                                  |
  |  - SQLite repositories (Message, Conversation, Log, Pref)   |
  |  - VectorStore (Binary BLOBs, NumPy Dot Product similarity) |
  |  - SentenceTransformerEmbedder (all-MiniLM-L6-v2 CPU engine) |
  +-------------------------------------------------------------+
```

---

## 🗄️ Database Schemas

NOVA automatically builds the following tables and indexes on startup:

### 1. Episodic & Preferences Schema
```sql
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL,
    summary TEXT
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS execution_logs (
    id TEXT PRIMARY KEY,
    step_name TEXT NOT NULL,
    plugin_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('success', 'failed', 'pending')),
    duration_ms INTEGER NOT NULL,
    error_message TEXT,
    timestamp TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS user_preferences (
    pref_key TEXT PRIMARY KEY,
    pref_value TEXT NOT NULL,
    updated_at TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_convo ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON execution_logs(timestamp);
```

### 2. Semantic Vector Schema
```sql
CREATE TABLE IF NOT EXISTS semantic_memories (
    id TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding BLOB NOT NULL, -- Compressed float32 binary buffer (384 floats = 1536 bytes)
    metadata TEXT,           -- JSON string containing extra context
    created_at TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_memories_category ON semantic_memories(category);
```

---

## 💻 Developer Usage Guide

### 1. Connection & Schema Setup
```python
from nova.infrastructure.database.connection import SQLiteConnectionManager

# Setup manager
db_mgr = SQLiteConnectionManager(db_path="data/nova.sqlite")
db_mgr.initialize_schema()  # Verifies and creates tables
```

### 2. Relational Message Logging
```python
from uuid import uuid4
from datetime import datetime
from nova.domain.entities import Conversation, Message
from nova.infrastructure.database.repositories import (
    SQLiteConversationRepository,
    SQLiteMessageRepository
)

convo_repo = SQLiteConversationRepository(db_mgr)
msg_repo = SQLiteMessageRepository(db_mgr)

# Create a conversation
convo_id = str(uuid4())
convo_repo.save(Conversation(id=convo_id, title="Main Loop Chat"))

# Save message
msg_repo.save(Message(
    id=str(uuid4()),
    conversation_id=convo_id,
    role="user",
    content="Find my python files."
))
```

### 3. Local Semantic Vector Store (RAG)
To remember user facts locally, use the `VectorStore` coordinate class injected with the embedder.

```python
from nova.infrastructure.database.vector_store import VectorStore
from nova.infrastructure.database.embedder import SentenceTransformerEmbedder

# 1. Instantiate the local CPU embedder (downloads weights to data/models on demand)
embedder = SentenceTransformerEmbedder()
embedder.load_model()

# 2. Bind to database Vector Store
vector_db = VectorStore(db_mgr, embedder)

# 3. Add facts to long-term memory
vector_db.add_memory(
    content="I store my coding projects and workspace in C:/Users/Desktop/WEB APPS",
    category="workspace_path",
    metadata={"user": "admin"}
)

# 4. Search memories semantically
# Query: "Where is my project workspace?"
# returns matching strings sorted by cosine similarity
matches = vector_db.search_memories(query="project workspace directory", limit=3)
for text, score in matches:
    print(f"Match: '{text}' (Similarity: {score:.4f})")
```

---

## 🛡️ Performance & Thread Safety Pragmas

1. **Write-Ahead Logging (WAL)**: `PRAGMA journal_mode = WAL;` — Promotes high concurrency, allowing concurrent readers to query conversation logs while writes are occurring.
2. **Busy Timeout**: `PRAGMA busy_timeout = 5000;` — Threads wait up to $5000\text{ms}$ if database file locks occur.
3. **Array Compression**: Vectors are converted to standard binary buffers via `vector.tobytes()` and reconstructed using `np.frombuffer(blob, dtype=np.float32)`.
