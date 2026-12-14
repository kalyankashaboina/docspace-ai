from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.ingestion_job import (
    IngestionJob,
    IngestionJobStatus,
    IngestionJobType,
    IngestionStage,
)


class IngestionJobRepository:
    async def create(
        self,
        db: AsyncSession,
        *,
        document_id: UUID,
        document_version: int,
        job_type: IngestionJobType = IngestionJobType.INGEST,
    ) -> IngestionJob:
        job = IngestionJob(
            document_id=document_id,
            document_version=document_version,
            job_type=job_type,
            status=IngestionJobStatus.QUEUED,
            stage=IngestionStage.QUEUED,
        )

        db.add(job)

        await db.flush()

        return job

    async def recover_stale_processing_jobs(
        self,
        db: AsyncSession,
        *,
        stale_after_seconds: int,
    ) -> int:
        if stale_after_seconds <= 0:
            raise ValueError(
                "stale_after_seconds must be greater than zero.",
            )

        current_time = datetime.now(
            timezone.utc,
        )

        stale_before = current_time - timedelta(
            seconds=stale_after_seconds,
        )

        statement = (
            update(IngestionJob)
            .where(
                IngestionJob.status == IngestionJobStatus.PROCESSING,
                IngestionJob.updated_at < stale_before,
            )
            .values(
                status=IngestionJobStatus.QUEUED,
                stage=IngestionStage.QUEUED,
                started_at=None,
                completed_at=None,
                error_message=(
                    "Job was recovered after becoming stale "
                    "while processing."
                ),
                retry_count=IngestionJob.retry_count + 1,
            )
            .returning(IngestionJob.id)
        )

        result = await db.execute(
            statement,
        )

        recovered_job_ids = result.scalars().all()

        recovered_count = len(
            recovered_job_ids,
        )

        return recovered_count

    async def claim_next(
        self,
        db: AsyncSession,
    ) -> IngestionJob | None:
        statement = (
            select(IngestionJob)
            .where(
                IngestionJob.status == IngestionJobStatus.QUEUED,
            )
            .order_by(
                IngestionJob.created_at,
                IngestionJob.id,
            )
            .with_for_update(
                skip_locked=True,
            )
            .limit(1)
        )

        result = await db.execute(
            statement,
        )

        job = result.scalar_one_or_none()

        if job is None:
            return None

        job.status = IngestionJobStatus.PROCESSING
        job.stage = IngestionStage.QUEUED
        job.started_at = datetime.now(
            timezone.utc,
        )
        job.completed_at = None
        job.error_message = None

        await db.flush()

        return job

    async def get_by_id(
        self,
        db: AsyncSession,
        *,
        job_id: UUID,
    ) -> IngestionJob | None:
        statement = (
            select(IngestionJob)
            .options(
                joinedload(
                    IngestionJob.document,
                ),
            )
            .where(
                IngestionJob.id == job_id,
            )
        )

        result = await db.execute(
            statement,
        )

        job = result.unique().scalar_one_or_none()

        return job

    async def update_stage(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
        stage: IngestionStage,
    ) -> None:
        job.stage = stage

        await db.flush()

    async def update_progress(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
        processed_chunks: int,
        indexed_chunks: int,
    ) -> None:
        job.processed_chunks = processed_chunks
        job.indexed_chunks = indexed_chunks

        await db.flush()

    async def mark_completed(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
        indexed_chunks: int,
    ) -> None:
        job.status = IngestionJobStatus.COMPLETED
        job.stage = IngestionStage.COMPLETED
        job.processed_chunks = indexed_chunks
        job.indexed_chunks = indexed_chunks
        job.completed_at = datetime.now(
            timezone.utc,
        )
        job.error_message = None

        await db.flush()

    async def mark_failed(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
        error_message: str,
    ) -> None:
        job.status = IngestionJobStatus.FAILED
        job.stage = IngestionStage.FAILED
        job.error_message = error_message[:10000]
        job.completed_at = datetime.now(
            timezone.utc,
        )
        job.retry_count += 1

        await db.flush()