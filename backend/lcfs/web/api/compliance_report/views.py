import structlog
from fastapi import APIRouter, Body, status, Request, Depends, HTTPException
from starlette.responses import Response, StreamingResponse
from typing import List, Literal, Union

from lcfs.db.dependencies import extended_statement_timeout
from lcfs.db.models.user.Role import RoleEnum
from lcfs.services.s3.client import DocumentService
from lcfs.web.api.base import PaginationRequestSchema
from lcfs.web.api.common.schema import CompliancePeriodBaseSchema
from lcfs.web.api.compliance_report.export import ComplianceReportExporter
from lcfs.web.api.compliance_report.schema import (
    ComplianceReportBaseSchema,
    ComplianceReportListSchema,
    ComplianceReportScheduleOverviewSchema,
    ComplianceReportStatusSchema,
    ComplianceReportSummarySchema,
    ComplianceReportPenaltyStatusSchema,
    ComplianceReportYearNavigationSchema,
    ComplianceReportReviewSummarySchema,
    ChainedComplianceReportSchema,
    ComplianceReportUpdateSchema,
    ComplianceReportSummaryUpdateSchema,
    ComplianceReportPenaltyStatusUpdateSchema,
    AssignAnalystSchema,
    AssignedAnalystSchema,
    MissingReportOrganizationsSchema,
)
from lcfs.services.document_generation import DocumentRenderTimeoutError
from lcfs.web.api.compliance_report.services import ComplianceReportServices
from lcfs.web.api.compliance_report.summary_pdf import (
    ComplianceReportSummaryPdfService,
)
from lcfs.web.api.compliance_report.summary_service import (
    ComplianceReportSummaryService,
)
from lcfs.web.api.compliance_report.review_service import ComplianceReportReviewService
from lcfs.web.api.compliance_report.update_service import ComplianceReportUpdateService
from lcfs.web.api.compliance_report.validation import ComplianceReportValidation
from lcfs.web.api.role.schema import user_has_roles
from lcfs.web.core.decorators import view_handler

from lcfs.web.api.compliance_report.dtos import (
    ChangelogFuelSuppliesDTO,
    ChangelogAllocationAgreementsDTO,
    ChangelogFuelExportsDTO,
    ChangelogNotionalTransfersDTO,
    ChangelogOtherUsesDTO,
)

router = APIRouter()
logger = structlog.get_logger(__name__)


@router.get(
    "/compliance-periods",
    response_model=List[CompliancePeriodBaseSchema],
    status_code=status.HTTP_200_OK,
)
@view_handler(["*"])
async def get_compliance_periods(
    request: Request,
    overdue_for_missing_reports: bool = False,
    service: ComplianceReportServices = Depends(),
) -> list[CompliancePeriodBaseSchema]:
    """
    Get a list of compliance periods
    """
    if overdue_for_missing_reports:
        if not user_has_roles(request.user, [RoleEnum.GOVERNMENT]):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return (await service.get_organizations_missing_report()).periods
    return await service.get_all_compliance_periods()


@router.post(
    "/list",
    response_model=ComplianceReportListSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.GOVERNMENT])
async def get_compliance_reports(
    request: Request,
    pagination: PaginationRequestSchema = Body(..., embed=False),
    service: ComplianceReportServices = Depends(),
) -> ComplianceReportListSchema:
    return await service.get_compliance_reports_paginated(pagination, request.user)


@router.get(
    "/organizations-missing-reports",
    response_model=MissingReportOrganizationsSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.GOVERNMENT])
async def get_organizations_missing_reports(
    request: Request,
    service: ComplianceReportServices = Depends(),
) -> MissingReportOrganizationsSchema:
    return await service.get_organizations_missing_report()


@router.post(
    "/organizations-missing-reports",
    response_model=MissingReportOrganizationsSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.GOVERNMENT])
async def list_organizations_missing_reports(
    request: Request,
    pagination: PaginationRequestSchema = Body(...),
    selected_period_id: int | None = None,
    organization_name: str | None = None,
    organization_id: int | None = None,
    service: ComplianceReportServices = Depends(),
) -> MissingReportOrganizationsSchema:
    if selected_period_id is None and organization_id is None:
        raise HTTPException(
            status_code=422, detail="A compliance period or organization is required"
        )
    return await service.get_organizations_missing_report(
        selected_period_id, pagination, organization_name, organization_id
    )


@router.get(
    "/statuses",
    response_model=List[ComplianceReportStatusSchema],
    status_code=status.HTTP_200_OK,
)
@view_handler(["*"])
async def get_compliance_report_statuses(
    request: Request,
    service: ComplianceReportServices = Depends(),
) -> List[ComplianceReportStatusSchema]:
    """
    Retrieve the comprehensive compliance report summary for a specific report by ID.
    """
    return await service.get_compliance_report_statuses(request.user)


@router.get(
    "/analysts",
    response_model=List[AssignedAnalystSchema],
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [
        RoleEnum.GOVERNMENT,
        RoleEnum.ANALYST,
        RoleEnum.COMPLIANCE_MANAGER,
        RoleEnum.DIRECTOR,
    ]
)
async def get_available_analysts(
    request: Request,
    service: ComplianceReportServices = Depends(),
) -> List[AssignedAnalystSchema]:
    """
    Get a list of all active IDIR users with Analyst role for assignment dropdown.
    """
    return await service.get_available_analysts()


@router.get(
    "/{report_id}",
    response_model=ChainedComplianceReportSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.GOVERNMENT])
async def get_compliance_report_by_id(
    request: Request,
    report_id: int,
    service: ComplianceReportServices = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> ChainedComplianceReportSchema:
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)

    return await service.get_compliance_report_chain(report_id, request.user)


@router.get(
    "/{report_id}/schedule-overview",
    response_model=ComplianceReportScheduleOverviewSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def get_compliance_report_schedule_overview(
    request: Request,
    report_id: int,
    service: ComplianceReportServices = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> ComplianceReportScheduleOverviewSchema:
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)
    return await service.get_schedule_overview(report_id)


@router.get(
    "/{report_id}/navigation",
    response_model=ComplianceReportYearNavigationSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def get_compliance_report_year_navigation(
    request: Request,
    report_id: int,
    service: ComplianceReportServices = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> ComplianceReportYearNavigationSchema:
    """Get previous/next report refs for the same organization."""
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)
    return await service.get_report_year_navigation(report_id, request.user)


@router.get(
    "/{report_id}/summary",
    response_model=ComplianceReportSummarySchema,
    response_model_exclude_none=True,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def get_compliance_report_summary(
    request: Request,
    report_id: int,
    summary_service: ComplianceReportSummaryService = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> ComplianceReportSummarySchema:
    """
    Retrieve the comprehensive compliance report summary for a specific report by ID.
    """
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)
    return await summary_service.calculate_compliance_report_summary(
        report_id, include_penalty_status=bool(request.user.is_government)
    )


@router.get(
    "/{report_id}/review-summary",
    response_model=ComplianceReportReviewSummarySchema,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [
        RoleEnum.GOVERNMENT,
        RoleEnum.ANALYST,
        RoleEnum.COMPLIANCE_MANAGER,
        RoleEnum.DIRECTOR,
    ]
)
async def get_compliance_report_review_summary(
    request: Request,
    report_id: int,
    review_service: ComplianceReportReviewService = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> ComplianceReportReviewSummarySchema:
    """
    Retrieve deterministic analyst pre-screen findings for a compliance report.
    This endpoint does not determine compliance or make assessment decisions.
    """
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)
    return await review_service.get_review_summary(report_id)


@router.put(
    "/{report_id}/summary",
    response_model=ComplianceReportSummarySchema,
    response_model_exclude_none=True,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [
        RoleEnum.COMPLIANCE_REPORTING,
        RoleEnum.SIGNING_AUTHORITY,
        RoleEnum.ANALYST,
        RoleEnum.DIRECTOR,
    ]
)
async def update_compliance_report_summary(
    request: Request,
    report_id: int,
    summary_data: ComplianceReportSummaryUpdateSchema,
    summary_service: ComplianceReportSummaryService = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> ComplianceReportSummarySchema:
    """
    Autosave compliance report summary details for a specific summary by ID.
    """
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)

    # Validate penalty override is only allowed for 2024 reports and later
    compliance_year = int(compliance_report.compliance_period.description)
    if compliance_year < 2024 and (
        getattr(summary_data, "penalty_override_enabled", False)
        or getattr(summary_data, "renewable_penalty_override", None) is not None
        or getattr(summary_data, "low_carbon_penalty_override", None) is not None
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Penalty override is only available for compliance reports from 2024 onwards",
        )

    return await summary_service.update_compliance_report_summary(
        report_id,
        summary_data,
        request.user,
        include_penalty_status=bool(request.user.is_government),
    )


@router.put(
    "/{report_id}/summary/penalty-status",
    response_model=ComplianceReportPenaltyStatusSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [
        RoleEnum.GOVERNMENT,
        RoleEnum.ANALYST,
        RoleEnum.COMPLIANCE_MANAGER,
        RoleEnum.DIRECTOR,
    ]
)
async def update_compliance_report_penalty_status(
    request: Request,
    report_id: int,
    status_data: ComplianceReportPenaltyStatusUpdateSchema,
    summary_service: ComplianceReportSummaryService = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> ComplianceReportPenaltyStatusSchema:
    """
    Update IDIR-only invoice/payment status for non-compliance penalty rows.
    """
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)
    return await summary_service.update_penalty_status(
        report_id, status_data, user=request.user
    )


@router.put(
    "/{report_id}",
    response_model=ChainedComplianceReportSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [
        RoleEnum.GOVERNMENT,
        RoleEnum.COMPLIANCE_REPORTING,
        RoleEnum.SIGNING_AUTHORITY,
    ]
)
async def update_compliance_report(
    request: Request,
    report_id: int,
    report_data: ComplianceReportUpdateSchema,
    service: ComplianceReportServices = Depends(),
    update_service: ComplianceReportUpdateService = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> ChainedComplianceReportSchema:
    """Update an existing compliance report."""
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)
    await update_service.update_compliance_report(report_id, report_data, request.user)

    return await service.get_compliance_report_chain(report_id, request.user)


@router.post(
    "/{report_id}/supplemental",
    response_model=ComplianceReportBaseSchema,
    status_code=status.HTTP_201_CREATED,
)
@view_handler([RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY])
async def create_supplemental_report(
    request: Request,
    report_id: int,
    service: ComplianceReportServices = Depends(),
) -> ComplianceReportBaseSchema:
    """
    Create a supplemental compliance report.
    """
    new_report = await service.create_supplemental_report(report_id, request.user)
    return new_report


@router.post(
    "/{report_id}/adjustment",
    response_model=ComplianceReportBaseSchema,
    status_code=status.HTTP_201_CREATED,
)
@view_handler([RoleEnum.ANALYST])
async def create_government_adjustment(
    request: Request,
    report_id: int,
    service: ComplianceReportServices = Depends(),
) -> ComplianceReportBaseSchema:
    """
    Create a government adjustment.
    """
    new_report = await service.create_analyst_adjustment_report(report_id, request.user)
    return new_report


@router.post(
    "/{report_id}/idir-supplemental",
    response_model=ComplianceReportBaseSchema,
    status_code=status.HTTP_201_CREATED,
)
@view_handler([RoleEnum.GOVERNMENT, RoleEnum.ANALYST])
async def create_government_initiated_supplemental_report(
    request: Request,
    report_id: int,
    service: ComplianceReportServices = Depends(),
) -> ComplianceReportBaseSchema:
    """
    Create a government-initiated supplemental compliance report (Analyst action).
    Results in a new Draft report for the supplier.
    """
    new_report = await service.create_government_initiated_supplemental_report(
        report_id, request.user
    )
    return new_report


@router.get(
    "/{report_id}/export",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(extended_statement_timeout)],
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def export_compliance_report(
    request: Request,
    report_id: int,
    export_service: ComplianceReportExporter = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> StreamingResponse:
    """
    Retrieve the comprehensive compliance report summary for a specific report by ID.
    """
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)
    return await export_service.export(report_id, request.user.is_government)


@router.get(
    "/{report_id}/summary-pdf",
    response_class=Response,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(extended_statement_timeout)],
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def export_compliance_report_summary_pdf(
    request: Request,
    report_id: int,
    pdf_service: ComplianceReportSummaryPdfService = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> Response:
    """
    The report's summary as a styled PDF, from current data (nothing is
    stored). Same access rules as the summary page.
    """
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)
    try:
        rendered = await pdf_service.export(report_id, request.user)
    except DocumentRenderTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Generating the PDF took too long. Please try again.",
        ) from exc
    return Response(
        content=rendered.content,
        media_type=rendered.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{rendered.filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
@view_handler([RoleEnum.ANALYST, RoleEnum.DIRECTOR])
async def delete_compliance_report(
    request: Request,
    report_id: int,
    service: ComplianceReportServices = Depends(),
) -> None:
    """
    Delete a compliance report either in Analyst Adjustment or re-assessed state.
    """
    await service.delete_compliance_report(report_id, request.user)


# Every changelog data type, declared once: the route's response model stays
# fixed instead of being swapped per request.
ChangelogResponseDTO = Union[
    ChangelogFuelSuppliesDTO,
    ChangelogFuelExportsDTO,
    ChangelogNotionalTransfersDTO,
    ChangelogOtherUsesDTO,
    ChangelogAllocationAgreementsDTO,
]


@router.get(
    "/{compliance_report_group_uuid}/changelog/{data_type}",
    response_model=List[ChangelogResponseDTO],
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SUPPLIER, RoleEnum.GOVERNMENT, RoleEnum.SIGNING_AUTHORITY])
async def get_changelog(
    request: Request,
    compliance_report_group_uuid: str,
    data_type: Literal[
        "fuel-supplies",
        "fuel-exports",
        "notional-transfers",
        "other-uses",
        "allocation-agreements",
    ],
    service: ComplianceReportServices = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> List:
    await validate.validate_organization_access_by_group_uuid(
        compliance_report_group_uuid
    )

    # Convert kebab-case to snake_case for database mapping
    data_type_snake = data_type.replace("-", "_")

    return await service.get_changelog_data(
        compliance_report_group_uuid, data_type_snake, request.user
    )


@router.put(
    "/{report_id}/assign",
    response_model=ChainedComplianceReportSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [
        RoleEnum.GOVERNMENT,
        RoleEnum.ANALYST,
        RoleEnum.COMPLIANCE_MANAGER,
        RoleEnum.DIRECTOR,
    ]
)
async def assign_analyst_to_report(
    request: Request,
    report_id: int,
    assignment_data: AssignAnalystSchema,
    service: ComplianceReportServices = Depends(),
    validate: ComplianceReportValidation = Depends(),
) -> ChainedComplianceReportSchema:
    """
    Assign or unassign an analyst to/from a compliance report.
    Set assigned_analyst_id to null to unassign.
    """
    compliance_report = await validate.validate_organization_access(report_id)
    await validate.validate_compliance_report_access(compliance_report)

    await service.assign_analyst_to_report(
        report_id, assignment_data.assigned_analyst_id, request.user
    )

    return await service.get_compliance_report_chain(report_id, request.user)
