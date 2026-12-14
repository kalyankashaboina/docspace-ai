from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.conversation import Conversation
from app.models.message import Message


class ConversationRepository:
    async def create_conversation(
        self,
        db: AsyncSession,
        user_id: UUID,
        title: str | None,
    ) -> Conversation:
        conversation = Conversation(
            user_id=user_id,
            title=title,
        )

        db.add(conversation)
        await db.commit()

        statement = (
            select(Conversation)
            .options(joinedload(Conversation.messages))
            .where(Conversation.id == conversation.id)
        )

        result = await db.execute(statement)

        conversation = result.unique().scalar_one()

        return conversation

    async def get_conversations(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> list[Conversation]:
        last_message_at = (
            select(func.max(Message.created_at))
            .where(Message.conversation_id == Conversation.id)
            .scalar_subquery()
        )
        statement = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(
                last_message_at.desc().nullslast(),
                Conversation.id.desc(),
            )
        )

        result = await db.execute(statement)

        return list(result.scalars().all())

    async def search_conversations(
        self,
        db: AsyncSession,
        user_id: UUID,
        search_value: str,
    ) -> list[Conversation]:
        statement = (
            select(Conversation)
            .where(
                Conversation.user_id == user_id,
                Conversation.title.ilike(f"%{search_value}%"),
            )
            .order_by(Conversation.id.desc())
        )

        result = await db.execute(statement)

        return list(result.scalars().all())

    async def conversation_by_id(
        self,
        db: AsyncSession,
        conversation_id: UUID,
        user_id: UUID,
    ) -> Conversation | None:
        statement = (
            select(Conversation)
            .options(joinedload(Conversation.messages))
            .where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
        )

        result = await db.execute(statement)

        return result.unique().scalar_one_or_none()

    async def delete_conversation(
        self,
        db: AsyncSession,
        conversation: Conversation,
    ) -> bool:
        await db.delete(conversation)
        await db.commit()

        return True

    async def update_conversation(
        self,
        db: AsyncSession,
        conversation: Conversation,
        title: str | None,
    ) -> Conversation:
        conversation.title = title
        await db.commit()
        await db.refresh(conversation)

        return conversation

    async def get_messages_by_conversation_id(
        self,
        db: AsyncSession,
        conversation_id: UUID,
    ) -> list[Message]:
        statement = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at, Message.id)
        )

        result = await db.execute(statement)

        return list(result.scalars().all())
