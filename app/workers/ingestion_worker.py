from __future__ import annotations

import asyncio
import logging
import tempfile
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.document import DocumentStatus
from app.models.ingestion_job import (
    IngestionJob,
    IngestionJobType,
    IngestionStage,
)
from app.rag.ingestion_pipeline import IngestionPipeline
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository

logger = logging.getLogger(__name__)


class IngestionWorker:
    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        ingestion_job_repository: IngestionJobRepository,
        document_repository: DocumentRepository,
        pipeline: IngestionPipeline,
        poll_interval_seconds: float = 2.0,
        stale_after_seconds: int = 900,
    ) -> None:
        if poll_interval_seconds <= 0:
            raise ValueError(
                "poll_interval_seconds must be greater than zero.",
            )

        if stale_after_seconds <= 0:
            raise ValueError(
                "stale_after_seconds must be greater than zero.",
            )

        self._session_factory = session_factory
        self._ingestion_job_repository = ingestion_job_repository
        self._document_repository = document_repository
        self._pipeline = pipeline
        self._poll_interval_seconds = poll_interval_seconds
        self._stale_after_seconds = stale_after_seconds

    async def run_forever(self) -> None:
        logger.info(
            "Ingestion worker started.",
        )

        while True:
            processed = await self.run_once()

            if not processed:
                await asyncio.sleep(
                    self._poll_interval_seconds,
                )

    async def run_once(self) -> bool:
        async with self._session_factory() as db:
            recovered_count = (
                await self._ingestion_job_repository.recover_stale_processing_jobs(
                    db,
                    stale_after_seconds=self._stale_after_seconds,
                )
            )

            if recovered_count:
                await db.commit()

                logger.warning(
                    "Recovered stale ingestion jobs.",
                    extra={
                        "recovered_count": recovered_count,
                    },
                )
            else:
                await db.rollback()

            job = await self._ingestion_job_repository.claim_next(
                db,
            )

            if job is None:
                await db.rollback()

                return recovered_count > 0

            await db.commit()

            job_id = job.id

        try:
            async with self._session_factory() as db:
                job = await self._ingestion_job_repository.get_by_id(
                    db,
                    job_id=job_id,
                )

                if job is None:
                    logger.warning(
                        "Ingestion job %s no longer exists.",
                        job_id,
                    )

                    return True

                if job.job_type == IngestionJobType.DELETE:
                    await self._process_delete_job(
                        db,
                        job=job,
                    )

                    await db.commit()

                    return True

                indexed_count = await self._process_ingest_job(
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
                    "Ingestion job %s completed.",
                    job.id,
                )

                return True

        except Exception as exc:
            logger.exception(
                "Ingestion job %s failed.",
                job_id,
            )

            async with self._session_factory() as db:
                failed_job = (
                    await self._ingestion_job_repository.get_by_id(
                        db,
                        job_id=job_id,
                    )
                )

                if failed_job is not None:
                    await self._ingestion_job_repository.mark_failed(
                        db,
                        job=failed_job,
                        error_message=str(exc),
                    )

                    await db.commit()

            return True

    async def _process_delete_job(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
    ) -> None:
        document = await self._document_repository.get_by_id_without_user(
            db,
            document_id=job.document_id,
        )

        if document is None:
            await self._pipeline.delete_document(
                str(job.document_id),
            )

            logger.info(
                "Document %s was already deleted. "
                "Vectors cleaned up.",
                job.document_id,
            )

            return

        await self._pipeline.delete_document(
            str(document.id),
        )

        if document.status == DocumentStatus.ARCHIVED:
            logger.info(
                "Deleted vectors for archived document %s.",
                document.id,
            )

            return

        await self._document_repository.delete(
            db,
            document=document,
        )

        logger.info(
            "Deleted document %s and its vectors.",
            document.id,
        )

    async def _process_ingest_job(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
    ) -> int:
        document = await self._document_repository.get_by_id_without_user(
            db,
            document_id=job.document_id,
        )

        if document is None:
            raise ValueError(
                f"Document {job.document_id} was not found.",
            )

        if document.status == DocumentStatus.ARCHIVED:
            logger.info(
                "Document %s is archived. Skipping ingestion.",
                document.id,
            )

            return 0

        if document.version != job.document_version:
            logger.info(
                "Skipping stale ingestion job %s. "
                "Job version=%s, current version=%s.",
                job.id,
                job.document_version,
                document.version,
            )

            return 0

        if not document.file_data:
            raise ValueError(
                f"Document {document.id} has no file data.",
            )

        await self._ingestion_job_repository.update_stage(
            db,
            job=job,
            stage=IngestionStage.LOADING,
        )

        await db.commit()

        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = self._create_source_file(
                temp_dir=temp_dir,
                document=document,
            )

            metadata = {
                "document_id": str(document.id),
                "document_version": document.version,
                "user_id": str(document.user_id),
                "file_name": document.original_filename,
                "source_type": document.source_type,
            }

            async def on_stage(
                stage: IngestionStage,
            ) -> None:
                await self._ingestion_job_repository.update_stage(
                    db,
                    job=job,
                    stage=stage,
                )

                await db.commit()

            async def on_batch_indexed(
                indexed_count: int,
            ) -> None:
                await self._ingestion_job_repository.update_progress(
                    db,
                    job=job,
                    processed_chunks=indexed_count,
                    indexed_chunks=indexed_count,
                )

                await db.commit()

            indexed_count = await self._pipeline.run(
                source_path,
                filename=document.original_filename,
                mime_type=document.mime_type,
                metadata=metadata,
                on_stage=on_stage,
                on_batch_indexed=on_batch_indexed,
            )

        ingestion_state = (
            await self._document_repository.get_ingestion_state(
                db,
                document_id=document.id,
            )
        )

        if ingestion_state is None:
            await self._pipeline.delete_document(
                str(document.id),
            )

            return 0

        current_version, current_status = ingestion_state

        if (
            current_status == DocumentStatus.ARCHIVED
            or current_version != job.document_version
        ):
            await self._pipeline.delete_document(
                str(document.id),
            )

            return 0

        await self._pipeline.delete_obsolete_document_versions(
            document_id=str(document.id),
            current_version=current_version,
        )

        result = indexed_count

        return result

    @staticmethod
    def _create_source_file(
        *,
        temp_dir: str,
        document: Any,
    ) -> Path:
        suffix = Path(
            document.original_filename,
        ).suffix

        source_path = (
            Path(temp_dir)
            / f"{document.id}{suffix}"
        )

        source_path.write_bytes(
            document.file_data,
        )

        result = source_path

        return result