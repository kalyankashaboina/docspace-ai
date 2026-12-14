from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable
from pathlib import Path

from langchain_core.documents import Document

from app.rag.chunker import chunk_documents
from app.rag.chroma import get_vector_store
from app.rag.embedder import get_embedder
from app.rag.loaders.detector import detect_source_type
from app.rag.loaders.registry import LoaderRegistry
from app.rag.models.entities import DocumentChunk
from app.rag.models.enums import SourceType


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

        self._loader = LoaderRegistry()
        self._embedder = get_embedder()
        self._store = get_vector_store()
        self._batch_size = batch_size

    async def run(
        self,
        source: str | Path,
        *,
        filename: str | None = None,
        mime_type: str | None = None,
        metadata: dict[str, object] | None = None,
        on_stage: Callable[
            [str],
            Awaitable[None],
        ] | None = None,
        on_batch_indexed: Callable[
            [int],
            Awaitable[None],
        ] | None = None,
    ) -> int:
        source_type = detect_source_type(
            filename=filename,
            mime_type=mime_type,
            source=str(source),
        )

        loader = self._loader.get(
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

        total = 0

        for chunks in chunk_documents(
            documents,
            batch_size=self._batch_size,
        ):
            saved = await self._save_batch(
                chunks,
                source_type,
                on_stage,
            )

            total += saved

            if on_batch_indexed:
                await on_batch_indexed(total)

        if on_stage:
            await on_stage("completed")

        return total

    async def _save_batch(
        self,
        chunks: list[Document],
        source_type: SourceType,
        on_stage: Callable[
            [str],
            Awaitable[None],
        ] | None = None,
    ) -> int:
        if not chunks:
            return 0

        if on_stage:
            await on_stage("embedding")

        texts = [
            chunk.page_content
            for chunk in chunks
        ]

        embeddings = await self._embedder.embed_documents(
            texts,
        )

        if on_stage:
            await on_stage("indexing")

        records = self._make_chunks(
            chunks,
            source_type,
        )

        await self._store.save_chunks(
            records,
            embeddings,
        )

        return len(records)

    @staticmethod
    def _make_chunks(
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

            if document_id is None:
                raise ValueError(
                    "document_id is required in chunk metadata.",
                )

            document_version = int(
                metadata.get(
                    "document_version",
                    1,
                ),
            )

            chunk_index = metadata.get(
                "chunk_index",
            )

            if chunk_index is None:
                raise ValueError(
                    "chunk_index is required in chunk metadata.",
                )

            chunk_index = int(
                chunk_index,
            )

            document_id = str(
                document_id,
            )

            chunk_id = (
                f"{document_id}:"
                f"v{document_version}:"
                f"chunk-{chunk_index}"
            )

            metadata["source_type"] = source_type.value
            metadata["document_id"] = document_id
            metadata["document_version"] = document_version

            records.append(
                DocumentChunk(
                    id=chunk_id,
                    content=chunk.page_content,
                    metadata=metadata,
                ),
            )

        return records

    async def delete_document(
        self,
        document_id: str,
    ) -> None:
        await self._store.delete_document(
            document_id,
        )

    async def delete_document_version(
        self,
        document_id: str,
        document_version: int,
    ) -> None:
        await self._store.delete_document_version(
            document_id,
            document_version,
        )

    async def delete_obsolete_document_versions(
        self,
        document_id: str,
        current_version: int,
    ) -> None:
        await self._store.delete_obsolete_document_versions(
            document_id,
            current_version,
        )