from fastapi import APIRouter, Depends

from app.dependencies.auth import get_current_user
from app.exceptions.chat_app_exceptions import TemplateNotFound
from app.models.user import User
from app.schemas.response import ApiResponse, ResponseStatus
from app.schemas.template import DocumentTemplateResponse
from app.services.template import TemplateService

router = APIRouter(prefix="/templates", tags=["Template"])


def get_template_service() -> TemplateService:
    return TemplateService()


@router.get("/", response_model=ApiResponse[list[DocumentTemplateResponse]])
async def get_templates(
    _current_user: User = Depends(get_current_user),
    service: TemplateService = Depends(get_template_service),
) -> ApiResponse[list[DocumentTemplateResponse]]:
    return ApiResponse(
        message="Templates fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=service.get_templates(),
    )


@router.get("/{template_id}", response_model=ApiResponse[DocumentTemplateResponse])
async def get_template(
    template_id: str,
    _current_user: User = Depends(get_current_user),
    service: TemplateService = Depends(get_template_service),
) -> ApiResponse[DocumentTemplateResponse]:
    template = service.get_template(template_id)
    if template is None:
        raise TemplateNotFound()
    return ApiResponse(
        message="Template fetched successfully.",
        status=ResponseStatus.SUCCESS,
        data=template,
    )
