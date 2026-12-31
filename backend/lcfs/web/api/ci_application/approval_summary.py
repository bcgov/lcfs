"""
The CI application approval summary (#4810).

When the Director approves a CI application, its approval summary is frozen
as a generated document: the portal shows it on the completed application
and users can download it as a PDF. This module collects the merge data and
registers the document type with the document generation module.
"""

from typing import Any, Mapping, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.models.ci_application import CIApplicationStatus
from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatusEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.services.document_generation import DocumentTypeDefinition, document_types
from lcfs.web.api.ci_application.repo import CIApplicationRepository
from lcfs.web.api.user.repo import UserRepository
from lcfs.web.exception.exceptions import DataNotFoundException

APPROVAL_SUMMARY = "ci_application.approval_summary"

# Fuel codes the summary lists. At approval the application's Draft codes
# become Approved (CIApplicationServices._approve_generated_fuel_codes); a
# preview before approval still sees them as Draft.
_LISTED_FUEL_CODE_STATUSES = {
    FuelCodeStatusEnum.Draft.value,
    FuelCodeStatusEnum.Approved.value,
}


def _enum_value(value: Any) -> Any:
    return getattr(value, "value", value)


def _person_name(user: Any) -> Optional[str]:
    if user is None:
        return None
    parts = [
        part.strip()
        for part in (
            getattr(user, "first_name", None),
            getattr(user, "last_name", None),
        )
        if isinstance(part, str) and part.strip()
    ]
    return " ".join(parts) or None


def _location(*parts: Optional[str]) -> Optional[str]:
    present = [part.strip() for part in parts if isinstance(part, str) and part.strip()]
    return ", ".join(present) or None


def _fuel_code_rows(ci_application) -> list[dict[str, Any]]:
    rows = []
    for association in ci_application.generated_fuel_code_associations or []:
        fuel_code = association.fuel_code
        if fuel_code is None:
            continue
        status = _enum_value(
            getattr(getattr(fuel_code, "fuel_code_status", None), "status", None)
        )
        if status not in _LISTED_FUEL_CODE_STATUSES:
            continue
        prefix = fuel_code.fuel_code_prefix.prefix if fuel_code.fuel_code_prefix else ""
        rows.append(
            {
                "code": f"{prefix}{fuel_code.fuel_suffix}",
                "fuel_type": (
                    fuel_code.fuel_type.fuel_type if fuel_code.fuel_type else None
                ),
                "feedstock": fuel_code.feedstock,
                "feedstock_location": fuel_code.feedstock_location,
                "carbon_intensity": fuel_code.carbon_intensity,
                "effective_date": fuel_code.effective_date,
                "expiration_date": fuel_code.expiration_date,
            }
        )
    return rows


async def build_approval_summary_context(
    db: AsyncSession, ci_application_id: int
) -> Mapping[str, Any]:
    """Merge data for the approval summary of one CI application."""
    ci_application = await CIApplicationRepository(db).get_by_id(ci_application_id)
    if ci_application is None:
        raise DataNotFoundException("CI application not found.")

    signed_by = None
    if ci_application.signature_user:
        full_name = await UserRepository(db).get_full_name(
            ci_application.signature_user
        )
        signed_by = (full_name or "").strip() or None

    # During approval, record_decision sets status_id and approval_user_id on
    # the application already in this session; its relationships still hold
    # what was loaded before. Resolve both from their ids.
    status = await db.scalar(
        select(CIApplicationStatus.status).where(
            CIApplicationStatus.ci_application_status_id == ci_application.status_id
        )
    )
    approver = (
        await db.get(UserProfile, ci_application.approval_user_id)
        if ci_application.approval_user_id
        else None
    )

    facility = ci_application.fuel_production_facility
    organization = ci_application.organization
    capacity_unit = _enum_value(ci_application.facility_nameplate_capacity_unit)

    return {
        "application": {
            "id": ci_application.ci_application_id,
            "status": status,
            "submitted_at": ci_application.signature_date_time,
            "signed_by": signed_by,
            "recommended_at": ci_application.recommendation_date,
        },
        "organization": {
            "name": organization.name if organization else None,
        },
        "facility": {
            "name": facility.name if facility else None,
            "location": _location(
                ci_application.facility_city,
                ci_application.facility_province_state,
                ci_application.facility_country,
            ),
            "nameplate_capacity": ci_application.facility_nameplate_capacity,
            "nameplate_capacity_unit": capacity_unit,
        },
        "approval": {
            "approved_at": ci_application.approval_date,
            "director": _person_name(approver),
        },
        "fuel_codes": _fuel_code_rows(ci_application),
    }


def _filename_stem(context: Mapping[str, Any]) -> str:
    return f"LCFS-CI-Approval-Summary-{context['application']['id']}"


approval_summary_definition = document_types.register(
    DocumentTypeDefinition(
        key=APPROVAL_SUMMARY,
        parent_type="ci_application",
        title="Carbon Intensity Application Approval Summary",
        template="ci_application/approval_summary.html.j2",
        build_context=build_approval_summary_context,
        filename_stem=_filename_stem,
    )
)
