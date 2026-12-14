from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentStatus


class DocumentRepository:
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
            .where(Document.user_id == user_id)
            .order_by(Document.created_at.desc())
        )

        result = await db.execute(statement)

        return list(result.scalars().all())

    async def get_by_content_hash(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        content_hash: str,
    ) -> Document | None:
        #Check if a document with the same content hash already exists for the user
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
        document.original_filename = original_filename
        document.mime_type = mime_type
        document.file_size = file_size
        document.storage_path = storage_path
        document.file_data = None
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
        await db.delete(document)

        await db.flush()

    async def get_by_id_without_user(
        self,
        db: AsyncSession,
        *,
        document_id: UUID,
    ) -> Document | None:
        statement = select(Document).where(
            Document.id == document_id,
        )

        res = await db.execute(
            statement,
        )
        result = res.scalar_one_or_none()
        return result

    async def get_legacy_file_data(
        self,
        db: AsyncSession,
        *,
        document_id: UUID,
    ) -> bytes | None:
        statement = select(Document.file_data).where(
            Document.id == document_id,
        )

        result = await db.execute(statement)

        res=result.scalar_one_or_none()
        return res

    async def get_next_legacy_document_file(
        self,
        db: AsyncSession,
    ) -> tuple[UUID, UUID, int, str | None, str, bytes] | None:
        statement = (
            select(
                Document.id,
                Document.user_id,
                Document.version,
                Document.original_filename,
                Document.name,
                Document.file_data,
            )
            .where(
                Document.storage_path.is_(None),
                Document.file_data.is_not(None),
            )
            .order_by(Document.created_at)
            .limit(1)
        )

        result = await db.execute(statement)
        row = result.one_or_none()
        if row is None:
            return None

        document_id, user_id, version, filename, name, file_data = row
        if file_data is None:
            return None

        return document_id, user_id, version, filename, name, file_data

    async def set_legacy_document_storage_path(
        self,
        db: AsyncSession,
        *,
        document_id: UUID,
        storage_path: str,
    ) -> None:
        document = await self.get_by_id_without_user(
            db,
            document_id=document_id,
        )
        if document is None:
            raise ValueError(f"Document {document_id} was not found.")

        if document.storage_path is None:
            document.storage_path = storage_path
            document.file_data = None
            await db.flush()

    async def get_ingestion_state(
        self,
        db: AsyncSession,
        *,
        document_id: UUID,
    ) -> tuple[int, DocumentStatus] | None:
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
