from __future__ import annotations

import hashlib
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.chat_app_exceptions import (
    DocumentArchived,
    DocumentDuplicate,
    DocumentEmpty,
    DocumentNotFound,
    DocumentUnsupported,
)
from app.models.document import (
    Document,
    DocumentSourceType,
    DocumentStatus,
)
from app.models.ingestion_job import IngestionJobType
from app.models.user import User
from app.rag.loaders.detector import detect_source_type
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository


class DocumentService:
    def __init__(
        self,
        repo: DocumentRepository,
        ingestion_job_repo: IngestionJobRepository,
    ):
        self.repo = repo
        self.ingestion_job_repo = ingestion_job_repo

    async def create_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        file: UploadFile,
        name: str | None = None,
    ) -> Document:
        file_data = await file.read()

        if not file_data:
            raise DocumentEmpty()

        original_filename = file.filename or "unknown"

        try:
            detect_source_type(
                filename=original_filename,
                mime_type=file.content_type,
            )
        except ValueError as exc:
            raise DocumentUnsupported(
                f"Uploaded file type is not supported: "
                f"{original_filename}",
            ) from exc

        content_hash = self.calculate_content_hash(
            file_data,
        )

        existing_document = (
            await self.repo.get_by_content_hash(
                db=db,
                user_id=current_user.id,
                content_hash=content_hash,
            )
        )

        if existing_document is not None:
            raise DocumentDuplicate()

        document_name = (
            name.strip()
            if name is not None
            else original_filename
        )

        if not document_name:
            raise ValueError(
                "Document name cannot be empty.",
            )

        document = await self.repo.create(
            db=db,
            user_id=current_user.id,
            name=document_name,
            source_type=DocumentSourceType.FILE.value,
            original_filename=original_filename,
            mime_type=(
                file.content_type
                or "application/octet-stream"
            ),
            file_size=len(file_data),
            file_data=file_data,
            content_hash=content_hash,
        )

        await self.ingestion_job_repo.create(
            db=db,
            document_id=document.id,
            document_version=document.version,
            job_type=IngestionJobType.INGEST,
        )

        await db.commit()

        await db.refresh(
            document,
        )

        return document

    async def get_documents(
        self,
        db: AsyncSession,
        *,
        current_user: User,
    ) -> list[Document]:
        documents = await self.repo.get_all(
            db=db,
            user_id=current_user.id,
        )

        return documents

    async def get_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        document_id: UUID,
    ) -> Document:
        document = await self.repo.get_by_id(
            db=db,
            document_id=document_id,
            user_id=current_user.id,
        )

        if document is None:
            raise DocumentNotFound()

        return document

    async def update_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        document_id: UUID,
        name: str,
    ) -> Document:
        document = await self.repo.get_by_id(
            db=db,
            document_id=document_id,
            user_id=current_user.id,
        )

        if document is None:
            raise DocumentNotFound()

        if document.status == DocumentStatus.ARCHIVED:
            raise DocumentArchived()

        document_name = name.strip()

        if not document_name:
            raise ValueError(
                "Document name cannot be empty.",
            )

        updated_document = await self.repo.update(
            db=db,
            document=document,
            name=document_name,
        )

        await db.commit()

        return updated_document

    async def update_document_file(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        document_id: UUID,
        file: UploadFile,
    ) -> Document:
        document = await self.repo.get_by_id(
            db=db,
            document_id=document_id,
            user_id=current_user.id,
        )

        if document is None:
            raise DocumentNotFound()

        if document.status == DocumentStatus.ARCHIVED:
            raise DocumentArchived()

        original_filename = (
            file.filename
            or document.original_filename
            or document.name
        )

        try:
            detect_source_type(
                filename=original_filename,
                mime_type=file.content_type,
            )
        except ValueError as exc:
            raise DocumentUnsupported(
                f"Uploaded file type is not supported: "
                f"{original_filename}",
            ) from exc

        file_data = await file.read()

        if not file_data:
            raise DocumentEmpty()

        content_hash = self.calculate_content_hash(
            file_data,
        )

        if document.content_hash == content_hash:
            raise DocumentDuplicate()

        existing_document = (
            await self.repo.get_by_content_hash_except(
                db=db,
                user_id=current_user.id,
                content_hash=content_hash,
                document_id=document.id,
            )
        )

        if existing_document is not None:
            raise DocumentDuplicate()

        updated_document = await self.repo.update_file(
            db=db,
            document=document,
            original_filename=original_filename,
            mime_type=(
                file.content_type
                or "application/octet-stream"
            ),
            file_size=len(file_data),
            file_data=file_data,
            content_hash=content_hash,
        )

        await self.ingestion_job_repo.create(
            db=db,
            document_id=updated_document.id,
            document_version=updated_document.version,
            job_type=IngestionJobType.INGEST,
        )

        await db.commit()

        return updated_document

    async def archive_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        document_id: UUID,
    ) -> Document:
        document = await self.repo.get_by_id(
            db=db,
            document_id=document_id,
            user_id=current_user.id,
        )

        if document is None:
            raise DocumentNotFound()

        if document.status == DocumentStatus.ARCHIVED:
            raise DocumentArchived()

        archived_document = await self.repo.archive(
            db=db,
            document=document,
        )

        await self.ingestion_job_repo.create(
            db=db,
            document_id=document.id,
            document_version=document.version,
            job_type=IngestionJobType.DELETE,
        )

        await db.commit()

        return archived_document

    async def delete_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        document_id: UUID,
    ) -> bool:
        document = await self.repo.get_by_id(
            db=db,
            document_id=document_id,
            user_id=current_user.id,
        )

        if document is None:
            raise DocumentNotFound()

        await self.ingestion_job_repo.create(
            db=db,
            document_id=document.id,
            document_version=document.version,
            job_type=IngestionJobType.DELETE,
        )

        await db.commit()

        return True

    @staticmethod
    def calculate_content_hash(
        file_data: bytes,
    ) -> str:
        content_hash = hashlib.sha256(
            file_data,
        ).hexdigest()

        return content_hash