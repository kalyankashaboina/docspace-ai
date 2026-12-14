from __future__ import annotations

import asyncio
from functools import lru_cache
from typing import Any

from langchain_chroma import Chroma

from app.config.settings import settings
from app.rag.models.entities import DocumentChunk, RetrievedChunk


class ChromaVectorStore:
    def __init__(
        self,
        *,
        host: str,
        port: int,
        collection_name: str,
    ) -> None:
        self._store = Chroma(
            collection_name=collection_name,
            host=host,
            port=port,
        )

    async def upsert_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        self._validate_chunks(chunks, embeddings)

        if not chunks:
            return

        await asyncio.to_thread(
            self._store._collection.upsert,
            ids=[chunk.id for chunk in chunks],
            documents=[chunk.content for chunk in chunks],
            embeddings=embeddings,
            metadatas=[
                self._clean_metadata(chunk.metadata)
                for chunk in chunks
            ],
        )

    async def search(
        self,
        embedding: list[float],
        *,
        top_k: int,
        filters: dict[str, object] | None = None,
    ) -> list[RetrievedChunk]:
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero")

        if not embedding:
            return []

        query_args: dict[str, Any] = {
            "query_embeddings": [embedding],
            "n_results": top_k,
        }

        if filters:
            query_args["where"] = self._build_filter(filters)

        response = await asyncio.to_thread(
            self._store._collection.query,
            **query_args,
        )

        return self._parse_results(response)

    async def delete_document(
        self,
        document_id: str,
    ) -> None:
        self._validate_document_id(document_id)

        await self._delete({
            "document_id": document_id,
        })

    async def delete_version(
        self,
        document_id: str,
        version: int,
    ) -> None:
        self._validate_document_id(document_id)
        self._validate_version(version)

        await self._delete({
            "$and": [
                {"document_id": document_id},
                {"document_version": version},
            ],
        })

    async def delete_old_versions(
        self,
        document_id: str,
        current_version: int,
    ) -> None:
        self._validate_document_id(document_id)
        self._validate_version(current_version)

        await self._delete({
            "$and": [
                {"document_id": document_id},
                {
                    "document_version": {
                        "$lt": current_version,
                    },
                },
            ],
        })

    async def _delete(
        self,
        filters: dict[str, Any],
    ) -> None:
        await asyncio.to_thread(
            self._store._collection.delete,
            where=filters,
        )

    @staticmethod
    def _validate_document_id(document_id: str) -> None:
        if not document_id:
            raise ValueError("document_id is required")

    @staticmethod
    def _validate_version(version: int) -> None:
        if version <= 0:
            raise ValueError("version must be greater than zero")

    @staticmethod
    def _validate_chunks(
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError(
                "The number of chunks must match the number of embeddings"
            )

        for index, chunk in enumerate(chunks):
            if not chunk.id:
                raise ValueError(
                    f"Chunk at index {index} has an empty id"
                )

            if not chunk.content.strip():
                raise ValueError(
                    f"Chunk at index {index} has empty content"
                )

        for index, embedding in enumerate(embeddings):
            if not embedding:
                raise ValueError(
                    f"Embedding at index {index} is empty"
                )

    @staticmethod
    def _clean_metadata(
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        cleaned: dict[str, Any] = {}

        for key, value in metadata.items():
            if value is None:
                continue

            if isinstance(value, (str, int, float, bool)):
                cleaned[key] = value
            else:
                cleaned[key] = str(value)

        return cleaned

    @staticmethod
    def _build_filter(
        filters: dict[str, object],
    ) -> dict[str, Any]:
        conditions: list[dict[str, Any]] = []

        for key, value in filters.items():
            if not isinstance(value, (str, int, float, bool)):
                raise ValueError(
                    f"Unsupported filter value for '{key}'"
                )

            conditions.append({key: value})

        if not conditions:
            return {}

        if len(conditions) == 1:
            return conditions[0]

        return {"$and": conditions}

    @staticmethod
    def _parse_results(
        response: dict[str, Any],
    ) -> list[RetrievedChunk]:
        documents = response.get("documents") or [[]]
        metadatas = response.get("metadatas") or [[]]
        ids = response.get("ids") or [[]]
        distances = response.get("distances") or [[]]

        contents = documents[0]
        metadata_list = metadatas[0]
        chunk_ids = ids[0]
        distance_list = distances[0]

        results: list[RetrievedChunk] = []

        for index, content in enumerate(contents):
            if index >= len(chunk_ids):
                break

            metadata = (
                dict(metadata_list[index] or {})
                if index < len(metadata_list)
                else {}
            )

            distance = (
                float(distance_list[index])
                if index < len(distance_list)
                    and distance_list[index] is not None
                else 0.0
            )

            chunk = DocumentChunk(
                id=str(chunk_ids[index]),
                content=content,
                metadata=metadata,
            )

            results.append(
                RetrievedChunk(
                    chunk=chunk,
                    score=1.0 / (1.0 + max(distance, 0.0)),
                    rank=index + 1,
                    retrieval_method="vector",
                )
            )

        return results


@lru_cache(maxsize=1)
def get_vector_store() -> ChromaVectorStore:
    return ChromaVectorStore(
        host=settings.chroma_host,
        port=settings.chroma_port,
        collection_name=settings.chroma_collection_name,
    )
