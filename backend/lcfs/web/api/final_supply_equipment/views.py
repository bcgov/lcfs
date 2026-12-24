from typing import Literal, List, Optional, Union

import structlog
from fastapi import (
    APIRouter,
    Body,
    HTTPException,
    Query,
    status,
    Request,
    Response,
    Depends,
    UploadFile,
    File,
    Form,
)
from starlette.responses import StreamingResponse, JSONResponse

from lcfs.db import dependencies
from lcfs.db.dependencies import extended_statement_timeout
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.base import PaginationRequestSchema
from lcfs.web.api.final_supply_equipment.repo import FinalSupplyEquipmentRepository
from lcfs.web.api.compliance_report.schema import (
    CommonPaginatedReportRequestSchema,
)
from lcfs.web.api.compliance_report.validation import ComplianceReportValidation
from lcfs.web.api.final_supply_equipment.export import FinalSupplyEquipmentExporter
from lcfs.web.api.final_supply_equipment.importer import FinalSupplyEquipmentImporter
from lcfs.web.api.final_supply_equipment.fse_reporting_export import (
    FSEReportingExporter,
)
from lcfs.web.api.final_supply_equipment.fse_reporting_importer import (
    FSEReportingImporter,
)
from lcfs.web.api.final_supply_equipment.schema import (
    DeleteFinalSupplyEquipmentResponseSchema,
    FSEOptionsSchema,
    FSEReportingDefaultDates,
    FSEReportingBatchDeleteSchema,
    FinalSupplyEquipmentCreateSchema,
    FinalSupplyEquipmentsSchema,
    FinalSupplyEquipmentSchema,
    FSEReportingBatchSchema,
    FSEReportingBaseSchema,
    FSEReportingActiveStatusSchema,
)
from lcfs.web.api.final_supply_equipment.services import FinalSupplyEquipmentServices
from lcfs.web.api.final_supply_equipment.validation import (
    FinalSupplyEquipmentValidation,
)
from lcfs.web.core.decorators import view_handler

router = APIRouter()
logger = structlog.get_logger(__name__)
get_async_db = dependencies.get_async_db_session


async def _validate_report_for_reporting_write(
    report_validate: ComplianceReportValidation, compliance_report_id: int
):
    """The report a reporting write is for, once the caller may edit it.

    Records, organizations and equipment are then scoped to this report, never
    to the IDs the body names.
    """
    compliance_report = await report_validate.validate_organization_access(
        compliance_report_id
    )
    await report_validate.validate_compliance_report_access(compliance_report)
    await report_validate.validate_compliance_report_editable(compliance_report)
    return compliance_report


@router.get(
    "/table-options", response_model=FSEOptionsSchema, status_code=status.HTTP_200_OK
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def get_fse_options(
    request: Request, service: FinalSupplyEquipmentServices = Depends()
) -> FSEOptionsSchema:
    return await service.get_fse_options(request.user)


@router.post(
    "/list-all",
    response_model=FinalSupplyEquipmentsSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def get_final_supply_equipments(
    request: Request,
    request_data: CommonPaginatedReportRequestSchema = Body(...),
    response: Response = None,
    service: FinalSupplyEquipmentServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
) -> FinalSupplyEquipmentsSchema:
    """
    Endpoint to get list of final supply equipments for a compliance report
    """
    try:
        compliance_report_id = request_data.compliance_report_id

        compliance_report = await service.get_compliance_report_by_id(
            compliance_report_id
        )

        await report_validate.validate_compliance_report_access(compliance_report)
        await report_validate.validate_organization_access(compliance_report_id)

        if hasattr(request_data, "page") and request_data.page is not None:
            # Handle pagination
            pagination = PaginationRequestSchema(
                page=request_data.page,
                size=request_data.size,
                sort_orders=request_data.sort_orders,
                filters=request_data.filters,
            )
            return await service.get_final_supply_equipments_paginated(
                pagination, compliance_report_id
            )
        else:
            return await service.get_fse_list(compliance_report_id)
    except HTTPException as http_ex:
        # Re-raise HTTP exceptions to preserve status code and message
        raise http_ex
    except Exception as e:
        # Log and handle unexpected errors
        logger.exception("Error occurred", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while processing your request",
        )


@router.post(
    "/save",
    response_model=Union[
        FinalSupplyEquipmentSchema, DeleteFinalSupplyEquipmentResponseSchema
    ],
    status_code=status.HTTP_201_CREATED,
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.ANALYST]
)
async def save_final_supply_equipment_row(
    request: Request,
    request_data: FinalSupplyEquipmentCreateSchema = Body(...),
    fse_service: FinalSupplyEquipmentServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
    fse_validate: FinalSupplyEquipmentValidation = Depends(),
):
    """Endpoint to save single final supply equipment row"""
    compliance_report_id = request_data.compliance_report_id
    fse_id: Optional[int] = request_data.final_supply_equipment_id

    compliance_report = await report_validate.validate_organization_access(
        compliance_report_id
    )
    await report_validate.validate_compliance_report_access(compliance_report)
    await report_validate.validate_compliance_report_editable(compliance_report)

    if request_data.deleted:
        # Delete the row only if it is in the validated report
        await fse_service.delete_final_supply_equipment(fse_id, compliance_report_id)
        return DeleteFinalSupplyEquipmentResponseSchema(
            message="Final supply equipment row deleted successfully"
        )
    elif fse_id:
        await fse_validate.check_equipment_uniqueness_and_overlap(data=request_data)
        # Update existing final supply equipment row
        return await fse_service.update_final_supply_equipment(request_data)
    else:
        await fse_validate.check_equipment_uniqueness_and_overlap(data=request_data)
        # Create new final supply equipment row
        return await fse_service.create_final_supply_equipment(
            request_data, compliance_report.organization.organization_id
        )


@router.get("/search", response_model=List[str], status_code=status.HTTP_200_OK)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.ANALYST]
)
async def search_table_options(
    request: Request,
    manufacturer: Optional[str] = Query(
        None, alias="manufacturer", description="Manfacturer for filtering options"
    ),
    service: FinalSupplyEquipmentServices = Depends(),
) -> List[str]:
    """Endpoint to search table options strings"""
    if manufacturer:
        return await service.search_manufacturers(manufacturer)
    return []


@router.get(
    "/export/{report_id}",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(extended_statement_timeout)],
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def export(
    request: Request,
    report_id: str,
    report_validate: ComplianceReportValidation = Depends(),
    exporter: FinalSupplyEquipmentExporter = Depends(),
):
    """
    Endpoint to export information of all FSE
    """
    try:
        compliance_report_id = int(report_id)
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid report id. Must be an integer."
        )

    compliance_report = await report_validate.validate_organization_access(
        compliance_report_id
    )
    await report_validate.validate_compliance_report_access(compliance_report)
    if compliance_report is None:
        raise HTTPException(status_code=404, detail="Compliance report not found")

    return await exporter.export(
        compliance_report_id, request.user, compliance_report.organization, True
    )


@router.post(
    "/import/{report_id}",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def import_fse(
    request: Request,
    report_id: str,
    file: UploadFile = File(...),
    report_validate: ComplianceReportValidation = Depends(),
    fse_repo: FinalSupplyEquipmentRepository = Depends(),
    importer: FinalSupplyEquipmentImporter = Depends(),
    overwrite: bool = Form(...),
):
    """
    Endpoint to import Final Supply Equipment data from an uploaded Excel file.
    The Excel must have a sheet named 'FSE' with the same columns as in the exporter.

    Columns:
    1. Organization
    2. Supply from date
    3. Supply to date
    4. kWh usage
    5. Serial #
    6. Manufacturer
    7. Model
    8. Level of equipment
    9. Ports
    10. Intended use  (comma-separated if multiple)
    11. Intended users (comma-separated if multiple)
    12. Street address
    13. City
    14. Postal code
    15. Latitude
    16. Longitude
    17. Notes
    """
    try:
        compliance_report_id = int(report_id)
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid report id. Must be an integer."
        )

    compliance_report = await report_validate.validate_organization_access(
        compliance_report_id
    )
    await report_validate.validate_compliance_report_access(compliance_report)
    await report_validate.validate_compliance_report_editable(compliance_report)

    if compliance_report is None:
        raise HTTPException(status_code=404, detail="Compliance report not found")

    await report_validate.validate_compliance_report_editable(compliance_report)

    version = compliance_report.version
    is_original = version == 0

    if overwrite:
        existing_fse = await fse_repo.get_fse_list(compliance_report_id)
        if not is_original and len(existing_fse) > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Overwrite not allowed: this is a non-initial report with existing data",
            )

    # Import data
    job_id = await importer.import_data(
        compliance_report_id,
        request.user,
        compliance_report.organization.organization_code,
        file,
        overwrite,
    )
    return JSONResponse(content={"jobId": job_id})


@router.get(
    "/template/{report_id}",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def get_template(
    request: Request,
    report_id: str,
    report_validate: ComplianceReportValidation = Depends(),
    exporter: FinalSupplyEquipmentExporter = Depends(),
):
    """
    Endpoint to export a template for FSE
    """
    try:
        compliance_report_id = int(report_id)
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid report id. Must be an integer."
        )

    compliance_report = await report_validate.validate_organization_access(
        compliance_report_id
    )
    await report_validate.validate_compliance_report_access(compliance_report)
    if compliance_report is None:
        raise HTTPException(status_code=404, detail="Compliance report not found")

    organization = compliance_report.organization
    return await exporter.export(
        compliance_report_id, request.user, organization, False
    )


@router.get(
    "/status/{job_id}",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def get_job_status(
    request: Request,
    job_id: str,
    importer: FinalSupplyEquipmentImporter = Depends(),
):
    """
    Endpoint to get the current progress of a running FSE job
    """

    status = await importer.get_status(job_id)
    return JSONResponse(content=status)


@router.get(
    "/reporting/update-template/{report_id}",
    response_class=StreamingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(extended_statement_timeout)],
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def get_fse_reporting_update_template(
    request: Request,
    report_id: str,
    report_validate: ComplianceReportValidation = Depends(),
    exporter: FSEReportingExporter = Depends(),
):
    """
    Download a pre-populated Excel template for bulk-updating FSE reporting data
    (dates of supply, kWh usage, compliance notes) for all eligible FSE.
    """
    try:
        compliance_report_id = int(report_id)
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid report id. Must be an integer."
        )

    compliance_report = await report_validate.validate_organization_access(
        compliance_report_id
    )
    await report_validate.validate_compliance_report_access(compliance_report)
    if compliance_report is None:
        raise HTTPException(status_code=404, detail="Compliance report not found")

    return await exporter.export_update_template(
        compliance_report_id, request.user, compliance_report.organization
    )


@router.post(
    "/reporting/bulk-update/{report_id}",
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def bulk_update_fse_reporting(
    request: Request,
    report_id: str,
    file: UploadFile = File(...),
    report_validate: ComplianceReportValidation = Depends(),
    importer: FSEReportingImporter = Depends(),
):
    """
    Upload an Excel file to bulk-update FSE reporting data (dates, kWh, compliance notes).
    Records are matched by FSE Registration Number. Returns a job_id for progress polling.
    """
    try:
        compliance_report_id = int(report_id)
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid report id. Must be an integer."
        )

    compliance_report = await report_validate.validate_organization_access(
        compliance_report_id
    )
    await report_validate.validate_compliance_report_access(compliance_report)
    if compliance_report is None:
        raise HTTPException(status_code=404, detail="Compliance report not found")

    await report_validate.validate_compliance_report_editable(compliance_report)

    job_id = await importer.import_data(
        compliance_report_id=compliance_report_id,
        user=request.user,
        file=file,
    )
    return JSONResponse(content={"jobId": job_id})


@router.get(
    "/reporting/bulk-update/status/{job_id}",
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY, RoleEnum.GOVERNMENT]
)
async def get_fse_bulk_update_job_status(
    request: Request,
    job_id: str,
    importer: FSEReportingImporter = Depends(),
):
    """
    Poll the progress/status of a running FSE bulk-update import job.
    """
    job_status = await importer.get_status(job_id)
    return JSONResponse(content=job_status)


@router.post(
    "/reporting/list",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SUPPLIER, RoleEnum.GOVERNMENT, RoleEnum.SIGNING_AUTHORITY])
async def get_fse_reporting_list(
    request: Request,
    pagination: PaginationRequestSchema = Body(...),
    organization_id: int = Query(
        None, alias="organizationId", description="Organization ID"
    ),
    compliance_report_id: int = Query(
        None, alias="complianceReportId", description="Compliance Report ID"
    ),
    mode: str = Query(None, alias="mode", description="Mode"),
    source: Literal["base_pref", "vw_fse_base"] = Query(
        "base_pref",
        alias="source",
        description="Reporting source: 'base_pref' uses preferred rows; 'vw_fse_base' uses the base view",
    ),
    service: FinalSupplyEquipmentServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
) -> dict:
    """
    Get paginated charging equipment with related charging site and FSE compliance reporting data
    """
    if compliance_report_id is not None:
        compliance_report = await report_validate.validate_organization_access(
            compliance_report_id
        )
        await report_validate.validate_compliance_report_access(compliance_report)
    org_id = (
        organization_id
        if request.user.is_government and organization_id
        else request.user.organization_id
    )
    return await service.get_fse_reporting_list_paginated(
        org_id, pagination, compliance_report_id, mode, source
    )


@router.post(
    "/reporting/batch",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
)
@view_handler([RoleEnum.SUPPLIER, RoleEnum.ANALYST])
async def create_fse_reporting(
    request: Request,
    request_data: FSEReportingBatchSchema = Body(...),
    service: FinalSupplyEquipmentServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
    fse_validate: FinalSupplyEquipmentValidation = Depends(),
) -> dict:
    """
    Create FSE compliance reporting data
    """
    await fse_validate.validate_reporting_write(
        report_ids=[request_data.compliance_report_id]
    )
    compliance_report = await _validate_report_for_reporting_write(
        report_validate, request_data.compliance_report_id
    )
    service.ensure_body_matches_report(
        compliance_report,
        request_data.compliance_report_id,
        request_data.organization_id,
        request_data.compliance_report_group_uuid,
    )
    rows = request_data.fse_reports
    rows = rows if isinstance(rows, list) else [rows]
    for row in rows:
        service.ensure_body_matches_report(
            compliance_report,
            row.compliance_report_id,
            row.organization_id,
            row.compliance_report_group_uuid,
        )
    return await service.create_fse_reporting_batch(rows, compliance_report)


@router.delete(
    "/reporting/batch",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SUPPLIER, RoleEnum.ANALYST])
async def delete_fse_reporting_batch(
    request: Request,
    request_data: FSEReportingBatchDeleteSchema = Body(...),
    service: FinalSupplyEquipmentServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
    fse_validate: FinalSupplyEquipmentValidation = Depends(),
) -> dict:
    """
    Delete multiple FSE compliance reporting records
    """
    await fse_validate.validate_reporting_write(
        report_ids=[request_data.compliance_report_id],
        reporting_ids=request_data.reporting_ids,
    )
    compliance_report = await _validate_report_for_reporting_write(
        report_validate, request_data.compliance_report_id
    )
    return await service.delete_fse_reporting_batch(request_data, compliance_report)


@router.patch(
    "/reporting/active-status",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SUPPLIER, RoleEnum.ANALYST])
async def update_fse_reporting_active_status(
    request: Request,
    request_data: FSEReportingActiveStatusSchema = Body(...),
    service: FinalSupplyEquipmentServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
    fse_validate: FinalSupplyEquipmentValidation = Depends(),
) -> dict:
    """
    Activate or deactivate multiple FSE compliance reporting records without deleting data
    """
    await fse_validate.validate_reporting_write(
        report_ids=[request_data.compliance_report_id],
        reporting_ids=request_data.reporting_ids,
        source_editable=False,
    )
    compliance_report = await _validate_report_for_reporting_write(
        report_validate, request_data.compliance_report_id
    )
    return await service.update_fse_reporting_active_status(
        request_data, compliance_report
    )


@router.put(
    "/reporting/{reporting_id}",
    response_model=dict,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SUPPLIER, RoleEnum.ANALYST])
async def update_fse_reporting(
    request: Request,
    reporting_id: int,
    request_data: FSEReportingBaseSchema = Body(...),
    service: FinalSupplyEquipmentServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
    fse_validate: FinalSupplyEquipmentValidation = Depends(),
) -> dict:
    """
    Update FSE compliance reporting data
    """
    compliance_report = await _validate_report_for_reporting_write(
        report_validate, request_data.compliance_report_id
    )
    await fse_validate.validate_reporting_write(
        report_ids=[request_data.compliance_report_id],
        reporting_ids=[reporting_id],
        source_editable=False,
    )
    return await service.update_fse_reporting(
        reporting_id, request_data, compliance_report
    )


@router.delete(
    "/reporting/{reporting_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
@view_handler([RoleEnum.SUPPLIER, RoleEnum.ANALYST])
async def delete_fse_reporting(
    request: Request,
    reporting_id: int,
    service: FinalSupplyEquipmentServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
    fse_validate: FinalSupplyEquipmentValidation = Depends(),
):
    """
    Delete FSE compliance reporting data
    """
    await fse_validate.validate_reporting_write(reporting_ids=[reporting_id])
    reporting_record = await service.get_reporting_record_for_write(
        reporting_id, request.user
    )
    compliance_report = await _validate_report_for_reporting_write(
        report_validate, reporting_record.compliance_report_id
    )
    await service.delete_fse_reporting(reporting_id, compliance_report)


@router.post("/reporting/set-default", status_code=status.HTTP_200_OK)
@view_handler([RoleEnum.SUPPLIER, RoleEnum.ANALYST])
async def set_default_dates_fse_reporting(
    request: Request,
    request_data: FSEReportingDefaultDates = Body(...),
    service: FinalSupplyEquipmentServices = Depends(),
    report_validate: ComplianceReportValidation = Depends(),
    fse_validate: FinalSupplyEquipmentValidation = Depends(),
):
    """
    Set default supply dates to the selected charging equipments
    """
    await fse_validate.validate_reporting_write(
        report_ids=[request_data.compliance_report_id]
    )
    compliance_report = await _validate_report_for_reporting_write(
        report_validate, request_data.compliance_report_id
    )
    organization_id = compliance_report.organization_id

    if not organization_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization could not be determined",
        )
    if request_data.organization_id != organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization ID does not match the user's organization",
        )

    return await service.set_default_dates_fse_reporting(request_data, organization_id)
