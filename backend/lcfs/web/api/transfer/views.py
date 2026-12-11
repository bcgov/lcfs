from fastapi import APIRouter, Depends, Request, status, Body
from typing import List, Annotated, Optional, Union

from lcfs.web.api.transfer.validation import TransferValidation
from lcfs.db import dependencies
from lcfs.web.api.transfer.schema import (
    TransferCreateSchema,
    TransferCategoryUpdateSchema,
    TransferSchema,
)
from lcfs.web.api.transfer.services import TransferServices
from lcfs.web.core.decorators import view_handler
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import TRANSACTION_ACCESS_ROLES

router = APIRouter()
get_async_db = dependencies.get_async_db_session
TRANSFER_DETAIL_READ_ROLES = list(TRANSACTION_ACCESS_ROLES) + [
    RoleEnum.SIGNING_AUTHORITY
]


@router.get("/", response_model=List[TransferSchema])
@view_handler(list(TRANSACTION_ACCESS_ROLES))
async def get_all_transfers(request: Request, service: TransferServices = Depends()):
    """Endpoint to fetch all transfers."""
    return await service.get_all_transfers(request.user)


@router.get("/{transfer_id}", response_model=TransferSchema)
@view_handler(TRANSFER_DETAIL_READ_ROLES)
async def get_transfer(
    request: Request,
    transfer_id: int,
    service: TransferServices = Depends(),
    validate: TransferValidation = Depends(),
):
    """Endpoint to fetch a transfer by its ID."""
    response = await service.get_transfer(request.user, transfer_id)
    await validate.get_transfer(response)
    return response


@router.put(
    "/{transfer_id}", response_model=TransferSchema, status_code=status.HTTP_200_OK
)
@view_handler([RoleEnum.GOVERNMENT])
async def government_update_transfer(
    request: Request,
    transfer_id: int,
    transfer_data: TransferCreateSchema,
    service: TransferServices = Depends(),
    validate: TransferValidation = Depends(),
):
    """Endpoint to set an existing transfers status to 'Deleted'."""
    await validate.government_update_transfer(request, transfer_data)
    transfer_data.transfer_id = transfer_id
    return await service.update_transfer(transfer_data, request.user)


@router.put(
    "/{transfer_id}/category",
    response_model=TransferSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.ANALYST, RoleEnum.DIRECTOR])
async def update_category(
    request: Request,
    transfer_id: int,
    payload: Annotated[
        Optional[Union[TransferCategoryUpdateSchema, str]], Body()
    ] = None,
    service: TransferServices = Depends(),
):
    if isinstance(payload, str) or payload is None:
        category = payload
        is_a1_category = None
    else:
        category = payload.category
        is_a1_category = payload.is_a1_category
    return await service.update_category(
        transfer_id,
        category,
        is_a1_category=is_a1_category,
        user=request.user,
        enforce_category_permissions=True,
    )
