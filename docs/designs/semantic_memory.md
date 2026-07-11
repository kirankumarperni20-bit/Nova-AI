# Subsystem Design Document — Local Semantic Vector Memory

---

## 1. Feature Overview

The **Local Semantic Vector Memory Subsystem** enables NOVA to learn and recall user facts, application preferences, custom shortcuts, and workflow structures using local natural language semantic search. By utilizing `sentence-transformers` to generate text embeddings locally on the CPU, and storing float arrays as binary BLOBs inside SQLite (or a fast local index), NOVA achieves offline-first vector searches without relying on cloud APIs.

---

## 2. Functional Requirements

- **FR-1**: Expose a vector indexing API to add, update, delete, and query facts.
- **FR-2**: Dynamically load `sentence-transformers/all-MiniLM-L6-v2` locally from AppData on startup.
- **FR-3**: Encode text strings into 384-dimensional float arrays.
- **FR-4**: Save the encoded float array as a binary BLOB alongside original text, categories, and creation timestamps in SQLite.
- **FR-5**: Perform local Cosine Similarity calculations to return the top $K$ most semantically relevant facts for a user query.
- **FR-6**: Support semantic lookup metadata filtering (e.g. query only within category="app_path").

---

## 3. Non-Functional Requirements

- **NFR-1 (Privacy)**: No raw text or generated vectors may be sent to third-party embedding servers by default.
- **NFR-2 (Accuracy)**: Similarity lookups must locate relevant facts even if phrasing differs slightly (e.g., query `"Python directory"` matches `"I store my coding workspace in C:/Users/perni/Desktop/WEB APPS"`).
- **NFR-3 (Isolation)**: Heavy neural model load times must not block CLI or GUI boot loops.
- **NFR-4 (Resource Cap)**: Memory footprint of the active sentence-transformer model in CPU RAM must not exceed $150\text{ MB}$.

---

## 4. User Flow

```
   [User input: "Remember that my code is in folder X"]
                          │
                          ▼ (Intent matches command)
    [Semantic Memory] ──► Encodes text via Sentence-Transformers
                          │
                          ▼
    [SQLite Repository] ──► Saves text + 384-dim BLOB to semantic_memories
                          │
   [Query: "Where did I save my project coding files?"]
                          │
                          ▼ (Intent: Search memory)
    [Semantic Memory] ──► Encodes query ──► Calculates Cosine Similarity
                          │
                          ▼
    [System prompt] ◄─── Returns: "My code is in folder X" (Injected context)
```

---

## 5. Architecture

The Vector Memory subsystem is structured to decouple the concrete embedding model (e.g. PyTorch/ONNX/Transformers) from the Core.

```
+-------------------------------------------------------------+
|                     Domain Layer (Interfaces)               |
|  - ISemanticMemoryStore                                     |
+------------------------------▲------------------------------+
                               │
+------------------------------┴------------------------------+
|                     Core Application Layer                  |
|  - SemanticMemoryService (Decides when to search or save)   |
+------------------------------┬------------------------------+
                               │
+------------------------------▼------------------------------+
|                     Infrastructure Layer                    |
|  - SentenceTransformerEmbedder (Spawns PyTorch/CPU models)  |
|  - SQLiteVectorRepository (Reads BLOB float arrays)        |
+-------------------------------------------------------------+
```

---

## 6. Folder Structure

```
src/nova/infrastructure/database/
├── __init__.py
├── vector_store.py    # Local Vector Database & Cosine Similarity logic
└── embedder.py        # Sentence-Transformer offline model wrapper
tests/mocks/
└── mock_embedder.py   # Mock embedder that generates random vectors for tests
```

---

## 7. Classes

### `SentenceTransformerEmbedder`
Wraps the offline model. Handles asset loading, thread caching, and single-pass text array vectorizations.

### `SQLiteVectorRepository`
Performs SELECT/INSERT transactions on binary vector BLOB tables.

### `VectorStore`
Coordinates `SentenceTransformerEmbedder` and `SQLiteVectorRepository` to provide high-level similarity query methods.

---

## 8. Interfaces

Exposed in the Domain layer (`src/nova/domain/vector_interface.py`):

```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple

class ISemanticMemoryStore(ABC):
    @abstractmethod
    def add_memory(self, content: str, category: str, metadata: Dict[str, Any]) -> None:
        """Encode text content and write to the vector repository."""
        pass

    @abstractmethod
    def search_memories(self, query: str, limit: int = 5, category: Optional[str] = None) -> List[Tuple[str, float]]:
        """
        Encode query, query stored vectors, calculate similarity,
        and return matching strings with similarity scores.
        """
        pass

    @abstractmethod
    def delete_memory(self, memory_id: str) -> None:
        """Remove a memory record by ID."""
        pass
```

---

## 9. Dependencies

- **sentence-transformers** (>=2.5.1): Embeds text.
- **numpy** (>=1.24.0): For fast Cosine Similarity array multiplications.
- **sqlite3** (Python Standard Library): For vector metadata storage.

---

## 10. Risks & Mitigations

### Risk A: PyTorch/SentenceTransformers Load Times
- *Description*: Loading PyTorch weights from disk takes $1.5\text{s}$ to $3\text{s}$ on standard CPUs, which causes GUI freezes if run on the main thread.
- *Mitigation*: Initialize the embedder asynchronously on a background thread. While the model is loading, queue memory operations in-memory.

---

## 11. Security Considerations

- Vectors themselves are mathematical floats, but the associated `content` text stored next to them is readable plaintext. Database access permissions must be protected as detailed in the Security Architecture.
- Sanitized strings must be enforced to prevent memory leak queries.

---

## 12. Performance Considerations

- **Float Array Serialization**: Float arrays are converted to double/float binary buffers via `struct.pack('f' * 384, *vector)` before saving. This keeps databases compact ($1.536\text{ KB}$ per record).
- **In-Memory Calculations**: Cosine similarity is computed in NumPy:
  $$\text{Similarity} = \frac{\mathbf{A} \cdot \mathbf{B}}{\|\mathbf{A}\| \|\mathbf{B}\|}$$
  This is extremely fast for dataset sizes under $10,000$ entries, executing in $<2\text{ms}$.

---

## 13. Logging Strategy

- Log model boot durations, vector counts, database sizes, and query execution times.
- Never write search queries or returned match texts inside log files.

---

## 14. Error Handling Strategy

- If the offline model file is missing or corrupted on disk, catch the exception, delete the corrupt weights directory, re-download the model, and alert the user via log events.

---

## 15. Testing Strategy

- **Unit Tests**: Mock `SentenceTransformerEmbedder` to generate pseudo-vectors statically without requiring torch or neural libraries (preventing network downloads during testing).
- **Integration Tests**: Verify model loader downloads weights cleanly to the local directory, encodes actual strings, and returns correct semantic relevance outputs.

---

## 16. Future Improvements

- Migrate to `sqlite-vss` extension bindings when datasets grow large, moving cosine calculations entirely inside database indexes.

---

## 17. Estimated Complexity

- **Rating**: **Medium**
- **Justification**: Incorporating PyTorch/Transformers requires careful multithreading so it doesn't impact startup loops.

---

## 18. API Design

```python
class VectorStore(ISemanticMemoryStore):
    def __init__(self, connection_manager: Any, embedder: Any) -> None: ...
    def add_memory(self, content: str, category: str, metadata: dict = None) -> None: ...
    def search_memories(self, query: str, limit: int = 5, category: str = None) -> list[tuple[str, float]]: ...
```

---

## 19. Configuration Requirements

YAML settings inside `defaults.yaml`:
```yaml
ai:
  embedding_model: "all-MiniLM-L6-v2"
  models_cache_directory: "data/models/"
```

---

## 20. Acceptance Criteria

- **AC-1**: Adding a fact generates a record in the `semantic_memories` table with a valid binary BLOB.
- **AC-2**: Querying `"code folder"` returns the fact `"My Python workspace is located in C:/Users/Desktop/WEB APPS"` as the highest scoring match.
- **AC-3**: Querying offline behaves correctly, bypassing all external HTTP network requests.
- **AC-4**: Semantic memory searches complete in under $5\text{ms}$.
