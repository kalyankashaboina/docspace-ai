from __future__ import annotations

from app.rag.generation.service import GenerationService
from app.rag.models.results import GenerationResult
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
    ) -> GenerationResult:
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

        retrieved_chunks = await self._retriever.retrieve(
            normalized_question,
            user_id=user_id,
            document_id=document_id,
            top_k=top_k,
        )

        result = await self._generation_service.generate_answer(
            question=normalized_question,
            retrieved_chunks=retrieved_chunks,
        )

        return result
