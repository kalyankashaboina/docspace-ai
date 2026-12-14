from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable
from pathlib import Path

from langchain_core.documents import Document

from app.rag.chunker import DocumentChunker
from app.rag.factory import get_embedder, get_vector_store
from app.rag.loaders.detector import detect_source_type
from app.rag.loaders.registry import LoaderRegistry
from app.rag.models.entities import DocumentChunk
from app.rag.models.enums import SourceType


StageCallback = Callable[
    [str],
    Awaitable[None],
]

BatchCallback = Callable[
    [int],
    Awaitable[None],
]


class IngestionPipeline:
    def __init__(
        self,
        *,
        batch_size: int = 32,
    ) -> None:
        if batch_size <= 0:
            raise ValueError(
                "batch_size must be greater than zero.",
            )

        self._loader_registry = LoaderRegistry()

        self._chunker = DocumentChunker()

        self._embedder = get_embedder()

        self._vector_store = get_vector_store()

        self._batch_size = batch_size

    async def run(
        self,
        source: str | Path,
        *,
        filename: str | None = None,
        mime_type: str | None = None,
        metadata: dict[str, object] | None = None,
        on_stage: StageCallback | None = None,
        on_batch_indexed: BatchCallback | None = None,
    ) -> int:
        source_type = detect_source_type(
            filename=filename,
            mime_type=mime_type,
            source=str(source),
        )

        loader = self._loader_registry.get(
            source_type,
        )

        if on_stage:
            await on_stage("loading")

        documents = loader.lazy_load(
            source,
            metadata=metadata,
        )

        if on_stage:
            await on_stage("chunking")

        indexed_count = 0

        for chunk_batch in self._chunker.iter_batches(
            documents,
            batch_size=self._batch_size,
        ):
            if on_stage:
                await on_stage("embedding")

            batch_indexed_count = await self._process_batch(
                chunk_batch,
                source_type=source_type,
                on_stage=on_stage,
            )

            indexed_count += batch_indexed_count

            if on_batch_indexed:
                await on_batch_indexed(
                    indexed_count,
                )

        if on_stage:
            await on_stage("completed")

        return indexed_count

    async def delete_document(
        self,
        document_id: str,
    ) -> None:
        await self._vector_store.delete_document(
            document_id,
        )

    async def delete_document_version(
        self,
        document_id: str,
        document_version: int,
    ) -> None:
        await self._vector_store.delete_document_version(
            document_id,
            document_version,
        )

    async def delete_obsolete_document_versions(
        self,
        document_id: str,
        current_version: int,
    ) -> None:
        await self._vector_store.delete_obsolete_document_versions(
            document_id,
            current_version,
        )

    async def _process_batch(
        self,
        chunks: list[Document],
        *,
        source_type: SourceType,
        on_stage: StageCallback | None = None,
    ) -> int:
        if not chunks:
            return 0

        texts = [
            chunk.page_content
            for chunk in chunks
        ]

        embeddings = await self._embedder.embed_documents(
            texts,
        )

        if on_stage:
            await on_stage("indexing")

        chunk_records = self._build_chunk_records(
            chunks=chunks,
            source_type=source_type,
        )

        await self._vector_store.upsert_chunks(
            chunks=chunk_records,
            embeddings=embeddings,
        )

        return len(chunk_records)

    @staticmethod
    def _build_chunk_records(
        *,
        chunks: Iterable[Document],
        source_type: SourceType,
    ) -> list[DocumentChunk]:
        records: list[DocumentChunk] = []

        for chunk in chunks:
            metadata = dict(
                chunk.metadata,
            )

            document_id = metadata.get(
                "document_id",
            )

            document_version = metadata.get(
                "document_version",
                1,
            )

            chunk_index = metadata.get(
                "chunk_index",
            )

            if document_id is None:
                raise ValueError(
                    "document_id is required in chunk metadata.",
                )

            if chunk_index is None:
                raise ValueError(
                    "chunk_index is required in chunk metadata.",
                )

            normalized_document_id = str(
                document_id,
            )

            normalized_version = int(
                document_version,
            )

            normalized_chunk_index = int(
                chunk_index,
            )

            chunk_id = (
                f"{normalized_document_id}:"
                f"v{normalized_version}:"
                f"chunk-{normalized_chunk_index}"
            )

            metadata["source_type"] = source_type.value
            metadata["document_id"] = normalized_document_id
            metadata["document_version"] = normalized_version

            record = DocumentChunk(
                id=chunk_id,
                content=chunk.page_content,
                metadata=metadata,
            )

            records.append(record)

        return records

