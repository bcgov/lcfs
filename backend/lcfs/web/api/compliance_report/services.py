import asyncio
from collections import defaultdict

import copy
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from lcfs.db.base import ActionTypeEnum
import structlog
import uuid
from fastapi import Depends, HTTPException, Request
from typing import List, Literal, Union

from lcfs.db.models.compliance.AllocationAgreement import AllocationAgreement
from lcfs.db.models.compliance.ComplianceReport import (
    ComplianceReport,
    SupplementalInitiatorType,
    ReportingFrequency,
)
from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.db.models.compliance.ComplianceReportSummary import ComplianceReportSummary
from lcfs.db.models.compliance.FuelExport import FuelExport
from lcfs.db.models.compliance.FuelSupply import FuelSupply
from lcfs.db.models.compliance.NotionalTransfer import NotionalTransfer
from lcfs.db.models.compliance.OtherUses import OtherUses
from lcfs.db.models.user import UserProfile
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.base import (
    calculate_total_pages,
    PaginationRequestSchema,
    PaginationResponseSchema,
    validate_pagination,
)
from lcfs.web.api.common.schema import CompliancePeriodBaseSchema
from lcfs.web.api.compliance_report.dtos import (
    ChangelogFuelSuppliesDTO,
    ChangelogAllocationAgreementsDTO,
    ChangelogFuelExportsDTO,
    ChangelogNotionalTransfersDTO,
    ChangelogOtherUsesDTO,
)
from lcfs.web.api.compliance_report.repo import ComplianceReportRepository
from lcfs.web.api.compliance_report.schema import (
    ComplianceReportBaseSchema,
    ComplianceReportCreateSchema,
    ComplianceReportListSchema,
    ComplianceReportScheduleOverviewItemSchema,
    ComplianceReportScheduleOverviewSchema,
    ComplianceReportStatusSchema,
    ComplianceReportViewSchema,
    ComplianceReportYearNavigationItemSchema,
    ComplianceReportYearNavigationSchema,
    MissingReportOrganizationsSchema,
    MissingReportOrganizationSchema,
    ChainedComplianceReportSchema,
)
from lcfs.web.api.compliance_report.workflow import (
    ensure_report_transition,
    can_access_report,
)
from lcfs.web.api.final_supply_equipment.services import FinalSupplyEquipmentServices
from lcfs.web.api.organization_snapshot.services import OrganizationSnapshotService
from lcfs.web.api.organizations.repo import OrganizationsRepository
from lcfs.web.api.role.schema import user_has_roles
from lcfs.web.api.transaction.repo import TransactionRepository
from lcfs.db.models.transaction.Transaction import TransactionActionEnum
from lcfs.web.api.internal_comment.services import InternalCommentService
from lcfs.web.core.decorators import service_handler
from lcfs.web.exception.exceptions import DataNotFoundException, ServiceException
from lcfs.services.s3.client import DocumentService
from lcfs.web.api.report_opening.constants import configured_years
from lcfs.web.api.report_opening.repo import ReportOpeningRepository

logger = structlog.get_logger(__name__)


class ComplianceReportServices:
    def __init__(
        self,
        request: Request,
        repo: ComplianceReportRepository = Depends(),
        org_repo: OrganizationsRepository = Depends(),
        snapshot_services: OrganizationSnapshotService = Depends(),
        fse_service: FinalSupplyEquipmentServices = Depends(),
        document_service: DocumentService = Depends(),
        transaction_repo: TransactionRepository = Depends(),
        internal_comment_service: InternalCommentService = Depends(),
        report_opening_repo: ReportOpeningRepository = Depends(),
    ) -> None:
        self.request = request
        self.fse_service = fse_service
        self.org_repo = org_repo
        self.repo = repo
        self.snapshot_services = snapshot_services
        self.document_service = document_service
        self.transaction_repo = transaction_repo
        self.internal_comment_service = internal_comment_service
        self.report_opening_repo = report_opening_repo

    def _extract_compliance_year(self, description: str) -> int | None:
        if not description:
            return None

        try:
            return int(description)
        except (TypeError, ValueError):
            digits = "".join(filter(str.isdigit, str(description)))
            return int(digits) if digits else None

    async def _validate_analyst_eligibility(self, assigned_analyst_id: int) -> None:
        """
        Validate that the assigned analyst exists and has the correct role.

        Args:
            assigned_analyst_id: The ID of the analyst to validate

        Raises:
            DataNotFoundException: If analyst not found
            ServiceException: If user is not an active IDIR analyst
        """
        assigned_analyst = await self.repo.get_user_by_id(assigned_analyst_id)
        if not assigned_analyst:
            raise DataNotFoundException("Assigned analyst not found")

        # Check if user has Analyst role and is IDIR user (no organization)
        has_analyst_role = any(
            user_role.role.name == RoleEnum.ANALYST
            for user_role in assigned_analyst.user_roles
        )
        is_idir_user = assigned_analyst.organization_id is None

        if not (has_analyst_role and is_idir_user):
            raise ServiceException("User is not an active IDIR analyst")

    @service_handler
    async def get_all_compliance_periods(self) -> List[CompliancePeriodBaseSchema]:
        """Fetches all compliance periods and converts them to Pydantic models."""
        periods = await self.repo.get_all_compliance_periods()
        configs = await self.report_opening_repo.sync_configured_years()
        early_issuance = None
        current_year = datetime.now().year
        request_user = getattr(self.request, "user", None)
        if request_user and not getattr(request_user, "is_government", False):
            early_issuance = await self.org_repo.get_early_issuance_by_year(
                request_user.organization_id, str(current_year)
            )
        enabled_years = {
            config.compliance_year
            for config in configs
            if config.compliance_reporting_enabled
            or (
                early_issuance
                and early_issuance.has_early_issuance
                and config.compliance_year == current_year
            )
        }

        visible_periods = []
        for period in periods:
            description = (
                period["description"]
                if isinstance(period, dict)
                else period.description
            )
            year = self._extract_compliance_year(description)
            if year is None or year in enabled_years:
                visible_periods.append(period)

        return [
            CompliancePeriodBaseSchema.model_validate(period)
            for period in visible_periods
        ]

    @service_handler
    async def get_organizations_missing_report(
        self,
        selected_period_id: int | None = None,
        pagination: PaginationRequestSchema | None = None,
        organization_name: str | None = None,
        organization_id: int | None = None,
    ) -> MissingReportOrganizationsSchema:
        today = datetime.now(ZoneInfo("America/Vancouver")).date()
        latest_year = today.year - (2 if today.month <= 3 else 1)
        periods = []
        for item in await self.repo.get_all_compliance_periods():
            period = CompliancePeriodBaseSchema.model_validate(item)
            year = self._extract_compliance_year(period.description)
            if year is not None and year <= latest_year:
                periods.append(period)
        if selected_period_id is None and organization_id is None:
            return MissingReportOrganizationsSchema(periods=periods)
        selected_period = None
        previous_period = None
        if selected_period_id is not None:
            selected_period = next(
                (
                    period
                    for period in periods
                    if period.compliance_period_id == selected_period_id
                ),
                None,
            )
            if selected_period is None:
                raise HTTPException(status_code=404, detail="Compliance period not found")
            previous = await self.repo.get_previous_active_compliance_period(
                selected_period_id
            )
            if previous is not None:
                previous_period = CompliancePeriodBaseSchema.model_validate(previous)
        pagination = validate_pagination(pagination or PaginationRequestSchema())
        organizations, total = await self.repo.get_organizations_missing_report(
            selected_period_id, pagination, organization_name, organization_id
        )
        return MissingReportOrganizationsSchema(
            periods=periods,
            selected_period=selected_period,
            previous_period=previous_period,
            pagination=PaginationResponseSchema(
                total=total,
                page=pagination.page,
                size=pagination.size,
                total_pages=calculate_total_pages(total, pagination.size),
            ),
            organizations=[
                MissingReportOrganizationSchema.model_validate(org)
                for org in organizations
            ],
        )

    @service_handler
    async def get_schedule_overview(
        self, compliance_report_id: int
    ) -> ComplianceReportScheduleOverviewSchema:
        async def _build_versioned_item(model):
            counts = await self.repo.get_effective_versioned_record_counts(
                compliance_report_id, model
            )
            was_edited = await self.repo.has_supplemental_changes(
                compliance_report_id, model
            )
            return ComplianceReportScheduleOverviewItemSchema(
                count=counts["active_count"] + counts["deleted_count"],
                active_count=counts["active_count"],
                deleted_count=counts["deleted_count"],
                was_edited=was_edited,
            )

        (
            supporting_docs_count,
            organization_id,
            fuel_supplies,
            allocation_agreements,
            notional_transfers,
            other_uses,
            fuel_exports,
        ) = await asyncio.gather(
            self.repo.get_supporting_document_count(compliance_report_id),
            self.repo.get_report_chain_organization_id(compliance_report_id),
            _build_versioned_item(FuelSupply),
            _build_versioned_item(AllocationAgreement),
            _build_versioned_item(NotionalTransfer),
            _build_versioned_item(OtherUses),
            _build_versioned_item(FuelExport),
        )

        has_charging_equipment = False
        fse_count = 0
        if organization_id is not None:
            has_charging_equipment, fse_count = await asyncio.gather(
                self.fse_service.repo.has_charging_equipment_for_organization(
                    organization_id
                ),
                self.fse_service.repo.get_fse_reporting_count(
                    organization_id, compliance_report_id
                ),
            )

        return ComplianceReportScheduleOverviewSchema(
            supporting_docs=ComplianceReportScheduleOverviewItemSchema(
                count=supporting_docs_count,
                active_count=supporting_docs_count,
            ),
            fuel_supplies=fuel_supplies,
            final_supply_equipments=ComplianceReportScheduleOverviewItemSchema(
                count=fse_count,
                active_count=fse_count,
                has_charging_equipment=has_charging_equipment,
            ),
            allocation_agreements=allocation_agreements,
            notional_transfers=notional_transfers,
            other_uses=other_uses,
            fuel_exports=fuel_exports,
        )

    @service_handler
    async def create_compliance_report(
        self,
        organization_id: int,
        report_data: ComplianceReportCreateSchema,
        user: UserProfile,
    ) -> ComplianceReportBaseSchema:
        """Creates a new compliance report."""
        draft_status_name = ComplianceReportStatusEnum.Draft.value
        ensure_report_transition(user, None, draft_status_name)

        period = await self.repo.get_compliance_period(report_data.compliance_period)
        if not period:
            raise DataNotFoundException("Compliance period not found.")

        draft_status = await self.repo.get_compliance_report_status_by_desc(
            draft_status_name
        )
        if not draft_status:
            raise DataNotFoundException(f"Status '{draft_status_name}' not found.")

        # Determine reporting frequency based on early issuance setting for the compliance period
        early_issuance_record = await self.org_repo.get_early_issuance_by_year(
            organization_id, report_data.compliance_period
        )

        # Use year-specific setting if it exists, otherwise default to False
        has_early_issuance = (
            early_issuance_record.has_early_issuance if early_issuance_record else False
        )

        reporting_frequency = (
            ReportingFrequency.QUARTERLY
            if has_early_issuance
            else ReportingFrequency.ANNUAL
        )

        # Generate a new group_uuid for the new report series
        group_uuid = str(uuid.uuid4())

        report = ComplianceReport(
            compliance_period_id=period.compliance_period_id,
            organization_id=organization_id,
            current_status_id=draft_status.compliance_report_status_id,
            reporting_frequency=reporting_frequency,
            compliance_report_group_uuid=group_uuid,  # New group_uuid for the series
            version=0,  # Start with version 0
            nickname=(
                report_data.nickname or "Original Report"
                if reporting_frequency == ReportingFrequency.ANNUAL
                else "Early Issuance Report"
            ),
            summary=ComplianceReportSummary(),  # Create an empty summary object
            create_user=user.keycloak_username,
        )

        # Add the new compliance report
        report = await self.repo.create_compliance_report(report)

        # Snapshot the Organization Details
        await self.snapshot_services.create_organization_snapshot(
            report.compliance_report_id, organization_id
        )

        # Create the history record
        await self.repo.add_compliance_report_history(report, user)
        # Copy over all Charging equipments that were reported from previous years and those which are in Draft too.
        await self.fse_service.copy_fse_to_new_report(report)

        return ComplianceReportBaseSchema.model_validate(report)

    @service_handler
    async def create_analyst_adjustment_report(
        self, existing_report_id: int, user: UserProfile
    ) -> ComplianceReportBaseSchema:
        """
        Creates a new analyst adjustment report.
        The report_id can be any report in the series (original or supplemental).
        Analyst adjustments are only allowed if the status of the current report is 'Submitted' or 'Assessed'
        """
        # Fetch the current report using the provided report_id
        await self.repo.lock_compliance_report_group(existing_report_id)
        await self.repo.lock_compliance_report_row(existing_report_id)
        current_report = await self.repo.get_compliance_report_by_id(existing_report_id, refresh=True)
        if not current_report:
            raise DataNotFoundException("Compliance report not found.")

        # Validate that the status of the current report is 'Submitted' or 'Assessed'
        # 'Submitted' - normal analyst adjustment workflow
        # 'Assessed' - creating reassessments/government adjustments on assessed reports
        allowed_statuses = [
            ComplianceReportStatusEnum.Submitted,
            ComplianceReportStatusEnum.Assessed,
            ComplianceReportStatusEnum.Exempted,
        ]

        if current_report.current_status.status not in allowed_statuses:
            raise ServiceException(
                "An analyst adjustment can only be created if the current report's status is "
                "'Submitted' or 'Assessed'."
            )

        # Get the group_uuid from the current report
        group_uuid = current_report.compliance_report_group_uuid
        nickname = (
            "Government adjustment"
            if current_report.current_status.status
            == ComplianceReportStatusEnum.Submitted
            else "Reassessment"
        )
        # Fetch the latest version number for the given group_uuid
        latest_report = await self.repo.get_latest_report_by_group_uuid(group_uuid)
        if not latest_report:
            raise DataNotFoundException("Latest compliance report not found.")
        if current_report.compliance_report_id != latest_report.compliance_report_id:
            raise ServiceException(
                "An analyst adjustment should be created on the latest report."
            )

        new_version = latest_report.version + 1

        analyst_adjustment_status = (
            await self.repo.get_compliance_report_status_by_desc(
                ComplianceReportStatusEnum.Analyst_adjustment.value
            )
        )
        if not analyst_adjustment_status:
            raise DataNotFoundException("Draft status not found.")

        # Create the new supplemental compliance report
        new_report = ComplianceReport(
            compliance_period_id=current_report.compliance_period_id,
            organization_id=current_report.organization_id,
            current_status_id=analyst_adjustment_status.compliance_report_status_id,
            reporting_frequency=current_report.reporting_frequency,
            compliance_report_group_uuid=group_uuid,  # Use the same group_uuid
            version=new_version,  # Increment the version
            supplemental_initiator=SupplementalInitiatorType.GOVERNMENT_REASSESSMENT,
            nickname=(
                f"{nickname} {new_version}"
                if current_report.reporting_frequency == ReportingFrequency.ANNUAL
                else f"Early issuance - {nickname} {new_version}"
            ),
            summary=ComplianceReportSummary(),  # Create an empty summary object
        )

        # Add the new supplemental report
        new_report = await self.repo.create_compliance_report(new_report)

        # Snapshot the Organization Details
        await self.snapshot_services.create_organization_snapshot(
            new_report.compliance_report_id,
            current_report.organization_id,
            current_report.compliance_report_id,
        )

        # Create the history record for the new supplemental report
        await self.repo.add_compliance_report_history(new_report, user)

        # Release the transaction from the current report being superseded
        await self._release_superseded_transaction(current_report)

        return ComplianceReportBaseSchema.model_validate(new_report)

    @service_handler
    async def create_supplemental_report(
        self, original_report_id: int, user: UserProfile = None
    ) -> ComplianceReportBaseSchema:
        """
        Creates a new supplemental compliance report.
        The report_id can be any report in the series (original or supplemental).
        Supplemental reports are only allowed if the status of the current report is 'Assessed'.
        """
        # Fetch the current report using the provided report_id
        await self.repo.lock_compliance_report_group(original_report_id)
        await self.repo.lock_compliance_report_row(original_report_id)
        current_report = await self.repo.get_compliance_report_by_id(original_report_id, refresh=True)
        if not current_report:
            raise DataNotFoundException("Compliance report not found.")
        # Get the group_uuid from the current report
        group_uuid = current_report.compliance_report_group_uuid
        # Fetch the latest version number for the given group_uuid
        latest_report = await self.repo.get_latest_report_by_group_uuid(
            current_report.compliance_report_group_uuid
        )
        if not latest_report:
            raise DataNotFoundException("Latest compliance report not found.")
        if current_report.compliance_report_id != latest_report.compliance_report_id:
            raise ServiceException(
                "A supplemental should be created on the latest report."
            )

        # Validate that the user has permission to create a supplemental report
        if user.organization_id != current_report.organization_id:
            raise ServiceException(
                "You do not have permission to create a supplemental report for this organization."
            )

        compliance_year = self._extract_compliance_year(
            current_report.compliance_period.description
            if current_report.compliance_period
            else None
        )
        if compliance_year in configured_years():
            year_config = await self.report_opening_repo.ensure_year(compliance_year)
            if not year_config.create_supplemental_enabled:
                raise HTTPException(
                    status_code=403,
                    detail=(
                        f"{compliance_year} supplemental reporting is not currently available."
                    ),
                )

        new_version = latest_report.version + 1

        # Get the 'Draft' status
        draft_status = await self.repo.get_compliance_report_status_by_desc(
            ComplianceReportStatusEnum.Draft.value
        )
        if not draft_status:
            raise DataNotFoundException("Draft status not found.")

        # Retrieve the assessed report for the current compliance period
        assessed_report = await self.repo.get_assessed_compliance_report_by_period(
            current_report.organization_id,
            int(current_report.compliance_period.description),
        )
        if not assessed_report or not assessed_report.summary:
            raise DataNotFoundException(
                "Assessed report summary not found for the same period"
            )

        # Copy over the summary lines from the assessed report, but get current available balance for line 17
        summary_data = {
            column: getattr(assessed_report.summary, column)
            for column in assessed_report.summary.__table__.columns.keys()
            if any(column.startswith(f"line_{i}") for i in range(6, 10))
        }

        # Get the current available balance for line 17
        current_available_balance = (
            await self.transaction_repo.calculate_line_17_available_balance_for_period(
                current_report.organization_id,
                int(current_report.compliance_period.description),
            )
        )
        summary_data["line_17_non_banked_units_used"] = current_available_balance

        new_summary = ComplianceReportSummary(**summary_data)

        # Create the new supplemental compliance report
        new_report = ComplianceReport(
            compliance_period_id=current_report.compliance_period_id,
            organization_id=current_report.organization_id,
            current_status_id=draft_status.compliance_report_status_id,
            reporting_frequency=current_report.reporting_frequency,
            compliance_report_group_uuid=group_uuid,  # Use the same group_uuid
            version=new_version,  # Increment the version
            supplemental_initiator=SupplementalInitiatorType.SUPPLIER_SUPPLEMENTAL,
            nickname=(
                f"Supplemental report {new_version}"
                if current_report.reporting_frequency == ReportingFrequency.ANNUAL
                else f"Early issuance - Supplemental report {new_version}"
            ),
            summary=new_summary,
        )

        # Add the new supplemental report
        new_report = await self.repo.create_compliance_report(new_report)

        # Snapshot the organization details from the previous report
        await self.snapshot_services.create_organization_snapshot(
            new_report.compliance_report_id,
            current_report.organization_id,
            current_report.compliance_report_id,
        )

        # Create the history record for the new supplemental report
        await self.repo.add_compliance_report_history(new_report, user)

        return ComplianceReportBaseSchema.model_validate(new_report)

    @service_handler
    async def create_government_initiated_supplemental_report(
        self, existing_report_id: int, user: UserProfile
    ) -> ComplianceReportBaseSchema:
        """
        Creates a new supplemental compliance report initiated by a government user (Analyst).
        The existing_report_id refers to the report the Analyst is viewing (typically Submitted status).
        This new report starts in 'Draft' status for the supplier to edit.
        """
        # 1. Fetch the current report the Analyst is viewing
        await self.repo.lock_compliance_report_group(existing_report_id)
        await self.repo.lock_compliance_report_row(existing_report_id)
        current_report = await self.repo.get_compliance_report_by_id(existing_report_id, refresh=True)
        if not current_report:
            raise DataNotFoundException("Compliance report not found.")

        # 2. Validate User Role and Report Status
        if not user_has_roles(user, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST]):
            raise ServiceException("User must be an Analyst to perform this action.")

        if current_report.current_status.status != ComplianceReportStatusEnum.Submitted:
            raise ServiceException(
                "A government-initiated supplemental report can only be created from a 'Submitted' report."
            )

        # Check if a draft already exists for this group
        existing_draft = await self.repo.get_draft_report_by_group_uuid(
            current_report.compliance_report_group_uuid
        )
        if existing_draft:
            raise ServiceException(
                "A draft report already exists for this compliance period. Cannot create another."
            )

        # 3. Get 'Draft' status
        draft_status = await self.repo.get_compliance_report_status_by_desc(
            ComplianceReportStatusEnum.Draft.value
        )
        if not draft_status:
            raise DataNotFoundException("'Draft' status not found.")

        # 4. Determine new version
        latest_report = await self.repo.get_latest_report_by_group_uuid(
            current_report.compliance_report_group_uuid
        )
        if not latest_report:
            # Should not happen if current_report exists, but good practice to check
            raise DataNotFoundException("Latest compliance report not found for group.")
        if current_report.compliance_report_id != latest_report.compliance_report_id:
            raise ServiceException(
                "A supplemental should be created on the latest report."
            )
        new_version = latest_report.version + 1

        # 5. Copy summary data from the current submitted report, focusing on user-input lines 6-9
        if current_report.summary:
            # Handle both SQLAlchemy model and schema objects
            if hasattr(current_report.summary, "__table__"):
                # SQLAlchemy model - use table columns
                summary_data = {
                    column: getattr(current_report.summary, column)
                    for column in current_report.summary.__table__.columns.keys()
                    if any(column.startswith(f"line_{i}") for i in range(6, 10))
                }
            else:
                # Pydantic schema or other object - copy specific line fields manually
                summary_data = {}
                for line_num in range(6, 10):
                    for fuel_type in ["gasoline", "diesel", "jet_fuel"]:
                        if line_num == 6:
                            field_name = (
                                f"line_{line_num}_renewable_fuel_retained_{fuel_type}"
                            )
                        elif line_num == 7:
                            field_name = (
                                f"line_{line_num}_previously_retained_{fuel_type}"
                            )
                        elif line_num == 8:
                            field_name = (
                                f"line_{line_num}_obligation_deferred_{fuel_type}"
                            )
                        elif line_num == 9:
                            field_name = f"line_{line_num}_obligation_added_{fuel_type}"

                        if hasattr(current_report.summary, field_name):
                            summary_data[field_name] = getattr(
                                current_report.summary, field_name
                            )

            new_summary = ComplianceReportSummary(**summary_data)
        else:
            new_summary = (
                ComplianceReportSummary()
            )  # Fallback to empty if no summary exists

        # Create the new supplemental report object
        new_report = ComplianceReport(
            compliance_period_id=current_report.compliance_period_id,
            organization_id=current_report.organization_id,
            current_status_id=draft_status.compliance_report_status_id,
            reporting_frequency=current_report.reporting_frequency,
            compliance_report_group_uuid=current_report.compliance_report_group_uuid,  # Same group
            version=new_version,
            supplemental_initiator=SupplementalInitiatorType.GOVERNMENT_INITIATED,  # Government initiated Supplemental report for the supplier to make edits.
            nickname=(
                f"Supplemental report {new_version}"
                if current_report.reporting_frequency == ReportingFrequency.ANNUAL
                else f"Early issuance - Supplemental report {new_version}"
            ),  # Automatic nickname
            summary=new_summary,  # Copy summary data from current report
            create_user=user.keycloak_username,  # Log who created it
            update_user=user.keycloak_username,
        )

        # 6. Add the new report to the database
        new_report = await self.repo.create_compliance_report(new_report)

        # 7. Snapshot the Organization Details (copy from the one being supplemented)
        await self.snapshot_services.create_organization_snapshot(
            new_report.compliance_report_id,
            current_report.organization_id,
            existing_report_id,  # Copy snapshot data from the existing report
        )

        # 8. Create the history record for the *new* supplemental report
        # The user here is the government analyst who initiated the creation
        await self.repo.add_compliance_report_history(new_report, user)

        # Release the transaction from the current report being superseded
        await self._release_superseded_transaction(current_report)

        # 10. Return the validated base schema
        return ComplianceReportBaseSchema.model_validate(new_report)

    @service_handler
    async def delete_compliance_report(self, report_id: int, user: UserProfile = None):
        """
        Deletes a compliance report.
        - The report_id can be any report in the series (original or supplemental).
        - Supplemental reports are only allowed if the status of the current report is 'Draft'.
        - Compliance/Supplemental report that is in 'Analyst_adjustment / In Reassessment
          status then allow Gov users to delete the report.
        """
        # Fetch the current report using the provided report_id
        await self.repo.lock_compliance_report_group(report_id)
        await self.repo.lock_compliance_report_row(report_id)
        current_report = await self.repo.get_compliance_report_by_id(report_id, refresh=True)
        if not current_report:
            raise DataNotFoundException("Compliance report not found.")

        # Validate that the user has permission to delete a supplemental report
        if (
            user.organization_id is not None
            and user.organization_id != current_report.organization_id
        ) or (
            user.organization_id is None
            and not user_has_roles(user, [RoleEnum.GOVERNMENT])
        ):
            raise ServiceException(
                "You do not have permission to delete a this report."
            )

        if not user_has_roles(user, [RoleEnum.GOVERNMENT]) and (
            current_report.current_status.status != ComplianceReportStatusEnum.Draft
            or current_report.supplemental_initiator
            not in (None, SupplementalInitiatorType.SUPPLIER_SUPPLEMENTAL)
        ):
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to delete this report.",
            )

        # Validate that the status of the current report is 'Draft'
        if current_report.current_status.status not in [
            ComplianceReportStatusEnum.Draft,
            ComplianceReportStatusEnum.Analyst_adjustment,
        ]:
            raise ServiceException(
                "A supplemental report can only be deleted if the status is 'Draft/Analyst_adjustment'."
            )

        is_analyst = user_has_roles(user, [RoleEnum.ANALYST])
        is_director = user_has_roles(user, [RoleEnum.DIRECTOR])
        if current_report.current_status.status == ComplianceReportStatusEnum.Draft:
            if user.organization_id is None and not is_analyst:
                raise ServiceException(
                    "Only an analyst can delete a supplier draft report."
                )
        elif not (is_analyst or is_director):
            raise ServiceException(
                "Only an analyst or director can delete an analyst adjustment report."
            )

        # Reinstate the previous report's transaction if we are deleting a superseding report
        if current_report.current_status.status in [
            ComplianceReportStatusEnum.Analyst_adjustment,
        ] or (
            current_report.current_status.status == ComplianceReportStatusEnum.Draft
            and self.is_supplemental_requested_by_gov_user(current_report)
        ):
            await self._reinstate_previous_transaction(current_report)

        # Remove the report's own working transaction before the report row
        # goes away. repo.delete_compliance_report does not cascade into the
        # transaction table, and nothing else references a report's Reserved
        # row, so a report that was recommended (which mints a Reserved
        # transaction), returned to the analyst and then deleted would leave
        # that row orphaned: no parent, still effective, surfacing in the
        # ledger as a "legacy" transaction. Mirror what returning a report to
        # the supplier does and delete it outright; the audit log keeps the
        # record. A finalized Adjustment is never touched here.
        await self._delete_own_working_transaction(current_report)

        # Delete the compliance report
        await self.repo.delete_compliance_report(report_id)
        return True

    async def _delete_own_working_transaction(self, report: ComplianceReport):
        """Delete the Reserved/Released transaction that belongs to `report`."""
        if not report.transaction_id:
            return

        await self.transaction_repo.delete_reserved_transaction(
            report.transaction_id, report.compliance_report_id
        )

    @service_handler
    async def get_compliance_reports_paginated(
        self,
        pagination,
        user: UserProfile,
    ):
        """Fetches all compliance reports"""
        is_bceid_user = user_has_roles(user, [RoleEnum.SUPPLIER])
        if is_bceid_user:
            for filter in pagination.filters:
                if (
                    filter.field == "status"
                    and filter.filter == ComplianceReportStatusEnum.Submitted.value
                ):
                    filter.filter_type = "set"
                    filter.filter = [
                        ComplianceReportStatusEnum.Recommended_by_analyst,
                        ComplianceReportStatusEnum.Recommended_by_manager,
                        ComplianceReportStatusEnum.Submitted,
                    ]

        reports, total_count = await self.repo.get_reports_paginated(pagination, user)

        reports = self._mask_report_status(reports, user)

        return ComplianceReportListSchema(
            pagination=PaginationResponseSchema(
                total=total_count,
                page=pagination.page,
                size=pagination.size,
                total_pages=calculate_total_pages(total_count, pagination.size),
            ),
            reports=reports,
        )

    def _mask_report_status(self, reports: List, user: UserProfile) -> List:
        is_analyst = user_has_roles(user, [RoleEnum.ANALYST])
        is_supplier = user_has_roles(user, [RoleEnum.SUPPLIER])

        becid_only_statuses_regular = {
            ComplianceReportStatusEnum.Recommended_by_analyst.value,
            ComplianceReportStatusEnum.Recommended_by_manager.value,
        }

        analyst_only_statuses_regular = {
            ComplianceReportStatusEnum.Analyst_adjustment.value,
            ComplianceReportStatusEnum.Analyst_adjustment.underscore_value(),
        }

        if is_supplier:
            for report in reports:
                if isinstance(report, ComplianceReportViewSchema):
                    if (
                        is_supplier
                        and report.report_status in becid_only_statuses_regular
                    ):
                        report.report_status, report.report_status_id = (
                            ComplianceReportStatusEnum.Submitted.value,
                            None,
                        )
                    if (
                        not is_analyst
                        and report.report_status in analyst_only_statuses_regular
                    ):
                        report.report_status, report.report_status_id = (
                            ComplianceReportStatusEnum.Submitted.value,
                            None,
                        )
                    # Apply the same hidden-status mapping independently. The
                    # latest report can have a different visible status from
                    # the row's report status.
                    if report.latest_status in (
                        becid_only_statuses_regular | analyst_only_statuses_regular
                    ):
                        report.latest_status = ComplianceReportStatusEnum.Submitted.value
                    report.assigned_analyst = None
                    if report.report_status not in {
                        ComplianceReportStatusEnum.Assessed.value,
                        ComplianceReportStatusEnum.Exempted.value,
                    }:
                        report.assessment_statement = None
                elif isinstance(report, ComplianceReportBaseSchema):
                    if (
                        is_supplier
                        and report.current_status.status in becid_only_statuses_regular
                    ):
                        (
                            report.current_status.status,
                            report.current_status.compliance_report_status_id,
                        ) = (
                            ComplianceReportStatusEnum.Submitted.value,
                            None,
                        )
                    if (
                        not is_analyst
                        and report.current_status.status
                        in analyst_only_statuses_regular
                    ):
                        (
                            report.current_status.status,
                            report.current_status.compliance_report_status_id,
                        ) = (
                            ComplianceReportStatusEnum.Submitted.value,
                            None,
                        )
                    report.assigned_analyst = None
                    if report.current_status.status not in {
                        ComplianceReportStatusEnum.Assessed.value,
                        ComplianceReportStatusEnum.Exempted.value,
                    }:
                        report.assessment_statement = None
        return reports

    def is_supplemental_requested_by_gov_user(self, chained_report):
        """
        Check if the supplemental report was requested by gov user:
        """
        initiator = getattr(chained_report, "supplemental_initiator", None)
        if initiator is not None:
            return initiator in (
                SupplementalInitiatorType.GOVERNMENT_INITIATED,
                SupplementalInitiatorType.GOVERNMENT_INITIATED.value,
            )
        if not hasattr(chained_report, "history") or not chained_report.history:
            return False

        for history_item in sorted(chained_report.history, key=lambda h: h.create_date):
            if (
                hasattr(history_item, "status")
                and hasattr(history_item.status, "status")
                and history_item.status.status == ComplianceReportStatusEnum.Draft.value
                and hasattr(history_item, "user_profile")
                and hasattr(history_item.user_profile, "organization")
                and history_item.user_profile.organization is None
            ):
                return True
            if hasattr(history_item, "status") and getattr(history_item.status, "status", None) == ComplianceReportStatusEnum.Draft.value:
                return False

        return False

    @service_handler
    async def get_compliance_report_chain(
        self,
        report_id: int,
        user: UserProfile,
    ) -> ChainedComplianceReportSchema:
        """
        Fetches a specific compliance report by ID.
        """
        report = await self.get_compliance_report_by_id(report_id, user)

        compliance_report_chain = await self.repo.get_compliance_report_chain(
            report.compliance_report_group_uuid
        )

        # Convert SQLAlchemy objects to Pydantic schemas to avoid async context issues
        compliance_report_chain = [
            ComplianceReportBaseSchema.model_validate(report)
            for report in compliance_report_chain
        ]

        is_newest = report.version == max(
            r.version for r in compliance_report_chain
        )
        had_been_assessed = any(
            report.current_status.status
            in (
                ComplianceReportStatusEnum.Assessed.value,
                ComplianceReportStatusEnum.Exempted.value,
            )
            for report in compliance_report_chain
        )

        has_government_reassessment_in_progress = any(
            (chained_report.version > report.version)
            and chained_report.supplemental_initiator
            == SupplementalInitiatorType.GOVERNMENT_REASSESSMENT.value
            and chained_report.current_status.status
            == ComplianceReportStatusEnum.Analyst_adjustment.value
            for chained_report in compliance_report_chain
        )

        create_supplemental_enabled = None
        if getattr(user, "is_government", None) is False:
            compliance_year = self._extract_compliance_year(
                report.compliance_period.description
            )
            if compliance_year is not None:
                if compliance_year in configured_years():
                    year_config = await self.report_opening_repo.ensure_year(
                        compliance_year
                    )
                else:
                    year_config = await self.report_opening_repo.get_year(
                        compliance_year
                    )
                if year_config is not None:
                    create_supplemental_enabled = (
                        year_config.create_supplemental_enabled
                    )

        filtered_chain = [
            chained_report
            for chained_report in compliance_report_chain
            if (
                can_access_report(user, chained_report)
                and (
                    chained_report.version <= report.version
                    or self.is_supplemental_requested_by_gov_user(chained_report)
                )
            )
        ]

        # Apply masking to each report in the chain
        masked_chain = self._mask_report_status(filtered_chain, user)
        # Apply history masking to each report in the chain
        masked_chain = [
            self._mask_report_status_for_history(report, user)
            for report in masked_chain
        ]
        return ChainedComplianceReportSchema(
            report=report,
            chain=masked_chain,
            is_newest=is_newest,
            had_been_assessed=had_been_assessed,
            has_government_reassessment_in_progress=has_government_reassessment_in_progress,
            create_supplemental_enabled=create_supplemental_enabled,
        )

    @service_handler
    async def get_compliance_report_by_id(
        self,
        report_id: int,
        user: UserProfile,
    ) -> ComplianceReportBaseSchema:
        """
        Fetches a specific compliance report by ID.
        """
        validated_report = await self.repo.get_compliance_report_schema_by_id(report_id)
        if validated_report is None:
            raise DataNotFoundException("Compliance report not found.")

        masked_report = self._mask_report_status([validated_report], user)[0]

        history_masked_report = self._mask_report_status_for_history(
            masked_report, user
        )

        return history_masked_report

    @staticmethod
    def _is_finalized_report(report) -> bool:
        """
        True when the report's assessment is final (Assessed / Exempted).

        A finalized report owns an Adjustment transaction that is part of the
        organization's ledger. Superseding it with a reassessment must never
        release, reserve or otherwise touch that transaction: the reassessment
        reports its change *relative* to the assessment (Lines 15 and 20).
        Works for both ORM models (enum status) and chain schemas (str status).
        """
        status = getattr(getattr(report, "current_status", None), "status", None)
        if isinstance(status, ComplianceReportStatusEnum):
            status = status.value
        return status in (
            ComplianceReportStatusEnum.Assessed.value,
            ComplianceReportStatusEnum.Exempted.value,
        )

    async def _reinstate_previous_transaction(self, report: ComplianceReport):
        """
        Finds the previous report in the chain and reinstates its transaction.
        This is used when a superseding report (e.g. analyst adjustment) is deleted.

        Only a transaction that was *released* when the superseding report was
        created (the previous report was Submitted and holding a Reserved
        transaction) is put back into play. A previous report that is already
        Assessed / Exempted owns a finalized Adjustment transaction that was
        never released; flipping it to Reserved would silently remove the
        issued units from the organization's balance.
        """
        if report.version == 0:
            return  # Nothing to reinstate

        report_chain = await self.repo.get_compliance_report_chain(
            report.compliance_report_group_uuid
        )
        previous_report = next(
            (r for r in report_chain if r.version == report.version - 1), None
        )

        if not previous_report or not previous_report.transaction_id:
            return

        if self._is_finalized_report(previous_report):
            logger.info(
                "Skipping transaction reinstatement: previous report is finalized",
                previous_report_id=previous_report.compliance_report_id,
                transaction_id=previous_report.transaction_id,
            )
            return

        transaction = await self.transaction_repo.get_transaction_by_id(
            previous_report.transaction_id
        )
        if (
            transaction
            and transaction.transaction_action == TransactionActionEnum.Released
        ):
            await self.transaction_repo.reinstate_transaction(
                previous_report.transaction_id
            )

    async def _release_superseded_transaction(self, current_report: ComplianceReport):
        """
        Release the transaction associated with the current report when it's being superseded
        by a government initiated supplemental report or analyst adjustment.

        Only a Submitted report holds a Reserved transaction that must be
        released. An Assessed / Exempted report's transaction is a finalized
        Adjustment and is left untouched (see _is_finalized_report).
        """
        if not current_report.transaction_id:
            return

        if self._is_finalized_report(current_report):
            return

        # Get the full transaction to check its status
        transaction = await self.transaction_repo.get_transaction_by_id(
            current_report.transaction_id
        )

        # Release the transaction if it's currently Reserved
        if (
            transaction
            and transaction.transaction_action == TransactionActionEnum.Reserved
        ):
            await self.transaction_repo.release_transaction(
                current_report.transaction_id,
                organization_id=current_report.organization_id,
            )

    def _mask_report_status_for_history(
        self, report: ComplianceReportBaseSchema, user: UserProfile
    ) -> ComplianceReportBaseSchema:
        is_requesting_user_idir = user_has_roles(user, [RoleEnum.GOVERNMENT])
        is_requesting_user_analyst = user_has_roles(user, [RoleEnum.ANALYST])

        filtered_history = []

        # Statuses to hide from BCeID (non-IDIR) viewers for non-Draft items
        bceid_hidden_statuses = {
            ComplianceReportStatusEnum.Recommended_by_analyst.value,
            ComplianceReportStatusEnum.Recommended_by_manager.value,
        }

        # Statuses to hide from non-Analyst viewers for non-Draft items
        non_analyst_hidden_statuses = {
            ComplianceReportStatusEnum.Analyst_adjustment.value,
        }

        # Statuses typically set by government users, used for name masking fallback
        government_statuses_for_masking = {
            ComplianceReportStatusEnum.Recommended_by_analyst.value,
            ComplianceReportStatusEnum.Recommended_by_manager.value,
            ComplianceReportStatusEnum.Assessed.value,
            ComplianceReportStatusEnum.Exempted.value,
            ComplianceReportStatusEnum.Analyst_adjustment.value,
        }

        # The original always_hidden_statuses set that included Draft is superseded by this new logic.
        # If other statuses were meant to be always hidden, they would need a separate check.

        for h in report.history:
            should_hide_history_item = False

            # Determine if the creator of this history item is an IDIR user (primary check: no organization)
            history_creator_is_idir = bool(
                h.user_profile and not h.user_profile.organization
            )

            # Rule 1: Handling for Draft status
            if h.status.status == ComplianceReportStatusEnum.Draft.value:
                # Hide Draft items created by non-IDIR (supplier) users
                if not history_creator_is_idir:
                    should_hide_history_item = True

            # Rule 2: Handling for non-Draft statuses
            else:
                hide_for_bceid_viewer = (
                    not is_requesting_user_idir
                    and h.status.status in bceid_hidden_statuses
                )
                hide_for_non_analyst_viewer = (
                    not is_requesting_user_analyst
                    and h.status.status in non_analyst_hidden_statuses
                )

                if hide_for_bceid_viewer or hide_for_non_analyst_viewer:
                    should_hide_history_item = True

            if should_hide_history_item:
                continue

            # Mask creator name if the requesting user is BCeID (non-IDIR)
            # and the history item's creator is effectively an IDIR user.
            if not is_requesting_user_idir and h.user_profile:
                # Determine if creator is IDIR for masking purposes.
                # Primary check: history_creator_is_idir (no organization).
                # Fallback: creator has an organization, but status implies government action.
                effective_creator_is_idir_for_masking = history_creator_is_idir
                if (
                    not effective_creator_is_idir_for_masking
                    and h.user_profile.organization
                ):
                    if h.status.status in government_statuses_for_masking:
                        effective_creator_is_idir_for_masking = True

                if effective_creator_is_idir_for_masking:
                    h.display_name = "Government of British Columbia"
                    # The nested profile is also serialized, so masking only
                    # display_name still exposes IDIR first/last names.
                    h.user_profile = h.user_profile.model_copy(
                        update={
                            "first_name": "Government",
                            "last_name": "of British Columbia",
                        }
                    )

            filtered_history.append(h)

        report.history = filtered_history
        return report

    @service_handler
    async def get_all_org_reported_years(
        self, organization_id: int
    ) -> List[CompliancePeriodBaseSchema]:
        return await self.repo.get_all_org_reported_years(organization_id)

    @service_handler
    async def get_report_year_navigation(
        self, report_id: int, user: UserProfile
    ) -> ComplianceReportYearNavigationSchema:
        # Get previous/next reports for the same supplier and period.
 
        current_report = await self.repo.get_compliance_report_by_id(report_id)
        if current_report is None:
            raise DataNotFoundException("Compliance report not found.")

        current_period = current_report.compliance_period.description

        previous_report, next_report = await self.repo.get_adjacent_year_reports(
            organization_id=current_report.organization_id,
            current_period_description=current_period,
            user=user,
        )

        def _to_item(
            report,
        ) -> ComplianceReportYearNavigationItemSchema | None:
            if report is None:
                return None
            return ComplianceReportYearNavigationItemSchema(
                compliance_report_id=report.compliance_report_id,
                compliance_period=report.compliance_period.description,
            )

        return ComplianceReportYearNavigationSchema(
            current_compliance_period=current_period,
            previous=_to_item(previous_report),
            next=_to_item(next_report),
        )

    def _model_to_dict(self, record) -> dict:
        """Safely convert a model to a dict, skipping lazy-loaded attributes that raise errors."""
        result = {}
        for key, value in record.__dict__.items():
            if key == "_sa_instance_state":
                continue
            try:
                result[key] = value
            except Exception:
                result[key] = None
        return result

    def _remove_draft_entries(
        self, report: ComplianceReportBaseSchema
    ) -> Union[ComplianceReportBaseSchema, None]:
        """
        Removes 'Draft' entries from the report history.
        """
        # Filter out 'Draft' from the history
        new_history = [
            h
            for h in report.history
            if h.status.status != ComplianceReportStatusEnum.Draft.value
        ]
        report.history = new_history

        return report

    def _remove_draft_reports(
        self, reports: List[ComplianceReportBaseSchema]
    ) -> List[ComplianceReportBaseSchema]:
        """
        Removes 'Draft' reports from the compliance report chain.
        """
        filtered = []
        for r in reports:
            if r.current_status.status == ComplianceReportStatusEnum.Draft.value:
                continue
            filtered.append(r)
        return filtered

    @service_handler
    async def get_compliance_report_statuses(
        self, user: UserProfile
    ) -> List[ComplianceReportStatusSchema]:
        """
        Fetches all compliance report statuses.
        """
        statuses = await self.repo.get_compliance_report_statuses()
        if user_has_roles(user, [RoleEnum.GOVERNMENT]):
            statuses = [
                s
                for s in statuses
                if s.status not in [ComplianceReportStatusEnum.Draft]
            ]
        else:
            statuses = [
                s
                for s in statuses
                if s.status
                not in [
                    ComplianceReportStatusEnum.Recommended_by_analyst,
                    ComplianceReportStatusEnum.Recommended_by_manager,
                    ComplianceReportStatusEnum.Not_recommended_by_analyst,
                    ComplianceReportStatusEnum.Not_recommended_by_manager,
                    ComplianceReportStatusEnum.Analyst_adjustment,
                    ComplianceReportStatusEnum.Supplemental_requested,
                ]
            ]
        return statuses

    @service_handler
    async def get_changelog_data(
        self,
        compliance_report_group_uuid: str,
        data_type: Literal[
            "fuel_supplies",
            "fuel_exports",
            "notional_transfers",
            "other_uses",
            "allocation_agreements",
        ],
        user: UserProfile,
    ) -> List:

        data_map = {
            "fuel_supplies": {
                "model": FuelSupply,
                "dto": ChangelogFuelSuppliesDTO,
                "id_field": "fuel_supply_id",
                "relationships": [
                    ("fuel_supplies", "fuel_type"),
                    ("fuel_supplies", "fuel_category"),
                    ("fuel_supplies", "fuel_code"),
                    ("fuel_supplies", "end_use_type"),
                    ("fuel_supplies", "provision_of_the_act"),
                ],
            },
            "fuel_exports": {
                "model": FuelExport,
                "dto": ChangelogFuelExportsDTO,
                "id_field": "fuel_export_id",
                "relationships": [
                    ("fuel_exports", "fuel_type"),
                    ("fuel_exports", "fuel_category"),
                    ("fuel_exports", "fuel_code"),
                    ("fuel_exports", "end_use_type"),
                    ("fuel_exports", "provision_of_the_act"),
                ],
            },
            "notional_transfers": {
                "model": NotionalTransfer,
                "dto": ChangelogNotionalTransfersDTO,
                "id_field": "notional_transfer_id",
                "relationships": [
                    ("notional_transfers", "fuel_category"),
                ],
            },
            "other_uses": {
                "model": OtherUses,
                "dto": ChangelogOtherUsesDTO,
                "id_field": "other_uses_id",
                "relationships": [
                    ("other_uses", "fuel_type"),
                    ("other_uses", "fuel_category"),
                    ("other_uses", "fuel_code"),
                    ("other_uses", "expected_use"),
                    ("other_uses", "provision_of_the_act"),
                ],
            },
            "allocation_agreements": {
                "model": AllocationAgreement,
                "dto": ChangelogAllocationAgreementsDTO,
                "id_field": "allocation_agreement_id",
                "relationships": [
                    ("allocation_agreements", "allocation_transaction_type"),
                    ("allocation_agreements", "fuel_type"),
                    ("allocation_agreements", "fuel_category"),
                    ("allocation_agreements", "fuel_code"),
                    ("allocation_agreements", "provision_of_the_act"),
                ],
            },
        }

        if data_type not in data_map:
            raise ValueError(f"Invalid data_type: {data_type}")

        config = data_map[data_type]
        dto = config["dto"]
        id_field = config["id_field"]

        reports = await self.repo.get_changelog_data(
            compliance_report_group_uuid, config, user
        )

        if not reports or len(reports) == 0:
            return []

        group_map = defaultdict(dict)
        create_date_map = {}
        original_order = []

        # Function to create a deep copy of an object
        def make_deep_copy(obj):
            if hasattr(obj, "model_dump") and callable(obj.model_dump):
                # For Pydantic models
                data = obj.model_dump()
                return type(obj)(**data)
            else:
                # Fallback to create a copy by serializing/deserializing
                return copy.deepcopy(obj)

        for report in reports:
            for data in getattr(report, data_type) or []:
                if (
                    hasattr(data, "compliance_units")
                    and data.compliance_units is not None
                ):
                    data.compliance_units = round(data.compliance_units)
                group_map[data.group_uuid][data.version] = data
                # Store the create_date for sorting purposes (only for the first time we see this group_uuid)
                if data.group_uuid not in create_date_map:
                    create_date_map[data.group_uuid] = data.create_date or datetime.min.replace(tzinfo=timezone.utc)
                    # Track the original order of items based on creation
                    if data.action_type == ActionTypeEnum.CREATE:
                        original_order.append(data.group_uuid)

        if not original_order:
            original_order = sorted(
                create_date_map.keys(), key=lambda uuid: create_date_map[uuid]
            )
        grouped_fs_reports = []

        for report in reports:
            seen_ids = set()
            items = []

            for data in getattr(report, data_type) or []:
                data_copy = make_deep_copy(data)
                items.append(data_copy)
                seen_ids.add(getattr(data_copy, id_field))

                if data_copy.action_type == ActionTypeEnum.UPDATE:
                    prev = make_deep_copy(
                        group_map[data_copy.group_uuid].get(data_copy.version - 1)
                    )
                    if prev and getattr(prev, id_field) not in seen_ids:
                        diff = []
                        for key, value in data_copy.__dict__.items():
                            prev_value = getattr(prev, key, None)

                            # Handle object comparisons, especially relations
                            def get_comparable_value(val):
                                if val is None:
                                    return None
                                if isinstance(val, (str, int, float, bool)):
                                    return val
                                # For relations, try to get the ID
                                if hasattr(val, "id"):
                                    return val.id
                                # Try foreign key pattern (e.g., fuel_type_id)
                                if hasattr(val, f"{key}_id"):
                                    return getattr(val, f"{key}_id")
                                return str(val)

                            if get_comparable_value(prev_value) != get_comparable_value(
                                value
                            ):
                                camel_case_key = key.split("_")[0] + "".join(
                                    x.capitalize() for x in key.split("_")[1:]
                                )
                                diff.append(camel_case_key)
                        # if the diff contains q1Quantity, q2Quantity, q3Quantity, or q4Quantity, ensure totalQuantity is also included
                        quantity_fields = {
                            "q1Quantity",
                            "q2Quantity",
                            "q3Quantity",
                            "q4Quantity",
                        }
                        if any(field in diff for field in quantity_fields):
                            diff.append("totalQuantity")
                        prev.diff = diff
                        prev.updated = True
                        prev.action_type = ActionTypeEnum.UPDATE
                        data_copy.diff = diff

                        items.append(prev)
                        seen_ids.add(getattr(prev, id_field))

            # Sort items by their original create_date to maintain initial entry order
            items.sort(key=lambda x: create_date_map.get(x.group_uuid, datetime.max.replace(tzinfo=timezone.utc)))
            grouped_fs_reports.append(
                dto(
                    nickname=report.nickname,
                    version=report.version,
                    compliance_report_id=report.compliance_report_id,
                    **{data_type: items},
                )
            )

        latest_entries = {}

        for group_uuid, versions in group_map.items():
            latest_version = max(versions.keys())
            latest_item = versions[latest_version]
            if (
                hasattr(latest_item, "compliance_units")
                and latest_item.compliance_units is not None
            ):
                latest_item.compliance_units = round(latest_item.compliance_units)

            if latest_item.action_type == ActionTypeEnum.DELETE:
                continue

            latest_entries[group_uuid] = latest_item

        latest_entries_list = list(latest_entries.values())
        # Convert to list and sort by original create_date
        latest_entries_list.sort(
            key=lambda x: create_date_map.get(x.group_uuid, datetime.max.replace(tzinfo=timezone.utc))
        )

        grouped_fs_reports.insert(
            0,
            dto(
                nickname="Current State",
                version=reports[0].version,
                compliance_report_id=reports[0].compliance_report_id,
                **{data_type: latest_entries_list},
            ),
        )

        return grouped_fs_reports

    @service_handler
    async def assign_analyst_to_report(
        self, report_id: int, assigned_analyst_id: int, user: UserProfile
    ) -> None:
        """
        Assign or unassign an analyst to/from a compliance report.
        """
        compliance_report = await self.repo.get_compliance_report_by_id(report_id)
        if not compliance_report:
            raise DataNotFoundException("Compliance report not found")

        # Validate that the assigned analyst exists and has the correct role
        if assigned_analyst_id:
            await self._validate_analyst_eligibility(assigned_analyst_id)

        # Update the assignment
        await self.repo.assign_analyst_to_report(report_id, assigned_analyst_id)

    @service_handler
    async def get_available_analysts(self) -> List:
        """
        Get a list of all active IDIR users with Analyst role for assignment dropdown.
        """
        from lcfs.web.api.compliance_report.schema import AssignedAnalystSchema

        analysts = await self.repo.get_active_idir_analysts()
        analyst_list = [
            AssignedAnalystSchema.model_validate(analyst) for analyst in analysts
        ]

        return analyst_list
