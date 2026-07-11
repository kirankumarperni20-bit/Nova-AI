import sqlite3
from datetime import datetime
from typing import List, Optional
from loguru import logger

from nova.domain.entities import Message, Conversation, ExecutionLog
from nova.domain.memory_interfaces import IMessageRepository, IConversationRepository, IExecutionLogRepository
from nova.infrastructure.database.connection import SQLiteConnectionManager

class SQLiteMessageRepository(IMessageRepository):
    """
    Manages structured message writes and queries from SQLite.
    """

    def __init__(self, connection_manager: SQLiteConnectionManager) -> None:
        self.mgr = connection_manager

    def save(self, message: Message) -> None:
        sql = """
        INSERT OR REPLACE INTO messages (id, conversation_id, role, content, timestamp)
        VALUES (?, ?, ?, ?, ?)
        """
        conn = self.mgr.get_connection()
        try:
            with conn:
                conn.execute(
                    sql,
                    (
                        message.id,
                        message.conversation_id,
                        message.role,
                        message.content,
                        message.timestamp.isoformat()
                    )
                )
        except sqlite3.Error as e:
            logger.error(f"Failed to save message {message.id}: {e}")
            raise
        finally:
            conn.close()

    def get_by_conversation(self, conversation_id: str, limit: int = 50) -> List[Message]:
        sql = """
        SELECT id, conversation_id, role, content, timestamp
        FROM messages
        WHERE conversation_id = ?
        ORDER BY timestamp ASC
        LIMIT ?
        """
        conn = self.mgr.get_connection()
        messages: List[Message] = []
        try:
            cursor = conn.execute(sql, (conversation_id, limit))
            for row in cursor.fetchall():
                messages.append(
                    Message(
                        id=row["id"],
                        conversation_id=row["conversation_id"],
                        role=row["role"],
                        content=row["content"],
                        timestamp=datetime.fromisoformat(row["timestamp"])
                    )
                )
            return messages
        except sqlite3.Error as e:
            logger.error(f"Failed to fetch messages for conversation {conversation_id}: {e}")
            raise
        finally:
            conn.close()


class SQLiteConversationRepository(IConversationRepository):
    """
    Manages conversations grouping and context summaries.
    """

    def __init__(self, connection_manager: SQLiteConnectionManager) -> None:
        self.mgr = connection_manager

    def save(self, conversation: Conversation) -> None:
        sql = """
        INSERT OR REPLACE INTO conversations (id, title, created_at, summary)
        VALUES (?, ?, ?, ?)
        """
        conn = self.mgr.get_connection()
        try:
            with conn:
                conn.execute(
                    sql,
                    (
                        conversation.id,
                        conversation.title,
                        conversation.created_at.isoformat(),
                        conversation.summary
                    )
                )
        except sqlite3.Error as e:
            logger.error(f"Failed to save conversation {conversation.id}: {e}")
            raise
        finally:
            conn.close()

    def get(self, conversation_id: str) -> Optional[Conversation]:
        sql = """
        SELECT id, title, created_at, summary
        FROM conversations
        WHERE id = ?
        """
        conn = self.mgr.get_connection()
        try:
            cursor = conn.execute(sql, (conversation_id,))
            row = cursor.fetchone()
            if row:
                return Conversation(
                    id=row["id"],
                    title=row["title"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                    summary=row["summary"]
                )
            return None
        except sqlite3.Error as e:
            logger.error(f"Failed to fetch conversation {conversation_id}: {e}")
            raise
        finally:
            conn.close()

    def list_all(self) -> List[Conversation]:
        sql = """
        SELECT id, title, created_at, summary
        FROM conversations
        ORDER BY created_at DESC
        """
        conn = self.mgr.get_connection()
        conversations: List[Conversation] = []
        try:
            cursor = conn.execute(sql)
            for row in cursor.fetchall():
                conversations.append(
                    Conversation(
                        id=row["id"],
                        title=row["title"],
                        created_at=datetime.fromisoformat(row["created_at"]),
                        summary=row["summary"]
                    )
                )
            return conversations
        except sqlite3.Error as e:
            logger.error(f"Failed to list conversations: {e}")
            raise
        finally:
            conn.close()

    def delete(self, conversation_id: str) -> None:
        sql = "DELETE FROM conversations WHERE id = ?"
        conn = self.mgr.get_connection()
        try:
            with conn:
                conn.execute(sql, (conversation_id,))
        except sqlite3.Error as e:
            logger.error(f"Failed to delete conversation {conversation_id}: {e}")
            raise
        finally:
            conn.close()


class SQLiteExecutionLogRepository(IExecutionLogRepository):
    """
    Logs plan execution steps and errors.
    """

    def __init__(self, connection_manager: SQLiteConnectionManager) -> None:
        self.mgr = connection_manager

    def save(self, log: ExecutionLog) -> None:
        sql = """
        INSERT INTO execution_logs (id, step_name, plugin_id, status, duration_ms, error_message, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        conn = self.mgr.get_connection()
        try:
            with conn:
                conn.execute(
                    sql,
                    (
                        log.id,
                        log.step_name,
                        log.plugin_id,
                        log.status,
                        log.duration_ms,
                        log.error_message,
                        log.timestamp.isoformat()
                    )
                )
        except sqlite3.Error as e:
            logger.error(f"Failed to save execution log {log.id}: {e}")
            raise
        finally:
            conn.close()

    def get_logs_by_status(self, status: str) -> List[ExecutionLog]:
        sql = """
        SELECT id, step_name, plugin_id, status, duration_ms, error_message, timestamp
        FROM execution_logs
        WHERE status = ?
        ORDER BY timestamp DESC
        """
        conn = self.mgr.get_connection()
        logs: List[ExecutionLog] = []
        try:
            cursor = conn.execute(sql, (status,))
            for row in cursor.fetchall():
                logs.append(
                    ExecutionLog(
                        id=row["id"],
                        step_name=row["step_name"],
                        plugin_id=row["plugin_id"],
                        status=row["status"],
                        duration_ms=row["duration_ms"],
                        error_message=row["error_message"],
                        timestamp=datetime.fromisoformat(row["timestamp"])
                    )
                )
            return logs
        except sqlite3.Error as e:
            logger.error(f"Failed to fetch execution logs with status {status}: {e}")
            raise
        finally:
            conn.close()

    def get_recent_logs(self, limit: int = 50) -> List[ExecutionLog]:
        sql = """
        SELECT id, step_name, plugin_id, status, duration_ms, error_message, timestamp
        FROM execution_logs
        ORDER BY timestamp DESC
        LIMIT ?
        """
        conn = self.mgr.get_connection()
        logs: List[ExecutionLog] = []
        try:
            cursor = conn.execute(sql, (limit,))
            for row in cursor.fetchall():
                logs.append(
                    ExecutionLog(
                        id=row["id"],
                        step_name=row["step_name"],
                        plugin_id=row["plugin_id"],
                        status=row["status"],
                        duration_ms=row["duration_ms"],
                        error_message=row["error_message"],
                        timestamp=datetime.fromisoformat(row["timestamp"])
                    )
                )
            return logs
        except sqlite3.Error as e:
            logger.error(f"Failed to fetch recent execution logs: {e}")
            raise
        finally:
            conn.close()


class SQLitePreferenceRepository:
    """
    Manages key-value configuration preference settings.
    """

    def __init__(self, connection_manager: SQLiteConnectionManager) -> None:
        self.mgr = connection_manager

    def set(self, key: str, value: str) -> None:
        sql = """
        INSERT OR REPLACE INTO user_preferences (pref_key, pref_value, updated_at)
        VALUES (?, ?, ?)
        """
        conn = self.mgr.get_connection()
        try:
            with conn:
                conn.execute(sql, (key, value, datetime.now().isoformat()))
        except sqlite3.Error as e:
            logger.error(f"Failed to save preference '{key}': {e}")
            raise
        finally:
            conn.close()

    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        sql = "SELECT pref_value FROM user_preferences WHERE pref_key = ?"
        conn = self.mgr.get_connection()
        try:
            cursor = conn.execute(sql, (key,))
            row = cursor.fetchone()
            if row:
                return row["pref_value"]
            return default
        except sqlite3.Error as e:
            logger.error(f"Failed to fetch preference '{key}': {e}")
            raise
        finally:
            conn.close()

    def delete(self, key: str) -> None:
        sql = "DELETE FROM user_preferences WHERE pref_key = ?"
        conn = self.mgr.get_connection()
        try:
            with conn:
                conn.execute(sql, (key,))
        except sqlite3.Error as e:
            logger.error(f"Failed to delete preference '{key}': {e}")
            raise
        finally:
            conn.close()
