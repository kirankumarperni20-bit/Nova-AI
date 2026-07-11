import unittest
import os
from nova.infrastructure.database.connection import SQLiteConnectionManager
from nova.infrastructure.database.vector_store import VectorStore
from tests.mocks.mock_embedder import MockEmbedder

class TestVectorStore(unittest.TestCase):
    def setUp(self):
        self.test_db_path = "tests/unit/test_vector_store.sqlite"
        # Reset testing file
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except Exception:
                pass

        # Set up SQLite Connection and Mock Embedder
        self.connection_manager = SQLiteConnectionManager(db_path=self.test_db_path)
        self.embedder = MockEmbedder()
        self.vector_store = VectorStore(self.connection_manager, self.embedder)

    def tearDown(self):
        # Cleanup database and journal files
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except Exception:
                pass
            for ext in ["-wal", "-shm", "-journal"]:
                journal = f"{self.test_db_path}{ext}"
                if os.path.exists(journal):
                    try:
                        os.remove(journal)
                    except Exception:
                        pass

    def test_add_and_search_vector_similarity(self):
        # Add diverse semantic facts
        self.vector_store.add_memory(
            content="I store my coding projects and workspace in C:/Users/Desktop/WEB APPS",
            category="workspace_path",
            metadata={"user": "perni"}
        )
        self.vector_store.add_memory(
            content="My Python test files run using pytest and coverage parameters",
            category="code_rules",
            metadata={"priority": "high"}
        )
        self.vector_store.add_memory(
            content="Preferred layout is dark theme for desktop views",
            category="ui_preferences",
            metadata={"theme": "dark"}
        )

        # 1. Search for workspace folder
        # 'workspace' keyword maps to dimension 0 in MockEmbedder
        results = self.vector_store.search_memories(query="find my workspace folder", limit=2)
        self.assertGreater(len(results), 0)
        # The workspace fact must rank first (highest similarity score)
        self.assertIn("projects and workspace", results[0][0])
        # Score must be very high (approaching 1.0 due to normalization dot product)
        self.assertGreater(results[0][1], 0.8)

        # 2. Search for code rules
        results_code = self.vector_store.search_memories(query="python code styling", limit=2)
        self.assertGreater(len(results_code), 0)
        self.assertIn("Python test files", results_code[0][0])

    def test_search_with_category_filter(self):
        self.vector_store.add_memory("Project folder C:/code", category="app_path")
        self.vector_store.add_memory("Python uses snake_case conventions", category="style_guide")

        # Search query matching both keywords, but filtering strictly by category
        results = self.vector_store.search_memories(
            query="Python project conventions",
            limit=5,
            category="style_guide"
        )
        self.assertEqual(len(results), 1)
        self.assertIn("snake_case", results[0][0])

        # Verify search with empty result filters
        results_empty = self.vector_store.search_memories(
            query="Python project conventions",
            limit=5,
            category="non_existent"
        )
        self.assertEqual(len(results_empty), 0)

    def test_delete_memory(self):
        # Add memory and fetch ID
        self.vector_store.add_memory("Temporary facts to forget", category="temp")
        
        # Verify it exists
        results_before = self.vector_store.search_memories("facts to forget")
        self.assertEqual(len(results_before), 1)
        
        # Query ID to delete
        conn = self.connection_manager.get_connection()
        row = conn.execute("SELECT id FROM semantic_memories LIMIT 1").fetchone()
        memory_id = row["id"]
        conn.close()

        # Delete
        self.vector_store.delete_memory(memory_id)

        # Verify it is deleted
        results_after = self.vector_store.search_memories("facts to forget")
        self.assertEqual(len(results_after), 0)

if __name__ == "__main__":
    unittest.main()
