from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.message import MessageResponse


class ConversationCreate(BaseModel):
    title: str | None = None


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
