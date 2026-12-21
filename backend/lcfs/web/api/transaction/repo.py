# transactions/repo.py
import zoneinfo

import structlog
from datetime import datetime
from enum import Enum
from typing import List, Optional

from fastapi import Depends
from sqlalchemy import (
    exists,
    select,
    update,
    func,
    desc,
    asc,
    and_,
    case,
    or_,
    extract,
    delete,
    join,
    Date,
)
from sqlalchemy.orm import aliased
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models import ComplianceReport
from lcfs.db.models.transaction.Transaction import Transaction, TransactionActionEnum
from lcfs.db.models.transaction.TransactionStatusView import TransactionStatusView
from lcfs.db.models.transaction.TransactionView import TransactionView
from lcfs.db.models.transfer import TransferHistory
from lcfs.db.models.transfer.TransferStatus import TransferStatus
from lcfs.db.models.transfer.Transfer import Transfer
from lcfs.db.models.admin_adjustment.AdminAdjustment import AdminAdjustment
from lcfs.db.models.initiative_agreement.InitiativeAgreement import InitiativeAgreement
from lcfs.db.models.compliance.ComplianceReportStatus import (
    ComplianceReportStatus,
    ComplianceReportStatusEnum,
)
from lcfs.db.models.compliance.ComplianceReport import ComplianceReport
from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
from lcfs.web.core.decorators import repo_handler
from lcfs.web.api.base import paginate_with_window_count, resolve_column

class EntityType(Enum):
    Government = "Government"
    Transferor = "Transferor"
    Transferee = "Transferee"


logger = structlog.get_logger(__name__)

# First key of the two-key advisory lock that serializes one organization's
# balance changes; the second key is the organization ID. Two-key advisory
# locks never collide with the single-key ones the scheduled jobs take.
BALANCE_LOCK_NAMESPACE = 1001

# Columns the transactions grid may filter and sort on; the view also carries
# party comments and organization ids that must not be probed.
TRANSACTION_LIST_FIELDS = {
    "status",
    "transaction_id",
    "compliance_period",
    "transaction_type",
    "from_organization",
    "to_organization",
    "quantity",
    "price_per_unit",
    "create_date",
    "update_date",
}


class TransactionRepository:
    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    @repo_handler
    async def lock_organization_balance(self, organization_id: int) -> None:
        """Hold the organization's balance lock until the transaction ends.

        Every read-balance-then-write sequence for one organization takes
        this first, so two requests cannot both spend the same available
        units. The lock is released on commit or rollback.
        """
        await self.db.execute(
            select(func.pg_advisory_xact_lock(BALANCE_LOCK_NAMESPACE, organization_id))
        )

    @repo_handler
    async def get_transactions_paginated(
        self,
        offset: int,
        limit: Optional[int] = None,
        conditions: Optional[list] = None,
        sort_orders: Optional[list] = None,
        organization_id: Optional[int] = None,
    ):
        """
        Fetches paginated, filtered, and sorted transactions.
        Adjusts visibility based on the requester's role: transferor, transferee, or government.

        Args:
            offset (int): Pagination offset.
            limit (int): Pagination limit.
            conditions (list): Filtering conditions.
            sort_orders (list): Sorting orders.
            organization_id (int, optional): ID of the requesting organization; determines visibility rules. Defaults to government view if None.

        Returns:
            A tuple of (list of TransactionView instances, total count).
        """
        query_conditions = list(conditions or [])
        sort_orders = sort_orders or []

        # Base condition for transaction type "Transfer"
        transfer_type_condition = TransactionView.transaction_type == "Transfer"

        if organization_id is not None:
            # Fetch visible statuses for both roles for "Transfer" transactions
            visible_statuses_transferor = await self.get_visible_statuses(
                EntityType.Transferor
            )
            visible_statuses_transferee = await self.get_visible_statuses(
                EntityType.Transferee
            )

            # Construct role-specific conditions, applying them only to "Transfer" transactions
            transferor_condition = and_(
                transfer_type_condition,
                TransactionView.from_organization_id == organization_id,
                TransactionView.status.in_(
                    [status.value for status in visible_statuses_transferor]
                ),
            )
            transferee_condition = and_(
                transfer_type_condition,
                TransactionView.to_organization_id == organization_id,
                TransactionView.status.in_(
                    [status.value for status in visible_statuses_transferee]
                ),
            )

            # Conditions for non-transfer transactions, only settled ones for
            # suppliers. "Recorded" covers legacy (standalone) transactions and
            # aggregator issuances, which are settled on arrival and would
            # otherwise be missing from a supplier's view entirely (#4809).
            non_transfer_condition = and_(
                TransactionView.transaction_type != "Transfer",
                TransactionView.to_organization_id == organization_id,
                TransactionView.status.in_(["Approved", "Assessed", "Recorded"]),
            )

            # Combine conditions since an organization can be both transferor and transferee, or neither for non-"Transfer" transactions
            combined_role_condition = or_(
                transferor_condition, transferee_condition, non_transfer_condition
            )
            query_conditions.append(combined_role_condition)
        else:
            # Government view should see all non-transfer transactions regardless of status
            gov_transfer_condition = and_(
                transfer_type_condition,
                TransactionView.status.in_(
                    [
                        status.value
                        for status in await self.get_visible_statuses(
                            EntityType.Government
                        )
                    ]
                ),
                # Add condition for rescinded transfers
                or_(
                    TransactionView.status != "Rescinded",
                    and_(
                        TransactionView.status == "Rescinded",
                        exists()
                        .select_from(
                            join(
                                TransferHistory,
                                TransferStatus,
                                TransferHistory.transfer_status_id
                                == TransferStatus.transfer_status_id,
                            )
                        )
                        .where(
                            and_(
                                TransferHistory.transfer_id
                                == TransactionView.transaction_id,
                                TransferStatus.status == "Submitted",
                                TransferHistory.create_date
                                < TransactionView.update_date,
                            )
                        ),
                    ),
                ),
            )
            gov_non_transfer_condition = TransactionView.transaction_type != "Transfer"

            query_conditions.append(
                or_(gov_transfer_condition, gov_non_transfer_condition)
            )

        query = select(TransactionView).where(and_(*query_conditions))

        # Apply sorting
        for order in sort_orders:
            direction = asc if order.direction == "asc" else desc

            # Special handling for transaction_id sorting to sort by type first, then by id
            if order.field == "transaction_id":
                query = query.order_by(
                    direction(TransactionView.transaction_type),
                    direction(TransactionView.transaction_id),
                )
            elif order.field in TRANSACTION_LIST_FIELDS:
                column = resolve_column(TransactionView, order.field)
                if column is not None:
                    query = query.order_by(direction(column))

        transactions, total_count = await paginate_with_window_count(
            self.db, query, offset, limit
        )
        return transactions, total_count

    @repo_handler
    async def get_transfer_export_details(self, transfer_ids: List[int]) -> dict:
        """
        Agreement date and A1 flag for the given transfers, keyed by transfer_id.

        mv_transaction_aggregate carries neither, so the transactions export
        reads them from the transfer table for the transfers it includes.
        """
        if not transfer_ids:
            return {}

        result = await self.db.execute(
            select(
                Transfer.transfer_id,
                Transfer.agreement_date,
                Transfer.is_a1_category,
            ).where(Transfer.transfer_id.in_(transfer_ids))
        )
        return {row.transfer_id: row for row in result.all()}

    @repo_handler
    async def get_transaction_by_id(self, transaction_id: int) -> Transaction:
        """
        Retrieves a transaction by its ID.

        Args:
            transaction_id (int): The ID of the transaction to retrieve.

        Returns:
            Transaction: The transaction view object.
        """
        query = select(Transaction).where(Transaction.transaction_id == transaction_id)
        result = await self.db.execute(query)
        return result.scalar_one()

    @repo_handler
    async def get_transaction_statuses(self) -> List[TransactionStatusView]:
        """
        Get all available statuses for transactions from the database.

        Returns:
            List[TransactionStatusView]: A list of TransactionStatusView objects containing the basic transaction status details.
        """
        query = (
            select(TransactionStatusView)
            .distinct(TransactionStatusView.status)
            .order_by(asc(TransactionStatusView.status))
        )
        status_results = await self.db.execute(query)
        return status_results.scalars().all()

    @repo_handler
    async def calculate_total_balance(self, organization_id: int):
        """
        Calculate the total balance for a specific organization based on adjustments.

        This method computes the sum of compliance units for all transactions marked as adjustments for the given organization.

        Args:
            organization_id (int): The ID of the organization for which to calculate the total balance.

        Returns:
            int: The total balance of compliance units as adjustments for the specified organization. Returns 0 if no balance is calculated.
        """
        total_balance = await self.db.scalar(
            select(
                func.sum(
                    case(
                        (
                            Transaction.transaction_action
                            == TransactionActionEnum.Adjustment,
                            Transaction.compliance_units,
                        ),
                        else_=0,
                    )
                ).label("total_balance")
            ).where(Transaction.organization_id == organization_id)
        )
        return total_balance or 0

    @repo_handler
    async def calculate_reserved_balance(self, organization_id: int):
        """
        Calculate the reserved balance for a specific organization.

        Args:
            organization_id (int): The ID of the organization for which to calculate the reserved balance.

        Returns:
            int: The reserved balance of compliance units for the specified organization. Returns 0 if no balance is calculated.
        """
        reserved_balance = await self.db.scalar(
            select(
                func.abs(
                    func.sum(
                        case(
                            (
                                and_(
                                    Transaction.transaction_action
                                    == TransactionActionEnum.Reserved,
                                    Transaction.compliance_units < 0,
                                ),
                                Transaction.compliance_units,
                            ),
                            else_=0,
                        )
                    )
                ).label("reserved_balance")
            ).where(Transaction.organization_id == organization_id)
        )
        return reserved_balance or 0

    @repo_handler
    async def calculate_available_balance(self, organization_id: int):
        """
        Calculate the available balance for a specific organization.

        Args:
            organization_id (int): The ID of the organization for which to calculate the available balance.

        Returns:
            int: The available balance of compliance units for the specified organization. Returns 0 if no balance is calculated.
        """
        available_balance = await self.db.scalar(
            select(
                (
                    func.sum(
                        case(
                            (
                                Transaction.transaction_action
                                == TransactionActionEnum.Adjustment,
                                Transaction.compliance_units,
                            ),
                            else_=0,
                        )
                    )
                    + func.sum(
                        case(
                            (
                                and_(
                                    Transaction.transaction_action
                                    == TransactionActionEnum.Reserved,
                                    Transaction.compliance_units < 0,
                                ),
                                Transaction.compliance_units,
                            ),
                            else_=0,
                        )
                    )
                ).label("available_balance")
            ).where(Transaction.organization_id == organization_id)
        )
        return available_balance or 0

    @staticmethod
    def _transfer_effective_date(transfer):
        """
        Effective date of a transfer for period-cutoff comparisons.

        Some recorded transfers (zero-dollar Category D, whose category is
        assigned before the director records them) never had
        transaction_effective_date stamped. Without a date the transfer is
        indistinguishable from an undated historical transaction and gets
        counted in every period's Line 17, even periods that ended before it
        was recorded. Fall back to the Pacific date the transfer was recorded,
        mirroring ComplianceReportSummaryRepository (Lines 12/13).

        `transfer` may be the Transfer model or an alias of it.
        """
        recorded_date = (
            select(func.min(TransferHistory.create_date))
            .where(
                TransferHistory.transfer_id == transfer.transfer_id,
                TransferHistory.transfer_status_id == 6,  # Recorded
            )
            .correlate(transfer)
            .scalar_subquery()
        )
        return func.coalesce(
            transfer.transaction_effective_date,
            func.cast(func.timezone("America/Vancouver", recorded_date), Date),
        )

    @repo_handler
    async def calculate_line_17_available_balance_for_period(
        self, organization_id: int, compliance_period: int
    ):
        """
        Calculate the available balance for Line 17 using the specific period end formula.

        This formula includes:
        - validations or compliance unit balance changes from assessments listed with compliance period or prior,
          AND assessed (transaction finalized) on or before the compliance period end date.
          Uses update_date (not create_date) since transactions may be created as Reserved
          before the final assessment converts them to Adjustment.
        - minus reductions listed with compliance period or prior
        - plus compliance units purchased through credit transfers with effective date on or before end of compliance period
        - minus compliance units sold through credit transfer with effective date on or before end of compliance period
        - plus compliance units issued under IA/P3A with effective date on or before end of compliance period
        - plus/minus admin adjustments with effective date on or before end of compliance period
        - minus all future debits (such as transfers or reductions)

        Args:
            organization_id (int): The ID of the organization
            compliance_period (int): The compliance period year

        Returns:
            int: The available balance for Line 17
        """
        vancouver_timezone = zoneinfo.ZoneInfo("America/Vancouver")
        compliance_period_end = datetime.strptime(
            f"{str(compliance_period + 1)}-03-31", "%Y-%m-%d"
        )
        compliance_period_end_local = compliance_period_end.replace(
            hour=23, minute=59, second=59, microsecond=999999, tzinfo=vancouver_timezone
        )

        # Query all transactions for this organization, joining with parent entities to check effective dates
        # This approach ensures we count each transaction only once based on its parent entity's effective date
        TransferTo = aliased(Transfer)

        transactions_query = (
            select(
                Transaction.transaction_id,
                Transaction.compliance_units,
                Transaction.create_date,
                Transaction.update_date,
                # Check if transaction is from a compliance report
                ComplianceReport.compliance_report_id.isnot(None).label(
                    "is_compliance_report"
                ),
                # Get the compliance period year for the report
                CompliancePeriod.description.label("report_compliance_period"),
                # Check if transaction is from a transfer (as sender)
                case(
                    (
                        Transfer.from_transaction_id.isnot(None),
                        self._transfer_effective_date(Transfer),
                    ),
                    else_=None,
                ).label("transfer_from_effective_date"),
                # Check if transaction is from a transfer (as receiver)
                case(
                    (
                        TransferTo.to_transaction_id.isnot(None),
                        self._transfer_effective_date(TransferTo),
                    ),
                    else_=None,
                ).label("transfer_to_effective_date"),
                # Check if transaction is from an initiative agreement
                case(
                    (
                        InitiativeAgreement.transaction_id.isnot(None),
                        InitiativeAgreement.transaction_effective_date,
                    ),
                    else_=None,
                ).label("ia_effective_date"),
                # Check if transaction is from an admin adjustment
                case(
                    (
                        AdminAdjustment.transaction_id.isnot(None),
                        AdminAdjustment.transaction_effective_date,
                    ),
                    else_=None,
                ).label("admin_effective_date"),
                # Linked transfer ids, so a transfer with no usable date can
                # be told apart from a transaction with no parent at all
                Transfer.transfer_id.label("transfer_from_id"),
                TransferTo.transfer_id.label("transfer_to_id"),
                # Include status checks
                Transfer.current_status_id.label("transfer_from_status"),
                TransferTo.current_status_id.label("transfer_to_status"),
                InitiativeAgreement.current_status_id.label("ia_status"),
                AdminAdjustment.current_status_id.label("admin_status"),
                ComplianceReportStatus.status.label("compliance_status"),
            )
            .select_from(Transaction)
            # Left join to compliance reports
            .outerjoin(
                ComplianceReport,
                Transaction.transaction_id == ComplianceReport.transaction_id,
            )
            .outerjoin(
                ComplianceReportStatus,
                ComplianceReport.current_status_id
                == ComplianceReportStatus.compliance_report_status_id,
            )
            # Left join to compliance period to get the period year
            .outerjoin(
                CompliancePeriod,
                ComplianceReport.compliance_period_id
                == CompliancePeriod.compliance_period_id,
            )
            # Left join to transfers (as sender)
            .outerjoin(
                Transfer,
                and_(
                    Transaction.transaction_id == Transfer.from_transaction_id,
                    Transfer.from_organization_id == organization_id,
                ),
            )
            # Left join to transfers (as receiver) - using aliased Transfer
            .outerjoin(
                TransferTo,
                and_(
                    Transaction.transaction_id == TransferTo.to_transaction_id,
                    TransferTo.to_organization_id == organization_id,
                ),
            )
            # Left join to initiative agreements
            .outerjoin(
                InitiativeAgreement,
                and_(
                    Transaction.transaction_id == InitiativeAgreement.transaction_id,
                    InitiativeAgreement.to_organization_id == organization_id,
                ),
            )
            # Left join to admin adjustments
            .outerjoin(
                AdminAdjustment,
                and_(
                    Transaction.transaction_id == AdminAdjustment.transaction_id,
                    AdminAdjustment.to_organization_id == organization_id,
                ),
            )
            .where(
                and_(
                    Transaction.organization_id == organization_id,
                    Transaction.transaction_action == TransactionActionEnum.Adjustment,
                )
            )
        )

        # Execute query and process results
        result = await self.db.execute(transactions_query)

        past_balance = 0
        future_negative = 0

        for row in result:
            transaction_id = row.transaction_id
            compliance_units = row.compliance_units
            # update_date reflects when the transaction was last modified.
            # For compliance report transactions, this is when the transaction
            # action was changed to Adjustment (i.e., the assessment time),
            # which may differ from create_date if the transaction was initially
            # created as Reserved during an earlier pipeline step.
            update_date = row.update_date

            # A transfer with neither an effective date nor a Recorded history
            # row can't be placed in any period. Leave it out entirely, as
            # Lines 12/13 do, instead of letting it fall through to the
            # undated historical branch below and count in every period.
            if (
                row.transfer_from_id is not None
                and row.transfer_from_effective_date is None
            ) or (
                row.transfer_to_id is not None
                and row.transfer_to_effective_date is None
            ):
                continue

            # Determine if this transaction should be counted as past or future
            count_as_past = False

            # 1. Compliance report transactions
            if (
                row.is_compliance_report
                and row.compliance_status
                in (ComplianceReportStatusEnum.Assessed, ComplianceReportStatusEnum.Exempted)
            ):
                # For compliance reports, check BOTH:
                # a) The report's compliance period is <= the target period, AND
                # b) The transaction was assessed on or before the compliance
                #    period end date (March 31, year+1).
                # We use update_date (not create_date) because transactions may
                # be created as Reserved before assessment. update_date reflects
                # when the transaction was finalized (Reserved → Adjustment).
                # Credits from assessments after the deadline were not available
                # during the compliance period and must be excluded.
                if row.report_compliance_period is not None:
                    report_period_year = int(row.report_compliance_period)
                    if (
                        report_period_year <= compliance_period
                        and update_date <= compliance_period_end_local
                    ):
                        count_as_past = True
                else:
                    # Fallback for historical data without period info
                    if update_date <= compliance_period_end_local:
                        count_as_past = True

            # 2. Transfer transactions (from)
            elif (
                row.transfer_from_effective_date is not None
                and row.transfer_from_status == 6
            ):  # Recorded
                # Convert to date for comparison if it's a datetime
                transfer_date = row.transfer_from_effective_date
                if hasattr(transfer_date, "date"):
                    transfer_date = transfer_date.date()
                if transfer_date <= compliance_period_end_local.date():
                    count_as_past = True

            # 3. Transfer transactions (to)
            elif (
                row.transfer_to_effective_date is not None
                and row.transfer_to_status == 6
            ):  # Recorded
                # Convert to date for comparison if it's a datetime
                transfer_date = row.transfer_to_effective_date
                if hasattr(transfer_date, "date"):
                    transfer_date = transfer_date.date()
                if transfer_date <= compliance_period_end_local.date():
                    count_as_past = True

            # 4. Initiative agreement transactions
            elif row.ia_effective_date is not None and row.ia_status == 3:  # Approved
                # Convert to date for comparison if it's a datetime
                ia_date = row.ia_effective_date
                if hasattr(ia_date, "date"):
                    ia_date = ia_date.date()
                if ia_date <= compliance_period_end_local.date():
                    count_as_past = True

            # 5. Admin adjustment transactions
            elif (
                row.admin_effective_date is not None and row.admin_status == 3
            ):  # Approved
                # Convert to date for comparison if it's a datetime
                admin_date = row.admin_effective_date
                if hasattr(admin_date, "date"):
                    admin_date = admin_date.date()
                if admin_date <= compliance_period_end_local.date():
                    count_as_past = True
            # 6. Transactions not linked to any parent entity (Historical reports)
            elif (
                row.admin_effective_date is None
                and row.ia_effective_date is None
                and row.transfer_from_effective_date is None
                and row.transfer_to_effective_date is None
                and not row.is_compliance_report
            ):
                # If the transaction is not linked to any parent entity, consider it as historical reports that aren't in the system yet
                count_as_past = True

            # Apply the transaction to the appropriate balance
            if count_as_past:
                past_balance += compliance_units
            elif compliance_units < 0:
                # Any finalized debit that did not land in the past balance is a
                # future debit and still reduces the available balance (FIFO).
                # Do not gate this on create_date: a compliance report reduction
                # is created as Reserved at submission and only flips to
                # Adjustment at assessment, so a supplemental submitted before
                # the deadline but assessed after it would otherwise be dropped
                # from both branches. Only skip it when its parent entity has a
                # future effective date.
                is_future_debit = True

                # Check if this transaction belongs to a transfer with future effective date
                if row.transfer_from_effective_date is not None:
                    transfer_date = row.transfer_from_effective_date
                    if hasattr(transfer_date, "date"):
                        transfer_date = transfer_date.date()
                    if transfer_date > compliance_period_end_local.date():
                        is_future_debit = False

                if row.transfer_to_effective_date is not None:
                    transfer_date = row.transfer_to_effective_date
                    if hasattr(transfer_date, "date"):
                        transfer_date = transfer_date.date()
                    if transfer_date > compliance_period_end_local.date():
                        is_future_debit = False

                # Check if this transaction belongs to an IA with future effective date
                if row.ia_effective_date is not None:
                    ia_date = row.ia_effective_date
                    if hasattr(ia_date, "date"):
                        ia_date = ia_date.date()
                    if ia_date > compliance_period_end_local.date():
                        is_future_debit = False

                # Check if this transaction belongs to an admin adjustment with future effective date
                if row.admin_effective_date is not None:
                    admin_date = row.admin_effective_date
                    if hasattr(admin_date, "date"):
                        admin_date = admin_date.date()
                    if admin_date > compliance_period_end_local.date():
                        is_future_debit = False

                if is_future_debit:
                    future_negative += compliance_units

        # Calculate the available balance
        available_balance = past_balance - abs(future_negative)

        # Return the balance, ensuring it doesn't go below zero
        return max(available_balance, 0)

    @repo_handler
    async def get_group_adjustments_excluded_from_line_17(
        self,
        compliance_report_group_uuid: str,
        organization_id: int,
        exclude_report_id: int,
        compliance_period: int,
    ) -> int:
        """
        Sum positive Adjustment transactions that are linked to other compliance
        reports in the same report group but are excluded from the Line 17
        available balance because their transaction was finalized
        (Reserved -> Adjustment) after the compliance period end date
        (March 31, year + 1). Negative adjustments are not included: Line 17
        already subtracts every finalized debit regardless of timing.

        These represent compliance units the organization actually holds from
        prior assessments that Line 17 does not capture because of the period-
        end cutoff. They must be added back when deriving Line 21/22 so the
        summary reflects the organization's true remaining balance.
        """
        vancouver_timezone = zoneinfo.ZoneInfo("America/Vancouver")
        compliance_period_end_local = datetime.strptime(
            f"{str(compliance_period + 1)}-03-31", "%Y-%m-%d"
        ).replace(
            hour=23,
            minute=59,
            second=59,
            microsecond=999999,
            tzinfo=vancouver_timezone,
        )

        distinct_transactions = (
            select(Transaction.transaction_id, Transaction.compliance_units)
            .select_from(Transaction)
            .join(
                ComplianceReport,
                Transaction.transaction_id == ComplianceReport.transaction_id,
            )
            .where(
                and_(
                    ComplianceReport.compliance_report_group_uuid
                    == compliance_report_group_uuid,
                    ComplianceReport.compliance_report_id != exclude_report_id,
                    Transaction.organization_id == organization_id,
                    Transaction.transaction_action
                    == TransactionActionEnum.Adjustment,
                    Transaction.update_date > compliance_period_end_local,
                    # Only credits are ever excluded from Line 17 by the
                    # cutoff; post-deadline debits are already subtracted
                    # there as future debits, so adding them back here would
                    # double-count the reduction.
                    Transaction.compliance_units > 0,
                )
            )
            .group_by(Transaction.transaction_id, Transaction.compliance_units)
            .subquery()
        )

        result = await self.db.scalar(
            select(func.coalesce(func.sum(distinct_transactions.c.compliance_units), 0))
        )
        return int(result or 0)

    @repo_handler
    async def get_prior_group_adjustments_excluded_from_line_17(
        self,
        compliance_report_group_uuid: str,
        organization_id: int,
        exclude_report_id: int,
        compliance_period: int,
        before_version: int,
    ) -> int:
        """
        Sum post-deadline positive Adjustment transactions in the same report
        group from versions before the current report.

        This is the locked-summary counterpart to
        get_group_adjustments_excluded_from_line_17, with an explicit version
        ceiling so later assessed supplementals are not pulled backward into an
        earlier report's Line 22.
        """
        vancouver_timezone = zoneinfo.ZoneInfo("America/Vancouver")
        compliance_period_end_local = datetime.strptime(
            f"{str(compliance_period + 1)}-03-31", "%Y-%m-%d"
        ).replace(
            hour=23,
            minute=59,
            second=59,
            microsecond=999999,
            tzinfo=vancouver_timezone,
        )

        distinct_transactions = (
            select(Transaction.transaction_id, Transaction.compliance_units)
            .select_from(Transaction)
            .join(
                ComplianceReport,
                Transaction.transaction_id == ComplianceReport.transaction_id,
            )
            .where(
                and_(
                    ComplianceReport.compliance_report_group_uuid
                    == compliance_report_group_uuid,
                    ComplianceReport.compliance_report_id != exclude_report_id,
                    ComplianceReport.version < before_version,
                    Transaction.organization_id == organization_id,
                    Transaction.transaction_action
                    == TransactionActionEnum.Adjustment,
                    Transaction.update_date > compliance_period_end_local,
                    # Only credits are ever excluded from Line 17 by the
                    # cutoff; post-deadline debits are already subtracted
                    # there as future debits, so adding them back here would
                    # double-count the reduction.
                    Transaction.compliance_units > 0,
                )
            )
            .group_by(Transaction.transaction_id, Transaction.compliance_units)
            .subquery()
        )

        result = await self.db.scalar(
            select(func.coalesce(func.sum(distinct_transactions.c.compliance_units), 0))
        )
        return int(result or 0)

    @repo_handler
    async def create_transaction(
        self,
        transaction_action: TransactionActionEnum,
        compliance_units: int,
        organization_id: int,
    ) -> Transaction:
        """
        Creates and saves a new transaction to the database.

        Args:
            transaction_action (TransactionActionEnum): The type of action the transaction represents (e.g., Adjustment, Reserved, Released).
            compliance_units (int): The number of compliance units involved in the transaction.
            organization_id (int): The ID of the organization related to this transaction.

        Returns:
            Transaction: The newly created and saved transaction with its unique ID.
        """
        new_transaction = Transaction(
            transaction_action=transaction_action,
            compliance_units=compliance_units,
            organization_id=organization_id,
        )
        self.db.add(new_transaction)
        await self.db.flush()
        await self.db.refresh(new_transaction, ["organization"])
        return new_transaction

    @repo_handler
    async def get_reserved_transaction_by_id(
        self, transaction_id: int
    ) -> "Transaction | None":
        """Fetch a Reserved transaction by id, or None if it does not exist
        or is not currently in Reserved state.

        Used as the source of truth for the duplicate-submission idempotency
        guard: when a compliance report claims a `transaction_id`, this
        confirms (against the DB, not a stale ORM relationship) that it
        points at a live Reserved row that should be updated rather than
        replaced.
        """
        if not transaction_id:
            return None
        result = await self.db.execute(
            select(Transaction).where(
                Transaction.transaction_id == transaction_id,
                Transaction.transaction_action == TransactionActionEnum.Reserved,
            )
        )
        return result.scalar_one_or_none()

    @repo_handler
    async def reserve_transaction(self, transaction_id: int) -> bool:
        """
        Attempt to reserve a transaction by updating its transaction_action to Reserved.

        Args:
            transaction_id (int): The ID of the transaction to reserve.

        Returns:
            bool: True if the action was successfully applied, False otherwise.
        """
        result = await self.db.execute(
            update(Transaction)
            .where(Transaction.transaction_id == transaction_id)
            .values(transaction_action=TransactionActionEnum.Reserved)
        )
        # Check if the update statement affected any rows
        return result.rowcount > 0

    @repo_handler
    async def release_transaction(
        self, transaction_id: int, *, organization_id: int
    ) -> bool:
        """
        Attempt to release a transaction by updating its transaction_action to Released.

        Only a Reserved transaction of the given organization is released. A
        confirmed (Adjustment) one has already moved units, and releasing it
        would hand them back.

        Args:
            transaction_id (int): The ID of the transaction to release.
            organization_id (int): The organization the reservation belongs to.

        Returns:
            bool: True if the action was successfully applied, False otherwise.
        """
        result = await self.db.execute(
            update(Transaction)
            .where(
                Transaction.transaction_id == transaction_id,
                Transaction.organization_id == organization_id,
                Transaction.transaction_action == TransactionActionEnum.Reserved,
            )
            .values(transaction_action=TransactionActionEnum.Released)
        )
        # Check if the update statement affected any rows
        return result.rowcount == 1

    @repo_handler
    async def confirm_transaction(
        self, transaction_id: int, *, organization_id: int
    ) -> bool:
        """
        Attempt to confirm a transaction by updating its transaction_action to Adjustment.

        Only a Reserved transaction of the given organization is confirmed,
        so a transfer cannot be recorded twice against the same reservation,
        or against another organization's.

        Args:
            transaction_id (int): The ID of the transaction to confirm.
            organization_id (int): The organization the reservation belongs to.

        Returns:
            bool: True if the action was successfully applied, False otherwise.
        """
        # Execute the update statement
        result = await self.db.execute(
            update(Transaction)
            .where(
                Transaction.transaction_id == transaction_id,
                Transaction.organization_id == organization_id,
                Transaction.transaction_action == TransactionActionEnum.Reserved,
            )
            .values(
                transaction_action=TransactionActionEnum.Adjustment,
            )
        )
        # Commit the update to make it permanent
        # await self.db.commit()

        # Check if the update statement affected any rows
        if result.rowcount == 1:
            # Retrieve the updated transaction instance
            query = select(Transaction).where(
                Transaction.transaction_id == transaction_id
            )
            updated_transaction = await self.db.scalar(query)

            # If the transaction is found, refresh it and return True
            if updated_transaction:
                await self.db.refresh(updated_transaction)
                # await self.db.refresh(updated_transaction.organization)
                return True
        # If no rows were affected or transaction could not be retrieved, return False
        return False

    @repo_handler
    async def reinstate_transaction(self, transaction_id: int) -> bool:
        """
        Sets a Released transaction's action back to 'Reserved'. This is used
        when a superseding report is deleted, putting the previous report back
        in play.

        Only a Released transaction is reinstated. An Adjustment is a finalized
        assessment result and must never be demoted to Reserved: positive
        Reserved units are invisible to every balance calculation, so the
        organization would silently lose the issued units.
        """
        transaction = await self.get_transaction_by_id(transaction_id)
        if (
            not transaction
            or transaction.transaction_action != TransactionActionEnum.Released
        ):
            return False
        transaction.transaction_action = TransactionActionEnum.Reserved
        self.db.add(transaction)
        await self.db.flush()
        return True

    @repo_handler
    async def get_visible_statuses(self, entity_type: EntityType) -> List[str]:
        """
        Fetches transaction statuses visible to the specified entity type.

        Args:
            entity_type (EntityType): The entity type (transferor, transferee, government).

        Returns:
            List[str]: Visible status strings for the entity.

        Raises:
            ValueError: For invalid entity type.
        """
        # Map entity types to their corresponding conditions
        conditions = {
            EntityType.Transferor: TransferStatus.visible_to_transferor.is_(True),
            EntityType.Transferee: TransferStatus.visible_to_transferee.is_(True),
            EntityType.Government: TransferStatus.visible_to_government.is_(True),
        }

        # Fetch the condition for the given entity type
        condition = conditions.get(entity_type)

        # Ensure a valid entity type was provided
        if condition is None:
            raise Exception(f"Invalid entity type: {entity_type}")

        query = select(TransferStatus.status).where(condition)
        result = await self.db.execute(query)

        # Directly fetching string representations of the statuses
        return [status[0] for status in result.fetchall()]

    @repo_handler
    async def get_transaction_start_year(self):
        """
        Returns the year of the oldest transaction in the system

        Returns:
            oldest_year (int): the year of the oldest transaction in the system
        """

        oldest_year = await self.db.scalar(
            select(extract("year", Transaction.create_date).label("year"))
            .order_by(Transaction.create_date.asc())
            .limit(1)
        )

        return oldest_year

    @repo_handler
    async def delete_reserved_transaction(
        self, transaction_id, attached_report_id
    ) -> bool:
        """Detach and delete a report's transaction, only while it is Reserved.

        A Released or confirmed (Adjustment) transaction is a ledger record,
        not a working reservation, and stays. Returns whether it was deleted.
        """
        report_transaction_id = await self.db.scalar(
            select(ComplianceReport.transaction_id)
            .where(ComplianceReport.compliance_report_id == attached_report_id)
            .with_for_update()
        )
        if report_transaction_id != transaction_id:
            return False
        transaction = await self.db.scalar(
            select(Transaction)
            .where(
                Transaction.transaction_id == transaction_id,
                Transaction.transaction_action == TransactionActionEnum.Reserved,
                exists().where(
                    ComplianceReport.compliance_report_id == attached_report_id,
                    ComplianceReport.transaction_id == Transaction.transaction_id,
                ),
            )
            .with_for_update()
        )
        if transaction is None:
            return False
        detached = await self.db.execute(
            update(ComplianceReport)
            .where(ComplianceReport.compliance_report_id == attached_report_id,
                   ComplianceReport.transaction_id == transaction_id)
            .values(transaction_id=None)
        )
        if not detached.rowcount:
            return False
        deleted = await self.db.execute(
            delete(Transaction).where(
                Transaction.transaction_id == transaction_id,
                Transaction.transaction_action == TransactionActionEnum.Reserved,
            )
        )
        if not deleted.rowcount:
            raise RuntimeError("Reserved transaction changed during deletion")
        return True
