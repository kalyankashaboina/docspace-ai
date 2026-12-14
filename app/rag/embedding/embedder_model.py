from __future__ import annotations

import threading

from fastembed import TextEmbedding

from app.config.settings import settings

EMBEDDING_BATCH_SIZE = 16
EMBEDDING_THREADS = 1

_embedding_lock = threading.RLock()
_embedding_model: TextEmbedding | None = None


def create_embedding_model(model_name: str) -> TextEmbedding:
    """Create the local ONNX embedding model with bounded CPU threading."""

    return TextEmbedding(
        model_name=model_name,
        cache_dir=settings.fastembed_cache_path,
        threads=EMBEDDING_THREADS,
    )


def get_embedding_model() -> TextEmbedding:
    """Return the single cached embedding model."""

    global _embedding_model

    with _embedding_lock:
        if _embedding_model is None:
            _embedding_model = create_embedding_model(settings.embedding_model)
        return _embedding_model


def encode_texts(texts: list[str]) -> list[list[float]]:
    """Encode bounded batches without parallel worker processes."""

    with _embedding_lock:
        embeddings = get_embedding_model().embed(
            texts,
            batch_size=EMBEDDING_BATCH_SIZE,
            parallel=1,
        )
        return [[float(value) for value in embedding] for embedding in embeddings]
