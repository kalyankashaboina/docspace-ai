from __future__ import annotations

import asyncio
from typing import Any

import chromadb
import numpy as np
from chromadb.api.types import Metadata, QueryResult, Where

from app.rag.models.entities import (
    DocumentChunk,
    RetrievedChunk,
)
from app.rag.vectorstore.store import VectorStore


class ChromaVectorStore(VectorStore):
    def __init__(
        self,
        *,
        host: str,
        port: int,
        collection_name: str,
    ) -> None:
        client = chromadb.HttpClient(
            host=host,
            port=port,
        )

        collection = client.get_or_create_collection(
            name=collection_name,
        )

        self._client = client
        self._collection = collection

    async def upsert_chunks(
        self,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
    ) -> None:
        self._validate_upsert_input(
            chunks=chunks,
            embeddings=embeddings,
        )

        if not chunks:
            return

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[Metadata] = []

        for chunk in chunks:
            ids.append(chunk.id)
            documents.append(chunk.content)

            metadata = self._prepare_metadata(
                chunk.metadata,
            )

            metadatas.append(metadata)

        chroma_embeddings = np.asarray(
            embeddings,
            dtype=np.float32,
        )

        await asyncio.to_thread(
            self._collection.upsert,
            ids=ids,
            documents=documents,
            embeddings=chroma_embeddings,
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
            result: list[RetrievedChunk] = []

            return result

        if top_k <= 0:
            raise ValueError(
                "top_k must be greater than zero.",
            )

        chroma_query_embedding = np.asarray(
            [query_embedding],
            dtype=np.float32,
        )

        query_kwargs: dict[str, Any] = {
            "query_embeddings": chroma_query_embedding,
            "n_results": top_k,
        }

        if filters:
            where_filter = self._build_where_filter(
                filters,
            )

            query_kwargs["where"] = where_filter

        response = await asyncio.to_thread(
            self._collection.query,
            **query_kwargs,
        )

        result = self._convert_query_response(
            response,
        )

        return result

    async def delete_document(
        self,
        document_id: str,
    ) -> None:
        if not document_id:
            raise ValueError(
                "document_id is required.",
            )

        where_filter: Where = {
            "document_id": document_id,
        }

        await asyncio.to_thread(
            self._collection.delete,
            where=where_filter,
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

        where_filter: Where = {
            "$and": [
                {
                    "document_id": document_id,
                },
                {
                    "document_version": document_version,
                },
            ],
        }

        await asyncio.to_thread(
            self._collection.delete,
            where=where_filter,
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

        where_filter: Where = {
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
        }

        await asyncio.to_thread(
            self._collection.delete,
            where=where_filter,
        )

    @staticmethod
    def _validate_upsert_input(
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
    ) -> Metadata:
        result: Metadata = {}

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
    ) -> Where:
        if not filters:
            result: Where = {}

            return result

        conditions: list[Where] = []

        for key, value in filters.items():
            if not isinstance(
                value,
                (str, int, float, bool),
            ):
                raise ValueError(
                    f"Unsupported filter value for '{key}'.",
                )

            condition: Where = {
                key: value,
            }

            conditions.append(condition)

        if len(conditions) == 1:
            result = conditions[0]

            return result

        result: Where = {
            "$and": conditions,
        }

        return result

    @staticmethod
    def _convert_query_response(
        response: QueryResult,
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

            retrieved_chunk = RetrievedChunk(
                chunk=chunk,
                score=similarity_score,
                rank=index + 1,
                retrieval_method="vector",
            )

            results.append(
                retrieved_chunk,
            )

        result = results

        return result