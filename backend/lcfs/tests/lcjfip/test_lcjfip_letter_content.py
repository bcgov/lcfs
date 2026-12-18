"""Unit tests for LCJFIP letter content and rendering (#5284, #5285, #5286)."""

import asyncio
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest
from jinja2 import StrictUndefined

from lcfs.db.models.lcjfip import LCJFIPIncentiveTypeEnum, LCJFIPLetterTypeEnum
from lcfs.web.api.forms import export as export_module
from lcfs.web.api.lcjfip.letters import content
from lcfs.web.api.lcjfip.letters.content import (
    DEFINITIONS,
    ApplicationFacts,
    Signatory,
    build_merge_data,
)
from lcfs.web.api.lcjfip.letters.render import render_html, render_pdf

CASH = LCJFIPIncentiveTypeEnum.Cash
CREDIT = LCJFIPIncentiveTypeEnum.Credit
SIGNATORY = Signatory(name="Sam Signer", title="Director")


def _facts(number="JF-1", incentive_type=CASH, **overrides):
    values = dict(
        application_number=number,
        incentive_type=incentive_type,
        airline_name="Example Air",
        contact_name="Pat Example",
        address_lines=("1 Hangar Way", "Victoria, BC V8V 1A1", "Canada"),
        application_period="2027 Intake",
        portal_org_name=None if incentive_type == CASH else "Example Air",
        portal_org_applicable=incentive_type == CREDIT,
        award_letter_date=date(2027, 1, 5),
    )
    values.update(overrides)
    return ApplicationFacts(**values)


def _merge(letter_type, lines, addressee=None, **kwargs):
    definition = DEFINITIONS[letter_type]
    return definition, build_merge_data(
        definition,
        reference=kwargs.get("reference", "R-1"),
        letter_date=kwargs.get("letter_date", date(2027, 2, 1)),
        addressee=addressee or lines[0][0],
        lines=lines,
        signatory=kwargs.get("signatory", SIGNATORY),
    )


def test_amounts_are_dollars_for_cash_and_whole_credits_for_credit():
    assert content.format_amount(Decimal("1234567.5"), CASH) == "$1,234,567.50"
    assert content.format_amount(Decimal("1500"), CREDIT) == "1,500 credits"
    assert content.format_amount(None, CASH) is None
    assert content.format_amount(Decimal("1"), None) is None


def test_address_lines_skip_empty_parts():
    address = SimpleNamespace(
        street_address="1 Hangar Way",
        address_other=None,
        city="Victoria",
        province_state="BC",
        postalCode_zipCode="V8V 1A1",
        country=" ",
    )
    assert content.address_lines(address) == ("1 Hangar Way", "Victoria, BC V8V 1A1")
    assert content.address_lines(None) == ()


def test_portal_org_depends_on_the_incentive_option():
    applicant = SimpleNamespace(name="Example Air")
    supplier = SimpleNamespace(name="Fuel Co")

    def app(incentive_type, transfer):
        return SimpleNamespace(
            incentive_option=SimpleNamespace(
                incentive_type=incentive_type, requires_fuel_supplier=transfer
            ),
            organization=applicant,
            fuel_supplier_organization=supplier if transfer else None,
        )

    assert content.portal_org(app(CASH, False)) == (None, False)
    assert content.portal_org(app(CREDIT, False)) == ("Example Air", True)
    assert content.portal_org(app(CREDIT, True)) == ("Fuel Co", True)


def test_every_unavailable_value_is_reported_by_its_placeholder():
    empty = _facts(
        contact_name=None,
        airline_name=None,
        address_lines=(),
        application_period=None,
    )
    _, merge = _merge(
        LCJFIPLetterTypeEnum.Award,
        [(empty, None)],
        reference=None,
        letter_date=None,
    )
    assert merge.missing_fields == [
        "Ref",
        "YYYY-MM-DD",
        "Contact full name",
        "Airline Name",
        "Address",
        "Application Period",
        "Incentive amount",
    ]


def test_an_unconfigured_signatory_blocks_issuing():
    _, merge = _merge(
        LCJFIPLetterTypeEnum.Award,
        [(_facts(), Decimal("5"))],
        signatory=Signatory(name=None, title=""),
    )
    assert merge.missing_fields == ["Signatory name", "Signatory title"]


def test_table_rows_come_only_from_their_own_application():
    first = _facts("JF-1", CREDIT, airline_name="First Air")
    second = _facts(
        "JF-2",
        CREDIT,
        airline_name="Second Air",
        portal_org_name=None,
        award_letter_date=None,
    )
    _, merge = _merge(
        LCJFIPLetterTypeEnum.CreditDisbursement,
        [(first, Decimal("10")), (second, None)],
    )
    first_row, second_row = merge.data["rows"]
    assert first_row["airline"] == "First Air"
    assert second_row["airline"] == "Second Air"
    assert first_row["award_letter_date"] == "2027-01-05"
    assert second_row["award_letter_date"] is None
    assert merge.missing_fields == [
        "LCFS Portal Org Name (JF-2)",
        "Incentive Award Letter Date (JF-2)",
        "Authorized Disbursement (JF-2)",
    ]
    # The letter is addressed with the first (addressee) application.
    assert merge.data["airline_name"] == "First Air"


def test_the_cash_letter_needs_no_reference():
    _, merge = _merge(
        LCJFIPLetterTypeEnum.CashDisbursement,
        [(_facts(), Decimal("5"))],
        reference=None,
    )
    assert merge.missing_fields == []


@pytest.mark.parametrize("letter_type", list(LCJFIPLetterTypeEnum))
def test_every_letter_renders_escaped_and_final(letter_type):
    incentive_type = CREDIT if letter_type.value.startswith("Credit") else CASH
    facts = _facts(incentive_type=incentive_type, airline_name="<b>Air</b> & Co")
    definition, merge = _merge(letter_type, [(facts, Decimal("100"))])
    assert merge.missing_fields == []

    html = render_html(definition, merge.data)
    assert "&lt;b&gt;Air&lt;/b&gt; &amp; Co" in html
    assert "<b>Air</b>" not in html
    assert "mark class" not in html
    assert definition.title in html
    assert "Sincerely," in html
    assert "Sam Signer" in html
    assert content.PROGRAM_EMAIL in html
    # No stand-in wording or draft banner is left in any letter.
    assert "[" not in html
    assert "Draft" not in html
    if definition.disbursement:
        assert "within 60 days of the Incentive Award Letter Date" in html


def test_the_award_letter_explains_credit_transfer_only_for_credits():
    for incentive_type, expected in ((CREDIT, True), (CASH, False)):
        definition, merge = _merge(
            LCJFIPLetterTypeEnum.Award,
            [(_facts(incentive_type=incentive_type), Decimal("100"))],
        )
        html = render_html(definition, merge.data)
        assert ("LCFS Portal" in html) is expected


@pytest.mark.parametrize("letter_type", list(LCJFIPLetterTypeEnum))
def test_every_letter_renders_to_pdf(letter_type):
    incentive_type = CREDIT if letter_type.value.startswith("Credit") else CASH
    definition, merge = _merge(
        letter_type, [(_facts(incentive_type=incentive_type), Decimal("100"))]
    )
    pdf = asyncio.run(render_pdf(definition, merge.data))
    assert pdf.startswith(b"%PDF")


@pytest.mark.parametrize("letter_type", list(LCJFIPLetterTypeEnum))
def test_every_letter_names_only_merge_data_that_exists(letter_type):
    # The shared engine uses Jinja's default Undefined, so a misspelt name
    # would render as nothing. Render every letter strictly over the same
    # templates to catch one, with and without the optional values.
    strict = export_module._JINJA_ENV.overlay(undefined=StrictUndefined)
    incentive_type = CREDIT if letter_type.value.startswith("Credit") else CASH
    for facts in (
        _facts(incentive_type=incentive_type),
        _facts(
            incentive_type=incentive_type,
            airline_name=None,
            contact_name=None,
            address_lines=(),
            application_period=None,
            award_letter_date=None,
        ),
    ):
        definition, merge = _merge(letter_type, [(facts, Decimal("100"))])
        html = strict.get_template(definition.template).render(data=merge.data)
        assert html == render_html(definition, merge.data)


def test_letters_render_on_the_shared_forms_engine():
    for definition in DEFINITIONS.values():
        assert definition.template.startswith("lcjfip/")
        assert export_module._JINJA_ENV.get_template(definition.template)
    assert export_module._JINJA_ENV.autoescape is True


def test_an_undefined_value_shows_as_its_marked_placeholder():
    macros = export_module._JINJA_ENV.get_template("lcjfip/_macros.html")
    rendered = macros.module.v(export_module._JINJA_ENV.undefined(), "Airline Name")
    assert str(rendered) == '<mark class="missing">[Airline Name]</mark>'
