from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterable
from pathlib import Path
from uuid import UUID

from langchain_core.documents import Document
from langchain_core.language_models import BaseChatModel

from app.models.ingestion_job import IngestionStage
from app.rag.embedding.embedder import embed_documents
from app.rag.exceptions import RAGValidationError
from app.rag.ingestion.chunker import chunk_documents
from app.rag.ingestion.loaders.detector import detect_source_type
from app.rag.ingestion.loaders.image import ImageLoader
from app.rag.ingestion.loaders.registry import get_loader
from app.rag.models.entities import DocumentChunk
from app.rag.models.enums import SourceType
from app.rag.store.factory import get_vector_store

logger = logging.getLogger(__name__)


ProgressCallback = Callable[
    [int | None, int, int, int | None, int],
    Awaitable[None],
]

StageCallback = Callable[
    [IngestionStage, int],
    Awaitable[None],
]


class IngestionPipeline:
    """Coordinate document loading, chunking, embedding, and indexing."""

    def __init__(
        self,
        *,
        batch_size: int = 32,
    ) -> None:
        validate_batch_size(batch_size)
        self.batch_size = batch_size

    async def run(
        self,
        source: str | Path,
        *,
        user_id: str,
        filename: str | None = None,
        mime_type: str | None = None,
        metadata: dict[str, object] | None = None,
        progress_callback: ProgressCallback | None = None,
        stage_callback: StageCallback | None = None,
        vision_model: BaseChatModel | None = None,
    ) -> int:
        """Load, chunk, embed, and index a user-owned document."""

        user_id = validate_user_id(user_id)

        # Trusted ownership metadata always takes precedence.
        source_metadata = {
            **(metadata or {}),
            "user_id": user_id,
        }

        source_type = detect_source_type(
            filename=filename or Path(source).name,
            mime_type=mime_type,
            source=str(source),
        )

        loader = get_loader(source_type)

        if stage_callback:
            await stage_callback(
                IngestionStage.LOADING,
                0,
            )

        total_pages = count_pages(
            source,
            source_type,
            loader,
        )

        # Load image documents.
        if source_type == SourceType.IMAGE and isinstance(loader, ImageLoader):
            documents = iter(
                await asyncio.to_thread(
                    loader.load,
                    source,
                    metadata=source_metadata,
                    llm=vision_model,
                )
            )

        # Lazily load other document types.
        else:
            documents = loader.lazy_load(
                source,
                metadata=source_metadata,
            )

        if stage_callback:
            await stage_callback(
                IngestionStage.CHUNKING,
                0,
            )

        chunk_count = 0
        indexed_count = 0
        pages_done: set[int] = set()
        batch_number = 0

        for chunks in chunk_documents(
            documents,
            batch_size=self.batch_size,
        ):
            if not chunks:
                continue

            batch_number += 1

            if stage_callback:
                await stage_callback(
                    IngestionStage.CHUNKING,
                    batch_number,
                )

            saved_count = await self.process_chunks(
                chunks,
                source_type,
                batch_number,
                user_id=user_id,
                stage_callback=stage_callback,
            )

            chunk_count += len(chunks)
            indexed_count += saved_count

            # Track completed pages.
            for chunk in chunks:
                page = chunk.metadata.get("page")

                if (
                    isinstance(page, int)
                    and not isinstance(page, bool)
                    and chunk.metadata.get("is_last_chunk_on_page") is True
                ):
                    pages_done.add(page)

            # Report ingestion progress.
            if progress_callback:
                await progress_callback(
                    total_pages,
                    len(pages_done),
                    chunk_count,
                    None,
                    indexed_count,
                )

        logger.info(
            "Ingestion completed: user_id=%s, source_type=%s, "
            "chunks=%s, indexed=%s, pages=%s, total_pages=%s",
            user_id,
            source_type.value,
            chunk_count,
            indexed_count,
            len(pages_done),
            total_pages,
        )

        return indexed_count

    async def process_chunks(
        self,
        chunks: list[Document],
        source_type: SourceType,
        batch_number: int,
        *,
        user_id: str,
        stage_callback: StageCallback | None = None,
    ) -> int:
        """Create, embed, and save one batch of user-owned chunks."""

        if not chunks:
            return 0

        user_id = validate_user_id(user_id)

        records = create_chunks(
            chunks,
            source_type,
            user_id=user_id,
        )

        if not records:
            return 0

        texts = [record.content for record in records]

        if stage_callback:
            await stage_callback(
                IngestionStage.EMBEDDING,
                batch_number,
            )

        embeddings = await embed_documents(texts)

        if stage_callback:
            await stage_callback(
                IngestionStage.INDEXING,
                batch_number,
            )

        await get_vector_store().upsert_chunks(
            records,
            embeddings,
        )

        return len(records)


def validate_batch_size(batch_size: int) -> None:
    """Validate the configured ingestion batch size."""

    if (
        isinstance(batch_size, bool)
        or not isinstance(batch_size, int)
        or batch_size < 1
    ):
        raise RAGValidationError()


def validate_user_id(user_id: str) -> str:
    """Validate and normalize the document owner's ID."""

    if not isinstance(user_id, str) or not user_id.strip():
        raise RAGValidationError()

    return user_id.strip()


def create_chunks(
    documents: Iterable[Document],
    source_type: SourceType,
    *,
    user_id: str,
) -> list[DocumentChunk]:
    """Convert loaded documents into user-owned application chunks."""

    user_id = validate_user_id(user_id)

    records: list[DocumentChunk] = []

    for document in documents:
        # Copy metadata without modifying the original Document.
        metadata = dict(document.metadata)

        document_id = metadata.get("document_id")

        if not isinstance(document_id, (str, UUID)) or not str(document_id).strip():
            raise RAGValidationError()

        document_id = str(document_id).strip()

        version = metadata.get("document_version")

        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise RAGValidationError()

        chunk_index = metadata.get("chunk_index")

        if (
            isinstance(chunk_index, bool)
            or not isinstance(chunk_index, int)
            or chunk_index < 0
        ):
            raise RAGValidationError()

        if not isinstance(document.page_content, str):
            raise RAGValidationError()

        if not document.page_content.strip():
            raise RAGValidationError()

        chunk_id = f"{document_id}:v{version}:chunk-{chunk_index}"

        # Enforce trusted ownership on every individual chunk.
        metadata["user_id"] = user_id
        metadata["document_id"] = document_id
        metadata["document_version"] = version
        metadata["source_type"] = source_type.value

        records.append(
            DocumentChunk(
                id=chunk_id,
                content=document.page_content,
                metadata=metadata,
            )
        )

    return records


def count_pages(
    source: str | Path,
    source_type: SourceType,
    loader: object,
) -> int | None:
    """Get the page count when supported by the loader."""

    if source_type != SourceType.PDF:
        return None

    get_total_pages = getattr(
        loader,
        "get_total_pages",
        None,
    )

    if not callable(get_total_pages):
        return None

    return get_total_pages(source)
