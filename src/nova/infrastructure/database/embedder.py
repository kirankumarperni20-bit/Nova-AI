import os
import sys
from loguru import logger
import numpy as np

class SentenceTransformerEmbedder:
    """
    Wrapper around the local sentence-transformers engine.
    Loads and runs calculations locally on CPU/GPU.
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2", cache_folder: Optional[str] = None) -> None:
        self.model_name = model_name
        self.cache_folder = cache_folder or os.path.join("data", "models")
        self._model = None
        self._initialized = False

    def load_model(self) -> None:
        """
        Asynchronously or lazily load the neural network weights into memory.
        """
        if self._initialized:
            return

        logger.info(f"Loading local embedding model '{self.model_name}' from {self.cache_folder}...")
        try:
            from sentence_transformers import SentenceTransformer
            
            # Enforce cache folder directory
            if not os.path.exists(self.cache_folder):
                os.makedirs(self.cache_folder)

            self._model = SentenceTransformer(self.model_name, cache_folder=self.cache_folder)
            self._initialized = True
            logger.info("Local embedding model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load sentence-transformers model: {e}")
            raise RuntimeError(f"Embedding model loading failure: {e}") from e

    def encode(self, text: str) -> np.ndarray:
        """
        Synthesize text into a normalized 384-dimensional float array.
        """
        if not self._initialized or not self._model:
            self.load_model()

        try:
            # Generate embedding vector
            vector = self._model.encode(text, convert_to_numpy=True)
            # Normalize vector to allow simple dot product similarity calculations
            norm = np.linalg.norm(vector)
            if norm > 0:
                vector = vector / norm
            return vector
        except Exception as e:
            logger.error(f"Embedding encoding failed for string: {e}")
            raise
from typing import Optional
