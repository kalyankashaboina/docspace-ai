from __future__ import annotations

import asyncio
from functools import lru_cache
from app.config.settings import settings

from sentence_transformers import SentenceTransformer


class Embedder:
    def __init__(
        self,
        *,
        model_name: str,
    ) -> None:
        self._model = SentenceTransformer(
            model_name,
        )

    async def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        if not texts:
            return []

        normalized_texts = [
            text.strip()
            for text in texts
        ]

        if any(
            not text
            for text in normalized_texts
        ):
            raise ValueError(
                "Embedding texts cannot contain empty values.",
            )

        embeddings = await asyncio.to_thread(
            self._model.encode,
            normalized_texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        result = embeddings.tolist()

        return result

    async def embed_query(
        self,
        text: str,
    ) -> list[float]:
        normalized_text = text.strip()

        if not normalized_text:
            raise ValueError(
                "Query text cannot be empty.",
            )

        embedding = await asyncio.to_thread(
            self._model.encode,
            normalized_text,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        result = embedding.tolist()

        return result


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    return Embedder(model_name=settings.embedding_model)