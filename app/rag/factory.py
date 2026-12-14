from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from app.config.settings import settings

if TYPE_CHECKING:
    from app.rag.chroma import ChromaVectorStore
    from app.rag.embedder import Embedder
    from app.rag.service import RAGService


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    from app.rag.embedder import Embedder

    return Embedder(
        model_name=settings.embedding_model,
    )


@lru_cache(maxsize=1)
def get_vector_store() -> ChromaVectorStore:
    from app.rag.chroma import ChromaVectorStore

    return ChromaVectorStore(
        host=settings.chroma_host,
        port=settings.chroma_port,
        collection_name=settings.chroma_collection_name,
    )


@lru_cache(maxsize=1)
def get_rag_service() -> RAGService:
    from app.rag.azure_openai import AzureOpenAI
    from app.rag.service import RAGService

    return RAGService(
        embedder=get_embedder(),
        vector_store=get_vector_store(),
        llm=AzureOpenAI(
            settings=settings,
        ),
    )
