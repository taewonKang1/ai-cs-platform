"""Embedding helpers for vector stores."""
from typing import List

import numpy as np

from app.core.config import settings


class DeterministicEmbeddingProvider:
    """Deterministic local embeddings for tests and offline development.

    Production can replace this provider with OpenAI embeddings or another
    embedding service without changing the vector-store contract.
    """

    async def embed(self, text: str) -> List[float]:
        import hashlib

        hash_obj = hashlib.sha256(text.encode("utf-8"))
        hash_int = int(hash_obj.hexdigest(), 16)
        rng = np.random.default_rng(hash_int % 2**32)
        return rng.random(settings.embedding_dimension).tolist()
