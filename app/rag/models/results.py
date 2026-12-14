from dataclasses import dataclass

from app.rag.models.entities import RetrievedChunk


@dataclass(slots=True)
class RetrievalResult:
    chunks: list[RetrievedChunk]


@dataclass(slots=True)
class GenerationResult:
    answer: str
    sources: list[RetrievedChunk]
