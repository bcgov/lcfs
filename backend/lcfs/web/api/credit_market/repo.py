import structlog
from fastapi import Depends
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.dependencies import get_async_db_session
from lcfs.web.core.decorators import repo_handler
from lcfs.db.models.transfer.Transfer import Transfer
from lcfs.db.models.transfer.TransferHistory import TransferHistory
from lcfs.db.models.transfer.TransferCategory import (
    TransferCategory,
    TransferCategoryEnum,
)
from lcfs.db.models.transfer.TransferStatus import TransferStatus, TransferStatusEnum
from lcfs.db.models.transaction.Transaction import (
    Transaction,
    TransactionActionEnum,
)

logger = structlog.get_logger(__name__)


class CreditMarketRepository:
    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    @repo_handler
    async def get_price_index(self, interval: str, cutoff_current_month: bool = False):
        """
        Volume-weighted price statistics for recorded (settled) transfers,
        bucketed by ``interval`` on the transfer agreement date.

        Only ``Recorded`` transfers with a positive price and quantity are
        included, so nominal / non-arm's-length transfers do not distort the
        market price signal. When ``cutoff_current_month`` is set, the current
        in-progress month is excluded (used for public, monthly-published data).
        """
        period = func.date_trunc(interval, Transfer.agreement_date).label("period")
        conditions = [
            TransferStatus.status == TransferStatusEnum.Recorded,
            Transfer.price_per_unit.isnot(None),
            Transfer.price_per_unit > 0,
            Transfer.quantity.isnot(None),
            Transfer.quantity > 0,
            Transfer.agreement_date.isnot(None),
        ]
        if cutoff_current_month:
            conditions.append(
                Transfer.agreement_date < func.date_trunc("month", func.current_date())
            )
        query = (
            select(
                period,
                (
                    func.sum(Transfer.price_per_unit * Transfer.quantity)
                    / func.sum(Transfer.quantity)
                ).label("vwap"),
                func.percentile_cont(0.5)
                .within_group(Transfer.price_per_unit.asc())
                .label("median_price"),
                func.min(Transfer.price_per_unit).label("min_price"),
                func.max(Transfer.price_per_unit).label("max_price"),
                func.sum(Transfer.quantity).label("volume"),
                func.count(Transfer.transfer_id).label("trade_count"),
            )
            .join(
                TransferStatus,
                Transfer.current_status_id == TransferStatus.transfer_status_id,
            )
            .where(*conditions)
            .group_by(period)
            .order_by(period)
        )
        result = await self.db.execute(query)
        return result.all()

    @repo_handler
    async def get_market_balance(self, interval: str):
        """
        Net province-wide credit movement per time bucket, from settled
        ledger adjustments. The caller turns this into a running balance.
        """
        period = func.date_trunc(interval, Transaction.create_date).label("period")
        query = (
            select(
                period,
                func.sum(Transaction.compliance_units).label("net_units"),
            )
            .where(
                Transaction.transaction_action == TransactionActionEnum.Adjustment,
                Transaction.create_date.isnot(None),
            )
            .group_by(period)
            .order_by(period)
        )
        result = await self.db.execute(query)
        return result.all()

    @repo_handler
    async def get_holder_balances(self):
        """
        Current outstanding credit balance per organization (positive holders
        only), ordered largest first. Used to compute market concentration.
        Organization identity is not returned to callers.
        """
        balance = func.sum(Transaction.compliance_units).label("balance")
        query = (
            select(Transaction.organization_id, balance)
            .where(Transaction.transaction_action == TransactionActionEnum.Adjustment)
            .group_by(Transaction.organization_id)
            .having(func.sum(Transaction.compliance_units) > 0)
            .order_by(balance.desc())
        )
        result = await self.db.execute(query)
        return result.all()

    @repo_handler
    async def get_total_credits_issued(self):
        """
        Lifetime credits issued to organizations (positive settled
        adjustments). In the LCFS one credit corresponds to one tonne of CO2e
        reduced, so this is a proxy for the program's total emissions impact.
        """
        query = select(func.coalesce(func.sum(Transaction.compliance_units), 0)).where(
            Transaction.transaction_action == TransactionActionEnum.Adjustment,
            Transaction.compliance_units > 0,
        )
        result = await self.db.execute(query)
        return result.scalar() or 0

    def _recorded_transfer_filters(self):
        """
        Shared filters: settled, priced, arm's-length-quantified transfers.
        The public report is published monthly, so only transfers effective up
        to the end of last month are included (the current, in-progress month
        is excluded).
        """
        return [
            TransferStatus.status == TransferStatusEnum.Recorded,
            Transfer.price_per_unit.isnot(None),
            Transfer.price_per_unit > 0,
            Transfer.quantity.isnot(None),
            Transfer.quantity > 0,
            Transfer.transaction_effective_date.isnot(None),
            Transfer.transaction_effective_date
            < func.date_trunc("month", func.current_date()),
        ]

    @repo_handler
    async def get_report_periods(self, interval: str):
        """
        Per-period market aggregates from the Metabase transfer base view,
        including category breakdowns used by the public report tables.
        """
        if interval in {"quarter", "year"}:
            query = text(
                """
                SELECT
                    date_trunc(:interval, calculated_effective_date)::timestamp AS period,
                    coalesce(sum(quantity), 0) AS volume,
                    count(*) AS transfers,
                    min(price_per_unit) AS min_price,
                    max(price_per_unit) AS max_price,
                    (
                        sum(quantity * price_per_unit)::double precision
                        / nullif(sum(quantity)::double precision, 0.0)
                    ) AS wavg,
                    coalesce(sum(quantity * price_per_unit), 0) AS transfer_value,
                    count(distinct from_organization) AS distinct_sellers,
                    count(distinct to_organization) AS distinct_buyers
                FROM vw_transfer_base
                WHERE (transfer_category <> 'D' OR transfer_category IS NULL)
                  AND calculated_effective_date < date_trunc('month', current_timestamp)
                  AND price_per_unit IS NOT NULL
                  AND price_per_unit > 0
                  AND quantity IS NOT NULL
                  AND quantity > 0
                  AND calculated_effective_date IS NOT NULL
                GROUP BY period
                ORDER BY period
                """
            )
            result = await self.db.execute(query, {"interval": interval})
            return result.all()

        query = text(
            """
            SELECT
                date_trunc(:interval, calculated_effective_date)::timestamp AS period,
                coalesce(sum(quantity), 0) AS volume,
                count(*) AS transfers,
                (
                    sum(quantity * price_per_unit)::double precision
                    / nullif(sum(quantity)::double precision, 0.0)
                ) AS wavg,
                max(price_per_unit) AS max_price,
                min(price_per_unit) AS min_price,
                sum(CASE WHEN transfer_category = 'A' THEN 1 ELSE 0 END) AS category_a_transfers,
                (
                    sum(
                        CASE
                            WHEN transfer_category = 'A' THEN quantity * price_per_unit
                            ELSE 0.0
                        END
                    )::double precision
                    / nullif(
                        sum(
                            CASE
                                WHEN transfer_category = 'A' THEN quantity
                                ELSE 0.0
                            END
                        )::double precision,
                        0.0
                    )
                ) AS category_a_average_price,
                coalesce(
                    sum(CASE WHEN transfer_category = 'A' THEN quantity ELSE 0 END),
                    0
                ) AS category_a_credit_volume,
                sum(CASE WHEN transfer_category = 'B' THEN 1 ELSE 0 END) AS category_b_transfers,
                (
                    sum(
                        CASE
                            WHEN transfer_category = 'B' THEN quantity * price_per_unit
                            ELSE 0.0
                        END
                    )::double precision
                    / nullif(
                        sum(
                            CASE
                                WHEN transfer_category = 'B' THEN quantity
                                ELSE 0.0
                            END
                        )::double precision,
                        0.0
                    )
                ) AS category_b_average_price,
                coalesce(
                    sum(CASE WHEN transfer_category = 'B' THEN quantity ELSE 0 END),
                    0
                ) AS category_b_credit_volume,
                sum(CASE WHEN transfer_category = 'C' THEN 1 ELSE 0 END) AS category_c_transfers,
                (
                    sum(
                        CASE
                            WHEN transfer_category = 'C' THEN quantity * price_per_unit
                            ELSE 0.0
                        END
                    )::double precision
                    / nullif(
                        sum(
                            CASE
                                WHEN transfer_category = 'C' THEN quantity
                                ELSE 0.0
                            END
                        )::double precision,
                        0.0
                    )
                ) AS category_c_average_price,
                coalesce(
                    sum(CASE WHEN transfer_category = 'C' THEN quantity ELSE 0 END),
                    0
                ) AS category_c_credit_volume,
                sum(
                    CASE
                        WHEN transfer_category = 'A' AND is_a1_category IS TRUE THEN 1
                        ELSE 0
                    END
                ) AS category_a1_transfers,
                (
                    sum(
                        CASE
                            WHEN transfer_category = 'A' AND is_a1_category IS TRUE
                                THEN quantity * price_per_unit
                            ELSE 0.0
                        END
                    )::double precision
                    / nullif(
                        sum(
                            CASE
                                WHEN transfer_category = 'A' AND is_a1_category IS TRUE
                                    THEN quantity
                                ELSE 0.0
                            END
                        )::double precision,
                        0.0
                    )
                ) AS category_a1_average_price,
                coalesce(
                    sum(
                        CASE
                            WHEN transfer_category = 'A' AND is_a1_category IS TRUE THEN quantity
                            ELSE 0
                        END
                    ),
                    0
                ) AS category_a1_credit_volume,
                min(CASE WHEN is_a1_category IS TRUE THEN price_per_unit END) AS min_a1_price,
                max(CASE WHEN is_a1_category IS TRUE THEN price_per_unit END) AS max_a1_price,
                coalesce(sum(quantity * price_per_unit), 0) AS transfer_value,
                count(distinct from_organization) AS distinct_sellers,
                count(distinct to_organization) AS distinct_buyers
            FROM vw_transfer_base
            WHERE (transfer_category <> 'D' OR transfer_category IS NULL)
              AND calculated_effective_date >= date_trunc(
                    'month',
                    (current_timestamp + interval '-200 month')
                  )
              AND calculated_effective_date < date_trunc('month', current_timestamp)
              AND price_per_unit IS NOT NULL
              AND price_per_unit > 0
              AND quantity IS NOT NULL
              AND quantity > 0
              AND calculated_effective_date IS NOT NULL
            GROUP BY period
            ORDER BY period
            """
        )
        result = await self.db.execute(query, {"interval": interval})
        return result.all()

    @repo_handler
    async def get_report_a1_periods(self, interval: str = "month"):
        """
        Category A1 aggregates from the Metabase transfer base view.

        ``vw_transfer_base`` centralizes the reporting definition of A1:
        explicitly flagged transfers are A1, otherwise transfers with an
        agreement date within 30 days of the calculated effective date are A1.
        """
        query = text(
            """
            SELECT
                date_trunc(:interval, calculated_effective_date)::timestamp AS period,
                count(*) AS transfers,
                coalesce(sum(quantity), 0) AS volume,
                coalesce(sum(price_per_unit * quantity::float), 0) AS transfer_value,
                (
                    sum(price_per_unit * quantity::float)
                    / nullif(sum(quantity), 0)
                ) AS wavg,
                min(price_per_unit) AS min_price,
                max(price_per_unit) AS max_price,
                count(distinct from_organization) AS distinct_sellers,
                count(distinct to_organization) AS distinct_buyers
            FROM vw_transfer_base
            WHERE is_a1_category IS TRUE
              AND price_per_unit IS NOT NULL
              AND price_per_unit > 0
              AND quantity IS NOT NULL
              AND quantity > 0
              AND calculated_effective_date IS NOT NULL
              AND calculated_effective_date < date_trunc('month', current_date)
            GROUP BY period
            ORDER BY period
            """
        )
        result = await self.db.execute(query, {"interval": interval})
        return result.all()

    @repo_handler
    async def get_report_current_month(self):
        result = await self.db.execute(
            select(func.to_char(func.current_timestamp(), "YYYY-MM"))
        )
        return result.scalar_one()

    @repo_handler
    async def get_report_agreement_months(self):
        """Aggregate A and B transfers recorded before the current report month."""
        period = func.date_trunc("month", Transfer.agreement_date).label("period")
        recorded_at = (
            select(func.max(TransferHistory.create_date))
            .where(
                TransferHistory.transfer_id == Transfer.transfer_id,
                TransferHistory.transfer_status_id == Transfer.current_status_id,
            )
            .correlate(Transfer)
            .scalar_subquery()
        )
        recorded_date = func.coalesce(
            func.date(func.timezone("America/Vancouver", recorded_at)),
            Transfer.transaction_effective_date,
        )
        query = (
            select(
                period,
                func.count(Transfer.transfer_id).label("transfers"),
                func.sum(Transfer.quantity).label("volume"),
                func.sum(Transfer.quantity * Transfer.price_per_unit).label(
                    "transfer_value"
                ),
                (
                    func.sum(Transfer.quantity * Transfer.price_per_unit)
                    / func.nullif(func.sum(Transfer.quantity), 0)
                ).label("wavg"),
                func.min(Transfer.price_per_unit).label("min_price"),
                func.max(Transfer.price_per_unit).label("max_price"),
            )
            .join(
                TransferStatus,
                Transfer.current_status_id == TransferStatus.transfer_status_id,
            )
            .where(
                TransferStatus.status == TransferStatusEnum.Recorded,
                Transfer.agreement_date.isnot(None),
                Transfer.agreement_date
                < func.date_trunc("month", func.current_timestamp()),
                recorded_date < func.date_trunc("month", func.current_timestamp()),
                Transfer.price_per_unit > 0,
                Transfer.quantity > 0,
                Transfer.transfer_category.has(
                    TransferCategory.category.in_(
                        [TransferCategoryEnum.A, TransferCategoryEnum.B]
                    )
                ),
            )
            .group_by(period)
            .order_by(period)
        )
        result = await self.db.execute(query)
        return result.all()

    @repo_handler
    async def get_report_all_time(self):
        """Program-wide totals across all recorded, priced transfers."""
        query = (
            select(
                func.count(Transfer.transfer_id).label("transfers"),
                func.coalesce(func.sum(Transfer.quantity), 0).label("volume"),
                func.coalesce(
                    func.sum(Transfer.price_per_unit * Transfer.quantity), 0
                ).label("transfer_value"),
                (
                    func.sum(Transfer.price_per_unit * Transfer.quantity)
                    / func.nullif(func.sum(Transfer.quantity), 0)
                ).label("wavg"),
                func.min(Transfer.price_per_unit).label("min_price"),
                func.max(Transfer.price_per_unit).label("max_price"),
            )
            .join(
                TransferStatus,
                Transfer.current_status_id == TransferStatus.transfer_status_id,
            )
            .where(
                *self._recorded_transfer_filters(),
                ~Transfer.transfer_category.has(
                    TransferCategory.category == TransferCategoryEnum.D
                ),
            )
        )
        result = await self.db.execute(query)
        return result.first()
