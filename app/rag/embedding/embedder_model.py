from __future__ import annotations

from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.config.settings import settings


def create_embedding_model(
    model_name: str,
) -> SentenceTransformer:
    """Create a SentenceTransformer model."""

    return SentenceTransformer(model_name)


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """Get the cached embedding model."""

    return create_embedding_model(settings.embedding_model)
