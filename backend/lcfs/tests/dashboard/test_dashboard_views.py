"""HTTP-level tests for the dashboard org-fuel-code-counts endpoint (#4579)."""

from unittest.mock import patch

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from starlette import status

from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.dashboard.schema import (
    CIApplicationCountsSchema,
    ComplianceReportCountsSchema,
    InitiativeAgreementCountsSchema,
    OrgInitiativeAgreementCountsSchema,
    OrgFuelCodeCountsSchema,
)


@pytest.fixture
def set_user_role(fastapi_app, set_mock_user):
    def _set(role):
        set_mock_user(fastapi_app, [role])

    return _set


@pytest.mark.anyio
async def test_org_fuel_code_counts_success_for_ci_applicant(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    """A CI applicant gets their organization's in-progress (draft) count."""
    set_user_role(RoleEnum.CI_APPLICANT)
    with patch(
        "lcfs.web.api.dashboard.services.DashboardServices.get_org_fuel_code_counts"
    ) as mock:
        mock.return_value = OrgFuelCodeCountsSchema(draft=4, submitted=2)
        response = await client.get("/api/dashboard/org-fuel-code-counts")

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"draft": 4, "submitted": 2}
        # Org is resolved from the caller, not a query param. Patching the
        # class method with a mock does not pass ``self``, so the resolved
        # organization_id is the first positional arg.
        assert mock.await_args.args[0] is not None


@pytest.mark.anyio
async def test_org_fuel_code_counts_forbidden_for_non_applicant(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    """The endpoint is gated to CI applicant / signing authority — a
    government analyst must not reach it."""
    set_user_role(RoleEnum.ANALYST)
    response = await client.get("/api/dashboard/org-fuel-code-counts")
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_ci_application_counts_success_for_analyst(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    """An IDIR analyst gets the in-progress CI application count (#4789)."""
    set_user_role(RoleEnum.ANALYST)
    with patch(
        "lcfs.web.api.dashboard.services.DashboardServices.get_ci_application_counts"
    ) as mock:
        mock.return_value = CIApplicationCountsSchema(in_progress=17)
        response = await client.get("/api/dashboard/ci-application-counts")

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"inProgress": 17}


@pytest.mark.anyio
async def test_ci_application_counts_forbidden_for_non_analyst(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    """The endpoint is gated to IDIR analysts."""
    set_user_role(RoleEnum.CI_APPLICANT)
    response = await client.get("/api/dashboard/ci-application-counts")
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("role", "is_analyst"),
    [
        (RoleEnum.ANALYST, True),
        (RoleEnum.COMPLIANCE_MANAGER, False),
    ],
)
async def test_compliance_report_counts_match_index_visibility(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
    role: RoleEnum,
    is_analyst: bool,
):
    """The count query follows the index's Analyst adjustment visibility."""
    set_user_role(role)
    with patch(
        "lcfs.web.api.dashboard.services.DashboardServices.get_compliance_report_counts"
    ) as mock:
        mock.return_value = ComplianceReportCountsSchema(pending_reviews=41)
        response = await client.get("/api/dashboard/compliance-report-counts")

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"pendingReviews": 41}
        mock.assert_awaited_once_with(is_analyst)


@pytest.mark.anyio
async def test_initiative_agreement_counts_success_for_ia_manager(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    """IA module roles get the lifecycle counts card data (#4895)."""
    set_user_role(RoleEnum.IA_MANAGER)
    with patch(
        "lcfs.web.api.dashboard.services.DashboardServices.get_initiative_agreement_counts"
    ) as mock:
        mock.return_value = InitiativeAgreementCountsSchema(underway=5)
        response = await client.get("/api/dashboard/initiative-agreement-counts")

        assert response.status_code == status.HTTP_200_OK
        # The card shows agreements underway only; drafts are not counted.
        assert response.json() == {"underway": 5}


@pytest.mark.anyio
async def test_initiative_agreement_counts_forbidden_for_proponent(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    """The card is IDIR-only; a BCeID proponent is refused."""
    set_user_role(RoleEnum.IA_PROPONENT)
    response = await client.get("/api/dashboard/initiative-agreement-counts")
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_org_initiative_agreement_counts_for_proponent(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    """The BCeID card gets its own organization's counts (#4893)."""
    set_user_role(RoleEnum.IA_PROPONENT)
    with patch(
        "lcfs.web.api.dashboard.services.DashboardServices.get_org_initiative_agreement_counts"
    ) as mock:
        mock.return_value = OrgInitiativeAgreementCountsSchema(underway=3, completed=1)
        response = await client.get("/api/dashboard/org-initiative-agreement-counts")

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {"underway": 3, "completed": 1}
        # Scoped to the caller's organization, never a global count.
        called_with = mock.call_args.args[0]
        assert called_with is not None


@pytest.mark.anyio
async def test_org_initiative_agreement_counts_forbidden_for_idir(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_user_role,
):
    """IDIR staff have no organization to scope to; they use the IDIR card."""
    set_user_role(RoleEnum.IA_ANALYST)
    response = await client.get("/api/dashboard/org-initiative-agreement-counts")
    assert response.status_code == status.HTTP_403_FORBIDDEN
