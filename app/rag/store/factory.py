from __future__ import annotations

from functools import lru_cache
from typing import cast

from app.config.constants import VectorStoreBackend
from app.config.settings import settings
from app.rag.exceptions import RAGConfigurationError
from app.rag.store.base import VectorStore


@lru_cache(maxsize=1)
def get_vector_store() -> VectorStore:
    """Return the vector-store backend selected by ``VECTOR_STORE_BACKEND``."""

    if settings.vector_store_backend == VectorStoreBackend.qdrant:
        from app.rag.store import qdrant

        return cast(VectorStore, qdrant)

    if settings.vector_store_backend == VectorStoreBackend.chroma:
        from app.rag.store import chroma

        return cast(VectorStore, chroma)

    raise RAGConfigurationError()


async def check_vector_store_connection() -> None:
    """Check connectivity for the configured vector-store backend."""

    if settings.vector_store_backend == VectorStoreBackend.qdrant:
        from app.rag.store.qdrant import health_check
    elif settings.vector_store_backend == VectorStoreBackend.chroma:
        from app.rag.store.chroma import health_check
    else:
        raise RAGConfigurationError()

    await health_check()


async def initialize_vector_store() -> None:
    """Initialize backend-specific schema without coupling callers to a provider."""

    if settings.vector_store_backend == VectorStoreBackend.qdrant:
        from app.rag.store.qdrant import initialize

        await initialize()
    elif settings.vector_store_backend != VectorStoreBackend.chroma:
        raise RAGConfigurationError()
