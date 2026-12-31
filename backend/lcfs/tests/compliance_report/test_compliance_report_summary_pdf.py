"""The compliance report summary PDF (live export): context mapping and route."""

from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI, HTTPException
from httpx import AsyncClient
from pydantic_core import to_jsonable_python

from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.db.models.compliance.ComplianceReportSummary import ComplianceReportSummary
from lcfs.db.models.user.Role import RoleEnum
from lcfs.services.document_generation import DocumentRenderTimeoutError, RenderedFile
from lcfs.services.document_generation.templates import FileTemplateStore
from lcfs.tests.compliance_report.report_write_seed import (
    YEAR,
    fuel_reference,
    organization_ids,
    seed_fuel_supply,
    seed_report,
)
from lcfs.web.api.compliance_report.schema import ComplianceReportSummaryRowSchema
from lcfs.web.api.compliance_report.summary_calculators.compliance_units_calculator import (
    ComplianceUnitsCalculator,
)
from lcfs.web.api.compliance_report.summary_pdf import (
    SUMMARY_PDF,
    build_summary_context,
)

Status = ComplianceReportStatusEnum


def _row(line, **values):
    return ComplianceReportSummaryRowSchema(
        line=line, description=f"Line {line} description", **values
    )


def _history(*entries):
    return [
        SimpleNamespace(status=SimpleNamespace(status=status), create_date=when)
        for status, when in entries
    ]


def _report(status=Status.Assessed.value, **overrides):
    values = dict(
        compliance_report_id=77,
        compliance_period=SimpleNamespace(description="2025"),
        organization=SimpleNamespace(name="Example Fuels Ltd."),
        current_status=SimpleNamespace(status=status),
        nickname=None,
        version=0,
        history=_history(
            (Status.Draft.value, datetime(2026, 3, 1, tzinfo=timezone.utc)),
            (Status.Submitted.value, datetime(2026, 3, 20, tzinfo=timezone.utc)),
            (
                Status.Recommended_by_analyst.value,
                datetime(2026, 4, 28, tzinfo=timezone.utc),
            ),
            (Status.Assessed.value, datetime(2026, 5, 14, tzinfo=timezone.utc)),
        ),
        assessment_statement="First paragraph.\n\nSecond paragraph.",
        is_renewable_fuel_exempted=False,
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def _summary(diesel_supplied=4_070_000, override=False):
    return SimpleNamespace(
        renewable_fuel_target_summary=[
            _row(1, gasoline=182_400_000, diesel=96_750_000, jet_fuel=12_300_000),
            _row(4, gasoline=9_602_500, diesel=4_034_800, jet_fuel=0),
            _row(10, gasoline=9_602_500, diesel=diesel_supplied, jet_fuel=0),
            _row(11, gasoline=0, diesel=0, jet_fuel=0, format="currency"),
        ],
        low_carbon_fuel_target_summary=[
            _row(12, value=5000),
            _row(20, value=21_846),
            _row(21, value=0, format="currency"),
            _row(22, value=70_056),
        ],
        non_compliance_penalty_summary=[
            _row(11, total_value=0, format="currency"),
            _row(21, total_value=600, format="currency"),
            _row(None, total_value=600, format="currency"),
        ],
        penalty_override_enabled=override,
        renewable_penalty_override=150.0,
        low_carbon_penalty_override=50.0,
    )


def _overview():
    def item(count):
        return SimpleNamespace(active_count=count)

    return SimpleNamespace(
        fuel_supplies=item(46),
        notional_transfers=item(2),
        other_uses=item(5),
        fuel_exports=item(0),
        allocation_agreements=item(3),
        final_supply_equipments=item(12),
    )


UNITS = {"Gasoline": -3118, "Diesel": 24964}


def _context(report=None, summary=None, is_government=True):
    return build_summary_context(
        report or _report(), summary or _summary(), _overview(), UNITS, is_government
    )


# --- Mapping ------------------------------------------------------------------


def test_report_details_and_title_data():
    context = _context()
    report = context["report"]
    assert report["organization_name"] == "Example Fuels Ltd."
    assert report["compliance_period"] == "2025"
    assert report["report_label"] == "Original report"
    assert report["status_tone"] == "positive"
    assert report["submitted_on"] == datetime(2026, 3, 20, tzinfo=timezone.utc)
    assert report["assessed_on"] == datetime(2026, 5, 14, tzinfo=timezone.utc)


def test_report_label_prefers_nickname_then_version():
    assert (
        _context(_report(nickname="Government adjustment 1"))["report"]["report_label"]
        == "Government adjustment 1"
    )
    assert (
        _context(_report(version=2))["report"]["report_label"]
        == "Supplemental report 2"
    )


def test_government_timeline_shows_review_steps():
    history = _context(is_government=True)["history"]
    assert [step["label"] for step in history] == [
        "Submitted",
        "Recommended by analyst",
        "Recommended by manager",
        "Assessed",
    ]
    assert [step["done"] for step in history] == [True, True, False, True]


def test_supplier_timeline_has_no_internal_steps():
    history = _context(is_government=False)["history"]
    assert [step["label"] for step in history] == ["Submitted", "Assessed"]


def test_summary_lines_keep_the_page_numbers_and_highlight_key_lines():
    context = _context()
    renewable = {row["line"]: row for row in context["renewable_lines"]}
    assert renewable[4]["key"] and renewable[10]["key"]
    assert not renewable[1]["key"]
    assert renewable[1]["format"] == "volume"
    assert renewable[11]["format"] == "currency"

    low_carbon = {row["line"]: row for row in context["low_carbon_lines"]}
    assert low_carbon[22]["value"] == 70_056
    assert low_carbon[22]["key"] and low_carbon[20]["key"]
    assert low_carbon[21]["format"] == "currency"
    assert low_carbon[12]["format"] == "units"


def test_renewable_progress_per_category():
    gasoline, diesel, jet = _context()["renewable_progress"]
    assert gasoline["percent"] == Decimal("100.0") and gasoline["met"]
    assert diesel["percent"] == Decimal("100.9") and diesel["met"]
    assert diesel["detail"] == "4,070,000 L supplied of 4,034,800 L required"
    assert jet["percent"] is None
    assert jet["detail"] == "No requirement for this period"


def test_renewable_readout_reports_the_weakest_category():
    readout = _context(summary=_summary(diesel_supplied=3_900_000))["readouts"][2]
    assert readout["value"] == Decimal("96.7")
    assert readout["note"] == "Short in diesel"
    assert readout["tone"] == "negative"


def test_renewable_readout_when_exempt():
    readout = _context(_report(is_renewable_fuel_exempted=True))["readouts"][2]
    assert readout["value"] is None
    assert readout["note"] == "Exempt from the renewable requirement"


def test_balance_and_change_readouts():
    balance, change, _, penalty = _context()["readouts"]
    assert balance["value"] == 70_056
    assert balance["note"] == "Available at March 31, 2026 (Line 22)"
    assert change["label"] == "Change from assessment"
    assert change["signed"] is True
    assert penalty["value"] == Decimal("600")
    assert penalty["tone"] == "negative"


def test_unassessed_report_shows_a_projected_change_and_no_statement():
    context = _context(_report(status=Status.Submitted.value))
    assert context["readouts"][1]["label"] == "Projected change"
    assert context["assessment_statement"] == []
    assert context["report"]["status_tone"] == "neutral"


def test_assessment_statement_paragraphs():
    assert _context()["assessment_statement"] == [
        "First paragraph.",
        "Second paragraph.",
    ]


def test_penalty_override_matches_the_summary_page():
    context = _context(summary=_summary(override=True))
    assert [line["value"] for line in context["penalty_lines"]] == [
        Decimal("150.0"),
        Decimal("50.0"),
    ]
    assert context["penalty_total"] == Decimal("200.0")
    assert context["readouts"][3]["note"] == "Set by a Director's override"


def test_compliance_unit_bars_scale_to_the_largest_magnitude():
    bars = {bar["label"]: bar for bar in _context()["supply_by_category"]}
    assert bars["Diesel"]["percent"] == 100
    assert bars["Gasoline"]["percent"] == 12.5
    assert bars["Gasoline"]["value"] == -3118
    assert bars["Jet fuel"] == {"label": "Jet fuel", "value": 0, "percent": 0}


def test_schedule_counts():
    counts = {item["label"]: item["value"] for item in _context()["schedule_counts"]}
    assert counts["Fuel supply records"] == 46
    assert counts["Final supply equipment"] == 12


def test_context_renders_through_the_template():
    # The service stores and renders the JSON form of the context.
    context = to_jsonable_python(_context())
    html = FileTemplateStore().render("compliance_report/summary.html.j2", context)
    assert "Example Fuels Ltd." in html
    assert "70,056" in html
    assert "Assessment statement" in html
    unassessed = to_jsonable_python(_context(_report(status=Status.Submitted.value)))
    html = FileTemplateStore().render("compliance_report/summary.html.j2", unassessed)
    assert "Assessment statement" not in html


def test_report_without_a_summary_shows_a_notice_not_empty_tables():
    empty = SimpleNamespace(
        renewable_fuel_target_summary=[],
        low_carbon_fuel_target_summary=[],
        non_compliance_penalty_summary=[],
        penalty_override_enabled=False,
        renewable_penalty_override=None,
        low_carbon_penalty_override=None,
    )
    context = _context(summary=empty)
    assert context["summary_available"] is False
    balance = context["readouts"][0]
    assert balance["value"] is None

    html = FileTemplateStore().render(
        "compliance_report/summary.html.j2", to_jsonable_python(context)
    )
    assert "has no calculated summary" in html
    assert "Renewable fuel target summary" not in html
    # An empty value shows a dash, without its unit.
    assert '<span class="readout-unit">units</span>' not in html


# --- Compliance units by fuel category ---------------------------------------


@pytest.mark.anyio
async def test_units_by_category_split_line_18():
    def supply(category, quantity):
        return SimpleNamespace(
            fuel_category=SimpleNamespace(category=category),
            target_ci=79.28,
            eer=1.0,
            ci_of_fuel=20.0,
            uci=None,
            quantity=quantity,
            q1_quantity=None,
            q2_quantity=None,
            q3_quantity=None,
            q4_quantity=None,
            energy_density=35.4,
        )

    records = [
        supply("Diesel", 100_000),
        supply("Diesel", 50_000),
        supply("Gasoline", 20_000),
    ]
    fuel_supply_repo = MagicMock()
    fuel_supply_repo.get_effective_fuel_supplies = AsyncMock(return_value=records)
    calculator = ComplianceUnitsCalculator(fuel_supply_repo, MagicMock())
    report = SimpleNamespace(
        compliance_report_group_uuid="g",
        compliance_report_id=1,
        version=0,
        compliance_period=SimpleNamespace(description="2025"),
    )

    by_category = await calculator.calculate_fuel_supply_by_category(report)
    total = await calculator.calculate_fuel_supply(report)

    assert set(by_category) == {"Diesel", "Gasoline"}
    assert by_category["Diesel"] > by_category["Gasoline"] > 0
    # Each part is rounded on its own, so the sum may differ by rounding only.
    assert abs(sum(by_category.values()) - total) <= len(by_category)


# --- Route --------------------------------------------------------------------


@pytest.mark.anyio
async def test_summary_pdf_route_returns_the_pdf(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_access, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_compliance_report_access"
    ), patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryPdfService.export"
    ) as mock_export:
        set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])
        mock_access.return_value = MagicMock()
        mock_export.return_value = RenderedFile(
            content=b"%PDF-1.7 test",
            media_type="application/pdf",
            filename="LCFS-2025-Compliance-Report-Summary-1.pdf",
        )

        url = fastapi_app.url_path_for(
            "export_compliance_report_summary_pdf", report_id=1
        )
        response = await client.get(url)

        assert response.status_code == 200
        assert response.content == b"%PDF-1.7 test"
        assert response.headers["content-type"] == "application/pdf"
        assert response.headers["content-disposition"] == (
            'attachment; filename="LCFS-2025-Compliance-Report-Summary-1.pdf"'
        )
        assert response.headers["cache-control"] == "no-store"
        mock_access.assert_called_once_with(1)


@pytest.mark.anyio
async def test_summary_pdf_route_refuses_other_organizations(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_access, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryPdfService.export"
    ) as mock_export:
        set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])
        mock_access.side_effect = HTTPException(status_code=403, detail="Forbidden")

        url = fastapi_app.url_path_for(
            "export_compliance_report_summary_pdf", report_id=1
        )
        response = await client.get(url)

        assert response.status_code == 403
        mock_export.assert_not_called()


@pytest.mark.anyio
async def test_summary_pdf_route_needs_a_reporting_role(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryPdfService.export"
    ) as mock_export:
        set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])
        url = fastapi_app.url_path_for(
            "export_compliance_report_summary_pdf", report_id=1
        )
        response = await client.get(url)

        assert response.status_code == 403
        mock_export.assert_not_called()


@pytest.mark.anyio
async def test_summary_pdf_route_reports_a_render_timeout(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ), patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_compliance_report_access"
    ), patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryPdfService.export",
        side_effect=DocumentRenderTimeoutError("slow"),
    ):
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])
        url = fastapi_app.url_path_for(
            "export_compliance_report_summary_pdf", report_id=1
        )
        response = await client.get(url)

        assert response.status_code == 504


def test_summary_pdf_is_registered():
    from lcfs.services.document_generation import document_types

    definition = document_types.get(SUMMARY_PDF)
    assert definition.build_context is None  # live export: nothing is issued
    assert (
        definition.document_title({"report": {"compliance_period": "2025"}})
        == "2025 Compliance Report Summary"
    )


# --- End to end: real report, real summary, real PDF ------------------------------


@pytest.fixture
async def seeded_report(dbsession, add_models):
    organization_id = (await organization_ids(dbsession))[0]
    ref = await fuel_reference(dbsession)
    report = await seed_report(dbsession, add_models, organization_id, Status.Submitted)
    # A stored summary row, so the service calculates real summary lines.
    await add_models(
        [ComplianceReportSummary(compliance_report_id=report.compliance_report_id)]
    )
    await seed_fuel_supply(
        add_models, ref, report.compliance_report_id, quantity=1_000_000
    )
    return report


async def _download(client, fastapi_app, report_id):
    url = fastapi_app.url_path_for(
        "export_compliance_report_summary_pdf", report_id=report_id
    )
    return await client.get(url)


@pytest.mark.anyio
async def test_summary_pdf_end_to_end_for_government(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, seeded_report
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])
    response = await _download(client, fastapi_app, seeded_report.compliance_report_id)

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")
    assert response.headers["content-disposition"] == (
        f'attachment; filename="LCFS-{YEAR}-Compliance-Report-Summary-'
        f'{seeded_report.compliance_report_id}.pdf"'
    )


@pytest.mark.anyio
async def test_summary_pdf_end_to_end_for_the_supplier(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, seeded_report
):
    set_mock_user(
        fastapi_app,
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
        {"organization_id": seeded_report.organization_id},
    )
    response = await _download(client, fastapi_app, seeded_report.compliance_report_id)

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")


@pytest.mark.anyio
async def test_summary_pdf_end_to_end_refuses_another_supplier(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, seeded_report
):
    other_organization = (await organization_ids(dbsession))[1]
    set_mock_user(
        fastapi_app,
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
        {"organization_id": other_organization},
    )
    response = await _download(client, fastapi_app, seeded_report.compliance_report_id)

    assert response.status_code in (403, 404)
    assert not response.content.startswith(b"%PDF-")
