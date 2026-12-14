from __future__ import annotations

from app.rag.embeddings.base import EmbeddingProvider


class EmbeddingService:
    def __init__(
        self,
        provider: EmbeddingProvider,
    ) -> None:
        self._provider = provider

    async def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        if not texts:
            return []

        normalized_texts = [text.strip() for text in texts]

        if any(not text for text in normalized_texts):
            raise ValueError(
                "Embedding texts cannot contain empty values.",
            )

        embeddings = await self._provider.embed_documents(
            normalized_texts,
        )

        if len(embeddings) != len(normalized_texts):
            raise ValueError(
                "Embedding provider returned an invalid number of embeddings.",
            )

        return embeddings

    async def embed_query(
        self,
        text: str,
    ) -> list[float]:
        normalized_text = text.strip()

        if not normalized_text:
            raise ValueError(
                "Query text cannot be empty.",
            )

        embedding = await self._provider.embed_query(
            normalized_text,
        )

        if not embedding:
            raise ValueError(
                "Embedding provider returned an empty embedding.",
            )

        return embedding
