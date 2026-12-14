from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.document import DocumentSourceType, DocumentStatus


class DocumentUpdate(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=255,
    )


class DocumentResponse(BaseModel):
    id: UUID
    user_id: UUID
    name: str
    source_type: DocumentSourceType
    status: DocumentStatus
    version: int
    original_filename: str | None
    mime_type: str | None
    file_size: int | None
    content_hash: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )


class DocumentListResponse(BaseModel):
    id: UUID
    name: str
    source_type: DocumentSourceType
    status: DocumentStatus
    version: int
    original_filename: str | None
    mime_type: str | None
    file_size: int | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
