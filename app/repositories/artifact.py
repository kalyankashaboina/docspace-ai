from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.artifact import Artifact


class ArtifactRepository:
    async def create(
        self,
        db: AsyncSession,
        *,
        artifact_id: UUID,
        user_id: UUID,
        conversation_id: UUID | None,
        filename: str,
        mime_type: str,
        file_size: int,
        storage_key: str,
    ) -> Artifact:
        artifact = Artifact(
            id=artifact_id,
            user_id=user_id,
            conversation_id=conversation_id,
            filename=filename,
            mime_type=mime_type,
            file_size=file_size,
            storage_key=storage_key,
        )
        db.add(artifact)
        await db.flush()
        return artifact

    async def get_by_id(
        self,
        db: AsyncSession,
        *,
        artifact_id: UUID,
        user_id: UUID,
    ) -> Artifact | None:
        result = await db.execute(
            select(Artifact).where(
                Artifact.id == artifact_id,
                Artifact.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_all(
        self,
        db: AsyncSession,
        *,
        user_id: UUID,
    ) -> list[Artifact]:
        result = await db.execute(
            select(Artifact)
            .where(Artifact.user_id == user_id)
            .order_by(Artifact.created_at.desc())
        )
        return list(result.scalars().all())

    async def update_filename(
        self,
        db: AsyncSession,
        *,
        artifact: Artifact,
        filename: str,
    ) -> Artifact:
        artifact.filename = filename
        await db.commit()
        await db.refresh(artifact)
        return artifact

    async def delete(
        self,
        db: AsyncSession,
        *,
        artifact: Artifact,
    ) -> None:
        await db.delete(artifact)
        await db.commit()
