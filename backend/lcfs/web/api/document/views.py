import structlog
from typing import List, Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile
from fastapi.params import File
from starlette import status
from starlette.responses import StreamingResponse

from lcfs.db.models.user.Role import RoleEnum
from lcfs.services.s3.client import DocumentService
from lcfs.db.models.document.Document import DocumentScanStatusEnum
from lcfs.services.s3.schema import (
    DocumentRenameSchema,
    DocumentScanReviewSchema,
    FileResponseSchema,
)
from lcfs.web.api.admin_adjustment.validation import AdminAdjustmentValidation
from lcfs.web.api.compliance_report.validation import ComplianceReportValidation
from lcfs.web.api.document_folder.constants import DOCUMENT_BIN_PARENT_TYPES
from lcfs.web.api.document.access import (
    COMMENT_DOCUMENT_ROLES,
    DOCUMENT_WRITE_ROLES,
    READ_ROUTE_ROLES,
    WRITE_ROUTE_ROLES,
    ci_application_validator,
    validate_document_write_roles,
    validate_parent_access,
)
from lcfs.web.api.initiative_agreement.validation import InitiativeAgreementValidation
from lcfs.web.api.charging_site.validation import ChargingSiteValidation
from lcfs.web.core.decorators import view_handler

BLOCKED_SCAN_STATUSES = {
    DocumentScanStatusEnum.pending_approval: (
        "This file contains macros and is waiting for an administrator to "
        "approve it."
    ),
    DocumentScanStatusEnum.rejected: (
        "This file contains macros and was rejected by an administrator."
    ),
}


def _content_disposition(filename: str) -> str:
    ascii_fallback = filename.encode("ascii", "ignore").decode("ascii") or "download"
    encoded = quote(filename, safe="")
    return f"attachment; filename=\"{ascii_fallback}\"; filename*=UTF-8''{encoded}"


router = APIRouter()
logger = structlog.get_logger(__name__)


@router.get(
    "/{parent_type}/{parent_id}",
    response_model=List[FileResponseSchema],
    status_code=status.HTTP_200_OK,
)
@view_handler(READ_ROUTE_ROLES)
async def get_all_documents(
    request: Request,
    parent_id: int,
    parent_type: str,
    document_service: DocumentService = Depends(),
    cr_validate: ComplianceReportValidation = Depends(),
    ia_validate: InitiativeAgreementValidation = Depends(),
    aa_validate: AdminAdjustmentValidation = Depends(),
    cs_validate: ChargingSiteValidation = Depends(),
    ci_validate=Depends(ci_application_validator),
) -> List[FileResponseSchema]:
    # Previously only internal_comment was validated, so any authenticated
    # user could enumerate file names, sizes and uploader usernames for any
    # compliance report, agreement or charging site by iterating parent_id.
    await validate_parent_access(
        parent_type,
        parent_id,
        request,
        document_service,
        cr_validate,
        ia_validate,
        aa_validate,
        cs_validate,
        ci_validate,
    )

    documents = await document_service.get_by_id_and_type(parent_id, parent_type)

    file_responses = [
        FileResponseSchema.model_validate(document) for document in documents
    ]

    # The IA detail page shows which organization supplied each file, so
    # resolve uploader usernames to their organization's code in one query.
    usernames = {f.create_user for f in file_responses if f.create_user}
    codes = await document_service.get_uploading_organization_codes(usernames)
    return [
        f.model_copy(
            update={"uploading_organization_code": codes.get(f.create_user)}
        ).for_viewer(request.user)
        for f in file_responses
    ]


@router.post(
    "/{parent_type}/{parent_id}",
    response_model=FileResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
@view_handler(WRITE_ROUTE_ROLES)
async def upload_file(
    request: Request,
    parent_id: int,
    parent_type: str,
    file: UploadFile = File(...),
    document_category: Optional[str] = Query(
        None,
        description=(
            "Optional Step 3 categorisation for ci_application uploads: "
            "'technical_report', 'ghgenius_model', or 'supporting'."
        ),
    ),
    replace_document_id: Optional[int] = Query(
        None,
        description=(
            "Existing facility document to replace after the new upload succeeds."
        ),
    ),
    document_service: DocumentService = Depends(),
    cr_validate: ComplianceReportValidation = Depends(),
    ia_validate: InitiativeAgreementValidation = Depends(),
    aa_validate: AdminAdjustmentValidation = Depends(),
    cs_validate: ChargingSiteValidation = Depends(),
    ci_validate=Depends(ci_application_validator),
) -> FileResponseSchema:
    validate_document_write_roles(request, parent_type)
    await validate_parent_access(
        parent_type,
        parent_id,
        request,
        document_service,
        cr_validate,
        ia_validate,
        aa_validate,
        cs_validate,
        ci_validate,
        write=True,
    )

    document = await document_service.upload_file(
        file,
        parent_id,
        parent_type,
        request.user,
        document_category=document_category,
        replace_document_id=replace_document_id,
    )
    return FileResponseSchema.model_validate(document).for_viewer(request.user)


@router.get(
    "/{parent_type}/{parent_id}/{document_id}",
    status_code=status.HTTP_200_OK,
)
@view_handler(READ_ROUTE_ROLES)
async def stream_document(
    request: Request,
    parent_id: int,
    parent_type: str,
    document_id: int,
    document_service: DocumentService = Depends(),
    cr_validate: ComplianceReportValidation = Depends(),
    ia_validate: InitiativeAgreementValidation = Depends(),
    aa_validate: AdminAdjustmentValidation = Depends(),
    cs_validate: ChargingSiteValidation = Depends(),
    ci_validate=Depends(ci_application_validator),
):
    await validate_parent_access(
        parent_type,
        parent_id,
        request,
        document_service,
        cr_validate,
        ia_validate,
        aa_validate,
        cs_validate,
        ci_validate,
    )

    # Scoped to the parent: validating access to parent_id is meaningless if
    # the caller can then name any document id in the system.
    file, document = await document_service.get_object_for_parent(
        document_id, parent_id, parent_type
    )

    # Macro-enabled workbooks stay locked until an administrator approves them.
    # 409, not 403: view_handler replaces every 403's message.
    if document.scan_status in BLOCKED_SCAN_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=BLOCKED_SCAN_STATUSES[document.scan_status],
        )

    download_name = document.display_name or document.file_name
    headers = {
        "Content-Disposition": _content_disposition(download_name),
        "content-length": str(file["ContentLength"]),
        # Older uploads carry the type the browser claimed, so never let a
        # browser sniff or run the content
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "sandbox",
    }

    return StreamingResponse(
        content=file["Body"], media_type=file["ContentType"], headers=headers
    )


@router.put(
    "/{parent_type}/{parent_id}/{document_id}",
    response_model=FileResponseSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler(WRITE_ROUTE_ROLES)
async def rename_file(
    request: Request,
    parent_type: str,
    parent_id: int,
    document_id: int,
    data: DocumentRenameSchema,
    document_service: DocumentService = Depends(),
    cr_validate: ComplianceReportValidation = Depends(),
    ia_validate: InitiativeAgreementValidation = Depends(),
    aa_validate: AdminAdjustmentValidation = Depends(),
    cs_validate: ChargingSiteValidation = Depends(),
    ci_validate=Depends(ci_application_validator),
) -> FileResponseSchema:
    # The one dispatch, rather than a fourth copy of it: the inline
    # copies here had already drifted, and neither knew about
    # designatedAction.
    validate_document_write_roles(request, parent_type)
    await validate_parent_access(
        parent_type,
        parent_id,
        request,
        document_service,
        cr_validate,
        ia_validate,
        aa_validate,
        cs_validate,
        ci_validate,
        write=True,
        document_id=document_id,
    )

    if (
        parent_type == "designatedAction"
        and RoleEnum.GOVERNMENT not in request.user.role_names
        and any(
            role in request.user.role_names
            for role in (RoleEnum.IA_PROPONENT, RoleEnum.IA_SIGNER)
        )
    ):
        document = await document_service._get_document_for_parent(
            document_id, parent_id, parent_type
        )
        if document.create_user != request.user.keycloak_username:
            raise HTTPException(
                status_code=403, detail="Only the creator may rename this evidence item"
            )

    document = await document_service.rename_file(
        document_id, parent_id, parent_type, data.display_name
    )
    return FileResponseSchema.model_validate(document).for_viewer(request.user)


@router.put(
    "/{parent_type}/{parent_id}/{document_id}/scan-review",
    response_model=FileResponseSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.ADMINISTRATOR])
async def review_document_scan(
    request: Request,
    parent_type: str,
    parent_id: int,
    document_id: int,
    data: DocumentScanReviewSchema,
    document_service: DocumentService = Depends(),
    cr_validate: ComplianceReportValidation = Depends(),
    ia_validate: InitiativeAgreementValidation = Depends(),
    aa_validate: AdminAdjustmentValidation = Depends(),
    cs_validate: ChargingSiteValidation = Depends(),
    ci_validate=Depends(ci_application_validator),
) -> FileResponseSchema:
    """An IDIR Administrator approves or rejects a macro-enabled workbook."""
    if parent_type == "fuel_production_facility":
        # A review changes the file's scan status, not the facility's
        # documents, so it needs read access rather than the supplier-only
        # write rule validate_parent_access applies to every non-GET request.
        await ci_validate.validate_facility_access(parent_id)
    else:
        await validate_parent_access(
            parent_type,
            parent_id,
            request,
            document_service,
            cr_validate,
            ia_validate,
            aa_validate,
            cs_validate,
            ci_validate,
        )

    document = await document_service.review_scan(
        document_id,
        parent_id,
        parent_type,
        approve=data.decision == "approve",
        user=request.user,
    )
    return FileResponseSchema.model_validate(document).for_viewer(request.user)


@router.delete(
    "/{parent_type}/{parent_id}/{document_id}",
)
@view_handler(DOCUMENT_WRITE_ROLES + COMMENT_DOCUMENT_ROLES)
async def delete_file(
    request: Request,
    parent_type: str,
    parent_id: int,
    document_id: int,
    document_service: DocumentService = Depends(),
    cr_validate: ComplianceReportValidation = Depends(),
    ia_validate: InitiativeAgreementValidation = Depends(),
    aa_validate: AdminAdjustmentValidation = Depends(),
    cs_validate: ChargingSiteValidation = Depends(),
    ci_validate=Depends(ci_application_validator),
):
    # Bin-enabled parents delete through document_folder routes, which
    # soft-delete first and let only the file's owner destroy it. This route
    # destroys the S3 object outright on parent access alone.
    if parent_type in DOCUMENT_BIN_PARENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Documents for '{parent_type}' must be deleted through the "
                "document bin."
            ),
        )

    validate_document_write_roles(request, parent_type)

    # The one dispatch, rather than a fourth copy of it: the inline
    # copies here had already drifted, and neither knew about
    # designatedAction.
    await validate_parent_access(
        parent_type,
        parent_id,
        request,
        document_service,
        cr_validate,
        ia_validate,
        aa_validate,
        cs_validate,
        ci_validate,
        write=True,
        document_id=document_id,
    )

    await document_service.delete_file(document_id, parent_id, parent_type)
    return {"message": "File and metadata deleted successfully"}
