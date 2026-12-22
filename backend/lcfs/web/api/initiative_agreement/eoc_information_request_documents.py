"""File routes for answering an EOC information request (#5545).

Kept out of views.py: the S3 DocumentService imports the initiative agreement
package, so importing it from that package's views is a cycle. The API router
registers this module after both are loaded.
"""

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from starlette.responses import StreamingResponse

from lcfs.db.models.user.Role import RoleEnum
from lcfs.services.s3.client import DocumentService
from lcfs.services.s3.schema import FileResponseSchema
from lcfs.web.api.document.views import BLOCKED_SCAN_STATUSES, _content_disposition
from lcfs.web.api.initiative_agreement.eoc_information_request import (
    EocInformationRequestService,
)
from lcfs.web.api.initiative_agreement.views import IA_MODULE_ROLES
from lcfs.web.core.decorators import view_handler

router = APIRouter()

EOC_EDITOR_ROLES = [RoleEnum.IA_PROPONENT, RoleEnum.IA_SIGNER]


@router.post(
    "/designated-actions/{designated_action_id}/eoc/information-requests/{request_id}/documents",
    response_model=FileResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
@view_handler(EOC_EDITOR_ROLES)
async def upload_eoc_information_document(
    request: Request,
    designated_action_id: int,
    request_id: int,
    file: UploadFile = File(...),
    service: EocInformationRequestService = Depends(),
    document_service: DocumentService = Depends(),
):
    """Add a file to an open request; it also joins the DA's document tree."""
    document = await service.upload_document(
        designated_action_id, request_id, file, document_service
    )
    return FileResponseSchema.model_validate(document).for_viewer(request.user)


@router.delete(
    "/designated-actions/{designated_action_id}/eoc/information-requests/{request_id}/documents/{document_id}",
)
@view_handler(EOC_EDITOR_ROLES)
async def delete_eoc_information_document(
    request: Request,
    designated_action_id: int,
    request_id: int,
    document_id: int,
    service: EocInformationRequestService = Depends(),
    document_service: DocumentService = Depends(),
):
    """Remove a file the caller added to an open request."""
    await service.delete_document(
        designated_action_id, request_id, document_id, document_service
    )
    return {"message": "File removed"}


@router.get(
    "/designated-actions/{designated_action_id}/eoc/information-requests/{request_id}/documents/{document_id}",
)
@view_handler(IA_MODULE_ROLES)
async def download_eoc_information_document(
    request: Request,
    designated_action_id: int,
    request_id: int,
    document_id: int,
    service: EocInformationRequestService = Depends(),
    document_service: DocumentService = Depends(),
):
    """Download a file a request lists, including a submitted request's
    file that was binned later (see get_request_document)."""
    document, listed = await service.get_request_document(
        designated_action_id, request_id, document_id
    )
    # Macro-enabled workbooks stay locked until an administrator approves
    # them, as on the DA's own document route.
    if document.scan_status in BLOCKED_SCAN_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=BLOCKED_SCAN_STATUSES[document.scan_status],
        )
    file, _ = await document_service.get_object(document.document_id)
    file_name = listed.get("display_name") or listed.get("file_name")
    return StreamingResponse(
        content=file["Body"],
        media_type=listed.get("mime_type") or document.mime_type,
        headers={
            "Content-Disposition": _content_disposition(file_name),
            "content-length": str(file["ContentLength"]),
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        },
    )
