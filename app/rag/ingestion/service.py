from __future__ import annotations

import tempfile
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.chat_app_exceptions import (
    DocumentArchived,
    DocumentNotFound,
)
from app.models.document import DocumentStatus
from app.models.ingestion_job import (
    IngestionJob,
    IngestionStage,
)
from app.rag.ingestion.pipeline import IngestionPipeline
from app.rag.vectorstore.store import VectorStore
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository


class IngestionService:
    def __init__(
        self,
        *,
        document_repository: DocumentRepository,
        ingestion_job_repository: IngestionJobRepository,
        pipeline: IngestionPipeline,
        vector_store: VectorStore,
    ) -> None:
        self._document_repository = document_repository
        self._ingestion_job_repository = ingestion_job_repository
        self._pipeline = pipeline
        self._vector_store = vector_store

    async def process_job(
        self,
        db: AsyncSession,
        *,
        job: IngestionJob,
    ) -> int:
        document = await self._document_repository.get_by_id_without_user(
            db=db,
            document_id=job.document_id,
        )

        if document is None:
            raise DocumentNotFound()

        if document.status == DocumentStatus.ARCHIVED:
            raise DocumentArchived()

        if document.version != job.document_version:
            raise ValueError(
                "Document version changed before ingestion started.",
            )

        if not document.file_data:
            raise ValueError(
                "Document file data is empty.",
            )

        await self._ingestion_job_repository.update_stage(
            db=db,
            job=job,
            stage=IngestionStage.LOADING,
        )

        await db.commit()

        with tempfile.TemporaryDirectory(
            prefix="rag-ingestion-",
        ) as temp_directory:
            source_path = self._create_source_file(
                directory=Path(temp_directory),
                filename=document.original_filename,
                file_data=document.file_data,
            )

            metadata = {
                "document_id": str(document.id),
                "document_version": document.version,
                "user_id": str(document.user_id),
                "file_name": document.original_filename or document.name,
                "mime_type": document.mime_type,
            }

            async def on_stage(
                stage: str,
            ) -> None:
                ingestion_stage = IngestionStage(
                    stage,
                )

                await self._ingestion_job_repository.update_stage(
                    db=db,
                    job=job,
                    stage=ingestion_stage,
                )

                await db.commit()

            async def on_batch_indexed(
                indexed_count: int,
            ) -> None:
                await self._ingestion_job_repository.update_progress(
                    db=db,
                    job=job,
                    indexed_chunks=indexed_count,
                    processed_chunks=indexed_count,
                )

                await db.commit()

            indexed_count = await self._pipeline.run(
                source=source_path,
                filename=document.original_filename,
                mime_type=document.mime_type,
                metadata=metadata,
                on_stage=on_stage,
                on_batch_indexed=on_batch_indexed,
            )

        current_state = await self._document_repository.get_ingestion_state(
            db=db,
            document_id=document.id,
        )

        if current_state is None:
            await self._vector_store.delete_document(
                str(document.id),
            )
            raise DocumentNotFound()

        current_version, current_status = current_state

        if current_status == DocumentStatus.ARCHIVED:
            await self._vector_store.delete_document(
                str(document.id),
            )
            raise DocumentArchived()

        if current_version != job.document_version:
            await self._vector_store.delete_document_version(
                str(document.id),
                job.document_version,
            )
            raise ValueError(
                "Document version changed during ingestion.",
            )

        if indexed_count == 0:
            raise ValueError(
                "No text could be extracted from the document.",
            )

        await self._vector_store.delete_obsolete_document_versions(
            str(document.id),
            document.version,
        )

        return indexed_count

    @staticmethod
    def _create_source_file(
        *,
        directory: Path,
        filename: str | None,
        file_data: bytes,
    ) -> Path:
        safe_filename = Path(filename).name if filename else "document"

        source_path = directory / safe_filename

        source_path.write_bytes(
            file_data,
        )

        result = source_path

        return result
