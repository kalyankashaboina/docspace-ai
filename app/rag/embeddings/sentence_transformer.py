from __future__ import annotations

import asyncio

from sentence_transformers import SentenceTransformer

from app.rag.embeddings.base import EmbeddingProvider


class SentenceTransformerEmbeddingProvider(
    EmbeddingProvider,
):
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

        embeddings = await asyncio.to_thread(
            self._model.encode,
            texts,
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
