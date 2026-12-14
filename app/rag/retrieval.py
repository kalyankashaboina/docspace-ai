
from __future__ import annotations

from app.rag.chroma import get_vector_store
from app.rag.embedder import get_embedder
from app.rag.models.entities import RetrievedChunk


async def retrieve(
    *,
    question: str,
    user_id: str,
    document_ids: list[str] | None = None,
    top_k: int = 5,
) -> list[RetrievedChunk]:
    """Retrieve relevant chunks from the selected documents."""

    if top_k < 1:
        raise ValueError("top_k must be greater than zero.")

    if not user_id:
        raise ValueError("user_id is required.")

    # None or an empty list means there are no eligible documents.
    if not document_ids:
        return []

    # Convert UUID objects to strings for ChromaDB JSON serialization.
    normalized_document_ids = [
        str(document_id) for document_id in document_ids
    ]

    query_embedding = await get_embedder().embed_query(question)

    # The IDs come from the current user's active documents in the database.
    # Filter by ID alone so chunks indexed before user_id metadata was added
    # remain retrievable.
    filters: dict[str, object] = {
        "document_id": {"$in": normalized_document_ids},
    }

    result= await get_vector_store().search_chunks(
        embedding=query_embedding,
        top_k=top_k,
        filters=filters,
    )

    return result
