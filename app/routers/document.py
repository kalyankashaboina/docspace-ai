from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.repositories.document import DocumentRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    DocumentUpdate,
    DocumentUploadResponse,
)
from app.schemas.response import ApiResponse, ResponseStatus
from app.services.document import DocumentService

router = APIRouter(
    prefix="/documents",
    tags=["Document"],
)


def get_document_service(request: Request) -> DocumentService:
    document_repository = DocumentRepository()
    ingestion_job_repository = IngestionJobRepository()

    return DocumentService(
        repo=document_repository,
        ingestion_job_repo=ingestion_job_repository,
        vector_store=request.app.state.rag.vector_store,
    )


@router.post(
    "/",
    response_model=ApiResponse[DocumentUploadResponse],
)
async def upload_document(
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> ApiResponse[DocumentUploadResponse]:
    document = await service.create_document(
        db=db,
        current_user=current_user,
        file=file,
        name=name,
    )

    data = DocumentUploadResponse(
        document=DocumentResponse.model_validate(document),
    )

    return ApiResponse(
        message="Document uploaded successfully.",
        status=ResponseStatus.SUCCESS,
        data=data,
    )


@router.get(
    "/",
    response_model=ApiResponse[list[DocumentListResponse]],
)
async def get_documents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> ApiResponse[list[DocumentListResponse]]:
    documents = await service.get_documents(
        db=db,
        current_user=current_user,
    )

    data = [DocumentListResponse.model_validate(document) for document in documents]

    return ApiResponse(
        message="Documents fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=data,
    )


@router.get(
    "/{document_id}",
    response_model=ApiResponse[DocumentResponse],
)
async def get_document(
    document_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> ApiResponse[DocumentResponse]:
    document = await service.get_document(
        db=db,
        current_user=current_user,
        document_id=document_id,
    )

    return ApiResponse(
        message="Document fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=DocumentResponse.model_validate(document),
    )


@router.patch(
    "/{document_id}",
    response_model=ApiResponse[DocumentResponse],
)
async def update_document(
    document_id: UUID,
    payload: DocumentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> ApiResponse[DocumentResponse]:
    document = await service.update_document(
        db=db,
        current_user=current_user,
        document_id=document_id,
        name=payload.name,
    )

    return ApiResponse(
        message="Document updated successfully.",
        status=ResponseStatus.SUCCESS,
        data=DocumentResponse.model_validate(document),
    )


@router.put(
    "/{document_id}/file",
    response_model=ApiResponse[DocumentUploadResponse],
)
async def update_document_file(
    document_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> ApiResponse[DocumentUploadResponse]:
    document = await service.update_document_file(
        db=db,
        current_user=current_user,
        document_id=document_id,
        file=file,
    )

    data = DocumentUploadResponse(
        document=DocumentResponse.model_validate(document),
    )

    return ApiResponse(
        message="Document version updated successfully.",
        status=ResponseStatus.SUCCESS,
        data=data,
    )


@router.post(
    "/{document_id}/archive",
    response_model=ApiResponse[DocumentResponse],
)
async def archive_document(
    document_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> ApiResponse[DocumentResponse]:
    document = await service.archive_document(
        db=db,
        current_user=current_user,
        document_id=document_id,
    )

    return ApiResponse(
        message="Document archived successfully.",
        status=ResponseStatus.SUCCESS,
        data=DocumentResponse.model_validate(document),
    )


@router.delete(
    "/{document_id}",
    response_model=ApiResponse[bool],
)
async def delete_document(
    document_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: DocumentService = Depends(get_document_service),
) -> ApiResponse[bool]:
    deleted = await service.delete_document(
        db=db,
        current_user=current_user,
        document_id=document_id,
    )

    return ApiResponse(
        message="Document deleted successfully.",
        status=ResponseStatus.SUCCESS,
        data=deleted,
    )
