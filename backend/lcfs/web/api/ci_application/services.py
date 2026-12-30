"""
Service layer for the Carbon Intensity (CI) application module.

Exposes the full Step 1-5 wizard: application information, proposed fuel
pathways, documents & GHGenius modelling, sign & submit, and government
decision (with the comments thread).
"""

import json
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Set, Tuple

import structlog
from fastapi import Depends, HTTPException, status
from fastapi.exceptions import RequestValidationError
from pydantic.alias_generators import to_camel

from lcfs.db.base import ActionTypeEnum
from lcfs.db.models import UserProfile
from lcfs.db.models.ci_application import (
    CIApplication,
    CIApplicationFuelCodeAssociation,
    Pathway,
    PathwayFeedstockTransportMode,
    PathwayFinishedFuelTransportMode,
    PathwayAdditionalAttribute,
)
from lcfs.db.models.ci_application.CIApplication import (
    CI_DOC_CATEGORY_GHGENIUS_MODEL,
    CI_DOC_CATEGORY_TECHNICAL_REPORT,
)
from lcfs.db.models.fuel.FeedstockFuelTransportMode import FeedstockFuelTransportMode
from lcfs.db.models.fuel.FinishedFuelTransportMode import FinishedFuelTransportMode
from lcfs.db.models.fuel.FuelCodeAdditionalAttribute import FuelCodeAdditionalAttribute
from lcfs.db.models.fuel.FuelCode import FuelCode
from lcfs.db.models.fuel.FuelProductionFacility import FuelProductionFacility
from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatusEnum
from lcfs.db.models.fuel.FuelType import QuantityUnitsEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.services.additional_attributes import (
    copy_additional_attribute_link,
    new_additional_attribute_link,
    resolve_additional_attributes,
    selectable_additional_attributes,
    sync_additional_attribute_links,
)
from lcfs.services.document_generation import (
    DocumentGenerationService,
    DocumentRenderTimeoutError,
    OutputFormat,
    RenderedFile,
    StoredDocumentIntegrityError,
)
from lcfs.services.geocoder.client import Address, BCGeocoderService
from lcfs.services.geocoder.dependency import get_geocoder_service_async
from lcfs.services.fuel_production_facility import sync_fuel_code_contacts
from lcfs.services.s3.schema import FileResponseSchema
from lcfs.utils.dates import to_pacific_date
from lcfs.web.api.base import PaginationRequestSchema, PaginationResponseSchema
from lcfs.web.api.ci_application.approval_summary import APPROVAL_SUMMARY
from lcfs.web.api.ci_application.repo import CIApplicationRepository
from lcfs.web.api.ci_application.schema import (
    AdditionalAttributeSchema,
    AssignedAnalystSchema,
    CIApplicationApprovalSummaryPreviewSchema,
    CIApplicationApprovalSummarySchema,
    CIApplicationAssignmentHistorySchema,
    CIApplicationBaseSchema,
    CIApplicationDecisionSchema,
    CIApplicationRiskAssessmentDraftSchema,
    CIApplicationReturnHistorySchema,
    CIApplicationSchema,
    CIApplicationsListSchema,
    CIApplicationStatusEnum,
    CIApplicationStatusSchema,
    CIApplicationStep1Schema,
    CIApplicationStep2Schema,
    CIApplicationStep3Schema,
    CIApplicationStep4DraftSchema,
    CIApplicationStep4Schema,
    CIApplicationUserSchema,
    CIGeneratedFuelCodeSchema,
    CIGeneratedFuelCodeUpdateSchema,
    CIRiskAssessmentEnum,
    CITableOptionsSchema,
    FuelCodeOptionSchema,
    FuelProductionFacilityCreateSchema,
    FuelProductionFacilitySchema,
    FuelTypeOptionSchema,
    LatestCommentSchema,
    OrganizationInfoSchema,
    PathwayApplicationTypeSchema,
    PathwayChangeLogSchema,
    PathwayFuelCodeTypeSchema,
    PathwayInputSchema,
    PathwaySchema,
)
from lcfs.web.api.fuel_code.repo import FuelCodeRepository
from lcfs.web.api.fuel_code.schema import CoProcessedEnumSchema
from lcfs.web.api.notification.schema import (
    CI_APPLICATION_NOTIFICATION_MAPPER,
    NotificationMessageSchema,
    NotificationRequestSchema,
)
from lcfs.web.api.notification.services import NotificationService
from lcfs.web.api.role.schema import user_has_roles
from lcfs.web.api.user.repo import UserRepository
from lcfs.web.core.decorators import service_handler
from lcfs.web.exception.exceptions import (
    DataNotFoundException,
    ValidationErrorException,
)

# pathway_application_type.type values seeded by the migration
PATHWAY_APPLICATION_TYPE_NEW = "New"
PATHWAY_APPLICATION_TYPE_RENEWAL = "Renewal"

# Step 3 mandatory-upload validation (Technical report + GHGenius model) is
# disabled for the simplified single-upload flow (#4669). The validation logic
# below is retained, not removed — set this to True to re-enable the required
# Technical report / GHGenius upload checks on Step 3 save and on submission.
CI_STEP3_REQUIRE_DOCUMENTS = False

PATHWAY_LOG_FIELDS = [
    "application_type_id",
    "fuel_code_type_id",
    "design_data",
    "operating_data_from",
    "operating_data_to",
    "fuel_code_id",
    "proposed_ci",
    "fuel_type_id",
    "feedstock",
    "feedstock_region",
    "feedstock_transport_mode_details",
    "coproducts",
    "co_processed",
    "finished_fuel_transport_mode_details",
    "additional_attributes",
]

logger = structlog.get_logger(__name__)


def _to_org_info(organization) -> Optional[OrganizationInfoSchema]:
    if organization is None:
        return None
    org_address = getattr(organization, "org_address", None)
    address_line = None
    if org_address is not None:
        address_line = ", ".join(
            filter(
                None,
                [
                    getattr(org_address, "street_address", None),
                    getattr(org_address, "address_other", None),
                    getattr(org_address, "city", None),
                    getattr(org_address, "province_state", None),
                    getattr(org_address, "country", None),
                    getattr(org_address, "postalCode_zipCode", None),
                ],
            )
        )
    return OrganizationInfoSchema(
        organization_id=organization.organization_id,
        name=organization.name,
        operating_name=organization.operating_name,
        email=organization.email,
        phone=organization.phone,
        address_line=address_line or None,
    )


def _to_fuel_code_option(fc: FuelCode) -> FuelCodeOptionSchema:
    """Compose the display string and lift the renewal-relevant fields."""
    prefix = fc.fuel_code_prefix.prefix if fc.fuel_code_prefix else ""
    return FuelCodeOptionSchema(
        fuel_code_id=fc.fuel_code_id,
        fuel_code=f"{prefix}{fc.fuel_suffix}" if prefix else fc.fuel_suffix,
        carbon_intensity=fc.carbon_intensity,
        fuel_type_id=fc.fuel_type_id,
        fuel_type=fc.fuel_type.fuel_type if fc.fuel_type else None,
        feedstock=fc.feedstock,
        feedstock_location=fc.feedstock_location,
        effective_date=fc.effective_date,
        expiration_date=fc.expiration_date,
    )


def _update_facility_from_step1(
    facility: FuelProductionFacility, data: CIApplicationStep1Schema
) -> None:
    for field in ("name", "city", "province_state", "country", "iso"):
        value = getattr(data, f"facility_{field}", None)
        if value is not None:
            setattr(facility, field, value)
    if data.facility_contact_name is not None:
        facility.contact_name = data.facility_contact_name
    if data.facility_contact_email is not None:
        facility.contact_email = str(data.facility_contact_email)
    if data.facility_nameplate_capacity is not None:
        facility.nameplate_capacity = data.facility_nameplate_capacity
    if data.facility_nameplate_capacity_unit is not None:
        facility.nameplate_capacity_unit = QuantityUnitsEnum(
            data.facility_nameplate_capacity_unit
        )

    required_facility_values = (
        facility.city,
        facility.province_state,
        facility.country,
        facility.nameplate_capacity,
        facility.nameplate_capacity_unit,
    )
    if any(value is None for value in required_facility_values):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "The selected facility must have a city/town, province/state, "
                "country, nameplate capacity, and unit of measure."
            ),
        )

    sync_fuel_code_contacts(facility)


def _to_facility_schema(
    facility: FuelProductionFacility,
) -> FuelProductionFacilitySchema:
    return FuelProductionFacilitySchema.model_validate(facility).model_copy(
        update={
            "documents": [
                FileResponseSchema.model_validate(document)
                for document in (getattr(facility, "documents", None) or [])
                if document.deleted_date is None
            ]
        }
    )


def _to_pathway_schema(pathway: Pathway) -> PathwaySchema:
    action_type = getattr(pathway, "action_type", None)
    return PathwaySchema(
        pathway_id=pathway.pathway_id,
        ci_application_id=pathway.ci_application_id,
        fuel_production_facility_id=getattr(
            pathway, "fuel_production_facility_id", None
        ),
        group_uuid=getattr(pathway, "group_uuid", None),
        version=getattr(pathway, "version", None),
        action_type=action_type.value if hasattr(action_type, "value") else action_type,
        application_type_id=pathway.application_type_id,
        application_type=(
            PathwayApplicationTypeSchema.model_validate(pathway.application_type)
            if pathway.application_type
            else None
        ),
        fuel_code_type_id=pathway.fuel_code_type_id,
        fuel_code_type=(
            PathwayFuelCodeTypeSchema.model_validate(pathway.fuel_code_type)
            if pathway.fuel_code_type
            else None
        ),
        design_data=pathway.design_data,
        operating_data_from=pathway.operating_data_from,
        operating_data_to=pathway.operating_data_to,
        fuel_code_id=pathway.fuel_code_id,
        fuel_code=(
            _to_fuel_code_option(pathway.fuel_code) if pathway.fuel_code else None
        ),
        proposed_ci=pathway.proposed_ci,
        fuel_type_id=pathway.fuel_type_id,
        fuel_type=(
            FuelTypeOptionSchema.model_validate(pathway.fuel_type)
            if pathway.fuel_type
            else None
        ),
        feedstock=pathway.feedstock,
        feedstock_region=pathway.feedstock_region,
        feedstock_transport_mode=_transport_mode_details_from_links(
            pathway.feedstock_transport_modes
        ),
        coproducts=pathway.coproducts,
        co_processed=(getattr(pathway, "co_processed", None) or "No"),
        finished_fuel_transport_mode=_transport_mode_details_from_links(
            pathway.finished_fuel_transport_modes
        ),
        additional_attributes=[
            AdditionalAttributeSchema.model_validate(attribute)
            for attribute in _sorted_additional_attributes(
                pathway.additional_attributes
            )
        ],
    )


def _sorted_additional_attributes(links: Any) -> List[Any]:
    """Lookup rows of an association collection, in display order."""
    attributes = [
        link.additional_attribute
        for link in links or []
        if getattr(link, "additional_attribute", None) is not None
    ]
    return sorted(
        attributes,
        key=lambda attribute: (
            (attribute.display_order if attribute.display_order is not None else 999),
            attribute.name or "",
        ),
    )


def _additional_attribute_names(links: Any) -> List[str]:
    return [attribute.name for attribute in _sorted_additional_attributes(links)]


def _co_processed_value(value: Any) -> str:
    value = getattr(value, "value", value)
    return value or CoProcessedEnumSchema.No.value


def _json_value(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    return value


def _transport_mode_name(value: Any) -> Optional[str]:
    if value in (None, ""):
        return None
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, dict):
        return value.get("transportMode") or value.get("transport_mode")
    return getattr(value, "transport_mode", None) or getattr(
        value, "transportMode", None
    )


def _transport_mode_distance(value: Any) -> Optional[int]:
    if isinstance(value, dict):
        distance = value.get("distance")
    else:
        distance = getattr(value, "distance", None)
    if distance in (None, ""):
        return None
    return int(distance)


def _transport_mode_names_from_selection(value: Any) -> List[str]:
    values = value if isinstance(value, list) else [value]
    names = []
    for item in values or []:
        name = _transport_mode_name(item)
        if name:
            names.append(name)
    return list(dict.fromkeys(names))


def _transport_mode_details_from_any(value: Any) -> List[Dict[str, Any]]:
    if isinstance(value, list):
        details = _transport_mode_details_from_selection(value)
        if details:
            return details
        return [
            {"transportMode": name, "distance": None}
            for name in _transport_mode_names_from_selection(value)
        ]
    name = _transport_mode_name(value)
    return [{"transportMode": name, "distance": None}] if name else []


def _transport_mode_details_from_selection(
    value: Any,
) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        return []
    details = []
    for item in value:
        name = _transport_mode_name(item)
        distance = _transport_mode_distance(item)
        if name:
            details.append({"transportMode": name, "distance": distance})
    return details


def _transport_mode_details_from_links(links: Any) -> List[Dict[str, Any]]:
    details = []
    for link in links or []:
        transport_mode = getattr(link, "transport_mode", None)
        mode_name = getattr(transport_mode, "transport_mode", None)
        if mode_name:
            details.append(
                {
                    "transportMode": mode_name,
                    "distance": getattr(link, "distance", None),
                }
            )
    return details


def _transport_mode_names_from_links(links: Any) -> List[str]:
    return [
        detail["transportMode"]
        for detail in _transport_mode_details_from_links(links)
        if detail.get("transportMode")
    ]


def _pathway_snapshot(pathway: Pathway) -> Dict[str, Any]:
    snapshot = {
        "pathway_id": getattr(pathway, "pathway_id", None),
        "pathway_group_uuid": getattr(pathway, "group_uuid", None),
    }
    for field in PATHWAY_LOG_FIELDS:
        if field == "feedstock_transport_mode_details":
            value = _transport_mode_details_from_links(
                pathway.feedstock_transport_modes
            )
        elif field == "finished_fuel_transport_mode_details":
            value = _transport_mode_details_from_links(
                pathway.finished_fuel_transport_modes
            )
        elif field == "co_processed":
            value = _co_processed_value(getattr(pathway, "co_processed", None))
        elif field == "additional_attributes":
            value = _additional_attribute_names(
                getattr(pathway, "additional_attributes", None)
            )
        else:
            value = getattr(pathway, field, None)
        snapshot[field] = _json_value(value)
    return snapshot


def _pathway_input_snapshot(
    row: PathwayInputSchema,
    pathway: Optional[Pathway] = None,
    pathway_group_uuid: Optional[str] = None,
) -> Dict[str, Any]:
    snapshot = {
        "pathway_id": getattr(pathway, "pathway_id", None) or row.pathway_id,
        "pathway_group_uuid": pathway_group_uuid
        or getattr(pathway, "group_uuid", None),
    }
    for field in PATHWAY_LOG_FIELDS:
        if field == "feedstock_transport_mode_details":
            value = _transport_mode_details_from_selection(row.feedstock_transport_mode)
        elif field == "finished_fuel_transport_mode_details":
            value = _transport_mode_details_from_selection(
                row.finished_fuel_transport_mode
            )
        elif field == "co_processed":
            value = _co_processed_value(row.co_processed)
        elif field == "additional_attributes":
            # The row only carries IDs; the pathway built from it has the
            # lookup rows attached.
            value = _additional_attribute_names(
                getattr(pathway, "additional_attributes", None)
            )
        else:
            value = getattr(row, field, None)
        snapshot[field] = _json_value(value)
    return snapshot


def _changed_fields(
    before: Optional[Dict[str, Any]],
    after: Optional[Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    changes: Dict[str, Dict[str, Any]] = {}
    for field in PATHWAY_LOG_FIELDS:
        old_value = before.get(field) if before else None
        new_value = after.get(field) if after else None
        if old_value != new_value:
            changes[field] = {"old": old_value, "new": new_value}
    return changes


def _action_type_value(action_type: Any) -> str:
    return action_type.value if hasattr(action_type, "value") else str(action_type)


def _pathway_changed_at(pathway: Pathway) -> Optional[datetime]:
    action_type = _action_type_value(getattr(pathway, "action_type", "CREATE"))
    if action_type == ActionTypeEnum.CREATE.value:
        return getattr(pathway, "create_date", None)
    return getattr(pathway, "update_date", None) or getattr(
        pathway, "create_date", None
    )


def _pathway_changed_by(pathway: Pathway) -> Optional[str]:
    action_type = _action_type_value(getattr(pathway, "action_type", "CREATE"))
    if action_type == ActionTypeEnum.CREATE.value:
        return getattr(pathway, "create_user", None)
    return getattr(pathway, "update_user", None) or getattr(
        pathway, "create_user", None
    )


def _sorted_pathways(pathways: List[Pathway]) -> List[Pathway]:
    return sorted(
        pathways,
        key=lambda p: (
            getattr(p, "create_date", None) or datetime.min,
            getattr(p, "group_uuid", "") or "",
            getattr(p, "version", 0) or 0,
            getattr(p, "pathway_id", 0) or 0,
        ),
    )


def _latest_active_pathways(pathways: List[Pathway]) -> List[Pathway]:
    latest_by_group: Dict[str, Pathway] = {}
    for pathway in _sorted_pathways(pathways):
        group_uuid = getattr(pathway, "group_uuid", None)
        if not group_uuid:
            continue
        current = latest_by_group.get(group_uuid)
        if current is None or (pathway.version or 0) >= (current.version or 0):
            latest_by_group[group_uuid] = pathway

    if not latest_by_group:
        return sorted(
            [
                pathway
                for pathway in pathways
                if _action_type_value(getattr(pathway, "action_type", "CREATE"))
                != ActionTypeEnum.DELETE.value
            ],
            key=lambda p: getattr(p, "pathway_id", 0) or 0,
        )

    active = [
        pathway
        for pathway in latest_by_group.values()
        if _action_type_value(pathway.action_type) != ActionTypeEnum.DELETE.value
    ]
    return sorted(
        active,
        key=lambda p: (
            getattr(p, "create_date", None) or datetime.min,
            getattr(p, "pathway_id", 0) or 0,
        ),
    )


def _pathway_change_logs_from_versions(
    pathways: List[Pathway],
    original_group_uuids: Optional[Set[str]] = None,
) -> List[PathwayChangeLogSchema]:
    # None = no supplemental edit yet → empty log (hides the toggle).
    # Skip initial CREATE for original-submission pathways so they aren't "Added".
    if original_group_uuids is None:
        return []

    by_group: Dict[str, List[Pathway]] = {}
    for pathway in _sorted_pathways(pathways):
        group_uuid = getattr(pathway, "group_uuid", None)
        if not group_uuid:
            continue
        by_group.setdefault(group_uuid, []).append(pathway)

    logs: List[PathwayChangeLogSchema] = []
    for group_uuid, group_pathways in by_group.items():
        previous_snapshot: Optional[Dict[str, Any]] = None
        for pathway in group_pathways:
            action_type = _action_type_value(pathway.action_type)
            current_snapshot = (
                None
                if action_type == ActionTypeEnum.DELETE.value
                else _pathway_snapshot(pathway)
            )
            comparison_snapshot = (
                None if action_type == ActionTypeEnum.DELETE.value else current_snapshot
            )
            changed_fields = _changed_fields(previous_snapshot, comparison_snapshot)
            is_original_initial_create = (
                previous_snapshot is None and group_uuid in original_group_uuids
            )
            if changed_fields and not is_original_initial_create:
                logs.append(
                    PathwayChangeLogSchema(
                        ci_application_id=pathway.ci_application_id,
                        pathway_id=pathway.pathway_id,
                        pathway_group_uuid=group_uuid,
                        action_type=action_type,
                        changed_at=_pathway_changed_at(pathway),
                        changed_by=_pathway_changed_by(pathway),
                        changed_fields=changed_fields,
                        before_snapshot=previous_snapshot,
                        after_snapshot=current_snapshot,
                    )
                )
            previous_snapshot = _pathway_snapshot(pathway)

    return sorted(
        logs,
        key=lambda log: (
            log.changed_at or datetime.min.replace(tzinfo=timezone.utc),
            log.pathway_id or 0,
        ),
    )


def _generated_validation_message(validation_errors: Dict[str, str]) -> Optional[str]:
    if not validation_errors:
        return None
    if len(validation_errors) == 1:
        field, message = next(iter(validation_errors.items()))
        return f"{field}: {message}"
    return "Fill in the missing required fields."


def _validate_generated_fuel_code_row_values(row: Dict[str, Any]) -> Dict[str, Any]:
    validation_errors: Dict[str, str] = {}
    required_fields = [
        ("prefix_id", "prefixId"),
        ("fuel_suffix", "fuelSuffix"),
        ("carbon_intensity", "carbonIntensity"),
        ("edrms", "edrms"),
        ("company", "company"),
        ("application_date", "applicationDate"),
        ("approval_date", "approvalDate"),
        ("effective_date", "effectiveDate"),
        ("expiration_date", "expirationDate"),
        ("fuel_type_id", "fuelTypeId"),
        ("feedstock", "feedstock"),
        ("feedstock_location", "feedstockLocation"),
        ("feedstock_fuel_transport_mode", "feedstockFuelTransportMode"),
        ("finished_fuel_transport_mode", "finishedFuelTransportMode"),
        ("fuel_production_facility_city", "fuelProductionFacilityCity"),
        (
            "fuel_production_facility_province_state",
            "fuelProductionFacilityProvinceState",
        ),
        (
            "fuel_production_facility_country",
            "fuelProductionFacilityCountry",
        ),
    ]
    for internal_key, frontend_key in required_fields:
        value = row.get(internal_key)
        if value in (None, "", []):
            validation_errors[frontend_key] = "Required."

    if row.get("facility_nameplate_capacity") not in (None, "") and not row.get(
        "facility_nameplate_capacity_unit"
    ):
        validation_errors["facilityNameplateCapacityUnit"] = "Required."
    for internal_key, frontend_key in (
        ("feedstock_fuel_transport_mode", "feedstockFuelTransportMode"),
        ("finished_fuel_transport_mode", "finishedFuelTransportMode"),
    ):
        modes = row.get(internal_key) or []
        if any(
            isinstance(mode, dict)
            and mode.get("transportMode")
            and mode.get("distance") in (None, "")
            for mode in modes
        ):
            validation_errors[frontend_key] = "Distance is required."

    application_date = row.get("application_date")
    approval_date = row.get("approval_date")
    effective_date = row.get("effective_date")
    expiration_date = row.get("expiration_date")

    if application_date and approval_date and application_date >= approval_date:
        validation_errors["applicationDate"] = "Must be before approval date."
        validation_errors["approvalDate"] = "Must be after application date."
    if application_date and expiration_date and application_date >= expiration_date:
        validation_errors["applicationDate"] = "Must be before expiration date."
    if effective_date and application_date and effective_date < application_date:
        validation_errors["effectiveDate"] = "Must be on or after application date."
    if effective_date and expiration_date and effective_date >= expiration_date:
        validation_errors["effectiveDate"] = "Must be before expiration date."
        validation_errors["expirationDate"] = "Must be after effective date."

    row["is_valid"] = not validation_errors
    row["validation_errors"] = validation_errors or None
    row["validation_msg"] = _generated_validation_message(validation_errors)
    return row


def _is_before_application_date(
    effective_date: Optional[date], applied_at: datetime
) -> bool:
    """
    Whether a proposed effective date is earlier than the application date,
    the Pacific calendar date of ``applied_at``. A blank date never is: the
    application date is used in its place.
    """
    return effective_date is not None and effective_date < to_pacific_date(applied_at)


def _add_years(value: date, years: int) -> date:
    try:
        return value.replace(year=value.year + years)
    except ValueError:
        return value.replace(month=2, day=28, year=value.year + years)


def _pathway_fuel_code_duration_years(pathway: Pathway) -> int:
    fuel_code_type = getattr(getattr(pathway, "fuel_code_type", None), "type", "")
    match = re.search(r"(\d+)\s*-\s*year", fuel_code_type or "", re.IGNORECASE)
    if match:
        return int(match.group(1))
    return 1


def _generated_fuel_code_expiration_date(
    pathway: Pathway,
    effective_date: date,
) -> date:
    if getattr(pathway, "operating_data_to", None):
        return pathway.operating_data_to
    duration_years = _pathway_fuel_code_duration_years(pathway)
    return _add_years(effective_date, duration_years) - timedelta(days=1)


def _to_generated_fuel_code_schema(row: Dict[str, Any]) -> CIGeneratedFuelCodeSchema:
    return CIGeneratedFuelCodeSchema.model_validate(row or {})


def _transport_mode_names(
    transport_modes: List[Any], relationship_name: str
) -> List[str]:
    names = []
    for item in transport_modes or []:
        transport_mode = getattr(item, relationship_name, None)
        if transport_mode and getattr(transport_mode, "transport_mode", None):
            names.append(transport_mode.transport_mode)
    return names


def _transport_mode_details(
    transport_modes: List[Any], relationship_name: str
) -> List[Dict[str, Any]]:
    details = []
    for item in transport_modes or []:
        transport_mode = getattr(item, relationship_name, None)
        if transport_mode and getattr(transport_mode, "transport_mode", None):
            details.append(
                {
                    "transportMode": transport_mode.transport_mode,
                    "distance": getattr(item, "distance", None),
                }
            )
    return details


def _generated_fuel_code_row_from_association(
    association: CIApplicationFuelCodeAssociation,
) -> Optional[Dict[str, Any]]:
    fuel_code = getattr(association, "fuel_code", None)
    if not fuel_code:
        return None
    facility = getattr(fuel_code, "fuel_production_facility", None)
    status_value = getattr(getattr(fuel_code, "fuel_code_status", None), "status", None)
    if getattr(status_value, "value", status_value) != FuelCodeStatusEnum.Draft.value:
        return None

    pathway = getattr(association, "pathway", None)
    display_order = association.display_order or 0
    additional_attributes = _sorted_additional_attributes(
        getattr(fuel_code, "additional_attributes", None)
    )
    row = CIGeneratedFuelCodeSchema(
        id=str(fuel_code.fuel_code_id),
        pathway_id=getattr(pathway, "pathway_id", None),
        pathway_label=f"Pathway {display_order}" if display_order else None,
        prefix_id=fuel_code.prefix_id,
        prefix=(
            fuel_code.fuel_code_prefix.prefix if fuel_code.fuel_code_prefix else None
        ),
        fuel_suffix=fuel_code.fuel_suffix,
        carbon_intensity=(
            float(fuel_code.carbon_intensity)
            if fuel_code.carbon_intensity is not None
            else None
        ),
        edrms=fuel_code.edrms,
        company=fuel_code.company,
        contact_name=(facility.contact_name if facility else fuel_code.contact_name),
        contact_email=(facility.contact_email if facility else fuel_code.contact_email),
        application_date=fuel_code.application_date,
        approval_date=fuel_code.approval_date,
        effective_date=fuel_code.effective_date,
        expiration_date=fuel_code.expiration_date,
        fuel_type_id=fuel_code.fuel_type_id,
        feedstock=fuel_code.feedstock,
        feedstock_location=fuel_code.feedstock_location,
        feedstock_misc=fuel_code.feedstock_misc,
        co_processed=fuel_code.co_processed,
        fuel_production_facility_city=fuel_code.fuel_production_facility_city,
        fuel_production_facility_province_state=(
            fuel_code.fuel_production_facility_province_state
        ),
        fuel_production_facility_country=fuel_code.fuel_production_facility_country,
        facility_nameplate_capacity=fuel_code.facility_nameplate_capacity,
        facility_nameplate_capacity_unit=(
            fuel_code.facility_nameplate_capacity_unit.value
            if fuel_code.facility_nameplate_capacity_unit
            else None
        ),
        fuel_production_facility_id=getattr(
            fuel_code, "fuel_production_facility_id", None
        ),
        former_company=fuel_code.former_company,
        notes=fuel_code.notes,
        feedstock_fuel_transport_mode=_transport_mode_details(
            fuel_code.feedstock_fuel_transport_modes,
            "feedstock_fuel_transport_mode",
        ),
        finished_fuel_transport_mode=_transport_mode_details(
            fuel_code.finished_fuel_transport_modes,
            "finished_fuel_transport_mode",
        ),
        additional_attribute_ids=[
            attribute.additional_attribute_id for attribute in additional_attributes
        ],
        additional_attributes=[
            AdditionalAttributeSchema.model_validate(attribute)
            for attribute in additional_attributes
        ],
    ).model_dump(mode="json")
    return _validate_generated_fuel_code_row_values(row)


def _next_local_fuel_suffix(
    candidate: Optional[str], reserved: set[str]
) -> Optional[str]:
    if not candidate:
        return candidate
    next_value = candidate
    while next_value in reserved:
        if "." not in next_value:
            next_value = f"{int(next_value) + 1:03d}.0"
            continue
        main_version, sub_version = next_value.split(".")
        if sub_version == "0":
            next_value = f"{int(main_version) + 1:03d}.0"
        else:
            next_value = f"{int(main_version):03d}.{int(sub_version) + 1}"
    reserved.add(next_value)
    return next_value


def _user_has_any_role(user: UserProfile, role_names: List[RoleEnum]) -> bool:
    return any(user_has_roles(user, [role_name]) for role_name in role_names)


def _to_full_schema(
    ci: CIApplication,
    signature_user_display_name: Optional[str] = None,
    include_assignment_history: bool = False,
    viewer: Optional[UserProfile] = None,
) -> CIApplicationSchema:
    all_pathways = list(getattr(ci, "pathways", None) or [])
    facility = getattr(ci, "fuel_production_facility", None)

    # Group UUIDs present before the first supplemental edit (None if none yet).
    original_group_uuids: Optional[Set[str]] = None
    history_records = getattr(ci, "history_records", None) or []
    supplemental_events = sorted(
        (
            h.ci_application_snapshot
            for h in history_records
            if isinstance(getattr(h, "ci_application_snapshot", None), dict)
            and h.ci_application_snapshot.get("event")
            == "supplemental_pathways_updated"
        ),
        key=lambda e: e.get("changed_at") or "",
    )
    if supplemental_events:
        before_snapshots = supplemental_events[0].get("before") or []
        original_group_uuids = {
            entry.get("pathway_group_uuid")
            for entry in before_snapshots
            if entry.get("pathway_group_uuid")
        }

    return CIApplicationSchema(
        signature_user_display_name=signature_user_display_name,
        ci_application_id=ci.ci_application_id,
        organization_id=ci.organization_id,
        organization=_to_org_info(ci.organization),
        status=CIApplicationStatusSchema.model_validate(ci.ci_application_status),
        fuel_production_facility_id=getattr(ci, "fuel_production_facility_id", None),
        fuel_production_facility=(_to_facility_schema(facility) if facility else None),
        facility_city=ci.facility_city,
        facility_province_state=ci.facility_province_state,
        facility_country=ci.facility_country,
        facility_iso=ci.facility_iso,
        facility_nameplate_capacity=ci.facility_nameplate_capacity,
        facility_nameplate_capacity_unit=(
            ci.facility_nameplate_capacity_unit.value
            if ci.facility_nameplate_capacity_unit
            else None
        ),
        proposed_fuel_code_effective_date=ci.proposed_fuel_code_effective_date,
        pathway_description=ci.pathway_description,
        pathways=[_to_pathway_schema(p) for p in _latest_active_pathways(all_pathways)],
        pathway_supplemental_edit_enabled=bool(
            getattr(ci, "pathway_supplemental_edit_enabled", False)
        ),
        pathway_changes_requested_at=getattr(ci, "pathway_changes_requested_at", None),
        pathway_changes_requested_by=getattr(ci, "pathway_changes_requested_by", None),
        document_upload_enabled=bool(getattr(ci, "document_upload_enabled", False)),
        document_changes_requested_at=getattr(
            ci, "document_changes_requested_at", None
        ),
        document_changes_requested_by=getattr(
            ci, "document_changes_requested_by", None
        ),
        pathway_changelog=[
            history.ci_application_snapshot
            for history in (getattr(ci, "history_records", None) or [])
            if isinstance(history.ci_application_snapshot, dict)
            and history.ci_application_snapshot.get("event")
            in {"pathway_changes_requested", "supplemental_pathways_updated"}
        ],
        pathway_change_logs=_pathway_change_logs_from_versions(
            all_pathways, original_group_uuids
        ),
        generated_fuel_codes=[
            _to_generated_fuel_code_schema(row)
            for row in (
                _generated_fuel_code_row_from_association(association)
                for association in (
                    getattr(ci, "generated_fuel_code_associations", None) or []
                )
            )
            if row
        ],
        documents=[
            FileResponseSchema.model_validate(d).for_viewer(viewer)
            for d in (getattr(ci, "documents", None) or [])
            if d.deleted_date is None
        ],
        supporting_document_other=ci.supporting_document_other,
        consultant_name=ci.consultant_name,
        consultant_company=ci.consultant_company,
        consultant_email=ci.consultant_email,
        signature_user=ci.signature_user,
        signature_date_time=ci.signature_date_time,
        preliminary_risk_assessment=getattr(ci, "preliminary_risk_assessment", None),
        priority_score=getattr(ci, "priority_score", None),
        assigned_analyst=CIApplicationUserSchema.model_validate(
            getattr(ci, "assigned_analyst", None)
        ),
        assignment_history=(
            _assignment_history_from_records(history_records)
            if include_assignment_history
            else None
        ),
        return_history=(
            _return_history_from_records(history_records)
            if include_assignment_history
            else None
        ),
        verification_1_user=CIApplicationUserSchema.model_validate(
            getattr(ci, "verification_1_user", None)
        ),
        verification_1_date=getattr(ci, "verification_1_date", None),
        verification_2_user=CIApplicationUserSchema.model_validate(
            getattr(ci, "verification_2_user", None)
        ),
        verification_2_date=getattr(ci, "verification_2_date", None),
        verification_2_risk_assessment=getattr(
            ci, "verification_2_risk_assessment", None
        ),
        verification_2_priority_score=getattr(
            ci, "verification_2_priority_score", None
        ),
        recommendation_user=CIApplicationUserSchema.model_validate(
            getattr(ci, "recommendation_user", None)
        ),
        recommendation_date=getattr(ci, "recommendation_date", None),
        approval_user=CIApplicationUserSchema.model_validate(
            getattr(ci, "approval_user", None)
        ),
        approval_date=getattr(ci, "approval_date", None),
    )


def _initials(first: Optional[str], last: Optional[str]) -> Optional[str]:
    first_part = (first or "").strip()
    last_part = (last or "").strip()
    if not first_part and not last_part:
        return None
    return f"{first_part[:1]}{last_part[:1]}".upper()


def _user_display_name(user: UserProfile) -> str:
    name_parts = [
        part.strip()
        for part in (
            getattr(user, "first_name", None),
            getattr(user, "last_name", None),
        )
        if isinstance(part, str) and part.strip()
    ]
    username = getattr(user, "keycloak_username", None)
    return " ".join(name_parts) or (
        username if isinstance(username, str) else "Unknown user"
    )


ASSIGNMENT_HISTORY_EVENTS = {
    "analyst_assigned",
    "analyst_reassigned",
    "analyst_unassigned",
}


def _assignment_user_from_snapshot(
    value: Optional[dict],
) -> Optional[CIApplicationUserSchema]:
    if not isinstance(value, dict) or value.get("user_profile_id") is None:
        return None
    return CIApplicationUserSchema(**value)


def _assignment_history_from_records(
    history_records: List,
) -> List[CIApplicationAssignmentHistorySchema]:
    events = []
    for history in history_records:
        snapshot = getattr(history, "ci_application_snapshot", None)
        if (
            not isinstance(snapshot, dict)
            or snapshot.get("event") not in ASSIGNMENT_HISTORY_EVENTS
        ):
            continue
        changed_at = snapshot.get("changed_at") or getattr(history, "create_date", None)
        if not changed_at:
            continue
        events.append(
            CIApplicationAssignmentHistorySchema(
                event=snapshot["event"],
                previous_analyst=_assignment_user_from_snapshot(
                    snapshot.get("previous_analyst")
                ),
                new_analyst=_assignment_user_from_snapshot(snapshot.get("new_analyst")),
                changed_at=changed_at,
                changed_by=snapshot.get("changed_by"),
            )
        )
    return sorted(events, key=lambda event: event.changed_at, reverse=True)


def _return_history_from_records(
    history_records: List,
) -> List[CIApplicationReturnHistorySchema]:
    events = []
    for history in history_records:
        snapshot = getattr(history, "ci_application_snapshot", None)
        if (
            not isinstance(snapshot, dict)
            or snapshot.get("event") != "verification_returned_to_first_verification"
        ):
            continue
        changed_at = snapshot.get("changed_at") or getattr(history, "create_date", None)
        return_reason = (snapshot.get("return_reason") or "").strip()
        if not changed_at or not return_reason:
            continue
        events.append(
            CIApplicationReturnHistorySchema(
                event=snapshot["event"],
                return_reason=return_reason,
                changed_at=changed_at,
                changed_by=snapshot.get("changed_by"),
            )
        )
    return sorted(events, key=lambda event: event.changed_at, reverse=True)


def _assignment_user_snapshot(user) -> Optional[dict]:
    if user is None:
        return None
    return CIApplicationUserSchema.model_validate(user).model_dump(mode="json")


def _assignment_event_name(
    previous_analyst_id: Optional[int], new_analyst_id: Optional[int]
) -> str:
    if previous_analyst_id is None:
        return "analyst_assigned"
    if new_analyst_id is None:
        return "analyst_unassigned"
    return "analyst_reassigned"


def _is_idir_user(user: Optional[UserProfile]) -> bool:
    government_roles = {
        RoleEnum.GOVERNMENT,
        RoleEnum.ADMINISTRATOR,
        RoleEnum.ANALYST,
        RoleEnum.COMPLIANCE_MANAGER,
        RoleEnum.DIRECTOR,
    }
    user_roles = getattr(user, "role_names", []) or []
    return bool(user and government_roles.intersection(user_roles))


def _to_assigned_analyst(user) -> Optional[AssignedAnalystSchema]:
    if user is None:
        return None
    first = getattr(user, "first_name", None)
    last = getattr(user, "last_name", None)
    full = " ".join(p for p in (first, last) if p).strip() or None
    return AssignedAnalystSchema(
        user_profile_id=user.user_profile_id,
        first_name=first,
        last_name=last,
        initials=_initials(first, last),
        full_name=full,
    )


# Medium and High risk applications both go through a second verification;
# only Low risk applications complete after Verification 1 (#4741).
VERIFICATION_2_RISK_LEVELS = frozenset(
    {CIRiskAssessmentEnum.Medium.value, CIRiskAssessmentEnum.High.value}
)


def _requires_verification_2(risk: Optional[str]) -> bool:
    """Whether a preliminary risk assessment requires Verification 2."""
    return risk in VERIFICATION_2_RISK_LEVELS


def _verification_level_from_progress(ci: CIApplication) -> Optional[str]:
    if getattr(ci, "verification_2_date", None):
        return "VX2"
    if getattr(ci, "verification_1_date", None):
        return "VX1"
    return None


def _effective_priority_score(ci: CIApplication) -> Optional[int]:
    verification_2_score = getattr(ci, "verification_2_priority_score", None)
    if verification_2_score is not None:
        return verification_2_score
    return getattr(ci, "priority_score", None)


def _to_list_item(
    ci: CIApplication,
    last_comment_entry: Optional[Tuple] = None,
    include_internal_fields: bool = True,
) -> CIApplicationBaseSchema:
    last_comment: Optional[LatestCommentSchema] = None
    if last_comment_entry is not None:
        comment, full_name = last_comment_entry
        last_comment = LatestCommentSchema(
            comment=comment.comment,
            full_name=full_name or None,
            create_date=comment.create_date,
        )

    return CIApplicationBaseSchema(
        ci_application_id=ci.ci_application_id,
        organization_id=ci.organization_id,
        organization=_to_org_info(ci.organization),
        status=CIApplicationStatusSchema.model_validate(ci.ci_application_status),
        facility_city=ci.facility_city,
        facility_province_state=ci.facility_province_state,
        facility_country=ci.facility_country,
        facility_nameplate_capacity=ci.facility_nameplate_capacity,
        facility_nameplate_capacity_unit=(
            ci.facility_nameplate_capacity_unit.value
            if ci.facility_nameplate_capacity_unit
            else None
        ),
        proposed_fuel_code_effective_date=ci.proposed_fuel_code_effective_date,
        pathway_supplemental_edit_enabled=bool(
            getattr(ci, "pathway_supplemental_edit_enabled", False)
        ),
        document_upload_enabled=bool(getattr(ci, "document_upload_enabled", False)),
        preliminary_risk_assessment=(
            getattr(ci, "preliminary_risk_assessment", None)
            if include_internal_fields
            else None
        ),
        update_date=ci.update_date.isoformat() if ci.update_date else None,
        create_date=ci.create_date.isoformat() if ci.create_date else None,
        assigned_analyst=(
            _to_assigned_analyst(getattr(ci, "assigned_analyst", None))
            if include_internal_fields
            else None
        ),
        last_comment=last_comment if include_internal_fields else None,
        priority_score=(
            _effective_priority_score(ci) if include_internal_fields else None
        ),
        verification_level=(
            _verification_level_from_progress(ci) if include_internal_fields else None
        ),
    )


def _mask_ci_internal_fields(schema: CIApplicationSchema) -> CIApplicationSchema:
    """Remove internal government review details from a supplier response."""
    return schema.model_copy(
        update={
            "preliminary_risk_assessment": None,
            "priority_score": None,
            "assigned_analyst": None,
            "assignment_history": None,
            "return_history": None,
            "verification_1_user": None,
            "verification_1_date": None,
            "verification_2_user": None,
            "verification_2_date": None,
            "verification_2_risk_assessment": None,
            "verification_2_priority_score": None,
            "recommendation_user": None,
            "recommendation_date": None,
            "approval_user": None,
            "approval_date": None,
            "pathway_changes_requested_by": None,
            "document_changes_requested_by": None,
            "pathway_changelog": [
                {**entry, "changed_by": None} for entry in schema.pathway_changelog
            ],
            "pathway_change_logs": [
                entry.model_copy(update={"changed_by": None})
                for entry in schema.pathway_change_logs
            ],
        }
    )


def _format_place_suggestion(place: Address, place_type: str) -> Optional[str]:
    city = (place.city or "").strip()
    province = (place.province or "").strip()
    country = (place.country or "").strip()
    if place_type == "city" and city:
        return f"{city}, {province}, {country}"
    if place_type == "province" and province:
        return f"{province}, {country}" if country else province
    if place_type == "country" and country:
        return country
    return None


class CIApplicationServices:
    def __init__(
        self,
        repo: CIApplicationRepository = Depends(CIApplicationRepository),
        user_repo: UserRepository = Depends(UserRepository),
        fuel_repo: FuelCodeRepository = Depends(FuelCodeRepository),
        geocoder: BCGeocoderService = Depends(get_geocoder_service_async),
        notification_service: NotificationService = Depends(NotificationService),
        document_generation: DocumentGenerationService = Depends(
            DocumentGenerationService
        ),
    ) -> None:
        self.repo = repo
        self.user_repo = user_repo
        self.fuel_repo = fuel_repo
        self.geocoder = geocoder
        self.notification_service = notification_service
        self.document_generation = document_generation

    async def _to_full_schema_with_user(
        self, ci: CIApplication, requesting_user: Optional[UserProfile] = None
    ) -> CIApplicationSchema:
        """Serialize a CI application, resolving the signing-authority's
        Keycloak username to a human display name via the user profile.
        """
        display_name = None
        if ci.signature_user:
            display_name = await self.user_repo.get_full_name(ci.signature_user)
            if display_name:
                display_name = display_name.strip() or None
        schema = _to_full_schema(
            ci,
            signature_user_display_name=display_name,
            include_assignment_history=_is_idir_user(requesting_user),
            viewer=requesting_user,
        )
        if not _is_idir_user(requesting_user):
            schema = _mask_ci_internal_fields(schema)
        return schema

    async def _get_assignment_user(
        self, ci_application: CIApplication, analyst_id: Optional[int]
    ) -> Optional[UserProfile]:
        if analyst_id is None:
            return None
        assigned_analyst = getattr(ci_application, "assigned_analyst", None)
        if (
            assigned_analyst is not None
            and getattr(assigned_analyst, "user_profile_id", None) == analyst_id
        ):
            return assigned_analyst
        return await self.repo.get_user_by_id(analyst_id)

    def _assignment_history_snapshot(
        self,
        previous_analyst_id: Optional[int],
        previous_analyst,
        new_analyst_id: Optional[int],
        new_analyst,
        user: UserProfile,
        changed_at: datetime,
    ) -> dict:
        return {
            "event": _assignment_event_name(previous_analyst_id, new_analyst_id),
            "previous_analyst": _assignment_user_snapshot(previous_analyst),
            "new_analyst": _assignment_user_snapshot(new_analyst),
            "changed_at": changed_at.isoformat(),
            "changed_by": _user_display_name(user),
        }

    async def _send_ci_notification(
        self,
        ci_application: CIApplication,
        event_key: str,
        notification_type: str,
        origin_user_profile_id: Optional[int] = None,
    ) -> None:
        """Send a CI application notification to subscribed users."""
        notification_types = CI_APPLICATION_NOTIFICATION_MAPPER.get(event_key, [])
        if not notification_types:
            return
        message_data = {
            "id": ci_application.ci_application_id,
            "status": (
                ci_application.ci_application_status.status
                if ci_application.ci_application_status
                else None
            ),
            "service": "ciApplication",
            "type": notification_type,
        }
        notification_data = NotificationMessageSchema(
            type=notification_type,
            message=json.dumps(message_data),
            related_organization_id=ci_application.organization_id,
            origin_user_profile_id=origin_user_profile_id,
            related_transaction_id=str(ci_application.ci_application_id),
        )
        try:
            await self.notification_service.send_notification(
                NotificationRequestSchema(
                    notification_types=notification_types,
                    notification_data=notification_data,
                )
            )
        except Exception:
            logger.exception(
                "Failed to send CI application notification",
                ci_application_id=ci_application.ci_application_id,
                event_key=event_key,
            )

    @service_handler
    async def generate_fuel_codes(
        self,
        ci_application: CIApplication,
        user: UserProfile,
    ) -> CIApplicationSchema:
        if not _user_has_any_role(
            user,
            [RoleEnum.ANALYST, RoleEnum.COMPLIANCE_MANAGER, RoleEnum.DIRECTOR],
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only internal users can generate fuel codes.",
            )
        self._require_submitted_workflow(ci_application)
        risk = ci_application.preliminary_risk_assessment
        verification_2_risk = ci_application.verification_2_risk_assessment or risk
        requires_verification_2 = _requires_verification_2(risk)
        can_generate_after_verification_1 = (
            ci_application.verification_1_date and not requires_verification_2
        )
        can_generate_after_verification_2 = (
            ci_application.verification_2_date
            and verification_2_risk
            in {
                CIRiskAssessmentEnum.Low.value,
                CIRiskAssessmentEnum.Medium.value,
                CIRiskAssessmentEnum.High.value,
            }
        )
        if not (can_generate_after_verification_1 or can_generate_after_verification_2):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Required verification steps must be completed first.",
            )
        if self._get_generated_fuel_codes(ci_application):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Fuel codes have already been generated for this application.",
            )

        prefix_map = await self._get_fuel_code_prefix_map()
        draft_status = await self.fuel_repo.get_fuel_status_by_status(
            FuelCodeStatusEnum.Draft
        )
        transport_modes = await self.fuel_repo.get_transport_modes()
        application_date = to_pacific_date(
            ci_application.signature_date_time or datetime.now(timezone.utc)
        )
        effective_date = (
            ci_application.proposed_fuel_code_effective_date or application_date
        )
        reserved_suffixes_by_prefix: Dict[str, set[str]] = {}
        reserved_main_suffixes_by_sequence: Dict[str, set[str]] = {}

        associations: List[CIApplicationFuelCodeAssociation] = []
        current_pathways = _latest_active_pathways(
            list(getattr(ci_application, "pathways", None) or [])
        )
        for index, pathway in enumerate(current_pathways, start=1):
            production_facility = getattr(
                pathway, "fuel_production_facility", None
            ) or getattr(ci_application, "fuel_production_facility", None)
            prefix_id, prefix_name, fuel_suffix = (
                await self._resolve_generated_prefix_and_suffix(
                    pathway,
                    prefix_map,
                    (
                        production_facility.country
                        if production_facility
                        else ci_application.facility_country
                    ),
                    reserved_suffixes_by_prefix,
                )
            )
            if prefix_name:
                source_suffix = getattr(pathway.fuel_code, "fuel_suffix", None)
                is_new_main_number = (
                    not source_suffix
                    or not fuel_suffix
                    or int(source_suffix.split(".", 1)[0])
                    != int(fuel_suffix.split(".", 1)[0])
                )
                if is_new_main_number and prefix_name in {"BCLCF", "C-BCLCF"}:
                    reserved_suffixes = reserved_main_suffixes_by_sequence.setdefault(
                        "BCLCF_SEQUENCE", set()
                    )
                else:
                    reserved_suffixes = reserved_suffixes_by_prefix.setdefault(
                        prefix_name, set()
                    )
                fuel_suffix = _next_local_fuel_suffix(fuel_suffix, reserved_suffixes)
            if not prefix_id or not fuel_suffix:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Unable to reserve a fuel code prefix and suffix.",
                )

            draft_fuel_code = FuelCode(
                fuel_status_id=draft_status.fuel_code_status_id,
                prefix_id=prefix_id,
                fuel_suffix=fuel_suffix,
                carbon_intensity=(
                    Decimal(pathway.proposed_ci)
                    if pathway.proposed_ci is not None
                    else None
                ),
                edrms=getattr(ci_application.organization, "edrms_record", None) or "",
                company=getattr(ci_application.organization, "name", None),
                contact_name=(
                    production_facility.contact_name if production_facility else None
                ),
                contact_email=(
                    production_facility.contact_email if production_facility else None
                ),
                application_date=application_date,
                approval_date=None,
                effective_date=effective_date,
                expiration_date=_generated_fuel_code_expiration_date(
                    pathway, effective_date
                ),
                fuel_type_id=pathway.fuel_type_id,
                feedstock=pathway.feedstock,
                feedstock_location=pathway.feedstock_region,
                co_processed=(
                    pathway.co_processed.value
                    if hasattr(pathway.co_processed, "value")
                    else (pathway.co_processed or "No")
                ),
                fuel_production_facility_city=(
                    production_facility.city
                    if production_facility
                    else ci_application.facility_city
                ),
                fuel_production_facility_province_state=(
                    production_facility.province_state
                    if production_facility
                    else ci_application.facility_province_state
                ),
                fuel_production_facility_country=(
                    production_facility.country
                    if production_facility
                    else ci_application.facility_country
                ),
                facility_nameplate_capacity=(
                    production_facility.nameplate_capacity
                    if production_facility
                    else ci_application.facility_nameplate_capacity
                ),
                facility_nameplate_capacity_unit=(
                    production_facility.nameplate_capacity_unit
                    if production_facility
                    else ci_application.facility_nameplate_capacity_unit
                ),
                organization_id=ci_application.organization_id,
                fuel_production_facility_id=(
                    production_facility.fuel_production_facility_id
                    if production_facility
                    else (
                        getattr(pathway, "fuel_production_facility_id", None)
                        or getattr(ci_application, "fuel_production_facility_id", None)
                    )
                ),
            )
            draft_fuel_code.feedstock_fuel_transport_modes = (
                self._fuel_code_transport_mode_links(
                    _transport_mode_details_from_links(
                        pathway.feedstock_transport_modes
                    ),
                    transport_modes,
                    FeedstockFuelTransportMode,
                )
            )
            draft_fuel_code.finished_fuel_transport_modes = (
                self._fuel_code_transport_mode_links(
                    _transport_mode_details_from_links(
                        pathway.finished_fuel_transport_modes
                    ),
                    transport_modes,
                    FinishedFuelTransportMode,
                )
            )
            draft_fuel_code.additional_attributes = [
                copy_additional_attribute_link(FuelCodeAdditionalAttribute, link)
                for link in pathway.additional_attributes or []
            ]

            created_fuel_code = await self.fuel_repo.create_fuel_code(draft_fuel_code)
            associations.append(
                CIApplicationFuelCodeAssociation(
                    ci_application_id=ci_application.ci_application_id,
                    fuel_code_id=created_fuel_code.fuel_code_id,
                    fuel_code=created_fuel_code,
                    pathway_id=pathway.pathway_id,
                    pathway=pathway,
                    display_order=index,
                )
            )

        ci_application.generated_fuel_code_associations = associations
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)
        await self.repo.add_history(ci_application)

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        return await self._to_full_schema_with_user(ci, user)

    @service_handler
    async def update_generated_fuel_code(
        self,
        ci_application: CIApplication,
        generated_fuel_code_id: str,
        data: CIGeneratedFuelCodeUpdateSchema,
        user: UserProfile,
    ) -> CIGeneratedFuelCodeSchema:
        if not _user_has_any_role(
            user,
            [RoleEnum.ANALYST, RoleEnum.COMPLIANCE_MANAGER, RoleEnum.DIRECTOR],
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only internal users can update generated fuel codes.",
            )
        self._require_submitted_workflow(ci_application)

        association = next(
            (
                item
                for item in (
                    getattr(ci_application, "generated_fuel_code_associations", None)
                    or []
                )
                if str(item.fuel_code_id) == str(generated_fuel_code_id)
            ),
            None,
        )
        if not association or not association.fuel_code:
            raise DataNotFoundException("Generated fuel code not found.")

        fuel_code = association.fuel_code
        updates = data.model_dump(exclude_unset=True)
        feedstock_transport_modes = updates.pop("feedstock_fuel_transport_mode", None)
        finished_transport_modes = updates.pop("finished_fuel_transport_mode", None)
        additional_attribute_ids = updates.pop("additional_attribute_ids", None)
        additional_attributes = (
            resolve_additional_attributes(
                additional_attribute_ids,
                selectable_additional_attributes(
                    await self.fuel_repo.get_additional_attributes(),
                    fuel_code.additional_attributes,
                ),
            )
            if additional_attribute_ids is not None
            else None
        )
        facility = getattr(fuel_code, "fuel_production_facility", None)
        for contact_field in ("contact_name", "contact_email"):
            if contact_field not in updates:
                continue
            contact_value = updates.pop(contact_field)
            if facility:
                setattr(facility, contact_field, contact_value)
                for related_fuel_code in facility.fuel_codes:
                    setattr(related_fuel_code, contact_field, contact_value)
            else:
                setattr(fuel_code, contact_field, contact_value)
        if "facility_nameplate_capacity_unit" in updates:
            unit = updates["facility_nameplate_capacity_unit"]
            updates["facility_nameplate_capacity_unit"] = (
                QuantityUnitsEnum(unit) if unit else None
            )

        # Clearing a required field sends null (the grid's DateEditor emits null
        # on clear). Writing null to a NOT NULL column raises an IntegrityError
        # on flush and surfaces as a 500 (#4653). Reject the clear with a
        # field-level validation error the grid renders inline; genuinely
        # nullable fields fall through and are flagged by the row validator.
        non_nullable_columns = {
            column.name for column in FuelCode.__table__.columns if not column.nullable
        }
        cleared_required = [
            field
            for field, value in updates.items()
            if field in non_nullable_columns and value in (None, "", [])
        ]
        if cleared_required:
            raise ValidationErrorException(
                {
                    "errors": [
                        {
                            "fields": [to_camel(field) for field in cleared_required],
                            "message": "This field is required and cannot be cleared.",
                        }
                    ]
                }
            )

        for field, value in updates.items():
            if hasattr(fuel_code, field):
                setattr(fuel_code, field, value)

        transport_modes = await self.fuel_repo.get_transport_modes()
        if feedstock_transport_modes is not None:
            self._sync_fuel_code_transport_mode_links(
                fuel_code.feedstock_fuel_transport_modes,
                feedstock_transport_modes,
                transport_modes,
                FeedstockFuelTransportMode,
            )
        if finished_transport_modes is not None:
            self._sync_fuel_code_transport_mode_links(
                fuel_code.finished_fuel_transport_modes,
                finished_transport_modes,
                transport_modes,
                FinishedFuelTransportMode,
            )
        if additional_attributes is not None:
            sync_additional_attribute_links(
                fuel_code.additional_attributes,
                additional_attributes,
                FuelCodeAdditionalAttribute,
            )

        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)
        await self.repo.add_history(ci_application)
        updated_ci = await self.repo.get_by_id(ci_application.ci_application_id)
        updated_association = next(
            (
                item
                for item in (
                    getattr(updated_ci, "generated_fuel_code_associations", None) or []
                )
                if str(item.fuel_code_id) == str(generated_fuel_code_id)
            ),
            association,
        )
        row = _generated_fuel_code_row_from_association(updated_association)
        return _to_generated_fuel_code_schema(row)

    def _get_generated_fuel_codes(self, ci_application: CIApplication) -> List[dict]:
        return [
            row
            for row in (
                _generated_fuel_code_row_from_association(association)
                for association in (
                    getattr(ci_application, "generated_fuel_code_associations", None)
                    or []
                )
            )
            if row
        ]

    def _fuel_code_transport_mode_links(
        self,
        selected_modes: Optional[Any],
        transport_modes: List[Any],
        link_model: Any,
    ) -> List[Any]:
        if selected_modes in (None, "", []):
            return []
        links = []
        for mode in _transport_mode_details_from_any(selected_modes):
            matching_transport_mode = next(
                (
                    transport_mode
                    for transport_mode in transport_modes
                    if transport_mode.transport_mode == mode["transportMode"]
                ),
                None,
            )
            if matching_transport_mode:
                links.append(
                    link_model(
                        transport_mode_id=matching_transport_mode.transport_mode_id,
                        distance=mode["distance"],
                    )
                )
        return links

    def _pathway_transport_mode_links(
        self,
        selected_modes: Optional[Any],
        transport_modes: List[Any],
        link_model: Any,
    ) -> List[Any]:
        details = _transport_mode_details_from_selection(selected_modes)
        links = []
        for detail in details:
            if detail["distance"] is None:
                continue
            matching_transport_mode = next(
                (
                    mode
                    for mode in transport_modes
                    if mode.transport_mode == detail["transportMode"]
                ),
                None,
            )
            if matching_transport_mode:
                links.append(
                    link_model(
                        transport_mode_id=matching_transport_mode.transport_mode_id,
                        distance=detail["distance"],
                    )
                )
        return links

    def _sync_fuel_code_transport_mode_links(
        self,
        existing_links: List[Any],
        selected_modes: Optional[Any],
        transport_modes: List[Any],
        link_model: Any,
    ) -> None:
        selected_details = _transport_mode_details_from_any(selected_modes)
        desired_by_id = {
            mode.transport_mode_id: detail.get("distance")
            for detail in selected_details
            for mode in transport_modes
            if mode.transport_mode == detail["transportMode"]
        }
        desired_ids = set(desired_by_id)
        existing_by_id = {
            link.transport_mode_id: link
            for link in existing_links
            if link.transport_mode_id is not None
        }

        existing_links[:] = [
            link for link in existing_links if link.transport_mode_id in desired_ids
        ]

        for transport_mode_id in desired_ids & set(existing_by_id):
            existing_by_id[transport_mode_id].distance = desired_by_id[
                transport_mode_id
            ]

        for transport_mode_id in desired_ids - set(existing_by_id):
            existing_links.append(
                link_model(
                    transport_mode_id=transport_mode_id,
                    distance=desired_by_id[transport_mode_id],
                )
            )

    def _unique_transport_mode_names(self, selected_modes: Optional[Any]) -> List[str]:
        if selected_modes in (None, "", []):
            return []
        if isinstance(selected_modes, list):
            mode_names = _transport_mode_names_from_selection(selected_modes)
        elif isinstance(selected_modes, str):
            mode_names = [m.strip() for m in selected_modes.split(",") if m.strip()]
        else:
            mode_names = _transport_mode_names_from_selection(selected_modes)
        return list(dict.fromkeys(mode_name for mode_name in mode_names if mode_name))

    async def _get_fuel_code_prefix_map(self) -> Dict[str, Any]:
        prefixes = await self.fuel_repo.get_fuel_code_prefixes()
        return {prefix.prefix: prefix for prefix in prefixes}

    async def _resolve_generated_prefix_and_suffix(
        self,
        pathway: Pathway,
        prefix_map: Dict[str, Any],
        facility_country: Optional[str],
        reserved_suffixes_by_prefix: Optional[Dict[str, set[str]]] = None,
    ) -> tuple[Optional[int], Optional[str], Optional[str]]:
        if pathway.fuel_code_id and pathway.fuel_code and pathway.fuel_code.prefix_id:
            prefix_id = pathway.fuel_code.prefix_id
            prefix_name = (
                pathway.fuel_code.fuel_code_prefix.prefix
                if pathway.fuel_code.fuel_code_prefix
                else None
            )
            if not prefix_name:
                prefix_name = next(
                    (
                        name
                        for name, prefix in prefix_map.items()
                        if prefix.fuel_code_prefix_id == prefix_id
                    ),
                    None,
                )
            fuel_suffix = pathway.fuel_code.fuel_suffix if pathway.fuel_code else None
            if prefix_id and fuel_suffix:
                reserved_suffixes = (
                    reserved_suffixes_by_prefix.setdefault(prefix_name, set())
                    if prefix_name and reserved_suffixes_by_prefix is not None
                    else None
                )
                next_suffix = await self.fuel_repo.get_next_available_sub_version_fuel_code_by_prefix(
                    fuel_suffix.split(".")[0],
                    prefix_id,
                    reserved_suffixes=reserved_suffixes,
                )
                return prefix_id, prefix_name, next_suffix

        prefix_name = (
            "C-BCLCF"
            if (facility_country or "").strip().lower() == "canada"
            else "BCLCF"
        )
        prefix = prefix_map.get(prefix_name)
        if not prefix:
            return None, prefix_name, None
        next_suffix = await self.fuel_repo.get_next_available_fuel_code_by_prefix(
            prefix_name
        )
        return prefix.fuel_code_prefix_id, prefix_name, next_suffix

    def _validate_generated_fuel_code_row(self, row: Dict[str, Any]) -> Dict[str, Any]:
        return _validate_generated_fuel_code_row_values(row)

    def _assert_generated_fuel_codes_ready_for_recommendation(
        self, ci_application: CIApplication
    ) -> None:
        generated_rows = self._get_generated_fuel_codes(ci_application)
        invalid_rows = [row for row in generated_rows if not row.get("is_valid", False)]
        if invalid_rows:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Generated fuel codes have missing required fields. "
                    "Complete them before recommendation."
                ),
            )

    # ------------------------------------------------------------------
    # Reference data
    # ------------------------------------------------------------------

    @service_handler
    async def search_facility_location(
        self,
        city: Optional[str] = None,
        province: Optional[str] = None,
        country: Optional[str] = None,
    ) -> List[str]:
        """Facility location typeahead via Nominatim place search."""
        if city:
            place_type, query = "city", city
        elif province:
            place_type, query = "province", province
        elif country:
            place_type, query = "country", country
        else:
            return []

        places = await self.geocoder.search_places(
            query, place_type=place_type, max_results=10
        )
        suggestions = []
        for place in places:
            label = _format_place_suggestion(place, place_type)
            if label:
                suggestions.append(label)
        return suggestions

    @service_handler
    async def search_fuel_code_field_options(self, field: str, query: str) -> List[str]:
        normalized_field = field.strip()
        search_text = (query or "").strip()
        if normalized_field == "feedstock":
            return await self.fuel_repo.get_distinct_feedstocks(search_text)
        if normalized_field == "feedstockLocation":
            return await self.fuel_repo.get_distinct_feedstock_locations(search_text)
        raise ValueError("Invalid FuelCode suggestion field")

    @service_handler
    async def get_table_options(
        self, organization_id: Optional[int] = None
    ) -> CITableOptionsSchema:
        statuses = await self.repo.get_statuses()
        application_types = await self.repo.get_pathway_application_types()
        fuel_code_types = await self.repo.get_pathway_fuel_code_types()
        fuel_types = [
            ft
            for ft in await self.fuel_repo.get_fuel_types()
            if not getattr(ft, "fossil_derived", False)
        ]
        transport_modes = await self.repo.get_transport_modes()
        additional_attributes = await self.repo.get_additional_attributes()
        # Renewal iterations are scoped to the caller's organization for
        # supplier/CI-applicant users; government callers pass None (all).
        fuel_codes = await self.repo.get_approved_fuel_codes(organization_id)

        return CITableOptionsSchema(
            statuses=[CIApplicationStatusSchema.model_validate(s) for s in statuses],
            # Facility nameplate capacity is a physical quantity — use the same
            # units as fuel codes (L, kg, kWh, Gj, m³), not energy densities.
            units_of_measure=[unit.value for unit in QuantityUnitsEnum],
            pathway_application_types=[
                PathwayApplicationTypeSchema.model_validate(t)
                for t in application_types
            ],
            pathway_fuel_code_types=[
                PathwayFuelCodeTypeSchema.model_validate(t) for t in fuel_code_types
            ],
            fuel_types=[
                FuelTypeOptionSchema(
                    fuel_type_id=ft.fuel_type_id, fuel_type=ft.fuel_type
                )
                for ft in fuel_types
            ],
            transport_modes=[tm.transport_mode for tm in transport_modes],
            fuel_codes=[_to_fuel_code_option(fc) for fc in fuel_codes],
            additional_attributes=[
                AdditionalAttributeSchema.model_validate(attribute)
                for attribute in additional_attributes
            ],
        )

    # ------------------------------------------------------------------
    # Listing & retrieval
    # ------------------------------------------------------------------

    @service_handler
    async def list_ci_applications(
        self,
        pagination: PaginationRequestSchema,
        organization_id: Optional[int],
        exclude_draft: bool = False,
        requesting_user: Optional[UserProfile] = None,
    ) -> CIApplicationsListSchema:
        include_internal_fields = _is_idir_user(requesting_user)
        items, total = await self.repo.list_paginated(
            pagination,
            organization_id,
            exclude_draft=exclude_draft,
            include_internal_fields=include_internal_fields,
        )

        latest_comments = (
            await self.repo.get_latest_comments_by_ci_application_ids(
                [ci.ci_application_id for ci in items]
            )
            if items and include_internal_fields
            else {}
        )

        return CIApplicationsListSchema(
            ci_applications=[
                _to_list_item(
                    ci,
                    last_comment_entry=latest_comments.get(ci.ci_application_id),
                    include_internal_fields=include_internal_fields,
                )
                for ci in items
            ],
            pagination=PaginationResponseSchema(
                total=total,
                page=pagination.page,
                size=pagination.size,
                total_pages=self.repo.total_pages(total, pagination.size),
            ),
        )

    @service_handler
    async def get_ci_application(
        self,
        ci_application_id: int,
        requesting_user: Optional[UserProfile] = None,
    ) -> CIApplicationSchema:
        ci = await self.repo.get_by_id(ci_application_id)
        if not ci:
            raise DataNotFoundException("CI application not found.")
        return await self._to_full_schema_with_user(ci, requesting_user)

    async def _validate_analyst_eligibility(
        self, assigned_analyst_id: int
    ) -> UserProfile:
        assigned_analyst = await self.repo.get_user_by_id(assigned_analyst_id)
        if not assigned_analyst:
            raise DataNotFoundException("Assigned analyst not found.")

        role_names = [user_role.role.name for user_role in assigned_analyst.user_roles]
        is_idir_user = assigned_analyst.organization_id is None
        if (
            RoleEnum.ANALYST not in role_names
            or not is_idir_user
            or not assigned_analyst.is_active
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assigned user must be an active IDIR analyst.",
            )
        return assigned_analyst

    @service_handler
    async def get_available_analysts(self) -> List[CIApplicationUserSchema]:
        analysts = await self.repo.get_active_idir_analysts()
        return [CIApplicationUserSchema.model_validate(analyst) for analyst in analysts]

    @service_handler
    async def assign_analyst_to_application(
        self,
        ci_application: CIApplication,
        assigned_analyst_id: Optional[int],
        user: UserProfile,
    ) -> CIApplicationSchema:
        if (
            ci_application.ci_application_status.status
            == CIApplicationStatusEnum.Withdrawn.value
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Workflow actions cannot be recorded on Withdrawn applications.",
            )

        previous_analyst_id = getattr(ci_application, "assigned_analyst_id", None)
        if previous_analyst_id == assigned_analyst_id:
            return await self._to_full_schema_with_user(ci_application, user)

        previous_analyst = await self._get_assignment_user(
            ci_application, previous_analyst_id
        )
        new_analyst = None
        if assigned_analyst_id:
            new_analyst = await self._validate_analyst_eligibility(assigned_analyst_id)

        ci_application.assigned_analyst_id = assigned_analyst_id
        ci_application.assigned_analyst = new_analyst
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)
        await self.repo.add_history(
            ci_application,
            snapshot=self._assignment_history_snapshot(
                previous_analyst_id,
                previous_analyst,
                assigned_analyst_id,
                new_analyst,
                user,
                datetime.now(timezone.utc),
            ),
        )

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        return await self._to_full_schema_with_user(ci, user)

    @service_handler
    async def update_risk_assessment_draft(
        self,
        ci_application: CIApplication,
        data: CIApplicationRiskAssessmentDraftSchema,
        user: UserProfile,
    ) -> CIApplicationSchema:
        self._require_submitted_workflow(ci_application)
        self._require_editable_risk_assessment_draft(ci_application)

        risk_value = (
            data.preliminary_risk_assessment.value
            if data.preliminary_risk_assessment is not None
            else None
        )
        editing_verification_2 = bool(
            ci_application.verification_1_date
            and not ci_application.verification_2_date
        )
        if editing_verification_2:
            ci_application.verification_2_risk_assessment = risk_value
            ci_application.verification_2_priority_score = data.priority_score
        else:
            ci_application.preliminary_risk_assessment = risk_value
            ci_application.priority_score = data.priority_score

        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        return await self._to_full_schema_with_user(ci, user)

    @service_handler
    async def complete_verification_1(
        self,
        ci_application: CIApplication,
        risk_assessment: CIRiskAssessmentEnum,
        priority_score: Optional[int],
        user: UserProfile,
    ) -> CIApplicationSchema:
        self._require_submitted_workflow(ci_application)
        self._validate_priority_score(priority_score)
        previous_analyst_id = getattr(ci_application, "assigned_analyst_id", None)
        previous_analyst = await self._get_assignment_user(
            ci_application, previous_analyst_id
        )
        ci_application.preliminary_risk_assessment = risk_assessment.value
        ci_application.priority_score = priority_score
        ci_application.verification_1_user_id = user.user_profile_id
        ci_application.verification_1_date = datetime.now(timezone.utc)
        ci_application.assigned_analyst_id = None
        ci_application.assigned_analyst = None
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)
        await self.repo.add_history(
            ci_application,
            snapshot=(
                self._assignment_history_snapshot(
                    previous_analyst_id,
                    previous_analyst,
                    None,
                    None,
                    user,
                    datetime.now(timezone.utc),
                )
                if previous_analyst_id is not None
                else None
            ),
        )

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        return await self._to_full_schema_with_user(ci, user)

    @service_handler
    async def complete_verification_2(
        self,
        ci_application: CIApplication,
        risk_assessment: Optional[CIRiskAssessmentEnum],
        priority_score: Optional[int],
        user: UserProfile,
    ) -> CIApplicationSchema:
        self._require_submitted_workflow(ci_application)
        self._validate_priority_score(priority_score)
        if not _requires_verification_2(ci_application.preliminary_risk_assessment):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Verification 2 is only required for Medium and High risk "
                    "applications."
                ),
            )
        if not ci_application.verification_1_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Verification 1 must be completed first.",
            )

        previous_analyst_id = getattr(ci_application, "assigned_analyst_id", None)
        previous_analyst = await self._get_assignment_user(
            ci_application, previous_analyst_id
        )

        ci_application.verification_2_risk_assessment = (
            risk_assessment.value
            if risk_assessment is not None
            else ci_application.preliminary_risk_assessment
        )
        ci_application.verification_2_priority_score = (
            priority_score
            if priority_score is not None
            else ci_application.priority_score
        )
        ci_application.verification_2_user_id = user.user_profile_id
        ci_application.verification_2_date = datetime.now(timezone.utc)
        ci_application.assigned_analyst_id = None
        ci_application.assigned_analyst = None
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)
        await self.repo.add_history(
            ci_application,
            snapshot=(
                self._assignment_history_snapshot(
                    previous_analyst_id,
                    previous_analyst,
                    None,
                    None,
                    user,
                    datetime.now(timezone.utc),
                )
                if previous_analyst_id is not None
                else None
            ),
        )

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        return await self._to_full_schema_with_user(ci, user)

    @service_handler
    async def recommend_to_director(
        self,
        ci_application: CIApplication,
        user: UserProfile,
    ) -> CIApplicationSchema:
        if not _user_has_any_role(
            user,
            [RoleEnum.ANALYST, RoleEnum.COMPLIANCE_MANAGER, RoleEnum.DIRECTOR],
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Only analysts, compliance managers, and directors can "
                    "recommend CI applications to directors."
                ),
            )
        self._require_submitted_workflow(ci_application)
        risk = ci_application.preliminary_risk_assessment
        requires_verification_2 = _requires_verification_2(risk)
        if not ci_application.verification_1_date or (
            requires_verification_2 and not ci_application.verification_2_date
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Required verification steps must be completed first.",
            )
        self._assert_generated_fuel_codes_ready_for_recommendation(ci_application)

        ci_application.recommendation_user_id = user.user_profile_id
        ci_application.recommendation_date = datetime.now(timezone.utc)
        recommended_status = await self.repo.get_status_by_name(
            CIApplicationStatusEnum.Recommended.value
        )
        if not recommended_status:
            raise DataNotFoundException(
                f"Status '{CIApplicationStatusEnum.Recommended.value}' is not configured."
            )
        ci_application.status_id = recommended_status.ci_application_status_id
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)
        await self.repo.add_history(ci_application)

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        await self._send_ci_notification(
            ci,
            "analyst_recommendation",
            "CI Application Recommended",
            origin_user_profile_id=user.user_profile_id,
        )
        return await self._to_full_schema_with_user(ci, user)

    def _validate_priority_score(self, priority_score: Optional[int]) -> None:
        if (
            not isinstance(priority_score, int)
            or isinstance(priority_score, bool)
            or priority_score < 1
            or priority_score > 999
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Priority score is required and must be a whole number from 1 to 999.",
            )

    def _require_editable_risk_assessment_draft(
        self, ci_application: CIApplication
    ) -> None:
        """Autosave is only valid while a verification panel is still open.

        Status stays Submitted after Verification 1/2, so a status-only check
        would let a later PUT overwrite the completed verification record.
        """
        if getattr(ci_application, "verification_2_date", None):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Risk assessment cannot be changed after verification is complete.",
            )
        if getattr(
            ci_application, "verification_1_date", None
        ) and not _requires_verification_2(
            getattr(ci_application, "preliminary_risk_assessment", None)
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Risk assessment cannot be changed after verification is complete.",
            )

    def _require_submitted_workflow(self, ci_application: CIApplication) -> None:
        if (
            ci_application.ci_application_status.status
            != CIApplicationStatusEnum.Submitted.value
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Workflow actions can only be recorded on Submitted applications.",
            )

    def _require_draft(self, ci_application: CIApplication, action: str) -> None:
        """Once submitted, the application belongs to the review: the
        applicant can no longer edit or delete it."""
        if (
            ci_application.ci_application_status.status
            != CIApplicationStatusEnum.Draft.value
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Only Draft applications can be {action}.",
            )

    def _reset_government_workflow_review(self, ci_application: CIApplication) -> None:
        if ci_application.verification_2_risk_assessment is not None:
            ci_application.preliminary_risk_assessment = (
                ci_application.verification_2_risk_assessment
            )
        if ci_application.verification_2_priority_score is not None:
            ci_application.priority_score = ci_application.verification_2_priority_score
        ci_application.verification_1_user_id = None
        ci_application.verification_1_date = None
        ci_application.verification_2_user_id = None
        ci_application.verification_2_date = None
        ci_application.verification_2_risk_assessment = None
        ci_application.verification_2_priority_score = None
        ci_application.recommendation_user_id = None
        ci_application.recommendation_date = None

    # ------------------------------------------------------------------
    # Step 1 — create / update / delete draft
    # ------------------------------------------------------------------

    def _require_current_effective_date(self, data: CIApplicationStep1Schema) -> None:
        """A draft is submitted today at the earliest, so a proposed effective
        date before today could never be on or after its application date."""
        if _is_before_application_date(
            data.proposed_fuel_code_effective_date, datetime.now(timezone.utc)
        ):
            raise RequestValidationError(
                [
                    {
                        "loc": ("proposedFuelCodeEffectiveDate",),
                        "msg": "The effective date cannot be earlier than today's date.",
                        "type": "value_error",
                    }
                ]
            )

    async def _resolve_step1_facility(
        self,
        organization_id: int,
        data: CIApplicationStep1Schema,
        user: UserProfile,
    ) -> Optional[FuelProductionFacility]:
        """
        Selecting an existing facility (always scoped to the caller's
        organization) syncs its details from Step 1; typing a new facility
        name creates one for the organization inline.
        """
        if data.fuel_production_facility_id:
            facility = await self.repo.get_facility_for_organization(
                data.fuel_production_facility_id, organization_id
            )
            if not facility:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Fuel production facility not found for this organization.",
                )
            _update_facility_from_step1(facility, data)
            return facility

        if not data.facility_name:
            return None

        facility = FuelProductionFacility(
            organization_id=organization_id,
            name=data.facility_name,
            city=data.facility_city,
            province_state=data.facility_province_state,
            country=data.facility_country,
            iso=data.facility_iso,
            nameplate_capacity=data.facility_nameplate_capacity,
            nameplate_capacity_unit=QuantityUnitsEnum(
                data.facility_nameplate_capacity_unit
            ),
            contact_name=data.facility_contact_name,
            contact_email=(
                str(data.facility_contact_email)
                if data.facility_contact_email
                else None
            ),
            create_user=user.keycloak_username,
            update_user=user.keycloak_username,
        )
        return await self.repo.create_facility(facility)

    @service_handler
    async def create_draft(
        self,
        organization_id: int,
        data: CIApplicationStep1Schema,
        user: UserProfile,
    ) -> CIApplicationSchema:
        self._require_current_effective_date(data)
        draft_status = await self.repo.get_status_by_name(
            CIApplicationStatusEnum.Draft.value
        )
        if not draft_status:
            raise DataNotFoundException("Draft status is not configured.")

        facility = await self._resolve_step1_facility(organization_id, data, user)

        ci = CIApplication(
            status_id=draft_status.ci_application_status_id,
            organization_id=organization_id,
            fuel_production_facility_id=(
                facility.fuel_production_facility_id if facility else None
            ),
            fuel_production_facility=facility,
            facility_city=facility.city if facility else data.facility_city,
            facility_province_state=(
                facility.province_state if facility else data.facility_province_state
            ),
            facility_country=facility.country if facility else data.facility_country,
            facility_iso=facility.iso if facility else data.facility_iso,
            facility_nameplate_capacity=(
                facility.nameplate_capacity
                if facility
                else data.facility_nameplate_capacity
            ),
            facility_nameplate_capacity_unit=QuantityUnitsEnum(
                facility.nameplate_capacity_unit
                if facility
                else data.facility_nameplate_capacity_unit
            ),
            proposed_fuel_code_effective_date=data.proposed_fuel_code_effective_date,
            group_uuid=str(uuid.uuid4()),
            version=0,
            action_type=ActionTypeEnum.CREATE,
            create_user=user.keycloak_username,
            update_user=user.keycloak_username,
        )
        ci = await self.repo.create(ci)
        await self.repo.add_history(ci)
        # Reload with all relationships needed for the response.
        ci = await self.repo.get_by_id(ci.ci_application_id)
        return await self._to_full_schema_with_user(ci, user)

    @service_handler
    async def update_step1(
        self,
        ci_application: CIApplication,
        data: CIApplicationStep1Schema,
        user: UserProfile,
    ) -> CIApplicationSchema:
        self._require_draft(ci_application, "edited")
        self._require_current_effective_date(data)
        facility = await self._resolve_step1_facility(
            ci_application.organization_id, data, user
        )

        ci_application.fuel_production_facility_id = (
            facility.fuel_production_facility_id if facility else None
        )
        # Assign the relationship too: the already-loaded facility would
        # otherwise stay stale on the identity-mapped application and be
        # returned in the response after the save.
        ci_application.fuel_production_facility = facility
        ci_application.facility_city = facility.city if facility else data.facility_city
        ci_application.facility_province_state = (
            facility.province_state if facility else data.facility_province_state
        )
        ci_application.facility_country = (
            facility.country if facility else data.facility_country
        )
        ci_application.facility_iso = facility.iso if facility else data.facility_iso
        ci_application.facility_nameplate_capacity = (
            facility.nameplate_capacity
            if facility
            else data.facility_nameplate_capacity
        )
        ci_application.facility_nameplate_capacity_unit = QuantityUnitsEnum(
            facility.nameplate_capacity_unit
            if facility
            else data.facility_nameplate_capacity_unit
        )
        for pathway in _latest_active_pathways(
            list(getattr(ci_application, "pathways", None) or [])
        ):
            pathway.fuel_production_facility_id = (
                facility.fuel_production_facility_id if facility else None
            )
        ci_application.proposed_fuel_code_effective_date = (
            data.proposed_fuel_code_effective_date
        )
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE

        ci_application = await self.repo.update(ci_application)
        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        return await self._to_full_schema_with_user(ci, user)

    @service_handler
    async def get_facilities(
        self, organization_id: int
    ) -> List[FuelProductionFacilitySchema]:
        facilities = await self.repo.get_facilities_for_organization(organization_id)
        return [_to_facility_schema(facility) for facility in facilities]

    @service_handler
    async def create_facility(
        self,
        organization_id: int,
        data: FuelProductionFacilityCreateSchema,
        user: UserProfile,
    ) -> FuelProductionFacilitySchema:
        facility = FuelProductionFacility(
            organization_id=organization_id,
            name=data.name,
            city=data.city,
            province_state=data.province_state,
            country=data.country,
            iso=data.iso,
            nameplate_capacity=data.nameplate_capacity,
            nameplate_capacity_unit=QuantityUnitsEnum(data.nameplate_capacity_unit),
            contact_name=data.contact_name,
            contact_email=str(data.contact_email) if data.contact_email else None,
            create_user=user.keycloak_username,
            update_user=user.keycloak_username,
        )
        facility = await self.repo.create_facility(facility)
        return _to_facility_schema(facility)

    @service_handler
    async def delete_draft(self, ci_application: CIApplication) -> None:
        self._require_draft(ci_application, "deleted")
        await self.repo.delete(ci_application)

    # ------------------------------------------------------------------
    # Step 2 — Proposed fuel pathways
    # ------------------------------------------------------------------

    async def _validate_step2_payload(
        self,
        data: CIApplicationStep2Schema,
        organization_id: Optional[int] = None,
    ) -> dict:
        """
        Cross-row validation of Step 2:
          - referenced application_type / fuel_code_type ids must exist;
          - Renewal rows require an existing approved fuel_code_id;
          - New rows must NOT carry a fuel_code_id (the column is
            disabled in the UI; reject defensively in case someone bypasses);
          - Every fuel_type_id and fuel_code_id referenced must exist.

        Returns a dict of lookups keyed by id so the caller can avoid
        re-querying when materialising ORM rows.
        """
        application_types = {
            t.pathway_application_type_id: t
            for t in await self.repo.get_pathway_application_types()
        }
        fuel_code_types = {
            t.pathway_fuel_code_type_id: t
            for t in await self.repo.get_pathway_fuel_code_types()
        }
        fuel_types = {ft.fuel_type_id for ft in await self.repo.get_fuel_types()}
        additional_attributes = {
            attribute.additional_attribute_id: attribute
            for attribute in await self.repo.get_additional_attributes()
        }

        referenced_fuel_code_ids = [
            row.fuel_code_id for row in data.pathways if row.fuel_code_id is not None
        ]
        fuel_codes = {
            fc.fuel_code_id: fc
            for fc in await self.repo.get_fuel_codes_by_ids(referenced_fuel_code_ids)
        }

        for index, row in enumerate(data.pathways, start=1):
            invalid_attribute_ids = sorted(
                set(row.additional_attribute_ids) - set(additional_attributes)
            )
            if invalid_attribute_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Row {index}: invalid additional attribute.",
                )
            if row.application_type_id not in application_types:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Row {index}: invalid application type.",
                )
            if row.fuel_code_type_id not in fuel_code_types:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Row {index}: invalid fuel code type.",
                )
            if row.fuel_type_id not in fuel_types:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Row {index}: invalid fuel type.",
                )

            type_name = application_types[row.application_type_id].type
            if type_name == PATHWAY_APPLICATION_TYPE_RENEWAL:
                if row.fuel_code_id is None:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Row {index}: Renewal pathways require a "
                            "fuel code iteration."
                        ),
                    )
                if row.fuel_code_id not in fuel_codes:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Row {index}: invalid fuel code iteration.",
                    )
                # Renewals must reference a fuel code owned by the
                # application's organization.
                if (
                    organization_id is not None
                    and fuel_codes[row.fuel_code_id].organization_id != organization_id
                ):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail=(
                            f"Row {index}: the selected fuel code iteration "
                            "belongs to another organization."
                        ),
                    )
            else:
                # New (or any other non-Renewal) row must not reference a fuel code.
                if row.fuel_code_id is not None:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Row {index}: New pathways must not reference "
                            "an existing fuel code."
                        ),
                    )

        return {
            "application_types": application_types,
            "fuel_code_types": fuel_code_types,
            "fuel_codes": fuel_codes,
            "additional_attributes": additional_attributes,
        }

    @service_handler
    async def update_step2(
        self,
        ci_application: CIApplication,
        data: CIApplicationStep2Schema,
        user: UserProfile,
    ) -> CIApplicationSchema:
        current_status = ci_application.ci_application_status.status
        is_supplemental_edit = (
            current_status == CIApplicationStatusEnum.Submitted.value
            and bool(
                getattr(ci_application, "pathway_supplemental_edit_enabled", False)
            )
        )
        if (
            current_status != CIApplicationStatusEnum.Draft.value
            and not is_supplemental_edit
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Pathways can only be edited on Draft applications or when "
                    "supplemental pathway editing has been requested."
                ),
            )

        lookups = await self._validate_step2_payload(
            data, ci_application.organization_id
        )
        additional_attributes_by_id = lookups["additional_attributes"]
        previous_pathway_entities = (
            _latest_active_pathways(list(ci_application.pathways or []))
            if is_supplemental_edit
            else []
        )
        previous_by_id = {
            pathway.pathway_id: pathway
            for pathway in previous_pathway_entities
            if getattr(pathway, "pathway_id", None) is not None
        }
        previous_pathways = (
            [_pathway_snapshot(pathway) for pathway in previous_pathway_entities]
            if is_supplemental_edit
            else []
        )
        supplemental_changed_at = (
            datetime.now(timezone.utc) if is_supplemental_edit else None
        )
        transport_modes = await self.repo.get_transport_modes()

        new_rows: List[Pathway] = []
        for row in data.pathways:
            previous = (
                previous_by_id.get(row.pathway_id) if is_supplemental_edit else None
            )
            pathway = Pathway(
                application_type_id=row.application_type_id,
                fuel_code_type_id=row.fuel_code_type_id,
                design_data=row.design_data,
                operating_data_from=row.operating_data_from,
                operating_data_to=row.operating_data_to,
                fuel_code_id=row.fuel_code_id,
                fuel_production_facility_id=(
                    getattr(ci_application, "fuel_production_facility_id", None)
                    or (
                        getattr(previous, "fuel_production_facility_id", None)
                        if previous
                        else None
                    )
                ),
                proposed_ci=row.proposed_ci,
                fuel_type_id=row.fuel_type_id,
                feedstock=row.feedstock,
                feedstock_region=row.feedstock_region,
                coproducts=row.coproducts,
                co_processed=row.co_processed.value,
                group_uuid=previous.group_uuid if previous else str(uuid.uuid4()),
                version=((previous.version or 0) + 1) if previous else 0,
                action_type=(
                    ActionTypeEnum.UPDATE if previous else ActionTypeEnum.CREATE
                ),
                create_user=(
                    previous.create_user
                    if previous and getattr(previous, "create_user", None)
                    else user.keycloak_username
                ),
                update_user=user.keycloak_username,
            )
            pathway.feedstock_transport_modes = self._pathway_transport_mode_links(
                row.feedstock_transport_mode,
                transport_modes,
                PathwayFeedstockTransportMode,
            )
            pathway.finished_fuel_transport_modes = self._pathway_transport_mode_links(
                row.finished_fuel_transport_mode,
                transport_modes,
                PathwayFinishedFuelTransportMode,
            )
            pathway.additional_attributes = [
                new_additional_attribute_link(
                    PathwayAdditionalAttribute,
                    additional_attributes_by_id[attribute_id],
                )
                for attribute_id in dict.fromkeys(row.additional_attribute_ids)
            ]
            if supplemental_changed_at:
                pathway.update_date = supplemental_changed_at
            if previous and getattr(previous, "create_date", None):
                pathway.create_date = previous.create_date
            new_rows.append(pathway)

        submitted_pathway_ids = {
            row.pathway_id for row in data.pathways if row.pathway_id is not None
        }
        delete_rows: List[Pathway] = []
        if is_supplemental_edit:
            for previous in previous_pathway_entities:
                if previous.pathway_id in submitted_pathway_ids:
                    continue
                pathway = Pathway(
                    application_type_id=previous.application_type_id,
                    fuel_code_type_id=previous.fuel_code_type_id,
                    design_data=previous.design_data,
                    operating_data_from=previous.operating_data_from,
                    operating_data_to=previous.operating_data_to,
                    fuel_code_id=previous.fuel_code_id,
                    fuel_production_facility_id=getattr(
                        previous, "fuel_production_facility_id", None
                    ),
                    proposed_ci=previous.proposed_ci,
                    fuel_type_id=previous.fuel_type_id,
                    feedstock=previous.feedstock,
                    feedstock_region=previous.feedstock_region,
                    coproducts=previous.coproducts,
                    co_processed=(getattr(previous, "co_processed", None) or "No"),
                    group_uuid=previous.group_uuid,
                    version=(previous.version or 0) + 1,
                    action_type=ActionTypeEnum.DELETE,
                    create_user=(
                        previous.create_user
                        if getattr(previous, "create_user", None)
                        else user.keycloak_username
                    ),
                    update_user=user.keycloak_username,
                )
                pathway.feedstock_transport_modes = [
                    PathwayFeedstockTransportMode(
                        transport_mode_id=link.transport_mode_id,
                        distance=link.distance,
                    )
                    for link in previous.feedstock_transport_modes or []
                ]
                pathway.finished_fuel_transport_modes = [
                    PathwayFinishedFuelTransportMode(
                        transport_mode_id=link.transport_mode_id,
                        distance=link.distance,
                    )
                    for link in previous.finished_fuel_transport_modes or []
                ]
                pathway.additional_attributes = [
                    copy_additional_attribute_link(PathwayAdditionalAttribute, link)
                    for link in previous.additional_attributes or []
                ]
                if supplemental_changed_at:
                    pathway.update_date = supplemental_changed_at
                if getattr(previous, "create_date", None):
                    pathway.create_date = previous.create_date
                delete_rows.append(pathway)

        await self.repo.replace_pathways(
            ci_application.ci_application_id,
            [*new_rows, *delete_rows],
            preserve_history=is_supplemental_edit,
        )

        ci_application.pathway_description = data.pathway_description
        if is_supplemental_edit:
            ci_application.pathway_supplemental_edit_enabled = False
            ci_application.pathway_changes_requested_at = None
            ci_application.pathway_changes_requested_by = None
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)

        # `replace_pathways` mutates the DB via a raw DELETE + db.add() pair
        # without touching `ci_application.pathways`. The collection on the
        # session-cached parent is therefore stale; re-querying via the
        # identity map won't refresh an already-loaded relationship. Force a
        # refresh so the response reflects what's actually in the database.
        await self.repo.refresh_pathways(ci_application)
        if is_supplemental_edit:
            await self.repo.add_history(
                ci_application,
                snapshot={
                    "event": "supplemental_pathways_updated",
                    "changed_at": supplemental_changed_at.isoformat(),
                    "changed_by": user.keycloak_username,
                    "before": previous_pathways,
                    "after": [
                        _pathway_input_snapshot(row, pathway, pathway.group_uuid)
                        for row, pathway in zip(data.pathways, new_rows)
                    ],
                },
            )

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        if is_supplemental_edit:
            await self._send_ci_notification(
                ci,
                "applicant_activity",
                "CI Application Additional Information Provided",
                origin_user_profile_id=user.user_profile_id,
            )
        return await self._to_full_schema_with_user(ci, user)

    @service_handler
    async def request_pathway_changes(
        self,
        ci_application: CIApplication,
        user: UserProfile,
    ) -> CIApplicationSchema:
        if not _user_has_any_role(
            user,
            [RoleEnum.ANALYST, RoleEnum.COMPLIANCE_MANAGER, RoleEnum.DIRECTOR],
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only internal users can request pathway changes.",
            )
        self._require_submitted_workflow(ci_application)

        requested_at = datetime.now(timezone.utc)
        self._reset_government_workflow_review(ci_application)
        ci_application.pathway_supplemental_edit_enabled = True
        ci_application.pathway_changes_requested_at = requested_at
        ci_application.pathway_changes_requested_by = user.keycloak_username
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)
        await self.repo.add_history(
            ci_application,
            snapshot={
                "event": "pathway_changes_requested",
                "changed_at": requested_at.isoformat(),
                "changed_by": user.keycloak_username,
            },
        )

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        await self._send_ci_notification(
            ci,
            "government_action",
            "CI Application Changes Requested",
            origin_user_profile_id=user.user_profile_id,
        )
        return await self._to_full_schema_with_user(ci, user)

    @service_handler
    async def request_documentation(
        self,
        ci_application: CIApplication,
        user: UserProfile,
    ) -> CIApplicationSchema:
        """Open additional-document uploads on a submitted application so the
        supplier can attach files the analyst requested (#4644). Mirrors
        ``request_pathway_changes``."""
        if not _user_has_any_role(
            user,
            [RoleEnum.ANALYST, RoleEnum.COMPLIANCE_MANAGER, RoleEnum.DIRECTOR],
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only internal users can request additional documentation.",
            )
        self._require_submitted_workflow(ci_application)

        requested_at = datetime.now(timezone.utc)
        self._reset_government_workflow_review(ci_application)
        ci_application.document_upload_enabled = True
        ci_application.document_changes_requested_at = requested_at
        ci_application.document_changes_requested_by = user.keycloak_username
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)
        await self.repo.add_history(
            ci_application,
            snapshot={
                "event": "documentation_requested",
                "changed_at": requested_at.isoformat(),
                "changed_by": user.keycloak_username,
            },
        )

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        await self._send_ci_notification(
            ci,
            "government_action",
            "CI Application Changes Requested",
            origin_user_profile_id=user.user_profile_id,
        )
        return await self._to_full_schema_with_user(ci, user)

    # ------------------------------------------------------------------
    # Step 3 — Documents & GHGenius modelling
    # ------------------------------------------------------------------

    @service_handler
    async def update_step3(
        self,
        ci_application: CIApplication,
        data: CIApplicationStep3Schema,
        user: UserProfile,
    ) -> CIApplicationSchema:
        """
        Persists the optional "other supporting" description.

        Historically this also enforced the mandatory Technical report +
        GHGenius uploads. That validation is disabled for the simplified
        single-upload flow (#4669) and retained behind
        ``CI_STEP3_REQUIRE_DOCUMENTS`` so it can be re-enabled without
        redevelopment. Files are uploaded out-of-band via the generic document
        endpoint with a category query param.

        Editable on a Draft, or on a Submitted application while government
        has documentation requested; saving then closes that request.
        """
        is_documentation_request = (
            ci_application.ci_application_status.status
            == CIApplicationStatusEnum.Submitted.value
            and bool(getattr(ci_application, "document_upload_enabled", False))
        )
        if not is_documentation_request:
            self._require_draft(ci_application, "edited")

        if CI_STEP3_REQUIRE_DOCUMENTS:
            present_categories = set(
                await self.repo.get_document_categories(
                    ci_application.ci_application_id
                )
            )
            missing = []
            if CI_DOC_CATEGORY_TECHNICAL_REPORT not in present_categories:
                missing.append("Technical report")
            if CI_DOC_CATEGORY_GHGENIUS_MODEL not in present_categories:
                missing.append("GHGenius model")
            if missing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=("Missing required upload(s): " + ", ".join(missing) + "."),
                )

        ci_application.supporting_document_other = data.supporting_document_other
        if is_documentation_request:
            ci_application.document_upload_enabled = False
            ci_application.document_changes_requested_at = None
            ci_application.document_changes_requested_by = None
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        return await self._to_full_schema_with_user(ci, user)

    # ------------------------------------------------------------------
    # Step 4 — Sign & submit
    # ------------------------------------------------------------------

    @service_handler
    async def update_step4_draft(
        self,
        ci_application: CIApplication,
        data: CIApplicationStep4DraftSchema,
        user: UserProfile,
    ) -> CIApplicationSchema:
        """
        Persist the optional consultant block on a Draft without submitting
        (#4772).

        Step 4 previously had no save path, so consultant details typed by an
        applicant were lost whenever they left the draft instead of submitting.
        The UI now auto-saves each field on blur and calls this.

        Consent mirrors :meth:`submit_application`: when it is withdrawn the
        stored values are wiped, so a draft never retains consultant details
        the applicant has un-consented to.
        """
        if (
            ci_application.ci_application_status.status
            != CIApplicationStatusEnum.Draft.value
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only Draft applications can be edited.",
            )

        if data.consultant_consent:
            ci_application.consultant_name = data.consultant_name
            ci_application.consultant_company = data.consultant_company
            ci_application.consultant_email = data.consultant_email
        else:
            ci_application.consultant_name = None
            ci_application.consultant_company = None
            ci_application.consultant_email = None

        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        return await self._to_full_schema_with_user(ci, user)

    @service_handler
    async def submit_application(
        self,
        ci_application: CIApplication,
        data: CIApplicationStep4Schema,
        user: UserProfile,
    ) -> CIApplicationSchema:
        """
        Transition a Draft application to Submitted, persisting signature
        and consultant info and validating that prior steps left the
        record in a submittable state.
        """
        if not user_has_roles(user, [RoleEnum.SIGNING_AUTHORITY]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Signing Authority role is required to submit a CI application.",
            )

        if (
            ci_application.ci_application_status.status
            != CIApplicationStatusEnum.Draft.value
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only Draft applications can be submitted.",
            )

        # Sanity-check the prior steps. Step 1 is enforced by NOT NULL
        # columns at the DB layer; we re-check Step 2 (at least one
        # pathway) so signing authorities cannot bypass the wizard via the API.
        if not (ci_application.pathways or []):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one fuel pathway is required before submission.",
            )

        # The date was valid when Step 1 was saved, but may have passed since.
        # The same timestamp is recorded as the signature below, so the check
        # and the stored application date cannot fall on different days.
        submitted_at = datetime.now(timezone.utc)
        if _is_before_application_date(
            ci_application.proposed_fuel_code_effective_date, submitted_at
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "The proposed fuel code effective date cannot be earlier than "
                    "the application date. Update it in step 1 before submitting."
                ),
            )

        # Step 3 mandatory-upload validation (technical report + GHGenius) is
        # disabled for the simplified flow (#4669) and retained behind
        # CI_STEP3_REQUIRE_DOCUMENTS so it can be re-enabled without redevelopment.
        if CI_STEP3_REQUIRE_DOCUMENTS:
            present_categories = set(
                await self.repo.get_document_categories(
                    ci_application.ci_application_id
                )
            )
            missing = []
            if CI_DOC_CATEGORY_TECHNICAL_REPORT not in present_categories:
                missing.append("Technical report")
            if CI_DOC_CATEGORY_GHGENIUS_MODEL not in present_categories:
                missing.append("GHGenius model")
            if missing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Missing required upload(s): " + ", ".join(missing) + ".",
                )

        submitted_status = await self.repo.get_status_by_name(
            CIApplicationStatusEnum.Submitted.value
        )
        if not submitted_status:
            raise DataNotFoundException("Submitted status is not configured.")

        # Serialize submission with diagram writes so the reviewed file stays fixed.
        facility_ids = {
            getattr(pathway, "fuel_production_facility_id", None)
            for pathway in ci_application.pathways
        } | {getattr(ci_application, "fuel_production_facility_id", None)}
        for facility_id in sorted(facility_ids - {None}):
            await self.repo.get_facility_by_id(facility_id, for_update=True)

        # Persist consultant info only when the signatory consented;
        # otherwise wipe any previously-saved values defensively.
        if data.consultant_consent:
            ci_application.consultant_name = data.consultant_name
            ci_application.consultant_company = data.consultant_company
            ci_application.consultant_email = data.consultant_email
        else:
            ci_application.consultant_name = None
            ci_application.consultant_company = None
            ci_application.consultant_email = None

        ci_application.signature_user = (
            f"{user.first_name or ''} {user.last_name or ''}".strip()
            or user.keycloak_username
        )
        ci_application.signature_date_time = submitted_at
        ci_application.status_id = submitted_status.ci_application_status_id
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE

        await self.repo.update(ci_application)
        await self.repo.add_history(ci_application)

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        await self._send_ci_notification(
            ci,
            "applicant_activity",
            "CI Application Submitted",
            origin_user_profile_id=user.user_profile_id,
        )
        return await self._to_full_schema_with_user(ci, user)

    # ------------------------------------------------------------------
    # Approval summary (#4810)
    # ------------------------------------------------------------------

    async def _issued_approval_summary(self, ci_application: CIApplication):
        """The current approval summary of a Completed application, or 404."""
        status_value = (
            ci_application.ci_application_status.status
            if ci_application.ci_application_status
            else None
        )
        generated = None
        if status_value == CIApplicationStatusEnum.Completed.value:
            generated = await self.document_generation.get_current(
                APPROVAL_SUMMARY, ci_application.ci_application_id
            )
        if generated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No approval summary has been issued for this application.",
            )
        return generated

    @service_handler
    async def get_approval_summary(
        self, ci_application: CIApplication
    ) -> CIApplicationApprovalSummarySchema:
        generated = await self._issued_approval_summary(ci_application)
        return CIApplicationApprovalSummarySchema(
            generated_document_id=generated.generated_document_id,
            reference=generated.reference,
            version=generated.version,
            generated_at=generated.create_date,
            template_version=generated.template_version,
            content_html=generated.content_html,
        )

    @service_handler
    async def get_approval_summary_pdf(
        self, ci_application: CIApplication
    ) -> RenderedFile:
        generated = await self._issued_approval_summary(ci_application)
        try:
            return await self.document_generation.get_file(generated, OutputFormat.PDF)
        except DocumentRenderTimeoutError as exc:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="The PDF took too long to generate. Please try again.",
            ) from exc
        except StoredDocumentIntegrityError as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=(
                    "The stored PDF for this approval summary could not be "
                    "verified. Please contact support."
                ),
            ) from exc

    @service_handler
    async def preview_approval_summary(
        self, ci_application: CIApplication
    ) -> CIApplicationApprovalSummaryPreviewSchema:
        """
        The approval summary as it would be issued if the Director approved
        now. Only for Recommended applications; nothing is stored.
        """
        status_value = (
            ci_application.ci_application_status.status
            if ci_application.ci_application_status
            else None
        )
        if status_value != CIApplicationStatusEnum.Recommended.value:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="An approval summary preview is only available for "
                "applications recommended to the Director.",
            )
        content_html = await self.document_generation.preview(
            APPROVAL_SUMMARY, ci_application.ci_application_id
        )
        return CIApplicationApprovalSummaryPreviewSchema(content_html=content_html)

    # ------------------------------------------------------------------
    # Step 5 — Government decision & comments
    # ------------------------------------------------------------------

    async def _approve_generated_fuel_codes(
        self, ci_application: CIApplication
    ) -> None:
        """
        Advance the fuel codes generated for a CI application from Draft to
        Approved when the application is approved (Completed), so their status
        reflects the application decision instead of remaining stuck in Draft
        (see #4654). Codes that are already Approved are left untouched, and the
        ``approval_date`` mirrors the application's approval date.
        """
        associations = (
            getattr(ci_application, "generated_fuel_code_associations", None) or []
        )
        if not associations:
            return

        approved_status = await self.fuel_repo.get_fuel_status_by_status(
            FuelCodeStatusEnum.Approved
        )
        approval_date = (
            ci_application.approval_date or datetime.now(timezone.utc)
        ).date()

        for association in associations:
            fuel_code = association.fuel_code
            if fuel_code is None:
                continue
            if fuel_code.fuel_status_id == approved_status.fuel_code_status_id:
                continue
            fuel_code.fuel_code_status = approved_status
            fuel_code.fuel_status_id = approved_status.fuel_code_status_id
            fuel_code.approval_date = approval_date
            fuel_code.action_type = ActionTypeEnum.UPDATE

    @service_handler
    async def record_decision(
        self,
        ci_application: CIApplication,
        data: CIApplicationDecisionSchema,
        user: UserProfile,
        is_government: bool,
    ) -> CIApplicationSchema:
        """
        Government-side workflow actions transition a CI application
        between Submitted, Recommended, Completed, and Withdrawn according
        to role-specific rules. A second verifier may also return a Submitted
        application from Verification 2 back to Verification 1 with a required
        reason tracked in the history snapshot.
        """
        is_director = user_has_roles(user, [RoleEnum.DIRECTOR])
        is_analyst = user_has_roles(user, [RoleEnum.ANALYST])
        is_compliance_manager = user_has_roles(user, [RoleEnum.COMPLIANCE_MANAGER])
        return_to_first_verification = bool(data.return_to_first_verification)
        return_reason = (data.reason or data.comment or "").strip()

        if not (is_government or is_director or is_analyst or is_compliance_manager):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only government users can record a decision.",
            )

        current_status = ci_application.ci_application_status.status

        if return_to_first_verification:
            if data.status != CIApplicationStatusEnum.Submitted:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Returning to first verification must keep the application in Submitted status.",
                )
            if current_status != CIApplicationStatusEnum.Submitted.value:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Only Submitted applications can be returned to first verification.",
                )
            if not ci_application.verification_2_date:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Applications can only be returned from second verification to first verification after Verification 2 is complete.",
                )
            if not return_reason:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="A return reason is required when returning an application to first verification.",
                )
        elif data.status == CIApplicationStatusEnum.Completed:
            if not is_director:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only directors can approve CI applications.",
                )
            if current_status != CIApplicationStatusEnum.Recommended.value:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Only Recommended applications can be approved.",
                )
        elif data.status == CIApplicationStatusEnum.Submitted:
            if current_status == CIApplicationStatusEnum.Withdrawn.value:
                pass
            elif current_status == CIApplicationStatusEnum.Recommended.value:
                if not is_director:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Only directors can return CI applications to analysts.",
                    )
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "Only Recommended applications can be returned to analysts, "
                        "and only Withdrawn applications can be reactivated."
                    ),
                )
        elif data.status == CIApplicationStatusEnum.Withdrawn:
            if current_status not in {
                CIApplicationStatusEnum.Submitted.value,
                CIApplicationStatusEnum.Recommended.value,
            }:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "A decision can only be recorded on Submitted or Recommended applications."
                    ),
                )

        target_status = await self.repo.get_status_by_name(data.status.value)
        if not target_status:
            raise DataNotFoundException(
                f"Status '{data.status.value}' is not configured."
            )

        ci_application.status_id = target_status.ci_application_status_id
        is_director_approval = data.status == CIApplicationStatusEnum.Completed
        is_director_returned = (
            data.status == CIApplicationStatusEnum.Submitted
            and current_status == CIApplicationStatusEnum.Recommended.value
        )
        is_reactivation = (
            data.status == CIApplicationStatusEnum.Submitted
            and current_status == CIApplicationStatusEnum.Withdrawn.value
        )
        if is_director_approval:
            ci_application.approval_user_id = user.user_profile_id
            ci_application.approval_date = datetime.now(timezone.utc)
            await self._approve_generated_fuel_codes(ci_application)
        elif is_director_returned or is_reactivation:
            ci_application.recommendation_user_id = None
            ci_application.recommendation_date = None
            ci_application.approval_user_id = None
            ci_application.approval_date = None
        elif return_to_first_verification:
            self._reset_government_workflow_review(ci_application)
            ci_application.approval_user_id = None
            ci_application.approval_date = None
        ci_application.update_user = user.keycloak_username
        ci_application.action_type = ActionTypeEnum.UPDATE
        await self.repo.update(ci_application)

        history_snapshot = None
        if return_to_first_verification:
            history_snapshot = {
                "event": "verification_returned_to_first_verification",
                "changed_at": datetime.now(timezone.utc).isoformat(),
                "changed_by": _user_display_name(user),
                "return_reason": return_reason,
                "return_to_first_verification": True,
            }
        if history_snapshot is None:
            await self.repo.add_history(ci_application)
        else:
            await self.repo.add_history(ci_application, snapshot=history_snapshot)

        if is_director_approval:
            # Freeze the approval summary in the approval's own transaction,
            # so an approval never commits without its record (#4810).
            await self.document_generation.generate(
                APPROVAL_SUMMARY, ci_application.ci_application_id, user
            )

        ci = await self.repo.get_by_id(ci_application.ci_application_id)
        if is_director_approval:
            await self._send_ci_notification(
                ci,
                "director_approval",
                "CI Application Director Approved",
                origin_user_profile_id=user.user_profile_id,
            )
            await self._send_ci_notification(
                ci,
                "fuel_code_approved",
                "CI Application Fuel Codes Approved",
                origin_user_profile_id=user.user_profile_id,
            )
        elif is_director_returned:
            await self._send_ci_notification(
                ci,
                "director_returned",
                "CI Application Director Returned",
                origin_user_profile_id=user.user_profile_id,
            )
        elif return_to_first_verification:
            await self._send_ci_notification(
                ci,
                "government_action",
                "CI Application Returned to First Verification",
                origin_user_profile_id=user.user_profile_id,
            )
        return await self._to_full_schema_with_user(ci, user)
