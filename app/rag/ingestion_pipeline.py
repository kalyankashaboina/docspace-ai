from __future__ import annotations

import logging
from collections.abc import Iterable
from pathlib import Path

from langchain_core.documents import Document

from app.rag.chunker import chunk_documents
from app.rag.chroma import get_vector_store
from app.rag.embedder import get_embedder
from app.rag.loaders.detector import detect_source_type
from app.rag.loaders.registry import LoaderRegistry
from app.rag.models.entities import DocumentChunk
from app.rag.models.enums import SourceType

logger = logging.getLogger(__name__)


class IngestionPipeline:
    def __init__(self, *, batch_size: int = 32) -> None:
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")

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
    ) -> int:
        source_type = detect_source_type(
            filename=filename,
            mime_type=mime_type,
            source=str(source),
        )

        logger.info("Loading document: %s", filename or source)

        try:
            loader = self.loader_registry.get(source_type)
            documents = loader.lazy_load(
                source,
                metadata=metadata,
            )

            logger.info("Splitting document into chunks: %s", filename or source)

            count = 0
            for chunks in chunk_documents(
                documents,
                batch_size=self.batch_size,
            ):
                count += await self.embed_and_index_chunks(
                    chunks,
                    source_type,
                )

            logger.info(
                "Document ingestion completed: source=%s indexed_chunks=%s",
                filename or source,
                count,
            )

            return count

        except Exception:
            logger.exception(
                "Document ingestion failed: source=%s",
                filename or source,
            )
            raise

    async def embed_and_index_chunks(
        self,
        chunks: list[Document],
        source_type: SourceType,
    ) -> int:
        if not chunks:
            return 0

        logger.info(
            "Generating embeddings for %s chunks",
            len(chunks),
        )

        try:
            texts = [chunk.page_content for chunk in chunks]
            embeddings = await self.embedder.embed_documents(texts)

        except Exception as error:
            logger.exception("Failed to generate chunk embeddings")
            raise RuntimeError(
                f"Failed to generate embeddings for {len(chunks)} chunks"
            ) from error

        records = self.create_document_chunks(
            chunks,
            source_type,
        )

        logger.info(
            "Upserting %s chunks into the vector store",
            len(records),
        )

        try:
            await self.vector_store.upsert_chunks(
                records,
                embeddings,
            )
        except Exception as error:
            logger.exception("Failed to upsert chunks into the vector store")
            raise RuntimeError(
                f"Failed to index {len(records)} chunks"
            ) from error

        return len(records)

    @staticmethod
    def create_document_chunks(
        chunks: Iterable[Document],
        source_type: SourceType,
    ) -> list[DocumentChunk]:
        records: list[DocumentChunk] = []

        for chunk in chunks:
            metadata = dict(chunk.metadata)

            document_id = metadata.get("document_id")
            if document_id is None:
                raise ValueError("Chunk metadata is missing document_id")

            version = int(metadata.get("document_version", 1))

            index = metadata.get("chunk_index")
            if index is None:
                raise ValueError("Chunk metadata is missing chunk_index")

            index = int(index)
            chunk_id = f"{document_id}:v{version}:chunk-{index}"

            metadata["document_id"] = str(document_id)
            metadata["document_version"] = version
            metadata["source_type"] = source_type.value

            records.append(
                DocumentChunk(
                    id=chunk_id,
                    content=chunk.page_content,
                    metadata=metadata,
                )
            )

        return records
