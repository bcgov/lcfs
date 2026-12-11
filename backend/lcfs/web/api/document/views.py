from fastapi import HTTPException
from lcfs.web.api.admin_adjustment.validation import AdminAdjustmentValidation
import structlog
from typing import List, Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Request, UploadFile
from fastapi.params import File
from starlette import status
from starlette.responses import StreamingResponse

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.services.s3.client import DocumentService
from lcfs.db.models.document.Document import DocumentScanStatusEnum
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    RECORD_KIND_LEGACY_AWARD,
)
from lcfs.db.models.user.role_domains import (
    CI_APPLICATION_ACCESS_ROLES,
    COMPLIANCE_REPORT_ACCESS_ROLES,
    INITIATIVE_AGREEMENT_ACCESS_ROLES,
    LEGACY_AWARD_READ_ACCESS_ROLES,
    LEGACY_AWARD_WRITE_ACCESS_ROLES,
    TRANSACTION_ACCESS_ROLES,
)
from lcfs.services.s3.schema import (
    DocumentRenameSchema,
    DocumentScanReviewSchema,
    FileResponseSchema,
)
from lcfs.web.api.compliance_report.validation import ComplianceReportValidation
from lcfs.web.api.document_folder.constants import FOLDER_ENABLED_PARENT_TYPES
from lcfs.web.api.initiative_agreement.validation import InitiativeAgreementValidation
from lcfs.web.api.initiative_agreement.workflow import (
    CHANGE_ORDER_EDITOR_ROLES,
    EOC_SUBMISSION_ROLES,
    is_legacy_award_hidden_from_portal,
)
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


# Lazy-resolved CI validation: see note inside ``ci_application_validator``.
async def ci_application_validator(
    request: Request,
    db=Depends(get_async_db_session, scope="function"),
):
    """
    Resolve a CIApplicationValidation instance on-demand.

    Eagerly importing CIApplicationValidation at module load reaches
    the ci_application repo, which transitively re-enters this module
    via ``Document -> compliance_report -> s3.client``. Doing the
    import inside the request scope breaks that cycle and keeps
    FastAPI's DI behaviour intact.
    """
    from lcfs.web.api.ci_application.repo import CIApplicationRepository
    from lcfs.web.api.ci_application.validation import CIApplicationValidation

    return CIApplicationValidation(request=request, repo=CIApplicationRepository(db=db))


router = APIRouter()
logger = structlog.get_logger(__name__)

DOCUMENT_READ_ROLES = [
    RoleEnum.SUPPLIER,
    RoleEnum.GOVERNMENT,
    RoleEnum.ANALYST,
    RoleEnum.COMPLIANCE_MANAGER,
    RoleEnum.DIRECTOR,
    RoleEnum.COMPLIANCE_REPORTING,
    RoleEnum.SIGNING_AUTHORITY,
    RoleEnum.CI_APPLICANT,
    RoleEnum.IA_PROPONENT,
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
]
DOCUMENT_WRITE_ROLES = [
    RoleEnum.SUPPLIER,
    RoleEnum.COMPLIANCE_REPORTING,
    RoleEnum.GOVERNMENT,
    RoleEnum.ANALYST,
    RoleEnum.CI_APPLICANT,
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
    RoleEnum.DIRECTOR,
]
COMMENT_DOCUMENT_ROLES = [RoleEnum.LCJFIP_APPLICANT, RoleEnum.LCJFIP_ADMINISTRATOR]
# What the routes admit before validate_parent_access narrows it by parent
# type (see document_roles).
READ_ROUTE_ROLES = (
    DOCUMENT_READ_ROLES
    + COMMENT_DOCUMENT_ROLES
    + [RoleEnum.IA_SIGNER, RoleEnum.TRANSFER]
)
WRITE_ROUTE_ROLES = (
    DOCUMENT_WRITE_ROLES
    + COMMENT_DOCUMENT_ROLES
    + list(EOC_SUBMISSION_ROLES)
    + [RoleEnum.SIGNING_AUTHORITY]
)


def document_roles(parent_type: str, write: bool) -> List[RoleEnum]:
    """The roles that may read, or change, files on *parent_type*.

    The BCeID evidence of completion submission (#5516) adds two grants,
    both held to initiative agreement parents: an IA proponent or signer
    may change files on a designated action (their evidence, see SEC-016's
    exception in validate_parent_access), and an IA signer may read the
    files of an agreement and its actions, as a proponent already may.
    """
    if parent_type == "compliance_report":
        roles = list(COMPLIANCE_REPORT_ACCESS_ROLES) + [RoleEnum.SIGNING_AUTHORITY]
        return roles
    if parent_type in {"initiativeAgreement", "designatedAction"}:
        if parent_type == "initiativeAgreement":
            roles = list(
                LEGACY_AWARD_WRITE_ACCESS_ROLES
                if write
                else LEGACY_AWARD_READ_ACCESS_ROLES
            )
            roles += list(INITIATIVE_AGREEMENT_ACCESS_ROLES)
            return roles
        roles = list(INITIATIVE_AGREEMENT_ACCESS_ROLES)
        if write:
            roles += list(EOC_SUBMISSION_ROLES)
        return roles
    if parent_type in {"adminAdjustment", "administrativeAdjustment"}:
        return list(TRANSACTION_ACCESS_ROLES)
    if parent_type in {"charging_site", "charging-site"}:
        return list(COMPLIANCE_REPORT_ACCESS_ROLES)
    if parent_type in {"ci_application", "fuel_production_facility"}:
        return list(CI_APPLICATION_ACCESS_ROLES)
    if parent_type == "internal_comment":
        return (
            list(DOCUMENT_WRITE_ROLES if write else DOCUMENT_READ_ROLES)
            + COMMENT_DOCUMENT_ROLES
        )
    return list(DOCUMENT_WRITE_ROLES if write else DOCUMENT_READ_ROLES)


def validate_document_write_roles(request: Request, parent_type: str) -> None:
    """The IA proponent and signer roles change designated action files
    only; every other write role keeps the parents it had."""
    if not any(
        role in request.user.role_names
        for role in document_roles(parent_type, write=True)
    ):
        raise HTTPException(
            status_code=403,
            detail="Insufficient document permissions for this parent type",
        )


async def _is_legacy_credit_award(
    parent_type: str, parent_id: int, ia_validate: InitiativeAgreementValidation
) -> bool:
    if parent_type != "initiativeAgreement":
        return False
    agreement = await ia_validate.repo.get_initiative_agreement_by_id(parent_id)
    return agreement is not None and agreement.record_kind == RECORD_KIND_LEGACY_AWARD


async def validate_parent_access(
    parent_type: str,
    parent_id: int,
    request: Request,
    document_service: DocumentService,
    cr_validate: ComplianceReportValidation,
    ia_validate: InitiativeAgreementValidation,
    aa_validate: AdminAdjustmentValidation,
    cs_validate: ChargingSiteValidation,
    ci_validate,
    write: bool = False,
    document_id: Optional[int] = None,
) -> None:
    """
    Assert the caller may reach *parent_id* of *parent_type*.

    Every document route funnels through this, so a parent type that is not
    handled fails closed rather than silently skipping validation. *write*
    applies each parent's module-specific mutation rules, including the
    report Draft window, record-kind-specific agreement roles, the initiative
    agreement package lock (#5554), CI application
    upload windows, and facility restrictions. A write's *document_id* names
    the file it acts on; without one it is an upload.
    """
    if write and RoleEnum.READ_ONLY in request.user.role_names:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Read-only users cannot modify documents.",
        )
    # The routes admit every role any parent type takes; this narrows the
    # caller to the ones this parent type takes.
    allowed_roles = document_roles(parent_type, write)
    if not any(role in request.user.role_names for role in allowed_roles):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for this document type.",
        )
    if parent_type == "compliance_report":
        compliance_report = await cr_validate.validate_organization_access(parent_id)
        await cr_validate.validate_compliance_report_access(compliance_report)
        if (
            write
            and any(
                role in request.user.role_names
                for role in (RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY)
            )
            and compliance_report.current_status.status
            != ComplianceReportStatusEnum.Draft
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Suppliers can only change files when the compliance report status is Draft.",
            )
    elif parent_type == "initiativeAgreement":
        agreement = await ia_validate.validate_organization_access(parent_id)
        if is_legacy_award_hidden_from_portal(agreement, request.user):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Initiative agreement not found.",
            )
        if agreement.record_kind == RECORD_KIND_LEGACY_AWARD:
            record_roles = (
                LEGACY_AWARD_WRITE_ACCESS_ROLES
                if write
                else LEGACY_AWARD_READ_ACCESS_ROLES
            )
        else:
            record_roles = (
                CHANGE_ORDER_EDITOR_ROLES
                if write
                else INITIATIVE_AGREEMENT_ACCESS_ROLES
            )
        if not any(role in request.user.role_names for role in record_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this document type.",
            )
        if write:
            await ia_validate.validate_package_document_write(
                parent_type, parent_id, document_id
            )
    elif parent_type in ("adminAdjustment", "administrativeAdjustment"):
        # The service layer and the delete route spell this
        # "administrativeAdjustment"; the frontend sends the same. Accept both
        # so the guard cannot be bypassed by choosing the other spelling.
        await aa_validate.validate_organization_access(parent_id)
        if write and RoleEnum.GOVERNMENT not in request.user.role_names:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Government Staff can change files on Administrative Adjustments.",
            )
    elif parent_type == "designatedAction":
        # An action's audience is its agreement's audience.
        agreement_id = await document_service.get_designated_action_agreement_id(
            parent_id
        )
        await ia_validate.validate_organization_access(agreement_id)
        # SEC-016 keeps designated action files government-only to change,
        # except the evidence of completion (#5516): an IA proponent or
        # signer of the agreement's organization (checked above) changes
        # their own files here. The package lock lets only their evidence
        # through (is_eoc_evidence_write), the EOC lock refuses it once the
        # submission is locked, and rename_file admits only the file's
        # creator.
        if (
            write
            and RoleEnum.GOVERNMENT not in request.user.role_names
            and not any(
                role in request.user.role_names for role in EOC_SUBMISSION_ROLES
            )
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Government Staff can change files on designated actions.",
            )
        if write:
            await ia_validate.validate_package_document_write(
                parent_type, parent_id, document_id
            )
            await ia_validate.service.validate_eoc_write(parent_id)
    elif parent_type == "charging_site":
        await cs_validate.validate_organization_access(parent_id)
    elif parent_type == "ci_application":
        if write:
            await ci_validate.validate_document_write_access(parent_id)
        else:
            await ci_validate.validate_access(parent_id)
    elif parent_type == "fuel_production_facility":
        await ci_validate.validate_facility_access(
            parent_id, write=write or request.method != "GET"
        )
    elif parent_type == "internal_comment":
        await document_service.verify_internal_comment_access(
            parent_id, request.user, write=write
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unsupported document parent type.",
        )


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
@view_handler(WRITE_ROUTE_ROLES)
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
    # Parents with folders delete through the bin (document_folder routes),
    # which soft-deletes first and lets only the file's owner destroy it.
    # This route destroys the S3 object outright on nothing more than
    # parent access, so it must not be reachable for those parents at all.
    # Legacy credit awards share the initiativeAgreement parent type but
    # have no bin: their files are managed on the transaction pages.
    if parent_type in FOLDER_ENABLED_PARENT_TYPES and not (
        await _is_legacy_credit_award(parent_type, parent_id, ia_validate)
    ):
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
