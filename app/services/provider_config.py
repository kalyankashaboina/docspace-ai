from uuid import UUID

from fastapi import HTTPException, status
from langchain_core.language_models import BaseChatModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.provider_config import UserProviderConfig
from app.providers.llm import create_provider_chat_model, verify_provider_connection
from app.repositories.provider_config import UserProviderConfigRepository
from app.schemas.provider_config import ProviderConfigUpdate
from app.utils import decrypt_api_key, encrypt_api_key


class UserProviderConfigService:
    def __init__(self, repo: UserProviderConfigRepository):
        self.repo = repo

    async def get(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> UserProviderConfig | None:
        return await self.repo.get_by_user_id(db, user_id)

    async def save(
        self,
        db: AsyncSession,
        user_id: UUID,
        payload: ProviderConfigUpdate,
    ) -> UserProviderConfig:
        current_config = await self.repo.get_by_user_id(db, user_id)
        if payload.api_key is not None:
            api_key = payload.api_key.get_secret_value()
        elif current_config is not None and current_config.provider == payload.provider:
            api_key = decrypt_api_key(current_config.encrypted_api_key, user_id)
        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "An API key is required for initial configuration or "
                    "when switching providers."
                ),
            )

        model = create_provider_chat_model(
            payload.provider,
            payload.deployment_name,
            api_key=api_key,
            endpoint=payload.endpoint,
            api_version=payload.api_version,
        )
        await verify_provider_connection(payload.provider, model)
        encrypted_api_key = encrypt_api_key(api_key, user_id)

        return await self.repo.save(
            db,
            user_id=user_id,
            provider=payload.provider,
            deployment_name=payload.deployment_name,
            endpoint=payload.endpoint,
            api_version=payload.api_version,
            encrypted_api_key=encrypted_api_key,
        )

    async def delete(self, db: AsyncSession, user_id: UUID) -> bool:
        config = await self.repo.get_by_user_id(db, user_id)
        if config is None:
            return False
        await self.repo.delete(db, config)
        return True

    async def get_chat_model(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> BaseChatModel | None:
        config = await self.repo.get_by_user_id(db, user_id)
        if config is None:
            return None
        api_key = decrypt_api_key(config.encrypted_api_key, user_id)
        return create_provider_chat_model(
            config.provider,
            config.deployment_name,
            api_key=api_key,
            endpoint=config.endpoint,
            api_version=config.api_version,
        )


def get_provider_config_service() -> UserProviderConfigService:
    repo = UserProviderConfigRepository()
    service = UserProviderConfigService(repo)
    return service


def provider_config_response(
    config: UserProviderConfig | None,
) -> dict[str, str | bool] | None:
    if config is None:
        return None

    return {
        "provider": config.provider,
        "deployment_name": config.deployment_name,
        "endpoint": config.endpoint,
        "api_version": config.api_version,
        "is_configured": True,
    }
