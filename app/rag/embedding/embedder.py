from __future__ import annotations

import asyncio

from app.rag.embedding.embedder_model import get_embedding_model
from app.rag.exceptions import RAGEmbeddingError, RAGValidationError


async def embed_documents(
    texts: list[str],
) -> list[list[float]]:
    """Generate embeddings for multiple documents."""

    normalized_texts = validate_texts(texts)

    if not normalized_texts:
        return []

    try:
        embeddings = await asyncio.to_thread(
            get_embedding_model().encode,
            normalized_texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
    except Exception as error:
        raise RAGEmbeddingError() from error

    return embeddings.tolist()


async def embed_query(
    text: str,
) -> list[float]:
    """Generate an embedding for a query."""

    normalized_text = validate_text(text)

    try:
        embedding = await asyncio.to_thread(
            get_embedding_model().encode,
            normalized_text,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
    except Exception as error:
        raise RAGEmbeddingError() from error

    return embedding.tolist()


def validate_text(
    text: str,
) -> str:
    """Validate and normalize a single text."""

    if not isinstance(text, str):
        raise RAGValidationError()

    normalized_text = text.strip()

    if not normalized_text:
        raise RAGValidationError()

    return normalized_text


def validate_texts(
    texts: list[str],
) -> list[str]:
    """Validate and normalize multiple texts."""

    if not isinstance(texts, list):
        raise RAGValidationError()

    return [validate_text(text) for text in texts]
