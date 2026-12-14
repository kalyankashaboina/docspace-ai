from __future__ import annotations

import asyncio
import logging

from app.config.database import database
from app.rag.chunking.chunker import DocumentChunker
from app.rag.embeddings.embedder import EmbeddingService
from app.rag.ingestion.pipeline import IngestionPipeline
from app.rag.ingestion.service import IngestionService
from app.rag.loaders.registry import LoaderRegistry
from app.rag.vectorstore.store import VectorStore
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository

logger = logging.getLogger(
    __name__,
)


class IngestionWorker:
    def __init__(
        self,
        *,
        pipeline: IngestionPipeline,
        vector_store: VectorStore,
        poll_interval: float = 2.0,
        stale_after_seconds: int = 3600,
    ) -> None:
        if poll_interval <= 0:
            raise ValueError(
                "poll_interval must be greater than zero.",
            )

        if stale_after_seconds <= 0:
            raise ValueError(
                "stale_after_seconds must be greater than zero.",
            )

        self._pipeline = pipeline
        self._vector_store = vector_store
        self._poll_interval = poll_interval
        self._stale_after_seconds = stale_after_seconds

        self._document_repository = DocumentRepository()

        self._ingestion_job_repository = IngestionJobRepository()

        self._ingestion_service = IngestionService(
            document_repository=(self._document_repository),
            ingestion_job_repository=(self._ingestion_job_repository),
            pipeline=self._pipeline,
            vector_store=self._vector_store,
        )

    async def run_forever(self) -> None:
        logger.info(
            "RAG ingestion worker started.",
        )

        while True:
            try:
                processed = await self.run_once()

                if not processed:
                    await asyncio.sleep(
                        self._poll_interval,
                    )

            except asyncio.CancelledError:
                logger.info(
                    "RAG ingestion worker stopped.",
                )

                raise

            except Exception:
                logger.exception(
                    "Unexpected ingestion worker error.",
                )

                await asyncio.sleep(
                    self._poll_interval,
                )

    async def run_once(self) -> bool:
        db = database.get_session()

        try:
            recovered_count = (
                await self._ingestion_job_repository.recover_stale_processing_jobs(
                    db,
                    stale_after_seconds=(self._stale_after_seconds),
                )
            )

            if recovered_count:
                await db.commit()

                logger.warning(
                    "Recovered stale ingestion jobs.",
                    extra={
                        "recovered_count": (recovered_count),
                    },
                )

            job = await self._ingestion_job_repository.claim_next(
                db,
            )

            if job is None:
                await db.rollback()

                return recovered_count > 0

            await db.commit()

            try:
                indexed_count = await self._ingestion_service.process_job(
                    db,
                    job=job,
                )

                await self._ingestion_job_repository.mark_completed(
                    db,
                    job=job,
                    indexed_chunks=indexed_count,
                )

                await db.commit()

                logger.info(
                    "Ingestion job completed.",
                    extra={
                        "job_id": str(job.id),
                        "document_id": str(
                            job.document_id,
                        ),
                        "indexed_chunks": (indexed_count),
                    },
                )

            except Exception as error:
                await db.rollback()

                failed_job = await self._ingestion_job_repository.get_by_id(
                    db,
                    job_id=job.id,
                )

                if failed_job is not None:
                    await self._ingestion_job_repository.mark_failed(
                        db,
                        job=failed_job,
                        error_message=str(error),
                    )

                    await db.commit()

                logger.exception(
                    "Ingestion job failed.",
                    extra={
                        "job_id": str(job.id),
                        "document_id": str(
                            job.document_id,
                        ),
                    },
                )

            return True

        finally:
            await db.close()


def create_ingestion_worker(
    *,
    embedding_service: EmbeddingService,
    vector_store: VectorStore,
    batch_size: int = 32,
    poll_interval: float = 2.0,
    stale_after_seconds: int = 3600,
) -> IngestionWorker:
    loader_registry = LoaderRegistry()

    chunker = DocumentChunker()

    pipeline = IngestionPipeline(
        loader_registry=loader_registry,
        chunker=chunker,
        embedding_service=embedding_service,
        vector_store=vector_store,
        batch_size=batch_size,
    )

    worker = IngestionWorker(
        pipeline=pipeline,
        vector_store=vector_store,
        poll_interval=poll_interval,
        stale_after_seconds=stale_after_seconds,
    )

    return worker
