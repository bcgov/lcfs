"""
Compliance report summary as a styled PDF (a live export).

The PDF shows the same numbers as the report's summary page, from current
data, every time it is downloaded. Nothing is stored and the file carries no
document number. It is a convenience copy, not an issued record.

Everything a user sees goes through the same services as the UI: the report
comes back with statuses and history masked for the user (suppliers never see
the internal recommendation steps), and the summary rows are the ones the
summary page shows, including a Director's penalty override.
"""

from decimal import Decimal
from typing import Any, Iterable, Mapping, Optional

from fastapi import Depends

from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.services.document_generation import (
    DocumentGenerationService,
    DocumentTypeDefinition,
    RenderedFile,
    document_types,
)
from lcfs.web.api.compliance_report.repo import ComplianceReportRepository
from lcfs.web.api.compliance_report.schema import (
    ComplianceReportBaseSchema,
    ComplianceReportScheduleOverviewSchema,
    ComplianceReportSummaryRowSchema,
    ComplianceReportSummarySchema,
)
from lcfs.web.api.compliance_report.services import ComplianceReportServices
from lcfs.web.api.compliance_report.summary_service import (
    ComplianceReportSummaryService,
)
from lcfs.web.exception.exceptions import DataNotFoundException

SUMMARY_PDF = "compliance_report.summary"

FUEL_CATEGORIES = (
    ("gasoline", "Gasoline"),
    ("diesel", "Diesel"),
    ("jet_fuel", "Jet fuel"),
)
RENEWABLE_KEY_LINES = {4, 10}
LOW_CARBON_KEY_LINES = {20, 22}

Status = ComplianceReportStatusEnum
GOVERNMENT_TIMELINE = (
    Status.Submitted.value,
    Status.Recommended_by_analyst.value,
    Status.Recommended_by_manager.value,
    Status.Assessed.value,
)
SUPPLIER_TIMELINE = (Status.Submitted.value, Status.Assessed.value)
STATUS_TONES = {
    Status.Assessed.value: "positive",
    Status.Rejected.value: "negative",
}


def _line_number(row: ComplianceReportSummaryRowSchema) -> Optional[int]:
    try:
        return int(row.line)
    except (TypeError, ValueError):
        return None


def _format(row: ComplianceReportSummaryRowSchema) -> str:
    return getattr(row.format, "value", row.format) or "number"


def _rows_by_line(
    rows: Iterable[ComplianceReportSummaryRowSchema],
) -> dict[Optional[int], ComplianceReportSummaryRowSchema]:
    return {_line_number(row): row for row in rows}


def _decimal(value: Any) -> Decimal:
    return Decimal(str(value or 0))


def _report_label(report: ComplianceReportBaseSchema) -> str:
    if report.nickname:
        return report.nickname
    if not report.version:
        return "Original report"
    return f"Supplemental report {report.version}"


def _status_dates(report: ComplianceReportBaseSchema) -> dict[str, Any]:
    """The latest date each status was reached, from the (masked) history."""
    dates: dict[str, Any] = {}
    for entry in sorted(report.history or [], key=lambda h: h.create_date):
        dates[entry.status.status] = entry.create_date
    return dates


def _renewable_progress(
    rows: Mapping[Optional[int], ComplianceReportSummaryRowSchema],
) -> list[dict[str, Any]]:
    required_row, supplied_row = rows.get(4), rows.get(10)
    progress = []
    for field, label in FUEL_CATEGORIES:
        required = _decimal(getattr(required_row, field, 0))
        supplied = _decimal(getattr(supplied_row, field, 0))
        if required <= 0:
            progress.append(
                {
                    "label": label,
                    "percent": None,
                    "met": True,
                    "detail": "No requirement for this period",
                }
            )
            continue
        progress.append(
            {
                "label": label,
                "percent": (supplied / required * 100).quantize(Decimal("0.1")),
                "met": supplied >= required,
                "detail": f"{supplied:,.0f} L supplied of {required:,.0f} L required",
            }
        )
    return progress


def _renewable_readout(
    report: ComplianceReportBaseSchema, progress: list[dict[str, Any]]
) -> dict[str, Any]:
    readout = {"label": "Renewable requirement", "format": "percent"}
    if report.is_renewable_fuel_exempted:
        return {
            **readout,
            "value": None,
            "note": "Exempt from the renewable requirement",
            "tone": "neutral",
        }
    with_requirement = [item for item in progress if item["percent"] is not None]
    if not with_requirement:
        return {
            **readout,
            "value": None,
            "note": "No renewable requirement for this period",
            "tone": "neutral",
        }
    lowest = min(with_requirement, key=lambda item: item["percent"])
    short = [item["label"].lower() for item in with_requirement if not item["met"]]
    return {
        **readout,
        "value": lowest["percent"],
        "note": (
            f"Short in {', '.join(short)}"
            if short
            else "Met in every fuel category with a requirement"
        ),
        "tone": "negative" if short else "positive",
    }


def _penalties(
    summary: ComplianceReportSummarySchema,
) -> tuple[list[dict[str, Any]], Decimal, bool]:
    """Lines 11 and 21 and the total, as the summary page shows them."""
    rows = _rows_by_line(summary.non_compliance_penalty_summary or [])
    override = bool(summary.penalty_override_enabled)
    if override:
        line_11 = _decimal(summary.renewable_penalty_override)
        line_21 = _decimal(summary.low_carbon_penalty_override)
        total = line_11 + line_21
    else:
        line_11 = _decimal(getattr(rows.get(11), "total_value", 0))
        line_21 = _decimal(getattr(rows.get(21), "total_value", 0))
        total = _decimal(getattr(rows.get(None), "total_value", 0))
    lines = [
        {"line": line, "description": rows[line].description, "value": value}
        for line, value in ((11, line_11), (21, line_21))
        if line in rows
    ]
    return lines, total, override


def _bars(units_by_category: Mapping[str, int]) -> list[dict[str, Any]]:
    values = [(label, units_by_category.get(label, 0)) for _, label in FUEL_CATEGORIES]
    largest = max((abs(value) for _, value in values), default=0)
    return [
        {
            "label": label,
            "value": value,
            "percent": round(abs(value) / largest * 100, 1) if largest else 0,
        }
        for label, value in values
    ]


def _paragraphs(text: Optional[str]) -> list[str]:
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def build_summary_context(
    report: ComplianceReportBaseSchema,
    summary: ComplianceReportSummarySchema,
    overview: ComplianceReportScheduleOverviewSchema,
    units_by_category: Mapping[str, int],
    is_government: bool,
) -> dict[str, Any]:
    """Map the report and its summary onto the template's data contract."""
    year = int(report.compliance_period.description)
    status = report.current_status.status
    dates = _status_dates(report)
    renewable = _rows_by_line(summary.renewable_fuel_target_summary or [])
    low_carbon = _rows_by_line(summary.low_carbon_fuel_target_summary or [])
    progress = _renewable_progress(renewable)
    penalty_lines, penalty_total, override = _penalties(summary)
    line_20 = getattr(low_carbon.get(20), "value", None)
    line_22 = getattr(low_carbon.get(22), "value", None)

    timeline = GOVERNMENT_TIMELINE if is_government else SUPPLIER_TIMELINE
    is_assessed = status == Status.Assessed.value

    return {
        "report": {
            "compliance_report_id": report.compliance_report_id,
            "organization_name": report.organization.name,
            "compliance_period": str(year),
            "report_label": _report_label(report),
            "status": status,
            "status_tone": STATUS_TONES.get(status, "neutral"),
            "submitted_on": dates.get(Status.Submitted.value),
            "assessed_on": dates.get(Status.Assessed.value),
        },
        "readouts": [
            {
                "label": "Compliance unit balance",
                "value": line_22,
                "format": "units",
                "unit": "units",
                "note": f"Available at March 31, {year + 1} (Line 22)",
                "tone": "neutral",
            },
            {
                "label": (
                    "Change from assessment" if is_assessed else "Projected change"
                ),
                "value": line_20,
                "format": "units",
                "signed": True,
                "unit": "units",
                "note": f"For fuel supplied in {year} (Line 20)",
                "tone": (
                    "negative" if line_20 is not None and line_20 < 0 else "positive"
                ),
            },
            _renewable_readout(report, progress),
            {
                "label": "Non-compliance penalty",
                "value": penalty_total,
                "format": "currency",
                "note": (
                    "Set by a Director's override"
                    if override
                    else (
                        "None payable (Lines 11 and 21)"
                        if penalty_total == 0
                        else "Lines 11 and 21"
                    )
                ),
                "tone": "positive" if penalty_total == 0 else "negative",
            },
        ],
        "summary_available": bool(renewable or low_carbon),
        "renewable_progress": progress,
        "history": [
            {"label": label, "date": dates.get(label), "done": label in dates}
            for label in timeline
        ],
        "renewable_lines": [
            {
                "line": line,
                "description": row.description,
                "gasoline": row.gasoline,
                "diesel": row.diesel,
                "jet_fuel": row.jet_fuel,
                "format": "currency" if _format(row) == "currency" else "volume",
                "key": line in RENEWABLE_KEY_LINES,
            }
            for line, row in renewable.items()
            if line is not None
        ],
        "low_carbon_lines": [
            {
                "line": line,
                "description": row.description,
                "value": row.value,
                "format": "currency" if _format(row) == "currency" else "units",
                "key": line in LOW_CARBON_KEY_LINES,
            }
            for line, row in low_carbon.items()
            if line is not None
        ],
        "penalty_lines": penalty_lines,
        "penalty_total": penalty_total,
        "supply_by_category": _bars(units_by_category),
        "schedule_counts": [
            {
                "label": "Fuel supply records",
                "value": overview.fuel_supplies.active_count,
            },
            {
                "label": "Notional transfers",
                "value": overview.notional_transfers.active_count,
            },
            {"label": "Other uses", "value": overview.other_uses.active_count},
            {"label": "Fuel exports", "value": overview.fuel_exports.active_count},
            {
                "label": "Allocation agreements",
                "value": overview.allocation_agreements.active_count,
            },
            {
                "label": "Final supply equipment",
                "value": overview.final_supply_equipments.active_count,
            },
        ],
        # Suppliers see the statement once the report is assessed, as in the UI.
        "assessment_statement": (
            _paragraphs(report.assessment_statement) if is_assessed else []
        ),
    }


def _filename_stem(context: Mapping[str, Any]) -> str:
    report = context["report"]
    return (
        f"LCFS-{report['compliance_period']}-Compliance-Report-Summary-"
        f"{report['compliance_report_id']}"
    )


document_types.register(
    DocumentTypeDefinition(
        key=SUMMARY_PDF,
        parent_type="compliance_report",
        title="Compliance Report Summary",
        template="compliance_report/summary.html.j2",
        filename_stem=_filename_stem,
        title_for=lambda context: (
            f"{context['report']['compliance_period']} Compliance Report Summary"
        ),
    )
)


class ComplianceReportSummaryPdfService:
    def __init__(
        self,
        report_service: ComplianceReportServices = Depends(),
        summary_service: ComplianceReportSummaryService = Depends(),
        repo: ComplianceReportRepository = Depends(),
        documents: DocumentGenerationService = Depends(),
    ) -> None:
        self.report_service = report_service
        self.summary_service = summary_service
        self.repo = repo
        self.documents = documents

    async def build_context(self, report_id: int, user: UserProfile) -> dict[str, Any]:
        is_government = bool(getattr(user, "is_government", False))
        report = await self.report_service.get_compliance_report_by_id(report_id, user)
        summary = await self.summary_service.calculate_compliance_report_summary(
            report_id, include_penalty_status=is_government
        )
        overview = await self.report_service.get_schedule_overview(report_id)
        report_row = await self.repo.get_compliance_report_by_id(report_id)
        if report_row is None:
            raise DataNotFoundException("Compliance report not found.")
        units_by_category = await self.summary_service.calculate_fuel_supply_compliance_units_by_category(
            report_row
        )
        return build_summary_context(
            report, summary, overview, units_by_category, is_government
        )

    async def export(self, report_id: int, user: UserProfile) -> RenderedFile:
        context = await self.build_context(report_id, user)
        return await self.documents.render_now(SUMMARY_PDF, context)
