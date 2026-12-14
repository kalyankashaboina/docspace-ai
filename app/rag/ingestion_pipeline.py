from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterable
from pathlib import Path
from uuid import UUID

from langchain_core.documents import Document

from app.models.ingestion_job import IngestionStage
from app.rag.chroma import get_vector_store
from app.rag.chunker import chunk_documents
from app.rag.embedder import get_embedder
from app.rag.loaders.detector import detect_source_type
from app.rag.loaders.registry import LoaderRegistry
from app.rag.models.entities import DocumentChunk
from app.rag.models.enums import SourceType

logger = logging.getLogger(__name__)

ProgressCallback = Callable[
    [int | None, int, int, int | None, int],
    Awaitable[None],
]
StageCallback = Callable[[IngestionStage, int], Awaitable[None]]


class IngestionPipeline:
    """Load, chunk, embed, and index documents incrementally."""

    def __init__(self, *, batch_size: int = 32) -> None:
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero.")

        self.loader_registry = LoaderRegistry()
        self.embedder = get_embedder()
        self.vector_store = get_vector_store()
        self.batch_size = batch_size

    async def run(
        self,
        source: str | Path,
        *,
        filename: str | None = None,
        mime_type: str | None = None,
        metadata: dict[str, object] | None = None,
        progress_callback: ProgressCallback | None = None,
        stage_callback: StageCallback | None = None,
    ) -> int:
        """Load, embed, and index chunks in batches."""

        source_type = detect_source_type(
            filename=filename or Path(source).name,
            mime_type=mime_type,
            source=str(source),
        )

        loader = self.loader_registry.get(source_type)

        if stage_callback is not None:
            await stage_callback(IngestionStage.LOADING, 0)

        total_pages = self._get_total_pages(
            source,
            source_type=source_type,
            loader=loader,
        )

        if source_type == SourceType.IMAGE:
            documents = iter(
                await asyncio.to_thread(
                    loader.load,
                    source,
                    metadata=metadata,
                )
            )
        else:
            documents = loader.lazy_load(
                source,
                metadata=metadata,
            )

        if stage_callback is not None:
            await stage_callback(IngestionStage.CHUNKING, 0)

        processed_chunks = 0
        indexed_chunks = 0
        processed_pages: set[int] = set()
        batch_number = 0

        for chunks in chunk_documents(
            documents,
            batch_size=self.batch_size,
        ):
            if not chunks:
                continue

            batch_number += 1
            if stage_callback is not None:
                await stage_callback(IngestionStage.CHUNKING, batch_number)

            # Save progress only after embedding and indexing succeed.
            indexed_count = await self.embed_and_index_chunks(
                chunks,
                source_type,
                batch_number=batch_number,
                stage_callback=stage_callback,
            )

            processed_chunks += len(chunks)
            indexed_chunks += indexed_count

            for chunk in chunks:
                page = chunk.metadata.get("page")

                if (
                    isinstance(page, int)
                    and not isinstance(page, bool)
                    and chunk.metadata.get("is_last_chunk_on_page") is True
                ):
                    processed_pages.add(page)

            if progress_callback is not None:
                await progress_callback(
                    total_pages,
                    len(processed_pages),
                    processed_chunks,
                    None,
                    indexed_chunks,
                )

        logger.info(
            "Ingestion finished: source_type=%s, "
            "processed_chunks=%s, indexed_chunks=%s, "
            "processed_pages=%s, total_pages=%s",
            source_type.value,
            processed_chunks,
            indexed_chunks,
            len(processed_pages),
            total_pages,
        )

        return indexed_chunks

    async def embed_and_index_chunks(
        self,
        chunks: list[Document],
        source_type: SourceType,
        *,
        batch_number: int = 1,
        stage_callback: StageCallback | None = None,
    ) -> int:
        """Embed and index one batch of chunks."""

        if not chunks:
            return 0

        records = self.create_document_chunks(
            chunks,
            source_type,
        )

        texts = [record.content for record in records]

        if stage_callback is not None:
            await stage_callback(IngestionStage.EMBEDDING, batch_number)

        embeddings = await self.embedder.embed_documents(texts)

        if stage_callback is not None:
            await stage_callback(IngestionStage.INDEXING, batch_number)

        await self.vector_store.add_chunks(
            records,
            embeddings,
        )

        return len(records)

    @staticmethod
    def create_document_chunks(
        chunks: Iterable[Document],
        source_type: SourceType,
    ) -> list[DocumentChunk]:
        """Convert LangChain documents into application chunks."""

        records: list[DocumentChunk] = []

        for chunk in chunks:
            chunk_metadata = dict(chunk.metadata)

            document_id = chunk_metadata.get("document_id")
            if not isinstance(document_id, (str, UUID)) or not str(document_id).strip():
                raise ValueError(
                    "document_id must be a non-empty string or UUID in chunk metadata."
                )
            normalized_document_id = str(document_id).strip()

            version = chunk_metadata.get("document_version")
            if isinstance(version, bool) or not isinstance(version, int) or version < 1:
                raise ValueError(
                    "document_version must be a positive integer in chunk metadata."
                )

            chunk_index = chunk_metadata.get("chunk_index")
            if (
                isinstance(chunk_index, bool)
                or not isinstance(chunk_index, int)
                or chunk_index < 0
            ):
                raise ValueError(
                    "chunk_index must be a non-negative integer in chunk metadata."
                )

            chunk_id = f"{normalized_document_id}:v{version}:chunk-{chunk_index}"

            chunk_metadata["document_id"] = normalized_document_id
            chunk_metadata["document_version"] = version
            chunk_metadata["source_type"] = source_type.value

            records.append(
                DocumentChunk(
                    id=chunk_id,
                    content=chunk.page_content,
                    metadata=chunk_metadata,
                )
            )

        return records

    @staticmethod
    def _get_total_pages(
        source: str | Path,
        *,
        source_type: SourceType,
        loader: object,
    ) -> int | None:
        """Return the total page count when supported by the loader."""

        if source_type != SourceType.PDF:
            return None

        try:
            return loader.get_total_pages(source)  # type: ignore[attr-defined]
        except Exception as error:
            logger.warning(
                "Could not determine PDF page count: %s",
                type(error).__name__,
            )
            return None
