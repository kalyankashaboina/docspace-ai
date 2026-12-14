from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.message import MessageCreate, MessageUpdate


class MessageRepository:
    async def create_message(
        self,
        db: AsyncSession,
        conversation_id: UUID,
        message_data: MessageCreate,
    ) -> Message:
        message = Message(
            conversation_id=conversation_id,
            role="user",
            content=message_data.content,
        )

        db.add(message)
        await db.commit()
        await db.refresh(message)

        return message

    async def create_assistant_message(
        self,
        db: AsyncSession,
        *,
        conversation_id: UUID,
        content: str,
    ) -> Message:
        message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=content,
        )

        db.add(message)
        await db.commit()
        await db.refresh(message)

        return message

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

    async def search_messages(
        self,
        db: AsyncSession,
        conversation_id: UUID,
        user_id: UUID,
        search_value: str,
    ) -> list[Message]:
        statement = (
            select(Message)
            .join(Conversation)
            .where(
                Message.conversation_id == conversation_id,
                Conversation.user_id == user_id,
                Message.content.ilike(f"%{search_value}%"),
            )
            .order_by(Message.created_at, Message.id)
        )

        result = await db.execute(statement)

        return list(result.scalars().all())

    async def message_by_id(
        self,
        db: AsyncSession,
        conversation_id: UUID,
        message_id: UUID,
    ) -> Message | None:
        statement = select(Message).where(
            Message.id == message_id,
            Message.conversation_id == conversation_id,
        )
        result = await db.execute(statement)

        return result.scalar_one_or_none()

    async def update_message(
        self,
        db: AsyncSession,
        message: Message,
        message_data: MessageUpdate,
    ) -> Message:
        message.content = message_data.content
        await db.commit()
        await db.refresh(message)

        return message

    async def delete_message(
        self,
        db: AsyncSession,
        message: Message,
    ) -> bool:
        await db.delete(message)
        await db.commit()

        return True
