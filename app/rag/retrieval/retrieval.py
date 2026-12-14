from __future__ import annotations

from uuid import UUID

from app.rag.embedding.embedder import embed_query
from app.rag.models.entities import RetrievedChunk
from app.rag.store.chroma import get_vector_store


async def retrieve_chunks(
    *,
    question: str,
    user_id: str,
    document_id: str | UUID | None = None,
    document_ids: list[str | UUID] | None = None,
    top_k: int = 5,
) -> list[RetrievedChunk]:
    """Retrieve relevant chunks from selected documents."""

    question = validate_question(question)
    user_id = validate_user_id(user_id)
    validate_top_k(top_k)

    normalized_document_ids = normalize_document_ids(
        document_id=document_id,
        document_ids=document_ids,
    )

    if not normalized_document_ids:
        return []

    query_embedding = await embed_query(question)

    filters: dict[str, object] = {
        "document_id": {"$in": normalized_document_ids},
    }

    return await get_vector_store().search_chunks(
        embedding=query_embedding,
        top_k=top_k,
        filters=filters,
    )


def validate_question(question: str) -> str:
    """Validate and normalize the search question."""

    if not isinstance(question, str) or not question.strip():
        raise ValueError("question is required.")

    return question.strip()


def validate_user_id(user_id: str) -> str:
    """Validate and normalize the user ID."""

    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id is required.")

    return user_id.strip()


def validate_top_k(top_k: int) -> None:
    """Validate the number of chunks to retrieve."""

    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be greater than zero.")


def normalize_document_ids(
    *,
    document_id: str | UUID | None = None,
    document_ids: list[str | UUID] | None = None,
) -> list[str]:
    """Validate, normalize, and remove duplicate document IDs."""

    if document_ids is not None and not isinstance(document_ids, list):
        raise ValueError("document_ids must be a list.")

    selected_document_ids = list(document_ids or [])

    if document_id is not None:
        selected_document_ids.append(document_id)

    normalized_document_ids: list[str] = []

    for selected_id in selected_document_ids:
        if not isinstance(selected_id, (str, UUID)):
            raise ValueError("Document IDs must be strings or UUIDs.")

        normalized_id = str(selected_id).strip()

        if not normalized_id:
            raise ValueError("Document IDs cannot be empty.")

        if normalized_id not in normalized_document_ids:
            normalized_document_ids.append(normalized_id)

    return normalized_document_ids
