"""HTTP-level tests for the CI application FastAPI router."""

from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from starlette import status

from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.ci_application.schema import (
    CIApplicationBaseSchema,
    CIApplicationSchema,
    CIApplicationsListSchema,
    CIApplicationStatusEnum,
    CIApplicationStatusSchema,
    CITableOptionsSchema,
    OrganizationInfoSchema,
)
from lcfs.web.api.base import PaginationResponseSchema

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _table_options() -> CITableOptionsSchema:
    return CITableOptionsSchema(
        statuses=[
            CIApplicationStatusSchema(
                ci_application_status_id=1,
                status=CIApplicationStatusEnum.Draft,
                description="Draft",
            ),
            CIApplicationStatusSchema(
                ci_application_status_id=2,
                status=CIApplicationStatusEnum.Submitted,
                description="Submitted",
            ),
            CIApplicationStatusSchema(
                ci_application_status_id=3,
                status=CIApplicationStatusEnum.Recommended,
                description="Recommended",
            ),
        ],
        units_of_measure=["L", "kg"],
    )


def _ci_full_schema(ci_application_id: int = 10) -> CIApplicationSchema:
    return CIApplicationSchema(
        ci_application_id=ci_application_id,
        organization_id=1,
        organization=OrganizationInfoSchema(
            organization_id=1,
            name="Fuel Producer Ltd.",
            operating_name="Fuel Producer",
            email="hello@example.com",
            phone="+1 555 0100",
        ),
        status=CIApplicationStatusSchema(
            ci_application_status_id=1,
            status=CIApplicationStatusEnum.Draft,
        ),
        facility_city="San Martin",
        facility_province_state="Santa Fe",
        facility_country="Argentina",
        facility_iso="AR",
        facility_nameplate_capacity=1000,
        facility_nameplate_capacity_unit="L",
        proposed_fuel_code_effective_date=date(2026, 6, 1),
    )


def _ci_list_schema() -> CIApplicationsListSchema:
    return CIApplicationsListSchema(
        ci_applications=[
            CIApplicationBaseSchema(
                ci_application_id=10,
                organization_id=1,
                status=CIApplicationStatusSchema(
                    ci_application_status_id=1,
                    status=CIApplicationStatusEnum.Draft,
                ),
                facility_country="Argentina",
                facility_nameplate_capacity=1000,
                facility_nameplate_capacity_unit="L",
                proposed_fuel_code_effective_date=date(2026, 6, 1),
                update_date=datetime(2026, 5, 1, tzinfo=timezone.utc).isoformat(),
                create_date=datetime(2026, 4, 1, tzinfo=timezone.utc).isoformat(),
            )
        ],
        pagination=PaginationResponseSchema(
            total=1,
            page=1,
            size=10,
            total_pages=1,
        ),
    )


@pytest.fixture
def set_user_role(fastapi_app, set_mock_user):
    def _set(*role_names):
        roles = list(role_names)
        if RoleEnum.GOVERNMENT in roles and RoleEnum.ANALYST not in roles:
            roles.append(RoleEnum.ANALYST)
        set_mock_user(fastapi_app, roles)

    return _set


def _step1_payload():
    return {
        "facilityName": "Test facility",
        "facilityCity": "San Martin",
        "facilityProvinceState": "Santa Fe",
        "facilityCountry": "Argentina",
        "facilityIso": "AR",
        "facilityNameplateCapacity": 1000,
        "facilityNameplateCapacityUnit": "L",
        "proposedFuelCodeEffectiveDate": "2026-06-01",
    }


# ---------------------------------------------------------------------------
# /table-options
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_table_options_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT, RoleEnum.SIGNING_AUTHORITY)
    with patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.get_table_options"
    ) as mock:
        mock.return_value = _table_options()
        response = await client.get("/api/ci-applications/table-options")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert "statuses" in body
        assert "unitsOfMeasure" in body
        assert {s["status"] for s in body["statuses"]} == {
            "Draft",
            "Submitted",
            "Recommended",
        }


@pytest.mark.anyio
async def test_non_ci_bceid_role_cannot_call_wildcard_table_options(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.COMPLIANCE_REPORTING)
    response = await client.get("/api/ci-applications/table-options")
    assert response.status_code == status.HTTP_403_FORBIDDEN


# ---------------------------------------------------------------------------
# /location-search
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_location_search_by_city(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    with patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.search_facility_location"
    ) as mock:
        mock.return_value = ["Vancouver, BC, Canada"]
        response = await client.get(
            "/api/ci-applications/location-search", params={"city": "Van"}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == ["Vancouver, BC, Canada"]
        mock.assert_awaited_once_with("Van", None, None)


@pytest.mark.anyio
async def test_location_search_by_province(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    with patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.search_facility_location"
    ) as mock:
        mock.return_value = ["BC, Canada"]
        response = await client.get(
            "/api/ci-applications/location-search", params={"province": "BC"}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == ["BC, Canada"]
        mock.assert_awaited_once_with(None, "BC", None)


@pytest.mark.anyio
async def test_location_search_forbidden_for_signing_authority_without_ci_applicant(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.SIGNING_AUTHORITY)
    response = await client.get(
        "/api/ci-applications/location-search", params={"province": "BC"}
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_location_search_by_country(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.GOVERNMENT)
    with patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.search_facility_location"
    ) as mock:
        mock.return_value = ["Canada"]
        response = await client.get(
            "/api/ci-applications/location-search", params={"country": "Can"}
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == ["Canada"]
        mock.assert_awaited_once_with(None, None, "Can")


@pytest.mark.anyio
async def test_location_search_requires_a_filter(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    response = await client.get("/api/ci-applications/location-search")
    assert response.status_code == status.HTTP_400_BAD_REQUEST


# ---------------------------------------------------------------------------
# POST /list
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_list_returns_org_scoped_for_supplier(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    with patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.list_ci_applications"
    ) as mock:
        mock.return_value = _ci_list_schema()
        response = await client.post(
            "/api/ci-applications/list", json={"page": 1, "size": 10}
        )
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["pagination"]["total"] == 1
        # Supplier scope: organization_id should be passed through (not None)
        called_args = mock.await_args
        assert called_args.args[1] == 1
        assert called_args.kwargs["exclude_draft"] is False


@pytest.mark.anyio
async def test_list_returns_all_for_government(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.GOVERNMENT)
    with patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.list_ci_applications"
    ) as mock:
        mock.return_value = _ci_list_schema()
        response = await client.post(
            "/api/ci-applications/list", json={"page": 1, "size": 10}
        )
        assert response.status_code == status.HTTP_200_OK
        # Government scope: organization_id should be None
        assert mock.await_args.args[1] is None
        assert mock.await_args.kwargs["exclude_draft"] is True


# ---------------------------------------------------------------------------
# GET /{id}
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_get_application_supplier_owns_record(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    with patch(
        "lcfs.web.api.ci_application.validation.CIApplicationValidation.validate_access",
        new=AsyncMock(return_value=None),
    ), patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.get_ci_application"
    ) as svc:
        svc.return_value = _ci_full_schema(10)
        response = await client.get("/api/ci-applications/10")
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["ciApplicationId"] == 10
        assert body["facilityCountry"] == "Argentina"
        assert body["status"]["status"] == "Draft"


# ---------------------------------------------------------------------------
# POST "" (create draft)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_create_application_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    with patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.create_draft"
    ) as svc:
        svc.return_value = _ci_full_schema(10)
        response = await client.post("/api/ci-applications", json=_step1_payload())
        assert response.status_code == status.HTTP_201_CREATED
        body = response.json()
        assert body["ciApplicationId"] == 10
        # service was called with org_id from the mock user (1)
        assert svc.await_args.args[0] == 1


@pytest.mark.anyio
async def test_create_application_forbidden_for_government(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.GOVERNMENT)
    response = await client.post("/api/ci-applications", json=_step1_payload())
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_create_application_validation_error_missing_required(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    payload = _step1_payload()
    del payload["facilityCountry"]
    response = await client.post("/api/ci-applications", json=payload)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.anyio
async def test_create_application_capacity_must_be_positive(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    payload = _step1_payload()
    payload["facilityNameplateCapacity"] = 0
    response = await client.post("/api/ci-applications", json=payload)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


# ---------------------------------------------------------------------------
# PUT /{id}/step1
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_update_step1_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    with patch(
        "lcfs.web.api.ci_application.validation.CIApplicationValidation.validate_access",
        new=AsyncMock(return_value=None),
    ), patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.update_step1"
    ) as svc:
        svc.return_value = _ci_full_schema(10)
        response = await client.put(
            "/api/ci-applications/10/step1", json=_step1_payload()
        )
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["ciApplicationId"] == 10


@pytest.mark.anyio
async def test_update_step1_forbidden_for_government(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.GOVERNMENT)
    response = await client.put("/api/ci-applications/10/step1", json=_step1_payload())
    assert response.status_code == status.HTTP_403_FORBIDDEN


# ---------------------------------------------------------------------------
# DELETE /{id}
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_delete_application_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    with patch(
        "lcfs.web.api.ci_application.validation.CIApplicationValidation.validate_access",
        new=AsyncMock(return_value=None),
    ), patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.delete_draft",
        new=AsyncMock(return_value=None),
    ):
        response = await client.delete("/api/ci-applications/10")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"message": "CI application deleted."}


# ---------------------------------------------------------------------------
# Step 4 — Sign & submit
# ---------------------------------------------------------------------------


def _step4_payload(consultant_consent: bool = False):
    payload = {
        "declarationInformationTrue": True,
        "declarationResponse8Weeks": True,
        "declarationSection206": True,
        "consultantConsent": consultant_consent,
    }
    if consultant_consent:
        payload.update(
            {
                "consultantName": "Sam Anderson",
                "consultantCompany": "Anderson Fuel Consultants",
                "consultantEmail": "sam.anderson@afc.ar",
            }
        )
    return payload


@pytest.mark.anyio
async def test_step4_draft_endpoint_allows_ci_applicant(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    """#4772 — applicants fill the consultant block, so unlike /submit this is
    open to CI_APPLICANT and not just signing authorities."""
    set_user_role(RoleEnum.CI_APPLICANT)
    with patch(
        "lcfs.web.api.ci_application.validation.CIApplicationValidation.validate_access",
        new=AsyncMock(return_value=None),
    ), patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.update_step4_draft"
    ) as svc:
        svc.return_value = _ci_full_schema(10)
        response = await client.put(
            "/api/ci-applications/10/step4",
            json={
                "consultantConsent": True,
                "consultantName": "Sam Anderson",
                "consultantCompany": "Anderson Fuel Consultants",
                "consultantEmail": "sam.anderson@afc.ar",
            },
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["ciApplicationId"] == 10


@pytest.mark.anyio
async def test_step4_draft_endpoint_accepts_partial_details(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    """Auto-save fires on blur while the block is half-filled; a partial payload
    (including a half-typed email) must not be rejected."""
    set_user_role(RoleEnum.CI_APPLICANT)
    with patch(
        "lcfs.web.api.ci_application.validation.CIApplicationValidation.validate_access",
        new=AsyncMock(return_value=None),
    ), patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.update_step4_draft"
    ) as svc:
        svc.return_value = _ci_full_schema(10)
        response = await client.put(
            "/api/ci-applications/10/step4",
            json={"consultantConsent": True, "consultantEmail": "sam.anderson@"},
        )
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.anyio
async def test_step4_draft_endpoint_forbidden_for_government(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.ANALYST)
    response = await client.put(
        "/api/ci-applications/10/step4", json={"consultantConsent": False}
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_submit_endpoint_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT, RoleEnum.SIGNING_AUTHORITY)
    with patch(
        "lcfs.web.api.ci_application.validation.CIApplicationValidation.validate_access",
        new=AsyncMock(return_value=None),
    ), patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.submit_application"
    ) as svc:
        svc.return_value = _ci_full_schema(10)
        response = await client.post(
            "/api/ci-applications/10/submit", json=_step4_payload()
        )
        assert response.status_code == status.HTTP_200_OK
        body = response.json()
        assert body["ciApplicationId"] == 10


@pytest.mark.anyio
async def test_submit_endpoint_success_for_signing_authority_only(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.SIGNING_AUTHORITY)
    with patch(
        "lcfs.web.api.ci_application.validation.CIApplicationValidation.validate_access",
        new=AsyncMock(return_value=None),
    ), patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.submit_application"
    ) as svc:
        svc.return_value = _ci_full_schema(10)
        response = await client.post(
            "/api/ci-applications/10/submit", json=_step4_payload()
        )
        assert response.status_code == status.HTTP_200_OK
        svc.assert_awaited_once()


@pytest.mark.anyio
async def test_submit_endpoint_forbidden_for_ci_applicant_only(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    response = await client.post(
        "/api/ci-applications/10/submit", json=_step4_payload()
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_submit_endpoint_validation_error_when_declarations_incomplete(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT, RoleEnum.SIGNING_AUTHORITY)
    payload = _step4_payload()
    payload["declarationSection206"] = False
    response = await client.post("/api/ci-applications/10/submit", json=payload)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


# ---------------------------------------------------------------------------
# Step 5 — Government decision & comments
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_decision_endpoint_forbidden_for_non_government(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.CI_APPLICANT)
    response = await client.post(
        "/api/ci-applications/10/decision", json={"status": "Completed"}
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_decision_endpoint_government_can_complete(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.GOVERNMENT)
    with patch(
        "lcfs.web.api.ci_application.validation.CIApplicationValidation.validate_access",
        new=AsyncMock(return_value=None),
    ), patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.record_decision"
    ) as svc:
        svc.return_value = _ci_full_schema(10)
        response = await client.post(
            "/api/ci-applications/10/decision",
            json={"status": "Completed", "comment": "ok"},
        )
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.anyio
async def test_decision_endpoint_rejects_non_terminal_status(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.GOVERNMENT)
    response = await client.post(
        "/api/ci-applications/10/decision", json={"status": "Recommended"}
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.anyio
async def test_request_pathway_changes_endpoint_keeps_submitted_workflow(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    set_user_role(RoleEnum.ANALYST)
    response_schema = _ci_full_schema(10)
    response_schema.status = CIApplicationStatusSchema(
        ci_application_status_id=2,
        status=CIApplicationStatusEnum.Submitted,
    )
    with patch(
        "lcfs.web.api.ci_application.validation.CIApplicationValidation.validate_access",
        new=AsyncMock(return_value=None),
    ), patch(
        "lcfs.web.api.ci_application.services.CIApplicationServices.request_pathway_changes"
    ) as svc:
        svc.return_value = response_schema
        response = await client.post(
            "/api/ci-applications/10/request-pathway-changes",
            json={},
        )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"]["status"] == "Submitted"


# The legacy /ci-applications/{id}/comments endpoints were retired when
# CI applications were migrated onto the shared internal_comments
# framework. The Step 5 thread now lives at
# /api/internal_comments/ciApplication/{id}; see
# lcfs/tests/internal_comment/ for the corresponding tests.
