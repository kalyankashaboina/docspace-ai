from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class AuthRepo:
    async def get_user_by_id(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> User | None:
        result = await db.execute(select(User).where(User.id == user_id))

        return result.scalar_one_or_none()

    async def get_user_by_email(
        self,
        db: AsyncSession,
        email: str,
    ) -> User | None:
        result = await db.execute(select(User).where(User.email == email))

        return result.scalar_one_or_none()

    async def get_user_by_google_id(
        self,
        db: AsyncSession,
        google_id: str,
    ) -> User | None:
        result = await db.execute(select(User).where(User.google_id == google_id))

        return result.scalar_one_or_none()

    async def create_google_user(
        self,
        db: AsyncSession,
        name: str,
        email: str,
        google_id: str,
    ) -> User:
        user = User(
            name=name,
            email=email,
            google_id=google_id,
        )

        db.add(user)

        await db.commit()
        await db.refresh(user)

        return user

    async def link_google_user(
        self,
        db: AsyncSession,
        *,
        user: User,
        google_id: str,
    ) -> User:
        user.google_id = google_id
        await db.commit()
        await db.refresh(user)
        return user
