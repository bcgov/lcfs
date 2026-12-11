import pytest
from unittest.mock import AsyncMock, MagicMock
from sqlalchemy import select

from lcfs.db.models import ComplianceReport
from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
from lcfs.db.models.transfer.TransferStatus import TransferStatusEnum
from lcfs.tests.transaction.transaction_payloads import *
from lcfs.web.api.base import SortOrder
from lcfs.web.api.transaction.repo import TransactionRepository, EntityType
from lcfs.web.exception.exceptions import DatabaseException


@pytest.fixture
def transaction_repo(dbsession):
    return TransactionRepository(db=dbsession)


@pytest.mark.anyio
async def test_delete_reserved_transaction_rejects_non_reserved():
    db = AsyncMock()
    db.scalar.side_effect = [42, None]
    repo = TransactionRepository(db=db)

    assert await repo.delete_reserved_transaction(42, 7) is False
    db.execute.assert_not_awaited()


@pytest.mark.anyio
async def test_delete_reserved_transaction_only_deletes_matching_reservation():
    db = AsyncMock()
    db.scalar.side_effect = [42, object()]
    db.execute.return_value = MagicMock(rowcount=1)
    repo = TransactionRepository(db=db)

    assert await repo.delete_reserved_transaction(42, 7) is True
    assert db.execute.await_count == 2
    deletion = db.execute.await_args_list[1].args[0]
    assert deletion.is_delete
    assert "transaction_action" in str(deletion)


@pytest.fixture
async def mock_transactions(dbsession):
    transactions = [
        test_org,
        test_org_2,
        deleted_transfer_orm,
        draft_transfer_orm,
        submitted_transfer_orm,
        sent_transfer_orm,
        recorded_transfer_orm,
        recommended_transfer_orm,
        refused_transfer_orm,
        declined_transfer_orm,
        rescinded_transfer_orm,
        initiative_agreement_orm,
        edge_case_transfer_orm,
        admin_adjustment_orm,
        adjustment_transaction_orm,
        reserved_transaction_orm,
        edge_case_transaction_orm,
    ]
    dbsession.add_all(transactions)
    await dbsession.flush()

    return transactions


@pytest.mark.anyio
async def test_calculate_total_balance(dbsession, transaction_repo, mock_transactions):
    total_balance = await transaction_repo.calculate_total_balance(test_org_id)
    assert total_balance == 233


@pytest.mark.anyio
async def test_calculate_reserved_balance(
    dbsession, transaction_repo, mock_transactions
):
    reserved_balance = await transaction_repo.calculate_reserved_balance(test_org_id)
    assert reserved_balance == 100


@pytest.mark.anyio
async def test_calculate_available_balance(
    dbsession, transaction_repo, mock_transactions
):
    available_balance = await transaction_repo.calculate_available_balance(test_org_id)
    assert available_balance == 133


@pytest.mark.anyio
async def test_calculate_line_17_available_balance_for_period(
    dbsession, transaction_repo
):
    """Test Line 17 available balance calculation using the TFRS formula"""
    # This test would need actual database setup with transfers, initiative agreements, etc.
    # For now, just test that the method exists and returns a non-negative value
    available_balance = (
        await transaction_repo.calculate_line_17_available_balance_for_period(
            test_org_id, 2024
        )
    )
    assert available_balance >= 0


@pytest.mark.anyio
async def test_get_prior_group_adjustments_excluded_from_line_17_dedupes_transactions(
    dbsession, transaction_repo, mock_transactions
):
    """Multiple prior report rows can point at one transaction; count it once."""
    from datetime import datetime
    from sqlalchemy import select
    from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
    from lcfs.db.models.compliance.ComplianceReportStatus import (
        ComplianceReportStatus,
        ComplianceReportStatusEnum,
    )
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )

    period_result = await dbsession.execute(
        select(CompliancePeriod).where(CompliancePeriod.description == "2024")
    )
    compliance_period = period_result.scalars().first()
    assert compliance_period is not None

    status_result = await dbsession.execute(
        select(ComplianceReportStatus).where(
            ComplianceReportStatus.status == ComplianceReportStatusEnum.Assessed
        )
    )
    assessed_status = status_result.scalars().first()
    assert assessed_status is not None

    shared_transaction = Transaction(
        transaction_id=990001,
        organization_id=test_org_id,
        compliance_units=123,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 4, 2),
        update_date=datetime(2025, 4, 2),
    )
    prior_v0 = ComplianceReport(
        compliance_report_id=990001,
        organization_id=test_org_id,
        current_status_id=assessed_status.compliance_report_status_id,
        compliance_period_id=compliance_period.compliance_period_id,
        compliance_report_group_uuid="dedupe-group",
        version=0,
        transaction_id=shared_transaction.transaction_id,
    )
    prior_v1 = ComplianceReport(
        compliance_report_id=990002,
        organization_id=test_org_id,
        current_status_id=assessed_status.compliance_report_status_id,
        compliance_period_id=compliance_period.compliance_period_id,
        compliance_report_group_uuid="dedupe-group",
        version=1,
        transaction_id=shared_transaction.transaction_id,
    )
    dbsession.add_all([shared_transaction, prior_v0, prior_v1])
    await dbsession.flush()

    result = await transaction_repo.get_prior_group_adjustments_excluded_from_line_17(
        "dedupe-group", test_org_id, 990003, 2024, 2
    )

    assert result == 123


@pytest.mark.anyio
async def test_calculate_line_17_available_balance_tfrs_formula(
    dbsession, transaction_repo
):
    """
    Comprehensive test for Line 17 calculation using the TFRS formula.
    Tests various scenarios including assessments, transfers, initiative agreements, and admin adjustments.
    """
    from datetime import datetime
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )
    from lcfs.db.models.transfer.Transfer import Transfer
    from lcfs.db.models.admin_adjustment.AdminAdjustment import AdminAdjustment
    from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
        InitiativeAgreement,
    )
    from lcfs.db.models.compliance.ComplianceReport import ComplianceReport
    from lcfs.db.models.compliance.ComplianceReportStatus import (
        ComplianceReportStatus,
        ComplianceReportStatusEnum,
    )
    from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
    from lcfs.db.models import Organization, OrganizationAddress

    test_org_id = 1001  # Use high ID to avoid conflicts with seeded data
    test_org_2_id = 1002
    compliance_period = 2024

    # Use existing seeded compliance period for 2024 (compliance_period_id=15)
    from sqlalchemy import select
    result = await dbsession.execute(
        select(CompliancePeriod).where(CompliancePeriod.description == "2024")
    )
    test_period = result.scalars().first()
    assert test_period is not None, "Seeded compliance period for 2024 not found"
    test_period_id = test_period.compliance_period_id

    # Create test organizations
    test_org_1 = Organization(
        organization_id=test_org_id,
        name="Test Company 1001",
        operating_name="Test Co. 1001",
        org_address=OrganizationAddress(
            street_address="123 Test St",
            city="Test City",
            province_state="Test Province",
            country="Test Country",
            postalCode_zipCode="T3ST 1Z3",
        ),
    )
    test_org_2 = Organization(
        organization_id=test_org_2_id,
        name="Test Company 1002",
        operating_name="Test Co. 1002",
        org_address=OrganizationAddress(
            street_address="456 Test Ave",
            city="Test City",
            province_state="Test Province",
            country="Test Country",
            postalCode_zipCode="T3ST 2Z4",
        ),
    )
    dbsession.add_all([test_org_1, test_org_2])

    # Get or create compliance report status (use existing if available)
    assessed_status = await dbsession.get(
        ComplianceReportStatus, 5
    )  # 5 is Assessed status
    if not assessed_status:
        assessed_status = ComplianceReportStatus(
            compliance_report_status_id=5, status=ComplianceReportStatusEnum.Assessed
        )
        dbsession.add(assessed_status)

    # Create assessed compliance report with transaction
    compliance_report = ComplianceReport(
        compliance_report_id=1001,  # Use unique ID
        organization_id=test_org_id,
        current_status_id=5,  # Use Assessed status ID
        compliance_period_id=test_period_id,
        transaction_id=1001,  # Use unique ID
    )
    dbsession.add(compliance_report)

    # 1. Assessment transaction (positive impact)
    assessment_transaction = Transaction(
        transaction_id=1001,  # Use unique ID
        organization_id=test_org_id,
        compliance_units=1000,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2024, 12, 1),  # Within compliance period
        update_date=datetime(2024, 12, 1),  # Assessment time (before deadline)
    )
    dbsession.add(assessment_transaction)

    # 2. Transfer purchase (positive impact) - within period
    # Create the transaction for the receiving organization
    transfer_purchase_tx = Transaction(
        transaction_id=1003,
        organization_id=test_org_id,
        compliance_units=500,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2024, 6, 15),
    )
    dbsession.add(transfer_purchase_tx)
    
    # Create the transaction for the sending organization
    transfer_purchase_from_tx = Transaction(
        transaction_id=1004,
        organization_id=test_org_2_id,
        compliance_units=-500,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2024, 6, 15),
    )
    dbsession.add(transfer_purchase_from_tx)
    
    transfer_purchase = Transfer(
        transfer_id=1001,  # Use unique ID
        from_organization_id=test_org_2_id,
        to_organization_id=test_org_id,
        from_transaction_id=1004,
        to_transaction_id=1003,
        quantity=500,
        current_status_id=6,  # Recorded status
        transaction_effective_date=datetime(2024, 6, 15).date(),
    )
    dbsession.add(transfer_purchase)

    # 3. Transfer sale (negative impact) - within period
    # Create the transaction for the sending organization (negative)
    transfer_sale_from_tx = Transaction(
        transaction_id=1005,
        organization_id=test_org_id,
        compliance_units=-200,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2024, 8, 15),
    )
    dbsession.add(transfer_sale_from_tx)
    
    # Create the transaction for the receiving organization
    transfer_sale_to_tx = Transaction(
        transaction_id=1006,
        organization_id=test_org_2_id,
        compliance_units=200,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2024, 8, 15),
    )
    dbsession.add(transfer_sale_to_tx)
    
    transfer_sale = Transfer(
        transfer_id=1002,  # Use unique ID
        from_organization_id=test_org_id,
        to_organization_id=test_org_2_id,
        from_transaction_id=1005,
        to_transaction_id=1006,
        quantity=200,
        current_status_id=6,  # Recorded status
        transaction_effective_date=datetime(2024, 8, 15).date(),
    )
    dbsession.add(transfer_sale)

    # 4. Initiative Agreement (positive impact)
    ia_tx = Transaction(
        transaction_id=1007,
        organization_id=test_org_id,
        compliance_units=300,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2024, 10, 1),
    )
    dbsession.add(ia_tx)
    
    initiative_agreement = InitiativeAgreement(
        initiative_agreement_id=1001,  # Use unique ID
        to_organization_id=test_org_id,
        transaction_id=1007,
        compliance_units=300,
        current_status_id=3,  # Approved status
        transaction_effective_date=datetime(2024, 10, 1).date(),
    )
    dbsession.add(initiative_agreement)

    # 5. Admin adjustment (positive impact)
    admin_tx = Transaction(
        transaction_id=1008,
        organization_id=test_org_id,
        compliance_units=100,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2024, 11, 1),
    )
    dbsession.add(admin_tx)
    
    admin_adjustment = AdminAdjustment(
        admin_adjustment_id=1001,  # Use unique ID
        to_organization_id=test_org_id,
        transaction_id=1008,
        compliance_units=100,
        current_status_id=3,  # Approved status
        transaction_effective_date=datetime(2024, 11, 1).date(),
    )
    dbsession.add(admin_adjustment)

    # 6. Future transfer - has past effective date but future create date (the bug case)
    future_transfer_from_tx = Transaction(
        transaction_id=1009,
        organization_id=test_org_id,
        compliance_units=-50,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 8, 1),  # Future create date
    )
    dbsession.add(future_transfer_from_tx)
    
    future_transfer_to_tx = Transaction(
        transaction_id=1010,
        organization_id=test_org_2_id,
        compliance_units=50,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 8, 1),  # Future create date
    )
    dbsession.add(future_transfer_to_tx)
    
    future_transfer = Transfer(
        transfer_id=1003,  # Use unique ID
        from_organization_id=test_org_id,
        to_organization_id=test_org_2_id,
        from_transaction_id=1009,
        to_transaction_id=1010,
        quantity=50,
        current_status_id=6,  # Recorded status
        transaction_effective_date=datetime(2024, 6, 1).date(),  # Past effective date - this creates the bug
    )
    dbsession.add(future_transfer)

    # 7. Future negative transaction (should reduce available balance)
    future_transaction = Transaction(
        transaction_id=1002,  # Use unique ID
        organization_id=test_org_id,
        compliance_units=-75,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 8, 1),  # Future
    )
    dbsession.add(future_transaction)

    await dbsession.commit()

    # Calculate Line 17 available balance
    balance = await transaction_repo.calculate_line_17_available_balance_for_period(
        test_org_id, compliance_period
    )

    # Expected calculation:
    # Assessment: +1000 (create_date 2024-12-01, before deadline March 31, 2025)
    # Transfer purchase: +500
    # Transfer sale: -200
    # Initiative Agreement: +300
    # Admin adjustment: +100
    # Future transfer: -50 (counted in past due to effective date, no double counting)
    # Future transaction: -75 (reduces available balance)
    # Total: 1000 + 500 - 200 + 300 + 100 - 50 - 75 = 1575
    assert balance == 1575


@pytest.mark.anyio
async def test_calculate_line_17_edge_cases(dbsession, transaction_repo):
    """Test edge cases for Line 17 calculation"""
    from datetime import datetime
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )
    from lcfs.db.models import Organization, OrganizationAddress

    test_org_id = 1099  # Use high ID to avoid conflicts with seeded data
    compliance_period = 2024

    # Create test organization
    test_org = Organization(
        organization_id=test_org_id,
        name="Test Company 1099",
        operating_name="Test Co. 1099",
        org_address=OrganizationAddress(
            street_address="99 Test St",
            city="Test City",
            province_state="Test Province",
            country="Test Country",
            postalCode_zipCode="T3ST 9Z9",
        ),
    )
    dbsession.add(test_org)

    # Test with no transactions - should return 0
    balance_no_data = (
        await transaction_repo.calculate_line_17_available_balance_for_period(
            test_org_id, compliance_period
        )
    )
    assert balance_no_data == 0

    # Test negative balance scenario - should return 0 (max with 0)
    negative_transaction = Transaction(
        transaction_id=1100,  # Use unique ID
        organization_id=test_org_id,
        compliance_units=-500,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2024, 6, 1),
    )
    dbsession.add(negative_transaction)
    await dbsession.commit()

    balance_negative = (
        await transaction_repo.calculate_line_17_available_balance_for_period(
            test_org_id, compliance_period
        )
    )
    assert balance_negative == 0  # Should not go negative


@pytest.mark.anyio
async def test_calculate_line_17_period_boundaries(dbsession, transaction_repo):
    """Test that Line 17 calculation respects compliance period boundaries"""
    from datetime import datetime
    from lcfs.db.models.transfer.Transfer import Transfer
    from lcfs.db.models import Organization, OrganizationAddress

    test_org_id = 1088  # Use high ID to avoid conflicts with seeded data
    test_org_2_id = 1089
    compliance_period = 2024

    # Create test organizations
    test_org = Organization(
        organization_id=test_org_id,
        name="Test Company 1088",
        operating_name="Test Co. 1088",
        org_address=OrganizationAddress(
            street_address="88 Test St",
            city="Test City",
            province_state="Test Province",
            country="Test Country",
            postalCode_zipCode="T3ST 8Z8",
        ),
    )
    test_org_2 = Organization(
        organization_id=test_org_2_id,
        name="Test Company 1089",
        operating_name="Test Co. 1089",
        org_address=OrganizationAddress(
            street_address="89 Test St",
            city="Test City",
            province_state="Test Province",
            country="Test Country",
            postalCode_zipCode="T3ST 9Z9",
        ),
    )
    dbsession.add_all([test_org, test_org_2])

    # Transfer exactly at period end (March 31, 2025)
    # Create transactions for the transfer
    end_period_from_tx = Transaction(
        transaction_id=1200,
        organization_id=test_org_2_id,
        compliance_units=-1000,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 3, 31),
    )
    dbsession.add(end_period_from_tx)
    
    end_period_to_tx = Transaction(
        transaction_id=1201,
        organization_id=test_org_id,
        compliance_units=1000,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 3, 31),
    )
    dbsession.add(end_period_to_tx)
    
    end_period_transfer = Transfer(
        transfer_id=1200,  # Use unique ID
        from_organization_id=test_org_2_id,
        to_organization_id=test_org_id,
        from_transaction_id=1200,
        to_transaction_id=1201,
        quantity=1000,
        current_status_id=6,  # Recorded status
        transaction_effective_date=datetime(2025, 3, 31).date(),  # Period end
    )
    dbsession.add(end_period_transfer)

    # Transfer just after period end (April 1, 2025) - should reduce available balance  
    # This transfer has a future effective date, so it won't be in past balance
    # But it also has a future create date, so it won't be a future debit either
    after_period_from_tx = Transaction(
        transaction_id=1202,
        organization_id=test_org_id,
        compliance_units=-200,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 4, 1),
    )
    dbsession.add(after_period_from_tx)
    
    after_period_to_tx = Transaction(
        transaction_id=1203,
        organization_id=test_org_2_id,
        compliance_units=200,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 4, 1),
    )
    dbsession.add(after_period_to_tx)
    
    after_period_transfer = Transfer(
        transfer_id=1201,  # Use unique ID
        from_organization_id=test_org_id,
        to_organization_id=test_org_2_id,
        from_transaction_id=1202,
        to_transaction_id=1203,
        quantity=200,
        current_status_id=6,  # Recorded status
        transaction_effective_date=datetime(2025, 4, 1).date(),  # After period
    )
    dbsession.add(after_period_transfer)

    await dbsession.commit()

    balance = await transaction_repo.calculate_line_17_available_balance_for_period(
        test_org_id, compliance_period
    )

    # Should include the period-end transfer (+1000) 
    # The future transfer won't be counted as a future debit since its effective date is also future
    # Expected: 1000
    assert balance == 1000


@pytest.mark.anyio
async def test_calculate_line_17_supplemental_report_after_period(
    dbsession, transaction_repo
):
    """
    Test FIFO behavior: a negative supplemental assessed after the deadline still
    reduces the available balance.

    Scenario: A 2024 original report (+50,000) is assessed on Feb 15, 2025 (before
    the March 31, 2025 deadline). A supplemental (-46,467) is assessed on July 15, 2025
    (after the deadline). The positive original is counted in the past balance; the
    negative supplemental is treated as a future debit (FIFO: credits spent after the
    period still reduce the available balance for that period).
    Expected: 50,000 - 46,467 = 3,533
    """
    from datetime import datetime
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )
    from lcfs.db.models.compliance.ComplianceReport import ComplianceReport
    from lcfs.db.models.compliance.ComplianceReportStatus import (
        ComplianceReportStatus,
        ComplianceReportStatusEnum,
    )
    from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
    from lcfs.db.models import Organization, OrganizationAddress

    test_org_id = 2001  # Use high ID to avoid conflicts
    compliance_period = 2024

    # Use existing seeded compliance period for 2024
    from sqlalchemy import select
    result = await dbsession.execute(
        select(CompliancePeriod).where(CompliancePeriod.description == "2024")
    )
    test_period = result.scalars().first()
    assert test_period is not None, "Seeded compliance period for 2024 not found"
    test_period_id = test_period.compliance_period_id

    # Create test organization
    test_org = Organization(
        organization_id=test_org_id,
        name="Test Company 2001",
        operating_name="Test Co. 2001",
        org_address=OrganizationAddress(
            street_address="123 Supplemental Test St",
            city="Test City",
            province_state="Test Province",
            country="Test Country",
            postalCode_zipCode="T3ST 2Z1",
        ),
    )
    dbsession.add(test_org)

    # Get or create Assessed status
    assessed_status = await dbsession.get(ComplianceReportStatus, 5)
    if not assessed_status:
        assessed_status = ComplianceReportStatus(
            compliance_report_status_id=5,
            status=ComplianceReportStatusEnum.Assessed
        )
        dbsession.add(assessed_status)

    # Original compliance report assessed BEFORE the deadline
    original_report_tx = Transaction(
        transaction_id=2001,
        organization_id=test_org_id,
        compliance_units=50000,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 2, 15),  # Before March 31, 2025
        update_date=datetime(2025, 2, 15),  # Assessment time (before deadline)
    )
    dbsession.add(original_report_tx)

    original_report = ComplianceReport(
        compliance_report_id=2001,
        organization_id=test_org_id,
        current_status_id=5,  # Assessed
        compliance_period_id=test_period_id,  # 2024 period
        transaction_id=2001,
        version=0,  # Original report
    )
    dbsession.add(original_report)

    # Supplemental report assessed AFTER the deadline
    supplemental_tx = Transaction(
        transaction_id=2002,
        organization_id=test_org_id,
        compliance_units=-46467,  # Adjustment from the issue example
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 7, 15),  # AFTER period end (July 15, 2025)
        update_date=datetime(2025, 7, 15),  # Assessment time (after deadline)
    )
    dbsession.add(supplemental_tx)

    supplemental_report = ComplianceReport(
        compliance_report_id=2002,
        organization_id=test_org_id,
        current_status_id=5,  # Assessed
        compliance_period_id=test_period_id,  # 2024 period (same as original)
        transaction_id=2002,
        version=1,  # Supplemental report
    )
    dbsession.add(supplemental_report)

    await dbsession.commit()

    # Calculate Line 17 for 2024
    balance = await transaction_repo.calculate_line_17_available_balance_for_period(
        test_org_id, compliance_period
    )

    # Original (+50,000): assessed before deadline → counted in past balance
    # Supplemental (-46,467): assessed after deadline → not in past balance,
    #   but negative so treated as a future debit (FIFO accounting)
    # Expected: 50,000 - 46,467 = 3,533
    assert balance == 3533, (
        f"Expected 3533 but got {balance}. "
        "Negative supplemental after deadline should reduce balance via FIFO."
    )


@pytest.mark.anyio
async def test_calculate_line_17_excludes_post_deadline_assessment(
    dbsession, transaction_repo
):
    """
    Test for Issue #3932: Line 17 should exclude credits from compliance report
    assessments that occurred after the March 31 deadline, while including
    credits from transfers and other sources that were available before the deadline.

    Scenario:
    - Organization has a transfer (+200) recorded before March 31, 2025
    - Supplemental 1 assessed on June 1, 2025 (after deadline) → +500 credits
    - Line 17 should show only 200 (the transfer), not 700
    """
    from datetime import datetime
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )
    from lcfs.db.models.transfer.Transfer import Transfer
    from lcfs.db.models.compliance.ComplianceReport import ComplianceReport
    from lcfs.db.models.compliance.ComplianceReportStatus import (
        ComplianceReportStatus,
        ComplianceReportStatusEnum,
    )
    from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
    from lcfs.db.models import Organization, OrganizationAddress

    test_org_id = 3001
    test_org_2_id = 3002
    compliance_period = 2024

    # Use existing seeded compliance period for 2024
    from sqlalchemy import select

    result = await dbsession.execute(
        select(CompliancePeriod).where(CompliancePeriod.description == "2024")
    )
    test_period = result.scalars().first()
    assert test_period is not None, "Seeded compliance period for 2024 not found"
    test_period_id = test_period.compliance_period_id

    # Create test organizations
    test_org_1 = Organization(
        organization_id=test_org_id,
        name="Test Company 3001",
        operating_name="Test Co. 3001",
        org_address=OrganizationAddress(
            street_address="123 Issue 3932 St",
            city="Test City",
            province_state="Test Province",
            country="Test Country",
            postalCode_zipCode="T3ST 3Z1",
        ),
    )
    test_org_2 = Organization(
        organization_id=test_org_2_id,
        name="Test Company 3002",
        operating_name="Test Co. 3002",
        org_address=OrganizationAddress(
            street_address="456 Issue 3932 Ave",
            city="Test City",
            province_state="Test Province",
            country="Test Country",
            postalCode_zipCode="T3ST 3Z2",
        ),
    )
    dbsession.add_all([test_org_1, test_org_2])

    # Get or create Assessed status
    assessed_status = await dbsession.get(ComplianceReportStatus, 5)
    if not assessed_status:
        assessed_status = ComplianceReportStatus(
            compliance_report_status_id=5,
            status=ComplianceReportStatusEnum.Assessed,
        )
        dbsession.add(assessed_status)

    # 1. Transfer: +200 credits received before the compliance deadline
    transfer_to_tx = Transaction(
        transaction_id=3001,
        organization_id=test_org_id,
        compliance_units=200,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 1, 15),
    )
    transfer_from_tx = Transaction(
        transaction_id=3002,
        organization_id=test_org_2_id,
        compliance_units=-200,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 1, 15),
    )
    dbsession.add_all([transfer_to_tx, transfer_from_tx])

    transfer = Transfer(
        transfer_id=3001,
        from_organization_id=test_org_2_id,
        to_organization_id=test_org_id,
        from_transaction_id=3002,
        to_transaction_id=3001,
        quantity=200,
        current_status_id=6,  # Recorded
        transaction_effective_date=datetime(2025, 1, 15).date(),
    )
    dbsession.add(transfer)

    # 2. Supplemental 1 assessed AFTER the deadline → +500 credits
    supp1_tx = Transaction(
        transaction_id=3003,
        organization_id=test_org_id,
        compliance_units=500,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 6, 1),  # After March 31, 2025 deadline
        update_date=datetime(2025, 6, 1),  # Assessment time (after deadline)
    )
    dbsession.add(supp1_tx)

    supp1_report = ComplianceReport(
        compliance_report_id=3001,
        organization_id=test_org_id,
        current_status_id=5,  # Assessed
        compliance_period_id=test_period_id,
        transaction_id=3003,
        version=1,
    )
    dbsession.add(supp1_report)

    await dbsession.commit()

    # Line 17 should exclude the supplemental's credits (assessed after deadline)
    # but include the transfer (effective date before deadline)
    balance = await transaction_repo.calculate_line_17_available_balance_for_period(
        test_org_id, compliance_period
    )

    # Expected: Only the transfer +200 is included
    # Supp 1's +500 is excluded (assessed after March 31, 2025)
    assert balance == 200, (
        f"Expected 200 but got {balance}. "
        "Line 17 should only include credits available before the deadline."
    )


@pytest.mark.anyio
async def test_calculate_line_17_reserved_before_assessed_after_deadline(
    dbsession, transaction_repo
):
    """
    Test for Issue #3932 edge case: Transaction was Reserved (created) before the
    March 31 deadline, but Assessed (finalized) after the deadline.

    The assessment date (update_date) is what matters, not the creation date.
    Even though the transaction was created before the deadline, the credits were
    not finalized until after the deadline and should be excluded from Line 17.

    Scenario:
    - Transaction created (Reserved) on March 15, 2025 (before deadline)
    - Transaction assessed (Adjustment) on April 15, 2025 (after deadline)
    - Line 17 should exclude this transaction because assessment happened after deadline
    """
    from datetime import datetime
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )
    from lcfs.db.models.compliance.ComplianceReport import ComplianceReport
    from lcfs.db.models.compliance.ComplianceReportStatus import (
        ComplianceReportStatus,
        ComplianceReportStatusEnum,
    )
    from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
    from lcfs.db.models import Organization, OrganizationAddress

    test_org_id = 4001
    compliance_period = 2024

    # Use existing seeded compliance period for 2024
    from sqlalchemy import select

    result = await dbsession.execute(
        select(CompliancePeriod).where(CompliancePeriod.description == "2024")
    )
    test_period = result.scalars().first()
    assert test_period is not None, "Seeded compliance period for 2024 not found"
    test_period_id = test_period.compliance_period_id

    # Create test organization
    test_org = Organization(
        organization_id=test_org_id,
        name="Test Company 4001",
        operating_name="Test Co. 4001",
        org_address=OrganizationAddress(
            street_address="123 Reserved Test St",
            city="Test City",
            province_state="Test Province",
            country="Test Country",
            postalCode_zipCode="T3ST 4Z1",
        ),
    )
    dbsession.add(test_org)

    # Get or create Assessed status
    assessed_status = await dbsession.get(ComplianceReportStatus, 5)
    if not assessed_status:
        assessed_status = ComplianceReportStatus(
            compliance_report_status_id=5,
            status=ComplianceReportStatusEnum.Assessed,
        )
        dbsession.add(assessed_status)

    # Transaction was Reserved on March 15, 2025 (before deadline)
    # but Assessed on April 15, 2025 (after deadline).
    # create_date = March 15 (Reserved), update_date = April 15 (Assessed)
    report_tx = Transaction(
        transaction_id=4001,
        organization_id=test_org_id,
        compliance_units=1000,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 3, 15),  # Reserved BEFORE deadline
        update_date=datetime(2025, 4, 15),  # Assessed AFTER deadline
    )
    dbsession.add(report_tx)

    report = ComplianceReport(
        compliance_report_id=4001,
        organization_id=test_org_id,
        current_status_id=5,  # Assessed
        compliance_period_id=test_period_id,
        transaction_id=4001,
        version=0,
    )
    dbsession.add(report)

    await dbsession.commit()

    balance = await transaction_repo.calculate_line_17_available_balance_for_period(
        test_org_id, compliance_period
    )

    # Even though the transaction was created (Reserved) before the deadline,
    # it was assessed (finalized) on April 15, 2025, which is after March 31, 2025.
    # The assessment date (update_date) is what determines availability, not create_date.
    # So this transaction should be EXCLUDED from Line 17.
    assert balance == 0, (
        f"Expected 0 but got {balance}. "
        "Transaction Reserved before deadline but Assessed after should be excluded."
    )


@pytest.mark.anyio
async def test_calculate_line_17_prior_period_reduction_reserved_before_assessed_after_deadline(
    dbsession, transaction_repo
):
    """
    A prior-period supplemental that REDUCES units, submitted (Reserved) before
    the next period's March 31 deadline but assessed after it, must still
    reduce the next period's Line 17.

    Scenario (mirrors a production report chain):
    - 2024 original (+890) assessed before March 31, 2026 -> in 2025 past balance
    - 2024 supplemental (-198) created (Reserved) March 10, 2026, assessed
      August 17, 2026 (after the 2025 deadline)

    Before the fix the reduction fell through both branches: not "past"
    (assessed after the deadline) and not a "future debit" (created before the
    deadline), so 2025 Line 17 stayed at 890 instead of 692.
    """
    from datetime import datetime
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )
    from lcfs.db.models.compliance.ComplianceReport import ComplianceReport
    from lcfs.db.models.compliance.ComplianceReportStatus import (
        ComplianceReportStatus,
        ComplianceReportStatusEnum,
    )
    from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
    from lcfs.db.models import Organization, OrganizationAddress
    from sqlalchemy import select

    test_org_id = 4101

    result = await dbsession.execute(
        select(CompliancePeriod).where(CompliancePeriod.description == "2024")
    )
    period_2024 = result.scalars().first()
    assert period_2024 is not None, "Seeded compliance period for 2024 not found"

    test_org = Organization(
        organization_id=test_org_id,
        name="Test Company 4101",
        operating_name="Test Co. 4101",
        org_address=OrganizationAddress(
            street_address="123 Prior Period Reduction St",
            city="Test City",
            province_state="Test Province",
            country="Test Country",
            postalCode_zipCode="T3ST 4Z2",
        ),
    )
    dbsession.add(test_org)

    assessed_status = await dbsession.get(ComplianceReportStatus, 5)
    if not assessed_status:
        assessed_status = ComplianceReportStatus(
            compliance_report_status_id=5,
            status=ComplianceReportStatusEnum.Assessed,
        )
        dbsession.add(assessed_status)

    original_tx = Transaction(
        transaction_id=4101,
        organization_id=test_org_id,
        compliance_units=890,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 3, 27),
        update_date=datetime(2025, 11, 21),  # before March 31, 2026
    )
    original_report = ComplianceReport(
        compliance_report_id=4101,
        organization_id=test_org_id,
        current_status_id=5,
        compliance_period_id=period_2024.compliance_period_id,
        compliance_report_group_uuid="prior-period-reduction",
        transaction_id=4101,
        version=0,
    )
    supplemental_tx = Transaction(
        transaction_id=4102,
        organization_id=test_org_id,
        compliance_units=-198,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2026, 3, 10),  # Reserved BEFORE the 2025 deadline
        update_date=datetime(2026, 8, 17),  # Assessed AFTER the 2025 deadline
    )
    supplemental_report = ComplianceReport(
        compliance_report_id=4102,
        organization_id=test_org_id,
        current_status_id=5,
        compliance_period_id=period_2024.compliance_period_id,
        compliance_report_group_uuid="prior-period-reduction",
        transaction_id=4102,
        version=1,
    )
    dbsession.add_all(
        [original_tx, original_report, supplemental_tx, supplemental_report]
    )
    await dbsession.commit()

    balance_2025 = (
        await transaction_repo.calculate_line_17_available_balance_for_period(
            test_org_id, 2025
        )
    )
    assert balance_2025 == 692, (
        f"Expected 692 but got {balance_2025}. "
        "A prior-period reduction assessed after the deadline must still be "
        "subtracted even though it was reserved before the deadline."
    )

    # For the 2024 period itself the reduction was created after the deadline
    # and was already treated as a future debit; unchanged behaviour.
    balance_2024 = (
        await transaction_repo.calculate_line_17_available_balance_for_period(
            test_org_id, 2024
        )
    )
    assert balance_2024 == 0  # 890 assessed after March 31, 2025 is excluded


@pytest.mark.anyio
async def test_group_adjustments_excluded_from_line_17_ignore_negative_adjustments(
    dbsession, transaction_repo, mock_transactions
):
    """
    Post-deadline debits are already subtracted inside Line 17 as future
    debits, so the same-group add-back must only return positive adjustments;
    otherwise a later supplemental double-counts the reduction.
    """
    from datetime import datetime
    from sqlalchemy import select
    from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
    from lcfs.db.models.compliance.ComplianceReportStatus import (
        ComplianceReportStatus,
        ComplianceReportStatusEnum,
    )
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )

    period_result = await dbsession.execute(
        select(CompliancePeriod).where(CompliancePeriod.description == "2024")
    )
    compliance_period = period_result.scalars().first()
    assert compliance_period is not None

    status_result = await dbsession.execute(
        select(ComplianceReportStatus).where(
            ComplianceReportStatus.status == ComplianceReportStatusEnum.Assessed
        )
    )
    assessed_status = status_result.scalars().first()
    assert assessed_status is not None

    late_credit = Transaction(
        transaction_id=990101,
        organization_id=test_org_id,
        compliance_units=890,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2025, 3, 27),
        update_date=datetime(2025, 11, 21),
    )
    late_debit = Transaction(
        transaction_id=990102,
        organization_id=test_org_id,
        compliance_units=-198,
        transaction_action=TransactionActionEnum.Adjustment,
        create_date=datetime(2026, 3, 10),
        update_date=datetime(2026, 8, 17),
    )
    v0 = ComplianceReport(
        compliance_report_id=990101,
        organization_id=test_org_id,
        current_status_id=assessed_status.compliance_report_status_id,
        compliance_period_id=compliance_period.compliance_period_id,
        compliance_report_group_uuid="negative-addback-group",
        version=0,
        transaction_id=late_credit.transaction_id,
    )
    v1 = ComplianceReport(
        compliance_report_id=990102,
        organization_id=test_org_id,
        current_status_id=assessed_status.compliance_report_status_id,
        compliance_period_id=compliance_period.compliance_period_id,
        compliance_report_group_uuid="negative-addback-group",
        version=1,
        transaction_id=late_debit.transaction_id,
    )
    dbsession.add_all([late_credit, late_debit, v0, v1])
    await dbsession.flush()

    assert (
        await transaction_repo.get_group_adjustments_excluded_from_line_17(
            "negative-addback-group", test_org_id, 990103, 2024
        )
        == 890
    )
    assert (
        await transaction_repo.get_prior_group_adjustments_excluded_from_line_17(
            "negative-addback-group", test_org_id, 990103, 2024, 2
        )
        == 890
    )


@pytest.mark.anyio
async def test_create_transaction(dbsession, transaction_repo):
    dbsession.add_all([test_org])
    await dbsession.flush()

    new_transaction = await transaction_repo.create_transaction(
        TransactionActionEnum.Adjustment, 100, test_org_id
    )
    assert new_transaction.transaction_action == TransactionActionEnum.Adjustment
    assert new_transaction.compliance_units == 100
    assert new_transaction.organization_id == test_org_id


@pytest.mark.anyio
async def test_reserve_transaction(dbsession, transaction_repo, mock_transactions):
    success = await transaction_repo.reserve_transaction(4)

    assert success == True
    updated_transaction = await dbsession.get(Transaction, 4)
    assert updated_transaction.transaction_action is TransactionActionEnum.Reserved


@pytest.mark.anyio
async def test_release_transaction(dbsession, transaction_repo, mock_transactions):
    await _reserve_four(dbsession)
    success = await transaction_repo.release_transaction(
        4, organization_id=test_org_id
    )
    assert success

    updated_transaction = await dbsession.get(Transaction, 4)
    assert updated_transaction.transaction_action == TransactionActionEnum.Released


async def _reserve_four(dbsession):
    # The payload objects are shared module state, so an earlier test may
    # have left transaction 4 released or confirmed.
    transaction = await dbsession.get(Transaction, 4)
    transaction.transaction_action = TransactionActionEnum.Reserved
    await dbsession.flush()


@pytest.mark.anyio
async def test_confirm_transaction(dbsession, transaction_repo, mock_transactions):
    await _reserve_four(dbsession)
    success = await transaction_repo.confirm_transaction(
        4, organization_id=test_org_id
    )
    assert success

    updated_transaction = await dbsession.get(Transaction, 4)
    assert updated_transaction.transaction_action == TransactionActionEnum.Adjustment


@pytest.mark.anyio
@pytest.mark.parametrize("method", ["release_transaction", "confirm_transaction"])
async def test_only_a_reservation_is_released_or_confirmed(
    dbsession, transaction_repo, mock_transactions, method
):
    """A confirmed transaction has already moved units; releasing or
    confirming it again would hand them back or count them twice."""
    success = await getattr(transaction_repo, method)(5, organization_id=test_org_id)

    assert not success
    transaction = await dbsession.get(Transaction, 5)
    assert transaction.transaction_action == TransactionActionEnum.Adjustment


@pytest.mark.anyio
@pytest.mark.parametrize("method", ["release_transaction", "confirm_transaction"])
async def test_only_the_named_organizations_reservation_changes(
    dbsession, transaction_repo, mock_transactions, method
):
    """A reservation is released or confirmed only for the organization
    that holds it."""
    await _reserve_four(dbsession)

    success = await getattr(transaction_repo, method)(
        4, organization_id=test_org_id + 1
    )

    assert not success
    transaction = await dbsession.get(Transaction, 4)
    assert transaction.transaction_action == TransactionActionEnum.Reserved


@pytest.mark.anyio
async def test_delete_reserved_transaction(
    dbsession, transaction_repo, mock_transactions
):
    # A row of its own: deleting a shared payload object would break the
    # tests that add it after this one.
    dbsession.add(
        Transaction(
            transaction_id=9104,
            transaction_action=TransactionActionEnum.Reserved,
            compliance_units=-10,
            organization_id=test_org_id,
        )
    )
    await dbsession.flush()

    period = await dbsession.scalar(
        select(CompliancePeriod).where(CompliancePeriod.description == "2024")
    )
    report = ComplianceReport(
        compliance_report_id=999, compliance_period_id=period.compliance_period_id,
        organization_id=test_org_id, transaction_id=9104,
    )
    dbsession.add(report)
    await dbsession.flush()

    assert not await transaction_repo.delete_reserved_transaction(9104, 998)
    await dbsession.refresh(report)
    assert report.transaction_id == 9104
    assert await dbsession.get(Transaction, 9104) is not None

    assert await transaction_repo.delete_reserved_transaction(9104, 999)
    await dbsession.refresh(report)
    assert report.transaction_id is None
    assert await dbsession.get(Transaction, 9104) is None


@pytest.mark.anyio
async def test_delete_reserved_transaction_keeps_a_confirmed_one(
    dbsession, transaction_repo, mock_transactions
):
    period = await dbsession.scalar(
        select(CompliancePeriod).where(CompliancePeriod.description == "2024")
    )
    report = ComplianceReport(
        compliance_report_id=999, compliance_period_id=period.compliance_period_id,
        organization_id=test_org_id, transaction_id=5,
    )
    dbsession.add(report)
    await dbsession.flush()

    assert not await transaction_repo.delete_reserved_transaction(5, 999)
    await dbsession.refresh(report)
    transaction = await dbsession.get(Transaction, 5)
    assert report.transaction_id == 5
    assert transaction.transaction_action == TransactionActionEnum.Adjustment


@pytest.mark.anyio
async def test_transactions_in_have_correct_visibilities(
    dbsession, transaction_repo, mock_transactions
):
    sort_orders = [SortOrder(field="transaction_id", direction="asc")]

    transactions_transferor, total_count_transferor = (
        await transaction_repo.get_transactions_paginated(
            0, 10, [], sort_orders, test_org_id
        )
    )
    transactions_transferee, total_count_transferee = (
        await transaction_repo.get_transactions_paginated(
            0, 10, [], sort_orders, test_org_2_id
        )
    )
    transactions_gov, total_count_gov = (
        await transaction_repo.get_transactions_paginated(0, 10, [], sort_orders)
    )

    assert len(transactions_transferor) == 10  # Limited by page size
    assert total_count_transferor == 12

    # Legacy (standalone) transactions are "Recorded" on arrival and belong to
    # the organisation they were issued to, so a supplier must see their own in
    # the grid and in the Excel export (#4809).
    assert any(
        t.transaction_type == "StandaloneTransaction" and t.status == "Recorded"
        for t in transactions_transferor
    )

    # Widening the non-transfer status list must not expose another
    # organisation's rows: every non-transfer row is still scoped to the org.
    assert all(
        t.to_organization_id == test_org_id
        for t in transactions_transferor
        if t.transaction_type != "Transfer"
    )

    assert len(transactions_transferee) == 8
    assert total_count_transferee == 8

    # Government sees non-transfer plus eligible transfer rows (rescinded excluded)
    # Also includes standalone transactions (Adjustment type) from the transaction table
    assert len(transactions_gov) == 10  # Limited by page size
    assert total_count_gov == 12  # Total includes 2 standalone Adjustment transactions


@pytest.mark.anyio
async def test_get_transactions_paginated_does_not_mutate_conditions(
    monkeypatch,
):
    transaction_repo = TransactionRepository(db=MagicMock())
    transaction_repo.get_visible_statuses = AsyncMock(
        return_value=[
            TransferStatusEnum.Submitted,
            TransferStatusEnum.Recommended,
            TransferStatusEnum.Recorded,
        ]
    )
    paginate_mock = AsyncMock(return_value=([], 0))
    monkeypatch.setattr(
        "lcfs.web.api.transaction.repo.paginate_with_window_count",
        paginate_mock,
    )
    sort_orders = [SortOrder(field="transaction_id", direction="asc")]
    conditions = []

    await transaction_repo.get_transactions_paginated(
        0, 10, conditions, sort_orders
    )
    await transaction_repo.get_transactions_paginated(
        0, 10, conditions, sort_orders, test_org_id
    )

    assert conditions == []


@pytest.mark.anyio
async def test_get_visible_statuses_invalid_entity_type(transaction_repo):
    with pytest.raises(DatabaseException):
        await transaction_repo.get_visible_statuses("InvalidEntity")


@pytest.mark.anyio
async def test_get_visible_statuses_for_transferor(dbsession, transaction_repo):
    visible_statuses = await transaction_repo.get_visible_statuses(
        EntityType.Transferor
    )
    expected_statuses = [
        TransferStatusEnum.Draft,
        TransferStatusEnum.Sent,
        TransferStatusEnum.Submitted,
        TransferStatusEnum.Recommended,
        TransferStatusEnum.Recorded,
        TransferStatusEnum.Refused,
        TransferStatusEnum.Declined,
        TransferStatusEnum.Rescinded,
    ]

    # Verify that only the expected statuses are returned for a transferor
    assert set(visible_statuses) == set(
        expected_statuses
    ), "Unexpected statuses returned for transferor"


@pytest.mark.anyio
async def test_get_visible_statuses_for_transferee(dbsession, transaction_repo):
    visible_statuses = await transaction_repo.get_visible_statuses(
        EntityType.Transferee
    )
    expected_statuses = [
        TransferStatusEnum.Sent,
        TransferStatusEnum.Submitted,
        TransferStatusEnum.Recommended,
        TransferStatusEnum.Recorded,
        TransferStatusEnum.Refused,
        TransferStatusEnum.Declined,
        TransferStatusEnum.Rescinded,
    ]
    # Verify that only the expected statuses are returned for a transferee
    assert set(visible_statuses) == set(
        expected_statuses
    ), "Unexpected statuses returned for transferee"


@pytest.mark.anyio
async def test_get_visible_statuses_for_government(dbsession, transaction_repo):
    visible_statuses = await transaction_repo.get_visible_statuses(
        EntityType.Government
    )
    expected_statuses = [
        TransferStatusEnum.Submitted,
        TransferStatusEnum.Recommended,
        TransferStatusEnum.Recorded,
        TransferStatusEnum.Refused,
        TransferStatusEnum.Rescinded,
    ]
    # Verify that only the expected statuses are returned for the government
    assert set(visible_statuses) == set(
        expected_statuses
    ), "Unexpected statuses returned for government"


@pytest.mark.anyio
async def test_reinstate_transaction_reinstates_released(
    dbsession, transaction_repo, mock_transactions
):
    """A transaction released when a superseding report was created goes back
    to Reserved when that superseding report is deleted."""
    await _reserve_four(dbsession)
    await transaction_repo.release_transaction(4, organization_id=test_org_id)

    success = await transaction_repo.reinstate_transaction(4)

    assert success
    updated_transaction = await dbsession.get(Transaction, 4)
    assert updated_transaction.transaction_action == TransactionActionEnum.Reserved


@pytest.mark.anyio
async def test_reinstate_transaction_never_demotes_adjustment(
    dbsession, transaction_repo, mock_transactions
):
    """An Adjustment is a finalized assessment result. Reinstating it to
    Reserved would hide the issued units from every balance calculation."""
    success = await transaction_repo.reinstate_transaction(5)

    assert success is False
    updated_transaction = await dbsession.get(Transaction, 5)
    assert updated_transaction.transaction_action == TransactionActionEnum.Adjustment


@pytest.mark.anyio
async def test_calculate_line_17_transfer_without_effective_date_uses_recorded_date(
    dbsession, transaction_repo
):
    """
    A recorded transfer that never had transaction_effective_date stamped
    (zero-dollar Category D) must be dated by the day it was recorded, not
    treated as an undated historical transaction that hits every period.

    Scenario: 100 units on hand from a historical assessment; a 60-unit
    transfer out recorded on June 10, 2025 with no effective date.
    - 2024 (period ends Mar 31, 2025): transfer is after the period -> 100
    - 2025 (period ends Mar 31, 2026): transfer is inside the period -> 40
    The receiving organization mirrors this: 0 for 2024, 60 for 2025.
    """
    from datetime import datetime, timezone
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )
    from lcfs.db.models.transfer import Transfer, TransferHistory
    from lcfs.db.models import Organization, OrganizationAddress

    from_org_id, to_org_id = 6001, 6002
    for org_id in (from_org_id, to_org_id):
        dbsession.add(
            Organization(
                organization_id=org_id,
                name=f"Test Company {org_id}",
                operating_name=f"Test Co. {org_id}",
                org_address=OrganizationAddress(
                    street_address="123 Null Date St",
                    city="Test City",
                    province_state="Test Province",
                    country="Test Country",
                    postalCode_zipCode="T3ST 6Z1",
                ),
            )
        )

    # Historical credits, no parent entity
    dbsession.add(
        Transaction(
            transaction_id=6001,
            organization_id=from_org_id,
            compliance_units=100,
            transaction_action=TransactionActionEnum.Adjustment,
            create_date=datetime(2023, 6, 1),
            update_date=datetime(2023, 6, 1),
        )
    )
    # Both sides of the transfer, recorded June 10, 2025
    dbsession.add(
        Transaction(
            transaction_id=6002,
            organization_id=from_org_id,
            compliance_units=-60,
            transaction_action=TransactionActionEnum.Adjustment,
            create_date=datetime(2025, 6, 10),
            update_date=datetime(2025, 6, 10),
        )
    )
    dbsession.add(
        Transaction(
            transaction_id=6003,
            organization_id=to_org_id,
            compliance_units=60,
            transaction_action=TransactionActionEnum.Adjustment,
            create_date=datetime(2025, 6, 10),
            update_date=datetime(2025, 6, 10),
        )
    )
    await dbsession.flush()

    transfer = Transfer(
        transfer_id=96001,
        from_organization_id=from_org_id,
        to_organization_id=to_org_id,
        from_transaction_id=6002,
        to_transaction_id=6003,
        agreement_date=datetime(2025, 6, 1),
        transaction_effective_date=None,
        current_status_id=6,  # Recorded
        quantity=60,
        price_per_unit=0,
    )
    dbsession.add(transfer)
    await dbsession.flush()
    dbsession.add(
        TransferHistory(
            transfer_history_id=96001,
            transfer_id=transfer.transfer_id,
            transfer_status_id=6,  # Recorded
            create_date=datetime(2025, 6, 10, 19, 0, tzinfo=timezone.utc),
        )
    )
    await dbsession.commit()

    line_17 = transaction_repo.calculate_line_17_available_balance_for_period

    assert await line_17(from_org_id, 2024) == 100
    assert await line_17(from_org_id, 2025) == 40
    assert await line_17(to_org_id, 2024) == 0
    assert await line_17(to_org_id, 2025) == 60


@pytest.mark.anyio
async def test_calculate_line_17_excludes_transfer_without_any_date(
    dbsession, transaction_repo
):
    """
    A recorded transfer with no transaction_effective_date and no Recorded
    history row has nothing to date it by. It must be left out of every
    period, matching Lines 12/13, rather than counted as an undated historical
    transaction (which would hit every period) or as a future debit.

    Scenario: 100 units on hand from a historical assessment; a 60-unit
    transfer out created June 10, 2025 with no date anywhere.
    Both periods stay at 100 for the sender and 0 for the receiver.
    """
    from datetime import datetime
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )
    from lcfs.db.models.transfer import Transfer
    from lcfs.db.models import Organization, OrganizationAddress

    from_org_id, to_org_id = 6011, 6012
    for org_id in (from_org_id, to_org_id):
        dbsession.add(
            Organization(
                organization_id=org_id,
                name=f"Test Company {org_id}",
                operating_name=f"Test Co. {org_id}",
                org_address=OrganizationAddress(
                    street_address="123 No Date St",
                    city="Test City",
                    province_state="Test Province",
                    country="Test Country",
                    postalCode_zipCode="T3ST 6Z2",
                ),
            )
        )

    # Historical credits, no parent entity
    dbsession.add(
        Transaction(
            transaction_id=6011,
            organization_id=from_org_id,
            compliance_units=100,
            transaction_action=TransactionActionEnum.Adjustment,
            create_date=datetime(2023, 6, 1),
            update_date=datetime(2023, 6, 1),
        )
    )
    # Both sides of the transfer, created June 10, 2025
    dbsession.add(
        Transaction(
            transaction_id=6012,
            organization_id=from_org_id,
            compliance_units=-60,
            transaction_action=TransactionActionEnum.Adjustment,
            create_date=datetime(2025, 6, 10),
            update_date=datetime(2025, 6, 10),
        )
    )
    dbsession.add(
        Transaction(
            transaction_id=6013,
            organization_id=to_org_id,
            compliance_units=60,
            transaction_action=TransactionActionEnum.Adjustment,
            create_date=datetime(2025, 6, 10),
            update_date=datetime(2025, 6, 10),
        )
    )
    await dbsession.flush()

    # No transaction_effective_date and no TransferHistory row
    dbsession.add(
        Transfer(
            transfer_id=96011,
            from_organization_id=from_org_id,
            to_organization_id=to_org_id,
            from_transaction_id=6012,
            to_transaction_id=6013,
            agreement_date=datetime(2025, 6, 1),
            transaction_effective_date=None,
            current_status_id=6,  # Recorded
            quantity=60,
            price_per_unit=0,
        )
    )
    await dbsession.commit()

    line_17 = transaction_repo.calculate_line_17_available_balance_for_period

    assert await line_17(from_org_id, 2024) == 100
    assert await line_17(from_org_id, 2025) == 100
    assert await line_17(to_org_id, 2024) == 0
    assert await line_17(to_org_id, 2025) == 0


@pytest.mark.anyio
async def test_calculate_line_17_counts_transfer_recorded_after_deadline(
    dbsession, transaction_repo
):
    """
    A transfer effective before the March 31 deadline but recorded after it
    belongs to the earlier period: Line 17 places it by effective date, not
    by when its transactions were created. The compliance report reserve is
    capped at Line 17, so these credits can cover a deficit.

    Scenario: 100 units on hand from a historical assessment; a 60-unit
    transfer effective March 20, 2025 and recorded April 15, 2025.
    - 2024 (period ends Mar 31, 2025): the transfer counts -> 40 / 60
    """
    from datetime import datetime
    from lcfs.db.models.transaction.Transaction import (
        Transaction,
        TransactionActionEnum,
    )
    from lcfs.db.models.transfer import Transfer
    from lcfs.db.models import Organization, OrganizationAddress

    from_org_id, to_org_id = 6021, 6022
    for org_id in (from_org_id, to_org_id):
        dbsession.add(
            Organization(
                organization_id=org_id,
                name=f"Test Company {org_id}",
                operating_name=f"Test Co. {org_id}",
                org_address=OrganizationAddress(
                    street_address="123 Backdated St",
                    city="Test City",
                    province_state="Test Province",
                    country="Test Country",
                    postalCode_zipCode="T3ST 6Z3",
                ),
            )
        )

    # Historical credits, no parent entity
    dbsession.add(
        Transaction(
            transaction_id=6021,
            organization_id=from_org_id,
            compliance_units=100,
            transaction_action=TransactionActionEnum.Adjustment,
            create_date=datetime(2023, 6, 1),
            update_date=datetime(2023, 6, 1),
        )
    )
    # Both sides of the transfer, created when it was recorded on April 15, 2025
    dbsession.add(
        Transaction(
            transaction_id=6022,
            organization_id=from_org_id,
            compliance_units=-60,
            transaction_action=TransactionActionEnum.Adjustment,
            create_date=datetime(2025, 4, 15),
            update_date=datetime(2025, 4, 15),
        )
    )
    dbsession.add(
        Transaction(
            transaction_id=6023,
            organization_id=to_org_id,
            compliance_units=60,
            transaction_action=TransactionActionEnum.Adjustment,
            create_date=datetime(2025, 4, 15),
            update_date=datetime(2025, 4, 15),
        )
    )
    await dbsession.flush()

    dbsession.add(
        Transfer(
            transfer_id=96021,
            from_organization_id=from_org_id,
            to_organization_id=to_org_id,
            from_transaction_id=6022,
            to_transaction_id=6023,
            agreement_date=datetime(2025, 3, 20),
            transaction_effective_date=datetime(2025, 3, 20),
            current_status_id=6,  # Recorded
            quantity=60,
            price_per_unit=10,
        )
    )
    await dbsession.commit()

    line_17 = transaction_repo.calculate_line_17_available_balance_for_period

    assert await line_17(from_org_id, 2024) == 40
    assert await line_17(to_org_id, 2024) == 60


@pytest.mark.anyio
async def test_get_transfer_export_details(
    dbsession, transaction_repo, mock_transactions
):
    a1_transfer = Transfer(
        from_organization_id=test_org_id,
        to_organization_id=test_org_2_id,
        agreement_date=datetime(2026, 3, 2),
        price_per_unit=2.0,
        quantity=20,
        transfer_category_id=1,
        is_a1_category=True,
        current_status_id=6,
    )
    undated_transfer = Transfer(
        from_organization_id=test_org_id,
        to_organization_id=test_org_2_id,
        price_per_unit=2.0,
        quantity=20,
        current_status_id=6,
    )
    dbsession.add_all([a1_transfer, undated_transfer])
    await dbsession.flush()

    details = await transaction_repo.get_transfer_export_details(
        [a1_transfer.transfer_id, undated_transfer.transfer_id]
    )

    # Only the requested transfers, not the others in mock_transactions
    assert set(details) == {a1_transfer.transfer_id, undated_transfer.transfer_id}
    assert details[a1_transfer.transfer_id].agreement_date == datetime(2026, 3, 2)
    assert details[a1_transfer.transfer_id].is_a1_category is True
    assert details[undated_transfer.transfer_id].agreement_date is None
    assert details[undated_transfer.transfer_id].is_a1_category is False


@pytest.mark.anyio
async def test_get_transfer_export_details_without_transfers(transaction_repo):
    assert await transaction_repo.get_transfer_export_details([]) == {}
