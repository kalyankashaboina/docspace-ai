from __future__ import annotations

import asyncio
import logging
import tempfile
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.document import Document, DocumentStatus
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
        self._job_repository = ingestion_job_repository
        self._document_repository = document_repository
        self._pipeline = pipeline
        self._poll_interval_seconds = poll_interval_seconds
        self._stale_after_seconds = stale_after_seconds

    async def run_forever(self) -> None:
        logger.info("Ingestion worker started.")

        while True:
            processed = await self.run_once()

            if not processed:
                await asyncio.sleep(
                    self._poll_interval_seconds,
                )

    async def run_once(self) -> bool:
        job_id = await self._claim_job()

        if job_id is None:
            return False

        await self._process_job(job_id)

        return True

    async def _claim_job(self) -> str | None:
        async with self._session_factory() as db:
            recovered_count = (
                await self._job_repository.recover_stale_processing_jobs(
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

            job = await self._job_repository.claim_next(db)

            if job is None:
                await db.rollback()

                return None

            await db.commit()

            logger.info(
                "Claimed ingestion job.",
                extra={
                    "job_id": str(job.id),
                    "document_id": str(job.document_id),
                    "job_type": job.job_type.value,
                },
            )

            result = str(job.id)

            return result

    async def _process_job(
        self,
        job_id: str,
    ) -> None:
        try:
            async with self._session_factory() as db:
                job = await self._job_repository.get_by_id(
                    db,
                    job_id=job_id,
                )

                if job is None:
                    logger.warning(
                        "Ingestion job no longer exists.",
                        extra={
                            "job_id": job_id,
                        },
                    )

                    return

                if job.job_type == IngestionJobType.DELETE:
                    await self._process_delete_job(
                        db,
                        job=job,
                    )

                    await db.commit()

                    logger.info(
                        "Delete job completed.",
                        extra={
                            "job_id": str(job.id),
                            "document_id": str(job.document_id),
                        },
                    )

                    return

                indexed_chunks = await self._process_ingest_job(
                    db,
                    job=job,
                )

                await self._job_repository.mark_completed(
                    db,
                    job=job,
                    indexed_chunks=indexed_chunks,
                )

                await db.commit()

                logger.info(
                    "Ingestion job completed.",
                    extra={
                        "job_id": str(job.id),
                        "document_id": str(job.document_id),
                        "indexed_chunks": indexed_chunks,
                    },
                )

        except Exception as exc:
            await self._mark_job_failed(
                job_id=job_id,
                error=exc,
            )

    async def _mark_job_failed(
        self,
        *,
        job_id: str,
        error: Exception,
    ) -> None:
        logger.exception(
            "Ingestion job failed.",
            extra={
                "job_id": job_id,
            },
        )

        async with self._session_factory() as db:
            failed_job = await self._job_repository.get_by_id(
                db,
                job_id=job_id,
            )

            if failed_job is None:
                logger.warning(
                    "Could not mark missing ingestion job as failed.",
                    extra={
                        "job_id": job_id,
                    },
                )

                return

            await self._job_repository.mark_failed(
                db,
                job=failed_job,
                error_message=str(error),
            )

            await db.commit()

    async def _process_delete_job(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
    ) -> None:
        logger.info(
            "Processing delete job.",
            extra={
                "job_id": str(job.id),
                "document_id": str(job.document_id),
            },
        )

        document = await self._document_repository.get_by_id_without_user(
            db,
            document_id=job.document_id,
        )

        if document is None:
            await self._pipeline.delete_document(
                str(job.document_id),
            )

            logger.info(
                "Document already deleted. Vectors cleaned up.",
                extra={
                    "job_id": str(job.id),
                    "document_id": str(job.document_id),
                },
            )

            return

        await self._pipeline.delete_document(
            str(document.id),
        )

        if document.status == DocumentStatus.ARCHIVED:
            logger.info(
                "Deleted vectors for archived document.",
                extra={
                    "job_id": str(job.id),
                    "document_id": str(document.id),
                },
            )

            return

        await self._document_repository.delete(
            db,
            document=document,
        )

        logger.info(
            "Document and vectors deleted.",
            extra={
                "job_id": str(job.id),
                "document_id": str(document.id),
            },
        )

    async def _process_ingest_job(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
    ) -> int:
        document = await self._get_document_for_ingestion(
            db,
            job=job,
        )

        if document is None:
            return 0

        await self._job_repository.update_stage(
            db,
            job=job,
            stage=IngestionStage.LOADING,
        )

        await db.commit()

        indexed_chunks = await self._run_pipeline(
            db,
            job=job,
            document=document,
        )

        await self._cleanup_stale_document_data(
            db,
            job=job,
            document=document,
        )

        return indexed_chunks

    async def _get_document_for_ingestion(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
    ) -> Document | None:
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
                "Skipping ingestion for archived document.",
                extra={
                    "job_id": str(job.id),
                    "document_id": str(document.id),
                },
            )

            return None

        if document.version != job.document_version:
            logger.info(
                "Skipping stale ingestion job.",
                extra={
                    "job_id": str(job.id),
                    "document_id": str(document.id),
                    "job_version": job.document_version,
                    "current_version": document.version,
                },
            )

            return None

        if not document.file_data:
            raise ValueError(
                f"Document {document.id} has no file data.",
            )

        return document

    async def _run_pipeline(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
        document: Document,
    ) -> int:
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
                await self._job_repository.update_stage(
                    db,
                    job=job,
                    stage=stage,
                )

                await db.commit()

                logger.debug(
                    "Ingestion stage updated.",
                    extra={
                        "job_id": str(job.id),
                        "stage": stage.value,
                    },
                )

            async def on_batch_indexed(
                indexed_count: int,
            ) -> None:
                await self._job_repository.update_progress(
                    db,
                    job=job,
                    processed_chunks=indexed_count,
                    indexed_chunks=indexed_count,
                )

                await db.commit()

                logger.debug(
                    "Ingestion progress updated.",
                    extra={
                        "job_id": str(job.id),
                        "indexed_chunks": indexed_count,
                    },
                )

            indexed_chunks = await self._pipeline.run(
                source_path,
                filename=document.original_filename,
                mime_type=document.mime_type,
                metadata=metadata,
                on_stage=on_stage,
                on_batch_indexed=on_batch_indexed,
            )

        return indexed_chunks

    async def _cleanup_stale_document_data(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
        document: Document,
    ) -> None:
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

            logger.warning(
                "Document disappeared during ingestion. "
                "Vectors cleaned up.",
                extra={
                    "job_id": str(job.id),
                    "document_id": str(document.id),
                },
            )

            return

        current_version, current_status = ingestion_state

        if (
            current_status == DocumentStatus.ARCHIVED
            or current_version != job.document_version
        ):
            await self._pipeline.delete_document(
                str(document.id),
            )

            logger.warning(
                "Ingestion became stale. Vectors cleaned up.",
                extra={
                    "job_id": str(job.id),
                    "document_id": str(document.id),
                    "job_version": job.document_version,
                    "current_version": current_version,
                    "current_status": current_status.value,
                },
            )

            return

        await self._pipeline.delete_obsolete_document_versions(
            document_id=str(document.id),
            current_version=current_version,
        )

    @staticmethod
    def _create_source_file(
        *,
        temp_dir: str,
        document: Document,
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

        return source_path