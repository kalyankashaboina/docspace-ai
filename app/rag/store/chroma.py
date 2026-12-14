from __future__ import annotations

import asyncio
import math
from functools import lru_cache
from typing import Any

import httpx
from langchain_chroma import Chroma

from app.config.settings import settings
from app.rag.exceptions import (
    RAGConnectionError,
    RAGError,
    RAGRetrievalError,
    RAGStorageError,
    RAGValidationError,
)
from app.rag.models.entities import DocumentChunk, RetrievedChunk


async def health_check() -> None:
    """Verify Chroma is reachable without creating or changing a collection."""

    try:
        async with httpx.AsyncClient(timeout=3) as client:
            response = await client.get(
                f"http://{settings.chroma_host}:{settings.chroma_port}/api/v2/heartbeat"
            )
            response.raise_for_status()
    except (httpx.HTTPError, ValueError) as error:
        raise RAGConnectionError() from error


@lru_cache(maxsize=1)
def get_collection() -> Any:
    """Return the cached Chroma collection."""
    host = settings.chroma_host
    port = settings.chroma_port
    try:
        store = Chroma(
            collection_name=settings.chroma_collection_name,
            embedding_function=None,
            client=None,
            persist_directory=None,
            host=host,
            port=port,
        )
    except Exception as error:
        raise RAGConnectionError() from error
    return store._collection


async def add_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]],
) -> None:
    """Add new chunks or update existing chunks."""
    validate_chunks(chunks, embeddings)
    if not chunks:
        return

    metadatas = [clean_metadata(chunk.metadata) for chunk in chunks]
    try:
        await asyncio.to_thread(
            get_collection().upsert,
            ids=[chunk.id for chunk in chunks],
            documents=[chunk.content for chunk in chunks],
            embeddings=embeddings,
            metadatas=metadatas,
        )
    except RAGError:
        raise
    except Exception as error:
        raise RAGStorageError() from error


async def upsert_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]],
) -> None:
    """Insert new chunks or update existing chunks."""
    await add_chunks(chunks, embeddings)


async def search_chunks(
    embedding: list[float],
    top_k: int,
    filters: dict[str, Any] | None = None,
) -> list[RetrievedChunk]:
    """Search for the most similar document chunks."""
    validate_top_k(top_k)
    validate_embedding(embedding)
    search_options: dict[str, Any] = {
        "query_embeddings": [embedding],
        "n_results": top_k,
        "include": ["documents", "metadatas", "distances"],
    }
    if filters:
        search_options["where"] = build_search_filter(filters)

    try:
        results = await asyncio.to_thread(get_collection().query, **search_options)
    except RAGError:
        raise
    except Exception as error:
        raise RAGStorageError() from error
    return convert_search_results(results)


async def get_chunk(chunk_id: str) -> RetrievedChunk | None:
    """Get one chunk by its original ID."""
    chunks = await get_chunks([chunk_id])
    return chunks[0] if chunks else None


async def get_chunks(chunk_ids: list[str]) -> list[RetrievedChunk]:
    """Get multiple chunks by their original IDs."""
    if not chunk_ids:
        return []

    for chunk_id in chunk_ids:
        validate_chunk_id(chunk_id)

    try:
        results = await asyncio.to_thread(
            get_collection().get,
            ids=chunk_ids,
            include=["documents", "metadatas"],
        )
    except Exception as error:
        raise RAGStorageError() from error

    return convert_get_results(results)


async def delete_chunk(chunk_id: str) -> None:
    """Delete one chunk by ID."""
    validate_chunk_id(chunk_id)
    await delete_chunks([chunk_id])


async def delete_chunks(chunk_ids: list[str]) -> None:
    """Delete multiple chunks by ID."""
    if not chunk_ids:
        return

    for chunk_id in chunk_ids:
        validate_chunk_id(chunk_id)

    try:
        await asyncio.to_thread(get_collection().delete, ids=chunk_ids)
    except Exception as error:
        raise RAGStorageError() from error


async def delete_document(document_id: str) -> None:
    """Delete all chunks belonging to a document."""
    validate_document_id(document_id)
    await delete_by_filter({"document_id": document_id})


async def delete_user(user_id: str) -> None:
    """Delete all chunks belonging to a user."""
    validate_user_id(user_id)
    await delete_by_filter({"user_id": user_id})


async def delete_version(document_id: str, version: int) -> None:
    """Delete chunks belonging to a specific document version."""
    validate_document_id(document_id)
    validate_version(version)
    await delete_by_filter(
        {
            "$and": [
                {"document_id": document_id},
                {"document_version": version},
            ]
        }
    )


async def delete_old_versions(document_id: str, current_version: int) -> None:
    """Delete document versions older than the current version."""
    validate_document_id(document_id)
    validate_version(current_version)
    await delete_by_filter(
        {
            "$and": [
                {"document_id": document_id},
                {"document_version": {"$lt": current_version}},
            ]
        }
    )


async def delete_by_filter(filters: dict[str, Any]) -> None:
    """Delete chunks matching metadata filters."""
    try:
        await asyncio.to_thread(get_collection().delete, where=filters)
    except RAGError:
        raise
    except Exception as error:
        raise RAGStorageError() from error


def validate_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]],
) -> None:
    """Validate chunks and their embeddings before saving."""

    if len(chunks) != len(embeddings):
        raise RAGValidationError()

    chunk_ids: set[str] = set()

    for chunk in chunks:
        if not chunk.id or not chunk.id.strip():
            raise RAGValidationError()

        if chunk.id in chunk_ids:
            raise RAGValidationError()

        chunk_ids.add(chunk.id)

        if not chunk.content or not chunk.content.strip():
            raise RAGValidationError()

    embedding_size: int | None = None

    for embedding in embeddings:
        validate_embedding(embedding)

        if embedding_size is None:
            embedding_size = len(embedding)
        elif len(embedding) != embedding_size:
            raise RAGValidationError()


def validate_embedding(embedding: list[float]) -> None:
    """Validate embedding values."""

    if not embedding:
        raise RAGValidationError()

    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        for value in embedding
    ):
        raise RAGValidationError()


def validate_top_k(top_k: int) -> None:
    """Validate the number of search results."""

    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise RAGValidationError()


def validate_document_id(document_id: str) -> None:
    """Validate a document ID."""

    if not isinstance(document_id, str) or not document_id.strip():
        raise RAGValidationError()


def validate_user_id(user_id: str) -> None:
    """Validate a user ID."""
    if not isinstance(user_id, str) or not user_id.strip():
        raise RAGValidationError()


def validate_chunk_id(chunk_id: str) -> None:
    """Validate a chunk ID."""
    if not isinstance(chunk_id, str) or not chunk_id.strip():
        raise RAGValidationError()


def validate_version(version: int) -> None:
    """Validate a document version."""

    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise RAGValidationError()


def clean_metadata(
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Remove metadata values that ChromaDB cannot store."""

    cleaned_metadata: dict[str, Any] = {}

    for key, value in metadata.items():
        if value is None:
            continue

        if isinstance(value, float) and not math.isfinite(value):
            raise RAGValidationError()

        if isinstance(value, (str, int, float, bool)):
            cleaned_metadata[key] = value

    return cleaned_metadata


def build_search_filter(
    filters: dict[str, Any],
) -> dict[str, Any]:
    """Build a ChromaDB metadata filter."""

    if not filters:
        return {}

    if len(filters) == 1:
        key, value = next(iter(filters.items()))
        return {key: value}

    return {"$and": [{key: value} for key, value in filters.items()]}


def convert_search_results(
    results: dict[str, Any],
) -> list[RetrievedChunk]:
    """Convert ChromaDB results into RetrievedChunk objects."""

    ids_batches = results.get("ids")

    if not isinstance(ids_batches, list) or not ids_batches:
        raise RAGRetrievalError()

    ids = ids_batches[0]

    if not isinstance(ids, list):
        raise RAGRetrievalError()

    if not ids:
        return []

    result_fields: dict[str, list[Any]] = {}

    for field in ("documents", "metadatas", "distances"):
        batches = results.get(field)

        if (
            not isinstance(batches, list)
            or not batches
            or not isinstance(batches[0], list)
            or len(batches[0]) != len(ids)
        ):
            raise RAGRetrievalError()

        result_fields[field] = batches[0]

    contents = result_fields["documents"]
    metadatas = result_fields["metadatas"]
    distances = result_fields["distances"]

    retrieved_chunks: list[RetrievedChunk] = []

    for rank, chunk_id in enumerate(ids, start=1):
        content = contents[rank - 1]
        metadata = metadatas[rank - 1]
        distance = distances[rank - 1]

        if not isinstance(chunk_id, str) or not chunk_id:
            raise RAGRetrievalError()

        if not isinstance(content, str):
            raise RAGRetrievalError()

        if metadata is None:
            metadata = {}

        if not isinstance(metadata, dict):
            raise RAGRetrievalError()

        if (
            isinstance(distance, bool)
            or not isinstance(distance, (int, float))
            or not math.isfinite(distance)
        ):
            raise RAGRetrievalError()

        score = 1 / (1 + max(distance, 0))

        retrieved_chunks.append(
            RetrievedChunk(
                chunk=DocumentChunk(
                    id=chunk_id,
                    content=content,
                    metadata=metadata,
                ),
                score=score,
                rank=rank,
                retrieval_method="vector",
            )
        )

    return retrieved_chunks


def convert_get_results(
    results: dict[str, Any],
) -> list[RetrievedChunk]:
    """Convert ChromaDB get results into RetrievedChunk objects."""
    ids = results.get("ids")
    documents = results.get("documents")
    metadatas = results.get("metadatas")

    if (
        not isinstance(ids, list)
        or not isinstance(documents, list)
        or not isinstance(metadatas, list)
        or len(ids) != len(documents)
        or len(ids) != len(metadatas)
    ):
        raise RAGRetrievalError()

    chunks: list[RetrievedChunk] = []

    for rank, (chunk_id, content, metadata) in enumerate(
        zip(ids, documents, metadatas, strict=True),
        start=1,
    ):
        if not isinstance(chunk_id, str) or not chunk_id:
            raise RAGRetrievalError()
        if not isinstance(content, str):
            raise RAGRetrievalError()
        if metadata is None:
            metadata = {}
        if not isinstance(metadata, dict):
            raise RAGRetrievalError()

        chunks.append(
            RetrievedChunk(
                chunk=DocumentChunk(
                    id=chunk_id,
                    content=content,
                    metadata=metadata,
                ),
                score=0.0,
                rank=rank,
                retrieval_method="vector",
            )
        )

    return chunks
