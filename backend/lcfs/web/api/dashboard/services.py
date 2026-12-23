import structlog
from fastapi import Depends
from lcfs.web.core.decorators import service_handler
from lcfs.web.api.dashboard.repo import DashboardRepository
from lcfs.web.api.dashboard.schema import (
    OrgInitiativeAgreementCountsSchema,
    DirectorReviewCountsSchema,
    TransactionCountsSchema,
    OrganizarionTransactionCountsSchema,
    OrgComplianceReportCountsSchema,
    ComplianceReportCountsSchema,
    FuelCodeCountsSchema,
    OrgFuelCodeCountsSchema,
    CIApplicationCountsSchema,
    InitiativeAgreementCountsSchema,
)
from lcfs.web.api.initiative_agreement.workflow import (
    LIFECYCLE_STATUS_COMPLETED,
    LIFECYCLE_STATUSES_IN_EFFECT,
)

logger = structlog.get_logger(__name__)


class DashboardServices:
    def __init__(self, repo: DashboardRepository = Depends(DashboardRepository)):
        self.repo = repo

    @service_handler
    async def get_director_review_counts(self) -> DirectorReviewCountsSchema:
        counts = await self.repo.get_director_review_counts()

        return DirectorReviewCountsSchema(
            transfers=counts.get("transfers", 0),
            compliance_reports=counts.get("compliance_reports", 0),
            initiative_agreements=counts.get("initiative_agreements", 0),
            designated_actions=counts.get("designated_actions", 0),
            admin_adjustments=counts.get("admin_adjustments", 0),
            fuel_codes=counts.get("fuel_codes", 0),
        )

    @service_handler
    async def get_transaction_counts(self) -> TransactionCountsSchema:
        counts = await self.repo.get_transaction_counts()

        return TransactionCountsSchema(
            transfers=counts.get("transfers", 0),
            initiative_agreements=counts.get("initiative_agreements", 0),
            admin_adjustments=counts.get("admin_adjustments", 0),
        )

    @service_handler
    async def get_org_transaction_counts(
        self, organization_id
    ) -> OrganizarionTransactionCountsSchema:
        counts = await self.repo.get_org_transaction_counts(organization_id)

        return OrganizarionTransactionCountsSchema(transfers=counts.get("transfers", 0))

    @service_handler
    async def get_org_compliance_report_counts(
        self, organization_id: int
    ) -> OrgComplianceReportCountsSchema:
        counts = await self.repo.get_org_compliance_report_counts(organization_id)

        return OrgComplianceReportCountsSchema(
            in_progress=counts.get("in_progress", 0),
            awaiting_gov_review=counts.get("awaiting_gov_review", 0),
        )

    @service_handler
    async def get_compliance_report_counts(
        self, is_analyst: bool = True
    ) -> ComplianceReportCountsSchema:
        counts = await self.repo.get_compliance_report_counts(is_analyst)

        return ComplianceReportCountsSchema(
            pending_reviews=counts.get("pending_reviews", 0)
        )

    @service_handler
    async def get_fuel_code_counts(self) -> FuelCodeCountsSchema:
        counts = await self.repo.get_fuel_code_counts()

        return FuelCodeCountsSchema(draft_fuel_codes=counts.get("draft_fuel_codes", 0))

    @service_handler
    async def get_org_fuel_code_counts(
        self, organization_id: int
    ) -> OrgFuelCodeCountsSchema:
        counts = await self.repo.get_org_fuel_code_counts(organization_id)

        return OrgFuelCodeCountsSchema(
            draft=counts.get("draft", 0),
            submitted=counts.get("submitted", 0),
        )

    @service_handler
    async def get_initiative_agreement_counts(self) -> InitiativeAgreementCountsSchema:
        counts = await self.repo.get_initiative_agreement_counts()

        return InitiativeAgreementCountsSchema(
            underway=_in_effect(counts),
        )

    @service_handler
    async def get_org_initiative_agreement_counts(
        self, organization_id: int
    ) -> OrgInitiativeAgreementCountsSchema:
        """The caller's organization's agreements, for the BCeID card."""
        counts = await self.repo.get_initiative_agreement_counts(organization_id)

        return OrgInitiativeAgreementCountsSchema(
            underway=_in_effect(counts),
            completed=counts.get(LIFECYCLE_STATUS_COMPLETED, 0),
        )

    @service_handler
    async def get_ci_application_counts(self) -> CIApplicationCountsSchema:
        counts = await self.repo.get_ci_application_counts()

        return CIApplicationCountsSchema(in_progress=counts.get("in_progress", 0))


def _in_effect(counts) -> int:
    """Agreements in effect: an agreement with a change order being drafted
    is still underway (#5555)."""
    return sum(counts.get(status, 0) for status in LIFECYCLE_STATUSES_IN_EFFECT)
