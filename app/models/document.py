from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config.database import Base

if TYPE_CHECKING:
    from app.models.ingestion_job import IngestionJob
    from app.models.user import User


class DocumentSourceType(str, Enum):
    FILE = "file"
    URL = "url"
    TEXT = "text"


class DocumentStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class Document(Base):
    __tablename__ = "documents"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "content_hash",
            name="uq_documents_user_content_hash",
        ),
        Index(
            "ix_documents_user_status",
            "user_id",
            "status",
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
    # OWNER
    # =========================================================

    user_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey(
            "users.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    # =========================================================
    # DOCUMENT INFORMATION
    # =========================================================

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    source_type: Mapped[DocumentSourceType] = mapped_column(
        String(20),
        nullable=False,
        default=DocumentSourceType.FILE,
        server_default=DocumentSourceType.FILE.value,
        index=True,
    )

    status: Mapped[DocumentStatus] = mapped_column(
        String(20),
        nullable=False,
        default=DocumentStatus.ACTIVE,
        server_default=DocumentStatus.ACTIVE.value,
        index=True,
    )

    # =========================================================
    # VERSION
    # =========================================================

    version: Mapped[int] = mapped_column(
        default=1,
        server_default="1",
        nullable=False,
    )

    # =========================================================
    # FILE INFORMATION
    # =========================================================

    original_filename: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    mime_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    file_size: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )

    storage_path: Mapped[str | None] = mapped_column(
        String(1024),
        nullable=True,
    )

    # Deferred legacy data is cleared when the worker migrates old uploads to disk.
    file_data: Mapped[bytes | None] = mapped_column(
        LargeBinary,
        nullable=True,
        deferred=True,
    )

    # =========================================================
    # DUPLICATE DETECTION
    # =========================================================

    content_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        index=True,
    )

    # =========================================================
    # FUTURE SOURCE TYPES
    # =========================================================
    #
    # Keep these nullable for future URL/TEXT documents.
    # They are NOT used by the current file-upload flow.
    #

    source_url: Mapped[str | None] = mapped_column(
        String(2000),
        nullable=True,
    )

    source_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # =========================================================
    # AUDIT
    # =========================================================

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

    user: Mapped["User"] = relationship(
        "User",
        back_populates="documents",
    )

    ingestion_jobs: Mapped[list["IngestionJob"]] = relationship(
        "IngestionJob",
        back_populates="document",
        cascade="all, delete-orphan",
    )
