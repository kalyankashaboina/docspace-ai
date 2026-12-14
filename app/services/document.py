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
from app.models.document import Document, DocumentStatus
from app.models.user import User
from app.rag.loaders.detector import detect_source_type
from app.rag.models.enums import SourceType
from app.rag.vectorstore.store import VectorStore
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository


class DocumentService:
    def __init__(
        self,
        repo: DocumentRepository,
        ingestion_job_repo: IngestionJobRepository,
        vector_store: VectorStore,
    ):
        self.repo = repo
        self.ingestion_job_repo = ingestion_job_repo
        self.vector_store = vector_store

    @staticmethod
    def calculate_content_hash(
        file_data: bytes,
    ) -> str:
        return hashlib.sha256(
            file_data,
        ).hexdigest()

    @staticmethod
    def resolve_document_name(
        name: str | None,
        filename: str | None,
    ) -> str:
        if name and name.strip():
            return name.strip()

        if filename and filename.strip():
            return filename.strip()

        return "Untitled document"

    async def create_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        file: UploadFile,
        name: str | None = None,
    ) -> Document:
        self._validate_file_type(
            filename=file.filename,
            mime_type=file.content_type,
        )

        file_data = await file.read()

        if not file_data:
            raise DocumentEmpty()

        content_hash = self.calculate_content_hash(
            file_data,
        )

        existing_document = await self.repo.get_by_content_hash(
            db=db,
            user_id=current_user.id,
            content_hash=content_hash,
        )

        if existing_document is not None:
            raise DocumentDuplicate()

        document_name = self.resolve_document_name(
            name=name,
            filename=file.filename,
        )

        document = await self.repo.create(
            db=db,
            user_id=current_user.id,
            name=document_name,
            source_type="file",
            original_filename=(file.filename or document_name),
            mime_type=(file.content_type or "application/octet-stream"),
            file_size=len(file_data),
            file_data=file_data,
            content_hash=content_hash,
        )

        await self.ingestion_job_repo.create(
            db=db,
            document_id=document.id,
            document_version=document.version,
        )

        await db.commit()
        await db.refresh(document)

        return document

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

    async def get_documents(
        self,
        db: AsyncSession,
        *,
        current_user: User,
    ) -> list[Document]:
        return await self.repo.get_all(
            db=db,
            user_id=current_user.id,
        )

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

        self._validate_file_type(
            filename=file.filename,
            mime_type=file.content_type,
        )

        file_data = await file.read()

        if not file_data:
            raise DocumentEmpty()

        content_hash = self.calculate_content_hash(
            file_data,
        )

        if document.content_hash == content_hash:
            raise DocumentDuplicate()

        existing_document = await self.repo.get_by_content_hash_except(
            db=db,
            user_id=current_user.id,
            content_hash=content_hash,
            document_id=document.id,
        )

        if existing_document is not None:
            raise DocumentDuplicate()

        updated_document = await self.repo.update_file(
            db=db,
            document=document,
            original_filename=(
                file.filename or document.original_filename or document.name
            ),
            mime_type=(file.content_type or "application/octet-stream"),
            file_size=len(file_data),
            file_data=file_data,
            content_hash=content_hash,
        )

        await self.ingestion_job_repo.create(
            db=db,
            document_id=updated_document.id,
            document_version=updated_document.version,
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

        await self.vector_store.delete_document(
            str(document.id),
        )

        archived_document = await self.repo.archive(
            db=db,
            document=document,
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

        await self.vector_store.delete_document(
            str(document.id),
        )

        await self.repo.delete(
            db=db,
            document=document,
        )

        await db.commit()

        return True

    @staticmethod
    def _validate_file_type(
        *,
        filename: str | None,
        mime_type: str | None,
    ) -> None:
        try:
            source_type = detect_source_type(
                filename=filename,
                mime_type=mime_type,
            )
        except ValueError as error:
            raise DocumentUnsupported() from error

        if source_type == SourceType.IMAGE:
            raise DocumentUnsupported(
                "Image OCR is not implemented; upload PDF, DOCX, XLSX, or text.",
            )
