from abc import ABC, abstractmethod
from typing import List, Optional
from nova.domain.entities import Message, Conversation, ExecutionLog

class IMessageRepository(ABC):
    """Interface managing message persistence."""
    @abstractmethod
    def save(self, message: Message) -> None:
        pass

    @abstractmethod
    def get_by_conversation(self, conversation_id: str, limit: int = 50) -> List[Message]:
        pass


class IConversationRepository(ABC):
    """Interface managing conversation persistence."""
    @abstractmethod
    def save(self, conversation: Conversation) -> None:
        pass

    @abstractmethod
    def get(self, conversation_id: str) -> Optional[Conversation]:
        pass

    @abstractmethod
    def list_all(self) -> List[Conversation]:
        pass

    @abstractmethod
    def delete(self, conversation_id: str) -> None:
        pass


class IExecutionLogRepository(ABC):
    """Interface managing plan execution logs persistence."""
    @abstractmethod
    def save(self, log: ExecutionLog) -> None:
        pass

    @abstractmethod
    def get_logs_by_status(self, status: str) -> List[ExecutionLog]:
        pass

    @abstractmethod
    def get_recent_logs(self, limit: int = 50) -> List[ExecutionLog]:
        pass
