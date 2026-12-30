"""Tests for the CI application service layer."""

from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, call

import pytest
from fastapi import HTTPException, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from lcfs.db.base import ActionTypeEnum
from lcfs.db.models.ci_application import CIApplication, CIApplicationStatus
from lcfs.db.models.fuel.AdditionalAttribute import AdditionalAttribute
from lcfs.db.models.fuel.FuelCodePrefix import FuelCodePrefix
from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatus, FuelCodeStatusEnum
from lcfs.db.models.fuel.FuelType import FuelType, QuantityUnitsEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.base import NotificationTypeEnum, PaginationRequestSchema
from lcfs.web.api.ci_application.schema import (
    CIApplicationRiskAssessmentDraftSchema,
    CIApplicationSchema,
    CIApplicationsListSchema,
    CIApplicationStatusEnum,
    CIApplicationStep1Schema,
    CIApplicationStep2Schema,
    CIApplicationVerification1Schema,
    CIApplicationVerification2Schema,
    CIRiskAssessmentEnum,
    CITableOptionsSchema,
    PathwayInputSchema,
)
from lcfs.web.api.ci_application.services import (
    CIApplicationServices,
    _pathway_change_logs_from_versions,
    _pathway_input_snapshot,
    _pathway_snapshot,
    _transport_mode_details_from_any,
)
from lcfs.web.exception.exceptions import DataNotFoundException

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "schema",
    [
        CIApplicationVerification1Schema,
        CIApplicationVerification2Schema,
        CIApplicationRiskAssessmentDraftSchema,
    ],
)
def test_verification_priority_score_requires_whole_number_1_to_999(schema):
    payload = {"priorityScore": 120}
    if schema is CIApplicationVerification1Schema:
        payload["preliminaryRiskAssessment"] = "Low"

    result = schema.model_validate(payload)

    assert result.priority_score == 120


@pytest.mark.parametrize(
    "schema",
    [
        CIApplicationVerification1Schema,
        CIApplicationVerification2Schema,
        CIApplicationRiskAssessmentDraftSchema,
    ],
)
@pytest.mark.parametrize("payload", [{}, {"priorityScore": None}])
def test_verification_priority_score_schema_allows_null_when_not_completing_status(
    schema, payload
):
    data = dict(payload)
    if schema is CIApplicationVerification1Schema:
        data["preliminaryRiskAssessment"] = "Low"

    result = schema.model_validate(data)

    assert result.priority_score is None


@pytest.mark.parametrize(
    "priority_score",
    [0, 1000, 10.5, "10"],
)
@pytest.mark.parametrize(
    "schema",
    [
        CIApplicationVerification1Schema,
        CIApplicationVerification2Schema,
        CIApplicationRiskAssessmentDraftSchema,
    ],
)
def test_verification_priority_score_rejects_decimal_and_out_of_range(
    schema, priority_score
):
    payload = {"priorityScore": priority_score}
    if schema is CIApplicationVerification1Schema:
        payload["preliminaryRiskAssessment"] = "Low"

    with pytest.raises(ValidationError):
        schema.model_validate(payload)


@pytest.mark.anyio
@pytest.mark.parametrize("priority_score", [None, 0, 1000, 10.5])
async def test_complete_verification_1_requires_valid_priority_score(
    service, mock_user, priority_score
):
    ci = _ci_application(status=_status("Submitted", 2))

    with pytest.raises(HTTPException) as exc:
        await service.complete_verification_1(
            ci, CIRiskAssessmentEnum.Low, priority_score, mock_user
        )

    assert exc.value.status_code == 400
    assert "Priority score is required" in exc.value.detail


@pytest.mark.anyio
@pytest.mark.parametrize("priority_score", [None, 0, 1000, 10.5])
async def test_complete_verification_2_requires_valid_priority_score(
    service, mock_user, priority_score
):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = CIRiskAssessmentEnum.Medium.value
    ci.verification_1_date = datetime(2026, 5, 2, tzinfo=timezone.utc)

    with pytest.raises(HTTPException) as exc:
        await service.complete_verification_2(
            ci, CIRiskAssessmentEnum.Medium, priority_score, mock_user
        )

    assert exc.value.status_code == 400
    assert "Priority score is required" in exc.value.detail


@pytest.mark.anyio
@pytest.mark.parametrize("risk", ["Medium", "High"])
async def test_complete_verification_2_allowed_for_medium_and_high(
    service, repo, mock_user, risk
):
    # Verification 2 is available to Medium as well as High risk (#4741).
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = risk
    ci.priority_score = 10
    ci.verification_1_date = datetime(2026, 5, 2, tzinfo=timezone.utc)
    ci.assigned_analyst_id = 44
    ci.assigned_analyst = SimpleNamespace(
        user_profile_id=44, first_name="Alex", last_name="Analyst"
    )
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    result = await service.complete_verification_2(
        ci, CIRiskAssessmentEnum(risk), 25, mock_user
    )

    assert isinstance(result, CIApplicationSchema)
    assert ci.verification_2_date is not None
    assert ci.verification_2_risk_assessment == risk
    assert ci.verification_2_priority_score == 25
    assert ci.assigned_analyst_id is None
    snapshot = repo.add_history.await_args.kwargs["snapshot"]
    assert snapshot["event"] == "analyst_unassigned"
    assert snapshot["previous_analyst"]["full_name"] == "Alex Analyst"
    assert snapshot["new_analyst"] is None


@pytest.mark.anyio
async def test_complete_verification_2_rejected_for_low_risk(service, mock_user):
    # Low risk still has no Verification 2 step (#4741).
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = CIRiskAssessmentEnum.Low.value
    ci.verification_1_date = datetime(2026, 5, 2, tzinfo=timezone.utc)

    with pytest.raises(HTTPException) as exc:
        await service.complete_verification_2(
            ci, CIRiskAssessmentEnum.Low, 25, mock_user
        )

    assert exc.value.status_code == 400
    assert "Medium and High" in exc.value.detail


@pytest.mark.anyio
async def test_complete_verification_2_requires_verification_1_for_medium(
    service, mock_user
):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = CIRiskAssessmentEnum.Medium.value
    ci.verification_1_date = None

    with pytest.raises(HTTPException) as exc:
        await service.complete_verification_2(
            ci, CIRiskAssessmentEnum.Medium, 25, mock_user
        )

    assert exc.value.status_code == 400
    assert "Verification 1 must be completed first" in exc.value.detail


def _risk_assessment_draft_payload(**overrides):
    data = dict(
        preliminary_risk_assessment=CIRiskAssessmentEnum.Low,
        priority_score=42,
    )
    data.update(overrides)
    return CIApplicationRiskAssessmentDraftSchema(**data)


@pytest.mark.anyio
async def test_update_risk_assessment_draft_writes_verification_1_fields(
    service, repo, mock_user
):
    ci = _ci_application(status=_status("Submitted", 2))
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    result = await service.update_risk_assessment_draft(
        ci, _risk_assessment_draft_payload(), mock_user
    )

    assert ci.preliminary_risk_assessment == CIRiskAssessmentEnum.Low.value
    assert ci.priority_score == 42
    assert ci.verification_2_risk_assessment is None
    assert ci.verification_2_priority_score is None
    repo.add_history.assert_not_awaited()
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_update_risk_assessment_draft_writes_verification_2_fields(
    service, repo, mock_user
):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = CIRiskAssessmentEnum.Medium.value
    ci.priority_score = 10
    ci.verification_1_date = datetime(2026, 5, 2, tzinfo=timezone.utc)
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    await service.update_risk_assessment_draft(
        ci,
        _risk_assessment_draft_payload(
            preliminary_risk_assessment=CIRiskAssessmentEnum.High,
            priority_score=88,
        ),
        mock_user,
    )

    assert ci.preliminary_risk_assessment == CIRiskAssessmentEnum.Medium.value
    assert ci.priority_score == 10
    assert ci.verification_2_risk_assessment == CIRiskAssessmentEnum.High.value
    assert ci.verification_2_priority_score == 88
    repo.add_history.assert_not_awaited()


@pytest.mark.anyio
async def test_update_risk_assessment_draft_rejects_after_verification_2(
    service, mock_user
):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = CIRiskAssessmentEnum.High.value
    ci.priority_score = 10
    ci.verification_1_date = datetime(2026, 5, 2, tzinfo=timezone.utc)
    ci.verification_2_date = datetime(2026, 5, 3, tzinfo=timezone.utc)

    with pytest.raises(HTTPException) as exc:
        await service.update_risk_assessment_draft(
            ci, _risk_assessment_draft_payload(), mock_user
        )

    assert exc.value.status_code == 400
    assert "after verification is complete" in exc.value.detail
    assert ci.preliminary_risk_assessment == CIRiskAssessmentEnum.High.value
    assert ci.priority_score == 10


@pytest.mark.anyio
async def test_update_risk_assessment_draft_rejects_after_verification_1_when_v2_not_required(
    service, mock_user
):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = CIRiskAssessmentEnum.Low.value
    ci.priority_score = 10
    ci.verification_1_date = datetime(2026, 5, 2, tzinfo=timezone.utc)

    with pytest.raises(HTTPException) as exc:
        await service.update_risk_assessment_draft(
            ci,
            _risk_assessment_draft_payload(
                preliminary_risk_assessment=CIRiskAssessmentEnum.Medium,
                priority_score=99,
            ),
            mock_user,
        )

    assert exc.value.status_code == 400
    assert ci.preliminary_risk_assessment == CIRiskAssessmentEnum.Low.value
    assert ci.priority_score == 10


@pytest.fixture
def repo():
    return AsyncMock()


@pytest.fixture
def user_repo():
    repo = AsyncMock()
    repo.get_full_name = AsyncMock(return_value=None)
    return repo


@pytest.fixture
def geocoder():
    return AsyncMock()


@pytest.fixture
def fuel_repo():
    return AsyncMock()


@pytest.fixture
def notification_service():
    service = AsyncMock()
    service.send_notification = AsyncMock()
    return service


@pytest.fixture
def document_generation():
    return AsyncMock()


@pytest.fixture
def service(
    repo, user_repo, fuel_repo, geocoder, notification_service, document_generation
):
    return CIApplicationServices(
        repo=repo,
        user_repo=user_repo,
        fuel_repo=fuel_repo,
        geocoder=geocoder,
        notification_service=notification_service,
        document_generation=document_generation,
    )


@pytest.fixture
def mock_user():
    user = MagicMock()
    user.keycloak_username = "ci_applicant_user"
    user.user_profile_id = 123
    user.role_names = set()
    return user


# 6:30 PM Pacific on May 15, when it is already May 16 in UTC.
MAY_15_EVENING_PACIFIC = datetime(2026, 5, 16, 1, 30, tzinfo=timezone.utc)


@pytest.fixture
def may_15_evening_pacific(monkeypatch):
    """Fix the service's clock at MAY_15_EVENING_PACIFIC."""

    class _FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return MAY_15_EVENING_PACIFIC.astimezone(tz)

    monkeypatch.setattr("lcfs.web.api.ci_application.services.datetime", _FixedDatetime)


def _grant_signing_authority(user):
    user.role_names = {RoleEnum.SIGNING_AUTHORITY}
    return user


def _status(name="Draft", ident=1):
    return CIApplicationStatus(
        ci_application_status_id=ident,
        status=name,
        description=name,
        display_order=ident,
    )


def _organization(org_id=1, name="Fuel Producer Ltd."):
    return SimpleNamespace(
        organization_id=org_id,
        name=name,
        operating_name=f"{name} (DBA)",
        edrms_record="EDRMS-123",
        email="hello@example.com",
        phone="+1 555 0100",
        org_address=SimpleNamespace(
            street_address="123 Main St",
            address_other="Suite 200",
            city="Victoria",
            province_state="BC",
            country="Canada",
            postalCode_zipCode="V8V 1A1",
        ),
    )


# Saving Step 1 and submitting refuse a past date, so the default stays ahead of
# the real clock.
FUTURE_EFFECTIVE_DATE = date(2099, 6, 1)


def _ci_application(
    ci_application_id=10,
    status=None,
    organization=None,
    unit=None,
):
    status = status or _status()
    organization = organization or _organization()
    unit = unit or QuantityUnitsEnum.Litres
    return SimpleNamespace(
        ci_application_id=ci_application_id,
        organization_id=organization.organization_id,
        organization=organization,
        status_id=status.ci_application_status_id,
        ci_application_status=status,
        facility_city="San Martin",
        facility_province_state="Santa Fe",
        facility_country="Argentina",
        facility_iso="AR",
        facility_nameplate_capacity=1000,
        facility_nameplate_capacity_unit=unit,
        proposed_fuel_code_effective_date=FUTURE_EFFECTIVE_DATE,
        pathway_description=None,
        pathway_supplemental_edit_enabled=False,
        supporting_document_other=None,
        consultant_name=None,
        consultant_company=None,
        consultant_email=None,
        signature_user=None,
        signature_date_time=None,
        update_date=datetime(2026, 5, 1, tzinfo=timezone.utc),
        create_date=datetime(2026, 4, 1, tzinfo=timezone.utc),
        group_uuid="abc",
        version=0,
        action_type=ActionTypeEnum.CREATE,
        preliminary_risk_assessment=None,
        priority_score=None,
        verification_1_date=None,
        verification_2_date=None,
        verification_2_risk_assessment=None,
        verification_2_priority_score=None,
        recommendation_date=None,
    )


def _persist_facility(facility):
    """Stand-in for the repo flush: give a new facility its primary key and
    empty collections, as the database/refresh would."""
    facility.fuel_production_facility_id = 77
    for name in ("documents", "fuel_codes", "ci_applications", "pathways"):
        setattr(facility, name, [])
    return facility


def _step1_payload(**overrides):
    base = dict(
        facility_name="Test facility",
        facility_city="San Martin",
        facility_province_state="Santa Fe",
        facility_country="Argentina",
        facility_iso="AR",
        facility_nameplate_capacity=1000,
        facility_nameplate_capacity_unit="L",
        proposed_fuel_code_effective_date=FUTURE_EFFECTIVE_DATE,
    )
    base.update(overrides)
    return CIApplicationStep1Schema(**base)


@pytest.mark.parametrize(
    "field_name",
    ["facility_city", "facility_province_state", "facility_country"],
)
@pytest.mark.parametrize("value", [None, "", "   "])
def test_step1_schema_requires_non_empty_location_fields(field_name, value):
    base = dict(
        facility_city="San Martin",
        facility_province_state="Santa Fe",
        facility_country="Argentina",
        facility_iso="AR",
        facility_nameplate_capacity=1000,
        facility_nameplate_capacity_unit="L",
        proposed_fuel_code_effective_date=date(2026, 6, 1),
    )
    base[field_name] = value

    with pytest.raises((ValidationError, RequestValidationError)):
        CIApplicationStep1Schema(**base)


# ---------------------------------------------------------------------------
# Lookup options
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_get_table_options_returns_lookup_data(service, repo, fuel_repo):
    repo.get_statuses.return_value = [
        _status("Draft", 1),
        _status("Submitted", 2),
        _status("Recommended", 3),
        _status("Completed", 4),
        _status("Withdrawn", 5),
    ]
    repo.get_fuel_types.side_effect = AssertionError(
        "CI table options should reuse FuelCode fuel type options"
    )
    fuel_repo.get_fuel_types.return_value = [
        FuelType(
            fuel_type_id=1,
            fuel_type="Biodiesel",
            fossil_derived=False,
            is_legacy=False,
        ),
        FuelType(
            fuel_type_id=2,
            fuel_type="Fossil-derived diesel",
            fossil_derived=True,
            is_legacy=False,
        ),
        FuelType(
            fuel_type_id=3,
            fuel_type="Electricity",
            fossil_derived=False,
            is_legacy=False,
        ),
    ]

    result = await service.get_table_options()

    assert isinstance(result, CITableOptionsSchema)
    assert [s.status for s in result.statuses] == [
        CIApplicationStatusEnum.Draft,
        CIApplicationStatusEnum.Submitted,
        CIApplicationStatusEnum.Recommended,
        CIApplicationStatusEnum.Completed,
        CIApplicationStatusEnum.Withdrawn,
    ]
    assert set(result.units_of_measure) == {u.value for u in QuantityUnitsEnum}
    assert [ft.fuel_type for ft in result.fuel_types] == ["Biodiesel", "Electricity"]
    assert result.field_options == {}
    fuel_repo.get_fuel_types.assert_awaited_once()
    fuel_repo.get_fuel_code_field_options.assert_not_called()
    repo.get_fuel_types.assert_not_called()


@pytest.mark.anyio
async def test_search_fuel_code_field_options_uses_fuel_code_feedstock_columns(
    service, fuel_repo
):
    fuel_repo.get_distinct_feedstocks.return_value = ["Canola", "Corn"]
    fuel_repo.get_distinct_feedstock_locations.return_value = [
        "Ontario",
        "Saskatchewan",
    ]

    assert await service.search_fuel_code_field_options("feedstock", "Ca") == [
        "Canola",
        "Corn",
    ]
    assert await service.search_fuel_code_field_options("feedstockLocation", "Sa") == [
        "Ontario",
        "Saskatchewan",
    ]

    fuel_repo.get_distinct_feedstocks.assert_awaited_once_with("Ca")
    fuel_repo.get_distinct_feedstock_locations.assert_awaited_once_with("Sa")


@pytest.mark.anyio
async def test_search_fuel_code_field_options_rejects_unknown_field(service):
    with pytest.raises(ValueError):
        await service.search_fuel_code_field_options("pathwayFeedstockRegion", "Sa")


@pytest.mark.anyio
async def test_search_facility_location_formats_geocoder_places(service, geocoder):
    from lcfs.services.geocoder.client import Address

    geocoder.search_places.return_value = [
        Address(
            full_address="Vancouver, British Columbia, Canada",
            city="Vancouver",
            province="British Columbia",
            country="Canada",
        ),
        Address(
            full_address="Vancouver, Washington, United States",
            city="Vancouver",
            province="Washington",
            country="United States",
        ),
    ]

    result = await service.search_facility_location(
        city="Van", province=None, country=None
    )

    assert result == [
        "Vancouver, British Columbia, Canada",
        "Vancouver, Washington, United States",
    ]
    geocoder.search_places.assert_awaited_once_with(
        "Van", place_type="city", max_results=10
    )


@pytest.mark.anyio
async def test_search_facility_location_by_province(service, geocoder):
    from lcfs.services.geocoder.client import Address

    geocoder.search_places.return_value = [
        Address(
            full_address="Alberta, Canada",
            province="Alberta",
            country="Canada",
        )
    ]

    result = await service.search_facility_location(
        city=None, province="Alb", country=None
    )

    assert result == ["Alberta, Canada"]
    geocoder.search_places.assert_awaited_once_with(
        "Alb", place_type="province", max_results=10
    )


@pytest.mark.anyio
async def test_search_facility_location_by_country(service, geocoder):
    from lcfs.services.geocoder.client import Address

    geocoder.search_places.return_value = [
        Address(full_address="Canada", country="Canada")
    ]

    result = await service.search_facility_location(
        city=None, province=None, country="Ca"
    )

    assert result == ["Canada"]
    geocoder.search_places.assert_awaited_once_with(
        "Ca", place_type="country", max_results=10
    )


# ---------------------------------------------------------------------------
# Listing
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_list_ci_applications_returns_pagination(service, repo):
    repo.list_paginated.return_value = ([_ci_application(), _ci_application(11)], 2)
    repo.total_pages = MagicMock(return_value=1)
    repo.get_latest_comments_by_ci_application_ids.return_value = {}

    pagination = PaginationRequestSchema(page=1, size=10)
    result = await service.list_ci_applications(pagination, organization_id=1)

    assert isinstance(result, CIApplicationsListSchema)
    assert result.pagination.total == 2
    assert result.pagination.page == 1
    assert len(result.ci_applications) == 2
    assert result.ci_applications[0].facility_country == "Argentina"


@pytest.mark.anyio
async def test_list_ci_applications_passes_org_id(service, repo):
    repo.list_paginated.return_value = ([], 0)
    repo.total_pages = MagicMock(return_value=0)
    repo.get_latest_comments_by_ci_application_ids.return_value = {}

    pagination = PaginationRequestSchema(page=1, size=10)
    await service.list_ci_applications(pagination, organization_id=99)

    repo.list_paginated.assert_awaited_once_with(
        pagination,
        99,
        exclude_draft=False,
        include_internal_fields=False,
    )


@pytest.mark.anyio
async def test_list_ci_applications_passes_exclude_draft(service, repo):
    repo.list_paginated.return_value = ([], 0)
    repo.total_pages = MagicMock(return_value=0)
    repo.get_latest_comments_by_ci_application_ids.return_value = {}

    pagination = PaginationRequestSchema(page=1, size=10)
    await service.list_ci_applications(
        pagination, organization_id=None, exclude_draft=True
    )

    repo.list_paginated.assert_awaited_once_with(
        pagination,
        None,
        exclude_draft=True,
        include_internal_fields=False,
    )


# ---------------------------------------------------------------------------
# Detail
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_get_ci_application_returns_full_schema(service, repo):
    repo.get_by_id.return_value = _ci_application()
    result = await service.get_ci_application(10)
    assert isinstance(result, CIApplicationSchema)
    assert result.ci_application_id == 10
    assert result.facility_country == "Argentina"
    assert result.organization is not None
    assert result.organization.name == "Fuel Producer Ltd."
    assert (
        result.organization.address_line
        == "123 Main St, Suite 200, Victoria, BC, Canada, V8V 1A1"
    )
    assert result.facility_nameplate_capacity_unit == "L"


@pytest.mark.anyio
async def test_get_ci_application_missing_raises(service, repo):
    repo.get_by_id.return_value = None
    with pytest.raises(DataNotFoundException):
        await service.get_ci_application(123)


@pytest.mark.anyio
async def test_assign_analyst_rejects_withdrawn_application(service, repo, mock_user):
    ci = _ci_application(status=_status("Withdrawn", 5))

    with pytest.raises(HTTPException) as exc:
        await service.assign_analyst_to_application(ci, 12, mock_user)

    assert exc.value.status_code == 400
    assert "Withdrawn" in exc.value.detail
    repo.update.assert_not_awaited()


def _analyst(user_profile_id: int, first_name: str, last_name: str):
    return SimpleNamespace(
        user_profile_id=user_profile_id,
        first_name=first_name,
        last_name=last_name,
        organization_id=None,
        is_active=True,
        user_roles=[SimpleNamespace(role=SimpleNamespace(name=RoleEnum.ANALYST))],
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("previous", "new", "expected_event"),
    [
        (None, _analyst(12, "Alex", "Analyst"), "analyst_assigned"),
        (
            _analyst(12, "Alex", "Analyst"),
            _analyst(13, "Sam", "Reviewer"),
            "analyst_reassigned",
        ),
        (_analyst(12, "Alex", "Analyst"), None, "analyst_unassigned"),
    ],
)
async def test_assign_analyst_records_assignment_history(
    service, repo, mock_user, previous, new, expected_event
):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.assigned_analyst_id = previous.user_profile_id if previous else None
    ci.assigned_analyst = previous
    ci.history_records = []
    mock_user.first_name = "Casey"
    mock_user.last_name = "Reviewer"
    mock_user.role_names = {RoleEnum.GOVERNMENT}
    if new:
        repo.get_user_by_id.return_value = new
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    result = await service.assign_analyst_to_application(
        ci, new.user_profile_id if new else None, mock_user
    )

    assert isinstance(result, CIApplicationSchema)
    snapshot = repo.add_history.await_args.kwargs["snapshot"]
    assert snapshot["event"] == expected_event
    assert snapshot["changed_by"] == "Casey Reviewer"
    assert snapshot["changed_at"]
    assert snapshot["previous_analyst"] == (
        None
        if previous is None
        else {
            "user_profile_id": previous.user_profile_id,
            "first_name": previous.first_name,
            "last_name": previous.last_name,
            "initials": "AA",
            "full_name": "Alex Analyst",
        }
    )
    assert snapshot["new_analyst"] == (
        None
        if new is None
        else {
            "user_profile_id": new.user_profile_id,
            "first_name": new.first_name,
            "last_name": new.last_name,
            "initials": "AA" if new.user_profile_id == 12 else "SR",
            "full_name": (
                "Alex Analyst" if new.user_profile_id == 12 else "Sam Reviewer"
            ),
        }
    )


@pytest.mark.anyio
async def test_assign_analyst_noop_does_not_create_history(service, repo, mock_user):
    analyst = _analyst(12, "Alex", "Analyst")
    ci = _ci_application(status=_status("Submitted", 2))
    ci.assigned_analyst_id = analyst.user_profile_id
    ci.assigned_analyst = analyst

    await service.assign_analyst_to_application(ci, analyst.user_profile_id, mock_user)

    repo.update.assert_not_awaited()
    repo.add_history.assert_not_awaited()


@pytest.mark.anyio
async def test_assign_analyst_rejects_inactive_idir_analyst(service, repo, mock_user):
    inactive_analyst = _analyst(12, "Alex", "Analyst")
    inactive_analyst.is_active = False
    ci = _ci_application(status=_status("Submitted", 2))
    ci.assigned_analyst_id = None
    ci.assigned_analyst = None
    repo.get_user_by_id.return_value = inactive_analyst

    with pytest.raises(HTTPException) as exc:
        await service.assign_analyst_to_application(ci, 12, mock_user)

    assert exc.value.status_code == 400
    repo.update.assert_not_awaited()
    repo.add_history.assert_not_awaited()


@pytest.mark.anyio
async def test_internal_history_is_only_serialized_for_idir_users(service, repo):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.history_records = [
        SimpleNamespace(
            ci_application_snapshot={
                "event": "analyst_reassigned",
                "previous_analyst": {
                    "user_profile_id": 12,
                    "first_name": "Alex",
                    "last_name": "Analyst",
                    "initials": "AA",
                    "full_name": "Alex Analyst",
                },
                "new_analyst": {
                    "user_profile_id": 13,
                    "first_name": "Sam",
                    "last_name": "Reviewer",
                    "initials": "SR",
                    "full_name": "Sam Reviewer",
                },
                "changed_at": "2026-08-19T18:45:00+00:00",
                "changed_by": "Casey Reviewer",
            }
        ),
        SimpleNamespace(
            ci_application_snapshot={
                "event": "verification_returned_to_first_verification",
                "return_reason": "Verification 2 finding changed assumptions.",
                "changed_at": "2026-08-20T18:45:00+00:00",
                "changed_by": "Morgan Verifier",
            }
        ),
    ]
    repo.get_by_id.return_value = ci
    idir_user = SimpleNamespace(role_names={RoleEnum.GOVERNMENT})
    supplier_user = SimpleNamespace(role_names={RoleEnum.CI_APPLICANT})

    idir_result = await service.get_ci_application(10, idir_user)
    supplier_result = await service.get_ci_application(10, supplier_user)

    assert len(idir_result.assignment_history) == 1
    assert (
        idir_result.assignment_history[0].previous_analyst.full_name == "Alex Analyst"
    )
    assert idir_result.assignment_history[0].new_analyst.full_name == "Sam Reviewer"
    assert len(idir_result.return_history) == 1
    assert (
        idir_result.return_history[0].return_reason
        == "Verification 2 finding changed assumptions."
    )
    assert idir_result.return_history[0].changed_by == "Morgan Verifier"
    assert supplier_result.assignment_history is None
    assert supplier_result.return_history is None


# ---------------------------------------------------------------------------
# Create draft
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_create_draft_persists_with_draft_status(service, repo, mock_user):
    draft_status = _status("Draft", 1)
    repo.get_status_by_name.return_value = draft_status
    repo.create.side_effect = lambda ci: ci  # echo
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = _ci_application(status=draft_status)
    repo.create_facility = AsyncMock(side_effect=_persist_facility)

    result = await service.create_draft(
        organization_id=1,
        data=_step1_payload(),
        user=mock_user,
    )

    repo.get_status_by_name.assert_awaited_once_with("Draft")
    repo.create.assert_awaited_once()
    created_ci = repo.create.await_args.args[0]
    assert isinstance(created_ci, CIApplication)
    assert created_ci.organization_id == 1
    assert created_ci.status_id == draft_status.ci_application_status_id
    assert created_ci.facility_country == "Argentina"
    assert created_ci.action_type == ActionTypeEnum.CREATE
    assert created_ci.create_user == "ci_applicant_user"
    repo.add_history.assert_awaited_once()
    assert isinstance(result, CIApplicationSchema)
    assert result.status.status == CIApplicationStatusEnum.Draft


@pytest.mark.anyio
async def test_create_draft_raises_when_no_draft_status(service, repo, mock_user):
    repo.get_status_by_name.return_value = None
    with pytest.raises(DataNotFoundException):
        await service.create_draft(1, _step1_payload(), mock_user)
    repo.create.assert_not_called()


# ---------------------------------------------------------------------------
# Update step 1
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_update_step1_writes_fields_and_marks_update(service, repo, mock_user):
    ci = _ci_application()
    ci.pathways = []
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci
    # No facility id in the payload: a facility is created inline for the org.
    repo.create_facility = AsyncMock(side_effect=_persist_facility)

    payload = _step1_payload(
        facility_city="Vancouver",
        facility_province_state="BC",
        facility_country="Canada",
        facility_iso="CA",
        facility_nameplate_capacity=2500,
        facility_nameplate_capacity_unit="kg",
    )

    result = await service.update_step1(ci, payload, mock_user)

    assert ci.facility_city == "Vancouver"
    assert ci.facility_country == "Canada"
    assert ci.facility_nameplate_capacity == 2500
    assert ci.facility_nameplate_capacity_unit == QuantityUnitsEnum.Kilograms
    created_facility = repo.create_facility.await_args.args[0]
    assert created_facility.organization_id == ci.organization_id
    assert created_facility.name == "Test facility"
    assert created_facility.city == "Vancouver"
    assert ci.action_type == ActionTypeEnum.UPDATE
    assert ci.update_user == "ci_applicant_user"
    assert isinstance(result, CIApplicationSchema)
    repo.update.assert_awaited_once_with(ci)


@pytest.mark.anyio
async def test_update_step1_writes_facility_name_and_contact(service, repo, mock_user):
    ci = _ci_application()
    ci.pathways = []
    fuel_code = SimpleNamespace(
        contact_name=None,
        contact_email=None,
        fuel_production_facility_city="Approved city",
        fuel_production_facility_province_state="Approved province",
        fuel_production_facility_country="Approved country",
        facility_nameplate_capacity=500,
        facility_nameplate_capacity_unit=QuantityUnitsEnum.Kilograms,
    )
    facility = SimpleNamespace(
        fuel_production_facility_id=4,
        name="Old name",
        city="Old city",
        province_state="Old province",
        country="Old country",
        iso=None,
        nameplate_capacity=1,
        nameplate_capacity_unit=QuantityUnitsEnum.Litres,
        contact_name=None,
        contact_email=None,
        fuel_codes=[fuel_code],
    )
    repo.get_facility_for_organization = AsyncMock(return_value=facility)
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    payload = _step1_payload(
        fuel_production_facility_id=4,
        facility_name="Renamed facility",
        facility_contact_name="Pat Example",
        facility_contact_email="pat@example.com",
    )

    await service.update_step1(ci, payload, mock_user)

    repo.get_facility_for_organization.assert_awaited_once_with(4, ci.organization_id)
    assert facility.name == "Renamed facility"
    assert facility.contact_name == "Pat Example"
    assert facility.contact_email == "pat@example.com"
    assert facility.city == "San Martin"
    assert fuel_code.contact_name == "Pat Example"
    assert fuel_code.contact_email == "pat@example.com"
    assert fuel_code.fuel_production_facility_city == "Approved city"
    assert fuel_code.fuel_production_facility_province_state == "Approved province"
    assert fuel_code.fuel_production_facility_country == "Approved country"
    assert fuel_code.facility_nameplate_capacity == 500
    assert fuel_code.facility_nameplate_capacity_unit == QuantityUnitsEnum.Kilograms
    assert ci.fuel_production_facility_id == 4


@pytest.mark.anyio
@pytest.mark.parametrize("is_new", [True, False], ids=["create", "update"])
async def test_step1_refuses_effective_date_before_today(
    service, repo, mock_user, may_15_evening_pacific, is_new
):
    ci = _ci_application()
    payload = _step1_payload(proposed_fuel_code_effective_date=date(2026, 5, 14))

    with pytest.raises(RequestValidationError) as exc:
        if is_new:
            await service.create_draft(1, payload, mock_user)
        else:
            await service.update_step1(ci, payload, mock_user)

    assert [error["loc"] for error in exc.value.errors()] == [
        ("proposedFuelCodeEffectiveDate",)
    ]
    # Refused before anything is written, the inline facility included.
    repo.create_facility.assert_not_awaited()
    repo.create.assert_not_awaited()
    repo.update.assert_not_awaited()
    assert ci.proposed_fuel_code_effective_date == FUTURE_EFFECTIVE_DATE


@pytest.mark.anyio
@pytest.mark.parametrize("is_new", [True, False], ids=["create", "update"])
@pytest.mark.parametrize(
    "effective_date",
    [None, date(2026, 5, 15), date(2026, 5, 16)],
    ids=["blank", "today", "tomorrow"],
)
async def test_step1_accepts_blank_current_and_future_effective_dates(
    service, repo, mock_user, may_15_evening_pacific, is_new, effective_date
):
    ci = _ci_application()
    ci.pathways = []
    repo.get_status_by_name.return_value = _status("Draft", 1)
    repo.create.side_effect = lambda obj: obj
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci
    repo.create_facility = AsyncMock(side_effect=_persist_facility)
    payload = _step1_payload(proposed_fuel_code_effective_date=effective_date)

    if is_new:
        await service.create_draft(1, payload, mock_user)
        saved = repo.create.await_args.args[0]
    else:
        await service.update_step1(ci, payload, mock_user)
        saved = repo.update.await_args.args[0]

    assert saved.proposed_fuel_code_effective_date == effective_date


def test_step1_schema_blank_contact_email_is_null():
    payload = _step1_payload(facility_contact_email="   ")
    assert payload.facility_contact_email is None


SUBMITTED_OR_LATER = ["Submitted", "Recommended", "Completed", "Withdrawn"]


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", SUBMITTED_OR_LATER)
async def test_update_step1_rejects_application_after_draft(
    service, repo, mock_user, status_name
):
    ci = _ci_application(status=_status(status_name, 2))

    with pytest.raises(HTTPException) as exc:
        await service.update_step1(
            ci, _step1_payload(facility_city="Vancouver"), mock_user
        )

    assert exc.value.status_code == status.HTTP_403_FORBIDDEN
    assert ci.facility_city == "San Martin"
    repo.update.assert_not_awaited()


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_delete_draft_calls_repo(service, repo):
    ci = _ci_application()
    await service.delete_draft(ci)
    repo.delete.assert_awaited_once_with(ci)


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", SUBMITTED_OR_LATER)
async def test_delete_draft_rejects_application_after_draft(service, repo, status_name):
    ci = _ci_application(status=_status(status_name, 2))

    with pytest.raises(HTTPException) as exc:
        await service.delete_draft(ci)

    assert exc.value.status_code == status.HTTP_403_FORBIDDEN
    repo.delete.assert_not_awaited()


# ---------------------------------------------------------------------------
# Step 2 — Proposed fuel pathways
# ---------------------------------------------------------------------------


def _pathway_app_type(ident=1, name="New"):
    return SimpleNamespace(
        pathway_application_type_id=ident,
        type=name,
        description=name,
    )


def _pathway_fc_type(ident=1, name="1-year provisional"):
    return SimpleNamespace(
        pathway_fuel_code_type_id=ident,
        type=name,
        description=name,
    )


def _fuel_type_obj(ident=1, name="Biodiesel"):
    return FuelType(
        fuel_type_id=ident,
        fuel_type=name,
        units=QuantityUnitsEnum.Litres,
    )


def _fuel_code_obj(
    ident=42,
    suffix="100.4",
    prefix="C-BCLCF",
    organization_id=1,
    prefix_id=None,
):
    return SimpleNamespace(
        fuel_code_id=ident,
        prefix_id=(
            prefix_id
            if prefix_id is not None
            else {"BCLCF": 1, "C-BCLCF": 3}.get(prefix, 1)
        ),
        fuel_suffix=suffix,
        carbon_intensity=23.23,
        fuel_type_id=1,
        fuel_type=_fuel_type_obj(),
        feedstock="Corn",
        feedstock_location="Ontario, CA",
        effective_date=date(2025, 1, 1),
        expiration_date=None,
        fuel_code_prefix=FuelCodePrefix(prefix=prefix),
        organization_id=organization_id,
    )


def _transport_mode_obj(ident, name):
    return SimpleNamespace(transport_mode_id=ident, transport_mode=name)


def _transport_mode_link(name, distance, ident=1):
    return SimpleNamespace(
        transport_mode_id=ident,
        transport_mode=_transport_mode_obj(ident, name),
        distance=distance,
    )


def _transport_mode_selection(name, distance):
    return {"transportMode": name, "distance": distance}


def _new_pathway_input(**overrides):
    base = dict(
        application_type_id=1,
        fuel_code_type_id=1,
        design_data=False,
        operating_data_from=date(2025, 1, 1),
        operating_data_to=date(2025, 12, 31),
        fuel_code_id=None,
        proposed_ci=5.61,
        fuel_type_id=1,
        feedstock="Canola",
        feedstock_region="Saskatchewan",
        feedstock_transport_mode=[_transport_mode_selection("Truck", 100)],
        coproducts=None,
        finished_fuel_transport_mode=[_transport_mode_selection("Rail", 200)],
    )
    base.update(overrides)
    return PathwayInputSchema(**base)


def test_pathway_input_allows_negative_proposed_ci():
    payload = _new_pathway_input(proposed_ci=-5.61)

    assert payload.proposed_ci == Decimal("-5.61")


def test_pathway_input_allows_design_data_without_operating_dates():
    payload = _new_pathway_input(
        design_data=True,
        operating_data_from=None,
        operating_data_to=None,
    )

    assert payload.design_data is True
    assert payload.operating_data_from is None
    assert payload.operating_data_to is None


def test_pathway_input_requires_operating_dates_for_operational_data():
    with pytest.raises(RequestValidationError):
        _new_pathway_input(
            design_data=False,
            operating_data_from=None,
            operating_data_to=None,
        )


def test_pathway_input_requires_mode_level_distances():
    with pytest.raises(ValidationError):
        _new_pathway_input(feedstock_transport_mode=["Truck"])


def test_pathway_snapshots_do_not_write_removed_transport_mode_scalars():
    row = _new_pathway_input(
        feedstock_transport_mode=[_transport_mode_selection("Truck", 100)],
        finished_fuel_transport_mode=[_transport_mode_selection("Rail", 200)],
    )
    pathway = _existing_pathway(
        feedstock_transport_modes=[_transport_mode_link("Truck", 100, 1)],
        finished_fuel_transport_modes=[_transport_mode_link("Rail", 200, 2)],
    )

    before = _pathway_snapshot(pathway)
    after = _pathway_input_snapshot(row, pathway)

    assert "feedstock_transport_mode" not in before
    assert "finished_fuel_transport_mode" not in before
    assert "feedstock_transport_mode" not in after
    assert "finished_fuel_transport_mode" not in after
    assert before["feedstock_transport_mode_details"] == [
        {"transportMode": "Truck", "distance": 100}
    ]
    assert after["finished_fuel_transport_mode_details"] == [
        {"transportMode": "Rail", "distance": 200}
    ]


def test_transport_mode_details_from_any_preserves_mixed_null_distances():
    details = _transport_mode_details_from_any(
        [
            _transport_mode_selection("Truck", 100),
            _transport_mode_selection("Rail", None),
        ]
    )

    assert details == [
        {"transportMode": "Truck", "distance": 100},
        {"transportMode": "Rail", "distance": None},
    ]


def _existing_pathway(**overrides):
    base = dict(
        pathway_id=1,
        application_type_id=1,
        fuel_code_type_id=1,
        design_data=False,
        operating_data_from=date(2025, 1, 1),
        operating_data_to=date(2025, 12, 31),
        fuel_code_id=None,
        proposed_ci=5.61,
        fuel_type_id=1,
        feedstock="Canola",
        feedstock_region="Saskatchewan",
        feedstock_transport_modes=[_transport_mode_link("Truck", 100, 1)],
        coproducts=None,
        co_processed="No",
        additional_attributes=[],
        finished_fuel_transport_modes=[_transport_mode_link("Rail", 200, 2)],
        group_uuid="pathway-group-1",
        version=0,
        action_type=ActionTypeEnum.CREATE,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def _stub_step2_lookups(repo, *, with_fuel_code=False):
    repo.get_pathway_application_types.return_value = [
        _pathway_app_type(1, "New"),
        _pathway_app_type(2, "Renewal"),
    ]
    repo.get_pathway_fuel_code_types.return_value = [
        _pathway_fc_type(1, "1-year provisional"),
        _pathway_fc_type(2, "3-year"),
    ]
    repo.get_fuel_types.return_value = [_fuel_type_obj(1, "Biodiesel")]
    repo.get_fuel_codes_by_ids.return_value = (
        [_fuel_code_obj()] if with_fuel_code else []
    )
    repo.get_transport_modes.return_value = [
        _transport_mode_obj(1, "Truck"),
        _transport_mode_obj(2, "Rail"),
    ]


def test_pathway_change_logs_from_versions_returns_empty_when_no_supplemental_edit():
    create_date = datetime(2026, 1, 1, tzinfo=timezone.utc)
    versions = [
        _existing_pathway(
            pathway_id=101,
            ci_application_id=10,
            group_uuid="pathway-group-1",
            version=0,
            action_type=ActionTypeEnum.CREATE,
            create_date=create_date,
            create_user="creator",
        ),
    ]

    assert _pathway_change_logs_from_versions(versions, original_group_uuids=None) == []


def test_pathway_change_logs_from_versions_skips_original_create_logs_update_delete():
    create_date = datetime(2026, 1, 1, tzinfo=timezone.utc)
    update_date = datetime(2026, 2, 1, tzinfo=timezone.utc)
    delete_date = datetime(2026, 3, 1, tzinfo=timezone.utc)
    versions = [
        _existing_pathway(
            pathway_id=101,
            ci_application_id=10,
            group_uuid="pathway-group-1",
            version=0,
            action_type=ActionTypeEnum.CREATE,
            create_date=create_date,
            create_user="creator",
        ),
        _existing_pathway(
            pathway_id=102,
            ci_application_id=10,
            group_uuid="pathway-group-1",
            version=1,
            action_type=ActionTypeEnum.UPDATE,
            feedstock="Camelina",
            proposed_ci=6.25,
            create_date=create_date,
            create_user="creator",
            update_date=update_date,
            update_user="editor",
        ),
        _existing_pathway(
            pathway_id=103,
            ci_application_id=10,
            group_uuid="pathway-group-1",
            version=2,
            action_type=ActionTypeEnum.DELETE,
            feedstock="Camelina",
            proposed_ci=6.25,
            create_date=create_date,
            create_user="creator",
            update_date=delete_date,
            update_user="deleter",
        ),
    ]

    logs = _pathway_change_logs_from_versions(
        versions, original_group_uuids={"pathway-group-1"}
    )

    assert [log.action_type for log in logs] == [
        ActionTypeEnum.UPDATE.value,
        ActionTypeEnum.DELETE.value,
    ]

    update_log = logs[0]
    assert update_log.changed_at == update_date
    assert update_log.changed_by == "editor"
    assert update_log.before_snapshot["feedstock"] == "Canola"
    assert update_log.after_snapshot["feedstock"] == "Camelina"
    assert update_log.changed_fields == {
        "proposed_ci": {"old": 5.61, "new": 6.25},
        "feedstock": {"old": "Canola", "new": "Camelina"},
    }

    delete_log = logs[1]
    assert delete_log.changed_at == delete_date
    assert delete_log.changed_by == "deleter"
    assert delete_log.before_snapshot["feedstock"] == "Camelina"
    assert delete_log.after_snapshot is None
    assert delete_log.changed_fields["feedstock"] == {
        "old": "Camelina",
        "new": None,
    }
    assert delete_log.changed_fields["proposed_ci"] == {
        "old": 6.25,
        "new": None,
    }


def test_pathway_change_logs_from_versions_shows_supplemental_additions_as_added():
    add_date = datetime(2026, 2, 1, tzinfo=timezone.utc)
    versions = [
        _existing_pathway(
            pathway_id=201,
            ci_application_id=10,
            group_uuid="pathway-group-new",
            version=0,
            action_type=ActionTypeEnum.CREATE,
            create_date=add_date,
            create_user="supplier",
        ),
    ]

    logs = _pathway_change_logs_from_versions(
        versions, original_group_uuids={"pathway-group-original"}
    )

    assert [log.action_type for log in logs] == [ActionTypeEnum.CREATE.value]

    create_log = logs[0]
    assert create_log.changed_at == add_date
    assert create_log.changed_by == "supplier"
    assert create_log.before_snapshot is None
    assert create_log.after_snapshot["feedstock"] == "Canola"
    assert create_log.changed_fields["feedstock"] == {"old": None, "new": "Canola"}


def _additional_attribute(ident, name, display_order):
    return AdditionalAttribute(
        additional_attribute_id=ident,
        key=f"attribute_{ident}",
        name=name,
        active=True,
        display_order=display_order,
    )


def _attribute_link(attribute):
    return SimpleNamespace(
        additional_attribute_id=attribute.additional_attribute_id,
        additional_attribute=attribute,
    )


def test_pathway_change_logs_record_co_processing_and_attribute_only_edits():
    create_date = datetime(2026, 1, 1, tzinfo=timezone.utc)
    update_date = datetime(2026, 2, 1, tzinfo=timezone.utc)
    winter = _additional_attribute(10, "Winter mode", 10)
    ccs = _additional_attribute(1, "Carbon Capture and Storage (CCS)", 1)
    versions = [
        _existing_pathway(
            pathway_id=101,
            ci_application_id=10,
            group_uuid="pathway-group-1",
            version=0,
            action_type=ActionTypeEnum.CREATE,
            create_date=create_date,
            create_user="creator",
        ),
        _existing_pathway(
            pathway_id=102,
            ci_application_id=10,
            group_uuid="pathway-group-1",
            version=1,
            action_type=ActionTypeEnum.UPDATE,
            co_processed="Yes - FCC",
            additional_attributes=[_attribute_link(winter), _attribute_link(ccs)],
            create_date=create_date,
            create_user="creator",
            update_date=update_date,
            update_user="editor",
        ),
    ]

    logs = _pathway_change_logs_from_versions(
        versions, original_group_uuids={"pathway-group-1"}
    )

    assert len(logs) == 1
    assert logs[0].changed_fields == {
        "co_processed": {"old": "No", "new": "Yes - FCC"},
        "additional_attributes": {
            "old": [],
            "new": ["Carbon Capture and Storage (CCS)", "Winter mode"],
        },
    }
    assert logs[0].after_snapshot["additional_attributes"] == [
        "Carbon Capture and Storage (CCS)",
        "Winter mode",
    ]


def test_pathway_input_snapshot_normalizes_co_processing_and_attributes():
    ccs = _additional_attribute(1, "Carbon Capture and Storage (CCS)", 1)
    row = _new_pathway_input(co_processed="Yes - DHT", additional_attribute_ids=[1])
    new_pathway = _existing_pathway(additional_attributes=[_attribute_link(ccs)])

    snapshot = _pathway_input_snapshot(row, new_pathway)

    assert snapshot["co_processed"] == "Yes - DHT"
    assert type(snapshot["co_processed"]) is str
    assert snapshot["additional_attributes"] == ["Carbon Capture and Storage (CCS)"]


@pytest.mark.anyio
async def test_update_step2_replaces_pathways_and_description(service, repo, mock_user):
    ci = _ci_application()
    ci.pathways = []
    _stub_step2_lookups(repo)
    repo.replace_pathways.return_value = []
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    payload = CIApplicationStep2Schema(
        pathways=[_new_pathway_input()],
        pathway_description="Uses CCS",
    )

    result = await service.update_step2(ci, payload, mock_user)

    repo.replace_pathways.assert_awaited_once()
    args, _ = repo.replace_pathways.await_args
    assert args[0] == ci.ci_application_id
    new_rows = args[1]
    assert len(new_rows) == 1
    assert new_rows[0].application_type_id == 1
    assert new_rows[0].create_user == "ci_applicant_user"
    assert new_rows[0].action_type == ActionTypeEnum.CREATE

    assert ci.pathway_description == "Uses CCS"
    assert ci.action_type == ActionTypeEnum.UPDATE
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_update_step2_allows_negative_proposed_ci(service, repo, mock_user):
    ci = _ci_application()
    ci.pathways = []
    _stub_step2_lookups(repo)
    repo.replace_pathways.return_value = []
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    payload = CIApplicationStep2Schema(
        pathways=[_new_pathway_input(proposed_ci=-5.61)],
    )

    await service.update_step2(ci, payload, mock_user)

    repo.replace_pathways.assert_awaited_once()
    args, _ = repo.replace_pathways.await_args
    assert args[1][0].proposed_ci == Decimal("-5.61")


@pytest.mark.anyio
async def test_update_step2_allows_requested_supplemental_edit_and_adds_changelog(
    service, repo, mock_user
):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.pathway_supplemental_edit_enabled = True
    ci.pathway_changes_requested_at = datetime(2026, 6, 10, tzinfo=timezone.utc)
    ci.pathway_changes_requested_by = "idir_user"
    ci.document_upload_enabled = True
    ci.document_changes_requested_at = datetime(2026, 6, 11, tzinfo=timezone.utc)
    ci.document_changes_requested_by = "idir_user"
    ci.pathways = []
    ci.verification_1_user_id = 22
    ci.verification_1_date = datetime(2026, 5, 19, tzinfo=timezone.utc)
    _stub_step2_lookups(repo)
    repo.replace_pathways.return_value = []
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    payload = CIApplicationStep2Schema(
        pathways=[_new_pathway_input()],
        pathway_description="Supplemental update",
    )

    result = await service.update_step2(ci, payload, mock_user)

    assert ci.ci_application_status.status == "Submitted"
    assert ci.verification_1_user_id == 22
    assert ci.verification_1_date == datetime(2026, 5, 19, tzinfo=timezone.utc)
    assert ci.pathway_supplemental_edit_enabled is False
    assert ci.pathway_changes_requested_at is None
    assert ci.pathway_changes_requested_by is None
    assert ci.document_upload_enabled is True
    assert ci.document_changes_requested_at == datetime(
        2026, 6, 11, tzinfo=timezone.utc
    )
    assert ci.document_changes_requested_by == "idir_user"
    repo.add_history.assert_awaited_once()
    snapshot = repo.add_history.await_args.kwargs["snapshot"]
    assert snapshot["event"] == "supplemental_pathways_updated"
    assert snapshot["after"][0]["feedstock"] == "Canola"
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_update_step2_records_pathway_versions_for_change_log(
    service, repo, mock_user
):
    before_update = datetime.now(timezone.utc)
    ci = _ci_application(status=_status("Submitted", 2))
    ci.pathway_supplemental_edit_enabled = True
    ci.pathway_changes_requested_at = datetime(2026, 6, 10, tzinfo=timezone.utc)
    ci.pathway_changes_requested_by = "idir_user"
    first_pathway_create_date = datetime(2026, 1, 5, tzinfo=timezone.utc)
    second_pathway_create_date = datetime(2026, 1, 6, tzinfo=timezone.utc)
    ci.pathways = [
        _existing_pathway(
            pathway_id=1,
            group_uuid="pathway-group-1",
            create_date=first_pathway_create_date,
            create_user="original_user",
        ),
        _existing_pathway(
            pathway_id=2,
            group_uuid="pathway-group-2",
            feedstock="Soy",
            additional_attributes=[SimpleNamespace(additional_attribute_id=7)],
            create_date=second_pathway_create_date,
            create_user="original_user",
        ),
    ]
    _stub_step2_lookups(repo)
    repo.replace_pathways.side_effect = (
        lambda _ci_id, rows, preserve_history=False: rows
    )
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = _ci_application(status=_status("Submitted", 2))
    repo.get_by_id.return_value.pathways = []

    payload = CIApplicationStep2Schema(
        pathways=[
            _new_pathway_input(
                pathway_id=1,
                feedstock="Camelina",
                feedstock_transport_mode=[_transport_mode_selection("Truck", 125)],
            ),
            _new_pathway_input(feedstock="Tallow"),
        ],
        pathway_description="Supplemental update",
    )

    await service.update_step2(ci, payload, mock_user)

    repo.replace_pathways.assert_awaited_once()
    args, kwargs = repo.replace_pathways.await_args
    assert kwargs["preserve_history"] is True
    version_rows = args[1]
    assert len(version_rows) == 3

    update_row = version_rows[0]
    assert update_row.group_uuid == "pathway-group-1"
    assert update_row.version == 1
    assert update_row.action_type == ActionTypeEnum.UPDATE
    assert update_row.create_date == first_pathway_create_date
    assert update_row.create_user == "original_user"
    assert update_row.update_date >= before_update
    assert update_row.update_user == mock_user.keycloak_username
    assert update_row.feedstock == "Camelina"
    assert update_row.feedstock_transport_modes[0].distance == 125

    create_row = version_rows[1]
    assert create_row.action_type == ActionTypeEnum.CREATE
    assert create_row.version == 0
    assert create_row.feedstock == "Tallow"

    delete_row = version_rows[2]
    assert delete_row.group_uuid == "pathway-group-2"
    assert delete_row.version == 1
    assert delete_row.action_type == ActionTypeEnum.DELETE
    assert delete_row.create_date == second_pathway_create_date
    assert delete_row.create_user == "original_user"
    assert delete_row.update_date == update_row.update_date
    assert delete_row.update_user == mock_user.keycloak_username
    assert delete_row.feedstock == "Soy"
    assert [
        link.additional_attribute_id for link in delete_row.additional_attributes
    ] == [7]


@pytest.mark.anyio
async def test_update_step2_attaches_attribute_lookups_to_saved_pathways(
    service, repo, mock_user
):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.pathway_supplemental_edit_enabled = True
    ci.pathways = [_existing_pathway(pathway_id=1, group_uuid="pathway-group-1")]
    ccs = _additional_attribute(1, "Carbon Capture and Storage (CCS)", 1)
    winter = _additional_attribute(10, "Winter mode", 10)
    _stub_step2_lookups(repo)
    repo.get_additional_attributes.return_value = [ccs, winter]
    repo.replace_pathways.side_effect = (
        lambda _ci_id, rows, preserve_history=False: rows
    )
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = _ci_application(status=_status("Submitted", 2))
    repo.get_by_id.return_value.pathways = []

    payload = CIApplicationStep2Schema(
        pathways=[
            _new_pathway_input(
                pathway_id=1,
                co_processed="Yes - FCC",
                additional_attribute_ids=[10, 1, 10],
            )
        ],
    )

    await service.update_step2(ci, payload, mock_user)

    saved = repo.replace_pathways.await_args.args[1][0]
    assert saved.co_processed == "Yes - FCC"
    # The lookup rows are attached, so the response can serialize the new
    # rows without a lazy load.
    assert [link.additional_attribute for link in saved.additional_attributes] == [
        winter,
        ccs,
    ]
    snapshot = repo.add_history.await_args.kwargs["snapshot"]
    assert snapshot["before"][0]["co_processed"] == "No"
    assert snapshot["before"][0]["additional_attributes"] == []
    assert snapshot["after"][0]["co_processed"] == "Yes - FCC"
    assert snapshot["after"][0]["additional_attributes"] == [
        "Carbon Capture and Storage (CCS)",
        "Winter mode",
    ]


@pytest.mark.anyio
async def test_update_step2_rejects_unrequested_submitted_edit(
    service, repo, mock_user
):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.pathway_supplemental_edit_enabled = False
    ci.pathway_changes_requested_at = None

    with pytest.raises(HTTPException) as exc:
        await service.update_step2(
            ci,
            CIApplicationStep2Schema(pathways=[_new_pathway_input()]),
            mock_user,
        )

    assert exc.value.status_code == 400
    repo.replace_pathways.assert_not_awaited()


@pytest.mark.anyio
async def test_update_step2_rejects_renewal_without_fuel_code(service, repo, mock_user):
    ci = _ci_application()
    _stub_step2_lookups(repo)

    payload = CIApplicationStep2Schema(
        pathways=[_new_pathway_input(application_type_id=2, fuel_code_id=None)],
    )

    with pytest.raises(Exception) as exc:
        await service.update_step2(ci, payload, mock_user)
    assert "fuel code iteration" in str(exc.value)
    repo.replace_pathways.assert_not_called()


@pytest.mark.anyio
async def test_update_step2_rejects_new_with_fuel_code(service, repo, mock_user):
    ci = _ci_application()
    _stub_step2_lookups(repo, with_fuel_code=True)

    payload = CIApplicationStep2Schema(
        pathways=[_new_pathway_input(application_type_id=1, fuel_code_id=42)],
    )

    with pytest.raises(Exception) as exc:
        await service.update_step2(ci, payload, mock_user)
    assert "must not reference" in str(exc.value)
    repo.replace_pathways.assert_not_called()


@pytest.mark.anyio
async def test_update_step2_renewal_with_valid_fuel_code(service, repo, mock_user):
    ci = _ci_application()
    ci.pathways = []
    _stub_step2_lookups(repo, with_fuel_code=True)
    repo.replace_pathways.return_value = []
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    payload = CIApplicationStep2Schema(
        pathways=[_new_pathway_input(application_type_id=2, fuel_code_id=42)],
    )

    result = await service.update_step2(ci, payload, mock_user)
    assert isinstance(result, CIApplicationSchema)
    repo.replace_pathways.assert_awaited_once()


@pytest.mark.anyio
async def test_update_step2_renewal_rejects_other_org_fuel_code(
    service, repo, mock_user
):
    """A renewal cannot reference a fuel code owned by another organization."""
    ci = _ci_application()  # organization_id == 1
    ci.pathways = []
    _stub_step2_lookups(repo, with_fuel_code=True)
    # Fuel code 42 is owned by a different organization.
    repo.get_fuel_codes_by_ids.return_value = [_fuel_code_obj(organization_id=2)]
    repo.replace_pathways.return_value = []
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    payload = CIApplicationStep2Schema(
        pathways=[_new_pathway_input(application_type_id=2, fuel_code_id=42)],
    )

    with pytest.raises(HTTPException) as exc:
        await service.update_step2(ci, payload, mock_user)
    assert exc.value.status_code == 403
    repo.replace_pathways.assert_not_awaited()


@pytest.mark.anyio
async def test_step2_schema_requires_at_least_one_pathway():
    import pydantic

    with pytest.raises(pydantic.ValidationError):
        CIApplicationStep2Schema(pathways=[])


@pytest.mark.anyio
async def test_pathway_input_rejects_inverted_dates():
    with pytest.raises((ValidationError, RequestValidationError)):
        _new_pathway_input(
            operating_data_from=date(2025, 12, 31),
            operating_data_to=date(2025, 1, 1),
        )


# ---------------------------------------------------------------------------
# Step 3 — Documents & GHGenius modelling
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_update_step3_succeeds_when_required_present(service, repo, mock_user):
    ci = _ci_application()
    repo.get_document_categories.return_value = [
        "technical_report",
        "ghgenius_model",
    ]
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    from lcfs.web.api.ci_application.schema import CIApplicationStep3Schema

    payload = CIApplicationStep3Schema(supporting_document_other="Extra notes")
    result = await service.update_step3(ci, payload, mock_user)

    assert ci.supporting_document_other == "Extra notes"
    assert ci.action_type == ActionTypeEnum.UPDATE
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_update_step3_succeeds_when_documents_missing(service, repo, mock_user):
    # The mandatory Technical report / GHGenius upload validation is disabled
    # for the simplified Step 3 flow (#4669), so saving proceeds even with no
    # documents uploaded. The check is retained behind CI_STEP3_REQUIRE_DOCUMENTS.
    ci = _ci_application()
    repo.get_document_categories.return_value = []
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    from lcfs.web.api.ci_application.schema import CIApplicationStep3Schema

    payload = CIApplicationStep3Schema(supporting_document_other="Extra notes")
    result = await service.update_step3(ci, payload, mock_user)

    assert ci.supporting_document_other == "Extra notes"
    assert ci.action_type == ActionTypeEnum.UPDATE
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_update_step3_closes_documentation_request(service, repo, mock_user):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.document_upload_enabled = True
    ci.document_changes_requested_at = datetime(2026, 6, 10, tzinfo=timezone.utc)
    ci.document_changes_requested_by = "idir_user"
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    from lcfs.web.api.ci_application.schema import CIApplicationStep3Schema

    payload = CIApplicationStep3Schema(supporting_document_other="Extra notes")
    result = await service.update_step3(ci, payload, mock_user)

    assert ci.document_upload_enabled is False
    assert ci.document_changes_requested_at is None
    assert ci.document_changes_requested_by is None
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", SUBMITTED_OR_LATER)
async def test_update_step3_rejects_application_after_draft_without_request(
    service, repo, mock_user, status_name
):
    from lcfs.web.api.ci_application.schema import CIApplicationStep3Schema

    ci = _ci_application(status=_status(status_name, 2))
    ci.document_upload_enabled = False

    with pytest.raises(HTTPException) as exc:
        await service.update_step3(
            ci, CIApplicationStep3Schema(supporting_document_other="X"), mock_user
        )

    assert exc.value.status_code == status.HTTP_403_FORBIDDEN
    assert ci.supporting_document_other is None
    repo.update.assert_not_awaited()


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", ["Recommended", "Completed", "Withdrawn"])
async def test_update_step3_only_closes_request_on_submitted_application(
    service, repo, mock_user, status_name
):
    """Documentation is only ever requested on a Submitted application; a
    flag left set past that cannot be used to edit or to clear it."""
    from lcfs.web.api.ci_application.schema import CIApplicationStep3Schema

    ci = _ci_application(status=_status(status_name, 2))
    ci.document_upload_enabled = True

    with pytest.raises(HTTPException) as exc:
        await service.update_step3(
            ci, CIApplicationStep3Schema(supporting_document_other="X"), mock_user
        )

    assert exc.value.status_code == status.HTTP_403_FORBIDDEN
    assert ci.document_upload_enabled is True
    repo.update.assert_not_awaited()


# ---------------------------------------------------------------------------
# Step 4 — Sign & submit
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_generate_fuel_codes_requires_verification_2_for_medium_risk(
    service, repo, mock_user
):
    # Medium risk now joins High in requiring Verification 2 before fuel codes
    # can be generated (#4741). Previously Medium completed after Verification 1.
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Medium")

    with pytest.raises(HTTPException) as exc:
        await service.generate_fuel_codes(ci, mock_user)

    assert exc.value.status_code == 400
    assert "Required verification" in exc.value.detail


@pytest.mark.anyio
async def test_generate_fuel_codes_allows_medium_after_verification_2(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Medium")
    ci.verification_2_date = datetime(2026, 5, 3, tzinfo=timezone.utc)
    ci.verification_2_risk_assessment = "Medium"
    _stub_generation_dependencies(service, repo, ci)

    result = await service.generate_fuel_codes(ci, mock_user)

    assert isinstance(result, CIApplicationSchema)
    assert len(ci.generated_fuel_code_associations) == 1
    repo.update.assert_awaited_once()


@pytest.mark.anyio
async def test_generate_fuel_codes_allows_low_after_verification_1(
    service, repo, mock_user
):
    # Low risk is explicitly unchanged by #4741: still completes after
    # Verification 1 with no Verification 2 required.
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    _stub_generation_dependencies(service, repo, ci)

    result = await service.generate_fuel_codes(ci, mock_user)

    assert isinstance(result, CIApplicationSchema)
    assert len(ci.generated_fuel_code_associations) == 1
    repo.update.assert_awaited_once()


@pytest.mark.anyio
async def test_generate_fuel_codes_generates_unique_four_digit_suffixes(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    ci.pathways = [
        _generation_pathway(pathway_id=1),
        _generation_pathway(pathway_id=2),
        _generation_pathway(pathway_id=3),
    ]
    _stub_generation_dependencies(service, repo, ci)
    service.fuel_repo.get_next_available_fuel_code_by_prefix.return_value = "1000.0"

    await service.generate_fuel_codes(ci, mock_user)

    generated_suffixes = [
        association.fuel_code.fuel_suffix
        for association in ci.generated_fuel_code_associations
    ]
    assert generated_suffixes == ["1000.0", "1001.0", "1002.0"]


@pytest.mark.anyio
async def test_generate_fuel_codes_reserves_iterations_per_prefix(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    bclcf_source = _fuel_code_obj(ident=10, suffix="1000.0", prefix="BCLCF")
    c_bclcf_source = _fuel_code_obj(ident=11, suffix="1000.0", prefix="C-BCLCF")
    ci.pathways = [
        _generation_pathway(pathway_id=1, fuel_code_id=10, fuel_code=bclcf_source),
        _generation_pathway(pathway_id=2, fuel_code_id=11, fuel_code=c_bclcf_source),
    ]
    _stub_generation_dependencies(service, repo, ci)
    service.fuel_repo.get_fuel_code_prefixes.return_value = [
        SimpleNamespace(fuel_code_prefix_id=1, prefix="BCLCF"),
        SimpleNamespace(fuel_code_prefix_id=3, prefix="C-BCLCF"),
    ]
    next_sub_version = (
        service.fuel_repo.get_next_available_sub_version_fuel_code_by_prefix
    )
    next_sub_version.return_value = "1000.1"

    await service.generate_fuel_codes(ci, mock_user)

    generated_suffixes = [
        association.fuel_code.fuel_suffix
        for association in ci.generated_fuel_code_associations
    ]
    generated_codes = [
        (
            association.fuel_code.fuel_code_prefix.prefix,
            association.fuel_code.fuel_suffix,
        )
        for association in ci.generated_fuel_code_associations
    ]
    assert generated_suffixes == ["1000.1", "1000.1"]
    assert generated_codes == [("BCLCF", "1000.1"), ("C-BCLCF", "1000.1")]


@pytest.mark.anyio
async def test_generate_fuel_codes_passes_prefix_reservations_to_iteration_lookup(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    source = _fuel_code_obj(ident=10, suffix="1000.0", prefix="BCLCF")
    ci.pathways = [
        _generation_pathway(pathway_id=1, fuel_code_id=10, fuel_code=source),
        _generation_pathway(pathway_id=2, fuel_code_id=11, fuel_code=source),
    ]
    _stub_generation_dependencies(service, repo, ci)
    observed_reservations = []

    async def next_sub_version(fuel_suffix, prefix_id, reserved_suffixes=None):
        observed_reservations.append(set(reserved_suffixes or set()))
        return "1000.1"

    service.fuel_repo.get_next_available_sub_version_fuel_code_by_prefix.side_effect = (
        next_sub_version
    )

    await service.generate_fuel_codes(ci, mock_user)

    assert observed_reservations == [set(), {"1000.1"}]


@pytest.mark.anyio
async def test_generate_fuel_codes_reserves_rollover_numbers_across_prefixes(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    sources = [
        _fuel_code_obj(ident=10, suffix="999.9", prefix="BCLCF"),
        _fuel_code_obj(ident=11, suffix="999.9", prefix="C-BCLCF"),
    ]
    ci.pathways = [
        _generation_pathway(
            pathway_id=index,
            fuel_code_id=source.fuel_code_id,
            fuel_code=source,
        )
        for index, source in enumerate(sources, start=1)
    ]
    _stub_generation_dependencies(service, repo, ci)
    service.fuel_repo.get_fuel_code_prefixes.return_value = [
        SimpleNamespace(fuel_code_prefix_id=1, prefix="BCLCF"),
        SimpleNamespace(fuel_code_prefix_id=3, prefix="C-BCLCF"),
    ]
    next_sub_version = (
        service.fuel_repo.get_next_available_sub_version_fuel_code_by_prefix
    )
    next_sub_version.return_value = "1000.0"

    await service.generate_fuel_codes(ci, mock_user)

    assert [
        association.fuel_code.fuel_suffix
        for association in ci.generated_fuel_code_associations
    ] == ["1000.0", "1001.0"]


@pytest.mark.anyio
async def test_generate_fuel_codes_requires_verification_2_for_high_risk(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("High")

    with pytest.raises(HTTPException) as exc:
        await service.generate_fuel_codes(ci, mock_user)

    assert exc.value.status_code == 400
    assert "Required verification" in exc.value.detail


@pytest.mark.anyio
async def test_generate_fuel_codes_allows_high_after_verification_2(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("High")
    ci.verification_2_date = datetime(2026, 5, 3, tzinfo=timezone.utc)
    ci.verification_2_risk_assessment = "High"
    _stub_generation_dependencies(service, repo, ci)

    result = await service.generate_fuel_codes(ci, mock_user)

    assert isinstance(result, CIApplicationSchema)
    assert len(ci.generated_fuel_code_associations) == 1
    created_fuel_code = ci.generated_fuel_code_associations[0].fuel_code
    assert created_fuel_code.edrms == "EDRMS-123"
    assert created_fuel_code.fuel_code_status.status.value == "Draft"
    repo.update.assert_awaited_once()


@pytest.mark.anyio
async def test_generate_fuel_codes_copies_details_from_linked_pathway_facility(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("High")
    application_facility = SimpleNamespace(
        fuel_production_facility_id=77,
        city="Application City",
        province_state="Application Province",
        country="Application Country",
        nameplate_capacity=100,
        nameplate_capacity_unit=QuantityUnitsEnum.Litres,
        contact_name="Application Contact",
        contact_email="application@example.com",
    )
    pathway_facility = SimpleNamespace(
        fuel_production_facility_id=88,
        city="Pathway City",
        province_state="Pathway Province",
        country="Pathway Country",
        nameplate_capacity=200,
        nameplate_capacity_unit=QuantityUnitsEnum.Kilograms,
        contact_name="Pathway Contact",
        contact_email="pathway@example.com",
    )
    ci.fuel_production_facility = application_facility
    ci.pathways[0].fuel_production_facility_id = 88
    ci.pathways[0].fuel_production_facility = pathway_facility
    ci.verification_2_date = datetime(2026, 5, 3, tzinfo=timezone.utc)
    ci.verification_2_risk_assessment = "High"
    _stub_generation_dependencies(service, repo, ci)

    await service.generate_fuel_codes(ci, mock_user)

    generated = ci.generated_fuel_code_associations[0].fuel_code
    assert generated.fuel_production_facility_id == 88
    assert generated.fuel_production_facility_city == "Pathway City"
    assert generated.fuel_production_facility_province_state == "Pathway Province"
    assert generated.fuel_production_facility_country == "Pathway Country"
    assert generated.facility_nameplate_capacity == 200
    assert generated.facility_nameplate_capacity_unit == QuantityUnitsEnum.Kilograms
    assert generated.contact_name == "Pathway Contact"
    assert generated.contact_email == "pathway@example.com"


@pytest.mark.anyio
@pytest.mark.parametrize("facility_source", ["application", "pathway", "legacy"])
async def test_generate_fuel_codes_prefix_uses_the_effective_facility_country(
    service, repo, mock_user, facility_source
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    ci.facility_country = "Argentina"
    facility = SimpleNamespace(
        fuel_production_facility_id=77,
        city="Example City",
        province_state="BC",
        country="Canada",
        nameplate_capacity=100,
        nameplate_capacity_unit=QuantityUnitsEnum.Litres,
        contact_name="Example Contact",
        contact_email="contact@example.com",
    )
    if facility_source == "application":
        ci.fuel_production_facility = facility
    elif facility_source == "pathway":
        ci.pathways[0].fuel_production_facility = facility
    _stub_generation_dependencies(service, repo, ci)
    service.fuel_repo.get_fuel_code_prefixes.return_value.append(
        SimpleNamespace(fuel_code_prefix_id=3, prefix="C-BCLCF")
    )

    await service.generate_fuel_codes(ci, mock_user)

    generated = ci.generated_fuel_code_associations[0].fuel_code
    if facility_source == "legacy":
        assert generated.prefix_id == 1
        assert generated.fuel_production_facility_country == "Argentina"
    else:
        assert generated.prefix_id == 3
        assert generated.fuel_production_facility_country == "Canada"


def _step4_payload(**overrides):
    from lcfs.web.api.ci_application.schema import CIApplicationStep4Schema

    base = dict(
        declaration_information_true=True,
        declaration_response_8_weeks=True,
        declaration_section_20_6=True,
        consultant_consent=False,
        consultant_name=None,
        consultant_company=None,
        consultant_email=None,
    )
    base.update(overrides)
    return CIApplicationStep4Schema(**base)


def _step4_draft_payload(**overrides):
    from lcfs.web.api.ci_application.schema import CIApplicationStep4DraftSchema

    base = dict(
        consultant_consent=False,
        consultant_name=None,
        consultant_company=None,
        consultant_email=None,
    )
    base.update(overrides)
    return CIApplicationStep4DraftSchema(**base)


def _draft_ci_with_pathways():
    """Draft CI with one pathway present (sentinel; the count check is all that matters)."""
    ci = _ci_application(status=_status("Draft", 1))
    ci.pathways = [True]
    return ci


def _generation_pathway(**overrides):
    base = dict(
        pathway_id=1,
        ci_application_id=10,
        application_type_id=1,
        application_type=_pathway_app_type(),
        fuel_code_type_id=1,
        fuel_code_type=_pathway_fc_type(),
        design_data=False,
        operating_data_from=date(2026, 1, 1),
        fuel_code_id=None,
        fuel_code=None,
        proposed_ci=5.61,
        operating_data_to=date(2026, 12, 31),
        fuel_type_id=1,
        fuel_type=_fuel_type_obj(),
        feedstock="Canola",
        feedstock_region="Saskatchewan",
        feedstock_transport_modes=[_transport_mode_link("Truck", 100, 1)],
        coproducts=None,
        co_processed="No",
        additional_attributes=[],
        finished_fuel_transport_modes=[_transport_mode_link("Rail", 200, 2)],
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def _submitted_ci_for_generation(risk="Medium"):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.signature_user = "signing-user"
    ci.signature_date_time = datetime(2026, 5, 1, 19, tzinfo=timezone.utc)
    ci.preliminary_risk_assessment = risk
    ci.priority_score = 10
    ci.verification_1_date = datetime(2026, 5, 2, tzinfo=timezone.utc)
    ci.verification_2_date = None
    ci.verification_2_risk_assessment = None
    ci.verification_2_priority_score = None
    ci.generated_fuel_codes = []
    ci.generated_fuel_code_associations = []
    ci.pathways = [_generation_pathway()]
    return ci


def _stub_generation_dependencies(service, repo, ci):
    service.fuel_repo = AsyncMock()
    service.fuel_repo.get_fuel_code_prefixes.return_value = [
        SimpleNamespace(fuel_code_prefix_id=1, prefix="BCLCF")
    ]
    service.fuel_repo.get_fuel_status_by_status.return_value = SimpleNamespace(
        fuel_code_status_id=1,
        status=SimpleNamespace(value="Draft"),
    )
    service.fuel_repo.get_transport_modes.return_value = [
        SimpleNamespace(transport_mode_id=1, transport_mode="Truck"),
        SimpleNamespace(transport_mode_id=2, transport_mode="Rail"),
    ]
    service.fuel_repo.get_next_available_fuel_code_by_prefix.return_value = "001.0"

    next_fuel_code_id = 100

    async def create_fuel_code(fuel_code):
        nonlocal next_fuel_code_id
        fuel_code.fuel_code_id = next_fuel_code_id
        next_fuel_code_id += 1
        prefix_name = next(
            (
                prefix.prefix
                for prefix in service.fuel_repo.get_fuel_code_prefixes.return_value
                if prefix.fuel_code_prefix_id == fuel_code.prefix_id
            ),
            "BCLCF",
        )
        fuel_code.fuel_code_prefix = FuelCodePrefix(
            fuel_code_prefix_id=fuel_code.prefix_id, prefix=prefix_name
        )
        fuel_code.fuel_code_status = FuelCodeStatus(
            fuel_code_status_id=1,
            status=FuelCodeStatusEnum.Draft,
        )
        fuel_code.fuel_type = _fuel_type_obj()
        return fuel_code

    service.fuel_repo.create_fuel_code.side_effect = create_fuel_code
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci


def _reloaded_ci(ci):
    """
    Mimics the fresh ``get_by_id`` reload after persisting state changes:
    a separate SimpleNamespace mirroring ``ci`` but with pathways
    cleared, so the response serializer doesn't walk the sentinel
    placeholder while leaving the in-test ``ci`` object untouched.
    """
    return SimpleNamespace(**{**ci.__dict__, "pathways": []})


@pytest.mark.anyio
async def test_update_generated_fuel_code_clearing_required_date_raises_validation(
    service, repo, mock_user
):
    """Clearing a required NOT NULL field returns a validation error, not a 500 (#4653)."""
    from lcfs.web.api.ci_application.schema import CIGeneratedFuelCodeUpdateSchema
    from lcfs.web.exception.exceptions import ValidationErrorException

    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    _stub_generation_dependencies(service, repo, ci)
    await service.generate_fuel_codes(ci, mock_user)
    fuel_code_id = ci.generated_fuel_code_associations[0].fuel_code_id
    repo.update.reset_mock()

    payload = CIGeneratedFuelCodeUpdateSchema(applicationDate=None)

    with pytest.raises(ValidationErrorException) as exc:
        await service.update_generated_fuel_code(
            ci, str(fuel_code_id), payload, mock_user
        )

    assert exc.value.errors["errors"][0]["fields"] == ["applicationDate"]
    # The cleared value never reached the database.
    repo.update.assert_not_awaited()


@pytest.mark.anyio
async def test_generated_fuel_codes_carry_and_save_additional_attributes(
    service, repo, mock_user
):
    from lcfs.web.api.ci_application.schema import CIGeneratedFuelCodeUpdateSchema

    ccs = _additional_attribute(1, "Carbon Capture and Storage (CCS)", 1)
    eor = _additional_attribute(2, "Enhanced Oil Recovery (EOR)", 2)
    winter = _additional_attribute(10, "Winter mode", 10)
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    ci.pathways = [
        _generation_pathway(
            additional_attributes=[_attribute_link(winter), _attribute_link(ccs)]
        )
    ]
    _stub_generation_dependencies(service, repo, ci)
    service.fuel_repo.get_additional_attributes.return_value = [ccs, eor, winter]

    generated = await service.generate_fuel_codes(ci, mock_user)

    row = generated.generated_fuel_codes[0]
    assert row.additional_attribute_ids == [1, 10]
    assert [attribute.name for attribute in row.additional_attributes] == [
        "Carbon Capture and Storage (CCS)",
        "Winter mode",
    ]
    fuel_code = ci.generated_fuel_code_associations[0].fuel_code
    kept_link = next(
        link
        for link in fuel_code.additional_attributes
        if link.additional_attribute_id == 1
    )

    async def save(**values):
        return await service.update_generated_fuel_code(
            ci, row.id, CIGeneratedFuelCodeUpdateSchema(**values), mock_user
        )

    updated = await save(additionalAttributeIds=[2, 1])
    assert updated.additional_attribute_ids == [1, 2]
    assert [attribute.name for attribute in updated.additional_attributes] == [
        "Carbon Capture and Storage (CCS)",
        "Enhanced Oil Recovery (EOR)",
    ]
    # A kept selection reuses its row instead of re-inserting it.
    assert kept_link in fuel_code.additional_attributes

    unchanged = await save(feedstock="Canola")
    assert unchanged.additional_attribute_ids == [1, 2]

    cleared = await save(additionalAttributeIds=[])
    assert cleared.additional_attribute_ids == []
    assert fuel_code.additional_attributes == []

    with pytest.raises(HTTPException) as exc:
        await save(additionalAttributeIds=[99])
    assert exc.value.status_code == 400


def test_sync_generated_fuel_code_transport_modes_preserves_null_distance(service):
    existing_links = [
        SimpleNamespace(transport_mode_id=1, distance=100),
        SimpleNamespace(transport_mode_id=2, distance=200),
    ]
    transport_modes = [
        _transport_mode_obj(1, "Truck"),
        _transport_mode_obj(2, "Rail"),
    ]

    service._sync_fuel_code_transport_mode_links(
        existing_links,
        [
            _transport_mode_selection("Truck", 125),
            _transport_mode_selection("Rail", None),
        ],
        transport_modes,
        SimpleNamespace,
    )

    by_id = {link.transport_mode_id: link for link in existing_links}
    assert set(by_id) == {1, 2}
    assert by_id[1].distance == 125
    assert by_id[2].distance is None


@pytest.mark.anyio
async def test_generate_fuel_codes_uses_fuel_code_duration_for_design_data_expiry(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    ci.proposed_fuel_code_effective_date = date(2027, 1, 1)
    ci.pathways = [
        _generation_pathway(
            design_data=True,
            operating_data_from=None,
            operating_data_to=None,
            fuel_code_type=_pathway_fc_type(2, "3-year"),
        )
    ]
    _stub_generation_dependencies(service, repo, ci)

    await service.generate_fuel_codes(ci, mock_user)

    created_fuel_code = ci.generated_fuel_code_associations[0].fuel_code
    assert created_fuel_code.effective_date == date(2027, 1, 1)
    assert created_fuel_code.expiration_date == date(2029, 12, 31)


@pytest.mark.anyio
async def test_generate_fuel_codes_defaults_effective_date_to_application_date(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    ci.proposed_fuel_code_effective_date = None
    ci.pathways = [
        _generation_pathway(
            design_data=True,
            operating_data_from=None,
            operating_data_to=None,
            fuel_code_type=_pathway_fc_type(1, "1-year provisional"),
        )
    ]
    _stub_generation_dependencies(service, repo, ci)

    await service.generate_fuel_codes(ci, mock_user)

    created_fuel_code = ci.generated_fuel_code_associations[0].fuel_code
    assert created_fuel_code.effective_date == date(2026, 5, 1)
    assert created_fuel_code.expiration_date == date(2027, 4, 30)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "proposed_date, effective_date",
    [
        (None, date(2026, 5, 15)),
        (date(2026, 5, 15), date(2026, 5, 15)),
        # Submitted before the date was checked: kept for the analyst to review.
        (date(2026, 5, 1), date(2026, 5, 1)),
    ],
    ids=["blank", "application date", "earlier"],
)
async def test_generate_fuel_codes_dates_an_evening_submission_in_pacific_time(
    service, repo, mock_user, proposed_date, effective_date
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    ci.signature_date_time = MAY_15_EVENING_PACIFIC
    ci.proposed_fuel_code_effective_date = proposed_date
    _stub_generation_dependencies(service, repo, ci)

    await service.generate_fuel_codes(ci, mock_user)

    created_fuel_code = ci.generated_fuel_code_associations[0].fuel_code
    assert created_fuel_code.application_date == date(2026, 5, 15)
    assert created_fuel_code.effective_date == effective_date


@pytest.mark.anyio
async def test_step4_draft_save_persists_consultant_without_submitting(
    service, repo, mock_user
):
    """#4772 — consultant details survive leaving a draft, and the status stays Draft."""
    ci = _draft_ci_with_pathways()
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = _reloaded_ci(ci)
    original_status_id = ci.status_id

    payload = _step4_draft_payload(
        consultant_consent=True,
        consultant_name="Sam Anderson",
        consultant_company="Anderson Fuel Consultants",
        consultant_email="sam.anderson@afc.ar",
    )

    result = await service.update_step4_draft(ci, payload, mock_user)

    assert ci.consultant_name == "Sam Anderson"
    assert ci.consultant_company == "Anderson Fuel Consultants"
    assert ci.consultant_email == "sam.anderson@afc.ar"
    # Draft save must not transition status, sign, or write history.
    assert ci.status_id == original_status_id
    assert ci.signature_user is None
    assert ci.signature_date_time is None
    repo.add_history.assert_not_awaited()
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_step4_draft_save_clears_consultant_when_consent_withdrawn(
    service, repo, mock_user
):
    ci = _draft_ci_with_pathways()
    ci.consultant_name = "Sam Anderson"
    ci.consultant_company = "Anderson Fuel Consultants"
    ci.consultant_email = "sam.anderson@afc.ar"
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = _reloaded_ci(ci)

    await service.update_step4_draft(ci, _step4_draft_payload(), mock_user)

    assert ci.consultant_name is None
    assert ci.consultant_company is None
    assert ci.consultant_email is None


@pytest.mark.anyio
async def test_step4_draft_save_accepts_partial_consultant_details(
    service, repo, mock_user
):
    """Auto-save fires on blur mid-entry, so incomplete blocks must not 400."""
    ci = _draft_ci_with_pathways()
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = _reloaded_ci(ci)

    payload = _step4_draft_payload(
        consultant_consent=True,
        consultant_name="Sam Anderson",
    )

    await service.update_step4_draft(ci, payload, mock_user)

    assert ci.consultant_name == "Sam Anderson"
    assert ci.consultant_company is None
    assert ci.consultant_email is None


@pytest.mark.anyio
async def test_step4_draft_save_rejects_non_draft(service, repo, mock_user):
    ci = _ci_application(status=_status("Submitted", 2))
    with pytest.raises(HTTPException) as exc:
        await service.update_step4_draft(ci, _step4_draft_payload(), mock_user)
    assert exc.value.status_code == 400
    repo.update.assert_not_awaited()


@pytest.mark.anyio
async def test_step4_submit_validates_status_must_be_draft(service, repo, mock_user):
    _grant_signing_authority(mock_user)
    ci = _ci_application(status=_status("Submitted", 2))
    ci.pathways = [object()]
    with pytest.raises(HTTPException) as exc:
        await service.submit_application(ci, _step4_payload(), mock_user)
    assert exc.value.status_code == 400
    assert "Draft" in exc.value.detail


@pytest.mark.anyio
async def test_step4_submit_requires_at_least_one_pathway(service, repo, mock_user):
    _grant_signing_authority(mock_user)
    ci = _ci_application(status=_status("Draft", 1))
    ci.pathways = []
    with pytest.raises(HTTPException) as exc:
        await service.submit_application(ci, _step4_payload(), mock_user)
    assert exc.value.status_code == 400
    assert "pathway" in exc.value.detail.lower()


@pytest.mark.anyio
async def test_step4_submit_succeeds_when_documents_missing(service, repo, mock_user):
    _grant_signing_authority(mock_user)
    # Step 3 upload validation is disabled for the simplified flow (#4669), so
    # submission no longer requires the Technical report / GHGenius uploads.
    ci = _draft_ci_with_pathways()
    repo.get_document_categories.return_value = []  # nothing uploaded
    submitted = _status("Submitted", 2)
    repo.get_status_by_name.return_value = submitted
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = _reloaded_ci(ci)

    result = await service.submit_application(ci, _step4_payload(), mock_user)

    assert ci.status_id == submitted.ci_application_status_id
    assert ci.action_type == ActionTypeEnum.UPDATE
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_step4_submit_locks_application_and_pathway_diagrams_before_transition(
    service, repo, mock_user
):
    _grant_signing_authority(mock_user)
    ci = _draft_ci_with_pathways()
    ci.fuel_production_facility_id = 77
    ci.pathways = [
        SimpleNamespace(fuel_production_facility_id=88),
        SimpleNamespace(fuel_production_facility_id=77),
    ]
    repo.get_status_by_name.return_value = _status("Submitted", 2)
    repo.get_by_id.return_value = _reloaded_ci(ci)

    await service.submit_application(ci, _step4_payload(), mock_user)

    assert repo.get_facility_by_id.await_args_list == [
        call(77, for_update=True),
        call(88, for_update=True),
    ]
    assert repo.mock_calls.index(call.get_facility_by_id(88, for_update=True)) < (
        repo.mock_calls.index(call.update(ci))
    )


@pytest.mark.anyio
async def test_step4_submit_succeeds_and_transitions_status(service, repo, mock_user):
    _grant_signing_authority(mock_user)
    ci = _draft_ci_with_pathways()
    repo.get_document_categories.return_value = [
        "technical_report",
        "ghgenius_model",
    ]
    submitted = _status("Submitted", 2)
    repo.get_status_by_name.return_value = submitted
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = _reloaded_ci(ci)

    mock_user.first_name = "Jonathan"
    mock_user.last_name = "Zimmerman"

    result = await service.submit_application(ci, _step4_payload(), mock_user)

    assert ci.status_id == submitted.ci_application_status_id
    assert ci.signature_user == "Jonathan Zimmerman"
    assert ci.signature_date_time is not None
    assert ci.action_type == ActionTypeEnum.UPDATE
    repo.add_history.assert_awaited_once()
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_step4_submit_refuses_effective_date_before_submission_date(
    service, repo, mock_user, may_15_evening_pacific
):
    _grant_signing_authority(mock_user)
    ci = _draft_ci_with_pathways()
    ci.proposed_fuel_code_effective_date = date(2026, 5, 14)
    original_status_id = ci.status_id

    with pytest.raises(HTTPException) as exc:
        await service.submit_application(ci, _step4_payload(), mock_user)

    assert exc.value.status_code == status.HTTP_400_BAD_REQUEST
    assert "Update it in step 1" in exc.value.detail
    assert ci.status_id == original_status_id
    assert ci.signature_date_time is None
    repo.update.assert_not_awaited()
    repo.add_history.assert_not_awaited()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "effective_date",
    [None, date(2026, 5, 15), date(2026, 5, 16)],
    ids=["blank", "today", "tomorrow"],
)
async def test_step4_submit_accepts_blank_current_and_future_effective_dates(
    service, repo, mock_user, may_15_evening_pacific, effective_date
):
    _grant_signing_authority(mock_user)
    ci = _draft_ci_with_pathways()
    ci.proposed_fuel_code_effective_date = effective_date
    submitted = _status("Submitted", 2)
    repo.get_status_by_name.return_value = submitted
    repo.get_by_id.return_value = _reloaded_ci(ci)

    await service.submit_application(ci, _step4_payload(), mock_user)

    assert ci.status_id == submitted.ci_application_status_id
    assert ci.signature_date_time == MAY_15_EVENING_PACIFIC
    assert ci.proposed_fuel_code_effective_date == effective_date


@pytest.mark.anyio
async def test_step4_submit_requires_signing_authority_and_does_not_transition(
    service, repo, mock_user
):
    ci = _draft_ci_with_pathways()
    original_status_id = ci.status_id

    with pytest.raises(HTTPException) as exc:
        await service.submit_application(ci, _step4_payload(), mock_user)

    assert exc.value.status_code == status.HTTP_403_FORBIDDEN
    assert "Signing Authority" in exc.value.detail
    assert ci.status_id == original_status_id
    repo.get_status_by_name.assert_not_awaited()
    repo.update.assert_not_awaited()
    repo.add_history.assert_not_awaited()


@pytest.mark.anyio
async def test_step4_submit_persists_consultant_when_consented(
    service, repo, mock_user
):
    _grant_signing_authority(mock_user)
    ci = _draft_ci_with_pathways()
    repo.get_document_categories.return_value = [
        "technical_report",
        "ghgenius_model",
    ]
    repo.get_status_by_name.return_value = _status("Submitted", 2)
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = _reloaded_ci(ci)

    payload = _step4_payload(
        consultant_consent=True,
        consultant_name="Sam Anderson",
        consultant_company="Anderson Fuel Consultants",
        consultant_email="sam.anderson@afc.ar",
    )

    await service.submit_application(ci, payload, mock_user)

    assert ci.consultant_name == "Sam Anderson"
    assert ci.consultant_company == "Anderson Fuel Consultants"
    assert ci.consultant_email == "sam.anderson@afc.ar"


@pytest.mark.anyio
async def test_step4_submit_clears_consultant_when_not_consented(
    service, repo, mock_user
):
    _grant_signing_authority(mock_user)
    ci = _draft_ci_with_pathways()
    ci.consultant_name = "stale"
    ci.consultant_company = "stale"
    ci.consultant_email = "stale@example.com"
    repo.get_document_categories.return_value = [
        "technical_report",
        "ghgenius_model",
    ]
    repo.get_status_by_name.return_value = _status("Submitted", 2)
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = _reloaded_ci(ci)

    await service.submit_application(ci, _step4_payload(), mock_user)

    assert ci.consultant_name is None
    assert ci.consultant_company is None
    assert ci.consultant_email is None


@pytest.mark.anyio
async def test_step4_schema_requires_all_three_declarations():
    import pydantic

    from lcfs.web.api.ci_application.schema import CIApplicationStep4Schema

    with pytest.raises(pydantic.ValidationError):
        CIApplicationStep4Schema(
            declaration_information_true=True,
            declaration_response_8_weeks=False,
            declaration_section_20_6=True,
        )


@pytest.mark.anyio
async def test_step4_schema_requires_consultant_fields_when_consented():
    import pydantic
    from lcfs.web.api.ci_application.schema import CIApplicationStep4Schema

    with pytest.raises((ValidationError, RequestValidationError)):
        CIApplicationStep4Schema(
            declaration_information_true=True,
            declaration_response_8_weeks=True,
            declaration_section_20_6=True,
            consultant_consent=True,
            consultant_name="",
            consultant_company="",
            consultant_email=None,
        )


# ---------------------------------------------------------------------------
# Step 5 — Government decision & comments thread
# ---------------------------------------------------------------------------


def _decision_payload(
    status_value="Completed",
    comment=None,
    reason=None,
    return_to_first_verification=False,
):
    from lcfs.web.api.ci_application.schema import CIApplicationDecisionSchema

    return CIApplicationDecisionSchema(
        status=status_value,
        comment=comment,
        reason=reason,
        return_to_first_verification=return_to_first_verification,
    )


@pytest.mark.anyio
async def test_step5_decision_requires_government(service, repo, mock_user):
    ci = _ci_application(status=_status("Submitted", 2))
    with pytest.raises(HTTPException) as exc:
        await service.record_decision(
            ci, _decision_payload(), mock_user, is_government=False
        )
    assert exc.value.status_code == 403


@pytest.mark.anyio
async def test_step5_decision_rejects_approval_when_not_recommended(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.DIRECTOR}
    ci = _ci_application(status=_status("Draft", 1))
    with pytest.raises(HTTPException) as exc:
        await service.record_decision(
            ci, _decision_payload(), mock_user, is_government=True
        )
    assert exc.value.status_code == 400
    assert "Recommended" in exc.value.detail


@pytest.mark.anyio
async def test_recommend_to_director_transitions_status_to_recommended(
    service, repo, notification_service, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _ci_application(status=_status("Submitted", 2))
    ci.assigned_analyst_id = 12
    ci.preliminary_risk_assessment = "Low"
    ci.verification_1_date = datetime(2026, 5, 20, tzinfo=timezone.utc)
    recommended = _status("Recommended", 3)
    repo.get_status_by_name.return_value = recommended
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.recommend_to_director(ci, mock_user)

    assert ci.status_id == recommended.ci_application_status_id
    assert ci.assigned_analyst_id == 12
    assert ci.recommendation_date is not None
    repo.get_status_by_name.assert_awaited_with("Recommended")
    notification_service.send_notification.assert_awaited_once()
    request = notification_service.send_notification.await_args.args[0]
    assert request.notification_types == [
        NotificationTypeEnum.IDIR_DIRECTOR__CI_APPLICATION__ANALYST_RECOMMENDATION
    ]
    assert request.notification_data.type == "CI Application Recommended"
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "role",
    [RoleEnum.ANALYST, RoleEnum.COMPLIANCE_MANAGER, RoleEnum.DIRECTOR],
)
async def test_recommend_to_director_allows_workflow_roles(
    service, repo, mock_user, role
):
    mock_user.role_names = {role}
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = "Low"
    ci.verification_1_date = datetime(2026, 5, 20, tzinfo=timezone.utc)
    recommended = _status("Recommended", 3)
    repo.get_status_by_name.return_value = recommended
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.recommend_to_director(ci, mock_user)

    assert ci.status_id == recommended.ci_application_status_id
    assert ci.recommendation_date is not None
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_recommend_to_director_requires_workflow_role(service, repo, mock_user):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = "Low"
    ci.verification_1_date = datetime(2026, 5, 20, tzinfo=timezone.utc)

    with pytest.raises(HTTPException) as exc:
        await service.recommend_to_director(ci, mock_user)

    assert exc.value.status_code == 403


@pytest.mark.anyio
@pytest.mark.parametrize(
    "role",
    [RoleEnum.ANALYST, RoleEnum.COMPLIANCE_MANAGER, RoleEnum.DIRECTOR],
)
async def test_request_documentation_enables_upload_for_workflow_roles(
    service, repo, notification_service, mock_user, role
):
    mock_user.role_names = {role}
    ci = _ci_application(status=_status("Submitted", 2))
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.request_documentation(ci, mock_user)

    assert ci.document_upload_enabled is True
    assert ci.document_changes_requested_at is not None
    assert ci.document_changes_requested_by == mock_user.keycloak_username
    repo.add_history.assert_awaited_once()
    notification_service.send_notification.assert_awaited_once()
    request = notification_service.send_notification.await_args.args[0]
    assert request.notification_types == [
        NotificationTypeEnum.BCEID__CI_APPLICATION__GOVERNMENT_ACTION
    ]
    assert request.notification_data.type == "CI Application Changes Requested"
    assert request.notification_data.related_organization_id == ci.organization_id
    assert request.notification_data.related_transaction_id == str(ci.ci_application_id)
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_request_documentation_resets_review_and_preserves_latest_assessment(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = "High"
    ci.priority_score = 511
    ci.verification_1_user_id = 22
    ci.verification_1_date = datetime(2026, 5, 19, tzinfo=timezone.utc)
    ci.verification_2_user_id = 33
    ci.verification_2_date = datetime(2026, 5, 20, tzinfo=timezone.utc)
    ci.verification_2_risk_assessment = "Medium"
    ci.verification_2_priority_score = 426
    ci.recommendation_user_id = 44
    ci.recommendation_date = datetime(2026, 5, 21, tzinfo=timezone.utc)
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.request_documentation(ci, mock_user)

    assert ci.preliminary_risk_assessment == "Medium"
    assert ci.priority_score == 426
    assert ci.verification_1_user_id is None
    assert ci.verification_1_date is None
    assert ci.verification_2_user_id is None
    assert ci.verification_2_date is None
    assert ci.verification_2_risk_assessment is None
    assert ci.verification_2_priority_score is None
    assert ci.recommendation_user_id is None
    assert ci.recommendation_date is None
    assert ci.document_upload_enabled is True
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_request_documentation_requires_workflow_role(service, repo, mock_user):
    ci = _ci_application(status=_status("Submitted", 2))

    with pytest.raises(HTTPException) as exc:
        await service.request_documentation(ci, mock_user)

    assert exc.value.status_code == 403
    repo.update.assert_not_called()


@pytest.mark.anyio
async def test_request_documentation_requires_submitted_status(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _ci_application(status=_status("Draft", 1))

    with pytest.raises(HTTPException) as exc:
        await service.request_documentation(ci, mock_user)

    assert exc.value.status_code == 400
    repo.update.assert_not_called()


@pytest.mark.anyio
async def test_request_documentation_rejects_completed_status(service, repo, mock_user):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _ci_application(status=_status("Completed", 4))

    with pytest.raises(HTTPException) as exc:
        await service.request_documentation(ci, mock_user)

    assert exc.value.status_code == 400
    repo.update.assert_not_called()


@pytest.mark.anyio
async def test_step5_decision_accepts_recommended_status(service, repo, mock_user):
    mock_user.role_names = {RoleEnum.DIRECTOR}
    ci = _ci_application(status=_status("Recommended", 3))
    completed = _status("Completed", 4)
    repo.get_status_by_name.return_value = completed
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.record_decision(
        ci, _decision_payload("Completed"), mock_user, is_government=True
    )

    assert ci.status_id == completed.ci_application_status_id
    assert ci.approval_date is not None
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_step5_director_approval_issues_the_approval_summary(
    service, repo, mock_user, document_generation
):
    mock_user.role_names = {RoleEnum.DIRECTOR}
    ci = _ci_application(status=_status("Recommended", 3))
    repo.get_status_by_name.return_value = _status("Completed", 4)
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    await service.record_decision(
        ci, _decision_payload("Completed"), mock_user, is_government=True
    )

    document_generation.generate.assert_awaited_once_with(
        "ci_application.approval_summary", ci.ci_application_id, mock_user
    )
    # Issued after the status, approval date and history are in the session.
    repo.add_history.assert_awaited()
    assert ci.approval_date is not None


@pytest.mark.anyio
async def test_step5_approval_fails_if_the_summary_cannot_be_issued(
    service, repo, mock_user, document_generation
):
    mock_user.role_names = {RoleEnum.DIRECTOR}
    ci = _ci_application(status=_status("Recommended", 3))
    repo.get_status_by_name.return_value = _status("Completed", 4)
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci
    document_generation.generate.side_effect = RuntimeError("template error")

    with pytest.raises(Exception):
        await service.record_decision(
            ci, _decision_payload("Completed"), mock_user, is_government=True
        )
    # No approval notification goes out for an approval that rolls back.
    service.notification_service.send_notification.assert_not_called()


@pytest.mark.anyio
async def test_step5_non_approval_decisions_issue_no_summary(
    service, repo, mock_user, document_generation
):
    mock_user.role_names = {RoleEnum.DIRECTOR}
    ci = _ci_application(status=_status("Recommended", 3))
    repo.get_status_by_name.return_value = _status("Submitted", 2)
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    await service.record_decision(
        ci, _decision_payload("Submitted"), mock_user, is_government=True
    )

    document_generation.generate.assert_not_called()


@pytest.mark.anyio
async def test_step5_completed_approves_generated_fuel_codes(service, repo, mock_user):
    """Approving a CI application moves its generated fuel codes to Approved (#4654)."""
    # Generate Draft fuel codes through the real generation flow.
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _submitted_ci_for_generation("Low")
    _stub_generation_dependencies(service, repo, ci)
    await service.generate_fuel_codes(ci, mock_user)

    generated_fuel_code = ci.generated_fuel_code_associations[0].fuel_code
    assert generated_fuel_code.fuel_code_status.status == FuelCodeStatusEnum.Draft
    assert generated_fuel_code.approval_date is None

    # Now approve the application as a Director.
    mock_user.role_names = {RoleEnum.DIRECTOR}
    ci.ci_application_status = _status("Recommended", 3)
    approved_status = FuelCodeStatus(
        fuel_code_status_id=3, status=FuelCodeStatusEnum.Approved
    )
    service.fuel_repo.get_fuel_status_by_status.return_value = approved_status
    repo.get_status_by_name.return_value = _status("Completed", 4)

    result = await service.record_decision(
        ci, _decision_payload("Completed"), mock_user, is_government=True
    )

    assert generated_fuel_code.fuel_code_status == approved_status
    assert generated_fuel_code.fuel_status_id == 3
    assert generated_fuel_code.approval_date is not None
    assert generated_fuel_code.action_type == ActionTypeEnum.UPDATE
    sent_requests = [
        call.args[0]
        for call in service.notification_service.send_notification.await_args_list
    ]
    fuel_code_approval_request = next(
        request
        for request in sent_requests
        if request.notification_types
        == [NotificationTypeEnum.BCEID__CI_APPLICATION__FUEL_CODE_APPROVED]
    )
    assert (
        fuel_code_approval_request.notification_data.type
        == "CI Application Fuel Codes Approved"
    )
    assert (
        fuel_code_approval_request.notification_data.related_organization_id
        == ci.organization_id
    )
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_step5_decision_can_return_recommended_to_submitted(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.DIRECTOR}
    ci = _ci_application(status=_status("Recommended", 3))
    ci.recommendation_user_id = 55
    ci.recommendation_date = datetime(2026, 5, 21, tzinfo=timezone.utc)
    submitted = _status("Submitted", 2)
    repo.get_status_by_name.return_value = submitted
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.record_decision(
        ci, _decision_payload("Submitted"), mock_user, is_government=False
    )

    assert ci.status_id == submitted.ci_application_status_id
    assert ci.recommendation_user_id is None
    assert ci.recommendation_date is None
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_step5_decision_can_return_verification_2_to_verification_1(
    service, repo, notification_service, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    mock_user.first_name = "Morgan"
    mock_user.last_name = "Verifier"
    ci = _ci_application(status=_status("Submitted", 2))
    ci.preliminary_risk_assessment = "High"
    ci.priority_score = 511
    ci.verification_1_user_id = 22
    ci.verification_1_date = datetime(2026, 5, 19, tzinfo=timezone.utc)
    ci.verification_2_user_id = 33
    ci.verification_2_date = datetime(2026, 5, 20, tzinfo=timezone.utc)
    ci.verification_2_risk_assessment = "Medium"
    ci.verification_2_priority_score = 426
    ci.recommendation_user_id = 44
    ci.recommendation_date = datetime(2026, 5, 21, tzinfo=timezone.utc)
    submitted = _status("Submitted", 2)
    repo.get_status_by_name.return_value = submitted
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.record_decision(
        ci,
        _decision_payload(
            "Submitted",
            reason="Verification 2 finding changes modelling assumptions.",
            return_to_first_verification=True,
        ),
        mock_user,
        is_government=True,
    )

    assert ci.status_id == submitted.ci_application_status_id
    assert ci.preliminary_risk_assessment == "Medium"
    assert ci.priority_score == 426
    assert ci.verification_1_user_id is None
    assert ci.verification_1_date is None
    assert ci.verification_2_user_id is None
    assert ci.verification_2_date is None
    assert ci.verification_2_risk_assessment is None
    assert ci.verification_2_priority_score is None
    assert ci.recommendation_user_id is None
    assert ci.recommendation_date is None
    assert ci.approval_user_id is None
    assert ci.approval_date is None
    snapshot = repo.add_history.await_args.kwargs["snapshot"]
    assert snapshot["event"] == "verification_returned_to_first_verification"
    assert (
        snapshot["return_reason"]
        == "Verification 2 finding changes modelling assumptions."
    )
    assert snapshot["changed_by"] == "Morgan Verifier"
    assert snapshot["return_to_first_verification"] is True
    notification_service.send_notification.assert_awaited_once()
    request = notification_service.send_notification.await_args.args[0]
    assert request.notification_types == [
        NotificationTypeEnum.BCEID__CI_APPLICATION__GOVERNMENT_ACTION
    ]
    assert (
        request.notification_data.type
        == "CI Application Returned to First Verification"
    )
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_step5_return_to_first_verification_rejects_non_submitted_target(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _ci_application(status=_status("Submitted", 2))
    ci.verification_2_date = datetime(2026, 5, 20, tzinfo=timezone.utc)

    with pytest.raises(HTTPException) as exc:
        await service.record_decision(
            ci,
            _decision_payload(
                "Completed",
                reason="Needs first verification rework.",
                return_to_first_verification=True,
            ),
            mock_user,
            is_government=True,
        )

    assert exc.value.status_code == 400
    assert "must keep the application in Submitted status" in exc.value.detail
    repo.update.assert_not_awaited()


@pytest.mark.anyio
async def test_step5_return_to_first_verification_requires_submitted_current_status(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _ci_application(status=_status("Recommended", 3))
    ci.verification_2_date = datetime(2026, 5, 20, tzinfo=timezone.utc)

    with pytest.raises(HTTPException) as exc:
        await service.record_decision(
            ci,
            _decision_payload(
                "Submitted",
                reason="Needs first verification rework.",
                return_to_first_verification=True,
            ),
            mock_user,
            is_government=True,
        )

    assert exc.value.status_code == 400
    assert "Only Submitted applications" in exc.value.detail
    repo.update.assert_not_awaited()


@pytest.mark.anyio
async def test_step5_return_to_first_verification_requires_verification_2_complete(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _ci_application(status=_status("Submitted", 2))
    ci.verification_1_date = datetime(2026, 5, 19, tzinfo=timezone.utc)

    with pytest.raises(HTTPException) as exc:
        await service.record_decision(
            ci,
            _decision_payload(
                "Submitted",
                reason="Needs first verification rework.",
                return_to_first_verification=True,
            ),
            mock_user,
            is_government=True,
        )

    assert exc.value.status_code == 400
    assert "after Verification 2 is complete" in exc.value.detail
    repo.update.assert_not_awaited()


def test_step5_decision_schema_requires_return_reason():
    from lcfs.web.api.ci_application.schema import CIApplicationDecisionSchema

    with pytest.raises(ValidationError) as exc:
        CIApplicationDecisionSchema(
            status="Submitted",
            reason="  ",
            return_to_first_verification=True,
        )

    assert "return reason is required" in str(exc.value)


@pytest.mark.anyio
async def test_request_pathway_changes_resets_review_and_preserves_assessment(
    service, repo, notification_service, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _ci_application(status=_status("Submitted", 2))
    ci.assigned_analyst_id = 12
    ci.preliminary_risk_assessment = "High"
    ci.priority_score = 511
    ci.verification_1_user_id = 22
    ci.verification_1_date = datetime(2026, 5, 19, tzinfo=timezone.utc)
    ci.recommendation_user_id = 44
    ci.recommendation_date = datetime(2026, 5, 21, tzinfo=timezone.utc)
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.request_pathway_changes(ci, mock_user)

    assert ci.status_id == 2
    assert ci.ci_application_status.status == "Submitted"
    assert ci.assigned_analyst_id == 12
    assert ci.preliminary_risk_assessment == "High"
    assert ci.priority_score == 511
    assert ci.verification_1_user_id is None
    assert ci.verification_1_date is None
    assert ci.verification_2_user_id is None
    assert ci.verification_2_date is None
    assert ci.verification_2_risk_assessment is None
    assert ci.verification_2_priority_score is None
    assert ci.recommendation_user_id is None
    assert ci.recommendation_date is None
    assert ci.pathway_changes_requested_at is not None
    assert ci.pathway_changes_requested_by == "ci_applicant_user"
    assert ci.pathway_supplemental_edit_enabled is True
    snapshot = repo.add_history.await_args.kwargs["snapshot"]
    assert snapshot["event"] == "pathway_changes_requested"
    notification_service.send_notification.assert_awaited_once()
    request = notification_service.send_notification.await_args.args[0]
    assert request.notification_types == [
        NotificationTypeEnum.BCEID__CI_APPLICATION__GOVERNMENT_ACTION
    ]
    assert request.notification_data.type == "CI Application Changes Requested"
    assert request.notification_data.related_organization_id == ci.organization_id
    assert request.notification_data.related_transaction_id == str(ci.ci_application_id)
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_request_pathway_changes_rejects_non_workflow_role(
    service, repo, mock_user
):
    ci = _ci_application(status=_status("Submitted", 2))

    with pytest.raises(HTTPException) as exc:
        await service.request_pathway_changes(ci, mock_user)

    assert exc.value.status_code == 403


@pytest.mark.anyio
async def test_request_pathway_changes_rejects_completed_status(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _ci_application(status=_status("Completed", 4))

    with pytest.raises(HTTPException) as exc:
        await service.request_pathway_changes(ci, mock_user)

    assert exc.value.status_code == 400
    repo.update.assert_not_called()


@pytest.mark.anyio
async def test_step5_decision_rejects_approval_for_non_director(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.ANALYST}
    ci = _ci_application(status=_status("Recommended", 3))

    with pytest.raises(HTTPException) as exc:
        await service.record_decision(
            ci, _decision_payload("Completed"), mock_user, is_government=True
        )

    assert exc.value.status_code == 403


@pytest.mark.anyio
async def test_step5_decision_rejects_return_to_analyst_for_non_director(
    service, repo, mock_user
):
    mock_user.role_names = {RoleEnum.COMPLIANCE_MANAGER}
    ci = _ci_application(status=_status("Recommended", 3))

    with pytest.raises(HTTPException) as exc:
        await service.record_decision(
            ci, _decision_payload("Submitted"), mock_user, is_government=True
        )

    assert exc.value.status_code == 403


@pytest.mark.anyio
async def test_step5_decision_transitions_to_completed(service, repo, mock_user):
    mock_user.role_names = {RoleEnum.DIRECTOR}
    ci = _ci_application(status=_status("Recommended", 3))
    ci.assigned_analyst_id = 12
    completed = _status("Completed", 4)
    repo.get_status_by_name.return_value = completed
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.record_decision(
        ci, _decision_payload("Completed"), mock_user, is_government=True
    )

    assert ci.status_id == completed.ci_application_status_id
    assert ci.assigned_analyst_id == 12
    repo.add_history.assert_awaited_once()
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_step5_decision_preserves_workflow_work_when_withdrawn(
    service, repo, mock_user
):
    ci = _ci_application(status=_status("Submitted", 2))
    ci.assigned_analyst_id = 12
    ci.verification_1_user_id = 22
    ci.verification_1_date = datetime(2026, 5, 19, tzinfo=timezone.utc)
    withdrawn = _status("Withdrawn", 5)
    repo.get_status_by_name.return_value = withdrawn
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.record_decision(
        ci, _decision_payload("Withdrawn"), mock_user, is_government=True
    )

    assert ci.status_id == withdrawn.ci_application_status_id
    assert ci.assigned_analyst_id == 12
    assert ci.verification_1_user_id == 22
    assert ci.verification_1_date == datetime(2026, 5, 19, tzinfo=timezone.utc)
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_step5_decision_reactivates_withdrawn_and_preserves_work(
    service, repo, mock_user
):
    ci = _ci_application(status=_status("Withdrawn", 5))
    ci.assigned_analyst_id = 12
    ci.verification_1_user_id = 22
    ci.verification_1_date = datetime(2026, 5, 19, tzinfo=timezone.utc)
    ci.recommendation_user_id = 44
    ci.recommendation_date = datetime(2026, 5, 21, tzinfo=timezone.utc)
    submitted = _status("Submitted", 2)
    repo.get_status_by_name.return_value = submitted
    repo.update.side_effect = lambda obj: obj
    repo.add_history.return_value = MagicMock()
    repo.get_by_id.return_value = ci

    result = await service.record_decision(
        ci, _decision_payload("Submitted"), mock_user, is_government=True
    )

    assert ci.status_id == submitted.ci_application_status_id
    assert ci.assigned_analyst_id == 12
    assert ci.verification_1_user_id == 22
    assert ci.verification_1_date == datetime(2026, 5, 19, tzinfo=timezone.utc)
    assert ci.recommendation_user_id is None
    assert ci.recommendation_date is None
    assert isinstance(result, CIApplicationSchema)


@pytest.mark.anyio
async def test_step5_decision_rejects_withdrawal_after_approval(
    service, repo, mock_user
):
    ci = _ci_application(status=_status("Completed", 4))

    with pytest.raises(HTTPException) as exc:
        await service.record_decision(
            ci, _decision_payload("Withdrawn"), mock_user, is_government=True
        )

    assert exc.value.status_code == 400
    repo.update.assert_not_awaited()


@pytest.mark.anyio
async def test_step5_decision_ignores_inline_comment_field(service, repo, mock_user):
    """The inline `comment` field on the decision payload is intentionally
    dropped — comments now live in the shared internal_comments framework.
    """
    ci = _ci_application(status=_status("Submitted", 2))
    ci.assigned_analyst_id = 12
    repo.get_status_by_name.return_value = _status("Withdrawn", 4)
    repo.update.side_effect = lambda obj: obj
    repo.get_by_id.return_value = ci

    await service.record_decision(
        ci,
        _decision_payload("Withdrawn", comment="See attached email."),
        mock_user,
        is_government=True,
    )

    # No legacy add_comment call should be made by the decision flow.
    assert not hasattr(repo, "add_comment") or not repo.add_comment.await_count
    assert ci.assigned_analyst_id == 12


@pytest.mark.anyio
async def test_step5_decision_schema_rejects_non_terminal_status():
    import pydantic

    from lcfs.web.api.ci_application.schema import CIApplicationDecisionSchema

    with pytest.raises(pydantic.ValidationError):
        CIApplicationDecisionSchema(status="Recommended")
