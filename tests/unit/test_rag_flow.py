import unittest
from collections.abc import AsyncIterator, Iterator
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from langchain_core.documents import Document

from app.exceptions.chat_app_exceptions import DocumentUnsupported
from app.models.document import DocumentStatus
from app.rag.azure_openai import AzureOpenAI
from app.rag.chroma import ChromaVectorStore
from app.rag.chunker import DocumentChunker
from app.rag.embedder import Embedder
from app.rag.ingestion_pipeline import IngestionPipeline
from app.rag.models.entities import DocumentChunk, RetrievedChunk
from app.rag.models.enums import SourceType
from app.rag.service import RAGService
from app.services.document import DocumentService
from app.workers.ingestion_worker import IngestionWorker


class RAGFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_rag_answer_returns_structured_sources(self) -> None:
        document_id = uuid4()
        retrieved_chunk = RetrievedChunk(
            chunk=DocumentChunk(
                id=f"{document_id}:v2:chunk-0",
                content="Relevant context.",
                metadata={
                    "document_id": str(document_id),
                    "document_version": 2,
                    "file_name": "guide.pdf",
                },
            ),
            score=0.82,
            rank=1,
        )
        embedder = SimpleNamespace(
            embed_query=AsyncMock(return_value=[0.1, 0.2]),
        )
        vector_store = SimpleNamespace(
            search=AsyncMock(return_value=[retrieved_chunk]),
        )
        llm = SimpleNamespace(
            generate=AsyncMock(return_value="Structured answer."),
        )
        service = RAGService(
            embedder=cast(Embedder, embedder),
            vector_store=cast(ChromaVectorStore, vector_store),
            llm=cast(AzureOpenAI, llm),
        )

        result = await service.answer(
            "  What does the guide say?  ",
            user_id="user-123",
            document_id=str(document_id),
            top_k=3,
        )

        self.assertEqual(result.answer, "Structured answer.")
        self.assertTrue(result.has_context)
        self.assertEqual(
            [source.model_dump(mode="json") for source in result.sources],
            [
                {
                    "document_id": str(document_id),
                    "document_version": 2,
                    "chunk_id": f"{document_id}:v2:chunk-0",
                    "file_name": "guide.pdf",
                    "score": 0.82,
                },
            ],
        )
        embedder.embed_query.assert_awaited_once_with(
            "What does the guide say?",
        )
        vector_store.search.assert_awaited_once_with(
            query_embedding=[0.1, 0.2],
            top_k=3,
            filters={
                "user_id": "user-123",
                "document_id": str(document_id),
            },
        )
        llm.generate.assert_awaited_once()
        self.assertIn("Relevant context.", llm.generate.await_args.args[0])

    async def test_rag_answer_marks_empty_retrieval_as_no_context(self) -> None:
        embedder = SimpleNamespace(
            embed_query=AsyncMock(return_value=[0.1, 0.2]),
        )
        vector_store = SimpleNamespace(
            search=AsyncMock(return_value=[]),
        )
        llm = SimpleNamespace(
            generate=AsyncMock(return_value="No context."),
        )
        service = RAGService(
            embedder=cast(Embedder, embedder),
            vector_store=cast(ChromaVectorStore, vector_store),
            llm=cast(AzureOpenAI, llm),
        )

        result = await service.answer(
            "What is in the document?",
            user_id="user-123",
        )

        self.assertEqual(result.sources, [])
        self.assertFalse(result.has_context)
        self.assertIn(
            "No relevant context was found.",
            llm.generate.await_args.args[0],
        )

    async def test_rag_stream_returns_tokens_and_source_metadata(self) -> None:
        document_id = uuid4()
        retrieved_chunk = RetrievedChunk(
            chunk=DocumentChunk(
                id=f"{document_id}:v1:chunk-0",
                content="Stream context.",
                metadata={
                    "document_id": str(document_id),
                    "document_version": 1,
                    "file_name": "guide.txt",
                },
            ),
            score=0.5,
            rank=1,
        )

        async def stream(prompt: str) -> AsyncIterator[str]:
            yield "First"
            yield " second"

        embedder = SimpleNamespace(
            embed_query=AsyncMock(return_value=[0.1]),
        )
        vector_store = SimpleNamespace(
            search=AsyncMock(return_value=[retrieved_chunk]),
        )
        llm = SimpleNamespace(
            stream=Mock(side_effect=stream),
        )
        service = RAGService(
            embedder=cast(Embedder, embedder),
            vector_store=cast(ChromaVectorStore, vector_store),
            llm=cast(AzureOpenAI, llm),
        )

        result = await service.stream_answer(
            "Question?",
            user_id="user-123",
        )

        self.assertTrue(result.has_context)
        self.assertEqual(result.sources[0].file_name, "guide.txt")
        self.assertEqual(
            [token async for token in result.tokens],
            ["First", " second"],
        )
        llm.stream.assert_called_once()
        self.assertIn("Stream context.", llm.stream.call_args.args[0])

    async def test_rag_rejects_invalid_requests_before_retrieval(self) -> None:
        embedder = SimpleNamespace(embed_query=AsyncMock())
        vector_store = SimpleNamespace(search=AsyncMock())
        llm = SimpleNamespace(generate=AsyncMock())
        service = RAGService(
            embedder=cast(Embedder, embedder),
            vector_store=cast(ChromaVectorStore, vector_store),
            llm=cast(AzureOpenAI, llm),
        )

        for question, user_id, top_k, message in (
            ("  ", "user-123", 5, "question is required"),
            ("Question?", "", 5, "user_id is required"),
            ("Question?", "user-123", 0, "top_k must be greater than zero"),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    await service.answer(
                        question,
                        user_id=user_id,
                        top_k=top_k,
                    )

        embedder.embed_query.assert_not_awaited()

    async def test_ingestion_indexes_versioned_chunks_and_reports_progress(
        self,
    ) -> None:
        document_id = str(uuid4())
        source_document = Document(
            page_content=(
                "This document contains enough text to create multiple chunks."
            ),
        )

        def lazy_load(
            source: str,
            *,
            metadata: dict[str, object] | None = None,
        ) -> Iterator[Document]:
            return iter(
                [
                    Document(
                        page_content=source_document.page_content,
                        metadata=metadata or {},
                    ),
                ],
            )

        loader = SimpleNamespace(lazy_load=Mock(side_effect=lazy_load))
        pipeline = IngestionPipeline.__new__(IngestionPipeline)
        pipeline._loader_registry = SimpleNamespace(
            get=Mock(return_value=loader),
        )
        pipeline._chunker = DocumentChunker(
            chunk_size=20,
            chunk_overlap=2,
        )

        async def embed_documents(texts: list[str]) -> list[list[float]]:
            return [[0.1, 0.2] for _ in texts]

        pipeline._embedder = SimpleNamespace(
            embed_documents=AsyncMock(side_effect=embed_documents),
        )
        pipeline._vector_store = SimpleNamespace(
            upsert_chunks=AsyncMock(),
        )
        pipeline._batch_size = 2
        stages: list[str] = []
        progress: list[int] = []

        async def on_stage(stage: str) -> None:
            stages.append(stage)

        async def on_batch_indexed(indexed_count: int) -> None:
            progress.append(indexed_count)

        indexed_count = await pipeline.run(
            "sample.txt",
            filename="sample.txt",
            mime_type="text/plain",
            metadata={
                "document_id": document_id,
                "document_version": 3,
                "user_id": "user-123",
            },
            on_stage=on_stage,
            on_batch_indexed=on_batch_indexed,
        )

        self.assertGreater(indexed_count, 0)
        batches = pipeline._vector_store.upsert_chunks.await_args_list
        chunks = [
            chunk
            for call in batches
            for chunk in call.kwargs["chunks"]
        ]
        embeddings = [
            embedding
            for call in batches
            for embedding in call.kwargs["embeddings"]
        ]
        self.assertEqual(len(chunks), indexed_count)
        self.assertEqual(len(embeddings), indexed_count)
        self.assertTrue(
            all(
                chunk.id.startswith(f"{document_id}:v3:chunk-")
                and chunk.metadata["document_id"] == document_id
                and chunk.metadata["document_version"] == 3
                and chunk.metadata["user_id"] == "user-123"
                and chunk.metadata["source_type"] == SourceType.TEXT.value
                for chunk in chunks
            ),
        )
        self.assertEqual(progress[-1], indexed_count)
        self.assertEqual(stages[0], "loading")
        self.assertEqual(stages[-1], "completed")
        self.assertIn("indexing", stages)

    async def test_document_chunker_preserves_metadata_and_batches(self) -> None:
        chunker = DocumentChunker(
            chunk_size=12,
            chunk_overlap=2,
        )
        chunks = list(
            chunker.iter_batches(
                [
                    Document(
                        page_content="alpha beta gamma delta epsilon",
                        metadata={"document_id": "doc-1"},
                    ),
                ],
                batch_size=2,
            ),
        )

        self.assertGreater(len(chunks), 0)
        self.assertTrue(all(len(batch) <= 2 for batch in chunks))
        flattened = [chunk for batch in chunks for chunk in batch]
        self.assertEqual(
            [chunk.metadata["chunk_index"] for chunk in flattened],
            list(range(len(flattened))),
        )
        self.assertTrue(
            all(chunk.metadata["document_id"] == "doc-1" for chunk in flattened),
        )
        with self.assertRaisesRegex(ValueError, "chunk_overlap"):
            DocumentChunker(chunk_size=10, chunk_overlap=10)

    async def test_upload_rejects_images_before_queuing_ingestion(self) -> None:
        with self.assertRaises(DocumentUnsupported):
            DocumentService._validate_file_type(
                filename="scan.png",
                mime_type="image/png",
            )

        DocumentService._validate_file_type(
            filename="report.pdf",
            mime_type="application/pdf",
        )

    async def test_worker_rejects_empty_ingestion_without_removing_old_data(
        self,
    ) -> None:
        document_id = uuid4()
        document = SimpleNamespace(
            id=document_id,
            version=3,
            status=DocumentStatus.ACTIVE,
            file_data=b"image only",
            original_filename="scanned.pdf",
            mime_type="application/pdf",
            user_id=uuid4(),
            name="Scanned document",
        )
        job = SimpleNamespace(
            document_id=document_id,
            document_version=3,
        )
        worker = IngestionWorker.__new__(IngestionWorker)
        worker._pipeline = SimpleNamespace(
            run=AsyncMock(return_value=0),
            delete_document=AsyncMock(),
            delete_document_version=AsyncMock(),
            delete_obsolete_document_versions=AsyncMock(),
        )
        worker._document_repository = SimpleNamespace(
            get_by_id_without_user=AsyncMock(return_value=document),
            get_ingestion_state=AsyncMock(
                return_value=(3, DocumentStatus.ACTIVE),
            ),
        )
        worker._ingestion_job_repository = SimpleNamespace(
            update_stage=AsyncMock(),
            update_progress=AsyncMock(),
        )

        with self.assertRaisesRegex(ValueError, "No text could be extracted"):
            await worker._process_job(
                AsyncMock(),
                job=job,
            )

        worker._pipeline.delete_obsolete_document_versions.assert_not_awaited()

    async def test_chroma_removes_only_obsolete_document_versions(self) -> None:
        collection = Mock()
        vector_store = ChromaVectorStore.__new__(ChromaVectorStore)
        vector_store._collection = collection

        await vector_store.delete_obsolete_document_versions(
            "document-123",
            3,
        )

        collection.delete.assert_called_once_with(
            where={
                "$and": [
                    {"document_id": "document-123"},
                    {"document_version": {"$lt": 3}},
                ],
            },
        )

    async def test_chroma_deletes_a_single_document_version(self) -> None:
        collection = Mock()
        vector_store = ChromaVectorStore.__new__(ChromaVectorStore)
        vector_store._collection = collection

        await vector_store.delete_document_version(
            "document-123",
            3,
        )

        collection.delete.assert_called_once_with(
            where={
                "$and": [
                    {"document_id": "document-123"},
                    {"document_version": 3},
                ],
            },
        )


if __name__ == "__main__":
    unittest.main()
