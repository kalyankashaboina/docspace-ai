from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.document import Document, DocumentStatus


class DocumentRepository:
    """Database operations for documents."""

    async def create(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        name: str,
        source_type: str,
        original_filename: str,
        mime_type: str,
        file_size: int,
        content_hash: str,
    ) -> Document:
        document = Document(
            user_id=user_id,
            name=name,
            source_type=source_type,
            original_filename=original_filename,
            mime_type=mime_type,
            file_size=file_size,
            content_hash=content_hash,
            version=1,
        )

        db.add(document)
        await db.flush()

        return document

    async def get_by_id(
        self,
        db: AsyncSession,
        *,
        document_id: UUID,
        user_id: UUID,
    ) -> Document | None:
        statement = select(Document).where(
            Document.id == document_id,
            Document.user_id == user_id,
        )

        result = await db.execute(statement)

        return result.scalar_one_or_none()

    async def get_all(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
    ) -> list[Document]:
        statement = (
            select(Document)
            .options(selectinload(Document.ingestion_jobs))
            .where(Document.user_id == user_id)
            .order_by(Document.created_at.desc())
        )

        result = await db.execute(statement)

        return list(result.scalars().all())

    async def get_active_ids(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
    ) -> list[UUID]:
        """Get IDs of all active documents for a user."""
        statement = select(Document.id).where(
            Document.user_id == user_id,
            Document.status == DocumentStatus.ACTIVE,
        )

        result = await db.execute(statement)
        res = list(result.scalars().all())
        return res

    async def get_by_content_hash(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        content_hash: str,
    ) -> Document | None:
        """Find a document with matching content for a user."""

        statement = select(Document).where(
            Document.user_id == user_id,
            Document.content_hash == content_hash,
        )

        result = await db.execute(statement)

        return result.scalar_one_or_none()

    async def get_by_content_hash_except(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        content_hash: str,
        document_id: UUID,
    ) -> Document | None:
        """Find matching content while excluding one document."""

        statement = select(Document).where(
            Document.user_id == user_id,
            Document.content_hash == content_hash,
            Document.id != document_id,
        )

        result = await db.execute(statement)

        return result.scalar_one_or_none()

    async def update(
        self,
        db: AsyncSession,
        *,
        document: Document,
        name: str,
    ) -> Document:
        """Update a document's name."""

        document.name = name

        await db.flush()
        await db.refresh(document)

        return document

    async def update_file(
        self,
        db: AsyncSession,
        *,
        document: Document,
        original_filename: str,
        mime_type: str,
        file_size: int,
        content_hash: str,
        storage_path: str,
    ) -> Document:
        """Update document metadata when a new file version is uploaded."""

        document.original_filename = original_filename
        document.mime_type = mime_type
        document.file_size = file_size
        document.storage_path = storage_path
        document.content_hash = content_hash
        document.version += 1

        await db.flush()
        await db.refresh(document)

        return document

    async def archive(
        self,
        db: AsyncSession,
        *,
        document: Document,
    ) -> Document:
        """Archive a document without deleting its file."""

        document.status = DocumentStatus.ARCHIVED

        await db.flush()
        await db.refresh(document)

        return document

    async def delete(
        self,
        db: AsyncSession,
        *,
        document: Document,
    ) -> None:
        """Delete a document from the database."""

        await db.delete(document)
        await db.flush()

    async def get_by_id_without_user(
        self,
        db: AsyncSession,
        *,
        document_id: UUID,
    ) -> Document | None:
        """Find a document by ID for internal worker operations."""

        statement = select(Document).where(
            Document.id == document_id,
        )

        result = await db.execute(statement)

        res = result.scalar_one_or_none()
        return res

    async def get_ingestion_state(
        self,
        db: AsyncSession,
        *,
        document_id: UUID,
    ) -> tuple[int, DocumentStatus] | None:
        """Return the current version and status of a document."""

        statement = select(
            Document.version,
            Document.status,
        ).where(
            Document.id == document_id,
        )

        result = await db.execute(statement)
        row = result.one_or_none()

        if row is None:
            return None

        return row.version, row.status
