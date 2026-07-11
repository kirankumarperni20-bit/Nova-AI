import numpy as np
from typing import List

class MockEmbedder:
    """
    Mock Embedder that simulates the sentence-transformers encode API.
    Outputs deterministic 384-dimensional vectors for fast unit tests.
    """

    def __init__(self, model_name: str = "mock-model", cache_folder: str = "mock-cache") -> None:
        self.model_name = model_name
        self.cache_folder = cache_folder
        self.dimension = 384

    def encode(self, sentences: str | List[str]) -> np.ndarray:
        """
        Produce deterministic vectors based on string keyword presence.
        """
        if isinstance(sentences, list):
            return np.array([self._get_vector(s) for s in sentences])
        return self._get_vector(sentences)

    def _get_vector(self, text: str) -> np.ndarray:
        # Create baseline zero vector of dimension 384
        vec = np.zeros(self.dimension, dtype=np.float32)
        text_lower = text.lower()

        # Map keywords to specific dimensions to test similarity math deterministically
        if "workspace" in text_lower or "projects" in text_lower:
            vec[0] = 1.0  # Vector pointing to dimension 0
        elif "python" in text_lower or "code" in text_lower:
            vec[1] = 1.0  # Vector pointing to dimension 1
        elif "theme" in text_lower or "color" in text_lower:
            vec[2] = 1.0  # Vector pointing to dimension 2
        else:
            # Fallback to general baseline vector
            vec[10] = 1.0
            
        # Normalize vector for cosine similarity
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
            
        return vec
