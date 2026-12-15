from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy import (
    Enum as SQLAlchemyEnum,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base

if TYPE_CHECKING:
    from app.models.ingestion_job import IngestionJob


class DocumentSourceType(str, Enum):
    FILE = "file"
    URL = "url"
    TEXT = "text"


class DocumentStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    user_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    source_type: Mapped[DocumentSourceType] = mapped_column(
        SQLAlchemyEnum(
            DocumentSourceType,
            name="document_source_type",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=DocumentSourceType.FILE,
    )

    status: Mapped[DocumentStatus] = mapped_column(
        SQLAlchemyEnum(
            DocumentStatus,
            name="document_status",
            values_callable=lambda enum: [item.value for item in enum],
        ),
        nullable=False,
        default=DocumentStatus.ACTIVE,
    )

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )

    original_filename: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    mime_type: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    file_size: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    # Relative path or storage key, not the actual file bytes.
    storage_path: Mapped[str | None] = mapped_column(
        String(1024),
        nullable=True,
    )

    content_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        index=True,
    )

    # Reserved for future URL-based and text-based documents.
    source_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    source_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Keep your existing user relationship if your User model supports it.
    user = relationship(
        "User",
        back_populates="documents",
    )

    ingestion_jobs: Mapped[list[IngestionJob]] = relationship(
        "IngestionJob",
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def _latest_ingestion_job(self) -> IngestionJob | None:
        if not self.ingestion_jobs:
            return None
        return max(
            self.ingestion_jobs,
            key=lambda job: job.created_at,
        )

    @property
    def ingestion_status(self) -> str:
        latest_job = self._latest_ingestion_job()
        return latest_job.status if latest_job else "completed"

    @property
    def ingestion_stage(self) -> str:
        latest_job = self._latest_ingestion_job()
        return latest_job.stage if latest_job else "completed"
