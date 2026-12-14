import unittest
from collections.abc import Iterator
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from langchain_core.documents import Document

from app.exceptions.chat_app_exceptions import DocumentUnsupported
from app.models.document import DocumentStatus
from app.rag.chunking.chunker import DocumentChunker
from app.rag.generation.service import GenerationService
from app.rag.ingestion.pipeline import IngestionPipeline
from app.rag.ingestion.service import IngestionService
from app.rag.models.entities import DocumentChunk, RetrievedChunk
from app.rag.models.enums import SourceType
from app.rag.models.results import GenerationResult
from app.rag.retrieval.retriever import Retriever
from app.rag.service import RAGService
from app.rag.vectorstore.chroma import ChromaVectorStore
from app.services.document import DocumentService


class RAGFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_rag_answer_returns_structured_source_metadata(self) -> None:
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
        retriever = SimpleNamespace(
            retrieve=AsyncMock(return_value=[retrieved_chunk]),
        )
        generation_service = SimpleNamespace(
            generate_answer=AsyncMock(
                return_value=GenerationResult(
                    answer="Structured answer.",
                    sources=[retrieved_chunk],
                ),
            ),
        )
        rag_service = RAGService(
            retriever=cast(Retriever, retriever),
            generation_service=cast(GenerationService, generation_service),
        )

        result = await rag_service.answer(
            "What does the guide say?",
            user_id="user-123",
        )

        self.assertEqual(
            result.model_dump(mode="json"),
            {
                "answer": "Structured answer.",
                "sources": [
                    {
                        "document_id": str(document_id),
                        "document_version": 2,
                        "chunk_id": f"{document_id}:v2:chunk-0",
                        "file_name": "guide.pdf",
                        "score": 0.82,
                    },
                ],
                "has_context": True,
            },
        )

    async def test_rag_answer_marks_empty_retrieval_as_no_context(self) -> None:
        retriever = SimpleNamespace(
            retrieve=AsyncMock(return_value=[]),
        )
        generation_service = SimpleNamespace(
            generate_answer=AsyncMock(
                return_value=GenerationResult(
                    answer="No relevant context was found.",
                    sources=[],
                ),
            ),
        )
        rag_service = RAGService(
            retriever=cast(Retriever, retriever),
            generation_service=cast(GenerationService, generation_service),
        )

        result = await rag_service.answer(
            "What is in the document?",
            user_id="user-123",
        )

        self.assertEqual(result.sources, [])
        self.assertFalse(result.has_context)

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

    async def test_ingestion_embeds_and_indexes_versioned_chunks(self) -> None:
        document_id = str(uuid4())
        source_document = Document(
            page_content=(
                "The retrieval pipeline indexes this document in several chunks."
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

        loader = SimpleNamespace(
            lazy_load=Mock(side_effect=lazy_load),
        )
        loader_registry = SimpleNamespace(
            get=Mock(return_value=loader),
        )

        async def embed_documents(texts: list[str]) -> list[list[float]]:
            return [[0.1, 0.2] for _ in texts]

        embedding_service = SimpleNamespace(
            embed_documents=AsyncMock(side_effect=embed_documents),
        )
        vector_store = SimpleNamespace(
            upsert_chunks=AsyncMock(),
        )
        pipeline = IngestionPipeline(
            loader_registry=loader_registry,
            chunker=DocumentChunker(
                chunk_size=18,
                chunk_overlap=3,
            ),
            embedding_service=embedding_service,
            vector_store=vector_store,
            batch_size=2,
        )

        indexed_count = await pipeline.run(
            source="sample.txt",
            filename="sample.txt",
            mime_type="text/plain",
            metadata={
                "document_id": document_id,
                "document_version": 3,
                "user_id": "user-123",
            },
        )

        self.assertGreater(indexed_count, 0)
        indexed_chunks = vector_store.upsert_chunks.await_args_list
        chunks = [
            chunk
            for call in indexed_chunks
            for chunk in call.kwargs["chunks"]
        ]
        embeddings = [
            embedding
            for call in indexed_chunks
            for embedding in call.kwargs["embeddings"]
        ]
        self.assertEqual(len(chunks), indexed_count)
        self.assertEqual(len(embeddings), indexed_count)
        self.assertTrue(
            all(
                chunk.metadata["document_id"] == document_id
                and chunk.metadata["document_version"] == 3
                and chunk.metadata["user_id"] == "user-123"
                and chunk.metadata["source_type"] == SourceType.TEXT.value
                for chunk in chunks
            ),
        )

    async def test_retrieval_scopes_vector_search_to_user_and_document(self) -> None:
        embedding_service = SimpleNamespace(
            embed_query=AsyncMock(return_value=[0.1, 0.2]),
        )
        vector_store = SimpleNamespace(
            search=AsyncMock(return_value=[]),
        )
        retriever = Retriever(
            embedding_service=embedding_service,
            vector_store=vector_store,
        )

        await retriever.retrieve(
            "Find this answer",
            user_id="user-123",
            document_id="document-456",
            document_version=3,
        )

        vector_store.search.assert_awaited_once_with(
            query_embedding=[0.1, 0.2],
            top_k=5,
            filters={
                "user_id": "user-123",
                "document_id": "document-456",
                "document_version": 3,
            },
        )

    async def test_completed_ingestion_removes_obsolete_versions(self) -> None:
        document_id = uuid4()
        document = SimpleNamespace(
            id=document_id,
            version=3,
            status=DocumentStatus.ACTIVE,
            file_data=b"document bytes",
            original_filename="document.txt",
            mime_type="text/plain",
            user_id=uuid4(),
            name="Document",
        )
        job = SimpleNamespace(
            document_id=document_id,
            document_version=3,
        )
        document_repository = SimpleNamespace(
            get_by_id_without_user=AsyncMock(return_value=document),
            get_ingestion_state=AsyncMock(
                return_value=(3, DocumentStatus.ACTIVE),
            ),
        )
        ingestion_job_repository = SimpleNamespace(
            update_stage=AsyncMock(),
            update_progress=AsyncMock(),
        )
        pipeline = SimpleNamespace(
            run=AsyncMock(return_value=4),
        )
        vector_store = SimpleNamespace(
            delete_obsolete_document_versions=AsyncMock(),
        )
        service = IngestionService(
            document_repository=document_repository,
            ingestion_job_repository=ingestion_job_repository,
            pipeline=pipeline,
            vector_store=vector_store,
        )
        db = AsyncMock()

        indexed_count = await service.process_job(
            db,
            job=job,
        )

        self.assertEqual(indexed_count, 4)
        vector_store.delete_obsolete_document_versions.assert_awaited_once_with(
            str(document_id),
            3,
        )

    async def test_empty_ingestion_keeps_existing_versions(self) -> None:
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
        document_repository = SimpleNamespace(
            get_by_id_without_user=AsyncMock(return_value=document),
            get_ingestion_state=AsyncMock(
                return_value=(3, DocumentStatus.ACTIVE),
            ),
        )
        ingestion_job_repository = SimpleNamespace(
            update_stage=AsyncMock(),
            update_progress=AsyncMock(),
        )
        pipeline = SimpleNamespace(
            run=AsyncMock(return_value=0),
        )
        vector_store = SimpleNamespace(
            delete_obsolete_document_versions=AsyncMock(),
        )
        service = IngestionService(
            document_repository=document_repository,
            ingestion_job_repository=ingestion_job_repository,
            pipeline=pipeline,
            vector_store=vector_store,
        )

        with self.assertRaisesRegex(
            ValueError,
            "No text could be extracted",
        ):
            await service.process_job(
                AsyncMock(),
                job=job,
            )

        vector_store.delete_obsolete_document_versions.assert_not_awaited()

    async def test_changed_version_during_ingestion_is_removed(self) -> None:
        document_id = uuid4()
        document = SimpleNamespace(
            id=document_id,
            version=3,
            status=DocumentStatus.ACTIVE,
            file_data=b"document bytes",
            original_filename="document.txt",
            mime_type="text/plain",
            user_id=uuid4(),
            name="Document",
        )
        job = SimpleNamespace(
            document_id=document_id,
            document_version=3,
        )
        document_repository = SimpleNamespace(
            get_by_id_without_user=AsyncMock(return_value=document),
            get_ingestion_state=AsyncMock(
                return_value=(4, DocumentStatus.ACTIVE),
            ),
        )
        ingestion_job_repository = SimpleNamespace(
            update_stage=AsyncMock(),
            update_progress=AsyncMock(),
        )
        pipeline = SimpleNamespace(
            run=AsyncMock(return_value=4),
        )
        vector_store = SimpleNamespace(
            delete_document=AsyncMock(),
            delete_document_version=AsyncMock(),
            delete_obsolete_document_versions=AsyncMock(),
        )
        service = IngestionService(
            document_repository=document_repository,
            ingestion_job_repository=ingestion_job_repository,
            pipeline=pipeline,
            vector_store=vector_store,
        )

        with self.assertRaisesRegex(
            ValueError,
            "version changed during ingestion",
        ):
            await service.process_job(
                AsyncMock(),
                job=job,
            )

        vector_store.delete_document_version.assert_awaited_once_with(
            str(document_id),
            3,
        )
        vector_store.delete_obsolete_document_versions.assert_not_awaited()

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
