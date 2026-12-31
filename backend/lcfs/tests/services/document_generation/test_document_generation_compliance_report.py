"""The report components and the compliance report summary template (design draft)."""

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from lcfs.services.document_generation import DocumentTypeDefinition, RenderRequest
from lcfs.services.document_generation.renderers.weasyprint_pdf import (
    WeasyPrintPdfRenderer,
    data_only_url_fetcher,
)
from lcfs.services.document_generation.templates import (
    FileTemplateStore,
    format_currency,
    format_number,
)

FIXTURE = Path(__file__).parent / "fixtures" / "compliance_report_summary.json"
TEMPLATE = "compliance_report/summary.html.j2"


@pytest.fixture
def context():
    return json.loads(FIXTURE.read_text())


@pytest.fixture
def store():
    return FileTemplateStore()


def _component(store, call, **context):
    template = store.env.from_string(
        '{% import "shared/components.html.j2" as ui %}' + call
    )
    return template.render(**context)


# --- Filters ------------------------------------------------------------------


def test_signed_numbers_mark_gains_only():
    assert format_number(21846, 0, signed=True) == "+21,846"
    assert format_number(-3118, 0, signed=True) == "-3,118"
    assert format_number(0, 0, signed=True) == "0"


def test_currency():
    assert format_currency(0) == "$0.00"
    assert format_currency("1234.5") == "$1,234.50"
    assert format_currency(-600) == "-$600.00"
    assert format_currency(None) == ""


# --- Components ---------------------------------------------------------------


def test_readout_formats_and_tone(store):
    html = _component(
        store,
        "{{ ui.readouts(items) }}",
        items=[
            {"label": "Balance", "value": 70056, "format": "units", "unit": "units"},
            {
                "label": "Change",
                "value": 5,
                "format": "units",
                "signed": True,
                "tone": "positive",
            },
            {"label": "Penalty", "value": 0, "format": "currency", "tone": "bogus"},
        ],
    )
    assert "70,056" in html and '<span class="readout-unit">units</span>' in html
    assert "+5" in html and "readout--positive" in html
    # Unknown tones fall back to neutral rather than reaching the markup.
    assert "readout--bogus" not in html and "readout--neutral" in html
    assert "$0.00" in html


def test_meter_without_requirement_shows_na_and_no_fill(store):
    html = _component(
        store,
        "{{ ui.meters(items) }}",
        items=[{"label": "Jet fuel", "percent": None, "met": True}],
    )
    assert "n/a" in html
    assert "meter-fill" not in html


def test_meter_width_is_capped(store):
    html = _component(
        store,
        "{{ ui.meters(items) }}",
        items=[{"label": "Diesel", "percent": 140, "met": True}],
    )
    assert "width: 100.0%" in html
    assert "140.0%" in html  # the text still shows the real value


def test_bars_colour_by_sign_and_skip_empty(store):
    html = _component(
        store,
        "{{ ui.bars(items) }}",
        items=[
            {"label": "Gasoline", "value": -3118, "percent": 12.5},
            {"label": "Diesel", "value": 24964, "percent": 100},
            {"label": "Jet fuel", "value": 0, "percent": 0},
        ],
    )
    assert html.count("bar-fill--negative") == 1
    assert html.count("bar-fill--positive") == 1
    assert "-3,118" in html and "+24,964" in html
    assert "+0" not in html


def test_timeline_marks_pending_steps(store):
    html = _component(
        store,
        "{{ ui.timeline(steps) }}",
        steps=[
            {"label": "Submitted", "date": "2026-03-20", "done": True},
            {"label": "Assessed", "date": None, "done": False},
        ],
    )
    assert "March 20, 2026" in html
    assert html.count("is-done") == 1
    assert "Pending" in html


def test_merge_data_in_components_is_escaped(store):
    html = _component(
        store,
        "{{ ui.stats(items) }}",
        items=[{"label": "<b>x</b>", "value": 1}],
    )
    assert "&lt;b&gt;x&lt;/b&gt;" in html


# --- Compliance report summary template -------------------------------------------


def test_summary_renders_every_section(store, context):
    html = store.render(TEMPLATE, context)
    for heading in (
        "At a glance",
        "Renewable fuel target summary",
        "Low carbon fuel target summary",
        "Non-compliance penalty summary",
        "Assessment",
    ):
        assert heading in html
    assert "70,056" in html
    assert "+21,846" in html
    assert html.count('<tr class="is-key">') == 4  # Lines 4, 10, 20 and 22
    assert "Total non-compliance penalty payable" in html


def test_summary_requires_its_data(store, context):
    del context["penalty_total"]
    with pytest.raises(Exception, match="penalty_total"):
        store.render(TEMPLATE, context)


def test_summary_version_tracks_the_shared_components(store):
    # The body imports shared/components.html.j2, so a component change must
    # change the template version recorded on issued documents.
    referenced = store._referenced(TEMPLATE)
    assert "shared/components.html.j2" in referenced


def test_summary_pdf_puts_the_overview_on_page_one(store, context):
    from weasyprint import HTML

    async def build(db, parent_id):
        return context

    definition = DocumentTypeDefinition(
        key="compliance_report.summary",
        parent_type="compliance_report",
        title="Compliance Report Summary",
        template=TEMPLATE,
        build_context=build,
        filename_stem=lambda ctx: "summary",
        title_for=lambda ctx: f"{ctx['report']['compliance_period']} Compliance Report Summary",
    )
    request = RenderRequest(
        definition=definition,
        content_html=store.render(TEMPLATE, context),
        context=context,
        reference="GD-000107",
        issued_at=datetime(2026, 11, 30, 18, 0, tzinfo=timezone.utc),
    )
    page_html = WeasyPrintPdfRenderer(store).page_html(request)
    assert "<title>2025 Compliance Report Summary</title>" in page_html

    document = HTML(string=page_html, url_fetcher=data_only_url_fetcher()).render()
    # Overview on page 1; the line-by-line sections start on page 2.
    assert len(document.pages) >= 2
