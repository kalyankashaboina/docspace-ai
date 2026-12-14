import logging
from pathlib import PurePosixPath
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.chat_app_exceptions import (
    ArtifactEmpty,
    ArtifactNotFound,
    ArtifactTooLarge,
    ArtifactUnsupported,
    ConversationNotFound,
)
from app.models.artifact import Artifact
from app.repositories.artifact import ArtifactRepository
from app.repositories.conversation import ConversationRepository
from app.storage.artifact_files import (
    delete_artifact_file,
    resolve_artifact_file_path,
    store_artifact_file,
)

logger = logging.getLogger(__name__)

MAX_ARTIFACT_SIZE = 20 * 1024 * 1024
ARTIFACT_MIME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": (
        "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    ),
}


class ArtifactService:
    def __init__(
        self,
        artifact_repo: ArtifactRepository,
        conversation_repo: ConversationRepository,
    ) -> None:
        self.artifact_repo = artifact_repo
        self.conversation_repo = conversation_repo

    async def create(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        file: UploadFile,
        conversation_id: UUID | None,
    ) -> Artifact:
        filename = PurePosixPath((file.filename or "").replace("\\", "/")).name
        suffix = PurePosixPath(filename).suffix.lower()
        if not filename or suffix not in ARTIFACT_MIME_TYPES:
            raise ArtifactUnsupported()

        file_data = await file.read(MAX_ARTIFACT_SIZE + 1)
        if not file_data:
            raise ArtifactEmpty()
        if len(file_data) > MAX_ARTIFACT_SIZE:
            raise ArtifactTooLarge()

        if conversation_id is not None:
            conversation = await self.conversation_repo.conversation_by_id(
                db=db,
                conversation_id=conversation_id,
                user_id=user_id,
            )
            if conversation is None:
                raise ConversationNotFound()

        artifact_id = uuid4()
        storage_key, filename = store_artifact_file(
            file_data,
            user_id=user_id,
            artifact_id=artifact_id,
            filename=filename,
        )

        try:
            artifact = await self.artifact_repo.create(
                db,
                artifact_id=artifact_id,
                user_id=user_id,
                conversation_id=conversation_id,
                filename=filename,
                mime_type=ARTIFACT_MIME_TYPES[suffix],
                file_size=len(file_data),
                storage_key=storage_key,
            )
            await db.commit()
            await db.refresh(artifact)
            return artifact
        except Exception:
            await db.rollback()
            delete_artifact_file(storage_key)
            raise

    async def get_all(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
    ) -> list[Artifact]:
        return await self.artifact_repo.get_all(db, user_id=user_id)

    async def get(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        artifact_id: UUID,
    ) -> Artifact:
        artifact = await self.artifact_repo.get_by_id(
            db,
            artifact_id=artifact_id,
            user_id=user_id,
        )
        if artifact is None:
            raise ArtifactNotFound()
        return artifact

    async def rename(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        artifact_id: UUID,
        title: str,
    ) -> Artifact:
        artifact = await self.get(db, user_id=user_id, artifact_id=artifact_id)
        suffix = PurePosixPath(artifact.filename).suffix
        filename = f"{title}{suffix}"
        return await self.artifact_repo.update_filename(
            db,
            artifact=artifact,
            filename=filename,
        )

    async def delete(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        artifact_id: UUID,
    ) -> bool:
        artifact = await self.get(db, user_id=user_id, artifact_id=artifact_id)
        storage_key = artifact.storage_key
        await self.artifact_repo.delete(db, artifact=artifact)
        try:
            delete_artifact_file(storage_key)
        except Exception:
            logger.exception(
                "Artifact file cleanup failed for artifact %s",
                artifact_id,
            )
        return True

    async def get_download(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
        artifact_id: UUID,
    ) -> tuple[Artifact, str]:
        artifact = await self.get(db, user_id=user_id, artifact_id=artifact_id)
        path = resolve_artifact_file_path(artifact.storage_key)
        if not path.is_file():
            raise ArtifactNotFound("Artifact file not found.")
        return artifact, str(path)
