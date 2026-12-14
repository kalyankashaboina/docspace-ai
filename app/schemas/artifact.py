from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ArtifactCreate(BaseModel):
    conversation_id: UUID | None = None


class ArtifactUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=250)

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ArtifactResponse(BaseModel):
    id: UUID
    user_id: UUID
    conversation_id: UUID | None
    filename: str
    mime_type: str
    file_size: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ArtifactListResponse(ArtifactResponse):
    pass
