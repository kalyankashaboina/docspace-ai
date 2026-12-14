from __future__ import annotations

from collections.abc import AsyncIterator

from langchain_core.output_parsers import StrOutputParser

from app.rag.azure_openai import get_llm
from app.rag.models.entities import RetrievedChunk
from app.rag.models.results import RAGAnswer, RAGAnswerStream, Source
from app.rag.prompt import prompt
from app.rag.retrieval import retrieve


class RAGService:
    def __init__(self) -> None:
        self._chain = prompt | get_llm() | StrOutputParser()

    async def answer(
        self,
        question: str,
        *,
        user_id: str,
        document_id: str | None = None,
        document_ids: list[str] | None = None,
        top_k: int = 5,
    ) -> RAGAnswer:
        question = _validate(
            question=question,
            user_id=user_id,
            top_k=top_k,
        )

        chunks = await retrieve(
            question=question,
            user_id=user_id,
            document_id=document_id,
            document_ids=document_ids,
            top_k=top_k,
        )

        context = _build_context(chunks)

        response = await self._chain.ainvoke(
            {
                "question": question,
                "context": context,
            }
        )

        sources = _build_sources(chunks)

        result = RAGAnswer(
            answer=response,
            sources=sources,
            has_context=bool(sources),
        )

        return result

    async def stream_answer(
        self,
        question: str,
        *,
        user_id: str,
        document_ids: list[str] | None = None,
        top_k: int = 5,
    ) -> RAGAnswerStream:
        question = _validate(
            question=question,
            user_id=user_id,
            top_k=top_k,
        )

        chunks = await retrieve(
            question=question,
            user_id=user_id,
            document_ids=document_ids,
            top_k=top_k,
        )

        context = _build_context(chunks)

        sources = _build_sources(chunks)

        result = RAGAnswerStream(
            tokens=self._stream(
                question=question,
                context=context,
            ),
            sources=sources,
            has_context=bool(sources),
        )

        return result

    async def _stream(
        self,
        *,
        question: str,
        context: str,
    ) -> AsyncIterator[str]:
        async for chunk in self._chain.astream(
            {
                "question": question,
                "context": context,
            }
        ):
            if chunk:
                yield chunk


def _build_context(
    chunks: list[RetrievedChunk],
) -> str:
    if not chunks:
        result = "No relevant context was found."

        return result

    context_parts: list[str] = []

    for index, retrieved_chunk in enumerate(
        chunks,
        start=1,
    ):
        chunk = retrieved_chunk.chunk

        source = chunk.metadata.get(
            "file_name",
            "Unknown source",
        )

        context_parts.append(f"[Source {index}: {source}]\n{chunk.content}")

    context = "\n\n".join(context_parts)

    return context


def _build_sources(
    chunks: list[RetrievedChunk],
) -> list[Source]:
    sources = [
        Source(
            document_id=chunk.chunk.metadata["document_id"],
            document_version=chunk.chunk.metadata["document_version"],
            chunk_id=chunk.chunk.id,
            file_name=chunk.chunk.metadata["file_name"],
            score=chunk.score,
        )
        for chunk in chunks
    ]

    return sources


def _validate(
    *,
    question: str,
    user_id: str,
    top_k: int,
) -> str:
    question = question.strip()

    if not question:
        raise ValueError("question is required.")

    if not user_id:
        raise ValueError("user_id is required.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    return question
