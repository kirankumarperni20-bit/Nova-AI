import sqlite3
import os
from loguru import logger

class SQLiteConnectionManager:
    """
    Manages connections and initialization schemes for the local SQLite database.
    Configures WAL mode, busy timeouts, and checks integrity bounds.
    """

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._ensure_directory_exists()

    def _ensure_directory_exists(self) -> None:
        """Create database parent folders if they do not exist."""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            try:
                os.makedirs(db_dir)
                logger.info(f"Created database directory path: {db_dir}")
            except Exception as e:
                logger.error(f"Failed to create db directories: {e}")

    def get_connection(self) -> sqlite3.Connection:
        """
        Open a database connection, configured with safe pragmas.
        """
        try:
            conn = sqlite3.connect(self.db_path)
            # Enforce foreign key constraints
            conn.execute("PRAGMA foreign_keys = ON;")
            # Enable WAL mode for high concurrency
            conn.execute("PRAGMA journal_mode = WAL;")
            # Wait up to 5000ms if database is locked
            conn.execute("PRAGMA busy_timeout = 5000;")
            
            # Allow dictionaries or objects instead of standard tuples if needed
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error as e:
            logger.error(f"Failed to establish SQLite connection to {self.db_path}: {e}")
            raise

    def initialize_schema(self) -> None:
        """
        Execute core SQL structures to generate episodic tables.
        """
        logger.info("Initializing SQLite database schemas...")
        sql_schema = """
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
        """

        conn = self.get_connection()
        try:
            with conn:
                conn.executescript(sql_schema)
            logger.info("SQLite database schemas verified and complete.")
        except sqlite3.Error as e:
            logger.error(f"Failed to execute database schema creation: {e}")
            raise
        finally:
            conn.close()
