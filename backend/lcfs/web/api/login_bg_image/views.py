import structlog
from typing import List, Optional

from fastapi import APIRouter, Depends, Form, Request, UploadFile, status
from fastapi.params import File
from starlette.responses import StreamingResponse

from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.login_bg_image.schema import (
    LoginBgImagePublicSchema,
    LoginBgImageSchema,
    LoginBgImageUpdateSchema,
)
from lcfs.web.api.login_bg_image.services import LoginBgImageService
from lcfs.web.core.decorators import view_handler, public_view_handler

logger = structlog.get_logger(__name__)

router = APIRouter()


def _image_response(s3_response, image, cache_control: str) -> StreamingResponse:
    headers = {
        "Content-Disposition": f'inline; filename="{image.file_name}"',
        "content-length": str(s3_response["ContentLength"]),
        "Cache-Control": cache_control,
        "X-Content-Type-Options": "nosniff",
    }
    return StreamingResponse(
        content=s3_response["Body"],
        media_type=s3_response["ContentType"],
        headers=headers,
    )


@router.get(
    "/active",
    response_model=Optional[LoginBgImagePublicSchema],
    status_code=status.HTTP_200_OK,
)
@public_view_handler
async def get_active_image(
    request: Request,
    service: LoginBgImageService = Depends(),
):
    """Returns the currently active login background image metadata. No auth required."""
    return await service.get_active()


@router.get(
    "/{image_id}/stream",
    status_code=status.HTTP_200_OK,
)
@public_view_handler
async def stream_image(
    request: Request,
    image_id: int,
    service: LoginBgImageService = Depends(),
):
    """
    Streams the active image from S3. No auth required (used by login page).
    Any image that is not the active one returns 404.
    """
    s3_response, image = await service.stream_image(image_id)
    return _image_response(s3_response, image, "public, max-age=3600")


@router.get(
    "/{image_id}/preview",
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SYSTEM_ADMIN])
async def preview_image(
    request: Request,
    image_id: int,
    service: LoginBgImageService = Depends(),
):
    """Streams any image, active or not, for the admin gallery. System Admin only."""
    s3_response, image = await service.stream_image(image_id, include_inactive=True)
    return _image_response(s3_response, image, "private, no-store")


@router.get(
    "/",
    response_model=List[LoginBgImageSchema],
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SYSTEM_ADMIN])
async def get_all_images(
    request: Request,
    service: LoginBgImageService = Depends(),
) -> List[LoginBgImageSchema]:
    """List all login background images. System Admin only."""
    return await service.get_all()


@router.post(
    "/",
    response_model=LoginBgImageSchema,
    status_code=status.HTTP_201_CREATED,
)
@view_handler([RoleEnum.SYSTEM_ADMIN])
async def upload_image(
    request: Request,
    file: UploadFile = File(...),
    display_name: str = Form(...),
    caption: Optional[str] = Form(None),
    service: LoginBgImageService = Depends(),
) -> LoginBgImageSchema:
    """Upload a new login background image. System Admin only."""
    return await service.upload(file, display_name, caption)


@router.put(
    "/{image_id}",
    response_model=LoginBgImageSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SYSTEM_ADMIN])
async def update_image(
    request: Request,
    image_id: int,
    data: LoginBgImageUpdateSchema,
    service: LoginBgImageService = Depends(),
) -> LoginBgImageSchema:
    """Update image display name and caption. System Admin only."""
    return await service.update(image_id, data)


@router.put(
    "/{image_id}/activate",
    response_model=LoginBgImageSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SYSTEM_ADMIN])
async def activate_image(
    request: Request,
    image_id: int,
    service: LoginBgImageService = Depends(),
) -> LoginBgImageSchema:
    """Set an image as the active login background. System Admin only."""
    return await service.activate(image_id)


@router.delete(
    "/{image_id}",
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SYSTEM_ADMIN])
async def delete_image(
    request: Request,
    image_id: int,
    service: LoginBgImageService = Depends(),
):
    """Delete a login background image. System Admin only."""
    await service.delete(image_id)
    return {"message": "Image deleted successfully"}
