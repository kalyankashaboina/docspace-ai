import json
from collections.abc import AsyncGenerator
from uuid import UUID

from langchain_core.language_models import BaseChatModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.chat_app_exceptions import (
    ConversationNotFound,
    MessageNotFound,
    ProviderConfigurationRequired,
)
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.rag.rag_service import RAGService
from app.repositories.conversation import ConversationRepository
from app.repositories.document import DocumentRepository
from app.repositories.message import MessageRepository
from app.repositories.provider_config import UserProviderConfigRepository
from app.schemas.message import MessageCreate, MessageUpdate
from app.services.provider_config import UserProviderConfigService
from app.utils import get_logger

logger = get_logger(__name__)


class MessageService:
    def __init__(
        self,
        message_repo: MessageRepository,
        conversation_repo: ConversationRepository,
    ):
        self.message_repo = message_repo
        self.conversation_repo = conversation_repo
        self.document_repo = DocumentRepository()
        self.provider_config_service = UserProviderConfigService(
            UserProviderConfigRepository()
        )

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

        message = await self.message_repo.create_message(
            db=db,
            conversation_id=conversation_id,
            message_data=message_data,
        )

        return message

    async def stream_message(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
        message_data: MessageCreate,
        *,
        llm: BaseChatModel,
    ) -> AsyncGenerator[str, None]:
        conversation = await self.conversation_repo.conversation_by_id(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id,
        )

        if conversation is None:
            raise ConversationNotFound()

        start_event = {
            "type": "start",
        }

        yield f"data: {json.dumps(start_event)}\n\n"

        question = message_data.content.strip()

        if not question:
            error_event = {
                "type": "error",
                "error": {
                    "message": "Message content cannot be empty.",
                },
            }

            yield f"data: {json.dumps(error_event)}\n\n"
            return

        try:
            document_ids = await self.document_repo.get_active_ids(
                db=db,
                user_id=current_user.id,
            )

            await self.message_repo.create_message(
                db=db,
                conversation_id=conversation_id,
                message_data=MessageCreate(content=question),
            )

            rag_service = RAGService(llm=llm)
            answer_stream = await rag_service.stream_answer(
                question,
                user_id=str(current_user.id),
                document_ids=document_ids,
            )

            response_parts: list[str] = []

            async for token in answer_stream.tokens:
                if token:
                    response_parts.append(token)

                    token_event = {
                        "type": "token",
                        "content": token,
                    }

                    yield f"data: {json.dumps(token_event)}\n\n"

            response_text = "".join(response_parts).strip()

            if not response_text:
                raise ValueError("The RAG service returned an empty answer.")

            await self.message_repo.create_assistant_message(
                db=db,
                conversation_id=conversation_id,
                content=response_text,
            )

            sources = [
                source.model_dump(mode="json") for source in answer_stream.sources
            ]

            done_event = {
                "type": "done",
                "answer": response_text,
                "sources": sources,
                "has_context": answer_stream.has_context,
            }

            yield f"data: {json.dumps(done_event)}\n\n"

        except Exception:
            logger.exception(
                "Failed to generate a RAG response.",
                extra={
                    "conversation_id": str(conversation_id),
                    "user_id": str(current_user.id),
                },
            )

            error_event = {
                "type": "error",
                "error": {
                    "message": "The assistant could not generate a response.",
                },
            }

            yield f"data: {json.dumps(error_event)}\n\n"

    async def require_chat_model(
        self,
        db: AsyncSession,
        current_user: User,
    ) -> BaseChatModel:
        model = await self.provider_config_service.get_chat_model(
            db,
            current_user.id,
        )
        if model is None:
            raise ProviderConfigurationRequired()
        return model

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

        messages = await self.message_repo.get_messages_by_conversation_id(
            db=db,
            conversation_id=conversation_id,
        )

        return messages

    async def search_messages(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
        search_value: str,
    ) -> list[Message]:
        await self.get_conversation(
            db=db,
            current_user=current_user,
            conversation_id=conversation_id,
        )

        return await self.message_repo.search_messages(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id,
            search_value=search_value,
        )

    async def get_message_by_id(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
        message_id: UUID,
    ) -> Message:
        await self.get_conversation(
            db=db,
            current_user=current_user,
            conversation_id=conversation_id,
        )
        message = await self.message_repo.message_by_id(
            db=db,
            conversation_id=conversation_id,
            message_id=message_id,
        )

        if message is None:
            raise MessageNotFound()

        return message

    async def update_message(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
        message_id: UUID,
        message_data: MessageUpdate,
    ) -> Message:
        message = await self.get_message_by_id(
            db=db,
            current_user=current_user,
            conversation_id=conversation_id,
            message_id=message_id,
        )

        return await self.message_repo.update_message(
            db=db,
            message=message,
            message_data=message_data,
        )

    async def delete_message(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
        message_id: UUID,
    ) -> bool:
        message = await self.get_message_by_id(
            db=db,
            current_user=current_user,
            conversation_id=conversation_id,
            message_id=message_id,
        )

        return await self.message_repo.delete_message(
            db=db,
            message=message,
        )

    async def get_conversation(
        self,
        db: AsyncSession,
        current_user: User,
        conversation_id: UUID,
    ) -> Conversation:
        conversation = await self.conversation_repo.conversation_by_id(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id,
        )

        if conversation is None:
            raise ConversationNotFound()

        return conversation
