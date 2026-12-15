import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.rag import rag_service as rag_service_module
from app.rag.rag_service import RAGService


@pytest.mark.parametrize(
    "question", ["hi", "Hi!", "hello", "hey there", "good morning"]
)
def test_simple_greeting_bypasses_document_retrieval(
    monkeypatch,
    question: str,
) -> None:
    retrieve_chunks = AsyncMock()
    monkeypatch.setattr(rag_service_module, "retrieve_chunks", retrieve_chunks)
    monkeypatch.setattr(rag_service_module, "build_rag_chain", MagicMock())
    service = RAGService()

    answer = asyncio.run(service.answer(question, user_id="user-1"))

    assert answer.answer == "Hi! How can I help you with your documents today?"
    assert answer.sources == []
    assert answer.has_context is False
    retrieve_chunks.assert_not_awaited()


@pytest.mark.parametrize(
    "question", ["hi", "Hi!", "hello", "hey there", "good evening"]
)
def test_streaming_greeting_bypasses_document_retrieval(
    monkeypatch,
    question: str,
) -> None:
    retrieve_chunks = AsyncMock()
    monkeypatch.setattr(rag_service_module, "retrieve_chunks", retrieve_chunks)
    monkeypatch.setattr(rag_service_module, "build_rag_chain", MagicMock())
    service = RAGService()

    async def collect_tokens() -> tuple[list[str], bool]:
        answer = await service.stream_answer(question, user_id="user-1")
        return [token async for token in answer.tokens], answer.has_context

    tokens, has_context = asyncio.run(collect_tokens())

    assert "".join(tokens) == "Hi! How can I help you with your documents today?"
    assert has_context is False
    retrieve_chunks.assert_not_awaited()


def test_document_question_still_uses_retrieval(monkeypatch) -> None:
    retrieve_chunks = AsyncMock(return_value=[])
    generation_chain = MagicMock()
    generation_chain.ainvoke = AsyncMock(return_value="Document grounded answer.")
    monkeypatch.setattr(rag_service_module, "retrieve_chunks", retrieve_chunks)
    monkeypatch.setattr(
        rag_service_module,
        "build_rag_chain",
        MagicMock(return_value=generation_chain),
    )
    service = RAGService()

    answer = asyncio.run(service.answer("What is in my document?", user_id="user-1"))

    assert answer.answer == "Document grounded answer."
    retrieve_chunks.assert_awaited_once()
