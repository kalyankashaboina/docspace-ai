from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from app.rag.embedding.embedder import embed_query
from app.rag.exceptions import RAGValidationError
from app.rag.models.entities import RetrievedChunk
from app.rag.store.factory import get_vector_store


async def retrieve_chunks(
    *,
    question: str,
    user_id: str,
    document_id: str | UUID | None = None,
    document_ids: Sequence[str | UUID] | None = None,
    top_k: int = 5,
) -> list[RetrievedChunk]:
    """Retrieve chunks belonging exclusively to the requested user."""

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
        "user_id": user_id,
        "document_id": {
            "$in": normalized_document_ids,
        },
    }

    chunks = await get_vector_store().search_chunks(
        embedding=query_embedding,
        top_k=top_k,
        filters=filters,
    )

    # Never allow another user's chunks into the LLM context.
    for retrieved in chunks:
        metadata = retrieved.chunk.metadata

        if metadata.get("user_id") != user_id:
            raise RAGValidationError()

        if metadata.get("document_id") not in normalized_document_ids:
            raise RAGValidationError()

    return chunks


def validate_question(question: str) -> str:
    if not isinstance(question, str) or not question.strip():
        raise RAGValidationError()

    return question.strip()


def validate_user_id(user_id: str) -> str:
    if not isinstance(user_id, str) or not user_id.strip():
        raise RAGValidationError()

    return user_id.strip()


def validate_top_k(top_k: int) -> None:
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise RAGValidationError()


def normalize_document_ids(
    *,
    document_id: str | UUID | None = None,
    document_ids: Sequence[str | UUID] | None = None,
) -> list[str]:

    if document_ids is not None and (
        not isinstance(document_ids, Sequence) or isinstance(document_ids, str | bytes)
    ):
        raise RAGValidationError()

    selected_document_ids = list(document_ids or [])

    if document_id is not None:
        selected_document_ids.append(document_id)

    normalized_document_ids: list[str] = []

    for selected_id in selected_document_ids:
        if not isinstance(selected_id, (str, UUID)):
            raise RAGValidationError()

        normalized_id = str(selected_id).strip()

        if not normalized_id:
            raise RAGValidationError()

        if normalized_id not in normalized_document_ids:
            normalized_document_ids.append(normalized_id)

    return normalized_document_ids
