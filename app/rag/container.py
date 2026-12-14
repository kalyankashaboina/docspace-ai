from __future__ import annotations

from dataclasses import dataclass

from app.config.settings import Settings
from app.rag.embeddings.embedder import EmbeddingService
from app.rag.embeddings.sentence_transformer import (
    SentenceTransformerEmbeddingProvider,
)
from app.rag.generation.service import GenerationService
from app.rag.llm.providers.azure_openai import AzureOpenAILLMProvider
from app.rag.llm.service import LLMService
from app.rag.retrieval.retriever import Retriever
from app.rag.service import RAGService
from app.rag.vectorstore.chroma import ChromaVectorStore
from app.rag.vectorstore.store import VectorStore
from app.workers.ingestion_worker import (
    IngestionWorker,
    create_ingestion_worker,
)


@dataclass(slots=True)
class RAGContainer:
    embedding_service: EmbeddingService
    vector_store: VectorStore
    retriever: Retriever
    llm_service: LLMService
    generation_service: GenerationService
    rag_service: RAGService
    ingestion_worker: IngestionWorker


def create_rag_container(
    *,
    settings: Settings,
) -> RAGContainer:
    embedding_provider = SentenceTransformerEmbeddingProvider(
        model_name=settings.embedding_model,
    )

    embedding_service = EmbeddingService(
        provider=embedding_provider,
    )

    vector_store = ChromaVectorStore(
        host=settings.chroma_host,
        port=settings.chroma_port,
        collection_name=settings.chroma_collection_name,
    )

    retriever = Retriever(
        embedding_service=embedding_service,
        vector_store=vector_store,
    )

    llm_provider = AzureOpenAILLMProvider(
        settings=settings,
    )

    llm_service = LLMService(
        provider=llm_provider,
    )

    generation_service = GenerationService(
        llm_service=llm_service,
    )

    rag_service = RAGService(
        retriever=retriever,
        generation_service=generation_service,
    )

    ingestion_worker = create_ingestion_worker(
        embedding_service=embedding_service,
        vector_store=vector_store,
    )

    container = RAGContainer(
        embedding_service=embedding_service,
        vector_store=vector_store,
        retriever=retriever,
        llm_service=llm_service,
        generation_service=generation_service,
        rag_service=rag_service,
        ingestion_worker=ingestion_worker,
    )

    return container
