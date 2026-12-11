import structlog

from fastapi import (
    APIRouter,
    Body,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
    Request,
)
from fastapi.responses import StreamingResponse
from lcfs.db.dependencies import extended_statement_timeout
from lcfs.web.api.compliance_report.validation import ComplianceReportValidation
from typing import List

from lcfs.db import dependencies
from lcfs.web.core.decorators import view_handler
from lcfs.web.api.base import PaginationRequestSchema
from lcfs.web.api.user.schema import (
    UserBaseSchema,
    UserCreateSchema,
    UsersSchema,
    UserUpdateResponseSchema,
)
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.transfer.Transfer import Transfer
from lcfs.db.models.transfer.TransferStatus import TransferStatusEnum
from lcfs.web.api.transfer.schema import (
    TransferCreateSchema,
    TransferSchema,
)
from lcfs.web.api.transaction.schema import TransactionListSchema
from lcfs.web.api.transaction.services import TransactionsService
from lcfs.web.api.user.services import UserServices
from lcfs.web.api.common.schema import CompliancePeriodBaseSchema
from lcfs.web.api.compliance_report.schema import (
    ComplianceReportBaseSchema,
    ComplianceReportCreateSchema,
    ComplianceReportListSchema,
    ChainedComplianceReportSchema,
)
from lcfs.web.api.compliance_report.services import ComplianceReportServices
from .services import OrganizationService
from .validation import OrganizationValidation
from lcfs.web.api.transfer.services import TransferServices
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import ORGANIZATION_TRANSACTION_ACCESS_ROLES

logger = structlog.get_logger(__name__)
router = APIRouter()
get_async_db = dependencies.get_async_db_session


def _require_user_organization_id(request: Request) -> int:
    organization_id = getattr(request.user, "organization_id", None)
    if organization_id is None:
        organization = getattr(request.user, "organization", None)
        organization_id = getattr(organization, "organization_id", None)
    if not organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="An organization is required for this endpoint.",
        )
    return organization_id


@router.post(
    "/{organization_id}/users/list",
    response_model=UsersSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SUPPLIER, RoleEnum.GOVERNMENT])
async def get_org_users(
    request: Request,
    organization_id: int,
    status: str = Query(default="Active", description="Active or Inactive users list"),
    pagination: PaginationRequestSchema = Body(..., embed=False),
    response: Response = None,
    org_service: OrganizationService = Depends(),
):
    """
    Enpoint to get information of all users related to organization for ag-grid in the UI

    Pagination Request Schema:
    - page: offset/ page indicates the pagination of rows for the users list
    - size: size indicates the number of rows per page for the users list
    - sortOrders: sortOrders is an array of objects that specify the sorting criteria for the users list.
        Each object has the following properties:
        - field: the name of the field to sort by
        - direction: the sorting direction ('asc' or 'desc')
    - filterModel: filterModel is an array of objects that specifies the filtering criteria for the users list.
        It has the following properties:
        - filter_type: the type of filtering to perform ('text', 'number', 'date', 'boolean')
        - type: the type of filter to apply ('equals', 'notEquals', 'contains', 'notContains', 'startsWith', 'endsWith')
        - filter: the actual filter value
        - field: Database Field that needs filtering.
    """
    if not request.user.is_government and (
        not request.user.organization
        or request.user.organization.organization_id != organization_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view users in this organization.",
        )
    return await org_service.get_organization_users_list(
        organization_id, status, pagination
    )


@router.get(
    "/{organization_id}/users/{user_id}",
    response_model=UserBaseSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SUPPLIER])
async def get_user_by_id(
    request: Request,
    organization_id: int,
    response: Response = None,
    user_id: int = None,
    user_service: UserServices = Depends(),
) -> UserBaseSchema:
    """
    Endpoint to get information of a user by ID
    This endpoint returns the information of a user by ID, including their roles and organization.
    """
    if not request.user.is_government and (
        not request.user.organization
        or request.user.organization.organization_id != organization_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view users in this organization.",
        )
    return await user_service.get_user_by_id(user_id)


@router.post(
    "/{organization_id}/users", response_model=None, status_code=status.HTTP_201_CREATED
)
@view_handler([RoleEnum.MANAGE_USERS])
async def create_user(
    request: Request,
    organization_id: int,
    response: Response = None,
    user_create: UserCreateSchema = ...,
    user_service: UserServices = Depends(),
) -> UserProfile:
    """
    Endpoint to create a new user
    This endpoint creates a new user and returns the information of the created user.
    """
    # Suppliers may only create users within their own organization.
    # Government users (IDIR) are not bound by this restriction.
    if not request.user.is_government and (
        not request.user.organization
        or request.user.organization.organization_id != organization_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to create users in this organization.",
        )
    user_create.organization_id = organization_id
    return await user_service.create_user(user_create)


@router.put(
    "/{organization_id}/users/{user_id}",
    response_model=UserUpdateResponseSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.MANAGE_USERS])
async def update_user(
    request: Request,
    organization_id: int,
    response: Response = None,
    user_id: int = None,
    user_create: UserCreateSchema = ...,
    user_service: UserServices = Depends(),
) -> UserUpdateResponseSchema:
    """
    Endpoint to update a user
    This endpoint updates a user and returns the information of the updated user.
    """
    # Suppliers may only update users within their own organization.
    # Government users (IDIR) are not bound by this restriction.
    if not request.user.is_government and (
        not request.user.organization
        or request.user.organization.organization_id != organization_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update users in this organization.",
        )
    user_create.organization_id = organization_id
    return await user_service.update_user_and_notify(user_create, user_id)


@router.post(
    "/transactions",
    response_model=TransactionListSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler(list(ORGANIZATION_TRANSACTION_ACCESS_ROLES))
async def get_transactions_paginated_for_org(
    request: Request,
    pagination: PaginationRequestSchema = Body(..., embed=False),
    org_service: OrganizationService = Depends(),
    response: Response = None,
):
    """
    Fetches a combined list of Issuances and Transfers, sorted by create_date, with pagination.
    """
    organization_id = _require_user_organization_id(request)
    paginated_transactions = await org_service.get_transactions_paginated(
        pagination, organization_id
    )
    # for Organizations hide Recommended status.
    for transaction in paginated_transactions["transactions"]:
        if transaction.status == TransferStatusEnum.Recommended.value:
            transaction.status = TransferStatusEnum.Submitted.name
    return paginated_transactions


@router.post(
    "/transactions/export",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(extended_statement_timeout)],
)
@view_handler(list(ORGANIZATION_TRANSACTION_ACCESS_ROLES))
async def export_transactions_for_org(
    request: Request,
    format: str = Query(default="xlsx", description="File export format"),
    pagination: PaginationRequestSchema | None = Body(None),
    txn_service: TransactionsService = Depends(),
):
    """
    Endpoint to export information of all transactions for a specific organization
    """
    organization_id = _require_user_organization_id(request)
    return await txn_service.export_transactions(format, pagination, organization_id)


@router.post(
    "/{organization_id}/transfers",
    response_model=TransferSchema,
    status_code=status.HTTP_201_CREATED,
)
@view_handler([RoleEnum.TRANSFER, RoleEnum.SIGNING_AUTHORITY])
async def create_transfer(
    request: Request,
    organization_id: int,
    transfer_create: TransferCreateSchema = ...,
    transfer_service: TransferServices = Depends(),
    validate: OrganizationValidation = Depends(),
):
    """
    Endpoint to create a new transfer
    This endpoint creates a new transfer and returns the information of the created transfer.
    """
    if not request.user.is_government:
        caller_organization_id = _require_user_organization_id(request)
        if caller_organization_id != organization_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to create transfers in this organization.",
            )
    await validate.create_transfer(organization_id, transfer_create)
    transfer = await transfer_service.create_transfer(transfer_create, request.user)
    return TransferSchema.model_validate(transfer).model_copy(
        update={"recommendation": None}
    )


@router.put(
    "/{organization_id}/transfers/{transfer_id}",
    response_model=TransferSchema,
    status_code=status.HTTP_201_CREATED,
)
@view_handler([RoleEnum.TRANSFER, RoleEnum.SIGNING_AUTHORITY])
async def update_transfer(
    request: Request,
    organization_id: int,
    transfer_id: int,
    transfer_create: TransferCreateSchema = ...,
    transfer_service: TransferServices = Depends(),
    validate: OrganizationValidation = Depends(),
) -> Transfer:
    """
    Endpoint to create a new transfer
    This endpoint creates a new transfer and returns the information of the created transfer.
    """
    if not request.user.is_government:
        caller_organization_id = _require_user_organization_id(request)
        if caller_organization_id != organization_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to update transfers in this organization.",
            )
    await validate.update_transfer(organization_id, transfer_create)
    transfer_create.transfer_id = transfer_id
    transfer = await transfer_service.update_transfer(transfer_create, request.user)
    return TransferSchema.model_validate(transfer).model_copy(
        update={"recommendation": None}
    )


@router.post(
    "/{organization_id}/reports",
    response_model=ComplianceReportBaseSchema,
    status_code=status.HTTP_201_CREATED,
)
@view_handler([RoleEnum.COMPLIANCE_REPORTING])
async def create_compliance_report(
    request: Request,
    organization_id: int,
    report_data: ComplianceReportCreateSchema = ...,
    report_service: ComplianceReportServices = Depends(),
    validate: OrganizationValidation = Depends(),
):
    await validate.create_compliance_report(organization_id, report_data)
    return await report_service.create_compliance_report(
        organization_id, report_data, request.user
    )


@router.post(
    "/{organization_id}/reports/list",
    response_model=ComplianceReportListSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY])
async def get_compliance_reports(
    request: Request,
    pagination: PaginationRequestSchema = Body(..., embed=False),
    report_service: ComplianceReportServices = Depends(),
) -> ComplianceReportListSchema:
    return await report_service.get_compliance_reports_paginated(
        pagination, request.user
    )


@router.get(
    "/{organization_id}/reports/reported-years",
    response_model=List[CompliancePeriodBaseSchema],
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY])
async def get_all_org_reported_years(
    request: Request,
    organization_id: int,
    report_service: ComplianceReportServices = Depends(),
) -> List[CompliancePeriodBaseSchema]:
    """
    Gets all compliance report years that an organization has reported
    """

    return await report_service.get_all_org_reported_years(organization_id)


@router.get(
    "/{organization_id}/reports/{report_id}",
    response_model=ChainedComplianceReportSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY])
async def get_compliance_report_by_id(
    request: Request,
    report_id: int = None,
    report_service: ComplianceReportServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
) -> ChainedComplianceReportSchema:
    """
    Endpoint to get information of a user by ID
    This endpoint returns the information of a user by ID, including their roles and organization.
    """
    compliance_report = await report_validate.validate_organization_access(report_id)
    await report_validate.validate_compliance_report_access(compliance_report)
    return await report_service.get_compliance_report_chain(report_id, request.user)


@router.delete(
    "/{organization_id}/{report_id}/supplemental",
    status_code=status.HTTP_204_NO_CONTENT,
)
@view_handler([RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY])
async def delete_supplemental_report(
    request: Request,
    report_id: int,
    report_service: ComplianceReportServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
) -> None:
    """
    Delete a supplemental compliance report.
    """
    # validate current user permissions
    await report_validate.validate_organization_access(report_id)
    await report_service.delete_compliance_report(report_id, request.user)
