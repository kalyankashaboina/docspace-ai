from __future__ import annotations

import asyncio
import math
from functools import lru_cache
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import AsyncQdrantClient, models

from app.config.settings import settings
from app.rag.exceptions import (
    RAGConnectionError,
    RAGError,
    RAGRetrievalError,
    RAGStorageError,
    RAGValidationError,
)
from app.rag.models.entities import DocumentChunk, RetrievedChunk

CONTENT_FIELD = "content"
METADATA_FIELD = "metadata"
CHUNK_ID_FIELD = "chunk_id"


# ---------------------------------------------------------------------
# Client and collection
# ---------------------------------------------------------------------


@lru_cache(maxsize=1)
def get_client() -> AsyncQdrantClient:
    """Return the cached Qdrant client."""

    try:
        if settings.qdrant_url:
            return AsyncQdrantClient(
                url=settings.qdrant_url,
                api_key=settings.qdrant_api_key or None,
            )

        return AsyncQdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
            api_key=settings.qdrant_api_key or None,
        )
    except Exception as error:
        raise RAGConnectionError() from error


def get_collection_name() -> str:
    """Return the configured collection name."""

    return settings.qdrant_collection_name


async def collection_exists() -> bool:
    """Check whether the collection exists."""

    try:
        return await get_client().collection_exists(
            collection_name=get_collection_name(),
        )
    except Exception as error:
        raise RAGConnectionError() from error


async def health_check() -> None:
    """Verify Qdrant is reachable without creating or changing a collection."""

    try:
        await asyncio.wait_for(get_client().get_collections(), timeout=3)
    except RAGError:
        raise
    except Exception as error:
        raise RAGConnectionError() from error


async def initialize() -> None:
    """Ensure indexes required by user-scoped retrieval exist."""

    try:
        client = get_client()
        collection_name = get_collection_name()
        if not await client.collection_exists(collection_name=collection_name):
            return

        for field_name in ("user_id", "document_id", "document_version"):
            await client.create_payload_index(
                collection_name=collection_name,
                field_name=f"{METADATA_FIELD}.{field_name}",
                field_schema=(
                    models.PayloadSchemaType.INTEGER
                    if field_name == "document_version"
                    else models.PayloadSchemaType.KEYWORD
                ),
            )
    except RAGError:
        raise
    except Exception as error:
        raise RAGConnectionError() from error


async def ensure_collection(vector_size: int) -> None:
    """Create the collection when it does not exist."""

    validate_vector_size(vector_size)

    try:
        client = get_client()
        collection_name = get_collection_name()

        exists = await client.collection_exists(
            collection_name=collection_name,
        )

        if exists:
            info = await client.get_collection(
                collection_name=collection_name,
            )

            vectors = info.config.params.vectors
            if not isinstance(vectors, models.VectorParams):
                raise RAGValidationError()

            configured_size = vectors.size

            if configured_size != vector_size:
                raise RAGValidationError()

            return

        await client.create_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(
                size=vector_size,
                distance=models.Distance.COSINE,
            ),
        )
        await initialize()

    except RAGError:
        raise
    except Exception as error:
        raise RAGConnectionError() from error


async def get_collection_info() -> Any:
    """Get collection information."""

    try:
        return await get_client().get_collection(
            collection_name=get_collection_name(),
        )
    except Exception as error:
        raise RAGStorageError() from error


# ---------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------


async def add_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]],
) -> None:
    """Insert new chunks. Existing chunk IDs are rejected."""

    validate_chunks(chunks, embeddings)

    if not chunks:
        return

    try:
        await ensure_collection(len(embeddings[0]))

        point_ids = [generate_point_id(chunk.id) for chunk in chunks]

        existing = await get_points(point_ids)

        if existing:
            raise RAGValidationError()

        await save_chunks(chunks, embeddings)

    except RAGError:
        raise
    except Exception as error:
        raise RAGStorageError() from error


async def update_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]],
) -> None:
    """Update existing chunks and their vectors."""

    validate_chunks(chunks, embeddings)

    if not chunks:
        return

    try:
        point_ids = [generate_point_id(chunk.id) for chunk in chunks]

        existing = await get_points(point_ids)

        existing_ids = {point.id for point in existing}

        if existing_ids != set(point_ids):
            raise RAGValidationError()

        await save_chunks(chunks, embeddings)

    except RAGError:
        raise
    except Exception as error:
        raise RAGStorageError() from error


async def upsert_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]],
) -> None:
    """Insert new chunks or update existing chunks."""

    validate_chunks(chunks, embeddings)

    if not chunks:
        return

    try:
        await ensure_collection(len(embeddings[0]))
        await save_chunks(chunks, embeddings)

    except RAGError:
        raise
    except Exception as error:
        raise RAGStorageError() from error


async def save_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]],
) -> None:
    """Save chunks using Qdrant upsert."""

    points = [
        models.PointStruct(
            id=generate_point_id(chunk.id),
            vector=embedding,
            payload={
                CHUNK_ID_FIELD: chunk.id,
                CONTENT_FIELD: chunk.content,
                METADATA_FIELD: clean_metadata(chunk.metadata),
            },
        )
        for chunk, embedding in zip(
            chunks,
            embeddings,
            strict=True,
        )
    ]

    await get_client().upsert(
        collection_name=get_collection_name(),
        points=points,
        wait=True,
    )


# ---------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------


async def get_chunk(
    chunk_id: str,
) -> RetrievedChunk | None:
    """Get one chunk by its original ID."""

    validate_chunk_id(chunk_id)

    points = await get_points([generate_point_id(chunk_id)])

    if not points:
        return None

    return convert_point(points[0], rank=1)


async def get_chunks(
    chunk_ids: list[str],
) -> list[RetrievedChunk]:
    """Get multiple chunks by their original IDs."""

    if not chunk_ids:
        return []

    for chunk_id in chunk_ids:
        validate_chunk_id(chunk_id)

    points = await get_points([generate_point_id(chunk_id) for chunk_id in chunk_ids])

    points_by_id = {point.id: point for point in points}

    retrieved: list[RetrievedChunk] = []

    for chunk_id in chunk_ids:
        point = points_by_id.get(generate_point_id(chunk_id))

        if point is not None:
            retrieved.append(
                convert_point(
                    point,
                    rank=len(retrieved) + 1,
                )
            )

    return retrieved


async def get_points(
    point_ids: list[str],
) -> list[Any]:
    """Retrieve Qdrant points by their IDs."""

    if not point_ids:
        return []

    try:
        return await get_client().retrieve(
            collection_name=get_collection_name(),
            ids=point_ids,
            with_payload=True,
            with_vectors=False,
        )
    except Exception as error:
        raise RAGStorageError() from error


async def delete_points(point_ids: list[str]) -> None:
    """Delete Qdrant points by their IDs."""

    if not point_ids or not await collection_exists():
        return

    try:
        await get_client().delete(
            collection_name=get_collection_name(),
            points_selector=models.PointIdsList(points=[*point_ids]),
            wait=True,
        )
    except Exception as error:
        raise RAGStorageError() from error


# ---------------------------------------------------------------------
# Update metadata
# ---------------------------------------------------------------------


async def update_chunk_metadata(
    chunk_id: str,
    metadata: dict[str, Any],
) -> None:
    """Update metadata without replacing the vector or content."""

    validate_chunk_id(chunk_id)

    try:
        await get_client().set_payload(
            collection_name=get_collection_name(),
            payload={
                METADATA_FIELD: clean_metadata(metadata),
            },
            points=[generate_point_id(chunk_id)],
            wait=True,
        )

    except Exception as error:
        raise RAGStorageError() from error


# ---------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------


async def search_chunks(
    embedding: list[float],
    top_k: int,
    filters: dict[str, Any] | None = None,
) -> list[RetrievedChunk]:
    """Search chunks by vector similarity."""

    validate_embedding(embedding)
    validate_top_k(top_k)

    try:
        query_filter = build_search_filter(filters) if filters else None

        results = await get_client().query_points(
            collection_name=get_collection_name(),
            query=embedding,
            query_filter=query_filter,
            limit=top_k,
            with_payload=True,
            with_vectors=False,
        )

        return convert_search_results(results.points)

    except RAGError:
        raise
    except Exception as error:
        raise RAGRetrievalError() from error


# ---------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------


async def delete_chunk(chunk_id: str) -> None:
    """Delete one chunk by ID."""

    validate_chunk_id(chunk_id)

    await delete_points([generate_point_id(chunk_id)])


async def delete_chunks(chunk_ids: list[str]) -> None:
    """Delete multiple chunks by ID."""

    if not chunk_ids:
        return

    for chunk_id in chunk_ids:
        validate_chunk_id(chunk_id)

    await delete_points([generate_point_id(chunk_id) for chunk_id in chunk_ids])


async def delete_document(document_id: str) -> None:
    """Delete all chunks belonging to a document."""

    validate_document_id(document_id)

    await delete_by_filter({"document_id": document_id})


async def delete_user(user_id: str) -> None:
    """Delete all chunks belonging to a user."""

    validate_user_id(user_id)
    await delete_by_filter({"user_id": user_id})


async def delete_version(
    document_id: str,
    version: int,
) -> None:
    """Delete a specific document version."""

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


async def delete_old_versions(
    document_id: str,
    current_version: int,
) -> None:
    """Delete versions older than the current version."""

    validate_document_id(document_id)
    validate_version(current_version)

    await delete_by_filter(
        {
            "$and": [
                {"document_id": document_id},
                {
                    "document_version": {
                        "$lt": current_version,
                    }
                },
            ]
        }
    )


async def delete_by_filter(
    filters: dict[str, Any],
) -> None:
    """Delete points matching metadata filters."""

    if not await collection_exists():
        return

    query_filter = build_search_filter(filters)

    try:
        await get_client().delete(
            collection_name=get_collection_name(),
            points_selector=models.FilterSelector(
                filter=query_filter,
            ),
            wait=True,
        )

    except Exception as error:
        raise RAGStorageError() from error


async def delete_collection() -> None:
    """Delete the entire configured collection."""

    try:
        if not await collection_exists():
            return

        await get_client().delete_collection(
            collection_name=get_collection_name(),
        )
    except Exception as error:
        raise RAGStorageError() from error


# ---------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------


def validate_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]],
) -> None:
    """Validate chunks and embeddings."""

    if len(chunks) != len(embeddings):
        raise RAGValidationError()

    chunk_ids = set()

    for chunk in chunks:
        validate_chunk_id(chunk.id)

        if chunk.id in chunk_ids:
            raise RAGValidationError()

        chunk_ids.add(chunk.id)

        if not chunk.content or not chunk.content.strip():
            raise RAGValidationError()

        clean_metadata(chunk.metadata)

    embedding_size = None

    for embedding in embeddings:
        validate_embedding(embedding)

        if embedding_size is None:
            embedding_size = len(embedding)
        elif len(embedding) != embedding_size:
            raise RAGValidationError()


def validate_embedding(
    embedding: list[float],
) -> None:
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


def validate_vector_size(vector_size: int) -> None:
    """Validate vector dimensions."""

    if (
        isinstance(vector_size, bool)
        or not isinstance(vector_size, int)
        or vector_size < 1
    ):
        raise RAGValidationError()


def validate_top_k(top_k: int) -> None:
    """Validate result count."""

    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise RAGValidationError()


def validate_chunk_id(chunk_id: str) -> None:
    """Validate chunk ID."""

    if not isinstance(chunk_id, str) or not chunk_id.strip():
        raise RAGValidationError()


def validate_document_id(document_id: str) -> None:
    """Validate document ID."""

    if not isinstance(document_id, str) or not document_id.strip():
        raise RAGValidationError()


def validate_user_id(user_id: str) -> None:
    """Validate a user ID."""

    if not isinstance(user_id, str) or not user_id.strip():
        raise RAGValidationError()


def validate_version(version: int) -> None:
    """Validate document version."""

    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise RAGValidationError()


# ---------------------------------------------------------------------
# Metadata and filters
# ---------------------------------------------------------------------


def clean_metadata(
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Clean metadata for Qdrant payload storage."""

    if not isinstance(metadata, dict):
        raise RAGValidationError()

    cleaned = {}

    for key, value in metadata.items():
        if not isinstance(key, str) or not key.strip():
            raise RAGValidationError()

        if value is None:
            continue

        if isinstance(value, float) and not math.isfinite(value):
            raise RAGValidationError()

        if isinstance(value, (str, int, float, bool)):
            cleaned[key] = value

    return cleaned


def build_search_filter(
    filters: dict[str, Any],
) -> models.Filter:
    """Build a native Qdrant filter."""

    if not isinstance(filters, dict) or not filters:
        raise RAGValidationError()

    conditions: list[models.Condition] = [
        build_filter_condition(key, value) for key, value in filters.items()
    ]

    return models.Filter(must=conditions)


def build_filter_condition(
    key: str,
    value: Any,
) -> models.Condition:
    """Build an individual Qdrant filter condition."""

    if key in {"$and", "$or"}:
        if not isinstance(value, list) or not value:
            raise RAGValidationError()

        conditions: list[models.Condition] = []

        for item in value:
            if not isinstance(item, dict) or len(item) != 1:
                raise RAGValidationError()

            nested_key, nested_value = next(iter(item.items()))

            conditions.append(build_filter_condition(nested_key, nested_value))

        if key == "$and":
            return models.Filter(must=conditions)

        return models.Filter(should=conditions)

    if not isinstance(key, str) or not key.strip():
        raise RAGValidationError()

    payload_key = f"{METADATA_FIELD}.{key}"

    if isinstance(value, dict):
        if len(value) != 1:
            raise RAGValidationError()

        operator, operand = next(iter(value.items()))

        if operator == "$in":
            if not isinstance(operand, list) or not operand:
                raise RAGValidationError()

            if any(
                isinstance(item, float)
                and not math.isfinite(item)
                or not isinstance(item, (str, int, float, bool))
                for item in operand
            ):
                raise RAGValidationError()

            return models.FieldCondition(
                key=payload_key,
                match=models.MatchAny(any=operand),
            )

        if (
            isinstance(operand, bool)
            or not isinstance(operand, (int, float))
            or not math.isfinite(operand)
        ):
            raise RAGValidationError()

        operators = {
            "$lt": {"lt": operand},
            "$lte": {"lte": operand},
            "$gt": {"gt": operand},
            "$gte": {"gte": operand},
        }

        if operator not in operators:
            raise RAGValidationError()

        return models.FieldCondition(
            key=payload_key,
            range=models.Range(**operators[operator]),
        )

    if (
        not isinstance(value, (str, int, float, bool))
        or isinstance(value, float)
        and not math.isfinite(value)
    ):
        raise RAGValidationError()

    if isinstance(value, float):
        return models.FieldCondition(
            key=payload_key,
            range=models.Range(gte=value, lte=value),
        )

    return models.FieldCondition(
        key=payload_key,
        match=models.MatchValue(value=value),
    )


# ---------------------------------------------------------------------
# Result conversion
# ---------------------------------------------------------------------


def generate_point_id(chunk_id: str) -> str:
    """Generate a stable Qdrant UUID from a chunk ID."""

    return str(uuid5(NAMESPACE_URL, f"rag-chunk:{chunk_id}"))


def convert_point(
    point: Any,
    rank: int,
) -> RetrievedChunk:
    """Convert a Qdrant point into a RetrievedChunk."""

    payload = point.payload

    if not isinstance(payload, dict):
        raise RAGRetrievalError()

    chunk_id = payload.get(CHUNK_ID_FIELD)
    content = payload.get(CONTENT_FIELD)
    metadata = payload.get(METADATA_FIELD, {})

    if not isinstance(chunk_id, str) or not chunk_id:
        raise RAGRetrievalError()

    if not isinstance(content, str):
        raise RAGRetrievalError()

    if not isinstance(metadata, dict):
        raise RAGRetrievalError()

    return RetrievedChunk(
        chunk=DocumentChunk(
            id=chunk_id,
            content=content,
            metadata=metadata,
        ),
        score=0.0,
        rank=rank,
        retrieval_method="vector",
    )


def convert_search_results(
    results: list[Any],
) -> list[RetrievedChunk]:
    """Convert Qdrant search results into RetrievedChunk objects."""

    if not isinstance(results, list):
        raise RAGRetrievalError()

    retrieved = []

    for rank, point in enumerate(results, start=1):
        chunk = convert_point(point, rank)
        similarity = point.score

        if (
            isinstance(similarity, bool)
            or not isinstance(similarity, (int, float))
            or not math.isfinite(similarity)
        ):
            raise RAGRetrievalError()

        score = max(
            0.0,
            min(1.0, (similarity + 1.0) / 2.0),
        )

        retrieved.append(
            RetrievedChunk(
                chunk=chunk.chunk,
                score=score,
                rank=rank,
                retrieval_method="vector",
            )
        )

    return retrieved
