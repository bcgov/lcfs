from typing import List
import structlog
from fastapi import APIRouter, Depends, status, Request, Body, Query
from fastapi.responses import StreamingResponse
from fastapi_cache.decorator import cache
from lcfs.db.dependencies import extended_statement_timeout
from lcfs.web.core.decorators import view_handler
from lcfs.web.api.transaction.services import TransactionsService
from lcfs.web.api.transaction.schema import (
    TransactionListSchema,
    TransactionStatusSchema,
)
from lcfs.web.api.base import PaginationRequestSchema
from lcfs.db.models.user.role_domains import IDIR_GENERAL_ACCESS_ROLES

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.post(
    "/{organization_id:int}",
    response_model=TransactionListSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler(list(IDIR_GENERAL_ACCESS_ROLES))
async def get_transactions_paginated_by_org(
    request: Request,
    organization_id: int,
    pagination: PaginationRequestSchema = Body(..., embed=False),
    service: TransactionsService = Depends(),
):
    """
    Fetches a combined list of Issuances and Transfers for a specific organization, sorted by create_date, with pagination.
    """
    return await service.get_transactions_paginated(pagination, organization_id)


@router.post(
    "/{organization_id:int}/export",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(extended_statement_timeout)],
)
@view_handler(list(IDIR_GENERAL_ACCESS_ROLES))
async def export_transactions_by_org(
    request: Request,
    organization_id: int,
    format: str = Query(default="xlsx", description="File export format"),
    pagination: PaginationRequestSchema | None = Body(None),
    service: TransactionsService = Depends(),
):
    """
    Endpoint to export information of all transactions for a specific organization
    """
    return await service.export_transactions(
        format, pagination, organization_id, is_government=True
    )


@router.post("/", response_model=TransactionListSchema, status_code=status.HTTP_200_OK)
@view_handler(list(IDIR_GENERAL_ACCESS_ROLES))
async def get_transactions_paginated(
    request: Request,
    pagination: PaginationRequestSchema = Body(..., embed=False),
    service: TransactionsService = Depends(),
):
    """
    Fetches a combined list of Issuances and Transfers, sorted by create_date, with pagination.
    """
    return await service.get_transactions_paginated(pagination)


@router.post(
    "/export",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(extended_statement_timeout)],
)
@view_handler(list(IDIR_GENERAL_ACCESS_ROLES))
async def export_transactions(
    request: Request,
    format: str = Query(default="xlsx", description="File export format"),
    pagination: PaginationRequestSchema | None = Body(None),
    service: TransactionsService = Depends(),
):
    """
    Endpoint to export information of all transactions
    """
    return await service.export_transactions(format, pagination, is_government=True)


@router.get(
    "/statuses/",
    response_model=List[TransactionStatusSchema],
    status_code=status.HTTP_200_OK,
)
@cache(expire=60 * 60 * 24)  # cache for 24 hours
@view_handler(["*"])
async def get_transaction_statuses(
    request: Request, service: TransactionsService = Depends()
) -> List[TransactionStatusSchema]:
    """Fetch all transaction statuses"""
    return await service.get_transaction_statuses()
