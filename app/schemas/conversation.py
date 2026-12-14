from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.message import MessageResponse


class ConversationCreate(BaseModel):
    title: str | None = Field(default=None, max_length=255)

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip() or None
        return value


class ConversationUpdate(BaseModel):
    title: str | None = Field(..., max_length=255)

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip() or None
        return value


class ConversationListResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str | None

    model_config = ConfigDict(
        from_attributes=True,
    )


class ConversationResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str | None
    messages: list[MessageResponse] = Field(
        default_factory=list,
    )

    model_config = ConfigDict(
        from_attributes=True,
    )
