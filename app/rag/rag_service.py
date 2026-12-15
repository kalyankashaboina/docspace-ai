from __future__ import annotations

import re
from collections.abc import AsyncIterator, Sequence
from pathlib import PurePosixPath
from urllib.parse import urlsplit
from uuid import UUID

from langchain_core.language_models import BaseChatModel

from app.rag.exceptions import (
    RAGGenerationError,
    RAGRetrievalError,
    RAGValidationError,
)
from app.rag.generation.lcel import build_rag_chain
from app.rag.models.entities import RetrievedChunk
from app.rag.models.results import RAGAnswer, RAGAnswerStream, Source
from app.rag.retrieval.retrieval import retrieve_chunks

GREETING_PHRASES = {
    "hi",
    "hi there",
    "hello",
    "hello there",
    "hey",
    "hey there",
    "hiya",
    "howdy",
    "greetings",
    "good morning",
    "good afternoon",
    "good evening",
}
GREETING_RESPONSE = "Hi! How can I help you with your documents today?"


class RAGService:
    """Coordinate retrieval and answer generation."""

    def __init__(self, *, llm: BaseChatModel | None = None) -> None:
        self.generation_chain = build_rag_chain(llm=llm)

    async def answer(
        self,
        question: str,
        *,
        user_id: str,
        document_id: str | UUID | None = None,
        document_ids: Sequence[str | UUID] | None = None,
        top_k: int = 5,
    ) -> RAGAnswer:
        question = validate_question(
            question=question,
            user_id=user_id,
            top_k=top_k,
        )

        if is_simple_greeting(question):
            return RAGAnswer(
                answer=GREETING_RESPONSE,
                sources=[],
                has_context=False,
            )

        chunks = await retrieve_chunks(
            question=question,
            user_id=user_id,
            document_id=document_id,
            document_ids=document_ids,
            top_k=top_k,
        )

        context = build_context(chunks)

        try:
            answer = await self.generation_chain.ainvoke(
                {
                    "question": question,
                    "context": context,
                }
            )
        except Exception as error:
            raise RAGGenerationError() from error

        if not answer.strip():
            raise RAGGenerationError()

        sources = build_sources(chunks)

        return RAGAnswer(
            answer=answer,
            sources=sources,
            has_context=bool(sources),
        )

    async def stream_answer(
        self,
        question: str,
        *,
        user_id: str,
        document_id: str | UUID | None = None,
        document_ids: Sequence[str | UUID] | None = None,
        top_k: int = 5,
    ) -> RAGAnswerStream:
        question = validate_question(
            question=question,
            user_id=user_id,
            top_k=top_k,
        )

        if is_simple_greeting(question):
            return RAGAnswerStream(
                tokens=stream_response(GREETING_RESPONSE),
                sources=[],
                has_context=False,
            )

        chunks = await retrieve_chunks(
            question=question,
            user_id=user_id,
            document_id=document_id,
            document_ids=document_ids,
            top_k=top_k,
        )

        context = build_context(chunks)
        sources = build_sources(chunks)

        return RAGAnswerStream(
            tokens=self.stream_generation(
                question=question,
                context=context,
            ),
            sources=sources,
            has_context=bool(sources),
        )

    async def stream_generation(
        self,
        *,
        question: str,
        context: str,
    ) -> AsyncIterator[str]:
        has_answer_text = False

        answer_stream = self.generation_chain.astream(
            {
                "question": question,
                "context": context,
            }
        )

        try:
            try:
                async for token in answer_stream:
                    if token:
                        has_answer_text = has_answer_text or bool(token.strip())
                        yield token
            except Exception as error:
                raise RAGGenerationError() from error
        finally:
            close_stream = getattr(answer_stream, "aclose", None)

            if close_stream is not None:
                await close_stream()

        if not has_answer_text:
            raise RAGGenerationError()


def validate_question(
    *,
    question: str,
    user_id: str,
    top_k: int,
) -> str:
    """Validate question and retrieval parameters."""

    question = question.strip()

    if not question:
        raise RAGValidationError()

    if not user_id or not user_id.strip():
        raise RAGValidationError()

    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise RAGValidationError()

    return question


def is_simple_greeting(question: str) -> bool:
    normalized = re.sub(r"[^\w\s]", "", question.casefold()).strip()
    return normalized in GREETING_PHRASES


async def stream_response(response: str) -> AsyncIterator[str]:
    yield response


def build_context(chunks: list[RetrievedChunk]) -> str:
    """Build prompt context from retrieved chunks."""

    if not chunks:
        return "No relevant context was found."

    context_parts: list[str] = []

    for index, retrieved_chunk in enumerate(chunks, start=1):
        chunk = retrieved_chunk.chunk

        context_parts.append(
            f"[Source {index}: {get_source_name(chunk.metadata)}]\n{chunk.content}"
        )

    return "\n\n".join(context_parts)


def build_sources(chunks: list[RetrievedChunk]) -> list[Source]:
    """Build source references from retrieved chunks."""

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
            raise RAGRetrievalError()

        sources.append(
            Source(
                document_id=document_id,
                document_version=document_version,
                chunk_id=retrieved_chunk.chunk.id,
                file_name=get_source_name(metadata),
                score=retrieved_chunk.score,
            )
        )

    return sources


def get_source_name(metadata: dict[str, object]) -> str:
    """Get a readable source name from chunk metadata."""

    file_name = metadata.get("file_name")

    if isinstance(file_name, str) and file_name.strip():
        parsed_file_url = urlsplit(file_name)

        if parsed_file_url.scheme in {"http", "https"} and parsed_file_url.hostname:
            return PurePosixPath(parsed_file_url.path).name or parsed_file_url.hostname

        return file_name

    source_url = metadata.get("url")

    if isinstance(source_url, str):
        parsed_source_url = urlsplit(source_url)

        return (
            PurePosixPath(parsed_source_url.path).name
            or parsed_source_url.hostname
            or "Unknown source"
        )

    return str(file_name) if file_name else "Unknown source"
