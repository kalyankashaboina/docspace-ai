from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base

if TYPE_CHECKING:
    from app.models.document import Document


class IngestionJobType(str, Enum):
    INGEST = "ingest"
    DELETE = "delete"


class IngestionJobStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class IngestionStage(str, Enum):
    QUEUED = "queued"
    LOADING = "loading"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    INDEXING = "indexing"
    COMPLETED = "completed"
    FAILED = "failed"


class IngestionJob(Base):
    __tablename__ = "ingestion_jobs"

    __table_args__ = (
        Index(
            "ix_ingestion_jobs_document_status",
            "document_id",
            "status",
        ),
        Index(
            "ix_ingestion_jobs_status_created_at",
            "status",
            "created_at",
        ),
    )

    # =========================================================
    # ID
    # =========================================================

    id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    # =========================================================
    # DOCUMENT
    # =========================================================

    document_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey(
            "documents.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    document_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # =========================================================
    # JOB TYPE
    # =========================================================

    job_type: Mapped[IngestionJobType] = mapped_column(
        String(32),
        nullable=False,
        default=IngestionJobType.INGEST,
        server_default=IngestionJobType.INGEST.value,
        index=True,
    )

    # =========================================================
    # JOB STATE
    # =========================================================

    status: Mapped[IngestionJobStatus] = mapped_column(
        String(32),
        nullable=False,
        default=IngestionJobStatus.QUEUED,
        server_default=IngestionJobStatus.QUEUED.value,
        index=True,
    )

    stage: Mapped[IngestionStage] = mapped_column(
        String(32),
        nullable=False,
        default=IngestionStage.QUEUED,
        server_default=IngestionStage.QUEUED.value,
    )

    # =========================================================
    # PROGRESS
    # =========================================================

    processed_units: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    total_units: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    processed_chunks: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    indexed_chunks: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    # =========================================================
    # RETRY
    # =========================================================

    retry_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    # =========================================================
    # ERROR
    # =========================================================

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # =========================================================
    # TIMESTAMPS
    # =========================================================

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # =========================================================
    # RELATIONSHIP
    # =========================================================

    document: Mapped["Document"] = relationship(
        "Document",
        back_populates="ingestion_jobs",
    )