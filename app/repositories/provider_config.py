from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.provider_config import UserProviderConfig


class UserProviderConfigRepository:
    async def get_by_user_id(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> UserProviderConfig | None:
        statement = select(UserProviderConfig).where(
            UserProviderConfig.user_id == user_id
        )
        result = await db.execute(statement)
        return result.scalar_one_or_none()

    async def save(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        provider: str,
        deployment_name: str,
        endpoint: str,
        api_version: str,
        encrypted_api_key: str,
    ) -> UserProviderConfig:
        config = await self.get_by_user_id(db, user_id)
        if config is None:
            config = UserProviderConfig(
                user_id=user_id,
                provider=provider,
                deployment_name=deployment_name,
                endpoint=endpoint,
                api_version=api_version,
                encrypted_api_key=encrypted_api_key,
            )
            db.add(config)
        else:
            config.provider = provider
            config.deployment_name = deployment_name
            config.endpoint = endpoint
            config.api_version = api_version
            config.encrypted_api_key = encrypted_api_key

        await db.commit()
        await db.refresh(config)
        return config

    async def delete(
        self,
        db: AsyncSession,
        config: UserProviderConfig,
    ) -> None:
        await db.delete(config)
        await db.commit()
