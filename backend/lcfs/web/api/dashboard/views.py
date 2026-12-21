import structlog
from lcfs.db.models.user.Role import RoleEnum
from fastapi import APIRouter, Depends, Request
from lcfs.web.core.decorators import view_handler
from lcfs.web.api.dashboard.services import DashboardServices
from lcfs.web.api.dashboard.schema import (
    DirectorReviewCountsSchema,
    TransactionCountsSchema,
    OrganizarionTransactionCountsSchema,
    OrgComplianceReportCountsSchema,
    ComplianceReportCountsSchema,
    FuelCodeCountsSchema,
    OrgFuelCodeCountsSchema,
    CIApplicationCountsSchema,
    InitiativeAgreementCountsSchema,
    OrgInitiativeAgreementCountsSchema,
)
from lcfs.db.models.user.Role import RoleEnum

router = APIRouter()
logger = structlog.get_logger(__name__)


@router.get("/director-review-counts", response_model=DirectorReviewCountsSchema)
@view_handler([RoleEnum.DIRECTOR])
async def get_director_review_counts(
    request: Request,
    service: DashboardServices = Depends(),
):
    """Endpoint to retrieve counts for director review items"""
    return await service.get_director_review_counts()


@router.get("/transaction-counts", response_model=TransactionCountsSchema)
@view_handler([RoleEnum.ANALYST, RoleEnum.COMPLIANCE_MANAGER])
async def get_transaction_counts(
    request: Request,
    service: DashboardServices = Depends(),
):
    """Endpoint to retrieve counts for transaction items"""
    return await service.get_transaction_counts()


@router.get(
    "/org-transaction-counts", response_model=OrganizarionTransactionCountsSchema
)
@view_handler([RoleEnum.TRANSFER])
async def get_org_transaction_counts(
    request: Request,
    service: DashboardServices = Depends(),
):
    """Endpoint to retrieve counts for organizarion transaction items"""
    organization_id = request.user.organization.organization_id
    return await service.get_org_transaction_counts(organization_id)


@router.get(
    "/org-compliance-report-counts", response_model=OrgComplianceReportCountsSchema
)
@view_handler([RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY])
async def get_org_compliance_report_counts(
    request: Request,
    service: DashboardServices = Depends(),
):
    """Endpoint to retrieve counts for organization compliance report items"""
    organization_id = request.user.organization.organization_id
    return await service.get_org_compliance_report_counts(organization_id)


@router.get("/compliance-report-counts", response_model=ComplianceReportCountsSchema)
@view_handler([RoleEnum.ANALYST, RoleEnum.COMPLIANCE_MANAGER])
async def get_compliance_report_counts(
    request: Request,
    service: DashboardServices = Depends(),
):
    """Endpoint to retrieve count of compliance reports pending review"""
    is_analyst = RoleEnum.ANALYST in request.user.role_names
    return await service.get_compliance_report_counts(is_analyst)


@router.get("/fuel-code-counts", response_model=FuelCodeCountsSchema)
@view_handler([RoleEnum.ANALYST])
async def get_fuel_code_counts(
    request: Request,
    service: DashboardServices = Depends(),
):
    """Endpoint to retrieve count of compliance reports pending review"""

    return await service.get_fuel_code_counts()


@router.get("/org-fuel-code-counts", response_model=OrgFuelCodeCountsSchema)
@view_handler([RoleEnum.CI_APPLICANT, RoleEnum.SIGNING_AUTHORITY])
async def get_org_fuel_code_counts(
    request: Request,
    service: DashboardServices = Depends(),
):
    """Endpoint to retrieve count of in-progress (draft) fuel codes for the
    caller's organization (CI applications not yet approved)."""
    organization_id = request.user.organization.organization_id
    return await service.get_org_fuel_code_counts(organization_id)


@router.get(
    "/initiative-agreement-counts", response_model=InitiativeAgreementCountsSchema
)
@view_handler([RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER, RoleEnum.DIRECTOR])
async def get_initiative_agreement_counts(
    request: Request,
    service: DashboardServices = Depends(),
):
    return await service.get_initiative_agreement_counts()


@router.get(
    "/org-initiative-agreement-counts",
    response_model=OrgInitiativeAgreementCountsSchema,
)
@view_handler([RoleEnum.IA_PROPONENT])
async def get_org_initiative_agreement_counts(
    request: Request,
    service: DashboardServices = Depends(),
):
    """BCeID dashboard card: the caller's organization's agreements by
    lifecycle status (#4893)."""
    organization_id = request.user.organization.organization_id
    return await service.get_org_initiative_agreement_counts(organization_id)


@router.get("/ci-application-counts", response_model=CIApplicationCountsSchema)
@view_handler([RoleEnum.ANALYST])
async def get_ci_application_counts(
    request: Request,
    service: DashboardServices = Depends(),
):
    return await service.get_ci_application_counts()
