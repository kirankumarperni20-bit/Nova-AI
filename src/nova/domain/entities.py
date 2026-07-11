from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Message:
    """
    Episodic memory record representing a conversational message exchanges.
    """
    id: str
    conversation_id: str
    role: str  # 'user', 'assistant', 'system'
    content: str
    timestamp: datetime = datetime.now()


@dataclass
class Conversation:
    """
    Groups conversational sequences and tracks summary metadata.
    """
    id: str
    title: str
    created_at: datetime = datetime.now()
    summary: Optional[str] = None


@dataclass
class ExecutionLog:
    """
    Audit record for tracking planning action executions.
    """
    id: str
    step_name: str
    plugin_id: str
    status: str  # 'success', 'failed', 'pending'
    duration_ms: int
    error_message: Optional[str] = None
    timestamp: datetime = datetime.now()
