import hashlib
import logging
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.chat_app_exceptions import (
    DocumentArchived,
    DocumentDuplicate,
    DocumentEmpty,
    DocumentNameInvalid,
    DocumentNotFound,
    DocumentUnsupported,
)
from app.models.document import Document, DocumentSourceType, DocumentStatus
from app.models.ingestion_job import IngestionJobType
from app.models.user import User
from app.rag.exceptions import RAGUnsupportedSourceError
from app.rag.ingestion.loaders.detector import detect_source_type
from app.rag.store.factory import get_vector_store
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.storage.document_files import (
    delete_document_file,
    store_document_file,
)

logger = logging.getLogger(__name__)


class DocumentService:
    def __init__(
        self,
        document_repo: DocumentRepository,
        ingestion_job_repo: IngestionJobRepository,
    ):
        self.document_repo = document_repo
        self.ingestion_job_repo = ingestion_job_repo

    # Create a document, store its file, and queue background ingestion.
    async def create_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        file: UploadFile,
        name: str | None = None,
    ) -> Document:
        document_name = name.strip() if name is not None else None
        if name is not None and not document_name:
            raise DocumentNameInvalid()

        file_data, filename, mime_type = await self.validate_uploaded_file(file)
        content_hash = self.calculate_content_hash(file_data)

        await self.check_duplicate(
            db,
            user_id=current_user.id,
            content_hash=content_hash,
        )

        document_name = document_name or filename

        document = await self.document_repo.create(
            db=db,
            user_id=current_user.id,
            name=document_name,
            source_type=DocumentSourceType.FILE.value,
            original_filename=filename,
            mime_type=mime_type,
            file_size=len(file_data),
            content_hash=content_hash,
        )

        storage_path = None

        try:
            storage_path = store_document_file(
                file_data,
                user_id=current_user.id,
                document_id=document.id,
                document_version=document.version,
                original_filename=filename,
            )

            document.storage_path = storage_path

            await self.ingestion_job_repo.create(
                db=db,
                document_id=document.id,
                document_version=document.version,
                job_type=IngestionJobType.INGEST,
            )

            await db.commit()
            await db.refresh(document)
            return document

        except Exception:
            await db.rollback()

            if storage_path is not None:
                delete_document_file(storage_path)

            raise

    # Update the document's name without re-ingesting its contents.
    async def update_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        document_id: UUID,
        name: str,
    ) -> Document:
        document = await self.get_active_document(
            db,
            user_id=current_user.id,
            document_id=document_id,
        )

        document_name = name.strip()
        if not document_name:
            raise DocumentNameInvalid()

        await self.document_repo.update(
            db=db,
            document=document,
            name=document_name,
        )

        await db.commit()
        await db.refresh(document)
        return document

    # Replace the file with a new version and queue background ingestion.
    async def update_document_file(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        document_id: UUID,
        file: UploadFile,
    ) -> Document:
        document = await self.get_active_document(
            db,
            user_id=current_user.id,
            document_id=document_id,
        )

        file_data, filename, mime_type = await self.validate_uploaded_file(
            file,
            fallback_filename=document.original_filename or document.name,
        )
        content_hash = self.calculate_content_hash(file_data)

        if document.content_hash == content_hash:
            raise DocumentDuplicate()

        await self.check_duplicate(
            db,
            user_id=current_user.id,
            content_hash=content_hash,
            exclude_document_id=document.id,
        )

        next_version = document.version + 1
        new_storage_path = store_document_file(
            file_data,
            user_id=current_user.id,
            document_id=document.id,
            document_version=next_version,
            original_filename=filename,
        )

        try:
            await self.document_repo.update_file(
                db=db,
                document=document,
                original_filename=filename,
                mime_type=mime_type,
                file_size=len(file_data),
                content_hash=content_hash,
                storage_path=new_storage_path,
            )

            await self.ingestion_job_repo.create(
                db=db,
                document_id=document.id,
                document_version=document.version,
                job_type=IngestionJobType.INGEST,
            )

            await db.commit()
            await db.refresh(document)
            return document

        except Exception:
            await db.rollback()
            delete_document_file(new_storage_path)
            raise

    # Archive a document without permanently deleting its database record or file.
    async def archive_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        document_id: UUID,
    ) -> Document:
        document = await self.get_active_document(
            db,
            user_id=current_user.id,
            document_id=document_id,
        )

        try:
            await self.document_repo.archive(
                db=db,
                document=document,
            )

            await db.commit()
            await db.refresh(document)
            return document

        except Exception:
            await db.rollback()
            raise

    # Permanently delete the document's vectors, database record, and stored file.
    async def delete_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        document_id: UUID,
    ) -> bool:
        document = await self.document_repo.get_by_id(
            db=db,
            document_id=document_id,
            user_id=current_user.id,
        )

        if document is None:
            raise DocumentNotFound()

        storage_path = document.storage_path

        # Delete vectors first. If this fails, PostgreSQL remains unchanged.
        await get_vector_store().delete_document(str(document.id))

        try:
            # Delete the PostgreSQL record and commit the transaction.
            await self.document_repo.delete(
                db=db,
                document=document,
            )
            await db.commit()

        except Exception:
            await db.rollback()

            # A DB rollback cannot restore vectors already deleted from Qdrant.
            logger.exception(
                "Database deletion failed after vector deletion for document %s",
                document_id,
            )
            raise

        # Remove the file only after PostgreSQL successfully commits.
        try:
            if storage_path:
                delete_document_file(storage_path)
        except Exception:
            logger.exception(
                "File cleanup failed for document %s at %s",
                document_id,
                storage_path,
            )

        return True

    # Retrieve one document belonging to the current user.
    async def get_document(
        self,
        db: AsyncSession,
        *,
        current_user: User,
        document_id: UUID,
    ) -> Document:
        document = await self.document_repo.get_by_id(
            db=db,
            document_id=document_id,
            user_id=current_user.id,
        )

        if document is None:
            raise DocumentNotFound()

        return document

    # Retrieve all documents belonging to the current user.
    async def get_documents(
        self,
        db: AsyncSession,
        *,
        current_user: User,
    ) -> list[Document]:
        return await self.document_repo.get_all(
            db=db,
            user_id=current_user.id,
        )

    # Retrieve a document only if it exists and is not archived.
    async def get_active_document(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        document_id: UUID,
    ) -> Document:
        document = await self.document_repo.get_by_id(
            db=db,
            document_id=document_id,
            user_id=user_id,
        )

        if document is None:
            raise DocumentNotFound()

        if document.status == DocumentStatus.ARCHIVED:
            raise DocumentArchived()

        return document

    # Validate an uploaded file and determine its supported source type.
    async def validate_uploaded_file(
        self,
        file: UploadFile,
        *,
        fallback_filename: str | None = None,
    ) -> tuple[bytes, str, str]:
        file_data = await file.read()

        if not file_data:
            raise DocumentEmpty()

        filename = file.filename or fallback_filename or "unknown"
        mime_type = file.content_type or "application/octet-stream"

        try:
            detect_source_type(
                filename=filename,
                mime_type=mime_type,
            )
        except RAGUnsupportedSourceError as exc:
            raise DocumentUnsupported(
                f"Uploaded file type is not supported: {filename}"
            ) from exc

        return file_data, filename, mime_type

    # Check whether the same file content already exists for this user.
    async def check_duplicate(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        content_hash: str,
        exclude_document_id: UUID | None = None,
    ) -> None:
        if exclude_document_id is None:
            existing_document = await self.document_repo.get_by_content_hash(
                db=db,
                user_id=user_id,
                content_hash=content_hash,
            )
        else:
            existing_document = await self.document_repo.get_by_content_hash_except(
                db=db,
                user_id=user_id,
                content_hash=content_hash,
                document_id=exclude_document_id,
            )

        if existing_document is not None:
            raise DocumentDuplicate()

    # Calculate a SHA-256 hash to detect duplicate file contents.
    @staticmethod
    def calculate_content_hash(file_data: bytes) -> str:
        return hashlib.sha256(file_data).hexdigest()
