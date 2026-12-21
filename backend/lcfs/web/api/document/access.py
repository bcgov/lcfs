from typing import List, Optional

from fastapi import Depends, HTTPException, Request
from starlette import status

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.compliance.ComplianceReportStatus import (
    ComplianceReportStatusEnum,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    RECORD_KIND_LEGACY_AWARD,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import (
    CI_APPLICATION_ACCESS_ROLES,
    COMPLIANCE_REPORT_ACCESS_ROLES,
    INITIATIVE_AGREEMENT_ACCESS_ROLES,
    LEGACY_AWARD_READ_ACCESS_ROLES,
    LEGACY_AWARD_WRITE_ACCESS_ROLES,
    TRANSACTION_ACCESS_ROLES,
)
from lcfs.services.s3.client import DocumentService
from lcfs.web.api.admin_adjustment.validation import AdminAdjustmentValidation
from lcfs.web.api.charging_site.validation import ChargingSiteValidation
from lcfs.web.api.compliance_report.validation import ComplianceReportValidation
from lcfs.web.api.initiative_agreement.validation import (
    InitiativeAgreementValidation,
)
from lcfs.web.api.initiative_agreement.workflow import (
    CHANGE_ORDER_EDITOR_ROLES,
    EOC_SUBMISSION_ROLES,
    is_legacy_award_hidden_from_portal,
)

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
    """Return the document roles for this parent type and operation."""
    if parent_type == "compliance_report":
        return list(COMPLIANCE_REPORT_ACCESS_ROLES) + [RoleEnum.SIGNING_AUTHORITY]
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
        roles = list(CI_APPLICATION_ACCESS_ROLES)
        if not write:
            roles.append(RoleEnum.SIGNING_AUTHORITY)
        return roles
    if parent_type == "internal_comment":
        return (
            list(DOCUMENT_WRITE_ROLES if write else DOCUMENT_READ_ROLES)
            + COMMENT_DOCUMENT_ROLES
        )
    return list(DOCUMENT_WRITE_ROLES if write else DOCUMENT_READ_ROLES)


def validate_document_write_roles(request: Request, parent_type: str) -> None:
    if not any(
        role in request.user.role_names
        for role in document_roles(parent_type, write=True)
    ):
        raise HTTPException(
            status_code=403,
            detail="Insufficient document permissions for this parent type",
        )


async def ci_application_validator(
    request: Request,
    db=Depends(get_async_db_session, scope="function"),
):
    """Resolve CI validation inside request scope to avoid import cycles."""
    from lcfs.web.api.ci_application.repo import CIApplicationRepository
    from lcfs.web.api.ci_application.validation import CIApplicationValidation

    return CIApplicationValidation(request=request, repo=CIApplicationRepository(db=db))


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
    """Validate shared-document access with the rules of its parent surface."""
    if write and RoleEnum.READ_ONLY in request.user.role_names:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Read-only users cannot modify documents.",
        )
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
        # Accept both API spellings so the access guard cannot be bypassed.
        await aa_validate.validate_organization_access(parent_id)
        if write and RoleEnum.GOVERNMENT not in request.user.role_names:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Government Staff can change files on Administrative Adjustments.",
            )
    elif parent_type == "designatedAction":
        agreement_id = await document_service.get_designated_action_agreement_id(
            parent_id
        )
        await ia_validate.validate_organization_access(agreement_id)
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
