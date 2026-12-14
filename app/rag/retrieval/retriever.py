from __future__ import annotations

from app.rag.embeddings.embedder import EmbeddingService
from app.rag.models.entities import RetrievedChunk
from app.rag.vectorstore.store import VectorStore


class Retriever:
    def __init__(
        self,
        *,
        embedding_service: EmbeddingService,
        vector_store: VectorStore,
    ) -> None:
        self._embedding_service = embedding_service
        self._vector_store = vector_store

    async def retrieve(
        self,
        query: str,
        *,
        user_id: str,
        top_k: int = 5,
        document_id: str | None = None,
        document_version: int | None = None,
    ) -> list[RetrievedChunk]:
        normalized_query = query.strip()

        if not normalized_query:
            return []

        if not user_id:
            raise ValueError(
                "user_id is required.",
            )

        if top_k <= 0:
            raise ValueError(
                "top_k must be greater than zero.",
            )

        if document_version is not None and document_version <= 0:
            raise ValueError(
                "document_version must be greater than zero.",
            )

        if document_version is not None and document_id is None:
            raise ValueError(
                "document_id is required when document_version is provided.",
            )

        query_embedding = await self._embedding_service.embed_query(
            normalized_query,
        )

        filters: dict[str, object] = {
            "user_id": user_id,
        }

        if document_id:
            filters["document_id"] = document_id

        if document_version is not None:
            filters["document_version"] = document_version

        retrieved_chunks = await self._vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
            filters=filters,
        )

        return retrieved_chunks