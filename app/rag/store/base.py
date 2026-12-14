from __future__ import annotations

from typing import Any, Protocol

from app.rag.models.entities import DocumentChunk, RetrievedChunk


class VectorStore(Protocol):
    """Common operations supported by every configured vector database."""

    async def upsert_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None: ...

    async def search_chunks(
        self,
        embedding: list[float],
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]: ...

    async def get_chunk(self, chunk_id: str) -> RetrievedChunk | None: ...

    async def get_chunks(self, chunk_ids: list[str]) -> list[RetrievedChunk]: ...

    async def delete_chunk(self, chunk_id: str) -> None: ...

    async def delete_chunks(self, chunk_ids: list[str]) -> None: ...

    async def delete_document(self, document_id: str) -> None: ...

    async def delete_user(self, user_id: str) -> None: ...

    async def delete_by_filter(self, filters: dict[str, Any]) -> None: ...
