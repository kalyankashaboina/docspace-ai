
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.ingestion_job import (
    IngestionJobStatus,
    IngestionStage,
)
from app.rag.ingestion_pipeline import IngestionPipeline
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.storage.document_files import resolve_document_file_path

logger = logging.getLogger(__name__)


class IngestionWorker:
    """Continuously process document ingestion jobs."""

    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        document_repository: DocumentRepository,
        ingestion_job_repository: IngestionJobRepository,
        pipeline: IngestionPipeline,
        stale_after_seconds: int = 900,
    ) -> None:
        if stale_after_seconds <= 0:
            raise ValueError(
                "stale_after_seconds must be greater than zero."
            )

        self.session_factory = session_factory
        self.document_repository = document_repository
        self.ingestion_job_repository = ingestion_job_repository
        self.pipeline = pipeline
        self.stale_after_seconds = stale_after_seconds

        logger.info(
            "Ingestion worker initialized: stale_after_seconds=%s",
            stale_after_seconds,
        )

    async def run_forever(self, poll_interval: float = 2.0) -> None:
        """Poll for ingestion jobs until the worker is stopped."""

        if poll_interval <= 0:
            raise ValueError("poll_interval must be greater than zero.")

        logger.info("Ingestion worker loop started")

        while True:
            try:
                job_found = await self.process_next_job()

                if not job_found:
                    await asyncio.sleep(poll_interval)

            except asyncio.CancelledError:
                logger.info("Ingestion worker shutdown requested")
                raise

            except Exception:
                logger.exception("Unexpected error in worker loop")
                await asyncio.sleep(poll_interval)

    async def process_next_job(self) -> bool:
        """Process one ingestion job; return False when none is available."""

        # Recover stale jobs and claim the next eligible job.
        async with self.session_factory() as session:
            await self.ingestion_job_repository.recover_stale_processing_jobs(
                session,
                stale_after_seconds=self.stale_after_seconds,
            )

            job = await self.ingestion_job_repository.claim_next(session)

            if job is None:
                await session.commit()
                return False

            job_id = job.id
            document_id = job.document_id
            document_version = job.document_version

            await session.commit()

        logger.info(
            "Worker claimed job: job_id=%s, document_id=%s",
            job_id,
            document_id,
        )

        try:
            # Load document details in a short-lived database session.
            async with self.session_factory() as session:
                document = (
                    await self.document_repository.get_by_id_without_user(
                        session,
                        document_id=document_id,
                    )
                )

                if document is None:
                    document_data = None
                    skip_reason = "Document was not found."

                elif document.version != document_version:
                    document_data = None
                    skip_reason = (
                        "Document version changed before ingestion started."
                    )

                else:
                    document_data = {
                        "file_path": document.storage_path,
                        "filename": document.original_filename,
                        "mime_type": document.mime_type,
                        "document_id": str(document.id),
                        "document_version": document.version,
                        "user_id": str(document.user_id),
                    }
                    skip_reason = ""

            if document_data is None:
                await self._mark_skipped(
                    job_id=job_id,
                    reason=skip_reason,
                )
                return True

            # Resolve the relative path inside the uploads directory.
            file_path = resolve_document_file_path(
                document_data["file_path"]
            )
            filename = document_data["filename"]
            mime_type = document_data["mime_type"]

            if not file_path.is_file():
                raise FileNotFoundError(
                    f"Document file does not exist: {file_path}"
                )

            metadata = {
                "document_id": document_data["document_id"],
                "document_version": document_data["document_version"],
                "user_id": document_data["user_id"],
            }

            # Set the initial stage in a short transaction.
            async with self.session_factory() as session:
                job = await self.ingestion_job_repository.get_by_id(
                    session,
                    job_id=job_id,
                )

                if job is None:
                    raise RuntimeError(
                        f"Ingestion job {job_id} no longer exists."
                    )

                if job.status != IngestionJobStatus.PROCESSING:
                    logger.warning(
                        "Job is no longer processing: job_id=%s, status=%s",
                        job_id,
                        job.status,
                    )
                    return True

                await self.ingestion_job_repository.update_stage(
                    session,
                    job=job,
                    stage=IngestionStage.LOADING,
                )
                job.updated_at = datetime.now(timezone.utc)
                await session.commit()

            logger.info(
                "Starting ingestion: job_id=%s, document_id=%s, version=%s",
                job_id,
                document_id,
                document_version,
            )

            async def save_progress(
                total_pages: int | None,
                processed_pages: int,
                processed_chunks: int,
                total_chunks: int | None,
                indexed_chunks: int,
            ) -> None:
                """Persist ingestion progress in a separate session."""

                async with self.session_factory() as progress_session:
                    progress_job = (
                        await self.ingestion_job_repository.get_by_id(
                            progress_session,
                            job_id=job_id,
                        )
                    )

                    if progress_job is None:
                        raise RuntimeError(
                            f"Ingestion job {job_id} no longer exists."
                        )

                    if (
                        progress_job.status
                        != IngestionJobStatus.PROCESSING
                    ):
                        raise RuntimeError(
                            f"Ingestion job {job_id} is no longer processing."
                        )

                    await self.ingestion_job_repository.update_progress(
                        progress_session,
                        job=progress_job,
                        processed_chunks=processed_chunks,
                        indexed_chunks=indexed_chunks,
                        total_pages=total_pages,
                        processed_pages=processed_pages,
                    )

                    progress_job.updated_at = datetime.now(timezone.utc)
                    await progress_session.commit()

                logger.debug(
                    "Ingestion progress: job_id=%s, pages=%s/%s, "
                    "chunks=%s/%s, indexed=%s",
                    job_id,
                    processed_pages,
                    total_pages,
                    processed_chunks,
                    total_chunks,
                    indexed_chunks,
                )

            logger.info("Calling ingestion pipeline: job_id=%s", job_id)

            indexed_chunks = await self.pipeline.run(
                file_path,
                filename=filename,
                mime_type=mime_type,
                metadata=metadata,
                progress_callback=save_progress,
            )

            # Mark the job completed in a new transaction.
            async with self.session_factory() as session:
                job = await self.ingestion_job_repository.get_by_id(
                    session,
                    job_id=job_id,
                )

                if job is None:
                    raise RuntimeError(
                        f"Ingestion job {job_id} no longer exists."
                    )

                if job.status != IngestionJobStatus.PROCESSING:
                    raise RuntimeError(
                        f"Cannot complete job {job_id}: "
                        f"current status is {job.status}."
                    )

                await self.ingestion_job_repository.mark_completed(
                    session,
                    job=job,
                    indexed_chunks=indexed_chunks,
                )
                await session.commit()

            logger.info(
                "Ingestion completed: job_id=%s, indexed_chunks=%s",
                job_id,
                indexed_chunks,
            )

        except asyncio.CancelledError:
            logger.warning(
                "Ingestion worker cancelled while processing job_id=%s",
                job_id,
            )
            raise

        except Exception as error:
            logger.exception(
                "Ingestion failed: job_id=%s, document_id=%s",
                job_id,
                document_id,
            )

            try:
                await self._mark_failed(
                    job_id=job_id,
                    error_message=str(error),
                )
            except Exception:
                logger.exception(
                    "Could not mark ingestion job as failed: job_id=%s",
                    job_id,
                )

            return True

        return True

    async def _mark_skipped(
        self,
        *,
        job_id: UUID,
        reason: str,
    ) -> None:
        """Mark an invalid or outdated ingestion job as skipped."""

        async with self.session_factory() as session:
            job = await self.ingestion_job_repository.get_by_id(
                session,
                job_id=job_id,
            )

            if job is None:
                logger.warning(
                    "Cannot mark missing job as skipped: job_id=%s",
                    job_id,
                )
                return

            if job.status != IngestionJobStatus.PROCESSING:
                logger.warning(
                    "Cannot skip job outside PROCESSING status: "
                    "job_id=%s, status=%s",
                    job_id,
                    job.status,
                )
                return

            job.status = IngestionJobStatus.SKIPPED
            job.stage = IngestionStage.SKIPPED
            job.completed_at = datetime.now(timezone.utc)
            job.updated_at = datetime.now(timezone.utc)
            job.error_message = reason

            await session.commit()

        logger.info(
            "Ingestion job skipped: job_id=%s, reason=%s",
            job_id,
            reason,
        )

    async def _mark_failed(
        self,
        *,
        job_id: UUID,
        error_message: str,
    ) -> None:
        """Mark a job as failed if it is still processing."""

        async with self.session_factory() as session:
            job = await self.ingestion_job_repository.get_by_id(
                session,
                job_id=job_id,
            )

            if job is None:
                logger.error(
                    "Cannot mark missing job as failed: job_id=%s",
                    job_id,
                )
                return

            if job.status != IngestionJobStatus.PROCESSING:
                logger.warning(
                    "Job is no longer processing; not marking it failed: "
                    "job_id=%s, status=%s",
                    job_id,
                    job.status,
                )
                return

            await self.ingestion_job_repository.mark_failed(
                session,
                job=job,
                error_message=error_message,
            )

            job.updated_at = datetime.now(timezone.utc)
            await session.commit()

        logger.error("Ingestion job marked failed: job_id=%s", job_id)
