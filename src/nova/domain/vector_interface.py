from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple, Optional

class IVectorStore(ABC):
    """
    Interface for semantic vector database operations.
    Declared in the Domain layer, implemented in the Infrastructure layer.
    """

    @abstractmethod
    def add_memory(
        self,
        content: str,
        category: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Convert text content to an embedding vector and save to the database.

        Args:
            content: The text content string to index.
            category: Classification tag (e.g., 'preference', 'app_path').
            metadata: Optional key-value parameters.
        """
        pass

    @abstractmethod
    def search_memories(
        self,
        query: str,
        limit: int = 5,
        category: Optional[str] = None
    ) -> List[Tuple[str, float]]:
        """
        Search for semantically similar text memories using Cosine Similarity.

        Args:
            query: Natural language query text.
            limit: Maximum count of matching results to return.
            category: Optional category filter.

        Returns:
            A list of tuples, each containing (content string, similarity float score).
        """
        pass

    @abstractmethod
    def delete_memory(self, memory_id: str) -> None:
        """
        Delete a stored semantic memory record by ID.

        Args:
            memory_id: Unique string identifier of the memory.
        """
        pass
