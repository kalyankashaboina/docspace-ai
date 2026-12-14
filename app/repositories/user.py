from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.users import UserCreate, UserUpdate


class UserRepo:
    async def create_user(self, db: AsyncSession, user_create: UserCreate) -> User:
        data = user_create.model_dump(mode="python")
        user = User(**data)
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def get_users(
        self,
        db: AsyncSession,
    ) -> list[User]:
        statement = select(User)
        users_res = await db.execute(statement)
        users = list(users_res.scalars().all())
        return users

    async def get_by_id(self, db: AsyncSession, user_id: UUID) -> User | None:
        user_statement = select(User).where(User.id == user_id)
        user_res = await db.execute(user_statement)
        user = user_res.scalar_one_or_none()
        return user

    async def get_by_email(self, db: AsyncSession, email: str) -> User | None:
        user_statement = select(User).where(User.email == email)
        user_res = await db.execute(user_statement)
        user = user_res.scalar_one_or_none()
        return user

    async def update_user(
        self, db: AsyncSession, user: User, user_update: UserUpdate
    ) -> User:
        data = user_update.model_dump(exclude_unset=True, mode="python")
        for key, value in data.items():
            setattr(user, key, value)

        await db.commit()
        await db.refresh(user)
        return user

    async def delete_user(self, db: AsyncSession, user: User) -> bool:
        # del_statement = delete(User).where(User.id == user_id)
        await db.delete(user)
        await db.commit()
        return True
