import asyncio
import logging
import socket
from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from langchain_core.documents import Document
from requests import HTTPError, Response, Session

from app.rag import retrieval as retrieval_module
from app.rag import service as service_module
from app.rag.chroma import ChromaVectorStore
from app.rag.ingestion_pipeline import IngestionPipeline
from app.rag.loaders import url as url_loader_module
from app.rag.loaders.detector import detect_source_type
from app.rag.loaders.url import URLLoader, _NoRedirectSession
from app.rag.models.entities import DocumentChunk, RetrievedChunk
from app.rag.models.enums import SourceType
from app.rag.service import RAGService, _build_context, _build_sources


class _FakeChain:
    def __init__(
        self,
        *,
        answer: str = "answer",
        tokens: tuple[str, ...] = ("answer",),
    ) -> None:
        self.answer = answer
        self.tokens = tokens

    async def ainvoke(self, _: dict[str, str]) -> str:
        return self.answer

    async def astream(self, _: dict[str, str]) -> AsyncIterator[str]:
        for token in self.tokens:
            yield token


class _FailingChain:
    def __init__(self) -> None:
        self.closed = False

    async def astream(self, _: dict[str, str]) -> AsyncIterator[str]:
        try:
            yield "partial"
            raise RuntimeError("generation failed")
        finally:
            self.closed = True


class _BlockingChain:
    def __init__(self) -> None:
        self.started = asyncio.Event()
        self.closed = False

    async def astream(self, _: dict[str, str]) -> AsyncIterator[str]:
        try:
            yield "partial"
            self.started.set()
            await asyncio.Event().wait()
        finally:
            self.closed = True


def _retrieved_chunk(
    metadata: dict[str, object] | None = None,
) -> RetrievedChunk:
    return RetrievedChunk(
        chunk=DocumentChunk(
            id="document:v1:chunk-0",
            content="Context",
            metadata=metadata
            if metadata is not None
            else {
                "document_id": "00000000-0000-0000-0000-000000000001",
                "document_version": 1,
                "url": "https://example.test/article",
            },
        ),
        score=0.8,
        rank=1,
    )


def test_answer_passes_document_id_to_retrieval(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = RAGService.__new__(RAGService)
    service._chain = _FakeChain()
    received: dict[str, object] = {}

    async def fake_retrieve(**kwargs: object) -> list[RetrievedChunk]:
        received.update(kwargs)
        return []

    monkeypatch.setattr(service_module, "retrieve", fake_retrieve)
    answer = asyncio.run(
        service.answer(
            "question",
            user_id="user",
            document_id="document",
        )
    )

    assert answer.answer == "answer"
    assert received["document_id"] == "document"


def test_stream_answer_preserves_chunks_and_document_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = RAGService.__new__(RAGService)
    service._chain = _FakeChain(tokens=("one", " ", "two"))
    received: dict[str, object] = {}

    async def fake_retrieve(**kwargs: object) -> list[RetrievedChunk]:
        received.update(kwargs)
        return []

    monkeypatch.setattr(service_module, "retrieve", fake_retrieve)
    result = asyncio.run(
        service.stream_answer(
            "question",
            user_id="user",
            document_id="document",
        )
    )
    tokens = asyncio.run(_collect(result.tokens))

    assert tokens == ["one", " ", "two"]
    assert received["document_id"] == "document"


async def _collect(tokens: AsyncIterator[str]) -> list[str]:
    return [token async for token in tokens]


@pytest.mark.parametrize("streaming", [False, True])
def test_empty_answer_is_rejected(streaming: bool) -> None:
    service = RAGService.__new__(RAGService)
    service._chain = _FakeChain(answer="  ", tokens=(" ", "\n"))

    if streaming:
        with pytest.raises(ValueError, match="empty answer"):
            asyncio.run(_collect(service._stream(question="q", context="")))
    else:

        async def answer() -> None:
            await service.answer("q", user_id="user")

        with pytest.raises(ValueError, match="empty answer"):
            asyncio.run(answer())


def test_stream_generation_exception_closes_provider_stream() -> None:
    service = RAGService.__new__(RAGService)
    chain = _FailingChain()
    service._chain = chain

    with pytest.raises(RuntimeError, match="generation failed"):
        asyncio.run(_collect(service._stream(question="q", context="")))

    assert chain.closed


def test_stream_cancellation_closes_provider_stream() -> None:
    async def run() -> bool:
        service = RAGService.__new__(RAGService)
        chain = _BlockingChain()
        service._chain = chain
        task = asyncio.create_task(_collect(service._stream(question="q", context="")))
        await chain.started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        return chain.closed

    assert asyncio.run(run())


def test_source_metadata_uses_url_when_file_name_is_missing() -> None:
    sources = _build_sources([_retrieved_chunk()])

    assert sources[0].file_name == "article"


def test_context_does_not_expose_url_query_parameters() -> None:
    chunk = _retrieved_chunk(
        {
            "document_id": "00000000-0000-0000-0000-000000000001",
            "document_version": 1,
            "url": "https://example.test/article?token=secret",
        }
    )

    context = _build_context([chunk])

    assert "article" in context
    assert "token=secret" not in context


def test_source_metadata_missing_document_fields_fails_explicitly() -> None:
    with pytest.raises(ValueError, match="valid document source metadata"):
        _build_sources([_retrieved_chunk({"file_name": "article.txt"})])


def test_retrieve_skips_embedding_when_no_documents_are_selected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        retrieval_module,
        "get_embedder",
        lambda: pytest.fail("No query embedding should be created."),
    )

    result = asyncio.run(retrieval_module.retrieve(question="question", user_id="user"))

    assert result == []


def test_retrieve_combines_and_deduplicates_document_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_filters: dict[str, object] = {}

    class _Embedder:
        async def embed_query(self, _: str) -> list[float]:
            return [0.1]

    class _Store:
        async def search_chunks(
            self,
            *,
            embedding: list[float],
            top_k: int,
            filters: dict[str, object] | None = None,
        ) -> list[RetrievedChunk]:
            assert embedding == [0.1]
            assert top_k == 5
            assert filters is not None
            captured_filters.update(filters)
            return []

    monkeypatch.setattr(retrieval_module, "get_embedder", lambda: _Embedder())
    monkeypatch.setattr(retrieval_module, "get_vector_store", lambda: _Store())

    asyncio.run(
        retrieval_module.retrieve(
            question="question",
            user_id="user",
            document_id=UUID("00000000-0000-0000-0000-000000000001"),
            document_ids=["00000000-0000-0000-0000-000000000001", "second"],
        )
    )

    assert captured_filters == {
        "document_id": {"$in": ["00000000-0000-0000-0000-000000000001", "second"]}
    }


def test_chroma_conversion_rejects_misaligned_result_fields() -> None:
    with pytest.raises(ValueError, match="incomplete documents"):
        ChromaVectorStore._convert_search_results(
            {
                "ids": [["chunk-1"]],
                "documents": [[]],
                "metadatas": [[{}]],
                "distances": [[0.2]],
            }
        )


def test_chroma_conversion_returns_empty_results() -> None:
    assert (
        ChromaVectorStore._convert_search_results(
            {
                "ids": [[]],
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]],
            }
        )
        == []
    )


def test_chroma_validates_embedding_dimensions_and_values() -> None:
    chunks = [
        DocumentChunk(id="one", content="one"),
        DocumentChunk(id="two", content="two"),
    ]

    with pytest.raises(ValueError, match="matching dimensions"):
        ChromaVectorStore._check_chunks(chunks, [[1.0], [1.0, 2.0]])
    with pytest.raises(ValueError, match="finite numbers"):
        ChromaVectorStore._check_chunks(chunks, [[1.0], [float("nan")]])


def test_chroma_rejects_non_finite_metadata() -> None:
    with pytest.raises(ValueError, match="finite number"):
        ChromaVectorStore._clean_metadata({"score": float("inf")})


def test_ingestion_rejects_missing_or_invalid_version_metadata() -> None:
    document = Document(
        page_content="content",
        metadata={"document_id": "document", "chunk_index": 0},
    )

    with pytest.raises(ValueError, match="document_version"):
        IngestionPipeline.create_document_chunks([document], SourceType.TEXT)


def test_url_loader_rejects_private_dns_results(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.rag.loaders.url.socket.getaddrinfo",
        lambda *_: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.1", 443))],
    )

    with pytest.raises(ValueError, match="public IP"):
        URLLoader._validate_source("https://example.test")


def test_url_loader_rejects_credentials() -> None:
    with pytest.raises(ValueError, match="not include credentials"):
        URLLoader._validate_source("https://user:password@example.test")


def test_url_loader_sanitizes_request_errors(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.WARNING, logger="app.rag.loaders.url")
    monkeypatch.setattr(
        "app.rag.loaders.url.socket.getaddrinfo",
        lambda *_: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))
        ],
    )

    class _FailingLoader:
        def load(self) -> list[Document]:
            raise HTTPError("request failed for https://example.test?token=secret")

    monkeypatch.setattr(
        url_loader_module,
        "_create_web_loader",
        lambda _: _FailingLoader(),
    )

    with pytest.raises(RuntimeError, match="HTTPError") as error:
        URLLoader().load("https://example.test?token=secret")

    assert "secret" not in str(error.value)
    assert "secret" not in caplog.text


def test_image_detector_accepts_loader_supported_bmp() -> None:
    assert detect_source_type(filename="scan.bmp") is SourceType.IMAGE


def test_url_loader_adds_a_source_name() -> None:
    document = Document(
        page_content="content",
        metadata={"source": "https://example.test/articles/report"},
    )

    URLLoader._add_document_metadata(
        document,
        {},
        "https://example.test/articles/report",
    )

    assert document.metadata["file_name"] == "report"


def test_url_session_rejects_redirects(monkeypatch: pytest.MonkeyPatch) -> None:
    response = Response()
    response.status_code = 302
    request_options: dict[str, object] = {}

    def fake_close(_: Response) -> None:
        return None

    def fake_get(
        _: Session,
        url: str,
        **kwargs: object,
    ) -> Response:
        assert url == "https://example.test"
        request_options.update(kwargs)
        return response

    monkeypatch.setattr(Session, "get", fake_get)
    monkeypatch.setattr(Response, "close", fake_close)

    with pytest.raises(HTTPError, match="redirects are not allowed"):
        _NoRedirectSession().get("https://example.test")

    assert request_options["allow_redirects"] is False
