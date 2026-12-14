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
