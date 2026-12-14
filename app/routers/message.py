from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.repositories.conversation import ConversationRepository
from app.repositories.message import MessageRepository
from app.schemas.message import MessageCreate, MessageResponse, MessageUpdate
from app.schemas.response import ApiResponse, ResponseStatus
from app.services.message import MessageService

router = APIRouter(
    prefix="/conversations/{conversation_id}/messages",
    tags=["Message"],
)


def get_message_service() -> MessageService:
    message_repo = MessageRepository()
    conversation_repo = ConversationRepository()

    return MessageService(
        message_repo=message_repo,
        conversation_repo=conversation_repo,
    )


@router.post("/stream")
async def stream_message(
    conversation_id: UUID,
    message_data: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
):
    llm = await service.require_chat_model(db, current_user)
    return StreamingResponse(
        service.stream_message(
            db=db,
            current_user=current_user,
            conversation_id=conversation_id,
            message_data=message_data,
            llm=llm,
        ),
        media_type="text/event-stream",
    )


@router.post("/", response_model=ApiResponse[MessageResponse])
async def create_message(
    conversation_id: UUID,
    message_data: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
):
    message = await service.create_message(
        db,
        current_user,
        conversation_id,
        message_data,
    )

    return ApiResponse(
        message="Message created successfully.",
        status=ResponseStatus.SUCCESS,
        data=message,
    )


@router.get("/", response_model=ApiResponse[list[MessageResponse]])
async def get_messages_by_conversation_id(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
):
    messages = await service.get_messages_by_conversation_id(
        db,
        current_user,
        conversation_id,
    )

    return ApiResponse(
        message="Messages fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=messages,
    )


@router.get("/search", response_model=ApiResponse[list[MessageResponse]])
async def search_messages(
    conversation_id: UUID,
    search_value: str = Query(min_length=1),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
):
    messages = await service.search_messages(
        db=db,
        current_user=current_user,
        conversation_id=conversation_id,
        search_value=search_value,
    )

    return ApiResponse(
        message="Messages searched successfully.",
        status=ResponseStatus.SUCCESS,
        data=messages,
    )


@router.get("/{message_id}", response_model=ApiResponse[MessageResponse])
async def get_message_by_id(
    conversation_id: UUID,
    message_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
):
    message = await service.get_message_by_id(
        db=db,
        current_user=current_user,
        conversation_id=conversation_id,
        message_id=message_id,
    )

    return ApiResponse(
        message="Message fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=message,
    )


@router.patch("/{message_id}", response_model=ApiResponse[MessageResponse])
async def update_message(
    conversation_id: UUID,
    message_id: UUID,
    message_data: MessageUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
):
    message = await service.update_message(
        db=db,
        current_user=current_user,
        conversation_id=conversation_id,
        message_id=message_id,
        message_data=message_data,
    )

    return ApiResponse(
        message="Message updated successfully.",
        status=ResponseStatus.SUCCESS,
        data=message,
    )


@router.delete("/{message_id}", response_model=ApiResponse[bool])
async def delete_message(
    conversation_id: UUID,
    message_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: MessageService = Depends(get_message_service),
):
    deleted = await service.delete_message(
        db=db,
        current_user=current_user,
        conversation_id=conversation_id,
        message_id=message_id,
    )

    return ApiResponse(
        message="Message deleted successfully.",
        status=ResponseStatus.SUCCESS,
        data=deleted,
    )
