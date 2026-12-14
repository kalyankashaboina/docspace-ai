from __future__ import annotations

from uuid import UUID

from app.rag.chroma import get_vector_store
from app.rag.embedder import get_embedder
from app.rag.models.entities import RetrievedChunk


async def retrieve(
    *,
    question: str,
    user_id: str,
    document_id: str | UUID | None = None,
    document_ids: list[str | UUID] | None = None,
    top_k: int = 5,
) -> list[RetrievedChunk]:
    """Retrieve relevant chunks from the selected documents."""

    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be greater than zero.")

    if not user_id or not user_id.strip():
        raise ValueError("user_id is required.")

    if not question or not question.strip():
        raise ValueError("question is required.")

    selected_document_ids = list(document_ids or [])
    if document_id is not None:
        selected_document_ids.append(document_id)

    if not selected_document_ids:
        return []

    normalized_document_ids: list[str] = []
    for selected_id in selected_document_ids:
        if not isinstance(selected_id, (str, UUID)):
            raise ValueError("document IDs must be strings or UUIDs.")
        normalized_id = str(selected_id).strip()
        if not normalized_id:
            raise ValueError("document IDs cannot be empty.")
        if normalized_id not in normalized_document_ids:
            normalized_document_ids.append(normalized_id)

    query_embedding = await get_embedder().embed_query(question)

    filters: dict[str, object] = {
        "document_id": {"$in": normalized_document_ids},
    }

    result = await get_vector_store().search_chunks(
        embedding=query_embedding,
        top_k=top_k,
        filters=filters,
    )

    return result
