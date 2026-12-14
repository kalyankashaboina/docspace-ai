from __future__ import annotations

import asyncio
import logging
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.document import DocumentStatus
from app.models.ingestion_job import IngestionJob, IngestionJobType
from app.rag.chroma import get_vector_store
from app.rag.ingestion_pipeline import IngestionPipeline
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.storage.document_files import (
    delete_document_files,
    resolve_document_file_path,
)

logger = logging.getLogger(__name__)


class IngestionWorker:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        ingestion_job_repository: IngestionJobRepository,
        document_repository: DocumentRepository,
        pipeline: IngestionPipeline,
        poll_interval_seconds: int = 2,
        stale_after_seconds: int = 900,
    ) -> None:
        self.session_factory = session_factory
        self.ingestion_job_repository = ingestion_job_repository
        self.document_repository = document_repository
        self.pipeline = pipeline
        self.vector_store = get_vector_store()
        self.poll_interval_seconds = poll_interval_seconds
        self.stale_after_seconds = stale_after_seconds

    async def run_forever(self) -> None:
        logger.info("Ingestion worker started")

        while True:
            job_found = await self.run_once()

            if not job_found:
                await asyncio.sleep(self.poll_interval_seconds)

    async def run_once(self) -> bool:
        job_id = await self.claim_next_job()

        if job_id is None:
            return False

        await self.process_job(job_id)
        return True

    async def claim_next_job(self) -> UUID | None:
        async with self.session_factory() as database_session:
            recovered_job_count = (
                await self.ingestion_job_repository.recover_stale_processing_jobs(
                    database_session,
                    stale_after_seconds=self.stale_after_seconds,
                )
            )

            if recovered_job_count:
                logger.warning(
                    "Requeued %s stale ingestion jobs",
                    recovered_job_count,
                )

            await database_session.commit()

            ingestion_job = (
                await self.ingestion_job_repository.claim_next(database_session)
            )

            if ingestion_job is None:
                await database_session.rollback()
                return None

            await database_session.commit()

            logger.info(
                "Claimed ingestion job %s, type=%s, document=%s",
                ingestion_job.id,
                ingestion_job.job_type,
                ingestion_job.document_id,
            )

            return ingestion_job.id

    async def process_job(self, job_id: UUID) -> None:
        async with self.session_factory() as database_session:
            ingestion_job = (
                await self.ingestion_job_repository.get_by_id(
                    database_session,
                    job_id,
                )
            )

            if ingestion_job is None:
                logger.warning("Ingestion job %s no longer exists", job_id)
                return

            try:
                if ingestion_job.job_type == IngestionJobType.DELETE:
                    await self.delete_document_for_job(
                        database_session,
                        ingestion_job,
                    )
                    return

                indexed_chunk_count = await self.process_ingestion_job(
                    database_session,
                    ingestion_job,
                )

                # None means the document and its job were deleted.
                if indexed_chunk_count is None:
                    return

                await self.ingestion_job_repository.mark_completed(
                    database_session,
                    ingestion_job,
                    indexed_chunks=indexed_chunk_count,
                )
                await database_session.commit()

                logger.info(
                    "Ingestion job %s completed; indexed_chunks=%s",
                    job_id,
                    indexed_chunk_count,
                )

            except Exception as error:
                logger.exception("Ingestion job %s failed", job_id)
                await database_session.rollback()
                await self.mark_job_failed(job_id, error)

    async def process_ingestion_job(
        self,
        database_session: AsyncSession,
        ingestion_job: IngestionJob,
    ) -> int | None:
        document = await self.document_repository.get_by_id_without_user(
            database_session,
            ingestion_job.document_id,
        )

        if document is None:
            logger.warning(
                "Document %s is missing; removing its vectors",
                ingestion_job.document_id,
            )

            await self.vector_store.delete_document(
                str(ingestion_job.document_id)
            )
            return 0

        if document.status == DocumentStatus.ARCHIVED:
            logger.info(
                "Document %s is archived; removing its data",
                document.id,
            )

            await self.delete_document_for_job(
                database_session,
                ingestion_job,
                document=document,
            )
            return None

        if document.version != ingestion_job.document_version:
            logger.info(
                "Skipping outdated job %s: job_version=%s current_version=%s",
                ingestion_job.id,
                ingestion_job.document_version,
                document.version,
            )

            await self.vector_store.delete_version(
                str(document.id),
                ingestion_job.document_version,
            )
            return 0

        document_file_path = resolve_document_file_path(
            document.storage_path
        )

        if not document_file_path.is_file():
            raise FileNotFoundError(
                f"Document file does not exist: {document_file_path}"
            )

        filename = document.original_filename or document.name
        metadata: dict[str, object] = {
            "document_id": str(document.id),
            "document_version": document.version,
            "user_id": str(document.user_id),
            "file_name": filename,
        }

        logger.info(
            "Starting ingestion for document %s, version %s",
            document.id,
            document.version,
        )

        indexed_chunk_count = await self.pipeline.run(
            document_file_path,
            filename=filename,
            mime_type=getattr(document, "mime_type", None),
            metadata=metadata,
        )

        await self.vector_store.delete_old_versions(
            str(document.id),
            document.version,
        )

        return indexed_chunk_count

    async def delete_document_for_job(
        self,
        database_session: AsyncSession,
        ingestion_job: IngestionJob,
        document=None,
    ) -> None:
        if document is None:
            document = await self.document_repository.get_by_id_without_user(
                database_session,
                ingestion_job.document_id,
            )

        document_id = str(ingestion_job.document_id)

        # Delete vectors first so removed documents are no longer searchable.
        await self.vector_store.delete_document(document_id)

        if document is None:
            logger.info(
                "Document %s is already missing; vectors removed",
                document_id,
            )

            await self.ingestion_job_repository.mark_completed(
                database_session,
                ingestion_job,
                indexed_chunks=0,
            )
            await database_session.commit()
            return

        # Remove the local file before deleting the database record.
        delete_document_files(
            user_id=document.user_id,
            document_id=document.id,
        )

        await self.document_repository.delete(
            database_session,
            document,
        )
        await database_session.commit()

        logger.info("Deleted document %s and its associated data", document_id)

    async def mark_job_failed(
        self,
        job_id: UUID,
        error: Exception,
    ) -> None:
        error_message = str(error).strip() or type(error).__name__

        async with self.session_factory() as database_session:
            ingestion_job = (
                await self.ingestion_job_repository.get_by_id(
                    database_session,
                    job_id,
                )
            )

            if ingestion_job is None:
                logger.warning(
                    "Cannot record failure for job %s because it no longer exists",
                    job_id,
                )
                return

            await self.ingestion_job_repository.mark_failed(
                database_session,
                ingestion_job,
                error_message=error_message,
            )
            await database_session.commit()

        logger.error(
            "Marked ingestion job %s as failed: %s",
            job_id,
            error_message,
        )