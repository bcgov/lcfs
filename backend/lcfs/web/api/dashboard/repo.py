import structlog
from fastapi import Depends
from sqlalchemy import select, func, union_all, join, literal
from sqlalchemy.ext.asyncio import AsyncSession
from lcfs.db.dependencies import get_async_db_session
from lcfs.web.core.decorators import repo_handler
from lcfs.db.models.transaction.DirectorReviewTransactionCountView import (
    DirectorReviewTransactionCountView,
)
from lcfs.db.models.transaction.TransactionCountView import TransactionCountView
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.compliance.OrgComplianceReportCountView import (
    OrgComplianceReportCountView,
)
from lcfs.db.models.compliance.ComplianceReportListView import (
    ComplianceReportListView,
)
from lcfs.db.models.compliance.ComplianceReportStatus import (
    ComplianceReportStatusEnum,
)
from lcfs.db.models.fuel.FuelCodeCountView import FuelCodeCountView
from lcfs.db.models.fuel.FuelCode import FuelCode
from lcfs.db.models.ci_application.CIApplication import CIApplication
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    RECORD_KIND_AGREEMENT,
    InitiativeAgreement,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementLifecycleStatus import (
    InitiativeAgreementLifecycleStatus,
)
from lcfs.db.models.ci_application.CIApplicationStatus import CIApplicationStatus
from lcfs.web.api.ci_application.repo import CIApplicationRepository
from lcfs.web.api.compliance_report.repo import ComplianceReportRepository
from lcfs.web.api.initiative_agreement.repo import InitiativeAgreementRepository

logger = structlog.get_logger(__name__)


class DashboardRepository:
    def __init__(
        self,
        db: AsyncSession = Depends(get_async_db_session, scope="function"),
        ci_application_repo: CIApplicationRepository = Depends(CIApplicationRepository),
        compliance_report_repo: ComplianceReportRepository = Depends(
            ComplianceReportRepository
        ),
        initiative_agreement_repo: InitiativeAgreementRepository = Depends(
            InitiativeAgreementRepository
        ),
    ):
        self.db = db
        self.ci_application_repo = ci_application_repo
        self.compliance_report_repo = compliance_report_repo
        self.initiative_agreement_repo = initiative_agreement_repo

    @repo_handler
    async def get_director_review_counts(self):
        query = select(
            DirectorReviewTransactionCountView.transaction_type,
            DirectorReviewTransactionCountView.count_for_review,
        )

        result = await self.db.execute(query)
        counts = {
            row.transaction_type: row.count_for_review for row in result.fetchall()
        }

        # Get fuel codes in recommended status (status_id = 4 for 'Recommended')
        fuel_code_query = select(func.count(FuelCode.fuel_code_id)).where(
            FuelCode.fuel_status_id == 4  # 4 is the ID for 'Recommended' status
        )

        fuel_code_result = await self.db.execute(fuel_code_query)
        fuel_code_count = fuel_code_result.scalar_one()
        counts["fuel_codes"] = fuel_code_count
        counts["designated_actions"] = (
            await self.initiative_agreement_repo.count_designated_actions_awaiting_director()
        )

        return counts

    @repo_handler
    async def get_transaction_counts(self):
        query = select(
            TransactionCountView.transaction_type,
            TransactionCountView.count_in_progress,
        )

        result = await self.db.execute(query)
        counts = {
            row.transaction_type: row.count_in_progress for row in result.fetchall()
        }
        return counts

    @repo_handler
    async def get_org_transaction_counts(self, organization_id):
        query = select(Organization.count_transfers_in_progress).where(
            Organization.organization_id == organization_id
        )

        result = await self.db.execute(query)
        counts = {"transfers": result.scalar_one()}
        return counts

    @repo_handler
    async def get_org_compliance_report_counts(self, organization_id: int):
        query = select(
            OrgComplianceReportCountView.count_in_progress,
            OrgComplianceReportCountView.count_awaiting_gov_review,
        ).where(OrgComplianceReportCountView.organization_id == organization_id)

        result = await self.db.execute(query)
        counts = result.fetchone()

        return {
            "in_progress": getattr(counts, "count_in_progress", 0),
            "awaiting_gov_review": getattr(counts, "count_awaiting_gov_review", 0),
        }

    @repo_handler
    async def get_compliance_report_counts(self, is_analyst: bool = True):
        excluded_statuses = []
        if not is_analyst:
            excluded_statuses.append(ComplianceReportStatusEnum.Analyst_adjustment)
        excluded_statuses.append(ComplianceReportStatusEnum.Draft)

        # Reuse the index's version visibility rule. In particular, a manager
        # sees the previous visible version when an Analyst adjustment is the
        # latest version, so filtering the pre-aggregated latest-status view
        # would undercount that report.
        reports_query = (
            await self.compliance_report_repo.get_latest_visible_reports_query(
                excluded_statuses
            )
        )
        pending_statuses = [
            ComplianceReportStatusEnum.Submitted,
            ComplianceReportStatusEnum.Recommended_by_analyst,
            ComplianceReportStatusEnum.Recommended_by_manager,
            ComplianceReportStatusEnum.Analyst_adjustment,
        ]
        reports_query = reports_query.where(
            ComplianceReportListView.report_status.in_(pending_statuses)
        )
        query = select(func.count()).select_from(reports_query.subquery())

        result = await self.db.execute(query)
        return {"pending_reviews": result.scalar_one()}

    @repo_handler
    async def get_fuel_code_counts(self):
        query = select(FuelCodeCountView.count).where(
            FuelCodeCountView.status == "Draft"
        )

        result = await self.db.execute(query)
        row = result.fetchone()

        return {"draft_fuel_codes": getattr(row, "count", 0)}

    @repo_handler
    async def get_org_fuel_code_counts(self, organization_id: int):
        # CI applicants create CI applications that become fuel codes once
        # approved. Scope by CIApplication.organization_id (always set), since
        # FuelCode.organization_id is unreliable (often NULL). Return the
        # in-draft and submitted-for-review counts in a single query.
        query = (
            select(
                func.count(CIApplication.ci_application_id)
                .filter(CIApplicationStatus.status == "Draft")
                .label("draft"),
                func.count(CIApplication.ci_application_id)
                .filter(CIApplicationStatus.status == "Submitted")
                .label("submitted"),
            )
            .select_from(CIApplication)
            .join(
                CIApplicationStatus,
                CIApplication.status_id == CIApplicationStatus.ci_application_status_id,
            )
            .where(CIApplication.organization_id == organization_id)
        )

        result = await self.db.execute(query)
        row = result.one()
        return {"draft": row.draft or 0, "submitted": row.submitted or 0}

    @repo_handler
    async def get_initiative_agreement_counts(self, organization_id=None):
        """Counts of agreement-kind initiative agreements by lifecycle
        status. Legacy award rows never carry a lifecycle status and are
        excluded by record_kind. Scoped to one organization for the BCeID
        card (#4893); every organization for the IDIR card."""
        query = (
            select(
                InitiativeAgreementLifecycleStatus.status,
                func.count(InitiativeAgreement.initiative_agreement_id),
            )
            .join(InitiativeAgreement.lifecycle_status)
            .where(InitiativeAgreement.record_kind == RECORD_KIND_AGREEMENT)
            .group_by(InitiativeAgreementLifecycleStatus.status)
        )
        if organization_id is not None:
            query = query.where(
                InitiativeAgreement.to_organization_id == organization_id
            )
        result = await self.db.execute(query)
        return {status: count for status, count in result.all()}

    @repo_handler
    async def get_ci_application_counts(self):
        """
        IDIR dashboard count for CI applications awaiting action:
        Submitted, including changes requested, and Recommended.
        """
        counts = await self.ci_application_repo.get_in_progress_counts()
        return {
            "in_progress": counts.get("submitted", 0) + counts.get("recommended", 0)
        }
