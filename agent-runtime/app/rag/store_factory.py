"""Vector-store factory."""
from functools import lru_cache

from app.core.config import settings
from app.rag.vector_store import VectorStore


@lru_cache(maxsize=1)
def get_vector_store():
    """Return the process-wide configured vector-store implementation."""
    return create_vector_store()


def create_vector_store():
    """Create the configured vector-store implementation."""
    vector_db_type = settings.vector_db_type.lower()
    if vector_db_type == "qdrant":
        from app.rag.qdrant_store import QdrantVectorStore

        return QdrantVectorStore()
    if vector_db_type in {"faiss", "inmemory", "in_memory"}:
        return VectorStore()
    raise ValueError(f"Unsupported VECTOR_DB_TYPE: {settings.vector_db_type}")


def reset_vector_store_for_tests():
    """Reset the cached vector store in tests."""
    get_vector_store.cache_clear()
