from __future__ import annotations

from app.rag.generation.service import GenerationService
from app.rag.models.entities import RetrievedChunk
from app.rag.models.results import RAGAnswer, RAGAnswerStream, Source
from app.rag.retrieval.retriever import Retriever


class RAGService:
    def __init__(
        self,
        *,
        retriever: Retriever,
        generation_service: GenerationService,
    ) -> None:
        self._retriever = retriever
        self._generation_service = generation_service

    async def answer(
        self,
        question: str,
        *,
        user_id: str,
        document_id: str | None = None,
        top_k: int = 5,
    ) -> RAGAnswer:
        normalized_question = self._validate_request(
            question=question,
            user_id=user_id,
            top_k=top_k,
        )
        retrieved_chunks = await self._retriever.retrieve(
            normalized_question,
            user_id=user_id,
            document_id=document_id,
            top_k=top_k,
        )

        generation_result = await self._generation_service.generate_answer(
            question=normalized_question,
            retrieved_chunks=retrieved_chunks,
        )

        sources = self._build_sources(
            generation_result.sources,
        )

        return RAGAnswer(
            answer=generation_result.answer,
            sources=sources,
            has_context=bool(sources),
        )

    async def stream_answer(
        self,
        question: str,
        *,
        user_id: str,
        document_id: str | None = None,
        top_k: int = 5,
    ) -> RAGAnswerStream:
        normalized_question = self._validate_request(
            question=question,
            user_id=user_id,
            top_k=top_k,
        )
        retrieved_chunks = await self._retriever.retrieve(
            normalized_question,
            user_id=user_id,
            document_id=document_id,
            top_k=top_k,
        )
        sources = self._build_sources(
            retrieved_chunks,
        )
        tokens = self._generation_service.stream_answer(
            question=normalized_question,
            retrieved_chunks=retrieved_chunks,
        )

        return RAGAnswerStream(
            tokens=tokens,
            sources=sources,
            has_context=bool(sources),
        )

    @staticmethod
    def _build_sources(
        retrieved_chunks: list[RetrievedChunk],
    ) -> list[Source]:
        return [
            Source(
                document_id=retrieved_chunk.chunk.metadata["document_id"],
                document_version=retrieved_chunk.chunk.metadata[
                    "document_version"
                ],
                chunk_id=retrieved_chunk.chunk.id,
                file_name=retrieved_chunk.chunk.metadata["file_name"],
                score=retrieved_chunk.score,
            )
            for retrieved_chunk in retrieved_chunks
        ]

    @staticmethod
    def _validate_request(
        *,
        question: str,
        user_id: str,
        top_k: int,
    ) -> str:
        normalized_question = question.strip()

        if not normalized_question:
            raise ValueError(
                "question is required.",
            )

        if not user_id:
            raise ValueError(
                "user_id is required.",
            )

        if top_k <= 0:
            raise ValueError(
                "top_k must be greater than zero.",
            )

        return normalized_question
