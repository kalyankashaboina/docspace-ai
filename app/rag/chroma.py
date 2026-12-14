from __future__ import annotations

import asyncio
from functools import lru_cache
from typing import Any
from app.config.settings import settings

from langchain_chroma import Chroma

from app.rag.models.entities import (
    DocumentChunk,
    RetrievedChunk,
)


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

    async def save_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        self._validate_save_input(
            chunks=chunks,
            embeddings=embeddings,
        )

        if not chunks:
            return

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict[str, Any]] = []

        for chunk in chunks:
            ids.append(chunk.id)
            documents.append(chunk.content)

            metadatas.append(
                self._prepare_metadata(
                    chunk.metadata,
                ),
            )

        await asyncio.to_thread(
            self._store._collection.upsert,
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    async def search(
        self,
        query_embedding: list[float],
        *,
        top_k: int,
        filters: dict[str, object] | None = None,
    ) -> list[RetrievedChunk]:
        if not query_embedding:
            return []

        if top_k <= 0:
            raise ValueError(
                "top_k must be greater than zero.",
            )

        search_kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
        }

        if filters:
            search_kwargs["where"] = self._build_where_filter(
                filters,
            )

        response = await asyncio.to_thread(
            self._store._collection.query,
            **search_kwargs,
        )

        return self._convert_query_response(
            response,
        )

    async def delete_document(
        self,
        document_id: str,
    ) -> None:
        if not document_id:
            raise ValueError(
                "document_id is required.",
            )

        await asyncio.to_thread(
            self._store._collection.delete,
            where={
                "document_id": document_id,
            },
        )

    async def delete_document_version(
        self,
        document_id: str,
        document_version: int,
    ) -> None:
        if not document_id:
            raise ValueError(
                "document_id is required.",
            )

        if document_version <= 0:
            raise ValueError(
                "document_version must be greater than zero.",
            )

        await asyncio.to_thread(
            self._store._collection.delete,
            where={
                "$and": [
                    {
                        "document_id": document_id,
                    },
                    {
                        "document_version": document_version,
                    },
                ],
            },
        )

    async def delete_obsolete_document_versions(
        self,
        document_id: str,
        current_version: int,
    ) -> None:
        if not document_id:
            raise ValueError(
                "document_id is required.",
            )

        if current_version <= 0:
            raise ValueError(
                "current_version must be greater than zero.",
            )

        await asyncio.to_thread(
            self._store._collection.delete,
            where={
                "$and": [
                    {
                        "document_id": document_id,
                    },
                    {
                        "document_version": {
                            "$lt": current_version,
                        },
                    },
                ],
            },
        )

    @staticmethod
    def _validate_save_input(
        *,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError(
                "The number of chunks must match the number of embeddings.",
            )

        for index, chunk in enumerate(chunks):
            if not chunk.id:
                raise ValueError(
                    f"Chunk at index {index} has an empty id.",
                )

            if not chunk.content.strip():
                raise ValueError(
                    f"Chunk at index {index} has empty content.",
                )

        for index, embedding in enumerate(embeddings):
            if not embedding:
                raise ValueError(
                    f"Embedding at index {index} is empty.",
                )

    @staticmethod
    def _prepare_metadata(
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        result: dict[str, Any] = {}

        for key, value in metadata.items():
            if value is None:
                continue

            if isinstance(
                value,
                (str, int, float, bool),
            ):
                result[key] = value
                continue

            result[key] = str(value)

        return result

    @staticmethod
    def _build_where_filter(
        filters: dict[str, object],
    ) -> dict[str, Any]:
        if not filters:
            return {}

        conditions: list[dict[str, Any]] = []

        for key, value in filters.items():
            if not isinstance(
                value,
                (str, int, float, bool),
            ):
                raise ValueError(
                    f"Unsupported filter value for '{key}'.",
                )

            conditions.append(
                {
                    key: value,
                },
            )

        if len(conditions) == 1:
            return conditions[0]

        return {
            "$and": conditions,
        }

    @staticmethod
    def _convert_query_response(
        response: dict[str, Any],
    ) -> list[RetrievedChunk]:
        documents = response.get("documents") or [[]]
        metadatas = response.get("metadatas") or [[]]
        ids = response.get("ids") or [[]]
        distances = response.get("distances") or [[]]

        retrieved_documents = documents[0]
        retrieved_metadatas = metadatas[0]
        retrieved_ids = ids[0]
        retrieved_distances = distances[0]

        results: list[RetrievedChunk] = []

        for index, content in enumerate(
            retrieved_documents,
        ):
            if index >= len(retrieved_ids):
                break

            metadata: dict[str, Any] = {}

            if index < len(retrieved_metadatas):
                metadata = dict(
                    retrieved_metadatas[index] or {},
                )

            chunk_id = str(
                retrieved_ids[index],
            )

            distance = 0.0

            if index < len(retrieved_distances):
                distance = float(
                    retrieved_distances[index],
                )

            similarity_score = 1.0 / (
                1.0 + max(distance, 0.0)
            )

            chunk = DocumentChunk(
                id=chunk_id,
                content=content,
                metadata=metadata,
            )

            results.append(
                RetrievedChunk(
                    chunk=chunk,
                    score=similarity_score,
                    rank=index + 1,
                    retrieval_method="vector",
                ),
            )

        return results


@lru_cache(maxsize=1)
def get_vector_store() -> ChromaVectorStore:
    return ChromaVectorStore(
        host=settings.chroma_host,
        port=settings.chroma_port,
        collection_name=settings.chroma_collection_name,
    )