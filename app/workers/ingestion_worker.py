from __future__ import annotations

import asyncio
import logging
import traceback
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
        """Claim and process one ingestion job."""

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
            "Worker claimed job: job_id=%s document_id=%s version=%s",
            job_id,
            document_id,
            document_version,
        )

        current_stage = IngestionStage.LOADING
        current_batch = 0

        try:
            # Fetch document details in a short-lived session.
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

            file_path = resolve_document_file_path(
                document_data["file_path"]
            )

            if not file_path.is_file():
                raise FileNotFoundError(
                    f"Document file does not exist: {file_path}"
                )

            metadata = {
                "document_id": document_data["document_id"],
                "document_version": document_data["document_version"],
                "user_id": document_data["user_id"],
            }

            # Persist the initial stage.
            await self._save_stage(
                job_id=job_id,
                stage=IngestionStage.LOADING,
            )

            logger.info(
                "Starting ingestion: job_id=%s document_id=%s version=%s",
                job_id,
                document_id,
                document_version,
            )

            async def save_stage(
                stage: IngestionStage,
                batch_number: int,
            ) -> None:
                """Persist the operation currently being executed."""

                nonlocal current_stage, current_batch

                current_stage = stage
                current_batch = batch_number

                await self._save_stage(
                    job_id=job_id,
                    stage=stage,
                )

                logger.info(
                    "Ingestion stage started: job_id=%s stage=%s batch=%s",
                    job_id,
                    stage.value,
                    batch_number,
                )

            async def save_progress(
                total_pages: int | None,
                processed_pages: int,
                processed_chunks: int,
                total_chunks: int | None,
                indexed_chunks: int,
            ) -> None:
                """Persist progress after a successfully indexed batch."""

                batch_size = self.pipeline.batch_size
                batch_number = (
                    processed_chunks + batch_size - 1
                ) // batch_size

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

                    progress_job.last_completed_batch = batch_number
                    progress_job.updated_at = datetime.now(timezone.utc)

                    # Commit counters and checkpoint atomically.
                    await progress_session.commit()

                logger.info(
                    "Ingestion progress saved: job_id=%s batch=%s "
                    "processed_chunks=%s indexed_chunks=%s "
                    "processed_pages=%s total_pages=%s total_chunks=%s",
                    job_id,
                    batch_number,
                    processed_chunks,
                    indexed_chunks,
                    processed_pages,
                    total_pages,
                    total_chunks,
                )

            indexed_chunks = await self.pipeline.run(
                file_path,
                filename=document_data["filename"],
                mime_type=document_data["mime_type"],
                metadata=metadata,
                progress_callback=save_progress,
                stage_callback=save_stage,
            )

            # Mark completion in a short-lived transaction.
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
                "Ingestion completed: job_id=%s document_id=%s "
                "indexed_chunks=%s",
                job_id,
                document_id,
                indexed_chunks,
            )

        except asyncio.CancelledError:
            logger.warning(
                "Ingestion worker cancelled: job_id=%s stage=%s batch=%s",
                job_id,
                current_stage.value,
                current_batch,
            )
            raise

        except Exception as error:
            # Capture the complete traceback before leaving the exception.
            traceback_text = traceback.format_exc()

            error_message = (
                f"Ingestion failed.\n"
                f"Job ID: {job_id}\n"
                f"Document ID: {document_id}\n"
                f"Document version: {document_version}\n"
                f"Stage: {current_stage.value}\n"
                f"Batch: {current_batch}\n"
                f"Exception type: {type(error).__name__}\n"
                f"Error: {error}\n\n"
                f"Traceback:\n{traceback_text}"
            )

            logger.exception(
                "Ingestion failed: job_id=%s document_id=%s "
                "version=%s stage=%s batch=%s exception_type=%s",
                job_id,
                document_id,
                document_version,
                current_stage.value,
                current_batch,
                type(error).__name__,
            )

            try:
                await self._mark_failed(
                    job_id=job_id,
                    error_message=error_message,
                    stage=current_stage,
                )
            except Exception:
                logger.exception(
                    "Could not persist ingestion failure: job_id=%s",
                    job_id,
                )

            return True

        return True

    async def _save_stage(
        self,
        *,
        job_id: UUID,
        stage: IngestionStage,
    ) -> None:
        """Persist the current stage."""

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
                    f"Ingestion job {job_id} is no longer processing."
                )

            await self.ingestion_job_repository.update_stage(
                session,
                job=job,
                stage=stage,
            )

            job.updated_at = datetime.now(timezone.utc)
            await session.commit()

    async def _mark_skipped(
        self,
        *,
        job_id: UUID,
        reason: str,
    ) -> None:
        """Mark an invalid or outdated job as skipped."""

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
                    "job_id=%s status=%s",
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
            "Ingestion job skipped: job_id=%s reason=%s",
            job_id,
            reason,
        )

    async def _mark_failed(
        self,
        *,
        job_id: UUID,
        error_message: str,
        stage: IngestionStage,
    ) -> None:
        """Persist failure details without resetting saved progress."""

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
                    "job_id=%s status=%s",
                    job_id,
                    job.status,
                )
                return

            # Preserve the actual stage that failed.
            job.stage = stage
            job.error_message = error_message
            job.updated_at = datetime.now(timezone.utc)

            await self.ingestion_job_repository.mark_failed(
                session,
                job=job,
                error_message=error_message,
            )

            # Keep the last successful batch and progress counters.
            await session.commit()

        logger.error(
            "Ingestion job marked failed: job_id=%s stage=%s",
            job_id,
            stage.value,
        )

