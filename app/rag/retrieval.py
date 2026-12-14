from __future__ import annotations

from app.rag.chroma import get_vector_store
from app.rag.embedder import get_embedder
from app.rag.models.entities import RetrievedChunk


async def retrieve(
    *,
    question: str,
    user_id: str,
    document_id: str | None = None,
    top_k: int = 5,
) -> list[RetrievedChunk]:
    query_embedding = await get_embedder().embed_query(question)

    filters: dict[str, object] = {
        "user_id": user_id,
    }

    if document_id:
        filters["document_id"] = document_id

    chunks = await get_vector_store().search(
        query_embedding=query_embedding,
        top_k=top_k,
        filters=filters,
    )

    return chunks