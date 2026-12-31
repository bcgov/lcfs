from unittest.mock import patch, AsyncMock

from lcfs.db.models import UserProfile
from lcfs.db.models.user import UserLoginHistory
import pytest
from fastapi import FastAPI, status
from httpx import AsyncClient
from datetime import datetime
from sqlalchemy import select

from lcfs.db.models.transfer.Transfer import Transfer, TransferRecommendationEnum
from lcfs.db.models.transfer.TransferHistory import TransferHistory
from lcfs.db.models.initiative_agreement.InitiativeAgreement import InitiativeAgreement
from lcfs.db.models.initiative_agreement.InitiativeAgreementHistory import (
    InitiativeAgreementHistory,
)
from lcfs.db.models.admin_adjustment.AdminAdjustment import AdminAdjustment
from lcfs.db.models.admin_adjustment.AdminAdjustmentHistory import (
    AdminAdjustmentHistory,
)
from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
from lcfs.db.models.compliance.ComplianceReport import (
    ComplianceReport,
    ReportingFrequency,
)
from lcfs.db.models.compliance.ComplianceReportHistory import ComplianceReportHistory
from lcfs.db.models.compliance.ComplianceReportStatus import (
    ComplianceReportStatus,
    ComplianceReportStatusEnum,
)
from lcfs.db.models.user.Role import Role, RoleEnum
from lcfs.db.models.user.UserRole import UserRole
from lcfs.settings import settings
from lcfs.web.api.email.services import CHESEmailService
from lcfs.web.api.user.schema import (
    UserActivitiesResponseSchema,
    UserLoginHistoryResponseSchema,
)
from lcfs.web.exception.exceptions import DataNotFoundException


@pytest.mark.anyio
async def test_get_user_activities_as_administrator(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
):
    # Mock the current user as an ADMINISTRATOR
    set_mock_user(fastapi_app, [RoleEnum.ADMINISTRATOR])

    # Assuming user with user_profile_id=7 exists in the database
    target_user_id = 7  # LCFS 1

    # Create activity history records for the target user
    transfer = Transfer(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        agreement_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
        transaction_effective_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
        price_per_unit=1.0,
        quantity=10,
        transfer_category_id=1,
        current_status_id=1,
        recommendation=TransferRecommendationEnum.Record,
        effective_status=True,
    )
    transfer_history = TransferHistory(
        transfer_history_id=1,
        transfer_id=transfer.transfer_id,
        transfer_status_id=3,  # Sent
        user_profile_id=target_user_id,
    )

    initiative = InitiativeAgreement(
        initiative_agreement_id=1,
        compliance_units=100,
        transaction_effective_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
        gov_comment="Test Initiative",
        to_organization_id=1,
        current_status_id=1,
    )
    initiative_history = InitiativeAgreementHistory(
        initiative_agreement_history_id=1,
        initiative_agreement_id=initiative.initiative_agreement_id,
        initiative_agreement_status_id=2,  # Approved
        user_profile_id=target_user_id,
    )

    admin_adjustment = AdminAdjustment(
        admin_adjustment_id=11,
        compliance_units=50,
        transaction_effective_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
        gov_comment="Test Adjustment",
        to_organization_id=1,
        current_status_id=1,
    )
    admin_adjustment_history = AdminAdjustmentHistory(
        admin_adjustment_history_id=1,
        admin_adjustment_id=admin_adjustment.admin_adjustment_id,
        admin_adjustment_status_id=2,  # Approved
        user_profile_id=target_user_id,
    )

    await add_models(
        [
            transfer,
            transfer_history,
            initiative,
            initiative_history,
            admin_adjustment,
            admin_adjustment_history,
        ]
    )

    # Prepare request data
    pagination = {
        "page": 1,
        "size": 10,
        "filters": [],
        "sortOrders": [],
    }

    # Send request to get user activities
    url = fastapi_app.url_path_for("get_user_activities", user_id=target_user_id)
    response = await client.post(url, json=pagination)

    assert response.status_code == status.HTTP_200_OK
    content = UserActivitiesResponseSchema(**response.json())
    assert len(content.activities) == 3  # Should have 3 activity records


@pytest.mark.anyio
async def test_get_user_activities_as_manage_users_same_org(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
):
    # Mock the current user as a user with MANAGE_USERS
    set_mock_user(fastapi_app, [RoleEnum.ADMINISTRATOR, RoleEnum.MANAGE_USERS])

    # Assuming target user with user_profile_id=3 exists and is in organization_id=1
    target_user_id = 1

    # Create activity history records for the target user
    transfer = Transfer(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        agreement_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
        transaction_effective_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
        price_per_unit=1.0,
        quantity=10,
        transfer_category_id=1,
        current_status_id=1,
        recommendation=TransferRecommendationEnum.Record,
        effective_status=True,
    )
    transfer_history = TransferHistory(
        transfer_history_id=1,
        transfer_id=transfer.transfer_id,
        transfer_status_id=3,  # Sent
        user_profile_id=target_user_id,
    )

    await add_models(
        [
            transfer,
            transfer_history,
        ]
    )

    # Prepare request data
    pagination = {
        "page": 1,
        "size": 10,
        "filters": [],
        "sortOrders": [],
    }

    # Send request to get user activities
    url = fastapi_app.url_path_for("get_user_activities", user_id=target_user_id)
    response = await client.post(url, json=pagination)

    assert response.status_code == status.HTTP_200_OK
    content = UserActivitiesResponseSchema(**response.json())
    assert len(content.activities) == 1  # Should have 1 activity record


@pytest.mark.anyio
async def test_get_user_activities_permission_denied(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    # Mock the current user as a user with MANAGE_USERS role in organization_id=1
    set_mock_user(fastapi_app, [RoleEnum.MANAGE_USERS])

    # Assuming target user with user_profile_id=7 exists and is in organization_id=3
    target_user_id = 7

    # Prepare request data
    pagination = {
        "page": 1,
        "size": 10,
        "filters": [],
        "sortOrders": [],
    }

    # Send request to get user activities
    url = fastapi_app.url_path_for("get_user_activities", user_id=target_user_id)
    response = await client.post(url, json=pagination)

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.anyio
async def test_get_all_user_activities_as_administrator(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
):
    # Mock the current user as an ADMINISTRATOR
    set_mock_user(fastapi_app, [RoleEnum.ADMINISTRATOR])

    # Create activity history records for multiple users
    transfer = Transfer(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        agreement_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
        transaction_effective_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
        price_per_unit=1.0,
        quantity=10,
        transfer_category_id=1,
        current_status_id=1,
        recommendation=TransferRecommendationEnum.Record,
        effective_status=True,
    )
    transfer_history = TransferHistory(
        transfer_history_id=1,
        transfer_id=transfer.transfer_id,
        transfer_status_id=3,  # Sent
        user_profile_id=7,  # LCFS 1
        create_date=datetime(2024, 1, 15),
    )

    initiative = InitiativeAgreement(
        initiative_agreement_id=1,
        compliance_units=100,
        transaction_effective_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
        gov_comment="Test Initiative",
        to_organization_id=1,
        current_status_id=1,
    )
    initiative_history = InitiativeAgreementHistory(
        initiative_agreement_history_id=1,
        initiative_agreement_id=initiative.initiative_agreement_id,
        initiative_agreement_status_id=2,  # Approved
        user_profile_id=7,  # LCFS 1
        create_date=datetime(2024, 2, 15),
    )

    compliance_period = CompliancePeriod(compliance_period_id=5521, description="2025")
    submitted_status = ComplianceReportStatus(
        compliance_report_status_id=5521,
        status=ComplianceReportStatusEnum.Submitted,
    )
    draft_status = ComplianceReportStatus(
        compliance_report_status_id=5522, status=ComplianceReportStatusEnum.Draft
    )
    compliance_report = ComplianceReport(
        compliance_report_id=5521,
        compliance_period_id=compliance_period.compliance_period_id,
        organization_id=1,
        current_status_id=submitted_status.compliance_report_status_id,
        compliance_report_group_uuid="5521-activity-filter-test",
        reporting_frequency=ReportingFrequency.ANNUAL,
        version=1,
    )
    compliance_report_history = [
        ComplianceReportHistory(
            compliance_report_id=compliance_report.compliance_report_id,
            status_id=submitted_status.compliance_report_status_id,
            user_profile_id=7,
            create_date=datetime(2024, 3, 15),
        ),
        ComplianceReportHistory(
            compliance_report_id=compliance_report.compliance_report_id,
            status_id=draft_status.compliance_report_status_id,
            user_profile_id=7,
            create_date=datetime(2024, 3, 16),
        ),
    ]

    await add_models(
        [
            transfer,
            transfer_history,
            initiative,
            initiative_history,
            compliance_period,
            submitted_status,
            draft_status,
            compliance_report,
            *compliance_report_history,
        ]
    )

    # Prepare request data
    pagination = {
        "page": 1,
        "size": 10,
        "filters": [],
        "sortOrders": [],
    }

    # Send request to get all user activities
    url = fastapi_app.url_path_for("get_all_user_activities")
    response = await client.post(url, json=pagination)

    assert response.status_code == status.HTTP_200_OK
    content = UserActivitiesResponseSchema(**response.json())
    assert len(content.activities) == 3  # Draft report history is excluded.
    compliance_activities = [
        activity
        for activity in content.activities
        if activity.transaction_type == "ComplianceReport"
    ]
    assert len(compliance_activities) == 1
    assert compliance_activities[0].transaction_id == 5521
    assert compliance_activities[0].action_taken == "Submitted"
    assert compliance_activities[0].user_id == 7
    assert compliance_activities[0].compliance_period == "2025"

    # Grid filters arrive in camelCase while the activity union columns use
    # snake_case. Each visible filter should be applied to the union query.
    for field, value in (
        ("transactionType", "Transfer"),
        ("actionTaken", "Sent"),
        ("transactionId", "CT1"),
        ("transactionType", "ComplianceReport"),
        ("actionTaken", "Submitted"),
        ("transactionId", "CR5521"),
        ("actionTaken", "Draft"),
    ):
        pagination["filters"] = [
            {"field": field, "filter": value, "filterType": "text", "type": "equals"}
        ]
        response = await client.post(url, json=pagination)
        assert response.status_code == status.HTTP_200_OK
        filtered_content = UserActivitiesResponseSchema(**response.json())
        if field == "actionTaken" and value == "Draft":
            assert filtered_content.activities == []
            assert filtered_content.pagination.total == 0
        else:
            assert len(filtered_content.activities) == 1
            expected_type = (
                "ComplianceReport"
                if value in ("ComplianceReport", "Submitted", "CR5521")
                else "Transfer"
            )
            assert filtered_content.activities[0].transaction_type == expected_type

    pagination["filters"] = [
        {
            "field": "transactionId",
            "filterType": "set",
            "values": ["CT1"],
        }
    ]
    response = await client.post(url, json=pagination)
    assert response.status_code == status.HTTP_200_OK
    set_filtered_content = UserActivitiesResponseSchema(**response.json())
    assert len(set_filtered_content.activities) == 1
    assert set_filtered_content.activities[0].transaction_type == "Transfer"

    pagination["filters"] = []
    pagination["sortOrders"] = [{"field": "transactionId", "direction": "asc"}]
    response = await client.post(url, json=pagination)
    assert response.status_code == status.HTTP_200_OK
    sorted_content = UserActivitiesResponseSchema(**response.json())
    assert [activity.transaction_type for activity in sorted_content.activities] == [
        "ComplianceReport",
        "Transfer",
        "InitiativeAgreement",
    ]

    pagination["sortOrders"] = []
    pagination["filters"] = [
        {
            "field": "createDate",
            "filterType": "date",
            "type": "inRange",
            "dateFrom": "2024-01-01",
            "dateTo": "2024-01-31",
        }
    ]
    response = await client.post(url, json=pagination)
    assert response.status_code == status.HTTP_200_OK
    date_filtered_content = UserActivitiesResponseSchema(**response.json())
    assert date_filtered_content.pagination.total == 1
    assert date_filtered_content.activities[0].transaction_type == "Transfer"


@pytest.mark.anyio
async def test_get_all_user_activities_permission_denied(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    # Mock the current user as a user without ADMINISTRATOR role
    set_mock_user(fastapi_app, [RoleEnum.ANALYST])

    # Prepare request data
    pagination = {
        "page": 1,
        "size": 10,
        "filters": [],
        "sortOrders": [],
    }

    # Send request to get all user activities
    url = fastapi_app.url_path_for("get_all_user_activities")
    response = await client.post(url, json=pagination)

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_get_user_activities_user_not_found(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    # Mock the current user as an ADMINISTRATOR
    set_mock_user(fastapi_app, [RoleEnum.ADMINISTRATOR])

    # Non-existent user_id
    non_existent_user_id = 9999

    # Prepare request data
    pagination = {
        "page": 1,
        "size": 10,
        "filters": [],
        "sortOrders": [],
    }

    # Send request to get user activities for a non-existent user
    url = fastapi_app.url_path_for("get_user_activities", user_id=non_existent_user_id)
    response = await client.post(url, json=pagination)

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.anyio
async def test_get_all_user_login_history_as_administrator(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
):
    # Mock the current user as an ADMINISTRATOR
    set_mock_user(fastapi_app, [RoleEnum.ADMINISTRATOR])

    # Prepare login history records for multiple users
    login_history_1 = UserLoginHistory(
        user_login_history_id=1,
        keycloak_email="admin1@example.com",
        external_username="admin_user1",
        keycloak_user_id="user1",
        is_login_successful=True,
        create_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
    )
    login_history_2 = UserLoginHistory(
        user_login_history_id=2,
        keycloak_email="admin2@example.com",
        external_username="admin_user2",
        keycloak_user_id="user2",
        is_login_successful=False,
        login_error_message="Invalid password",
        create_date=datetime.strptime("2024-01-02", "%Y-%m-%d"),
    )

    await add_models([login_history_1, login_history_2])

    # Prepare request data for pagination
    pagination = {
        "page": 1,
        "size": 10,
        "filters": [],
        "sortOrders": [],
    }

    # Send request to get all user login history
    url = fastapi_app.url_path_for("get_all_user_login_history")
    response = await client.post(url, json=pagination)

    assert response.status_code == status.HTTP_200_OK
    content = UserLoginHistoryResponseSchema(**response.json())
    assert len(content.histories) == 2  # Should retrieve 2 records


@pytest.mark.anyio
async def test_get_all_user_login_history_permission_denied(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    # Mock the current user without ADMINISTRATOR role
    set_mock_user(fastapi_app, [RoleEnum.ANALYST])

    # Prepare request data for pagination
    pagination = {
        "page": 1,
        "size": 10,
        "filters": [],
        "sortOrders": [],
    }

    # Send request to get all user login history
    url = fastapi_app.url_path_for("get_all_user_login_history")
    response = await client.post(url, json=pagination)

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_get_all_user_login_history_with_pagination(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
):
    # Mock the current user as an ADMINISTRATOR
    set_mock_user(fastapi_app, [RoleEnum.ADMINISTRATOR])

    # Prepare login history records for testing pagination
    login_history_records = [
        UserLoginHistory(
            user_login_history_id=i,
            keycloak_email=f"user{i}@example.com",
            external_username=f"user_{i}",
            keycloak_user_id=f"user_id_{i}",
            is_login_successful=(i % 2 == 0),
            create_date=datetime.strptime("2024-01-01", "%Y-%m-%d"),
        )
        for i in range(1, 21)  # Assuming 20 records
    ]
    await add_models(login_history_records)

    # Request data for the first page with size 5
    pagination = {
        "page": 1,
        "size": 5,
        "filters": [],
        "sortOrders": [],
    }

    # Send request to get the first page of login history
    url = fastapi_app.url_path_for("get_all_user_login_history")
    response = await client.post(url, json=pagination)

    assert response.status_code == status.HTTP_200_OK
    content = UserLoginHistoryResponseSchema(**response.json())
    assert len(content.histories) == 5
    assert content.pagination.total == 20
    assert content.pagination.page == 1
    assert content.pagination.size == 5
    assert content.pagination.total_pages == 4


@pytest.mark.anyio
async def test_track_logged_in_success(client: AsyncClient, fastapi_app, set_mock_user):
    """Test successful tracking of user login."""
    # Arrange
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])  # Mock user with valid role
    url = "/api/users/logged-in"  # Adjust prefix if needed

    # Mock the UserServices method
    with patch(
        "lcfs.web.api.user.services.UserServices.track_user_login"
    ) as mock_track_user_login:
        mock_track_user_login.return_value = AsyncMock()

        # Act
        response = await client.post(url)

    # Assert
    assert response.status_code == status.HTTP_200_OK
    assert response.text == '"Tracked"'  # FastAPI returns JSON-compatible strings

    # Extract the first argument of the first call
    user_profile = mock_track_user_login.call_args[0][0]
    assert isinstance(user_profile, UserProfile)
    assert mock_track_user_login.call_args.kwargs == {
        "bceid_business_guid": None,
        "bceid_business_name": None,
        "login_note": None,
    }


class _RequestStateMiddleware:
    """Puts values on request.state, as the authentication backend does."""

    def __init__(self, app, **values):
        self.app = app
        self.values = values

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            scope.setdefault("state", {}).update(self.values)
        await self.app(scope, receive, send)


@pytest.mark.anyio
async def test_track_logged_in_records_bceid_business_claims(
    client: AsyncClient, fastapi_app, set_mock_user
):
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])
    fastapi_app.add_middleware(
        _RequestStateMiddleware,
        bceid_business_guid="0123456789ABCDEF0123456789ABCDEF",
        bceid_business_name="Test Business Ltd.",
        bceid_business_check="BCeID business check: allowed in report mode.",
    )

    with patch(
        "lcfs.web.api.user.services.UserServices.track_user_login"
    ) as mock_track_user_login:
        response = await client.post("/api/users/logged-in")

    assert response.status_code == status.HTTP_200_OK
    assert mock_track_user_login.call_args.kwargs == {
        "bceid_business_guid": "0123456789ABCDEF0123456789ABCDEF",
        "bceid_business_name": "Test Business Ltd.",
        "login_note": "BCeID business check: allowed in report mode.",
    }


@pytest.mark.anyio
async def test_update_email_success(
    client: AsyncClient,
    fastapi_app,
    set_mock_user,
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])

    # Prepare request data
    request_data = {"email": "new_email@domain.com"}

    # Act: Send POST request to the endpoint
    url = fastapi_app.url_path_for("update_email")
    response = await client.post(url, json=request_data)

    # Assert: Check response status and content
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.anyio
async def test_get_user_assigned_work_government(client, fastapi_app, set_mock_user):
    mock_work = {
        "compliance_reports": [
            {"compliance_report_id": 1, "organization": "Acme Corp", "period": "2024", "status": "Submitted"}
        ],
        "ci_applications": [],
    }
    with patch(
        "lcfs.web.api.user.views.UserServices.get_user_assigned_work",
        return_value=mock_work,
    ) as mock_svc:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])

        url = fastapi_app.url_path_for("get_user_assigned_work", user_id=7)
        response = await client.get(url)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["complianceReports"]) == 1
        assert data["complianceReports"][0]["organization"] == "Acme Corp"
        assert data["ciApplications"] == []
        mock_svc.assert_called_once_with(7)


@pytest.mark.anyio
async def test_get_user_assigned_work_forbidden_for_bceid(
    client, fastapi_app, set_mock_user
):
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])

    url = fastapi_app.url_path_for("get_user_assigned_work", user_id=7)
    response = await client.get(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN


# ---------------------------------------------------------------------------
# Own-profile and System Admin role guards
# ---------------------------------------------------------------------------


async def _profile_with_roles(dbsession, add_models, username, roles):
    """A government user profile holding the given roles."""
    result = await dbsession.execute(select(Role).where(Role.name.in_(roles)))
    user = UserProfile(
        keycloak_username=username,
        keycloak_email=f"{username}@example.com",
        email=f"{username}@example.com",
        first_name="Test",
        last_name="Person",
        title="Analyst",
        is_active=True,
        user_roles=[UserRole(role=role) for role in result.scalars().all()],
    )
    await add_models([user])
    return user


async def _stored_roles(dbsession, user_profile_id):
    result = await dbsession.execute(
        select(Role.name)
        .join(UserRole, UserRole.role_id == Role.role_id)
        .where(UserRole.user_profile_id == user_profile_id)
    )
    return set(result.scalars().all())


def _user_payload(user, roles, **changes):
    """The update the user form sends: every field, roles in lowercase."""
    return {
        "title": user.title,
        "keycloak_username": user.keycloak_username,
        "keycloak_email": user.keycloak_email,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "is_active": True,
        "roles": [role.value.lower() for role in roles],
        **changes,
    }


_ADMIN_ROLES = [RoleEnum.GOVERNMENT, RoleEnum.ADMINISTRATOR]
_ANALYST_ROLES = [RoleEnum.GOVERNMENT, RoleEnum.ANALYST]


@pytest.fixture
def no_commit(dbsession):
    """Saving a role or status change commits before the account-change email.

    Stub that commit and the email so each test's rows roll back with it.
    """
    with patch.object(dbsession, "commit", AsyncMock()), patch.object(
        CHESEmailService, "send_account_change_email", AsyncMock(return_value=True)
    ), patch("lcfs.web.api.user.services.FastAPICache.clear", AsyncMock()):
        yield


@pytest.mark.anyio
async def test_update_own_roles_forbidden(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
    dbsession,
    no_commit,
):
    user = await _profile_with_roles(dbsession, add_models, "self.admin", _ADMIN_ROLES)
    set_mock_user(
        fastapi_app,
        [RoleEnum.ADMINISTRATOR],
        {"user_profile_id": user.user_profile_id},
    )

    url = fastapi_app.url_path_for("update_user", user_id=user.user_profile_id)
    payload = _user_payload(user, [*_ADMIN_ROLES, RoleEnum.DIRECTOR])
    response = await client.put(url, json=payload)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert await _stored_roles(dbsession, user.user_profile_id) == set(_ADMIN_ROLES)


@pytest.mark.anyio
async def test_update_own_idir_work_role_allowed_on_test(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
    dbsession,
    no_commit,
    monkeypatch,
):
    """The Role switcher on TEST (environment staging) saves an own role switch."""
    monkeypatch.setattr(settings, "environment", "staging")
    stored = [*_ADMIN_ROLES, RoleEnum.ANALYST]
    user = await _profile_with_roles(dbsession, add_models, "self.switch", stored)
    set_mock_user(
        fastapi_app,
        stored,
        {"user_profile_id": user.user_profile_id},
    )

    url = fastapi_app.url_path_for("update_user", user_id=user.user_profile_id)
    payload = _user_payload(user, [*_ADMIN_ROLES, RoleEnum.DIRECTOR])
    response = await client.put(url, json=payload)

    assert response.status_code == status.HTTP_200_OK
    assert await _stored_roles(dbsession, user.user_profile_id) == {
        *_ADMIN_ROLES,
        RoleEnum.DIRECTOR,
    }


@pytest.mark.anyio
@pytest.mark.parametrize("ia_role", [RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER])
async def test_update_own_role_from_director_to_ia_role_on_test(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
    dbsession,
    no_commit,
    monkeypatch,
    ia_role,
):
    """On TEST, a Director can go back to an IA role from their own profile."""
    monkeypatch.setattr(settings, "environment", "staging")
    stored = [*_ADMIN_ROLES, RoleEnum.DIRECTOR]
    user = await _profile_with_roles(dbsession, add_models, "self.ia", stored)
    set_mock_user(
        fastapi_app,
        stored,
        {"user_profile_id": user.user_profile_id},
    )

    url = fastapi_app.url_path_for("update_user", user_id=user.user_profile_id)
    payload = _user_payload(user, [*_ADMIN_ROLES, ia_role])
    response = await client.put(url, json=payload)

    assert response.status_code == status.HTTP_200_OK
    assert await _stored_roles(dbsession, user.user_profile_id) == {
        *_ADMIN_ROLES,
        ia_role,
    }


@pytest.mark.anyio
async def test_update_own_active_status_forbidden(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
    dbsession,
    no_commit,
):
    user = await _profile_with_roles(dbsession, add_models, "self.admin", _ADMIN_ROLES)
    set_mock_user(
        fastapi_app,
        [RoleEnum.ADMINISTRATOR],
        {"user_profile_id": user.user_profile_id},
    )

    url = fastapi_app.url_path_for("update_user", user_id=user.user_profile_id)
    response = await client.put(
        url, json=_user_payload(user, _ADMIN_ROLES, is_active=False)
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN
    await dbsession.refresh(user)
    assert user.is_active is True


@pytest.mark.anyio
async def test_update_own_name_allowed(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
    dbsession,
    no_commit,
):
    user = await _profile_with_roles(dbsession, add_models, "self.admin", _ADMIN_ROLES)
    set_mock_user(
        fastapi_app,
        [RoleEnum.ADMINISTRATOR],
        {"user_profile_id": user.user_profile_id},
    )

    url = fastapi_app.url_path_for("update_user", user_id=user.user_profile_id)
    response = await client.put(
        url, json=_user_payload(user, _ADMIN_ROLES, first_name="Renamed")
    )

    assert response.status_code == status.HTTP_200_OK
    await dbsession.refresh(user)
    assert user.first_name == "Renamed"
    assert await _stored_roles(dbsession, user.user_profile_id) == set(_ADMIN_ROLES)


@pytest.mark.anyio
async def test_administrator_cannot_grant_system_admin(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
    dbsession,
    no_commit,
):
    set_mock_user(fastapi_app, [RoleEnum.ADMINISTRATOR])
    user = await _profile_with_roles(dbsession, add_models, "target", _ANALYST_ROLES)

    url = fastapi_app.url_path_for("update_user", user_id=user.user_profile_id)
    payload = _user_payload(user, [*_ANALYST_ROLES, RoleEnum.SYSTEM_ADMIN])
    response = await client.put(url, json=payload)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert await _stored_roles(dbsession, user.user_profile_id) == set(_ANALYST_ROLES)


@pytest.mark.anyio
async def test_system_admin_can_grant_system_admin(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
    dbsession,
    no_commit,
):
    set_mock_user(fastapi_app, [RoleEnum.ADMINISTRATOR, RoleEnum.SYSTEM_ADMIN])
    user = await _profile_with_roles(dbsession, add_models, "target", _ANALYST_ROLES)

    url = fastapi_app.url_path_for("update_user", user_id=user.user_profile_id)
    payload = _user_payload(user, [*_ANALYST_ROLES, RoleEnum.SYSTEM_ADMIN])
    response = await client.put(url, json=payload)

    assert response.status_code == status.HTTP_200_OK
    assert await _stored_roles(dbsession, user.user_profile_id) == {
        *_ANALYST_ROLES,
        RoleEnum.SYSTEM_ADMIN,
    }


@pytest.mark.anyio
async def test_administrator_cannot_remove_system_admin(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    add_models,
    dbsession,
    no_commit,
):
    set_mock_user(fastapi_app, [RoleEnum.ADMINISTRATOR])
    stored = [*_ADMIN_ROLES, RoleEnum.SYSTEM_ADMIN]
    user = await _profile_with_roles(dbsession, add_models, "target", stored)

    url = fastapi_app.url_path_for("update_user", user_id=user.user_profile_id)
    response = await client.put(url, json=_user_payload(user, _ADMIN_ROLES))

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert await _stored_roles(dbsession, user.user_profile_id) == set(stored)


@pytest.mark.anyio
async def test_administrator_cannot_create_user_with_system_admin(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, no_commit
):
    set_mock_user(fastapi_app, [RoleEnum.ADMINISTRATOR])

    url = fastapi_app.url_path_for("create_user")
    payload = {
        "title": "Analyst",
        "keycloak_username": "new.system.admin",
        "keycloak_email": "new.system.admin@example.com",
        "first_name": "New",
        "last_name": "Person",
        "is_active": True,
        "organization_id": None,
        "roles": ["government", "system admin"],
    }
    response = await client.post(url, json=payload)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    created = await dbsession.execute(
        select(UserProfile).where(UserProfile.keycloak_username == "new.system.admin")
    )
    assert created.scalar_one_or_none() is None
