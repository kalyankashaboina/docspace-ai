import json
import logging
from collections.abc import AsyncGenerator
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.chat_app_exceptions import ConversationNotFound
from app.models.message import Message
from app.models.user import User
from app.rag.service import RAGService
from app.repositories.conversation import ConversationRepository
from app.repositories.message import MessageRepository
from app.schemas.message import MessageCreate

logger = logging.getLogger(__name__)


class MessageService:
    def __init__(
        self,
        message_repo: MessageRepository,
        conversation_repo: ConversationRepository,
        rag_service: RAGService,
    ):
        self.message_repo = message_repo
        self.conversation_repo = conversation_repo
        self.rag_service = rag_service

    async def create_message(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
        message_data: MessageCreate,
    ) -> Message:
        conversation = await self.conversation_repo.conversation_by_id(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id,
        )

        if conversation is None:
            raise ConversationNotFound()

        return await self.message_repo.create_message(
            db=db,
            conversation_id=conversation_id,
            message_data=message_data,
        )

    async def stream_message(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
        message_data: MessageCreate,
    ) -> AsyncGenerator[str, None]:
        conversation = await self.conversation_repo.conversation_by_id(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id,
        )

        if conversation is None:
            raise ConversationNotFound()

        yield f"data: {json.dumps({'type': 'start'})}\n\n"

        question = message_data.content.strip()

        if not question:
            event = {
                "type": "error",
                "error": {
                    "message": "Message content cannot be empty.",
                },
            }
            yield f"data: {json.dumps(event)}\n\n"
            return

        try:
            await self.message_repo.create_message(
                db=db,
                conversation_id=conversation_id,
                message_data=MessageCreate(content=question),
            )

            generation_result = await self.rag_service.answer(
                question,
                user_id=str(current_user.id),
            )
            response_text = generation_result.answer.strip()

            if not response_text:
                raise ValueError("The RAG service returned an empty answer.")

            await self.message_repo.create_assistant_message(
                db=db,
                conversation_id=conversation_id,
                content=response_text,
            )
        except Exception:
            logger.exception(
                "Failed to generate a RAG response.",
                extra={
                    "conversation_id": str(conversation_id),
                    "user_id": str(current_user.id),
                },
            )
            event = {
                "type": "error",
                "error": {
                    "message": "The assistant could not generate a response.",
                },
            }
            yield f"data: {json.dumps(event)}\n\n"
            return

        for word in response_text.split():
            yield f"data: {json.dumps({'type': 'token', 'content': word + ' '})}\n\n"

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    async def get_messages_by_conversation_id(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
    ) -> list[Message]:
        conversation = await self.conversation_repo.conversation_by_id(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id,
        )

        if conversation is None:
            raise ConversationNotFound()

        return await self.message_repo.get_messages_by_conversation_id(
            db=db,
            conversation_id=conversation_id,
        )
