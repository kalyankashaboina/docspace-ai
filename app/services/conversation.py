from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.chat_app_exceptions import ConversationNotFound
from app.models.conversation import Conversation
from app.models.user import User
from app.repositories.conversation import ConversationRepository
from app.schemas.conversation import ConversationCreate, ConversationUpdate


class ConversationService:
    def __init__(self, repo: ConversationRepository):
        self.repo = repo

    async def create_conversation(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_body: ConversationCreate,
    ) -> Conversation:
        return await self.repo.create_conversation(
            db=db,
            user_id=current_user.id,
            title=conversation_body.title,
        )

    async def get_conversation_by_id(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
    ) -> Conversation:
        conversation = await self.repo.conversation_by_id(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id,
        )

        if conversation is None:
            raise ConversationNotFound()

        return conversation

    async def get_conversations(
        self,
        db: AsyncSession,
        current_user: User,
    ) -> list[Conversation]:
        return await self.repo.get_conversations(
            db=db,
            user_id=current_user.id,
        )

    async def search_conversations(
        self,
        db: AsyncSession,
        current_user: User,
        search_value: str,
    ) -> list[Conversation]:
        return await self.repo.search_conversations(
            db=db,
            user_id=current_user.id,
            search_value=search_value,
        )

    async def update_conversation_by_id(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
        conversation_body: ConversationUpdate,
    ) -> Conversation:
        conversation = await self.get_conversation_by_id(
            db=db,
            current_user=current_user,
            conversation_id=conversation_id,
        )

        return await self.repo.update_conversation(
            db=db,
            conversation=conversation,
            title=conversation_body.title,
        )

    async def delete_conversation_by_id(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
    ) -> bool:
        conversation = await self.get_conversation_by_id(
            db=db,
            current_user=current_user,
            conversation_id=conversation_id,
        )

        return await self.repo.delete_conversation(
            db=db,
            conversation=conversation,
        )
