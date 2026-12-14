
from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable, Iterable
from pathlib import Path

from langchain_core.documents import Document
from pypdf import PdfReader

from app.rag.chunker import chunk_documents
from app.rag.chroma import get_vector_store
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


class IngestionPipeline:
    """Load, chunk, embed, and index documents incrementally."""

    def __init__(self, *, batch_size: int = 32) -> None:
        if batch_size <= 0:
            raise ValueError(
                "batch_size must be greater than zero."
            )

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
    ) -> int:
        """Load, chunk, embed, and index a source in batches."""

        source_type = detect_source_type(
            filename=filename or Path(source).name,
            mime_type=mime_type,
            source=str(source),
        )

        total_pages = self._get_total_pages(
            source,
            source_type=source_type,
        )

        loader = self.loader_registry.get(source_type)

        documents = loader.lazy_load(
            source,
            metadata=metadata,
        )

        processed_chunks = 0
        indexed_chunks = 0
        processed_pages: set[int] = set()

        for chunks in chunk_documents(
            documents,
            batch_size=self.batch_size,
        ):
            if not chunks:
                continue

            indexed_count = await self.embed_and_index_chunks(
                chunks,
                source_type,
            )

            processed_chunks += len(chunks)
            indexed_chunks += indexed_count

            for chunk in chunks:
                page = chunk.metadata.get("page")

                if (
                    isinstance(page, int)
                    and not isinstance(page, bool)
                    and chunk.metadata.get("is_last_chunk_on_page")
                    is True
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

        # The final callback includes the total number of chunks.
        if progress_callback is not None:
            await progress_callback(
                total_pages,
                len(processed_pages),
                processed_chunks,
                processed_chunks,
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
    ) -> int:
        """Embed and index one batch of chunks."""

        if not chunks:
            return 0

        texts = [chunk.page_content for chunk in chunks]

        embeddings = await self.embedder.embed_documents(texts)

        records = self.create_document_chunks(
            chunks,
            source_type,
        )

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
            if document_id is None:
                raise ValueError(
                    "document_id is missing from chunk metadata."
                )

            version = int(
                chunk_metadata.get("document_version", 1)
            )

            chunk_index = chunk_metadata.get("chunk_index")
            if chunk_index is None:
                raise ValueError(
                    "chunk_index is missing from chunk metadata."
                )

            chunk_id = (
                f"{document_id}:v{version}:chunk-{chunk_index}"
            )

            chunk_metadata["document_id"] = str(document_id)
            chunk_metadata["document_version"] = version
            chunk_metadata["source_type"] = source_type.value

            result = DocumentChunk(
                id=chunk_id,
                content=chunk.page_content,
                metadata=chunk_metadata,
            )

            records.append(result)

        return records

    @staticmethod
    def _get_total_pages(
        source: str | Path,
        *,
        source_type: SourceType,
    ) -> int | None:
        """Return the PDF page count when available."""

        if source_type != SourceType.PDF:
            return None

        try:
            with open(source, "rb") as pdf_file:
                reader = PdfReader(pdf_file)
                result = len(reader.pages)
                return result

        except Exception:
            logger.warning(
                "Could not determine PDF page count for %s.",
                source,
                exc_info=True,
            )
            return None
