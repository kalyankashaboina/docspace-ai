from __future__ import annotations

from abc import ABC, abstractmethod

from app.rag.models.entities import DocumentChunk, RetrievedChunk


class VectorStore(ABC):
    @abstractmethod
    async def upsert_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def search(
        self,
        query_embedding: list[float],
        *,
        top_k: int,
        filters: dict[str, object] | None = None,
    ) -> list[RetrievedChunk]:
        raise NotImplementedError

    @abstractmethod
    async def delete_document(
        self,
        document_id: str,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def delete_document_version(
        self,
        document_id: str,
        document_version: int,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    async def delete_obsolete_document_versions(
        self,
        document_id: str,
        current_version: int,
    ) -> None:
        raise NotImplementedError
