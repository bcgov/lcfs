import io

import structlog
from datetime import date, datetime, timezone

from fastapi import Depends
from starlette.responses import StreamingResponse

from lcfs.utils.constants import FILE_MEDIA_TYPE
from lcfs.utils.spreadsheet_builder import SpreadsheetBuilder, SpreadsheetColumn
from lcfs.web.api.base import PaginationRequestSchema
from lcfs.web.api.fuel_code.export import FUEL_CODE_EXPORT_COLUMNS
from lcfs.web.api.fuel_code.repo import FuelCodeRepository
from lcfs.web.core.decorators import service_handler
from lcfs.web.exception.exceptions import DataNotFoundException

FUEL_CODE_BULLETIN_EXPORT_COLUMNS = [
    SpreadsheetColumn("Fuel code", "text"),
    SpreadsheetColumn("Fuel", "text"),
    SpreadsheetColumn("Company", "text"),
    SpreadsheetColumn("Carbon intensity (gCO2e/MJ)", "float"),
    SpreadsheetColumn("Effective date", "date"),
    SpreadsheetColumn("Expiry date", "date"),
]

FUEL_CODE_BULLETIN_SHEET_NAMES = {
    "current": "Current fuel codes",
    "archived": "Archived fuel codes",
}

FUEL_CODE_BULLETIN_FILE_PREFIXES = {
    "current": "BC-LCFS-Current-Fuel-Codes",
    "archived": "BC-LCFS-Archived-Fuel-Codes",
}


# Upper bound on rows in one bulletin export. Well above the number of fuel
# codes that exist, so a real export is never cut short; it only stops the
# query and the spreadsheet build from being unbounded.
MAX_BULLETIN_EXPORT_ROWS = 10_000

logger = structlog.get_logger(__name__)


class FuelCodeBulletinExporter:
    def __init__(self, repo: FuelCodeRepository = Depends(FuelCodeRepository)) -> None:
        self.repo = repo

    def _get_compliance_period_start(self, today: date) -> date:
        period_anchor_this_year = date(today.year, 3, 31)
        return (
            period_anchor_this_year
            if today > period_anchor_this_year
            else date(today.year - 1, 3, 31)
        )

    @service_handler
    async def export(
        self,
        bulletin_type: str,
        export_format: str,
        pagination: PaginationRequestSchema | None = None,
        is_idir: bool = False,
    ) -> StreamingResponse:
        if export_format not in ["xls", "xlsx", "csv"]:
            raise DataNotFoundException("Export format not supported")

        if bulletin_type not in FUEL_CODE_BULLETIN_SHEET_NAMES:
            raise DataNotFoundException("Bulletin type not supported")

        pagination = pagination or PaginationRequestSchema(
            page=1, size=25, filters=[], sort_orders=[]
        )

        period_start = self._get_compliance_period_start(date.today())
        conditions, sort_orders = self.repo.get_fuel_code_bulletin_pagination_params(
            pagination, include_internal=is_idir
        )
        rows, total_count = await self.repo.get_fuel_code_bulletin_rows(
            compliance_period_start=period_start,
            bulletin_type=bulletin_type,
            offset=0,
            limit=MAX_BULLETIN_EXPORT_ROWS,
            conditions=conditions,
            sort_orders=sort_orders,
            include_internal=is_idir,
        )
        if total_count and total_count > MAX_BULLETIN_EXPORT_ROWS:
            logger.warning(
                "Fuel code bulletin export truncated",
                bulletin_type=bulletin_type,
                total_rows=total_count,
                exported_rows=MAX_BULLETIN_EXPORT_ROWS,
            )

        if is_idir:
            columns = FUEL_CODE_EXPORT_COLUMNS
            spreadsheet_rows = [
                [
                    row.get("status"),
                    row.get("prefix"),
                    row.get("fuel_suffix"),
                    row.get("carbon_intensity"),
                    row.get("edrms"),
                    row.get("company"),
                    row.get("contact_name"),
                    row.get("contact_email"),
                    row.get("application_date"),
                    row.get("approval_date"),
                    row.get("effective_date"),
                    row.get("expiry_date"),
                    row.get("fuel"),
                    row.get("feedstock"),
                    row.get("feedstock_location"),
                    row.get("feedstock_misc"),
                    row.get("co_processed"),
                    row.get("fuel_production_facility_city"),
                    row.get("fuel_production_facility_province_state"),
                    row.get("fuel_production_facility_country"),
                    row.get("facility_nameplate_capacity"),
                    row.get("facility_nameplate_capacity_unit"),
                    (", ".join(row.get("feedstock_fuel_transport_modes") or [])),
                    (", ".join(row.get("finished_fuel_transport_modes") or [])),
                    row.get("former_company"),
                    row.get("notes"),
                ]
                for row in rows
            ]
        else:
            columns = FUEL_CODE_BULLETIN_EXPORT_COLUMNS
            spreadsheet_rows = [
                [
                    row["fuel_code"],
                    row["fuel"],
                    row["company"],
                    row["carbon_intensity"],
                    row["effective_date"],
                    row["expiry_date"],
                ]
                for row in rows
            ]

        builder = SpreadsheetBuilder(file_format=export_format)
        builder.add_sheet(
            sheet_name=FUEL_CODE_BULLETIN_SHEET_NAMES[bulletin_type],
            columns=columns,
            rows=spreadsheet_rows,
            styles={"bold_headers": True},
        )

        file_content = builder.build_spreadsheet()
        current_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        filename = (
            f"{FUEL_CODE_BULLETIN_FILE_PREFIXES[bulletin_type]}-"
            f"{current_date}.{export_format}"
        )
        headers = {"Content-Disposition": f'attachment; filename="{filename}"'}

        return StreamingResponse(
            io.BytesIO(file_content),
            media_type=FILE_MEDIA_TYPE[export_format.upper()].value,
            headers=headers,
        )
