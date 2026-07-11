import unittest
import os
from datetime import datetime
from nova.domain.entities import Message, Conversation, ExecutionLog
from nova.infrastructure.database.connection import SQLiteConnectionManager
from nova.infrastructure.database.repositories import (
    SQLiteMessageRepository,
    SQLiteConversationRepository,
    SQLiteExecutionLogRepository,
    SQLitePreferenceRepository
)

class TestSQLiteDatabase(unittest.TestCase):
    def setUp(self):
        self.test_db_path = "tests/unit/test_nova.sqlite"
        # Ensure we start with a clean test database file
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except Exception:
                pass
                
        # Initialize connection manager pointing to temporary test file
        self.connection_manager = SQLiteConnectionManager(db_path=self.test_db_path)
        self.connection_manager.initialize_schema()
        
        # Instantiate repositories
        self.convo_repo = SQLiteConversationRepository(self.connection_manager)
        self.msg_repo = SQLiteMessageRepository(self.connection_manager)
        self.log_repo = SQLiteExecutionLogRepository(self.connection_manager)
        self.pref_repo = SQLitePreferenceRepository(self.connection_manager)

    def tearDown(self):
        # Cleanup temporary database files
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except Exception:
                pass
            
            # Clean up SQLite WAL journals as well
            for ext in ["-wal", "-shm", "-journal"]:
                journal_file = f"{self.test_db_path}{ext}"
                if os.path.exists(journal_file):
                    try:
                        os.remove(journal_file)
                    except Exception:
                        pass

    def test_conversation_crud(self):
        convo_id = "convo-1"
        convo = Conversation(
            id=convo_id,
            title="Python Study Group",
            created_at=datetime.now(),
            summary="Planning studies"
        )
        
        # Create
        self.convo_repo.save(convo)
        
        # Read
        retrieved = self.convo_repo.get(convo_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.title, "Python Study Group")
        self.assertEqual(retrieved.summary, "Planning studies")

        # Update
        retrieved.title = "Advanced Python"
        retrieved.summary = "Reviewing GIL and decorators"
        self.convo_repo.save(retrieved)
        
        updated = self.convo_repo.get(convo_id)
        self.assertEqual(updated.title, "Advanced Python")
        self.assertEqual(updated.summary, "Reviewing GIL and decorators")

        # List all
        all_convos = self.convo_repo.list_all()
        self.assertEqual(len(all_convos), 1)

        # Delete
        self.convo_repo.delete(convo_id)
        self.assertIsNone(self.convo_repo.get(convo_id))

    def test_message_crud_and_cascade_delete(self):
        convo_id = "convo-2"
        convo = Conversation(id=convo_id, title="Test Conversational Message Flow")
        self.convo_repo.save(convo)

        msg1 = Message(id="msg-1", conversation_id=convo_id, role="user", content="Hello NOVA", timestamp=datetime.now())
        msg2 = Message(id="msg-2", conversation_id=convo_id, role="assistant", content="Hi User", timestamp=datetime.now())
        
        self.msg_repo.save(msg1)
        self.msg_repo.save(msg2)

        # Retrieve messages
        history = self.msg_repo.get_by_conversation(convo_id)
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0].content, "Hello NOVA")
        self.assertEqual(history[1].content, "Hi User")

        # Verify cascading deletion
        self.convo_repo.delete(convo_id)
        history_after_delete = self.msg_repo.get_by_conversation(convo_id)
        self.assertEqual(len(history_after_delete), 0)

    def test_execution_logging(self):
        log_id = "log-1"
        log = ExecutionLog(
            id=log_id,
            step_name="open_folder",
            plugin_id="com.nova.explorer",
            status="success",
            duration_ms=120,
            timestamp=datetime.now()
        )

        self.log_repo.save(log)

        recent = self.log_repo.get_recent_logs(limit=5)
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0].step_name, "open_folder")
        self.assertEqual(recent[0].plugin_id, "com.nova.explorer")

        # Filter by status
        success_logs = self.log_repo.get_logs_by_status("success")
        self.assertEqual(len(success_logs), 1)
        failed_logs = self.log_repo.get_logs_by_status("failed")
        self.assertEqual(len(failed_logs), 0)

    def test_preferences_kv(self):
        pref_key = "theme_mode"
        self.pref_repo.set(pref_key, "dark")
        self.assertEqual(self.pref_repo.get(pref_key), "dark")

        # Update
        self.pref_repo.set(pref_key, "light")
        self.assertEqual(self.pref_repo.get(pref_key), "light")

        # Get default fallback value
        self.assertEqual(self.pref_repo.get("non_existent_key", "default_val"), "default_val")

        # Delete
        self.pref_repo.delete(pref_key)
        self.assertIsNone(self.pref_repo.get(pref_key))

    def test_sql_injection_defense(self):
        # Attempt standard SQL injection payloads
        malicious_id = "convo-inject' OR '1'='1"
        convo = Conversation(id=malicious_id, title="Inject Target")
        self.convo_repo.save(convo)

        # Check if malicious SQL strings execute or are treated literally
        retrieved = self.convo_repo.get(malicious_id)
        self.assertIsNotNone(retrieved)
        
        # Verify that querying clean IDs does not retrieve the injected ID
        self.assertIsNone(self.convo_repo.get("convo-inject"))

if __name__ == "__main__":
    unittest.main()
