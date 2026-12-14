from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import PurePosixPath
from urllib.parse import urlsplit
from uuid import UUID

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
        document_id: str | UUID | None = None,
        document_ids: list[str | UUID] | None = None,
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
        if not response.strip():
            raise ValueError("The RAG service returned an empty answer.")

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
        document_id: str | UUID | None = None,
        document_ids: list[str | UUID] | None = None,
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
            document_id=document_id,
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
        has_answer_text = False
        stream = self._chain.astream(
            {
                "question": question,
                "context": context,
            }
        )
        try:
            async for chunk in stream:
                if chunk:
                    has_answer_text = has_answer_text or bool(chunk.strip())
                    yield chunk
        finally:
            close = getattr(stream, "aclose", None)
            if close is not None:
                await close()

        if not has_answer_text:
            raise ValueError("The RAG service returned an empty answer.")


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
        context_parts.append(
            f"[Source {index}: {_source_name(chunk.metadata)}]\n{chunk.content}"
        )

    context = "\n\n".join(context_parts)

    return context


def _build_sources(
    chunks: list[RetrievedChunk],
) -> list[Source]:
    sources: list[Source] = []
    for retrieved_chunk in chunks:
        metadata = retrieved_chunk.chunk.metadata
        document_id = metadata.get("document_id")
        document_version = metadata.get("document_version")
        if (
            document_id is None
            or document_version is None
            or isinstance(document_version, bool)
            or not isinstance(document_version, int)
            or document_version < 1
        ):
            raise ValueError(
                f"Retrieved chunk {retrieved_chunk.chunk.id!r} is missing "
                "valid document source metadata."
            )

        sources.append(
            Source(
                document_id=document_id,
                document_version=document_version,
                chunk_id=retrieved_chunk.chunk.id,
                file_name=_source_name(metadata),
                score=retrieved_chunk.score,
            )
        )

    return sources


def _source_name(metadata: dict[str, object]) -> str:
    file_name = metadata.get("file_name")
    if isinstance(file_name, str) and file_name.strip():
        file_url = urlsplit(file_name)
        if file_url.scheme in {"http", "https"} and file_url.hostname:
            return PurePosixPath(file_url.path).name or file_url.hostname
        return file_name

    source_url = metadata.get("url")
    if isinstance(source_url, str):
        parsed_url = urlsplit(source_url)
        return (
            PurePosixPath(parsed_url.path).name
            or parsed_url.hostname
            or "Unknown source"
        )

    return str(file_name) if file_name else "Unknown source"


def _validate(
    *,
    question: str,
    user_id: str,
    top_k: int,
) -> str:
    question = question.strip()

    if not question:
        raise ValueError("question is required.")

    if not user_id or not user_id.strip():
        raise ValueError("user_id is required.")

    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    return question
