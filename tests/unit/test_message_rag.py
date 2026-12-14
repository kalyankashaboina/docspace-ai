import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from app.models.user import User
from app.schemas.message import MessageCreate
from app.services.message import MessageService


class MessageRAGTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.message_repository = AsyncMock()
        self.conversation_repository = AsyncMock()
        self.rag_service = AsyncMock()
        self.rag_service_provider = Mock(return_value=self.rag_service)
        self.service = MessageService(
            message_repo=self.message_repository,
            conversation_repo=self.conversation_repository,
            rag_service_provider=self.rag_service_provider,
        )
        self.conversation_id = uuid4()
        self.user = User(
            id=uuid4(),
            name="Test User",
            email="test@example.com",
        )
        self.db = AsyncMock()

        self.conversation_repository.conversation_by_id.return_value = (
            SimpleNamespace(id=self.conversation_id)
        )

    async def test_stream_uses_rag_and_persists_both_messages(self) -> None:
        async def token_stream():
            for token in ("Answer", " from", " retrieved", " context."):
                yield token

        self.rag_service.stream_answer.return_value = SimpleNamespace(
            tokens=token_stream(),
            sources=[],
            has_context=True,
        )

        events = [
            frame
            async for frame in self.service.stream_message(
                db=self.db,
                current_user=self.user,
                conversation_id=self.conversation_id,
                message_data=MessageCreate(content="  What is in the document?  "),
            )
        ]

        self.rag_service.stream_answer.assert_awaited_once_with(
            "What is in the document?",
            user_id=str(self.user.id),
        )
        self.rag_service_provider.assert_called_once_with()
        self.message_repository.create_message.assert_awaited_once()
        self.message_repository.create_assistant_message.assert_awaited_once_with(
            db=self.db,
            conversation_id=self.conversation_id,
            content="Answer from retrieved context.",
        )

        decoded_events = [
            json.loads(frame.removeprefix("data: ").strip())
            for frame in events
        ]
        self.assertEqual(decoded_events[0], {"type": "start"})
        self.assertEqual(
            [event["content"] for event in decoded_events if event["type"] == "token"],
            ["Answer", " from", " retrieved", " context."],
        )
        self.assertEqual(
            decoded_events[-1],
            {
                "type": "done",
                "answer": "Answer from retrieved context.",
                "sources": [],
                "has_context": True,
            },
        )

    async def test_empty_question_does_not_call_rag(self) -> None:
        events = [
            frame
            async for frame in self.service.stream_message(
                db=self.db,
                current_user=self.user,
                conversation_id=self.conversation_id,
                message_data=MessageCreate(content="  "),
            )
        ]

        self.rag_service.stream_answer.assert_not_awaited()
        self.rag_service_provider.assert_not_called()
        self.message_repository.create_message.assert_not_awaited()
        self.assertIn('"type": "error"', events[-1])

    async def test_create_message_does_not_create_rag_service(self) -> None:
        message = object()
        self.message_repository.create_message.return_value = message

        result = await self.service.create_message(
            db=self.db,
            current_user=self.user,
            conversation_id=self.conversation_id,
            message_data=MessageCreate(content="Hello"),
        )

        self.assertIs(result, message)
        self.rag_service_provider.assert_not_called()


if __name__ == "__main__":
    unittest.main()
