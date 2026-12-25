from unittest import mock
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from lcfs.db.models import UserProfile
from lcfs.db.models.compliance.ComplianceReport import (
    ComplianceReport,
    SupplementalInitiatorType,
)
from lcfs.db.models.compliance.ComplianceReportStatus import (
    ComplianceReportStatus,
    ComplianceReportStatusEnum,
)
from lcfs.db.models.compliance.ComplianceReportSummary import ComplianceReportSummary
from lcfs.db.models.transaction.Transaction import TransactionActionEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.tests.compliance_report.conftest import mock_summary_repo
from lcfs.web.api.compliance_report.schema import (
    ComplianceReportUpdateSchema,
    ComplianceReportSummaryRowSchema,
    ComplianceReportSummarySchema,
    ReturnStatus,
)
from lcfs.web.api.compliance_report.update_service import ComplianceReportUpdateService
from lcfs.web.api.notification.services import NotificationService
from lcfs.web.exception.exceptions import DataNotFoundException, ServiceException


def _user_holding(*roles):
    """A user holding exactly these roles, as the workflow table reads them."""
    user = MagicMock(spec=UserProfile)
    user.role_names = list(roles)
    return user


REPORTER = _user_holding(RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING)
SIGNER = _user_holding(RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY)
ANALYST = _user_holding(RoleEnum.GOVERNMENT, RoleEnum.ANALYST)
DIRECTOR = _user_holding(RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR)


# Mock for user_has_roles function
@pytest.fixture
def mock_user_has_roles():
    with patch("lcfs.web.api.compliance_report.update_service.user_has_roles") as mock:
        yield mock


@pytest.fixture
def mock_notification_service():
    mock_service = AsyncMock(spec=NotificationService)
    with patch(
        "lcfs.web.api.compliance_report.update_service.Depends",
        return_value=mock_service,
    ):
        yield mock_service


@pytest.fixture
def mock_environment_vars():
    with patch("lcfs.web.api.email.services.settings") as mock_settings:
        mock_settings.ches_auth_url = "http://mock_auth_url"
        mock_settings.ches_email_url = "http://mock_email_url"
        mock_settings.ches_client_id = "mock_client_id"
        mock_settings.ches_client_secret = "mock_client_secret"
        mock_settings.ches_sender_email = "noreply@gov.bc.ca"
        mock_settings.ches_sender_name = "Mock Notification System"
        yield mock_settings


# update_compliance_report
@pytest.mark.anyio
async def test_update_compliance_report_status_change(
    compliance_report_update_service, mock_repo, mock_notification_service
):
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.organization_id = 456
    mock_report.current_status = MagicMock(spec=ComplianceReportStatus)
    mock_report.current_status.status = ComplianceReportStatusEnum.Draft
    mock_report.compliance_period = MagicMock()
    mock_report.compliance_period.description = "2024"
    mock_report.transaction_id = 123

    new_status = MagicMock(spec=ComplianceReportStatus)
    new_status.status = ComplianceReportStatusEnum.Submitted

    report_data = ComplianceReportUpdateSchema(
        status="Submitted", supplemental_note="Test note"
    )

    # Set up mocks
    mock_repo.get_compliance_report_by_id.return_value = mock_report
    mock_repo.get_compliance_report_status_by_desc.return_value = new_status
    compliance_report_update_service.handle_status_change = AsyncMock()
    mock_repo.update_compliance_report.return_value = mock_report
    compliance_report_update_service._perform_notification_call = AsyncMock()

    # Call the method as the supplier's signing authority, who submits
    updated_report = await compliance_report_update_service.update_compliance_report(
        report_id, report_data, SIGNER
    )

    # Assertions
    assert updated_report == mock_report
    mock_repo.get_compliance_report_by_id.assert_called_once_with(report_id, refresh=True)
    mock_repo.get_compliance_report_status_by_desc.assert_called_once_with(
        report_data.status
    )
    compliance_report_update_service.handle_status_change.assert_called_once_with(
        mock_report, new_status.status, mock.ANY
    )
    mock_repo.add_compliance_report_history.assert_called_once_with(mock_report, SIGNER)
    mock_repo.update_compliance_report.assert_called_once_with(mock_report)
    compliance_report_update_service._perform_notification_call.assert_called_once_with(
        mock_report, "Submitted", SIGNER
    )


@pytest.mark.anyio
async def test_update_compliance_report_no_status_change(
    compliance_report_update_service, mock_repo
):
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.current_status = MagicMock(spec=ComplianceReportStatus)
    mock_report.current_status.status = ComplianceReportStatusEnum.Draft
    mock_report.compliance_period = MagicMock()
    mock_report.compliance_period.description = "2024"
    mock_report.transaction_id = 123

    # Status does not change
    report_data = ComplianceReportUpdateSchema(
        status="Draft", supplemental_note="Test note"
    )

    # Set up mocks
    mock_repo.get_compliance_report_by_id.return_value = mock_report
    mock_repo.get_compliance_report_status_by_desc.return_value = (
        mock_report.current_status
    )
    mock_repo.update_compliance_report.return_value = mock_report
    compliance_report_update_service._perform_notification_call = AsyncMock()

    # Call the method (now passing a UserProfile)
    updated_report = await compliance_report_update_service.update_compliance_report(
        report_id, report_data, REPORTER
    )

    # Assertions
    assert updated_report == mock_report
    compliance_report_update_service._perform_notification_call.assert_not_called()
    mock_repo.update_compliance_report.assert_called_once_with(mock_report)


@pytest.mark.anyio
async def test_historical_reassessed_status_is_not_a_new_transition(
    compliance_report_update_service, mock_repo
):
    report = MagicMock(spec=ComplianceReport)
    report.current_status = ComplianceReportStatus(
        status=ComplianceReportStatusEnum.Draft
    )
    mock_repo.get_compliance_report_by_id.return_value = report

    with pytest.raises(HTTPException) as exc:
        await compliance_report_update_service.update_compliance_report(
            1,
            ComplianceReportUpdateSchema(status="Reassessed"),
            DIRECTOR,
        )

    assert exc.value.status_code == 403
    mock_repo.get_compliance_report_status_by_desc.assert_not_called()


@pytest.mark.anyio
async def test_handle_submitted_status_blocks_duplicate_when_reserved_exists(
    compliance_report_update_service,
    mock_user_has_roles,
    mock_repo,
    mock_trxn_repo,
):
    """Regression guard for incident 4368.

    Repeat clicks on Sign-and-Submit each ran the full submitted handler,
    minting one duplicate Reserved transaction per click.
    handle_submitted_status must refuse to run a second time as soon as a
    Reserved transaction already exists for the report — before any
    notifications, FSE auto-submit, summary calc, or transaction creation.
    """
    mock_user_has_roles.return_value = True

    report_id = 1
    report = MagicMock(spec=ComplianceReport)
    report.compliance_report_id = report_id
    report.organization_id = 1
    report.transaction_id = 100  # left behind by the first submit
    report.compliance_report_group_uuid = "test-uuid"

    # The lock returns the persisted transaction_id — what the row-level
    # lock acquires and what the idempotency guard then reads against.
    mock_repo.lock_compliance_report_row.return_value = 100

    existing_reserve = MagicMock()
    existing_reserve.transaction_id = 100
    mock_trxn_repo.get_reserved_transaction_by_id.return_value = existing_reserve

    user = MagicMock(spec=UserProfile)
    user.keycloak_username = "test-user"

    with pytest.raises(HTTPException) as exc:
        await compliance_report_update_service.handle_submitted_status(
            report, user
        )

    assert exc.value.status_code == 409
    # Critical: nothing downstream ran — no FSE auto-submit, no summary
    # calc, no new transaction, no repo update.
    mock_repo.update_compliance_report.assert_not_called()
    mock_trxn_repo.create_transaction.assert_not_called()
    mock_trxn_repo.get_reserved_transaction_by_id.assert_called_once_with(
        100
    )


@pytest.mark.anyio
async def test_handle_submitted_status_lock_resyncs_transaction_id(
    compliance_report_update_service,
    mock_user_has_roles,
    mock_repo,
    mock_trxn_repo,
):
    """Concurrent-race regression for incident 4368.

    Two in-flight submit requests both read the report with
    transaction_id=NULL. The first commits, the second blocks on the row
    lock. When the second wakes up its in-memory `report.transaction_id`
    is still NULL — but the lock returns the freshly-persisted value, and
    the handler must trust *that* (not the stale ORM attribute) for the
    idempotency check. Without this resync the second writer would mint
    a duplicate Reserved row and leave the first one orphaned.
    """
    mock_user_has_roles.return_value = True

    report_id = 1
    report = MagicMock(spec=ComplianceReport)
    report.compliance_report_id = report_id
    report.organization_id = 1
    report.transaction_id = None  # stale — loaded before the lock
    report.compliance_report_group_uuid = "test-uuid"

    # First writer already committed transaction 200; our lock acquisition
    # returns that fresh value.
    mock_repo.lock_compliance_report_row.return_value = 200

    existing_reserve = MagicMock()
    existing_reserve.transaction_id = 200
    mock_trxn_repo.get_reserved_transaction_by_id.return_value = existing_reserve

    user = MagicMock(spec=UserProfile)
    user.keycloak_username = "test-user"

    with pytest.raises(HTTPException) as exc:
        await compliance_report_update_service.handle_submitted_status(
            report, user
        )

    assert exc.value.status_code == 409
    # The idempotency check must use the lock-returned id (200), not the
    # stale in-memory None.
    mock_trxn_repo.get_reserved_transaction_by_id.assert_called_once_with(200)
    mock_trxn_repo.create_transaction.assert_not_called()
    mock_repo.update_compliance_report.assert_not_called()


@pytest.mark.anyio
async def test_create_or_update_reserve_uses_persisted_transaction(
    compliance_report_update_service, mock_trxn_repo
):
    """Even if the in-memory `report.transaction` relationship is None
    (stale identity map, cross-request reload), as long as report.transaction_id
    points at a real Reserved row, the persisted row must be updated rather
    than a new one inserted. This is the second line of defence for the
    duplicate-submission bug."""
    org_service = compliance_report_update_service.org_service
    org_service.calculate_available_balance = AsyncMock(return_value=1_000_000)
    org_service.adjust_balance = AsyncMock()

    persisted = MagicMock()
    persisted.transaction_id = 100
    persisted.compliance_units = 50
    mock_trxn_repo.get_reserved_transaction_by_id.return_value = persisted

    report = MagicMock(spec=ComplianceReport)
    report.compliance_report_id = 1
    report.organization_id = 1
    report.transaction_id = 100
    report.transaction = None  # stale relationship — the bug condition

    await compliance_report_update_service._create_or_update_reserve_transaction(
        credit_change=50, report=report
    )

    # Persisted row was updated, no new transaction created.
    assert persisted.compliance_units == 50
    org_service.adjust_balance.assert_not_called()
    assert report.transaction is persisted


@pytest.mark.anyio
async def test_create_or_update_reserve_locks_the_balance_before_reading_it(
    compliance_report_update_service,
):
    """The reserve is capped against the available balance, so that balance
    is read under the organization's lock, before any concurrent request can
    spend it."""
    calls = []
    org_service = compliance_report_update_service.org_service
    org_service.lock_balance = AsyncMock(
        side_effect=lambda org_id: calls.append(("lock", org_id))
    )

    async def available(org_id):
        calls.append(("read", org_id))
        return 0

    org_service.calculate_available_balance = AsyncMock(side_effect=available)
    org_service.adjust_balance = AsyncMock()

    report = MagicMock(spec=ComplianceReport)
    report.organization_id = 7
    report.transaction_id = None
    report.transaction = None

    await compliance_report_update_service._create_or_update_reserve_transaction(
        credit_change=50, report=report
    )

    assert calls[:2] == [("lock", 7), ("read", 7)]


@pytest.mark.anyio
async def test_update_compliance_report_not_found(
    compliance_report_update_service, mock_repo
):
    # Mock data
    report_id = 1
    report_data = ComplianceReportUpdateSchema(
        status="Submitted", supplemental_note="Test note"
    )

    # Set up mocks
    mock_repo.get_compliance_report_by_id.return_value = None

    # Call the method and check for exception (UserProfile now passed)
    with pytest.raises(DataNotFoundException):
        await compliance_report_update_service.update_compliance_report(
            report_id, report_data, UserProfile()
        )

    mock_repo.get_compliance_report_by_id.assert_called_once_with(report_id, refresh=True)


@pytest.mark.anyio
async def test_handle_submitted_status_insufficient_permissions(
    compliance_report_update_service, mock_user_has_roles
):
    # Mock data
    mock_report = MagicMock(spec=ComplianceReport)

    # Mock user roles (user doesn't have required roles)
    mock_user_has_roles.return_value = False
    compliance_report_update_service.request = MagicMock()
    compliance_report_update_service.request.user = MagicMock()

    # Call the method and check for exception
    with pytest.raises(HTTPException) as exc_info:
        await compliance_report_update_service.handle_submitted_status(
            mock_report, UserProfile()
        )

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Forbidden."


# SUBMIT STATUS TESTS


@pytest.mark.anyio
async def test_handle_submitted_status_auto_submits_fse_records(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    """Test that FSE records in Draft/Updated status are auto-submitted when report is submitted."""
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.organization_id = 123
    mock_report.compliance_report_group_uuid = "report-group-123"
    mock_report.compliance_period = MagicMock(description="2024")
    mock_report.summary = MagicMock(spec=ComplianceReportSummary)
    mock_report.summary.line_20_surplus_deficit_units = 100

    # Mock user roles (user has required roles)
    mock_user_has_roles.return_value = True
    compliance_report_update_service.request = MagicMock()
    compliance_report_update_service.request.user = MagicMock()

    # Mock calculated summary
    calculated_summary = ComplianceReportSummarySchema(
        summary_id=100,
        compliance_report_id=report_id,
        renewable_fuel_target_summary=[
            ComplianceReportSummaryRowSchema(
                line=6,
                field="renewable_fuel_retained",
                gasoline=0,
                diesel=0,
                jet_fuel=0,
            ),
        ],
        low_carbon_fuel_target_summary=[
            ComplianceReportSummaryRowSchema(
                line=12, field="low_carbon_fuel_required", value=0
            ),
        ],
        non_compliance_penalty_summary=[
            ComplianceReportSummaryRowSchema(
                line=21, field="non_compliance_penalty_payable", value=0
            ),
        ],
        can_sign=True,
        line_20_surplus_deficit_units=100,
    )

    # Mock the returned summary
    mock_returned_summary = MagicMock(spec=ComplianceReportSummary)
    mock_returned_summary.line_20_surplus_deficit_units = 100

    # Set up mocks
    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=calculated_summary
    )

    # Mock the charging equipment service
    mock_charging_equipment_service = AsyncMock()
    mock_charging_equipment_service.auto_submit_equipment_for_report = AsyncMock(
        return_value=3  # 3 FSE records were auto-submitted
    )
    compliance_report_update_service._charging_equipment_service = (
        mock_charging_equipment_service
    )

    # Inject the mocked org_service
    compliance_report_update_service.org_service = mock_org_service
    mock_org_service.adjust_balance.return_value = MagicMock()

    # Call the method
    await compliance_report_update_service.handle_submitted_status(
        mock_report, UserProfile()
    )

    # Assertions
    mock_user_has_roles.assert_called_once_with(
        mock.ANY,
        [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
    )

    compliance_report_update_service.final_supply_equipment_repo.sync_reporting_associations_to_latest_equipment.assert_awaited_once_with(
        "report-group-123", 123
    )

    # Verify that auto_submit_equipment_for_report was called
    mock_charging_equipment_service.auto_submit_equipment_for_report.assert_called_once_with(
        report_id, mock_report.organization_id
    )

    # Summary service should be called to recalculate
    mock_summary_service.calculate_compliance_report_summary.assert_called()


@pytest.mark.anyio
async def test_handle_submitted_status_rejects_decommissioned_fse(
    compliance_report_update_service,
    mock_user_has_roles,
):
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 1
    mock_report.organization_id = 123
    mock_report.compliance_report_group_uuid = "report-group-123"
    mock_report.compliance_period = MagicMock(description="2024")

    mock_user_has_roles.return_value = True
    compliance_report_update_service.final_supply_equipment_repo.has_decommissioned_fse_in_report = AsyncMock(
        return_value=True
    )

    with pytest.raises(HTTPException) as exc_info:
        await compliance_report_update_service.handle_submitted_status(
            mock_report, UserProfile()
        )

    assert exc_info.value.status_code == 400
    assert "decommissioned FSE" in exc_info.value.detail
    compliance_report_update_service._charging_equipment_service.auto_submit_equipment_for_report.assert_not_called()


@pytest.mark.anyio
async def test_handle_submitted_status_skips_fse_for_legacy_year(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    """Reports for 2023 and earlier predate FSE — all FSE submission logic must be skipped."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 1
    mock_report.organization_id = 123
    mock_report.compliance_report_group_uuid = "report-group-123"
    mock_report.compliance_period = MagicMock(description="2023")
    mock_report.summary = MagicMock(spec=ComplianceReportSummary)
    mock_report.summary.line_20_surplus_deficit_units = 0

    mock_user_has_roles.return_value = True
    compliance_report_update_service.request = MagicMock()
    compliance_report_update_service.request.user = MagicMock()

    # Any decommissioned-FSE noise should not block a legacy submission
    compliance_report_update_service.final_supply_equipment_repo.has_decommissioned_fse_in_report = AsyncMock(
        return_value=True
    )

    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=MagicMock(line_20_surplus_deficit_units=0)
    )
    compliance_report_update_service.org_service = mock_org_service
    mock_org_service.adjust_balance.return_value = MagicMock()

    await compliance_report_update_service.handle_submitted_status(
        mock_report, UserProfile()
    )

    compliance_report_update_service.final_supply_equipment_repo.sync_reporting_associations_to_latest_equipment.assert_not_awaited()
    compliance_report_update_service.final_supply_equipment_repo.deactivate_decommissioned_fse_for_report.assert_not_awaited()
    compliance_report_update_service.final_supply_equipment_repo.has_decommissioned_fse_in_report.assert_not_awaited()
    compliance_report_update_service._charging_equipment_service.auto_submit_equipment_for_report.assert_not_called()


@pytest.mark.anyio
async def test_handle_submitted_status_refreshes_decommissioned_fse_for_original_report(
    compliance_report_update_service,
    mock_user_has_roles,
):
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 1
    mock_report.organization_id = 123
    mock_report.compliance_report_group_uuid = "report-group-123"
    mock_report.compliance_period = MagicMock(description="2024")
    mock_report.supplemental_initiator = None
    mock_report.compliance_period.description = "2024"

    mock_user_has_roles.return_value = True
    compliance_report_update_service.summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=MagicMock(line_20_surplus_deficit_units=0)
    )
    compliance_report_update_service._create_or_update_reserve_transaction = AsyncMock(
        return_value=0
    )
    compliance_report_update_service._validate_organization_details_for_submission = (
        AsyncMock()
    )

    await compliance_report_update_service.handle_submitted_status(
        mock_report, UserProfile()
    )

    # Deactivation is now compliance-period-aware and matches the whole report
    # group: only FSE decommissioned before the reported year are deactivated.
    compliance_report_update_service.final_supply_equipment_repo.deactivate_decommissioned_fse_for_report.assert_awaited_once_with(
        "report-group-123", compliance_year=2024
    )


@pytest.mark.anyio
async def test_handle_submitted_status_skips_decommissioned_refresh_for_supplemental(
    compliance_report_update_service,
    mock_user_has_roles,
):
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 1
    mock_report.organization_id = 123
    mock_report.compliance_report_group_uuid = "report-group-123"
    mock_report.compliance_period = MagicMock(description="2024")
    mock_report.supplemental_initiator = SupplementalInitiatorType.SUPPLIER_SUPPLEMENTAL

    mock_user_has_roles.return_value = True
    compliance_report_update_service.summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=MagicMock(line_20_surplus_deficit_units=0)
    )
    compliance_report_update_service._create_or_update_reserve_transaction = AsyncMock(
        return_value=0
    )
    compliance_report_update_service._validate_organization_details_for_submission = (
        AsyncMock()
    )

    await compliance_report_update_service.handle_submitted_status(
        mock_report, UserProfile()
    )

    compliance_report_update_service.final_supply_equipment_repo.deactivate_decommissioned_fse_for_report.assert_not_awaited()


@pytest.mark.anyio
async def test_handle_submitted_status_with_existing_summary(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.organization_id = 123  # Mock organization ID
    mock_report.summary = MagicMock(spec=ComplianceReportSummary)
    mock_report.summary.line_20_surplus_deficit_units = 100  # Mock compliance units

    # Mock existing summary with user-edited values
    existing_summary = MagicMock(spec=ComplianceReportSummary)
    existing_summary.line_6_renewable_fuel_retained_gasoline = 1000
    existing_summary.line_7_previously_retained_diesel = 2000
    existing_summary.line_8_obligation_deferred_jet_fuel = 3000

    # Mock user roles (user has required roles)
    mock_user_has_roles.return_value = True
    compliance_report_update_service.request = MagicMock()
    compliance_report_update_service.request.user = MagicMock()

    # Mock calculated summary
    calculated_summary = ComplianceReportSummarySchema(
        summary_id=100,
        compliance_report_id=report_id,
        renewable_fuel_target_summary=[
            ComplianceReportSummaryRowSchema(
                line=6,
                field="renewable_fuel_retained",
                gasoline=0,
                diesel=0,
                jet_fuel=0,
            ),
            ComplianceReportSummaryRowSchema(
                line=7, field="previously_retained", gasoline=0, diesel=0, jet_fuel=0
            ),
            ComplianceReportSummaryRowSchema(
                line=8, field="obligation_deferred", gasoline=0, diesel=0, jet_fuel=0
            ),
        ],
        low_carbon_fuel_target_summary=[
            ComplianceReportSummaryRowSchema(
                line=12, field="low_carbon_fuel_required", value=0
            ),
        ],
        non_compliance_penalty_summary=[
            ComplianceReportSummaryRowSchema(
                line=21, field="non_compliance_penalty_payable", value=0
            ),
        ],
        can_sign=True,
        line_20_surplus_deficit_units=100,
    )

    # Mock the returned summary from save_compliance_report_summary to have the proper attribute
    mock_returned_summary = MagicMock(spec=ComplianceReportSummary)
    mock_returned_summary.line_20_surplus_deficit_units = 100

    # Set up mocks
    mock_summary_repo.get_summary_by_report_id.return_value = existing_summary
    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=calculated_summary
    )
    mock_summary_repo.save_compliance_report_summary.return_value = (
        mock_returned_summary
    )

    # Inject the mocked org_service into the service being tested
    compliance_report_update_service.org_service = mock_org_service

    # Mock the adjust_balance method to return a mocked transaction result
    mock_org_service.adjust_balance.return_value = MagicMock()

    # Call the method
    await compliance_report_update_service.handle_submitted_status(
        mock_report, UserProfile()
    )

    # Assertions
    mock_user_has_roles.assert_called_once_with(
        mock.ANY,
        [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
    )

    # With new logic, we don't call get_summary_by_report_id directly
    # The summary service handles all the logic internally
    mock_summary_repo.get_summary_by_report_id.assert_not_called()

    # Summary service should be called at least once to recalculate
    mock_summary_service.calculate_compliance_report_summary.assert_called()
    mock_summary_service.calculate_compliance_report_summary.assert_any_call(report_id)

    # Save should NOT be called in the new implementation
    mock_summary_repo.save_compliance_report_summary.assert_not_called()


@pytest.mark.anyio
async def test_handle_submitted_status_without_existing_summary(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.summary = None
    # Mock user roles (user has required roles)
    mock_user_has_roles.return_value = True
    compliance_report_update_service.request = MagicMock()
    compliance_report_update_service.request.user = MagicMock()
    # Mock calculated summary - should be model-like object with line_20_surplus_deficit_units
    calculated_summary = MagicMock(spec=ComplianceReportSummary)
    calculated_summary.line_20_surplus_deficit_units = 150

    # Set up mocks
    mock_summary_repo.get_summary_by_report_id.return_value = None
    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=calculated_summary
    )
    # Inject the mocked org_service into the service being tested
    compliance_report_update_service.org_service = mock_org_service

    # Mock the adjust_balance method to return a mocked transaction result
    mock_org_service.adjust_balance.return_value = MagicMock()
    # Mock the returned summary from add_compliance_report_summary to have the proper attribute
    mock_returned_summary = MagicMock(spec=ComplianceReportSummary)
    mock_returned_summary.line_20_surplus_deficit_units = 150
    mock_summary_repo.add_compliance_report_summary.return_value = mock_returned_summary
    # Call the method
    await compliance_report_update_service.handle_submitted_status(
        mock_report, UserProfile()
    )

    # Assertions
    # With new logic, calculate_compliance_report_summary is called
    mock_summary_service.calculate_compliance_report_summary.assert_called()
    mock_summary_service.calculate_compliance_report_summary.assert_any_call(report_id)

    # Since summary was None, it should be assigned from calculated_summary
    assert mock_report.summary == calculated_summary

    # With new logic, add_compliance_report_summary is NOT called
    # The summary service handles the creation internally
    mock_summary_repo.add_compliance_report_summary.assert_not_called()

    # Check if report is updated
    mock_repo.update_compliance_report.assert_called_once_with(mock_report)


@pytest.mark.anyio
async def test_handle_submitted_status_partial_existing_values(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.summary = MagicMock(spec=ComplianceReportSummary)
    mock_report.summary.summary_id = 100
    mock_report.summary.line_20_surplus_deficit_units = 75
    # Mock user roles (user has required roles)
    mock_user_has_roles.return_value = True
    compliance_report_update_service.request = MagicMock()
    compliance_report_update_service.request.user = MagicMock()
    # Mock existing summary with some user-edited values
    existing_summary = MagicMock(spec=ComplianceReportSummary)
    existing_summary.line_6_renewable_fuel_retained_gasoline = 1000
    existing_summary.line_7_previously_retained_diesel = None  # Not edited by user
    existing_summary.line_8_obligation_deferred_jet_fuel = 3000

    # Mock calculated summary
    calculated_summary = ComplianceReportSummarySchema(
        summary_id=100,
        compliance_report_id=report_id,
        renewable_fuel_target_summary=[
            ComplianceReportSummaryRowSchema(
                line=6,
                field="renewable_fuel_retained",
                gasoline=0,
                diesel=0,
                jet_fuel=0,
            ),
            ComplianceReportSummaryRowSchema(
                line=7,
                field="previously_retained",
                gasoline=0,
                diesel=2000,
                jet_fuel=0,
            ),
            ComplianceReportSummaryRowSchema(
                line=8, field="obligation_deferred", gasoline=0, diesel=0, jet_fuel=0
            ),
        ],
        low_carbon_fuel_target_summary=[
            ComplianceReportSummaryRowSchema(
                line=12, field="low_carbon_fuel_required", value=0
            ),
        ],
        non_compliance_penalty_summary=[
            ComplianceReportSummaryRowSchema(
                line=21, field="non_compliance_penalty_payable", value=0
            ),
        ],
        can_sign=True,
        line_20_surplus_deficit_units=75,
    )
    # Mock the returned summary from save_compliance_report_summary to have the proper attribute
    mock_returned_summary = MagicMock(spec=ComplianceReportSummary)
    mock_returned_summary.line_20_surplus_deficit_units = 75

    # Set up mocks
    mock_summary_repo.get_summary_by_report_id.return_value = existing_summary
    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=calculated_summary
    )
    # Mock save_compliance_report_summary to return the proper object
    mock_summary_repo.save_compliance_report_summary.return_value = (
        mock_returned_summary
    )
    # Inject the mocked org_service into the service being tested
    compliance_report_update_service.org_service = mock_org_service

    # Mock the adjust_balance method to return a mocked transaction result
    mock_org_service.adjust_balance.return_value = MagicMock()
    # Call the method
    await compliance_report_update_service.handle_submitted_status(
        mock_report, UserProfile()
    )

    # Assertions
    # With new logic, summary is calculated but not manually saved/locked
    mock_summary_service.calculate_compliance_report_summary.assert_called()
    # Save is NOT called in the new implementation
    mock_summary_repo.save_compliance_report_summary.assert_not_called()
    # The preservation of user-edited values happens inside calculate_compliance_report_summary
    # which is mocked in this test, so we can't verify the actual preservation here


@pytest.mark.anyio
async def test_handle_submitted_status_no_user_edits(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.summary = MagicMock(spec=ComplianceReportSummary)
    mock_report.summary.summary_id = 100
    mock_report.summary.line_20_surplus_deficit_units = 200
    # Mock user roles (user has required roles)
    mock_user_has_roles.return_value = True
    compliance_report_update_service.request = MagicMock()
    compliance_report_update_service.request.user = MagicMock()
    # Mock existing summary with no user-edited values
    existing_summary = MagicMock(spec=ComplianceReportSummary)
    existing_summary.line_6_renewable_fuel_retained_gasoline = None
    existing_summary.line_7_previously_retained_diesel = None
    existing_summary.line_8_obligation_deferred_jet_fuel = None

    # Mock calculated summary
    calculated_summary = ComplianceReportSummarySchema(
        summary_id=100,
        compliance_report_id=report_id,
        renewable_fuel_target_summary=[
            ComplianceReportSummaryRowSchema(
                line=6,
                field="renewable_fuel_retained",
                gasoline=100,
                diesel=200,
                jet_fuel=300,
            ),
            ComplianceReportSummaryRowSchema(
                line=7,
                field="previously_retained",
                gasoline=400,
                diesel=500,
                jet_fuel=600,
            ),
            ComplianceReportSummaryRowSchema(
                line=8,
                field="obligation_deferred",
                gasoline=700,
                diesel=800,
                jet_fuel=900,
            ),
        ],
        low_carbon_fuel_target_summary=[
            ComplianceReportSummaryRowSchema(
                line=12, field="low_carbon_fuel_required", value=0
            ),
        ],
        non_compliance_penalty_summary=[
            ComplianceReportSummaryRowSchema(
                line=21, field="non_compliance_penalty_payable", value=0
            ),
        ],
        can_sign=True,
        line_20_surplus_deficit_units=200,
    )
    # Mock the returned summary from save_compliance_report_summary to have the proper attribute
    mock_returned_summary = MagicMock(spec=ComplianceReportSummary)
    mock_returned_summary.line_20_surplus_deficit_units = 200
    # Set up mocks
    mock_summary_repo.get_summary_by_report_id.return_value = existing_summary
    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=calculated_summary
    )
    # Mock save_compliance_report_summary to return the proper object
    mock_summary_repo.save_compliance_report_summary.return_value = (
        mock_returned_summary
    )
    # Inject the mocked org_service into the service being tested
    compliance_report_update_service.org_service = mock_org_service

    # Mock the adjust_balance method to return a mocked transaction result
    mock_org_service.adjust_balance.return_value = MagicMock()
    # Call the method
    await compliance_report_update_service.handle_submitted_status(
        mock_report, UserProfile()
    )

    # Assertions
    # With new logic, summary is calculated but not manually saved/locked
    mock_summary_service.calculate_compliance_report_summary.assert_called()
    # Save is NOT called in the new implementation
    mock_summary_repo.save_compliance_report_summary.assert_not_called()
    # All calculated values are used since there are no user edits to preserve


@pytest.mark.anyio
async def test_handle_submitted_no_sign(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.summary = MagicMock(spec=ComplianceReportSummary)
    mock_report.summary.summary_id = 100
    mock_report.summary.line_20_surplus_deficit_units = -50
    # Mock user roles (user has required roles)
    mock_user_has_roles.return_value = True
    compliance_report_update_service.request = MagicMock()
    compliance_report_update_service.request.user = MagicMock()
    # Mock existing summary with no user-edited values
    existing_summary = MagicMock(spec=ComplianceReportSummary)

    # Mock calculated summary
    calculated_summary = ComplianceReportSummarySchema(
        summary_id=100,
        compliance_report_id=report_id,
        renewable_fuel_target_summary=[],
        low_carbon_fuel_target_summary=[],
        non_compliance_penalty_summary=[],
        can_sign=False,
    )

    # Set up mocks
    mock_summary_repo.get_summary_by_report_id.return_value = existing_summary
    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=calculated_summary
    )
    # Inject the mocked org_service into the service being tested
    compliance_report_update_service.org_service = mock_org_service

    # With new logic, can_sign is NOT checked on submission
    # The method should complete successfully even with can_sign=False
    await compliance_report_update_service.handle_submitted_status(
        mock_report, UserProfile()
    )

    # Verify summary was calculated but not locked
    mock_summary_service.calculate_compliance_report_summary.assert_called()


def _deficit_report(report_id, organization_id, line_20, line_17):
    report = MagicMock(spec=ComplianceReport)
    report.compliance_report_id = report_id
    report.organization_id = organization_id
    report.compliance_period = MagicMock(description="2024")
    report.summary = MagicMock(spec=ComplianceReportSummary)
    report.summary.line_20_surplus_deficit_units = line_20
    report.summary.line_17_non_banked_units_used = line_17
    report.transaction = None
    return report


@pytest.mark.anyio
async def test_handle_submitted_status_skips_reserve_without_line_17_credits(
    compliance_report_update_service,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    """Scenario: The summary holds no credits at the deadline (Line 17 is 0),
    so the whole deficit is the Line 21 penalty and nothing is reserved,
    even though the live balance is high."""
    mock_user_has_roles.return_value = True
    report = _deficit_report(1, 123, line_20=-150, line_17=0)

    mock_summary_service.calculate_compliance_report_summary.return_value = (
        report.summary
    )
    mock_org_service.calculate_available_balance.return_value = 100000

    await compliance_report_update_service.handle_submitted_status(
        report, UserProfile()
    )

    mock_org_service.adjust_balance.assert_not_awaited()
    assert report.transaction is None


@pytest.mark.anyio
async def test_handle_submitted_status_caps_reserve_to_line_17(
    compliance_report_update_service,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    """Scenario: Line 17 covers only part of the deficit, so the reserve is
    capped at Line 17 even though the live balance is higher (#3262)."""
    mock_user_has_roles.return_value = True
    report = _deficit_report(2, 321, line_20=-120000, line_17=80000)

    mock_summary_service.calculate_compliance_report_summary.return_value = (
        report.summary
    )
    mock_org_service.calculate_available_balance.return_value = 120000
    mock_transaction = MagicMock()
    mock_org_service.adjust_balance.return_value = mock_transaction

    await compliance_report_update_service.handle_submitted_status(
        report, UserProfile()
    )

    mock_org_service.adjust_balance.assert_awaited_once_with(
        transaction_action=TransactionActionEnum.Reserved,
        compliance_units=-80000,
        organization_id=321,
    )
    assert report.transaction is mock_transaction


@pytest.mark.anyio
async def test_handle_submitted_status_caps_to_live_balance_when_smaller(
    compliance_report_update_service,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    """Scenario: Live balance is lower than Line 17, so the reserve is limited by current availability."""
    mock_user_has_roles.return_value = True
    report = _deficit_report(3, 555, line_20=-120000, line_17=100000)

    mock_summary_service.calculate_compliance_report_summary.return_value = (
        report.summary
    )
    mock_org_service.calculate_available_balance.return_value = 40000
    mock_transaction = MagicMock()
    mock_org_service.adjust_balance.return_value = mock_transaction

    await compliance_report_update_service.handle_submitted_status(
        report, UserProfile()
    )

    mock_org_service.adjust_balance.assert_awaited_once_with(
        transaction_action=TransactionActionEnum.Reserved,
        compliance_units=-40000,
        organization_id=555,
    )
    assert report.transaction is mock_transaction


@pytest.mark.anyio
async def test_create_or_update_reserve_reserves_each_deficit_line_17_covers(
    compliance_report_update_service, mock_org_service
):
    """Regression for #5031: two submitted reports with deficits of 242 and
    74, both covered by Line 17, must reserve 316 in total. The old cap
    counted credits by Transaction.create_date, so credits recorded after
    the deadline but effective before it reserved nothing."""
    first = _deficit_report(10, 9, line_20=-242, line_17=500)
    second = _deficit_report(11, 9, line_20=-74, line_17=500)
    # The first reserve comes out of the live balance before the second runs.
    mock_org_service.calculate_available_balance.side_effect = [500, 258]

    await compliance_report_update_service._create_or_update_reserve_transaction(
        -242, first
    )
    await compliance_report_update_service._create_or_update_reserve_transaction(
        -74, second
    )

    reserved = [
        call.kwargs["compliance_units"]
        for call in mock_org_service.adjust_balance.await_args_list
    ]
    assert reserved == [-242, -74]
    assert all(
        call.kwargs["transaction_action"] == TransactionActionEnum.Reserved
        for call in mock_org_service.adjust_balance.await_args_list
    )


@pytest.mark.anyio
async def test_create_or_update_reserve_counts_prior_issuance_excluded_from_line_17(
    compliance_report_update_service, mock_org_service, mock_trxn_repo
):
    """Scenario: A supplemental's summary covers the deficit with Line 17
    plus credits issued to an earlier version after the deadline, which
    Line 17 leaves out. The reserve counts the same credits."""
    report = _deficit_report(20, 77, line_20=-250, line_17=100)
    report.version = 1
    report.compliance_report_group_uuid = "group-20"
    mock_trxn_repo.get_prior_group_adjustments_excluded_from_line_17.return_value = 200
    mock_org_service.calculate_available_balance.return_value = 1000

    units = (
        await compliance_report_update_service._create_or_update_reserve_transaction(
            -250, report
        )
    )

    assert units == -250
    mock_trxn_repo.get_prior_group_adjustments_excluded_from_line_17.assert_awaited_once_with(
        "group-20", 77, 20, 2024, 1
    )
    mock_org_service.adjust_balance.assert_awaited_once_with(
        transaction_action=TransactionActionEnum.Reserved,
        compliance_units=-250,
        organization_id=77,
    )


# Fixture to create a real instance of OrganizationsService with its actual adjust_balance logic.
@pytest.fixture
def org_service_instance():
    # Import the real OrganizationsService (adjust the import path as needed)
    from lcfs.web.api.organizations.services import OrganizationsService

    service = OrganizationsService()
    service.calculate_available_balance = AsyncMock(return_value=50)
    service.calculate_reserved_balance = AsyncMock(return_value=20)
    dummy_transaction = MagicMock()  # a dummy Transaction instance
    service.transaction_repo = MagicMock()
    service.transaction_repo.lock_organization_balance = AsyncMock()
    service.transaction_repo.create_transaction = AsyncMock(
        return_value=dummy_transaction
    )
    return service


@pytest.mark.anyio
async def test_adjust_balance_reserved_positive_allowed(org_service_instance):
    """
    Reserved transactions with a positive compliance_units should be allowed without checking available balance.
    Even if the positive value exceeds the available balance, the transaction should proceed.
    """
    compliance_units = 100  # positive value; exceeds available_balance (50)
    transaction = await org_service_instance.adjust_balance(
        transaction_action=TransactionActionEnum.Reserved,
        compliance_units=compliance_units,
        organization_id=1,
    )
    # Verify that the transaction repo's create_transaction method was called with the correct parameters.
    org_service_instance.transaction_repo.create_transaction.assert_called_once_with(
        TransactionActionEnum.Reserved, compliance_units, 1
    )
    assert transaction is not None


@pytest.mark.anyio
async def test_adjust_balance_reserved_negative_exceeds_balance(org_service_instance):
    """
    Reserved transactions with negative compliance_units must not exceed available balance.
    A negative value whose absolute exceeds the available balance should raise a ValueError.
    """
    compliance_units = -60  # negative value; abs(60) > available_balance (50)
    with pytest.raises(
        ValueError, match="Reserve amount cannot exceed available balance."
    ):
        await org_service_instance.adjust_balance(
            transaction_action=TransactionActionEnum.Reserved,
            compliance_units=compliance_units,
            organization_id=1,
        )


@pytest.mark.anyio
async def test_handle_recommended_by_analyst_status_not_superseded(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_analyst: MagicMock,
    mock_compliance_report_recommended_analyst: MagicMock,
):
    # Arrange
    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)
    # Mock the charging equipment service
    mock_charging_equipment_service = AsyncMock()
    mock_charging_equipment_service.auto_validate_equipment_for_report = AsyncMock(
        return_value=0
    )
    compliance_report_update_service._charging_equipment_service = (
        mock_charging_equipment_service
    )

    # Patch user_has_roles directly for this test
    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        # Act
        await compliance_report_update_service.handle_recommended_by_analyst_status(
            mock_compliance_report_recommended_analyst, mock_user_profile_analyst
        )

        # Assert
        mock_repo.get_draft_report_by_group_uuid.assert_called_once_with(
            mock_compliance_report_recommended_analyst.compliance_report_group_uuid
        )
        # Verify that auto_validate_equipment_for_report was called
        mock_charging_equipment_service.auto_validate_equipment_for_report.assert_called_once_with(
            mock_compliance_report_recommended_analyst.compliance_report_id,
            mock_compliance_report_recommended_analyst.organization_id,
        )


@pytest.mark.anyio
async def test_handle_recommended_by_analyst_status_skips_fse_for_legacy_year(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_analyst: MagicMock,
    mock_compliance_report_recommended_analyst: MagicMock,
):
    """FSE didn't exist before 2024 — analyst adjustments of legacy reports must
    not auto-validate (mutate) FSE records, mirroring the supplier submission guard."""
    # Arrange a legacy compliance year
    mock_compliance_report_recommended_analyst.compliance_period.description = "2023"
    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)
    mock_charging_equipment_service = AsyncMock()
    mock_charging_equipment_service.auto_validate_equipment_for_report = AsyncMock(
        return_value=0
    )
    compliance_report_update_service._charging_equipment_service = (
        mock_charging_equipment_service
    )

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        # Act
        await compliance_report_update_service.handle_recommended_by_analyst_status(
            mock_compliance_report_recommended_analyst, mock_user_profile_analyst
        )

        # Assert FSE auto-validation skipped for legacy year
        mock_charging_equipment_service.auto_validate_equipment_for_report.assert_not_called()


@pytest.mark.anyio
async def test_handle_recommended_by_analyst_status_superseded(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_analyst: MagicMock,
    mock_compliance_report_recommended_analyst: MagicMock,
    mock_compliance_report_draft: MagicMock,  # Newer draft
):
    """Test handle_recommended_by_analyst_status raises 409 if superseded."""
    # Arrange
    mock_compliance_report_draft.version = (
        mock_compliance_report_recommended_analyst.version + 1
    )  # Ensure draft is newer
    mock_repo.get_draft_report_by_group_uuid = AsyncMock(
        return_value=mock_compliance_report_draft
    )

    # Act & Assert
    with pytest.raises(HTTPException) as excinfo:
        await compliance_report_update_service.handle_recommended_by_analyst_status(
            mock_compliance_report_recommended_analyst, mock_user_profile_analyst
        )
    assert excinfo.value.status_code == 409
    assert "superseded by a draft" in excinfo.value.detail.lower()
    mock_repo.get_draft_report_by_group_uuid.assert_called_once()


@pytest.mark.anyio
async def test_handle_recommended_by_manager_status_not_superseded(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_manager: MagicMock,
    mock_compliance_report_recommended_manager: MagicMock,
):
    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)
    # Arrange user roles check to pass
    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        # Act
        await compliance_report_update_service.handle_recommended_by_manager_status(
            mock_compliance_report_recommended_manager, mock_user_profile_manager
        )
    # Assert (after Act)
    mock_repo.get_draft_report_by_group_uuid.assert_called_once_with(
        mock_compliance_report_recommended_manager.compliance_report_group_uuid
    )


@pytest.mark.anyio
async def test_handle_recommended_by_manager_status_superseded(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_manager: MagicMock,
    mock_compliance_report_recommended_manager: MagicMock,
    mock_compliance_report_draft: MagicMock,  # Newer draft
):
    """Test handle_recommended_by_manager_status raises 409 if superseded."""
    # Arrange
    mock_compliance_report_draft.version = (
        mock_compliance_report_recommended_manager.version + 1
    )  # Ensure draft is newer
    mock_repo.get_draft_report_by_group_uuid = AsyncMock(
        return_value=mock_compliance_report_draft
    )

    # Act & Assert
    with pytest.raises(HTTPException) as excinfo:
        await compliance_report_update_service.handle_recommended_by_manager_status(
            mock_compliance_report_recommended_manager, mock_user_profile_manager
        )
    assert excinfo.value.status_code == 409
    assert "superseded by a draft" in excinfo.value.detail.lower()
    mock_repo.get_draft_report_by_group_uuid.assert_called_once()


@pytest.mark.anyio
async def test_handle_assessed_status_not_superseded(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
    mock_compliance_report_assessed: MagicMock,
):
    # Arrange
    # Create a mock SQLAlchemy model object, not schema
    mock_report_model = MagicMock(spec=ComplianceReport)
    mock_report_model.compliance_report_id = (
        mock_compliance_report_assessed.compliance_report_id
    )
    mock_report_model.compliance_report_group_uuid = (
        mock_compliance_report_assessed.compliance_report_group_uuid
    )
    mock_report_model.version = mock_compliance_report_assessed.version
    # Set a mock transaction object on the model
    mock_report_model.transaction = MagicMock()
    mock_report_model.transaction.compliance_units = 100
    # Set is_non_assessment to False to enter transaction logic
    mock_report_model.is_non_assessment = False
    mock_report_model.compliance_period = MagicMock(description="2024")
    # Mock the summary that should already be locked from "Recommended by Analyst" step
    mock_summary = MagicMock()
    mock_summary.line_20_surplus_deficit_units = 100
    mock_summary.is_locked = True
    mock_report_model.summary = mock_summary

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    # Patch roles check to ensure it passes
    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        # Act
        await compliance_report_update_service.handle_assessed_status(
            mock_report_model, mock_user_profile_director
        )

    # Assert
    mock_repo.get_draft_report_by_group_uuid.assert_called_once_with(
        mock_report_model.compliance_report_group_uuid
    )
    # Assert that the transaction attribute was accessed and modified
    assert (
        mock_report_model.transaction.transaction_action
        == TransactionActionEnum.Adjustment
    )
    assert (
        mock_report_model.transaction.update_user
        == mock_user_profile_director.keycloak_username
    )
    # Verify compliance units were set to the summary value
    assert (
        mock_report_model.transaction.compliance_units
        == mock_summary.line_20_surplus_deficit_units
    )
    mock_repo.update_compliance_report.assert_called_once_with(mock_report_model)


@pytest.mark.anyio
async def test_handle_assessed_status_caps_to_pre_deadline(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
):
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 999
    mock_report.compliance_report_group_uuid = "group-999"
    mock_report.version = 1
    mock_report.organization_id = 321
    mock_report.transaction = MagicMock()
    mock_report.is_non_assessment = False
    mock_report.compliance_period = MagicMock(description="2024")
    mock_report.transaction.compliance_units = -200
    mock_report.transaction.transaction_action = TransactionActionEnum.Reserved
    mock_report.compliance_period = MagicMock(description="2024")

    mock_summary = MagicMock()
    mock_summary.line_20_surplus_deficit_units = -300
    mock_summary.is_locked = True
    mock_report.summary = mock_summary

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    compliance_report_update_service.org_service.calculate_available_balance.return_value = (
        500
    )

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        await compliance_report_update_service.handle_assessed_status(
            mock_report, mock_user_profile_director
        )

    # Now recalculates available balance for negative credit changes
    compliance_report_update_service.org_service.calculate_available_balance.assert_awaited_once_with(
        mock_report.organization_id
    )
    # ...under the organization's balance lock.
    compliance_report_update_service.org_service.lock_balance.assert_awaited_once_with(
        mock_report.organization_id
    )
    assert (
        mock_report.transaction.transaction_action == TransactionActionEnum.Adjustment
    )
    # available_balance=500, existing reserve=-200, so effective=500+200=700
    # final_units = -min(300, max(700, 0)) = -300 (full amount, since enough balance)
    assert mock_report.transaction.compliance_units == -300
    assert (
        mock_report.transaction.update_user
        == mock_user_profile_director.keycloak_username
    )
    mock_repo.update_compliance_report.assert_called_once_with(mock_report)


@pytest.mark.anyio
async def test_handle_assessed_status_government_adjustment_no_transaction(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
    mock_summary_repo: AsyncMock,
    mock_summary_service: AsyncMock,
    mock_org_service: AsyncMock,
):
    """
    Test that a transaction is created when assessing a government adjustment report
    that doesn't already have a transaction.
    This verifies the fix for the bug where government adjustment reports weren't
    creating transactions when assessed.
    """
    # Arrange
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 123
    mock_report.compliance_report_group_uuid = "test-uuid"
    mock_report.organization_id = 456
    mock_report.version = 1
    mock_report.transaction = None  # No existing transaction - the key bug case
    # Set is_non_assessment to False to enter transaction logic
    mock_report.is_non_assessment = False
    mock_report.compliance_period = MagicMock(description="2024")

    # Set up supplemental initiator to indicate it's a government adjustment
    mock_report.supplemental_initiator = (
        SupplementalInitiatorType.GOVERNMENT_REASSESSMENT
    )

    # Mock the summary that should already be locked from "Recommended by Analyst" step
    mock_summary = MagicMock()
    mock_summary.line_20_surplus_deficit_units = 500  # Credit change amount
    mock_summary.is_locked = True
    mock_report.summary = mock_summary

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    # Mock the transaction that will be created directly via trx_service.repo
    mock_transaction = MagicMock()
    compliance_report_update_service.trx_service.repo.create_transaction = AsyncMock(
        return_value=mock_transaction
    )

    # Patch roles check to ensure it passes
    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        # Act
        await compliance_report_update_service.handle_assessed_status(
            mock_report, mock_user_profile_director
        )

    # Assert
    # Verify we called necessary preliminary checks
    mock_repo.get_draft_report_by_group_uuid.assert_called_once_with(
        mock_report.compliance_report_group_uuid
    )

    # Verify transaction was created directly as Adjustment (positive credit, no capping)
    compliance_report_update_service.trx_service.repo.create_transaction.assert_called_once_with(
        TransactionActionEnum.Adjustment,
        500,
        mock_report.organization_id,
    )

    # Verify the report's transaction was set
    assert mock_report.transaction == mock_transaction

    # Verify the report was updated
    mock_repo.update_compliance_report.assert_called_once_with(mock_report)


@pytest.mark.anyio
async def test_handle_assessed_status_superseded(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
    mock_compliance_report_assessed: MagicMock,
    mock_compliance_report_draft: MagicMock,  # Newer draft
):
    """Test handle_assessed_status raises 409 if superseded."""
    # Arrange
    mock_compliance_report_draft.version = (
        mock_compliance_report_assessed.version + 1
    )  # Ensure draft is newer
    mock_repo.get_draft_report_by_group_uuid = AsyncMock(
        return_value=mock_compliance_report_draft
    )

    # Act & Assert
    with pytest.raises(HTTPException) as excinfo:
        await compliance_report_update_service.handle_assessed_status(
            mock_compliance_report_assessed, mock_user_profile_director
        )
    assert excinfo.value.status_code == 409
    assert "superseded by a draft" in excinfo.value.detail.lower()
    mock_repo.get_draft_report_by_group_uuid.assert_called_once()


@pytest.mark.anyio
async def test_calculate_and_lock_summary_can_sign_false_no_skip(
    compliance_report_update_service,
    mock_summary_repo,
    mock_summary_service,
):
    """Test that _calculate_and_lock_summary raises exception when can_sign=False and skip_can_sign_check=False"""
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.summary = None
    mock_user = MagicMock(spec=UserProfile)

    # Mock existing summary
    existing_summary = None
    mock_summary_repo.get_summary_by_report_id.return_value = existing_summary

    # Mock calculated summary with can_sign=False
    calculated_summary = ComplianceReportSummarySchema(
        summary_id=100,
        compliance_report_id=report_id,
        renewable_fuel_target_summary=[],
        low_carbon_fuel_target_summary=[],
        non_compliance_penalty_summary=[],
        can_sign=False,  # This should trigger the exception
    )
    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=calculated_summary
    )

    # Test - should raise ServiceException
    with pytest.raises(ServiceException) as exc_info:
        await compliance_report_update_service._calculate_and_lock_summary(
            mock_report, mock_user, skip_can_sign_check=False
        )

    assert "ComplianceReportSummary is not able to be signed" in str(exc_info.value)


@pytest.mark.anyio
async def test_calculate_and_lock_summary_can_sign_false_with_skip(
    compliance_report_update_service,
    mock_summary_repo,
    mock_summary_service,
):
    """Test that _calculate_and_lock_summary succeeds when can_sign=False and skip_can_sign_check=True"""
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.summary = None
    mock_user = MagicMock(spec=UserProfile)

    # Mock existing summary
    existing_summary = None
    mock_summary_repo.get_summary_by_report_id.return_value = existing_summary

    # Mock calculated summary with can_sign=False
    calculated_summary = ComplianceReportSummarySchema(
        summary_id=100,
        compliance_report_id=report_id,
        renewable_fuel_target_summary=[],
        low_carbon_fuel_target_summary=[],
        non_compliance_penalty_summary=[],
        can_sign=False,  # This should NOT trigger the exception due to skip flag
    )
    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=calculated_summary
    )

    # Mock the repository save operation
    mock_saved_summary = MagicMock(spec=ComplianceReportSummary)
    mock_summary_repo.add_compliance_report_summary = AsyncMock(
        return_value=mock_saved_summary
    )

    # Test - should NOT raise ServiceException
    result = await compliance_report_update_service._calculate_and_lock_summary(
        mock_report, mock_user, skip_can_sign_check=True
    )

    # Verify the summary was processed despite can_sign=False
    assert result == mock_saved_summary
    mock_summary_repo.add_compliance_report_summary.assert_called_once()
    # Verify the summary was locked
    saved_summary_call = mock_summary_repo.add_compliance_report_summary.call_args[0][0]
    assert saved_summary_call.is_locked == True


@pytest.mark.anyio
async def test_calculate_and_lock_summary_can_sign_true_no_skip(
    compliance_report_update_service,
    mock_summary_repo,
    mock_summary_service,
):
    """Test that _calculate_and_lock_summary succeeds when can_sign=True regardless of skip flag"""
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.summary = None
    mock_user = MagicMock(spec=UserProfile)

    # Mock existing summary
    existing_summary = None
    mock_summary_repo.get_summary_by_report_id.return_value = existing_summary

    # Mock calculated summary with can_sign=True
    calculated_summary = ComplianceReportSummarySchema(
        summary_id=100,
        compliance_report_id=report_id,
        renewable_fuel_target_summary=[],
        low_carbon_fuel_target_summary=[],
        non_compliance_penalty_summary=[],
        can_sign=True,  # This should always allow processing
    )
    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=calculated_summary
    )

    # Mock the repository save operation
    mock_saved_summary = MagicMock(spec=ComplianceReportSummary)
    mock_summary_repo.add_compliance_report_summary = AsyncMock(
        return_value=mock_saved_summary
    )

    # Test - should succeed
    result = await compliance_report_update_service._calculate_and_lock_summary(
        mock_report, mock_user, skip_can_sign_check=False
    )

    # Verify the summary was processed
    assert result == mock_saved_summary
    mock_summary_repo.add_compliance_report_summary.assert_called_once()


@pytest.mark.anyio
async def test_handle_assessed_status_calls_calculate_with_skip_check(
    compliance_report_update_service,
    mock_repo,
    mock_user_profile_director,
):
    """Test that handle_assessed_status expects a locked summary from the Recommended by Analyst step"""
    # Arrange
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_group_uuid = "test-group-uuid"
    mock_report.version = 1
    mock_report.transaction = MagicMock()
    mock_report.is_non_assessment = False
    mock_report.compliance_period = MagicMock(description="2024")
    mock_report.transaction.compliance_units = 150

    # Mock the summary that should already be locked
    mock_summary = MagicMock(spec=ComplianceReportSummary)
    mock_summary.line_20_surplus_deficit_units = 150
    mock_summary.is_locked = True
    mock_report.summary = mock_summary

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    # Patch roles check
    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        # Act
        await compliance_report_update_service.handle_assessed_status(
            mock_report, mock_user_profile_director
        )

    # Assert that the transaction was updated with the summary values
    assert (
        mock_report.transaction.transaction_action == TransactionActionEnum.Adjustment
    )
    assert (
        mock_report.transaction.update_user
        == mock_user_profile_director.keycloak_username
    )
    assert mock_report.transaction.compliance_units == 150


@pytest.mark.anyio
async def test_handle_recommended_by_analyst_government_reassessment_calls_with_skip_check(
    compliance_report_update_service,
    mock_repo,
    mock_user_profile_analyst,
    mock_summary_service,
):
    """Test that handle_recommended_by_analyst_status calls _calculate_and_lock_summary with skip_can_sign_check=True for government reassessment"""
    # Arrange
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_group_uuid = "test-group-uuid"
    mock_report.compliance_report_id = 123
    mock_report.organization_id = 77
    mock_report.version = 1
    mock_report.supplemental_initiator = (
        SupplementalInitiatorType.GOVERNMENT_REASSESSMENT
    )
    mock_report.compliance_period = MagicMock(description="2024")
    # Start with no summary, will be assigned during execution
    mock_report.summary = None

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    # Mock the charging equipment service
    mock_charging_equipment_service = AsyncMock()
    mock_charging_equipment_service.auto_validate_equipment_for_report = AsyncMock(
        return_value=0
    )
    compliance_report_update_service._charging_equipment_service = (
        mock_charging_equipment_service
    )

    # Mock the _calculate_and_lock_summary method (should be called)
    mock_summary = MagicMock()
    mock_summary.line_20_surplus_deficit_units = 200
    compliance_report_update_service._calculate_and_lock_summary = AsyncMock(
        return_value=mock_summary
    )

    # Patch roles check
    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        # Act
        await compliance_report_update_service.handle_recommended_by_analyst_status(
            mock_report, mock_user_profile_analyst
        )

    # With new logic, _calculate_and_lock_summary IS called for recommended by analyst
    # This is where the summary gets locked for assessment
    compliance_report_update_service._calculate_and_lock_summary.assert_called_once_with(
        mock_report, mock_user_profile_analyst, skip_can_sign_check=True
    )
    # Verify FSE auto-validation was called
    mock_charging_equipment_service.auto_validate_equipment_for_report.assert_called_once_with(
        123, mock_report.organization_id
    )


@pytest.mark.anyio
async def test_handle_recommended_by_analyst_auto_validates_fse(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_analyst: MagicMock,
):
    """Test that handle_recommended_by_analyst_status auto-validates submitted FSE records"""
    # Arrange
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_group_uuid = "test-group-uuid"
    mock_report.compliance_report_id = 456
    mock_report.organization_id = 91
    mock_report.version = 0
    mock_report.compliance_period = MagicMock(description="2024")
    mock_report.summary = None

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    # Mock the charging equipment service to return 3 updated records
    mock_charging_equipment_service = AsyncMock()
    mock_charging_equipment_service.auto_validate_equipment_for_report = AsyncMock(
        return_value=3
    )
    compliance_report_update_service._charging_equipment_service = (
        mock_charging_equipment_service
    )

    # Mock the _calculate_and_lock_summary method
    mock_summary = MagicMock()
    compliance_report_update_service._calculate_and_lock_summary = AsyncMock(
        return_value=mock_summary
    )

    # Patch roles check
    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        # Act
        await compliance_report_update_service.handle_recommended_by_analyst_status(
            mock_report, mock_user_profile_analyst
        )

    # Assert FSE auto-validation was called with correct report ID
    mock_charging_equipment_service.auto_validate_equipment_for_report.assert_called_once_with(
        456, mock_report.organization_id
    )


@pytest.mark.anyio
async def test_handle_recommended_by_analyst_non_government_reassessment_no_calculate_call(
    compliance_report_update_service,
    mock_repo,
    mock_user_profile_analyst,
):
    """Test that handle_recommended_by_analyst_status DOES call _calculate_and_lock_summary for all reports"""
    # Arrange
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_group_uuid = "test-group-uuid"
    mock_report.compliance_report_id = 789
    mock_report.organization_id = 65
    mock_report.version = 1
    mock_report.supplemental_initiator = (
        SupplementalInitiatorType.SUPPLIER_SUPPLEMENTAL
    )  # Not government
    mock_report.compliance_period = MagicMock(description="2024")

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    # Mock the charging equipment service
    mock_charging_equipment_service = AsyncMock()
    mock_charging_equipment_service.auto_validate_equipment_for_report = AsyncMock(
        return_value=0
    )
    compliance_report_update_service._charging_equipment_service = (
        mock_charging_equipment_service
    )

    # Mock the _calculate_and_lock_summary method
    mock_summary = MagicMock()
    compliance_report_update_service._calculate_and_lock_summary = AsyncMock(
        return_value=mock_summary
    )

    # Patch roles check
    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        # Act
        await compliance_report_update_service.handle_recommended_by_analyst_status(
            mock_report, mock_user_profile_analyst
        )

    # Assert that _calculate_and_lock_summary WAS called
    compliance_report_update_service._calculate_and_lock_summary.assert_called_once_with(
        mock_report, mock_user_profile_analyst, skip_can_sign_check=True
    )
    # Assert that FSE auto-validation was called
    mock_charging_equipment_service.auto_validate_equipment_for_report.assert_called_once_with(
        789, mock_report.organization_id
    )


@pytest.mark.anyio
async def test_handle_submitted_status_does_not_skip_can_sign_check(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_user_has_roles,
    mock_org_service,
    mock_summary_service,
):
    """Test that handle_submitted_status calls _calculate_and_lock_summary WITHOUT skip_can_sign_check (default behavior)"""
    # Mock data
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.summary = MagicMock(spec=ComplianceReportSummary)
    mock_report.summary.line_20_surplus_deficit_units = 100
    mock_report.transaction = None

    # Mock user roles (user has required roles)
    mock_user_has_roles.return_value = True
    compliance_report_update_service.request = MagicMock()
    compliance_report_update_service.request.user = MagicMock()

    # Mock existing summary
    existing_summary = None
    mock_summary_repo.get_summary_by_report_id.return_value = existing_summary

    # Mock calculated summary with can_sign=True (so it doesn't fail)
    calculated_summary = ComplianceReportSummarySchema(
        summary_id=100,
        compliance_report_id=report_id,
        renewable_fuel_target_summary=[],
        low_carbon_fuel_target_summary=[],
        non_compliance_penalty_summary=[],
        can_sign=True,  # Must be True to pass the check
    )
    mock_summary_service.calculate_compliance_report_summary = AsyncMock(
        return_value=calculated_summary
    )

    # Mock the _calculate_and_lock_summary method to verify call parameters
    compliance_report_update_service._calculate_and_lock_summary = AsyncMock(
        return_value=mock_report.summary
    )

    # Mock the _create_or_update_reserve_transaction method
    compliance_report_update_service._create_or_update_reserve_transaction = AsyncMock()

    # Call the method
    await compliance_report_update_service.handle_submitted_status(
        mock_report, UserProfile()
    )

    # With new logic, _calculate_and_lock_summary is NOT called for submitted status
    # The summary is calculated but not locked
    compliance_report_update_service._calculate_and_lock_summary.assert_not_called()
    # Instead, verify that calculate_compliance_report_summary was called
    mock_summary_service.calculate_compliance_report_summary.assert_called()


# RETURN STATUS TESTS FOR GOVERNMENT ADJUSTMENT FIX


@pytest.mark.anyio
async def test_handle_return_status_government_adjustment_to_analyst():
    """Test that government adjustments returned to analyst go to 'Analyst adjustment' status."""
    # Create service instance
    service = ComplianceReportUpdateService()

    # Create mock report data for return to analyst
    report_data = ComplianceReportUpdateSchema(status=ReturnStatus.ANALYST.value)

    # Create mock government adjustment report
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.supplemental_initiator = (
        SupplementalInitiatorType.GOVERNMENT_REASSESSMENT
    )

    # Call the method
    result_status, status_has_changed = await service._handle_return_status(
        report_data, mock_report
    )

    # Assert that government adjustment returns to "Analyst adjustment" status
    assert result_status == ComplianceReportStatusEnum.Analyst_adjustment.value
    assert status_has_changed is False


@pytest.mark.anyio
async def test_handle_return_status_regular_report_to_analyst():
    """Test that regular reports returned to analyst go to 'Submitted' status (existing behavior)."""
    # Create service instance
    service = ComplianceReportUpdateService()

    # Create mock report data for return to analyst
    report_data = ComplianceReportUpdateSchema(status=ReturnStatus.ANALYST.value)

    # Create mock regular report (not government adjustment)
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.supplemental_initiator = SupplementalInitiatorType.SUPPLIER_SUPPLEMENTAL

    # Call the method
    result_status, status_has_changed = await service._handle_return_status(
        report_data, mock_report
    )

    # Assert that regular report returns to "Submitted" status (default behavior)
    assert result_status == ComplianceReportStatusEnum.Submitted.value
    assert status_has_changed is False


@pytest.mark.anyio
async def test_handle_return_status_government_adjustment_to_manager():
    """Test that government adjustments returned to manager use default mapping."""
    # Create service instance
    service = ComplianceReportUpdateService()

    # Create mock report data for return to manager
    report_data = ComplianceReportUpdateSchema(status=ReturnStatus.MANAGER.value)

    # Create mock government adjustment report
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.supplemental_initiator = (
        SupplementalInitiatorType.GOVERNMENT_REASSESSMENT
    )

    # Call the method
    result_status, status_has_changed = await service._handle_return_status(
        report_data, mock_report
    )

    # Assert that return to manager uses default mapping (Recommended by analyst)
    assert result_status == ComplianceReportStatusEnum.Recommended_by_analyst.value
    assert status_has_changed is False


@pytest.mark.anyio
async def test_handle_return_status_no_supplemental_initiator():
    """Test that reports with no supplemental_initiator use default mapping."""
    # Create service instance
    service = ComplianceReportUpdateService()

    # Create mock report data for return to analyst
    report_data = ComplianceReportUpdateSchema(status=ReturnStatus.ANALYST.value)

    # Create mock report with no supplemental initiator
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.supplemental_initiator = None

    # Call the method
    result_status, status_has_changed = await service._handle_return_status(
        report_data, mock_report
    )

    # Assert that report with no supplemental initiator uses default mapping
    assert result_status == ComplianceReportStatusEnum.Submitted.value
    assert status_has_changed is False


# =============================================================================
# DIRECTOR DELEGATED AUTHORITY TESTS
# =============================================================================


@pytest.mark.anyio
async def test_director_can_recommend_by_analyst(
    compliance_report_update_service, mock_repo, mock_user_has_roles
):
    """Test that Director can recommend a report (Analyst action)."""
    # Mock data
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 1
    mock_report.compliance_report_group_uuid = "test-uuid"
    mock_report.version = 0

    director_user = MagicMock(spec=UserProfile)
    director_user.user_profile_id = 1

    # Mock Director having both GOVERNMENT and DIRECTOR roles
    def user_has_roles_side_effect(user, roles_list):
        if RoleEnum.GOVERNMENT in roles_list and RoleEnum.DIRECTOR in roles_list:
            return True
        if RoleEnum.GOVERNMENT in roles_list and RoleEnum.ANALYST in roles_list:
            return False
        return False

    mock_user_has_roles.side_effect = user_has_roles_side_effect

    # Mock dependencies
    compliance_report_update_service._charging_equipment_service.auto_validate_equipment_for_report = (
        AsyncMock()
    )
    compliance_report_update_service._calculate_and_lock_summary = AsyncMock()
    mock_repo.update_compliance_report = AsyncMock()
    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    # Should not raise an exception
    await compliance_report_update_service.handle_recommended_by_analyst_status(
        mock_report, director_user
    )

    # Verify the report was updated
    mock_repo.update_compliance_report.assert_called_once()


@pytest.mark.anyio
async def test_director_can_access_analyst_adjustment_status(
    compliance_report_update_service, mock_user_has_roles
):
    """Test that Director can access reports in Analyst adjustment status."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.current_status = MagicMock(spec=ComplianceReportStatus)
    mock_report.current_status.status = ComplianceReportStatusEnum.Analyst_adjustment

    director_user = MagicMock(spec=UserProfile)

    # Mock Director having both GOVERNMENT and DIRECTOR roles
    def user_has_roles_side_effect(user, roles_list):
        if RoleEnum.GOVERNMENT in roles_list and RoleEnum.DIRECTOR in roles_list:
            return True
        return False

    mock_user_has_roles.side_effect = user_has_roles_side_effect

    # Should not raise an exception
    await compliance_report_update_service.handle_analyst_adjustment_status(
        mock_report, director_user
    )


@pytest.mark.anyio
async def test_director_can_recommend_by_manager(
    compliance_report_update_service, mock_repo, mock_user_has_roles
):
    """Test that Director can recommend to Director (Manager action)."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 1
    mock_report.compliance_report_group_uuid = "test-uuid"
    mock_report.current_status = MagicMock(spec=ComplianceReportStatus)
    mock_report.current_status.status = (
        ComplianceReportStatusEnum.Recommended_by_analyst
    )

    director_user = MagicMock(spec=UserProfile)

    # Mock Director having both GOVERNMENT and DIRECTOR roles
    def user_has_roles_side_effect(user, roles_list):
        if RoleEnum.GOVERNMENT in roles_list and RoleEnum.DIRECTOR in roles_list:
            return True
        if (
            RoleEnum.GOVERNMENT in roles_list
            and RoleEnum.COMPLIANCE_MANAGER in roles_list
        ):
            return False
        return False

    mock_user_has_roles.side_effect = user_has_roles_side_effect

    mock_repo.update_compliance_report = AsyncMock()
    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    # Should not raise an exception
    await compliance_report_update_service.handle_recommended_by_manager_status(
        mock_report, director_user
    )

    # Verify the report was updated
    mock_repo.update_compliance_report.assert_called_once()


@pytest.mark.anyio
async def test_director_can_issue_assessment(
    compliance_report_update_service, mock_repo, mock_user_has_roles
):
    """Test that Director can issue assessment (Director native action)."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 1
    mock_report.compliance_report_group_uuid = "test-uuid"
    mock_report.current_status = MagicMock(spec=ComplianceReportStatus)
    mock_report.current_status.status = (
        ComplianceReportStatusEnum.Recommended_by_manager
    )
    mock_report.is_non_assessment = False
    mock_report.summary = MagicMock()
    mock_report.summary.line_20_surplus_deficit_units = 100

    director_user = MagicMock(spec=UserProfile)

    # Mock Director having both GOVERNMENT and DIRECTOR roles
    def user_has_roles_side_effect(user, roles_list):
        if RoleEnum.GOVERNMENT in roles_list and RoleEnum.DIRECTOR in roles_list:
            return True
        return False

    mock_user_has_roles.side_effect = user_has_roles_side_effect

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)
    compliance_report_update_service._create_or_update_assessed_transaction = (
        AsyncMock()
    )
    compliance_report_update_service._perform_notification_call = AsyncMock()

    # Should not raise an exception
    await compliance_report_update_service.handle_assessed_status(
        mock_report, director_user
    )


# ==================== EXEMPTED STATUS TESTS ====================


@pytest.mark.anyio
async def test_handle_exempted_status_not_superseded(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
):
    """Test handle_exempted_status succeeds for a director with no superseding draft."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 200
    mock_report.compliance_report_group_uuid = "exempt-group-uuid"
    mock_report.version = 1
    mock_report.transaction_id = None
    mock_report.is_renewable_fuel_exempted = True
    mock_report.is_low_carbon_fuel_exempted = False

    # Mock summary
    mock_summary = MagicMock()
    mock_report.summary = mock_summary

    # Mock organization
    mock_report.organization = MagicMock()
    mock_report.organization.name = "Test Corp"

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        await compliance_report_update_service.handle_exempted_status(
            mock_report, mock_user_profile_director
        )

    mock_repo.get_draft_report_by_group_uuid.assert_called_once_with(
        mock_report.compliance_report_group_uuid
    )
    mock_repo.update_compliance_report.assert_called_once_with(mock_report)


@pytest.mark.anyio
async def test_handle_exempted_status_superseded(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
):
    """Test handle_exempted_status raises 409 if a newer draft supersedes this report."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 200
    mock_report.compliance_report_group_uuid = "exempt-group-uuid"
    mock_report.version = 1

    newer_draft = MagicMock(spec=ComplianceReport)
    newer_draft.version = 2
    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=newer_draft)

    with pytest.raises(HTTPException) as exc_info:
        await compliance_report_update_service.handle_exempted_status(
            mock_report, mock_user_profile_director
        )

    assert exc_info.value.status_code == 409
    assert "superseded" in exc_info.value.detail.lower()


@pytest.mark.anyio
async def test_handle_exempted_status_forbidden_for_non_director(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_analyst: MagicMock,
):
    """Test handle_exempted_status raises 403 for non-director users."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 200
    mock_report.compliance_report_group_uuid = "exempt-group-uuid"
    mock_report.version = 1

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=False,
    ):
        with pytest.raises(HTTPException) as exc_info:
            await compliance_report_update_service.handle_exempted_status(
                mock_report, mock_user_profile_analyst
            )

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Forbidden."


@pytest.mark.anyio
async def test_handle_exempted_status_deletes_existing_transaction(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
):
    """Test that handle_exempted_status deletes any existing transaction."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 200
    mock_report.compliance_report_group_uuid = "exempt-group-uuid"
    mock_report.version = 1
    mock_report.transaction_id = 999  # Existing transaction
    mock_report.is_renewable_fuel_exempted = True
    mock_report.is_low_carbon_fuel_exempted = False
    mock_report.summary = MagicMock()
    mock_report.organization = MagicMock()
    mock_report.organization.name = "Test Corp"

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        await compliance_report_update_service.handle_exempted_status(
            mock_report, mock_user_profile_director
        )

    # Verify the transaction was deleted
    compliance_report_update_service.trx_service.repo.delete_reserved_transaction.assert_called_once_with(
        999, 200
    )
    # Verify the transaction_id was cleared
    assert mock_report.transaction_id is None


@pytest.mark.anyio
async def test_handle_exempted_status_blanks_summary_lines_both_exemptions(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
):
    """Test that handle_exempted_status zeros out all lines when both exemptions set."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 200
    mock_report.compliance_report_group_uuid = "exempt-group-uuid"
    mock_report.version = 1
    mock_report.transaction_id = None
    mock_report.is_renewable_fuel_exempted = True
    mock_report.is_low_carbon_fuel_exempted = True
    mock_report.organization = MagicMock()
    mock_report.organization.name = "Test Corp"

    # Create a real-ish summary with non-zero values
    mock_summary = MagicMock()
    mock_summary.line_4_eligible_renewable_fuel_required_gasoline = 100
    mock_summary.line_4_eligible_renewable_fuel_required_diesel = 200
    mock_summary.line_4_eligible_renewable_fuel_required_jet_fuel = 300
    mock_summary.line_11_non_compliance_penalty_gasoline = 1000
    mock_summary.line_11_non_compliance_penalty_diesel = 2000
    mock_summary.line_11_non_compliance_penalty_jet_fuel = 3000
    mock_summary.line_17_non_banked_units_used = 5000
    mock_summary.line_18_units_to_be_banked = 500
    mock_summary.line_20_surplus_deficit_units = 600
    mock_summary.line_21_surplus_deficit_ratio = 0.5
    mock_summary.line_21_non_compliance_penalty_payable = 700
    mock_summary.line_22_compliance_units_issued = 5600
    mock_report.summary = mock_summary

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        await compliance_report_update_service.handle_exempted_status(
            mock_report, mock_user_profile_director
        )

    # Verify renewable fuel lines are zeroed (lines 4, 11)
    assert mock_summary.line_4_eligible_renewable_fuel_required_gasoline == 0
    assert mock_summary.line_4_eligible_renewable_fuel_required_diesel == 0
    assert mock_summary.line_4_eligible_renewable_fuel_required_jet_fuel == 0
    assert mock_summary.line_11_non_compliance_penalty_gasoline == 0
    assert mock_summary.line_11_non_compliance_penalty_diesel == 0
    assert mock_summary.line_11_non_compliance_penalty_jet_fuel == 0
    # Verify low carbon fuel lines are zeroed (lines 18, 20, 21)
    assert mock_summary.line_18_units_to_be_banked == 0
    assert mock_summary.line_20_surplus_deficit_units == 0
    assert mock_summary.line_21_surplus_deficit_ratio == 0
    assert mock_summary.line_21_non_compliance_penalty_payable == 0
    # Verify line 22 is recalculated to line 17 (since line 20 is now 0)
    assert mock_summary.line_22_compliance_units_issued == 5000


@pytest.mark.anyio
async def test_handle_exempted_status_blanks_only_renewable_lines(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
):
    """Test that only renewable lines (4, 11) are blanked when only renewable is exempted."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 200
    mock_report.compliance_report_group_uuid = "exempt-group-uuid"
    mock_report.version = 1
    mock_report.transaction_id = None
    mock_report.is_renewable_fuel_exempted = True
    mock_report.is_low_carbon_fuel_exempted = False
    mock_report.organization = MagicMock()
    mock_report.organization.name = "Test Corp"

    mock_summary = MagicMock()
    mock_summary.line_4_eligible_renewable_fuel_required_gasoline = 100
    mock_summary.line_4_eligible_renewable_fuel_required_diesel = 200
    mock_summary.line_4_eligible_renewable_fuel_required_jet_fuel = 300
    mock_summary.line_11_non_compliance_penalty_gasoline = 1000
    mock_summary.line_11_non_compliance_penalty_diesel = 2000
    mock_summary.line_11_non_compliance_penalty_jet_fuel = 3000
    mock_summary.line_18_units_to_be_banked = 500
    mock_summary.line_20_surplus_deficit_units = 600
    mock_summary.line_21_surplus_deficit_ratio = 0.5
    mock_summary.line_21_non_compliance_penalty_payable = 700
    mock_summary.line_22_compliance_units_issued = 5600
    mock_report.summary = mock_summary

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        await compliance_report_update_service.handle_exempted_status(
            mock_report, mock_user_profile_director
        )

    # Renewable lines should be zeroed
    assert mock_summary.line_4_eligible_renewable_fuel_required_gasoline == 0
    assert mock_summary.line_4_eligible_renewable_fuel_required_diesel == 0
    assert mock_summary.line_4_eligible_renewable_fuel_required_jet_fuel == 0
    assert mock_summary.line_11_non_compliance_penalty_gasoline == 0
    assert mock_summary.line_11_non_compliance_penalty_diesel == 0
    assert mock_summary.line_11_non_compliance_penalty_jet_fuel == 0
    # Low carbon lines should NOT be zeroed
    assert mock_summary.line_18_units_to_be_banked == 500
    assert mock_summary.line_20_surplus_deficit_units == 600
    assert mock_summary.line_21_surplus_deficit_ratio == 0.5
    assert mock_summary.line_21_non_compliance_penalty_payable == 700
    assert mock_summary.line_22_compliance_units_issued == 5600


@pytest.mark.anyio
async def test_handle_exempted_status_blanks_only_low_carbon_lines(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
):
    """Test that only low carbon lines (18, 20, 21, 22) are blanked when only low carbon is exempted."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 200
    mock_report.compliance_report_group_uuid = "exempt-group-uuid"
    mock_report.version = 1
    mock_report.transaction_id = None
    mock_report.is_renewable_fuel_exempted = False
    mock_report.is_low_carbon_fuel_exempted = True
    mock_report.organization = MagicMock()
    mock_report.organization.name = "Test Corp"

    mock_summary = MagicMock()
    mock_summary.line_4_eligible_renewable_fuel_required_gasoline = 100
    mock_summary.line_4_eligible_renewable_fuel_required_diesel = 200
    mock_summary.line_4_eligible_renewable_fuel_required_jet_fuel = 300
    mock_summary.line_11_non_compliance_penalty_gasoline = 1000
    mock_summary.line_11_non_compliance_penalty_diesel = 2000
    mock_summary.line_11_non_compliance_penalty_jet_fuel = 3000
    mock_summary.line_17_non_banked_units_used = 5000
    mock_summary.line_18_units_to_be_banked = 500
    mock_summary.line_20_surplus_deficit_units = 600
    mock_summary.line_21_surplus_deficit_ratio = 0.5
    mock_summary.line_21_non_compliance_penalty_payable = 700
    mock_summary.line_22_compliance_units_issued = 5600
    mock_report.summary = mock_summary

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        await compliance_report_update_service.handle_exempted_status(
            mock_report, mock_user_profile_director
        )

    # Renewable lines should NOT be zeroed
    assert mock_summary.line_4_eligible_renewable_fuel_required_gasoline == 100
    assert mock_summary.line_4_eligible_renewable_fuel_required_diesel == 200
    assert mock_summary.line_4_eligible_renewable_fuel_required_jet_fuel == 300
    assert mock_summary.line_11_non_compliance_penalty_gasoline == 1000
    assert mock_summary.line_11_non_compliance_penalty_diesel == 2000
    assert mock_summary.line_11_non_compliance_penalty_jet_fuel == 3000
    # Low carbon lines should be zeroed
    assert mock_summary.line_18_units_to_be_banked == 0
    assert mock_summary.line_20_surplus_deficit_units == 0
    assert mock_summary.line_21_surplus_deficit_ratio == 0
    assert mock_summary.line_21_non_compliance_penalty_payable == 0
    # Line 22 should be recalculated to line 17 value
    assert mock_summary.line_22_compliance_units_issued == 5000


@pytest.mark.anyio
async def test_handle_exempted_status_generates_renewable_fuel_exemption_text(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
):
    """Test assessment statement text when only renewable fuel exemption is set."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 200
    mock_report.compliance_report_group_uuid = "exempt-group-uuid"
    mock_report.version = 1
    mock_report.transaction_id = None
    mock_report.is_renewable_fuel_exempted = True
    mock_report.is_low_carbon_fuel_exempted = False
    mock_report.summary = MagicMock()
    mock_report.organization = MagicMock()
    mock_report.organization.name = "Acme Fuels Ltd"

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        await compliance_report_update_service.handle_exempted_status(
            mock_report, mock_user_profile_director
        )

    stmt = mock_report.assessment_statement
    assert "Acme Fuels Ltd" in stmt
    assert "renewable fuel requirement" in stmt
    assert "low carbon fuel requirement" not in stmt


@pytest.mark.anyio
async def test_handle_exempted_status_generates_low_carbon_fuel_exemption_text(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
):
    """Test assessment statement text when only low carbon fuel exemption is set."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 200
    mock_report.compliance_report_group_uuid = "exempt-group-uuid"
    mock_report.version = 1
    mock_report.transaction_id = None
    mock_report.is_renewable_fuel_exempted = False
    mock_report.is_low_carbon_fuel_exempted = True
    mock_summary = MagicMock()
    mock_summary.line_17_non_banked_units_used = 5000
    mock_report.summary = mock_summary
    mock_report.organization = MagicMock()
    mock_report.organization.name = "GreenEnergy Inc"

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        await compliance_report_update_service.handle_exempted_status(
            mock_report, mock_user_profile_director
        )

    stmt = mock_report.assessment_statement
    assert "GreenEnergy Inc" in stmt
    assert "low carbon fuel requirement" in stmt
    assert "renewable fuel requirement" not in stmt


@pytest.mark.anyio
async def test_handle_exempted_status_generates_both_exemption_texts(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_user_profile_director: MagicMock,
):
    """Test assessment statement text when both exemption flags are set."""
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = 200
    mock_report.compliance_report_group_uuid = "exempt-group-uuid"
    mock_report.version = 1
    mock_report.transaction_id = None
    mock_report.is_renewable_fuel_exempted = True
    mock_report.is_low_carbon_fuel_exempted = True
    mock_summary = MagicMock()
    mock_summary.line_17_non_banked_units_used = 5000
    mock_report.summary = mock_summary
    mock_report.organization = MagicMock()
    mock_report.organization.name = "DualExempt Corp"

    mock_repo.get_draft_report_by_group_uuid = AsyncMock(return_value=None)

    with patch(
        "lcfs.web.api.compliance_report.update_service.user_has_roles",
        return_value=True,
    ):
        await compliance_report_update_service.handle_exempted_status(
            mock_report, mock_user_profile_director
        )

    stmt = mock_report.assessment_statement
    assert "DualExempt Corp" in stmt
    assert "renewable fuel requirement" in stmt
    assert "low carbon fuel requirement" in stmt


@pytest.mark.anyio
async def test_update_compliance_report_auto_transitions_to_exempted(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_notification_service,
):
    """Test that update_compliance_report auto-transitions from Assessed to Exempted
    when exemption flags are set on the report."""
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.organization_id = 456
    mock_report.current_status = MagicMock(spec=ComplianceReportStatus)
    mock_report.current_status.status = (
        ComplianceReportStatusEnum.Recommended_by_manager
    )
    mock_report.compliance_period = MagicMock()
    mock_report.compliance_period.description = "2024"
    mock_report.transaction_id = None
    # Exemption flags are already set (analyst set them earlier)
    mock_report.is_renewable_fuel_exempted = True
    mock_report.is_low_carbon_fuel_exempted = False

    # Assessed status - what the frontend sends
    assessed_status = MagicMock(spec=ComplianceReportStatus)
    assessed_status.status = ComplianceReportStatusEnum.Assessed

    # Exempted status - what the backend auto-transitions to
    exempted_status = MagicMock(spec=ComplianceReportStatus)
    exempted_status.status = ComplianceReportStatusEnum.Exempted

    report_data = ComplianceReportUpdateSchema(status="Assessed")

    mock_repo.get_compliance_report_by_id.return_value = mock_report
    # First call returns Assessed, second call returns Exempted
    mock_repo.get_compliance_report_status_by_desc.side_effect = [
        assessed_status,
        exempted_status,
    ]
    mock_repo.update_compliance_report.return_value = mock_report
    compliance_report_update_service.handle_status_change = AsyncMock()
    compliance_report_update_service._perform_notification_call = AsyncMock()

    await compliance_report_update_service.update_compliance_report(
        report_id, report_data, DIRECTOR
    )

    # Should have fetched Exempted status
    assert mock_repo.get_compliance_report_status_by_desc.call_count == 2
    mock_repo.get_compliance_report_status_by_desc.assert_any_call(
        ComplianceReportStatusEnum.Exempted.value
    )

    # Report's current_status should be the exempted status
    assert mock_report.current_status == exempted_status

    # Status change handler should be called with Exempted status
    compliance_report_update_service.handle_status_change.assert_called_once_with(
        mock_report, ComplianceReportStatusEnum.Exempted, mock.ANY
    )


@pytest.mark.anyio
async def test_update_compliance_report_no_auto_transition_without_exemption_flags(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_notification_service,
):
    """Test that update_compliance_report does NOT auto-transition to Exempted
    when exemption flags are not set."""
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.organization_id = 456
    mock_report.current_status = MagicMock(spec=ComplianceReportStatus)
    mock_report.current_status.status = (
        ComplianceReportStatusEnum.Recommended_by_manager
    )
    mock_report.compliance_period = MagicMock()
    mock_report.compliance_period.description = "2024"
    mock_report.transaction_id = 123
    # No exemption flags
    mock_report.is_renewable_fuel_exempted = False
    mock_report.is_low_carbon_fuel_exempted = False

    assessed_status = MagicMock(spec=ComplianceReportStatus)
    assessed_status.status = ComplianceReportStatusEnum.Assessed

    report_data = ComplianceReportUpdateSchema(status="Assessed")

    mock_repo.get_compliance_report_by_id.return_value = mock_report
    mock_repo.get_compliance_report_status_by_desc.return_value = assessed_status
    mock_repo.update_compliance_report.return_value = mock_report
    compliance_report_update_service.handle_status_change = AsyncMock()
    compliance_report_update_service._perform_notification_call = AsyncMock()

    await compliance_report_update_service.update_compliance_report(
        report_id, report_data, DIRECTOR
    )

    # Should have fetched status only once (Assessed, no Exempted lookup)
    mock_repo.get_compliance_report_status_by_desc.assert_called_once_with("Assessed")

    # Report should remain as Assessed
    assert mock_report.current_status == assessed_status

    # Status change handler should be called with Assessed
    compliance_report_update_service.handle_status_change.assert_called_once_with(
        mock_report, ComplianceReportStatusEnum.Assessed, mock.ANY
    )


@pytest.mark.anyio
async def test_update_compliance_report_persists_exemption_flags(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
    mock_notification_service,
):
    """Test that update_compliance_report persists exemption flag changes on the report."""
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.organization_id = 456
    mock_report.current_status = MagicMock(spec=ComplianceReportStatus)
    mock_report.current_status.status = ComplianceReportStatusEnum.Submitted
    mock_report.compliance_period = MagicMock()
    mock_report.compliance_period.description = "2024"
    mock_report.transaction_id = None
    mock_report.is_renewable_fuel_exempted = False
    mock_report.is_low_carbon_fuel_exempted = False

    submitted_status = MagicMock(spec=ComplianceReportStatus)
    submitted_status.status = ComplianceReportStatusEnum.Submitted

    # Analyst saves exemption checkboxes (no status change, just flag update)
    report_data = ComplianceReportUpdateSchema(
        status="Submitted",
        is_renewable_fuel_exempted=True,
        is_low_carbon_fuel_exempted=True,
    )

    mock_repo.get_compliance_report_by_id.return_value = mock_report
    mock_repo.get_compliance_report_status_by_desc.return_value = submitted_status
    mock_repo.update_compliance_report.return_value = mock_report
    compliance_report_update_service._perform_notification_call = AsyncMock()

    await compliance_report_update_service.update_compliance_report(
        report_id, report_data, ANALYST
    )

    # Verify exemption flags were set on the report
    assert mock_report.is_renewable_fuel_exempted is True
    assert mock_report.is_low_carbon_fuel_exempted is True
    mock_repo.update_compliance_report.assert_called_once_with(mock_report)


@pytest.mark.anyio
async def test_update_compliance_report_non_assessment_does_not_notify(
    compliance_report_update_service: ComplianceReportUpdateService,
    mock_repo: AsyncMock,
):
    """Selecting non-assessment is an internal flag update, not a submission."""
    report_id = 1
    mock_report = MagicMock(spec=ComplianceReport)
    mock_report.compliance_report_id = report_id
    mock_report.organization_id = 456
    mock_report.current_status = MagicMock(spec=ComplianceReportStatus)
    mock_report.current_status.status = ComplianceReportStatusEnum.Submitted
    mock_report.compliance_period = MagicMock()
    mock_report.compliance_period.description = "2024"
    mock_report.transaction_id = None
    mock_report.is_non_assessment = False

    submitted_status = MagicMock(spec=ComplianceReportStatus)
    submitted_status.status = ComplianceReportStatusEnum.Submitted

    report_data = ComplianceReportUpdateSchema(
        status="Submitted",
        is_non_assessment=True,
        supplemental_note="Not subject to assessment",
    )

    mock_repo.get_compliance_report_by_id.return_value = mock_report
    mock_repo.get_compliance_report_status_by_desc.return_value = submitted_status
    mock_repo.update_compliance_report.return_value = mock_report
    compliance_report_update_service._calculate_and_lock_summary = AsyncMock()
    compliance_report_update_service._perform_notification_call = AsyncMock()

    await compliance_report_update_service.update_compliance_report(
        report_id, report_data, ANALYST
    )

    assert mock_report.is_non_assessment is True
    compliance_report_update_service._calculate_and_lock_summary.assert_called_once_with(
        mock_report, mock.ANY, skip_can_sign_check=True
    )
    compliance_report_update_service._perform_notification_call.assert_not_called()


# --- Director assessing a reassessment straight from Analyst adjustment (#5075) ---


def _grant_roles(*granted):
    """user_has_roles stand-in: the user holds exactly `granted`."""
    return lambda user, roles: all(role in granted for role in roles)


def _reassessment_in_analyst_adjustment():
    report = MagicMock(spec=ComplianceReport)
    report.compliance_report_id = 501
    report.compliance_report_group_uuid = "group-501"
    report.organization_id = 77
    report.version = 1
    report.supplemental_initiator = SupplementalInitiatorType.GOVERNMENT_REASSESSMENT
    report.compliance_period = MagicMock(description="2024")
    report.current_status = MagicMock(spec=ComplianceReportStatus)
    report.current_status.status = ComplianceReportStatusEnum.Analyst_adjustment
    report.summary = MagicMock(spec=ComplianceReportSummary)
    report.summary.is_locked = False
    report.summary.line_20_surplus_deficit_units = -300
    report.transaction = None
    report.transaction_id = None
    report.is_non_assessment = False
    report.is_renewable_fuel_exempted = False
    report.is_low_carbon_fuel_exempted = False
    return report


def _wire_reassessment_workflow(
    service, mock_repo, mock_summary_repo, mock_org_service, report
):
    def status_by_desc(desc):
        status = MagicMock(spec=ComplianceReportStatus)
        status.status = ComplianceReportStatusEnum(desc)
        return status

    def save_summary(calculated):
        # The saved row carries whatever lock state the service set.
        saved = MagicMock(spec=ComplianceReportSummary)
        saved.is_locked = calculated.is_locked
        saved.line_20_surplus_deficit_units = -300
        # Credits held at the deadline cover the whole deficit.
        saved.line_17_non_banked_units_used = 1000
        return saved

    mock_repo.get_compliance_report_by_id.return_value = report
    mock_repo.get_compliance_report_status_by_desc.side_effect = status_by_desc
    mock_repo.get_draft_report_by_group_uuid.return_value = None
    mock_repo.lock_compliance_report_row.return_value = None
    mock_repo.update_compliance_report.return_value = report
    mock_summary_repo.get_summary_by_report_id.return_value = None
    mock_summary_repo.save_compliance_report_summary.side_effect = save_summary

    reserve = MagicMock()
    reserve.transaction_action = TransactionActionEnum.Reserved
    reserve.compliance_units = -300
    mock_org_service.adjust_balance.return_value = reserve
    mock_org_service.calculate_available_balance.return_value = 1000

    service._perform_notification_call = AsyncMock()
    return reserve


@pytest.mark.anyio
@pytest.mark.parametrize(
    "steps, history_entries",
    [
        (["Assessed"], 1),
        (["Recommended by analyst", "Recommended by manager", "Assessed"], 3),
    ],
    ids=["director-direct-assess", "three-step-path"],
)
async def test_director_assess_from_analyst_adjustment_matches_three_step_path(
    steps,
    history_entries,
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_org_service,
    mock_trxn_repo,
    mock_user_has_roles,
):
    """A Director assessing a reassessment straight from Analyst adjustment
    must reach the same end state as Recommend as Analyst, Recommend as
    Manager and Assess: summary locked, FSE validated once, Line 20 reserved
    once and finalized as an Adjustment. Only the history differs, because
    the direct path writes a single Assessed entry."""
    mock_user_has_roles.side_effect = _grant_roles(
        RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR
    )
    report = _reassessment_in_analyst_adjustment()
    reserve = _wire_reassessment_workflow(
        compliance_report_update_service,
        mock_repo,
        mock_summary_repo,
        mock_org_service,
        report,
    )

    for status in steps:
        await compliance_report_update_service.update_compliance_report(
            report.compliance_report_id,
            ComplianceReportUpdateSchema(status=status),
            DIRECTOR,
        )

    assert report.current_status.status == ComplianceReportStatusEnum.Assessed
    assert report.summary.is_locked is True
    compliance_report_update_service._charging_equipment_service.auto_validate_equipment_for_report.assert_awaited_once_with(
        report.compliance_report_id, report.organization_id
    )
    mock_org_service.adjust_balance.assert_awaited_once_with(
        transaction_action=TransactionActionEnum.Reserved,
        compliance_units=-300,
        organization_id=report.organization_id,
    )
    assert report.transaction is reserve
    assert reserve.transaction_action == TransactionActionEnum.Adjustment
    assert reserve.compliance_units == -300
    assert mock_repo.add_compliance_report_history.call_count == history_entries
    # #5014: only the reassessment's own reserve changes. No other
    # transaction, such as the prior assessed report's, is released,
    # reinstated or deleted.
    mock_trxn_repo.release_transaction.assert_not_called()
    mock_trxn_repo.reinstate_transaction.assert_not_called()
    mock_trxn_repo.delete_reserved_transaction.assert_not_called()


@pytest.mark.anyio
async def test_direct_assess_from_analyst_adjustment_requires_director(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_org_service,
    mock_user_has_roles,
):
    """Only a Director may assess straight from Analyst adjustment. Anyone
    else is refused before the summary is locked or credits are reserved."""
    mock_user_has_roles.side_effect = _grant_roles(
        RoleEnum.GOVERNMENT, RoleEnum.ANALYST
    )
    report = _reassessment_in_analyst_adjustment()
    _wire_reassessment_workflow(
        compliance_report_update_service,
        mock_repo,
        mock_summary_repo,
        mock_org_service,
        report,
    )

    with pytest.raises(HTTPException) as exc:
        await compliance_report_update_service.update_compliance_report(
            report.compliance_report_id,
            ComplianceReportUpdateSchema(status="Assessed"),
            UserProfile(),
        )

    assert exc.value.status_code == 403
    mock_summary_repo.save_compliance_report_summary.assert_not_awaited()
    mock_org_service.adjust_balance.assert_not_awaited()
    compliance_report_update_service._charging_equipment_service.auto_validate_equipment_for_report.assert_not_awaited()
    mock_repo.add_compliance_report_history.assert_not_called()


@pytest.mark.anyio
async def test_director_exempts_from_analyst_adjustment_runs_analyst_step(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_org_service,
    mock_user_has_roles,
):
    """With exemption flags set, the Director's Assess becomes Exempted. The
    skipped analyst step still runs first, as it does on the three-step
    path, before the exemption is issued."""
    mock_user_has_roles.side_effect = _grant_roles(
        RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR
    )
    report = _reassessment_in_analyst_adjustment()
    report.is_renewable_fuel_exempted = True
    _wire_reassessment_workflow(
        compliance_report_update_service,
        mock_repo,
        mock_summary_repo,
        mock_org_service,
        report,
    )

    await compliance_report_update_service.update_compliance_report(
        report.compliance_report_id,
        ComplianceReportUpdateSchema(status="Assessed"),
        DIRECTOR,
    )

    assert report.current_status.status == ComplianceReportStatusEnum.Exempted
    assert report.summary.is_locked is True
    compliance_report_update_service._charging_equipment_service.auto_validate_equipment_for_report.assert_awaited_once()
    assert "exemption" in report.assessment_statement
    mock_repo.add_compliance_report_history.assert_called_once()


# --- Workflow table: Return to supplier only undoes a reservation ---


def _submitted_report(transaction_id=321):
    report = MagicMock(spec=ComplianceReport)
    report.compliance_report_id = 40
    report.transaction_id = transaction_id
    report.supplemental_initiator = None
    report.current_status = MagicMock(spec=ComplianceReportStatus)
    report.current_status.status = ComplianceReportStatusEnum.Submitted
    report.compliance_period = MagicMock(description="2025")
    return report


def _wire_return(service, mock_repo, report):
    mock_repo.get_compliance_report_by_id.return_value = report
    mock_repo.get_compliance_report_status_by_desc.return_value = MagicMock(
        status=ComplianceReportStatusEnum.Draft
    )
    service._perform_notification_call = AsyncMock()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "source, action, destination, initiator, user",
    [
        (ComplianceReportStatusEnum.Submitted, "Return to supplier", ComplianceReportStatusEnum.Draft, None, ANALYST),
        (ComplianceReportStatusEnum.Recommended_by_analyst, "Return to analyst", ComplianceReportStatusEnum.Submitted, None, DIRECTOR),
        (ComplianceReportStatusEnum.Recommended_by_manager, "Return to manager", ComplianceReportStatusEnum.Recommended_by_analyst, None, DIRECTOR),
        (ComplianceReportStatusEnum.Recommended_by_analyst, "Return to analyst", ComplianceReportStatusEnum.Analyst_adjustment, SupplementalInitiatorType.GOVERNMENT_REASSESSMENT, DIRECTOR),
    ],
)
async def test_return_transition_records_destination_and_marked_history(
    compliance_report_update_service, mock_repo, mock_trxn_repo,
    source, action, destination, initiator, user,
):
    report = _submitted_report(transaction_id=321)
    report.current_status.status = source
    report.supplemental_initiator = initiator
    _wire_return(compliance_report_update_service, mock_repo, report)
    destination_status = MagicMock(spec=ComplianceReportStatus)
    destination_status.status = destination
    mock_repo.get_compliance_report_status_by_desc.return_value = destination_status
    mock_trxn_repo.delete_reserved_transaction.return_value = True

    await compliance_report_update_service.update_compliance_report(
        40, ComplianceReportUpdateSchema(status=action), user
    )

    assert report.current_status.status == destination
    mock_repo.lock_compliance_report_group.assert_awaited_once_with(40)
    mock_repo.get_compliance_report_status_by_desc.assert_awaited_once_with(destination.value)
    mock_repo.add_compliance_report_history.assert_awaited_once_with(report, user, is_return=True)


@pytest.mark.anyio
async def test_return_to_supplier_deletes_the_reservation(
    compliance_report_update_service, mock_repo, mock_summary_repo, mock_trxn_repo
):
    report = _submitted_report()
    _wire_return(compliance_report_update_service, mock_repo, report)
    mock_trxn_repo.delete_reserved_transaction = AsyncMock(return_value=True)

    await compliance_report_update_service.update_compliance_report(
        40, ComplianceReportUpdateSchema(status="Return to supplier"), ANALYST
    )

    mock_trxn_repo.delete_reserved_transaction.assert_awaited_once_with(321, 40)
    mock_summary_repo.reset_summary_lock.assert_awaited_once_with(40)
    mock_repo.add_compliance_report_history.assert_awaited_once_with(report, ANALYST, is_return=True)


@pytest.mark.anyio
async def test_return_rejects_newer_working_report_before_mutation(
    compliance_report_update_service, mock_repo, mock_summary_repo, mock_trxn_repo
):
    report = _submitted_report()
    report.version = 1
    _wire_return(compliance_report_update_service, mock_repo, report)
    mock_repo.get_draft_report_by_group_uuid.return_value = MagicMock(version=2)

    with pytest.raises(HTTPException) as exc:
        await compliance_report_update_service.update_compliance_report(
            40, ComplianceReportUpdateSchema(status="Return to supplier"), ANALYST
        )

    assert exc.value.status_code == 409
    mock_repo.lock_compliance_report_row.assert_awaited_once_with(40)
    mock_trxn_repo.delete_reserved_transaction.assert_not_awaited()
    mock_summary_repo.reset_summary_lock.assert_not_awaited()
    mock_repo.add_compliance_report_history.assert_not_awaited()


@pytest.mark.anyio
async def test_return_to_supplier_keeps_a_final_transaction(
    compliance_report_update_service, mock_repo, mock_summary_repo, mock_trxn_repo
):
    """If the report's transaction is no longer a reservation, the return
    is refused and the report is left as it was."""
    report = _submitted_report()
    _wire_return(compliance_report_update_service, mock_repo, report)
    mock_trxn_repo.delete_reserved_transaction = AsyncMock(return_value=False)

    with pytest.raises(HTTPException) as exc:
        await compliance_report_update_service.update_compliance_report(
            40, ComplianceReportUpdateSchema(status="Return to supplier"), ANALYST
        )

    assert exc.value.status_code == 409
    mock_summary_repo.reset_summary_lock.assert_not_called()
    mock_repo.update_compliance_report.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "current, requested",
    [
        (ComplianceReportStatusEnum.Assessed, "Return to supplier"),
        (ComplianceReportStatusEnum.Assessed, "Draft"),
        (ComplianceReportStatusEnum.Submitted, "Return to analyst"),
    ],
)
async def test_supplier_cannot_return_or_reopen_their_report(
    compliance_report_update_service,
    mock_repo,
    mock_summary_repo,
    mock_trxn_repo,
    current,
    requested,
):
    report = _submitted_report()
    report.current_status.status = current
    _wire_return(compliance_report_update_service, mock_repo, report)

    with pytest.raises(HTTPException) as exc:
        await compliance_report_update_service.update_compliance_report(
            40, ComplianceReportUpdateSchema(status=requested), SIGNER
        )

    assert exc.value.status_code == 403
    mock_trxn_repo.delete_reserved_transaction.assert_not_called()
    mock_summary_repo.reset_summary_lock.assert_not_called()
    mock_repo.update_compliance_report.assert_not_called()
