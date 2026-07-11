import sqlite3
import json
from uuid import uuid4
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional
import numpy as np
from loguru import logger

from nova.domain.vector_interface import IVectorStore
from nova.infrastructure.database.connection import SQLiteConnectionManager

class VectorStore(IVectorStore):
    """
    Local Vector Database executing calculations on SQLite binary BLOBs.
    Decoupled from model frameworks, accepts any object matching the encode API.
    """

    def __init__(self, connection_manager: SQLiteConnectionManager, embedder: Any) -> None:
        self.mgr = connection_manager
        self.embedder = embedder
        self._initialize_vector_table()

    def _initialize_vector_table(self) -> None:
        """Create the semantic vector table if missing in the database file."""
        sql = """
        CREATE TABLE IF NOT EXISTS semantic_memories (
            id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            content TEXT NOT NULL,
            embedding BLOB NOT NULL,
            metadata TEXT,
            created_at TIMESTAMP NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_memories_category ON semantic_memories(category);
        """
        conn = self.mgr.get_connection()
        try:
            with conn:
                conn.executescript(sql)
            logger.info("Semantic memory database tables verified.")
        except sqlite3.Error as e:
            logger.error(f"Failed to create semantic memory tables: {e}")
            raise
        finally:
            conn.close()

    def add_memory(
        self,
        content: str,
        category: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Synthesize text, compress vector to bytes, and insert record.
        """
        if not content.strip():
            return

        # 1. Encode text using sentence-transformers / mock
        vector = self.embedder.encode(content)
        # Convert float32 array directly to raw bytes
        vector_bytes = vector.tobytes()

        # 2. Serialize metadata dictionary to JSON string
        meta_str = json.dumps(metadata or {})
        memory_id = str(uuid4())

        sql = """
        INSERT INTO semantic_memories (id, category, content, embedding, metadata, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        conn = self.mgr.get_connection()
        try:
            with conn:
                conn.execute(
                    sql,
                    (
                        memory_id,
                        category.strip().lower(),
                        content.strip(),
                        vector_bytes,
                        meta_str,
                        datetime.now().isoformat()
                    )
                )
            logger.debug(f"Saved semantic memory '{memory_id}' under category '{category}'.")
        except sqlite3.Error as e:
            logger.error(f"Failed to save semantic memory: {e}")
            raise
        finally:
            conn.close()

    def search_memories(
        self,
        query: str,
        limit: int = 5,
        category: Optional[str] = None
    ) -> List[Tuple[str, float]]:
        """
        Encode query, perform in-memory Dot Product math, and return matched strings.
        """
        if not query.strip():
            return []

        # 1. Encode the search query
        query_vector = self.embedder.encode(query)

        # 2. Fetch target candidate memories
        if category:
            sql = "SELECT id, content, embedding FROM semantic_memories WHERE category = ?"
            params = (category.strip().lower(),)
        else:
            sql = "SELECT id, content, embedding FROM semantic_memories"
            params = ()

        conn = self.mgr.get_connection()
        candidates: List[Tuple[str, np.ndarray]] = []
        try:
            cursor = conn.execute(sql, params)
            for row in cursor.fetchall():
                # Reconstitute 384 float32 vector array from binary BLOB
                db_vector = np.frombuffer(row["embedding"], dtype=np.float32)
                candidates.append((row["content"], db_vector))
        except sqlite3.Error as e:
            logger.error(f"Failed to query candidates for similarity search: {e}")
            raise
        finally:
            conn.close()

        if not candidates:
            return []

        # 3. Calculate Dot Product similarity (equivalent to Cosine Similarity on normalized vectors)
        results: List[Tuple[str, float]] = []
        for content, db_vector in candidates:
            # Check length to prevent dimension misalignment errors
            if len(db_vector) == len(query_vector):
                similarity = float(np.dot(query_vector, db_vector))
                results.append((content, similarity))

        # 4. Sort by score descending and truncate to limit
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]

    def delete_memory(self, memory_id: str) -> None:
        sql = "DELETE FROM semantic_memories WHERE id = ?"
        conn = self.mgr.get_connection()
        try:
            with conn:
                conn.execute(sql, (memory_id,))
            logger.debug(f"Deleted semantic memory '{memory_id}'.")
        except sqlite3.Error as e:
            logger.error(f"Failed to delete semantic memory {memory_id}: {e}")
            raise
        finally:
            conn.close()
