"""
Fuel codes endpoints
"""

from typing import List, Union, Optional

import structlog
from fastapi import (
    APIRouter,
    Body,
    HTTPException,
    status,
    Request,
    Response,
    Depends,
    Query,
)
from fastapi_cache.decorator import cache
from starlette.responses import StreamingResponse

from lcfs.db import dependencies
from lcfs.db.dependencies import extended_statement_timeout
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import IDIR_GENERAL_ACCESS_ROLES
from lcfs.web.api.base import PaginationRequestSchema
from lcfs.web.api.fuel_code.bulletin_export import FuelCodeBulletinExporter
from lcfs.web.api.fuel_code.export import FuelCodeExporter
from lcfs.web.api.fuel_code.schema import (
    FuelCodeCreateUpdateSchema,
    FuelCodesSchema,
    PaginationResponseSchema,
    SearchFuelCodeList,
    CompanySearchOptionSchema,
    TableOptionsSchema,
    FuelCodeSchema,
    FuelCodeStatusSchema,
    TransportModeSchema,
    FuelCodeBulletinsSchema,
    GovernmentFuelCodeBulletinsSchema,
    FuelCodeGroupDetailSchema,
)
from lcfs.web.api.fuel_code.services import FuelCodeServices
from lcfs.web.core.decorators import view_handler, public_view_handler
from lcfs.web.core.rate_limit import RateLimit

router = APIRouter()
logger = structlog.get_logger(__name__)
get_async_db = dependencies.get_async_db_session


# Largest page the anonymous bulletin list returns; the grid offers up to 100.
MAX_PUBLIC_BULLETIN_PAGE_SIZE = 100


def resolve_bulletin_type(
    bulletin_type: Optional[str], bulletin_type_snake: Optional[str]
) -> str:
    resolved_bulletin_type = (
        (bulletin_type or bulletin_type_snake or "").strip().lower()
    )

    if resolved_bulletin_type not in {"current", "archived"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Query parameter bulletinType (or bulletin_type) must be 'current' or 'archived'.",
        )

    return resolved_bulletin_type


@router.get(
    "/table-options", response_model=TableOptionsSchema, status_code=status.HTTP_200_OK
)
@view_handler([RoleEnum.GOVERNMENT])
async def get_table_options(
    request: Request,
    service: FuelCodeServices = Depends(),
):
    """Endpoint to retrieve table options related to fuel codes"""
    logger.info("Retrieving table options")
    return await service.get_table_options()


@router.get(
    "/search",
    response_model=Union[
        SearchFuelCodeList, List[str], List[CompanySearchOptionSchema]
    ],
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.GOVERNMENT])
async def search_table_options_strings(
    request: Request,
    company: Optional[str] = Query(
        None, alias="company", description="Company for filtering options"
    ),
    former_company: Optional[str] = Query(
        None,
        alias="formerCompany",
        description="Former company for filtering options",
    ),
    contact_name: Optional[str] = Query(
        None, alias="contactName", description="Contact name for filtering options"
    ),
    contact_email: Optional[str] = Query(
        None, alias="contactEmail", description="Contact email for filtering options"
    ),
    fuel_code: Optional[str] = Query(
        None, alias="fuelCode", description="Fuel code for filtering options"
    ),
    prefix: Optional[str] = Query(
        None, alias="prefix", description="Prefix for filtering options"
    ),
    fp_city: Optional[str] = Query(
        None,
        alias="fpCity",
        description="Fuel production facility city for suggestions",
    ),
    fp_province: Optional[str] = Query(
        None,
        alias="fpProvince",
        description="Fuel production facility province for suggestions",
    ),
    fp_country: Optional[str] = Query(
        None,
        alias="fpCountry",
        description="Fuel production facility country for suggestions",
    ),
    distinct_search: Optional[bool] = Query(
        False,
        alias="distinctSearch",
        description="Based on flag retrieve entire row data or just the list of distinct values",
    ),
    service: FuelCodeServices = Depends(),
):
    """Endpoint to search fuel codes based on a query string"""
    if fuel_code:
        logger.info("Searching fuel code", fuel_code=fuel_code, prefix=prefix)
        return await service.search_fuel_code(fuel_code, prefix, distinct_search)
    elif company:
        logger.info("Searching company", company=company, prefix=prefix)
        if contact_email and contact_name and company:
            logger.info(
                "Searching contact email under company",
                contact_email=contact_email,
                company=company,
            )
            return await service.search_contact_email(
                company, contact_name, contact_email
            )
        elif contact_name and company:
            logger.info(
                "Searching contact name under company",
                contact_name=contact_name,
                company=company,
            )
            return await service.search_contact_name(company, contact_name)
        return await service.search_company(company)
    elif former_company:
        logger.info("Searching former company", former_company=former_company)
        return await service.search_former_company(former_company)
    elif fp_city or fp_province or fp_country:
        logger.info("Searching fuel production facility location")
        return await service.search_fp_facility_location(
            fp_city, fp_province, fp_country
        )
    else:
        raise ValueError("Invalid parameters provided for search")


@router.post("/list", response_model=FuelCodesSchema, status_code=status.HTTP_200_OK)
@view_handler([RoleEnum.GOVERNMENT])
async def get_fuel_codes(
    request: Request,
    pagination: PaginationRequestSchema = Body(..., embed=False),
    exclude_archived: bool = Query(
        default=False,
        alias="excludeArchived",
        description="Omit Approved fuel codes outside the current compliance period.",
    ),
    response: Response = None,
    service: FuelCodeServices = Depends(),
):
    """Endpoint to get list of fuel codes with pagination options"""
    return await service.search_fuel_codes(
        pagination, exclude_archived=exclude_archived
    )


@router.post("/my-list", response_model=FuelCodesSchema, status_code=status.HTTP_200_OK)
@view_handler([RoleEnum.CI_APPLICANT])
async def get_my_fuel_codes(
    request: Request,
    pagination: PaginationRequestSchema = Body(..., embed=False),
    service: FuelCodeServices = Depends(),
):
    # Always derive scope from the session, never from the request body.
    organization = getattr(request.user, "organization", None)
    organization_id = getattr(organization, "organization_id", None)
    if organization_id is None:
        return FuelCodesSchema(
            pagination=PaginationResponseSchema(
                total=0,
                page=pagination.page,
                size=pagination.size,
                total_pages=0,
            ),
            fuel_codes=[],
        )

    return await service.search_fuel_codes(pagination, organization_id=organization_id)


@router.post(
    "/export",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(extended_statement_timeout)],
)
@view_handler([RoleEnum.GOVERNMENT])
async def export_fuel_codes(
    request: Request,
    format: str = Query(default="xlsx", description="File export format"),
    exclude_archived: bool = Query(
        default=False,
        alias="excludeArchived",
        description="Omit Approved fuel codes outside the current compliance period.",
    ),
    pagination: PaginationRequestSchema | None = Body(None),
    exporter: FuelCodeExporter = Depends(),
):
    """
    Endpoint to export information of all fuel codes

    This endpoint can support exporting data in different file formats (xls, xlsx, csv)
    as specified by the 'format' and 'media_type' variables.
    - 'format' specifies the file format: options are 'xls', 'xlsx', and 'csv'.
    - 'media_type' sets the appropriate MIME type based on 'format':
        'application/vnd.ms-excel' for 'xls',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' for 'xlsx',
        'text/csv' for 'csv'.

    The SpreadsheetBuilder class is used for building the spreadsheet.
    It allows adding multiple sheets with custom styling options and exports them as a byte stream.
    Also, an example of how to use the SpreadsheetBuilder is provided in its class documentation.

    Note: Only the first sheet data is used for the CSV format,
        as CSV files do not support multiple sheets.
    """
    return await exporter.export(format, pagination, exclude_archived=exclude_archived)


@router.post(
    "/bulletins",
    response_model=FuelCodeBulletinsSchema,
    status_code=status.HTTP_200_OK,
)
@public_view_handler
async def get_fuel_code_bulletins(
    request: Request,
    bulletin_type: Optional[str] = Query(
        None, alias="bulletinType", description="Type: 'current' or 'archived'"
    ),
    bulletin_type_snake: Optional[str] = Query(
        None, alias="bulletin_type", description="Type: 'current' or 'archived'"
    ),
    pagination: PaginationRequestSchema = Body(PaginationRequestSchema(), embed=False),
    service: FuelCodeServices = Depends(),
) -> FuelCodeBulletinsSchema:
    """Fetch paginated Bulletin 12 (current) or Bulletin 12a (archived) fuel code data."""
    resolved_bulletin_type = resolve_bulletin_type(bulletin_type, bulletin_type_snake)
    # Clamp rather than reject, as PaginationRequestSchema does for `page`.
    pagination = pagination.model_copy(
        update={"size": min(pagination.size, MAX_PUBLIC_BULLETIN_PAGE_SIZE)}
    )

    return await service.get_fuel_code_bulletins(resolved_bulletin_type, pagination)


@router.post(
    "/bulletins/export",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(extended_statement_timeout)],
)
@public_view_handler(rate_limit=RateLimit(times=5, seconds=60))
async def export_fuel_code_bulletins(
    request: Request,
    format: str = Query(default="xlsx", description="File export format"),
    bulletin_type: Optional[str] = Query(
        None, alias="bulletinType", description="Type: 'current' or 'archived'"
    ),
    bulletin_type_snake: Optional[str] = Query(
        None, alias="bulletin_type", description="Type: 'current' or 'archived'"
    ),
    pagination: PaginationRequestSchema | None = Body(None),
    exporter: FuelCodeBulletinExporter = Depends(),
):
    resolved_bulletin_type = resolve_bulletin_type(bulletin_type, bulletin_type_snake)
    return await exporter.export(resolved_bulletin_type, format, pagination)


@router.post(
    "/government/bulletins",
    response_model=GovernmentFuelCodeBulletinsSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.GOVERNMENT])
async def get_government_fuel_code_bulletins(
    request: Request,
    bulletin_type: Optional[str] = Query(None, alias="bulletinType"),
    bulletin_type_snake: Optional[str] = Query(None, alias="bulletin_type"),
    pagination: PaginationRequestSchema = Body(PaginationRequestSchema(), embed=False),
    service: FuelCodeServices = Depends(),
):
    resolved_bulletin_type = resolve_bulletin_type(bulletin_type, bulletin_type_snake)
    return await service.get_fuel_code_bulletins(
        resolved_bulletin_type, pagination, include_internal=True
    )


@router.post(
    "/government/bulletins/export",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(extended_statement_timeout)],
)
@view_handler([RoleEnum.GOVERNMENT])
async def export_government_fuel_code_bulletins(
    request: Request,
    format: str = Query(default="xlsx", description="File export format"),
    bulletin_type: Optional[str] = Query(None, alias="bulletinType"),
    bulletin_type_snake: Optional[str] = Query(None, alias="bulletin_type"),
    pagination: PaginationRequestSchema | None = Body(None),
    exporter: FuelCodeBulletinExporter = Depends(),
):
    resolved_bulletin_type = resolve_bulletin_type(bulletin_type, bulletin_type_snake)
    return await exporter.export(
        resolved_bulletin_type, format, pagination, is_idir=True
    )


@router.get(
    "/statuses",
    response_model=List[FuelCodeStatusSchema],
    status_code=status.HTTP_200_OK,
)
@cache(expire=60 * 60 * 24)  # cache for 24 hours
@view_handler(["*"])
async def get_fuel_code_statuses(
    request: Request, service: FuelCodeServices = Depends()
) -> List[FuelCodeStatusSchema]:
    """Fetch all fuel code statuses"""
    return await service.get_fuel_code_statuses()


@router.get(
    "/transport-modes",
    response_model=List[TransportModeSchema],
    status_code=status.HTTP_200_OK,
)
@cache(expire=60 * 60 * 24)  # cache for 24 hours
@view_handler(["*"])
async def get_transport_modes(
    request: Request, service: FuelCodeServices = Depends()
) -> List[TransportModeSchema]:
    """Fetch all fuel code transport modes"""
    return await service.get_transport_modes()


@router.get(
    "/{fuel_code_id}/group",
    response_model=FuelCodeGroupDetailSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.GOVERNMENT])
async def get_fuel_code_group_detail(
    request: Request,
    fuel_code_id: int,
    service: FuelCodeServices = Depends(),
) -> FuelCodeGroupDetailSchema:
    """Return all iterations of a fuel code group and volume-over-time data."""
    return await service.get_fuel_code_group_detail(fuel_code_id)


@router.get("/{fuel_code_id}", status_code=status.HTTP_200_OK)
@view_handler(list(IDIR_GENERAL_ACCESS_ROLES) + [RoleEnum.CI_APPLICANT])
async def get_fuel_code(
    request: Request,
    fuel_code_id: int,
    service: FuelCodeServices = Depends(),
) -> FuelCodeSchema:
    """
    Fuel code detail. Government users see any fuel code; CI applicants only
    see their own organization's Approved fuel codes, without internal fields.
    """
    return await service.get_fuel_code_for_user(fuel_code_id, request.user)


@router.put("/{fuel_code_id}", status_code=status.HTTP_200_OK)
@view_handler([RoleEnum.GOVERNMENT])
async def update_fuel_code_status(
    request: Request,
    fuel_code_id: int,
    data: FuelCodeStatusSchema,
    service: FuelCodeServices = Depends(),
):
    current_user = request.user
    return await service.update_fuel_code_status(
        fuel_code_id, data.status, current_user
    )


@router.post("", status_code=status.HTTP_200_OK)
@view_handler([RoleEnum.ANALYST, RoleEnum.DIRECTOR])
async def save_fuel_code(
    request: Request,
    fuel_code_data: FuelCodeCreateUpdateSchema,
    service: FuelCodeServices = Depends(),
):
    """Endpoint to create or update a fuel code"""
    if fuel_code_data.fuel_code_id:
        return await service.update_fuel_code(fuel_code_data)
    else:
        return await service.create_fuel_code(fuel_code_data)


@router.delete("/{fuel_code_id}", status_code=status.HTTP_200_OK)
@view_handler([RoleEnum.ANALYST])
async def delete_fuel_code(
    request: Request, fuel_code_id: int, service: FuelCodeServices = Depends()
):
    return await service.delete_fuel_code(fuel_code_id)
