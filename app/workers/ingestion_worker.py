
from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.ingestion_job import (
    IngestionJobStatus,
    IngestionJobType,
    IngestionStage,
)
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import (
    IngestionJobRepository,
)
from app.rag.ingestion_pipeline import IngestionPipeline

logger = logging.getLogger(__name__)


class IngestionWorker:
    """Process queued document ingestion jobs."""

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

    async def process_next_job(self) -> bool:
        """Process one queued ingestion job.

        Returns True if a job was found and processed.
        Returns False if no queued job was found.
        """

        async with self.session_factory() as database_session:
            await self.ingestion_job_repository.recover_stale_processing_jobs(
                database_session,
                stale_after_seconds=self.stale_after_seconds,
            )

            ingestion_job = (
                await self.ingestion_job_repository.claim_next(
                    database_session
                )
            )

            if ingestion_job is None:
                await database_session.commit()
                return False

            # Keep only the values needed after this database session closes.
            job_id = ingestion_job.id
            document_id = ingestion_job.document_id
            document_version = ingestion_job.document_version
            job_type = ingestion_job.job_type

            await database_session.commit()

        # This worker only processes ingestion jobs.
        if job_type != IngestionJobType.INGEST:
            await self._mark_skipped(
                job_id=job_id,
                reason="This worker only supports ingestion jobs.",
            )
            return True

        try:
            async with self.session_factory() as database_session:
                document = await self.document_repository.get_by_id(
                    database_session,
                    document_id=document_id,
                )

                if document is None:
                    await self._mark_skipped_in_session(
                        database_session,
                        job_id=job_id,
                        reason="Document was not found.",
                    )
                    return True

                if document.version != document_version:
                    await self._mark_skipped_in_session(
                        database_session,
                        job_id=job_id,
                        reason=(
                            "Document version changed before ingestion "
                            "started."
                        ),
                    )
                    return True

                file_path = Path(document.file_path)
                filename = document.filename
                mime_type = document.mime_type

                metadata = {
                    "document_id": str(document.id),
                    "document_version": document.version,
                }

                # The session is kept open for progress updates.
                # Commit each update so clients can see current progress.
                async def save_progress(
                    total_pages: int | None,
                    processed_pages: int,
                    processed_chunks: int,
                    total_chunks: int | None,
                    indexed_chunks: int,
                ) -> None:
                    await self.ingestion_job_repository.update_progress(
                        database_session,
                        job=ingestion_job,
                        processed_chunks=processed_chunks,
                        indexed_chunks=indexed_chunks,
                        total_pages=total_pages,
                        processed_pages=processed_pages,
                    )
                    await database_session.commit()

                    logger.debug(
                        "Ingestion progress: job_id=%s, "
                        "processed_chunks=%s, total_chunks=%s, "
                        "indexed_chunks=%s, processed_pages=%s, "
                        "total_pages=%s",
                        job_id,
                        processed_chunks,
                        total_chunks,
                        indexed_chunks,
                        processed_pages,
                        total_pages,
                    )

                await self.ingestion_job_repository.update_stage(
                    database_session,
                    job=ingestion_job,
                    stage=IngestionStage.LOADING,
                )
                await database_session.commit()

                logger.info(
                    "Starting ingestion: job_id=%s, document_id=%s, "
                    "version=%s",
                    job_id,
                    document_id,
                    document_version,
                )

                indexed_chunks = await self.pipeline.run(
                    file_path,
                    filename=filename,
                    mime_type=mime_type,
                    metadata=metadata,
                    progress_callback=save_progress,
                )

                await self.ingestion_job_repository.mark_completed(
                    database_session,
                    job=ingestion_job,
                    indexed_chunks=indexed_chunks,
                )
                await database_session.commit()

                logger.info(
                    "Ingestion completed: job_id=%s, "
                    "indexed_chunks=%s",
                    job_id,
                    indexed_chunks,
                )

            # Clean up older vector-store versions only after successful
            # ingestion of the current document version.
            await self._delete_old_versions(
                document_id=document_id,
                current_version=document_version,
            )

        except Exception as error:
            logger.exception(
                "Ingestion failed: job_id=%s, document_id=%s",
                job_id,
                document_id,
            )

            await self._mark_failed(
                job_id=job_id,
                error_message=str(error),
            )

        return True

    async def _mark_skipped(
        self,
        *,
        job_id,
        reason: str,
    ) -> None:
        async with self.session_factory() as database_session:
            await self._mark_skipped_in_session(
                database_session,
                job_id=job_id,
                reason=reason,
            )

    async def _mark_skipped_in_session(
        self,
        database_session: AsyncSession,
        *,
        job_id,
        reason: str,
    ) -> None:
        ingestion_job = (
            await self.ingestion_job_repository.get_by_id(
                database_session,
                job_id=job_id,
            )
        )

        if ingestion_job is None:
            logger.warning(
                "Cannot mark missing job as skipped: job_id=%s",
                job_id,
            )
            return

        ingestion_job.status = IngestionJobStatus.SKIPPED
        ingestion_job.stage = IngestionStage.SKIPPED
        ingestion_job.completed_at = datetime.now(timezone.utc)
        ingestion_job.error_message = reason

        await database_session.commit()

        logger.info(
            "Ingestion job skipped: job_id=%s, reason=%s",
            job_id,
            reason,
        )

    async def _mark_failed(
        self,
        *,
        job_id,
        error_message: str,
    ) -> None:
        async with self.session_factory() as database_session:
            ingestion_job = (
                await self.ingestion_job_repository.get_by_id(
                    database_session,
                    job_id=job_id,
                )
            )

            if ingestion_job is None:
                logger.error(
                    "Cannot mark missing job as failed: job_id=%s",
                    job_id,
                )
                return

            await self.ingestion_job_repository.mark_failed(
                database_session,
                job=ingestion_job,
                error_message=error_message,
            )
            await database_session.commit()

    async def _delete_old_versions(
        self,
        *,
        document_id,
        current_version: int,
    ) -> None:
        """Remove outdated vector records after successful ingestion."""

        try:
            await self.pipeline.vector_store.delete_document_versions(
                document_id=str(document_id),
                exclude_version=current_version,
            )
        except Exception:
            # Ingestion has already succeeded. Log cleanup failure without
            # changing the completed ingestion job to failed.
            logger.exception(
                "Could not delete old vector versions: "
                "document_id=%s, current_version=%s",
                document_id,
                current_version,
            )
