from __future__ import annotations

from collections.abc import AsyncIterator

from app.rag.llm.service import LLMService
from app.rag.models.entities import RetrievedChunk
from app.rag.models.results import GenerationResult


class GenerationService:
    def __init__(
        self,
        *,
        llm_service: LLMService,
    ) -> None:
        self._llm_service = llm_service

    async def generate_answer(
        self,
        question: str,
        retrieved_chunks: list[RetrievedChunk],
    ) -> GenerationResult:
        normalized_question = question.strip()

        if not normalized_question:
            raise ValueError(
                "question is required.",
            )

        context = self._build_context(
            retrieved_chunks,
        )

        prompt = self._build_prompt(
            question=normalized_question,
            context=context,
        )

        answer = await self._llm_service.generate(
            prompt,
        )

        result = GenerationResult(
            answer=answer,
            sources=retrieved_chunks,
        )

        return result

    async def stream_answer(
        self,
        question: str,
        retrieved_chunks: list[RetrievedChunk],
    ) -> AsyncIterator[str]:
        normalized_question = question.strip()

        if not normalized_question:
            raise ValueError(
                "question is required.",
            )

        context = self._build_context(
            retrieved_chunks,
        )
        prompt = self._build_prompt(
            question=normalized_question,
            context=context,
        )

        async for token in self._llm_service.stream(
            prompt,
        ):
            yield token

    @staticmethod
    def _build_context(
        retrieved_chunks: list[RetrievedChunk],
    ) -> str:
        if not retrieved_chunks:
            result = "No relevant context was found."

            return result

        context_parts: list[str] = []

        for index, retrieved_chunk in enumerate(
            retrieved_chunks,
            start=1,
        ):
            chunk = retrieved_chunk.chunk

            source = chunk.metadata.get(
                "file_name",
                "Unknown source",
            )

            context_part = f"[Source {index}: {source}]\n{chunk.content}"

            context_parts.append(
                context_part,
            )

        result = "\n\n".join(
            context_parts,
        )

        return result

    @staticmethod
    def _build_prompt(
        *,
        question: str,
        context: str,
    ) -> str:
        prompt = f"""
You are a helpful AI assistant.

Answer the user's question using the provided context.

Rules:
- Use the context as the primary source of truth.
- Do not invent information that is not supported by the context.
- If the context does not contain enough information,
  clearly say that you do not have enough information.
- Keep the answer concise and relevant.

Context:
{context}

Question:
{question}

Answer:
""".strip()

        return prompt
