"""Templates, filters and the registry: no database and no PDF engine needed."""

from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from jinja2 import UndefinedError
from jinja2.exceptions import SecurityError

from lcfs.services.document_generation import (
    DocumentTypeDefinition,
    DocumentTypeRegistry,
    UnknownDocumentTypeError,
)
from lcfs.services.document_generation.service import safe_filename_stem
from lcfs.services.document_generation.templates import (
    FileTemplateStore,
    format_date,
    format_datetime,
    format_number,
)


def _write(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


# --- Filters ------------------------------------------------------------------


def test_format_date_uses_the_pacific_calendar_date():
    # 05:30 UTC on the 28th is still the 27th in B.C.
    assert format_date(datetime(2026, 11, 28, 5, 30, tzinfo=timezone.utc)) == (
        "November 27, 2026"
    )


def test_format_date_accepts_the_stored_iso_forms():
    assert format_date("2026-03-04") == "March 4, 2026"
    assert format_date("2026-11-28T05:30:00Z") == "November 27, 2026"
    assert format_date(date(2026, 1, 9)) == "January 9, 2026"
    assert format_date(None) == ""


def test_format_date_rejects_non_dates():
    with pytest.raises(ValueError):
        format_date("not a date")


def test_format_datetime_shows_pacific_time_and_zone():
    # July: UTC-7 under both the old rules and B.C.'s permanent time.
    assert format_datetime("2026-07-15T19:05:00+00:00") == (
        "July 15, 2026, 12:05 PM PDT"
    )


def test_format_datetime_midnight_and_noon():
    assert format_datetime(datetime(2026, 6, 1, 0, 7)) == "June 1, 2026, 12:07 AM"
    assert format_datetime(datetime(2026, 6, 1, 12, 0)) == "June 1, 2026, 12:00 PM"


def test_format_number():
    assert format_number(Decimal("1234.5")) == "1,234.50"
    assert format_number("18.4249") == "18.42"
    assert format_number(1500000, 0) == "1,500,000"
    assert format_number(None) == ""
    with pytest.raises(ValueError):
        format_number("abc")


# --- Templates ----------------------------------------------------------------


def test_merge_data_is_escaped(tmp_path):
    _write(tmp_path, "body.html.j2", "<p>{{ name }}</p>")
    html = FileTemplateStore(tmp_path).render(
        "body.html.j2", {"name": "<script>alert(1)</script>"}
    )
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_missing_field_fails_instead_of_rendering_blank(tmp_path):
    _write(tmp_path, "body.html.j2", "<p>{{ missing }}</p>")
    with pytest.raises(UndefinedError):
        FileTemplateStore(tmp_path).render("body.html.j2", {})


def test_templates_cannot_reach_python_internals(tmp_path):
    _write(tmp_path, "body.html.j2", "{{ ''.__class__.__mro__ }}")
    with pytest.raises(SecurityError):
        FileTemplateStore(tmp_path).render("body.html.j2", {})


def test_template_filters_are_available(tmp_path):
    _write(
        tmp_path,
        "body.html.j2",
        "{{ when|date }} / {{ amount|number(1) }} / {{ at|datetime }}",
    )
    html = FileTemplateStore(tmp_path).render(
        "body.html.j2",
        {"when": "2026-12-01", "amount": "12.34", "at": "2026-12-01T12:00:00"},
    )
    assert html == "December 1, 2026 / 12.3 / December 1, 2026, 12:00 PM"


def test_version_is_stable_and_tracks_included_partials(tmp_path):
    _write(tmp_path, "body.html.j2", '{% include "parts/terms.html.j2" %}<p>x</p>')
    _write(tmp_path, "parts/terms.html.j2", "<p>Terms v1</p>")
    store = FileTemplateStore(tmp_path)
    first = store.version("body.html.j2")
    assert first == FileTemplateStore(tmp_path).version("body.html.j2")
    assert len(first) == 64

    _write(tmp_path, "parts/terms.html.j2", "<p>Terms v2</p>")
    assert FileTemplateStore(tmp_path).version("body.html.j2") != first


def test_version_refuses_dynamic_includes(tmp_path):
    _write(tmp_path, "body.html.j2", "{% include partial_name %}")
    with pytest.raises(ValueError, match="dynamic name"):
        FileTemplateStore(tmp_path).version("body.html.j2")


def test_bundled_layout_resolves():
    store = FileTemplateStore()
    assert len(store.version("layouts/letter.html.j2")) == 64


# --- Registry -----------------------------------------------------------------


async def _no_context(db, parent_id):
    return {}


def _definition(key="test.summary"):
    return DocumentTypeDefinition(
        key=key,
        parent_type="test_parent",
        title="Test Summary",
        template="body.html.j2",
        build_context=_no_context,
        filename_stem=lambda ctx: "Test-Summary",
    )


def test_registry_register_and_get():
    registry = DocumentTypeRegistry()
    definition = registry.register(_definition())
    assert registry.get("test.summary") is definition
    assert "test.summary" in registry
    assert list(registry) == [definition]
    # Registering the same object again (module re-import) is harmless.
    registry.register(definition)


def test_registry_refuses_a_second_definition_for_a_key():
    registry = DocumentTypeRegistry()
    registry.register(_definition())
    with pytest.raises(ValueError, match="already registered"):
        registry.register(_definition())


def test_registry_unknown_type():
    with pytest.raises(UnknownDocumentTypeError):
        DocumentTypeRegistry().get("nope")


# --- Filenames ----------------------------------------------------------------


@pytest.mark.parametrize(
    "value, expected",
    [
        (
            "LCFS-CI-Approval-Summary-CI-2026-0042",
            "LCFS-CI-Approval-Summary-CI-2026-0042",
        ),
        ('evil"; filename="x.exe', "evil_filename_x_exe"),
        ("Café Ltd. / Plant #2", "Caf_Ltd_Plant_2"),
        ("", "document"),
    ],
)
def test_safe_filename_stem(value, expected):
    assert safe_filename_stem(value) == expected
