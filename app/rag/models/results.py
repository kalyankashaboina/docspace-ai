from collections.abc import AsyncIterator
from dataclasses import dataclass
from uuid import UUID

from pydantic import BaseModel

from app.rag.models.entities import RetrievedChunk


class Source(BaseModel):
    document_id: UUID
    document_version: int
    chunk_id: str
    file_name: str
    score: float | None = None


class RAGAnswer(BaseModel):
    answer: str
    sources: list[Source]
    has_context: bool


@dataclass(slots=True)
class RAGAnswerStream:
    tokens: AsyncIterator[str]
    sources: list[Source]
    has_context: bool


@dataclass(slots=True)
class RetrievalResult:
    chunks: list[RetrievedChunk]


@dataclass(slots=True)
class GenerationResult:
    answer: str
    sources: list[RetrievedChunk]
