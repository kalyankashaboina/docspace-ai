from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.repositories.conversation import ConversationRepository
from app.schemas.conversation import (
    ConversationCreate,
    ConversationListResponse,
    ConversationResponse,
    ConversationUpdate,
)
from app.schemas.response import ApiResponse, ResponseStatus
from app.services.conversation import ConversationService

router = APIRouter(
    prefix="/conversations",
    tags=["conversation"],
)


def get_conversation_service() -> ConversationService:
    repo = ConversationRepository()

    return ConversationService(repo)


@router.post(
    "/",
    response_model=ApiResponse[ConversationResponse],
)
async def create_conversation(
    create_payload: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
) -> ApiResponse[ConversationResponse]:

    conversation = await service.create_conversation(
        db=db,
        current_user=current_user,
        conversation_body=create_payload,
    )

    conversation_response = ConversationResponse.model_validate(conversation)

    return ApiResponse[ConversationResponse](
        message="Conversation created successfully.",
        status=ResponseStatus.SUCCESS,
        data=conversation_response,
    )


@router.get(
    "/",
    response_model=ApiResponse[list[ConversationListResponse]],
)
async def get_all_conversations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
) -> ApiResponse[list[ConversationListResponse]]:

    conversations = await service.get_conversations(
        db=db,
        current_user=current_user,
    )

    conversation_responses = [
        ConversationListResponse.model_validate(conversation)
        for conversation in conversations
    ]

    return ApiResponse[list[ConversationListResponse]](
        message="Conversations fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=conversation_responses,
    )


@router.get(
    "/search",
    response_model=ApiResponse[list[ConversationListResponse]],
)
async def search_conversations(
    search_value: str = Query(min_length=1, max_length=255),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
) -> ApiResponse[list[ConversationListResponse]]:
    conversations = await service.search_conversations(
        db=db,
        current_user=current_user,
        search_value=search_value,
    )

    return ApiResponse[list[ConversationListResponse]](
        message="Conversations searched successfully.",
        status=ResponseStatus.SUCCESS,
        data=[
            ConversationListResponse.model_validate(conversation)
            for conversation in conversations
        ],
    )


@router.get(
    "/{conversation_id}",
    response_model=ApiResponse[ConversationResponse],
)
async def get_conversation_by_id(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
) -> ApiResponse[ConversationResponse]:

    conversation = await service.get_conversation_by_id(
        db=db,
        current_user=current_user,
        conversation_id=conversation_id,
    )

    conversation_response = ConversationResponse.model_validate(conversation)

    return ApiResponse[ConversationResponse](
        message="Conversation fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=conversation_response,
    )


@router.patch(
    "/{conversation_id}",
    response_model=ApiResponse[ConversationListResponse],
)
async def update_conversation_by_id(
    conversation_id: UUID,
    update_payload: ConversationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
) -> ApiResponse[ConversationListResponse]:
    conversation = await service.update_conversation_by_id(
        db=db,
        current_user=current_user,
        conversation_id=conversation_id,
        conversation_body=update_payload,
    )

    return ApiResponse[ConversationListResponse](
        message="Conversation updated successfully.",
        status=ResponseStatus.SUCCESS,
        data=ConversationListResponse.model_validate(conversation),
    )


@router.delete(
    "/{conversation_id}",
    response_model=ApiResponse[bool],
)
async def delete_conversation_by_id(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
) -> ApiResponse[bool]:

    deleted = await service.delete_conversation_by_id(
        db=db,
        current_user=current_user,
        conversation_id=conversation_id,
    )

    return ApiResponse[bool](
        message="Conversation deleted successfully.",
        status=ResponseStatus.SUCCESS,
        data=deleted,
    )
