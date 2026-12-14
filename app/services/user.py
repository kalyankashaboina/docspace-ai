from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.chat_app_exceptions import UserAlreadyExists, UserNotFound
from app.models.user import User
from app.rag.store.factory import get_vector_store
from app.repositories.user import UserRepo
from app.schemas.users import UserCreate, UserUpdate


class UserService:
    def __init__(self, repo: UserRepo):
        self.repo = repo

    async def create_user(self, db: AsyncSession, user_create: UserCreate) -> User:
        exsisting_user = await self.repo.get_by_email(db, user_create.email)
        if exsisting_user:
            raise UserAlreadyExists()
        return await self.repo.create_user(db, user_create)

    async def get_users(
        self,
        db: AsyncSession,
    ) -> list[User]:
        return await self.repo.get_users(db)

    async def get_by_id(self, db: AsyncSession, user_id: UUID) -> User:
        user = await self.repo.get_by_id(db, user_id)
        if user is None:
            raise UserNotFound()
        return user

    async def update_by_id(
        self, db: AsyncSession, user_id: UUID, user_update: UserUpdate
    ) -> User:
        user = await self.repo.get_by_id(db, user_id)
        if user is None:
            raise UserNotFound()
        update_user = await self.repo.update_user(db, user, user_update)
        return update_user

    async def delelte_by_id(self, db: AsyncSession, user_id: UUID) -> bool:
        user = await self.repo.get_by_id(db, user_id)
        if user is None:
            raise UserNotFound()
        await get_vector_store().delete_user(str(user.id))
        return await self.repo.delete_user(db, user)
