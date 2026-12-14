from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.rag.models.enums import SourceType


@dataclass(slots=True)
class DocumentSource:
    document_id: str
    document_version: int
    user_id: str
    source_type: SourceType
    file_name: str | None = None
    source_url: str | None = None


@dataclass(slots=True)
class DocumentChunk:
    id: str
    content: str
    metadata: dict[str, Any] = field(
        default_factory=dict,
    )


@dataclass(slots=True)
class RetrievedChunk:
    chunk: DocumentChunk
    score: float
    rank: int
    retrieval_method: str = "vector"
