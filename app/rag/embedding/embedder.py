from __future__ import annotations

import asyncio
import math

from app.rag.embedding.embedder_model import encode_texts
from app.rag.exceptions import RAGEmbeddingError, RAGValidationError


async def embed_documents(
    texts: list[str],
) -> list[list[float]]:
    """Generate embeddings for multiple documents."""

    normalized_texts = validate_texts(texts)

    if not normalized_texts:
        return []

    return await generate_embeddings(normalized_texts)


async def embed_query(
    text: str,
) -> list[float]:
    """Generate an embedding for a query."""

    normalized_text = validate_text(text)

    return (await generate_embeddings([normalized_text]))[0]


async def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generate normalized vectors while keeping model work off the event loop."""

    try:
        embeddings = await asyncio.to_thread(encode_texts, texts)
        if len(embeddings) != len(texts):
            raise ValueError("Embedding count did not match the input count.")
        return [normalize_embedding(embedding) for embedding in embeddings]
    except Exception as error:
        raise RAGEmbeddingError() from error


def normalize_embedding(embedding: list[float]) -> list[float]:
    magnitude = math.sqrt(sum(value * value for value in embedding))
    if not math.isfinite(magnitude) or magnitude == 0:
        raise ValueError("Embedding vector has an invalid norm.")
    return [value / magnitude for value in embedding]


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
