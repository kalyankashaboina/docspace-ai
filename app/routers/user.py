from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.repositories.user import UserRepo
from app.schemas.provider_config import (
    ProviderConfigResponse,
    ProviderConfigUpdate,
)
from app.schemas.response import ApiResponse, ResponseStatus
from app.schemas.users import UserCreate, UserResponse, UserUpdate
from app.services.provider_config import (
    UserProviderConfigService,
    get_provider_config_service,
    provider_config_response,
)
from app.services.user import UserService

router = APIRouter(prefix="/user", tags=["User"])


def get_user_service():
    repo = UserRepo()
    service = UserService(repo)
    return service


@router.get("/provider", response_model=ApiResponse[ProviderConfigResponse | None])
async def get_provider_config(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: UserProviderConfigService = Depends(get_provider_config_service),
) -> ApiResponse[ProviderConfigResponse | None]:
    config = await service.get(db, current_user.id)
    data = provider_config_response(config)
    if data is not None:
        response_data = ProviderConfigResponse.model_validate(data)
    else:
        response_data = None

    return ApiResponse(
        message="Provider configuration fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=response_data,
    )


@router.put("/provider", response_model=ApiResponse[ProviderConfigResponse])
async def save_provider_config(
    payload: ProviderConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: UserProviderConfigService = Depends(get_provider_config_service),
) -> ApiResponse[ProviderConfigResponse]:
    config = await service.save(db, current_user.id, payload)
    data = provider_config_response(config)
    response_data = ProviderConfigResponse.model_validate(data)

    return ApiResponse(
        message="Provider configuration saved successfully.",
        status=ResponseStatus.SUCCESS,
        data=response_data,
    )


@router.delete("/provider", response_model=ApiResponse[bool])
async def delete_provider_config(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: UserProviderConfigService = Depends(get_provider_config_service),
) -> ApiResponse[bool]:
    deleted = await service.delete(db, current_user.id)
    return ApiResponse(
        message="Provider configuration removed successfully.",
        status=ResponseStatus.SUCCESS,
        data=deleted,
    )


@router.get("/", response_model=ApiResponse[list[UserResponse]])
async def get_users(
    db: AsyncSession = Depends(get_db), service: UserService = Depends(get_user_service)
):
    users = await service.get_users(db)
    return ApiResponse(
        message="Fetched users sucessfully.......",
        status=ResponseStatus.SUCCESS,
        data=users,
    )


@router.post("/", response_model=ApiResponse[UserResponse])
async def crete_user(
    user_details: UserCreate,
    db: AsyncSession = Depends(get_db),
    service: UserService = Depends(get_user_service),
):
    user = await service.create_user(db, user_details)
    return ApiResponse(
        message="User Created Sucessfully", status=ResponseStatus.SUCCESS, data=user
    )


@router.get("/{user_id}", response_model=ApiResponse[UserResponse])
async def get_by_id(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    service: UserService = Depends(get_user_service),
):
    user = await service.get_by_id(db, user_id)
    return ApiResponse(
        message="Fetched User Sucessfully...", status=ResponseStatus.SUCCESS, data=user
    )


@router.patch("/{user_id}", response_model=ApiResponse[UserResponse])
async def update_user_by_id(
    user_id: UUID,
    user_update: UserUpdate,
    db: AsyncSession = Depends(get_db),
    service: UserService = Depends(get_user_service),
):
    user = await service.update_by_id(db, user_id, user_update)
    return ApiResponse(
        message=" User Updated Sucessfully...", status=ResponseStatus.SUCCESS, data=user
    )


@router.delete("/{user_id}", response_model=ApiResponse[bool])
async def delete_user_by_id(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    service: UserService = Depends(get_user_service),
):
    deleted = await service.delelte_by_id(db, user_id)
    return ApiResponse(
        message=" User Deleted Sucessfully...",
        status=ResponseStatus.SUCCESS,
        data=deleted,
    )
