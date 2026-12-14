from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.repositories.artifact import ArtifactRepository
from app.repositories.conversation import ConversationRepository
from app.schemas.artifact import ArtifactListResponse, ArtifactResponse, ArtifactUpdate
from app.schemas.response import ApiResponse, ResponseStatus
from app.services.artifact import ArtifactService

router = APIRouter(prefix="/artifacts", tags=["Artifact"])


def get_artifact_service() -> ArtifactService:
    artifact_repo = ArtifactRepository()
    conversation_repo = ConversationRepository()
    service = ArtifactService(artifact_repo, conversation_repo)
    return service


@router.post("/", response_model=ApiResponse[ArtifactResponse])
async def create_artifact(
    file: UploadFile = File(...),
    conversation_id: UUID | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ArtifactService = Depends(get_artifact_service),
) -> ApiResponse[ArtifactResponse]:
    artifact = await service.create(
        db,
        user_id=current_user.id,
        file=file,
        conversation_id=conversation_id,
    )
    data = ArtifactResponse.model_validate(artifact)

    return ApiResponse(
        message="Artifact uploaded successfully.",
        status=ResponseStatus.SUCCESS,
        data=data,
    )


@router.get("/", response_model=ApiResponse[list[ArtifactListResponse]])
async def get_artifacts(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ArtifactService = Depends(get_artifact_service),
) -> ApiResponse[list[ArtifactListResponse]]:
    artifacts = await service.get_all(db, user_id=current_user.id)
    data = [ArtifactListResponse.model_validate(item) for item in artifacts]

    return ApiResponse(
        message="Artifacts fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=data,
    )


@router.get("/{artifact_id}", response_model=ApiResponse[ArtifactResponse])
async def get_artifact(
    artifact_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ArtifactService = Depends(get_artifact_service),
) -> ApiResponse[ArtifactResponse]:
    artifact = await service.get(db, user_id=current_user.id, artifact_id=artifact_id)
    data = ArtifactResponse.model_validate(artifact)

    return ApiResponse(
        message="Artifact fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=data,
    )


@router.patch("/{artifact_id}", response_model=ApiResponse[ArtifactResponse])
async def rename_artifact(
    artifact_id: UUID,
    payload: ArtifactUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ArtifactService = Depends(get_artifact_service),
) -> ApiResponse[ArtifactResponse]:
    artifact = await service.rename(
        db,
        user_id=current_user.id,
        artifact_id=artifact_id,
        title=payload.title,
    )
    data = ArtifactResponse.model_validate(artifact)

    return ApiResponse(
        message="Artifact renamed successfully.",
        status=ResponseStatus.SUCCESS,
        data=data,
    )


@router.get("/{artifact_id}/download")
async def download_artifact(
    artifact_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ArtifactService = Depends(get_artifact_service),
) -> FileResponse:
    artifact, path = await service.get_download(
        db,
        user_id=current_user.id,
        artifact_id=artifact_id,
    )
    return FileResponse(
        path,
        filename=artifact.filename,
        media_type=artifact.mime_type,
    )


@router.delete("/{artifact_id}", response_model=ApiResponse[bool])
async def delete_artifact(
    artifact_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ArtifactService = Depends(get_artifact_service),
) -> ApiResponse[bool]:
    deleted = await service.delete(db, user_id=current_user.id, artifact_id=artifact_id)

    return ApiResponse(
        message="Artifact deleted successfully.",
        status=ResponseStatus.SUCCESS,
        data=deleted,
    )
