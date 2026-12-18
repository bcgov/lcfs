"""
What goes into each LCJFIP letter (#5284, #5285, #5286).

Pure functions: they take values already read from the database and return
the merge data a template renders. Nothing here touches the database, so
which application a value came from is decided in one place and tested
directly.

Merge data holds display strings only. A value that is unavailable is None;
the template shows it as its bracketed placeholder (e.g. "[Airline Name]")
and ``missing_fields`` names it, so a letter with one cannot be issued.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Sequence, Tuple

from lcfs.db.models.lcjfip import LCJFIPIncentiveTypeEnum, LCJFIPLetterTypeEnum

# Bump when a template's fixed content changes, so an issued letter records
# which wording it was issued with.
TEMPLATE_VERSION = "2026-12-18"

# Fixed program details the letters print. They come from the published
# BC-LCJFIP Application Guide and Application Form.
PROGRAM_NAME = "British Columbia Low Carbon Jet Fuel Incentive Program"
PROGRAM_ABBREVIATION = "BC-LCJFIP"
MINISTRY = "Ministry of Energy and Climate Solutions"
BRANCH = "Low Carbon Fuels Branch"
PROGRAM_EMAIL = "strategicinvestment.lcfs@gov.bc.ca"

DATE_FORMAT = "%Y-%m-%d"

# Placeholder labels, as the approved templates print them.
REF = "Ref"
LETTER_DATE = "YYYY-MM-DD"
CONTACT_NAME = "Contact full name"
AIRLINE_NAME = "Airline Name"
ADDRESS = "Address"
APPLICATION_PERIOD = "Application Period"
APPLICATION_NUMBER = "Application #"
INCENTIVE_AMOUNT = "Incentive amount"
PORTAL_ORG_NAME = "LCFS Portal Org Name"
AWARD_LETTER_DATE = "Incentive Award Letter Date"
AUTHORIZED_DISBURSEMENT = "Authorized Disbursement"
SIGNATORY_NAME = "Signatory name"
SIGNATORY_TITLE = "Signatory title"


@dataclass(frozen=True)
class Signatory:
    """Who signs the letters; configured per environment, not in the code."""

    name: Optional[str]
    title: Optional[str]


@dataclass(frozen=True)
class LetterDefinition:
    letter_type: LCJFIPLetterTypeEnum
    title: str
    template: str
    filename: str
    requires_reference: bool
    # The incentive type every covered application must have; None for any.
    incentive_type: Optional[LCJFIPIncentiveTypeEnum]
    # Disbursement letters list their applications in a table; an award
    # letter covers exactly one application.
    disbursement: bool


DEFINITIONS: Dict[LCJFIPLetterTypeEnum, LetterDefinition] = {
    LCJFIPLetterTypeEnum.Award: LetterDefinition(
        letter_type=LCJFIPLetterTypeEnum.Award,
        title="Incentive Award Letter",
        template="lcjfip/award.html",
        filename="LCJFIP-Incentive-Award-Letter",
        requires_reference=True,
        incentive_type=None,
        disbursement=False,
    ),
    LCJFIPLetterTypeEnum.CashDisbursement: LetterDefinition(
        letter_type=LCJFIPLetterTypeEnum.CashDisbursement,
        title="Cash Incentive Disbursement Letter",
        template="lcjfip/cash_disbursement.html",
        filename="LCJFIP-Cash-Incentive-Disbursement-Letter",
        # The cash template has no Ref placeholder (#5285).
        requires_reference=False,
        incentive_type=LCJFIPIncentiveTypeEnum.Cash,
        disbursement=True,
    ),
    LCJFIPLetterTypeEnum.CreditDisbursement: LetterDefinition(
        letter_type=LCJFIPLetterTypeEnum.CreditDisbursement,
        title="Credit Incentive Disbursement Letter",
        template="lcjfip/credit_disbursement.html",
        filename="LCJFIP-Credit-Incentive-Disbursement-Letter",
        requires_reference=True,
        incentive_type=LCJFIPIncentiveTypeEnum.Credit,
        disbursement=True,
    ),
}


@dataclass(frozen=True)
class ApplicationFacts:
    """The values one application contributes to a letter."""

    application_number: str
    incentive_type: Optional[LCJFIPIncentiveTypeEnum]
    airline_name: Optional[str]
    contact_name: Optional[str]
    address_lines: Tuple[str, ...]
    application_period: Optional[str]
    # The LCFS organization the credits go to; None when not applicable.
    portal_org_name: Optional[str]
    portal_org_applicable: bool
    # Date of the latest award letter issued for the application.
    award_letter_date: Optional[date]


@dataclass
class MergeResult:
    data: dict
    missing_fields: List[str] = field(default_factory=list)


def full_name(first_name: Optional[str], last_name: Optional[str]) -> Optional[str]:
    name = " ".join(part.strip() for part in (first_name, last_name) if part)
    return name or None


def address_lines(address) -> Tuple[str, ...]:
    """An organization address as the lines of a letter's address block."""
    if address is None:
        return ()
    locality = " ".join(
        part
        for part in (
            ", ".join(p for p in (address.city, address.province_state) if p),
            address.postalCode_zipCode,
        )
        if part
    )
    return tuple(
        line.strip()
        for line in (
            address.street_address,
            address.address_other,
            locality,
            address.country,
        )
        if line and line.strip()
    )


def portal_org(application) -> Tuple[Optional[str], bool]:
    """
    The LCFS Portal organization a credit incentive goes to, and whether one
    applies. Credits can only go to a registered organization: the named fuel
    supplier for a fuel supplier incentive transfer, otherwise the applicant.
    A cash incentive has none.
    """
    option = application.incentive_option
    if option is None or option.incentive_type != LCJFIPIncentiveTypeEnum.Credit:
        return None, False
    if option.requires_fuel_supplier:
        supplier = application.fuel_supplier_organization
        return (supplier.name if supplier else None), True
    organization = application.organization
    return (organization.name if organization else None), True


def format_amount(
    amount: Optional[Decimal], incentive_type: Optional[LCJFIPIncentiveTypeEnum]
) -> Optional[str]:
    if amount is None or incentive_type is None:
        return None
    if incentive_type == LCJFIPIncentiveTypeEnum.Cash:
        return f"${amount:,.2f}"
    credits = f"{amount:,.0f}" if amount == amount.to_integral() else f"{amount:,.2f}"
    return f"{credits} credits"


def format_date(value: Optional[date]) -> Optional[str]:
    return value.strftime(DATE_FORMAT) if value else None


def build_merge_data(
    definition: LetterDefinition,
    *,
    reference: Optional[str],
    letter_date: Optional[date],
    addressee: ApplicationFacts,
    lines: Sequence[Tuple[ApplicationFacts, Optional[Decimal]]],
    signatory: Signatory,
) -> MergeResult:
    """
    The values a letter shows, and the required ones still unresolved.

    The letter is addressed with the addressee application's contact, airline
    and address; each table row is built only from its own application.
    """
    missing: List[str] = []

    def need(value, label):
        if value is None or value == () or value == "":
            missing.append(label)
            return None
        return value

    data = {
        "title": definition.title,
        "letter_type": definition.letter_type.value,
        "program_name": PROGRAM_NAME,
        "program_abbreviation": PROGRAM_ABBREVIATION,
        "ministry": MINISTRY,
        "branch": BRANCH,
        "program_email": PROGRAM_EMAIL,
        "show_reference": definition.requires_reference,
        "reference": (
            need(reference, REF) if definition.requires_reference else reference
        ),
        "letter_date": need(format_date(letter_date), LETTER_DATE),
        "contact_name": need(addressee.contact_name, CONTACT_NAME),
        "airline_name": need(addressee.airline_name, AIRLINE_NAME),
        "address_lines": list(need(addressee.address_lines, ADDRESS) or []),
        "application_period": need(addressee.application_period, APPLICATION_PERIOD),
        "signatory_name": need(signatory.name, SIGNATORY_NAME),
        "signatory_title": need(signatory.title, SIGNATORY_TITLE),
    }

    if not definition.disbursement:
        facts, amount = lines[0]
        data["application_number"] = facts.application_number
        data["incentive_type"] = (
            facts.incentive_type.value if facts.incentive_type else None
        )
        data["incentive_amount"] = need(
            format_amount(amount, facts.incentive_type), INCENTIVE_AMOUNT
        )
        return MergeResult(data=data, missing_fields=missing)

    rows = []
    for facts, amount in lines:
        number = facts.application_number
        rows.append(
            {
                "application_number": number,
                "airline": need(facts.airline_name, f"{AIRLINE_NAME} ({number})"),
                "portal_org_applicable": facts.portal_org_applicable,
                "portal_org_name": (
                    need(facts.portal_org_name, f"{PORTAL_ORG_NAME} ({number})")
                    if facts.portal_org_applicable
                    else None
                ),
                "award_letter_date": need(
                    format_date(facts.award_letter_date),
                    f"{AWARD_LETTER_DATE} ({number})",
                ),
                "authorized_disbursement": need(
                    format_amount(amount, facts.incentive_type),
                    f"{AUTHORIZED_DISBURSEMENT} ({number})",
                ),
            }
        )
    data["rows"] = rows
    return MergeResult(data=data, missing_fields=missing)
