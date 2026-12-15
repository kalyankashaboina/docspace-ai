import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest

from app.exceptions.chat_app_exceptions import ProviderConfigurationRequired
from app.models.user import User
from app.rag.retrieval import retrieval
from app.schemas.message import MessageCreate
from app.services import message as message_module
from app.services.message import MessageService


def test_retrieve_uses_database_authorized_document_ids(
    monkeypatch,
) -> None:
    embed_query = AsyncMock(return_value=[0.1, 0.2])
    vector_store = MagicMock()
    vector_store.search_chunks = AsyncMock(return_value=[])

    monkeypatch.setattr(retrieval, "embed_query", embed_query)
    monkeypatch.setattr(retrieval, "get_vector_store", lambda: vector_store)

    asyncio.run(
        retrieval.retrieve_chunks(
            question="Find information",
            user_id="user-1",
            document_ids=["document-1", "document-2"],
        )
    )

    vector_store.search_chunks.assert_awaited_once_with(
        embedding=[0.1, 0.2],
        top_k=5,
        filters={
            "user_id": "user-1",
            "document_id": {"$in": ["document-1", "document-2"]},
        },
    )


def test_stream_message_saves_user_and_assistant_messages(
    monkeypatch,
) -> None:
    user_id = UUID("b6c4a69c-bab6-4ba7-b64d-15e92d4e9ae3")
    conversation_id = UUID("fd88ea4b-2d73-4bbd-8c1c-92ed506f29a1")
    database = MagicMock()
    current_user = User(
        id=user_id,
        name="Test User",
        email="test@example.com",
    )
    conversation_repo = MagicMock()
    conversation_repo.conversation_by_id = AsyncMock(return_value=object())
    document_repo = MagicMock()
    document_repo.get_active_ids = AsyncMock(return_value=["document-1"])
    message_repo = MagicMock()
    message_repo.create_message = AsyncMock()
    message_repo.create_assistant_message = AsyncMock()

    async def token_stream():
        yield "Generated "
        yield "answer"

    rag_service = MagicMock()
    rag_service.stream_answer = AsyncMock(
        return_value=SimpleNamespace(
            tokens=token_stream(),
            sources=[],
            has_context=True,
        )
    )
    monkeypatch.setattr(message_module, "RAGService", lambda **_kwargs: rag_service)
    monkeypatch.setattr(
        message_module,
        "DocumentRepository",
        lambda: document_repo,
    )

    service = MessageService(
        message_repo=message_repo,
        conversation_repo=conversation_repo,
    )
    monkeypatch.setattr(
        service.provider_config_service,
        "get_chat_model",
        AsyncMock(return_value=MagicMock()),
    )

    async def collect_events() -> list[str]:
        return [
            event
            async for event in service.stream_message(
                db=database,
                current_user=current_user,
                conversation_id=conversation_id,
                message_data=MessageCreate(content="Find information"),
                llm=MagicMock(),
            )
        ]

    events = asyncio.run(collect_events())

    message_repo.create_message.assert_awaited_once_with(
        db=database,
        conversation_id=conversation_id,
        message_data=MessageCreate(content="Find information"),
    )
    message_repo.create_assistant_message.assert_awaited_once_with(
        db=database,
        conversation_id=conversation_id,
        content="Generated answer",
    )
    assert any('"type": "done"' in event for event in events)


def test_chat_requires_provider_configuration_before_streaming(monkeypatch) -> None:
    current_user = User(
        id=uuid4(),
        name="Test User",
        email="test@example.com",
    )
    service = MessageService(
        message_repo=MagicMock(),
        conversation_repo=MagicMock(),
    )
    monkeypatch.setattr(
        service.provider_config_service,
        "get_chat_model",
        AsyncMock(return_value=None),
    )

    async def require_chat_model() -> None:
        await service.require_chat_model(MagicMock(), current_user)

    with pytest.raises(ProviderConfigurationRequired):
        asyncio.run(require_chat_model())
