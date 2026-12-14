from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.message import Message
from app.schemas.message import MessageCreate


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
