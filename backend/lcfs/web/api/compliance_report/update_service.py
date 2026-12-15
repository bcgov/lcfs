import json
from typing import Tuple

from fastapi import Depends, HTTPException

from lcfs.db.models import UserProfile
from lcfs.db.models.compliance import ComplianceReportSummary
from lcfs.db.models.compliance.ComplianceReport import (
    ComplianceReport,
    SupplementalInitiatorType,
)
from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.db.models.transaction.Transaction import TransactionActionEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.compliance_report.repo import ComplianceReportRepository
from lcfs.web.api.compliance_report.schema import (
    RETURN_STATUS_MAPPER,
    ComplianceReportUpdateSchema,
    ReturnStatus,
    ComplianceReportBaseSchema,
)
from lcfs.web.api.compliance_report.summary_repo import (
    ComplianceReportSummaryRepository,
)
from lcfs.web.api.compliance_report.summary_service import (
    ComplianceReportSummaryService,
)
from lcfs.web.api.compliance_report.workflow import (
    ensure_report_transition,
    ensure_report_fields,
)
from lcfs.web.api.notification.schema import (
    COMPLIANCE_REPORT_STATUS_NOTIFICATION_MAPPER,
    NotificationMessageSchema,
    NotificationRequestSchema,
)
from lcfs.web.api.notification.services import NotificationService
from lcfs.web.api.organizations.services import OrganizationsService
from lcfs.web.api.organization_snapshot.repo import OrganizationSnapshotRepository
from lcfs.web.api.organization_snapshot.schema import OrganizationSnapshotSchema
from lcfs.web.api.role.schema import user_has_roles
from lcfs.web.api.transaction.services import TransactionsService
from lcfs.web.exception.exceptions import DataNotFoundException, ServiceException
import structlog

logger = structlog.get_logger(__name__)


# Import TYPE_CHECKING to avoid circular imports at runtime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from lcfs.web.api.charging_equipment.repo import ChargingEquipmentRepository
    from lcfs.web.api.final_supply_equipment.repo import (
        FinalSupplyEquipmentRepository,
    )


class ComplianceReportUpdateService:
    def __init__(
        self,
        repo: ComplianceReportRepository = Depends(),
        summary_repo: ComplianceReportSummaryRepository = Depends(),
        summary_service: ComplianceReportSummaryService = Depends(),
        org_service: OrganizationsService = Depends(OrganizationsService),
        trx_service: TransactionsService = Depends(TransactionsService),
        notfn_service: NotificationService = Depends(NotificationService),
        org_snapshot_repo: OrganizationSnapshotRepository = Depends(
            OrganizationSnapshotRepository
        ),
    ):
        self.summary_repo = summary_repo
        self.repo = repo
        self.summary_service = summary_service
        self.org_service = org_service
        self.trx_service = trx_service
        self.notfn_service = notfn_service
        self.org_snapshot_repo = org_snapshot_repo
        self._charging_equipment_repo = None
        self._charging_equipment_service = None
        self._fse_repo = None

    @property
    def charging_equipment_repo(self) -> "ChargingEquipmentRepository":
        """Lazy-load charging equipment repository to avoid circular imports."""
        if self._charging_equipment_repo is None:
            from lcfs.web.api.charging_equipment.repo import (
                ChargingEquipmentRepository,
            )

            self._charging_equipment_repo = ChargingEquipmentRepository(db=self.repo.db)
        return self._charging_equipment_repo

    @property
    def charging_equipment_service(self):
        """Lazy-load charging equipment service for equipment/site synchronization."""
        if self._charging_equipment_service is None:
            from lcfs.web.api.charging_equipment.services import ChargingEquipmentServices

            repo = self.charging_equipment_repo
            # Reuse the same DB session so operations share a transaction context
            self._charging_equipment_service = ChargingEquipmentServices(
                repo=repo, session=self.repo.db
            )
        return self._charging_equipment_service

    @property
    def final_supply_equipment_repo(self) -> "FinalSupplyEquipmentRepository":
        """Lazy-load final supply equipment repository for report-equipment sync."""
        if self._fse_repo is None:
            from lcfs.web.api.final_supply_equipment.repo import (
                FinalSupplyEquipmentRepository,
            )

            self._fse_repo = FinalSupplyEquipmentRepository(
                db=self.repo.db
            )
        return self._fse_repo

    async def update_compliance_report(
        self,
        report_id: int,
        report_data: ComplianceReportUpdateSchema,
        user: UserProfile,
    ) -> ComplianceReportBaseSchema:
        """Updates an existing compliance report."""
        # Get and validate report
        await self.repo.lock_compliance_report_group(report_id)
        await self.repo.lock_compliance_report_row(report_id)
        report = await self.repo.get_compliance_report_by_id(report_id, refresh=True)
        if not report:
            raise DataNotFoundException(f"Compliance report with ID {report_id} not found")

        # Refuse a status the workflow does not allow from the stored one,
        # before anything is changed.
        ensure_report_transition(user, report, report_data.status)
        ensure_report_fields(user, report_data)

        existing_draft = await self.repo.get_draft_report_by_group_uuid(
            report.compliance_report_group_uuid
        )
        if existing_draft and existing_draft.version > report.version:
            raise HTTPException(status_code=409, detail="This report has been superseded by a draft supplemental report.")

        # Store original status
        current_status = report_data.status
        previous_status = getattr(report.current_status, "status", None)

        # Handle status changes
        if report_data.status in [status.value for status in ReturnStatus]:
            new_status, status_has_changed = await self._handle_return_status(
                report_data, report
            )
            report_data.status = new_status

            # Handle "Return to supplier" - unlock summary to allow refresh again.
            # Only the submission's reservation goes; a confirmed transaction
            # is an assessment result and is never undone this way.
            if current_status == ReturnStatus.SUPPLIER.value:
                if report.transaction_id and not (
                    await self.trx_service.repo.delete_reserved_transaction(
                        report.transaction_id, report_id
                    )
                ):
                    raise HTTPException(
                        status_code=409,
                        detail="This report's transaction is final; it cannot be returned to the supplier.",
                    )
                await self.summary_repo.reset_summary_lock(report.compliance_report_id)
            # Handle "Return to analyst" - unlock summary to allow refresh again
            elif current_status == ReturnStatus.ANALYST.value:
                await self.summary_repo.reset_summary_lock(report.compliance_report_id)
        else:
            # Handle normal status change
            status_has_changed = report.current_status.status != getattr(
                ComplianceReportStatusEnum, report_data.status.replace(" ", "_")
            )

        # Get new status object
        new_status = await self.repo.get_compliance_report_status_by_desc(
            report_data.status
        )

        # Update report
        report.current_status = new_status
        for field in ("supplemental_note", "assessment_statement"):
            if field in report_data.model_fields_set:
                setattr(report, field, getattr(report_data, field))

        # Handle non-assessment flag changes
        if report_data.is_non_assessment is not None:
            old_is_non_assessment = report.is_non_assessment
            report.is_non_assessment = report_data.is_non_assessment

            # If changing TO non-assessment, lock summary
            if not old_is_non_assessment and report_data.is_non_assessment:
                # Lock the summary since this report won't go through normal assessment workflow
                await self._calculate_and_lock_summary(
                    report, user, skip_can_sign_check=True
                )

        # Handle exemption flag changes
        if report_data.is_renewable_fuel_exempted is not None:
            report.is_renewable_fuel_exempted = report_data.is_renewable_fuel_exempted
        if report_data.is_low_carbon_fuel_exempted is not None:
            report.is_low_carbon_fuel_exempted = report_data.is_low_carbon_fuel_exempted

        # Auto-transition to Exempted when assessed with exemption flags set
        if (
            new_status.status == ComplianceReportStatusEnum.Assessed
            and (
                report.is_renewable_fuel_exempted
                or report.is_low_carbon_fuel_exempted
            )
        ):
            new_status = await self.repo.get_compliance_report_status_by_desc(
                ComplianceReportStatusEnum.Exempted.value
            )
            report.current_status = new_status

        updated_report = await self.repo.update_compliance_report(report)

        # Handle status change related actions
        if status_has_changed:
            if self._is_direct_assessment_from_analyst_adjustment(
                previous_status, new_status.status
            ):
                await self._recommend_before_direct_assessment(report, user)
            await self.handle_status_change(report, new_status.status, user)
        if status_has_changed or current_status in [status.value for status in ReturnStatus]:
            if current_status in [status.value for status in ReturnStatus]:
                await self.repo.add_compliance_report_history(report, user, is_return=True)
            else:
                await self.repo.add_compliance_report_history(report, user)

        # Handle notifications only for workflow transitions and return statuses (not for other edits)
        return_status_values = [status.value for status in ReturnStatus]
        if status_has_changed or current_status in return_status_values:
            await self._perform_notification_call(report, current_status, user)

        return updated_report

    async def _perform_notification_call(self, report, status, user: UserProfile):
        """Send notifications based on the current status of the compliance report."""
        status_mapper = status.replace(" ", "_")
        notifications = COMPLIANCE_REPORT_STATUS_NOTIFICATION_MAPPER.get(
            (
                ComplianceReportStatusEnum[status_mapper]
                if status_mapper in ComplianceReportStatusEnum.__members__
                else status
            ),
            None,
        )
        message_data = {
            "service": "ComplianceReport",
            "id": report.compliance_report_id,
            "transactionId": report.transaction_id,
            "compliancePeriod": report.compliance_period.description,
            "status": status.lower(),
        }
        notification_data = NotificationMessageSchema(
            type=f"Compliance report {status.lower().replace('return', 'returned')}",
            related_transaction_id=f"CR{report.compliance_report_id}",
            message=json.dumps(message_data),
            related_organization_id=report.organization_id,
            origin_user_profile_id=user.user_profile_id,
        )
        if notifications and isinstance(notifications, list):
            await self.notfn_service.send_notification(
                NotificationRequestSchema(
                    notification_types=notifications,
                    notification_data=notification_data,
                )
            )

    async def handle_status_change(
        self,
        report: ComplianceReport,
        new_status: ComplianceReportStatusEnum,
        user: UserProfile,
    ):
        """Handle status-specific actions based on the new status."""
        status_handlers = {
            ComplianceReportStatusEnum.Draft: self.handle_draft_status,
            ComplianceReportStatusEnum.Submitted: self.handle_submitted_status,
            ComplianceReportStatusEnum.Analyst_adjustment: self.handle_analyst_adjustment_status,
            ComplianceReportStatusEnum.Recommended_by_analyst: self.handle_recommended_by_analyst_status,
            ComplianceReportStatusEnum.Recommended_by_manager: self.handle_recommended_by_manager_status,
            ComplianceReportStatusEnum.Assessed: self.handle_assessed_status,
            ComplianceReportStatusEnum.Exempted: self.handle_exempted_status,
        }

        handler = status_handlers.get(new_status)
        if handler:
            await handler(report, user)
        else:
            raise ServiceException(f"Unsupported status change to {new_status}")

    @staticmethod
    def _is_direct_assessment_from_analyst_adjustment(
        previous_status: ComplianceReportStatusEnum,
        new_status: ComplianceReportStatusEnum,
    ) -> bool:
        """True when a report goes from Analyst adjustment straight to
        Assessed (or Exempted, which an assessment becomes when exemption
        flags are set), skipping both Recommended steps."""
        if previous_status != ComplianceReportStatusEnum.Analyst_adjustment:
            return False
        return new_status in (
            ComplianceReportStatusEnum.Assessed,
            ComplianceReportStatusEnum.Exempted,
        )

    async def _recommend_before_direct_assessment(
        self, report: ComplianceReport, user: UserProfile
    ):
        """Do the Recommended by analyst work for a Director's direct assessment.

        That step locks the summary, auto-validates FSE (2024+) and reserves
        Line 20, all of which assessment depends on. Running it first gives
        the same end state as Recommend as Analyst, Recommend as Manager and
        Assess. Recommended by manager has no side effects to repeat. Only the
        final status is written to the history.
        """
        has_director_role = user_has_roles(
            user, [RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR]
        )
        if not has_director_role:
            raise HTTPException(status_code=403, detail="Forbidden.")

        await self.handle_recommended_by_analyst_status(report, user)

    async def _check_report_exists(self, report_id: int) -> ComplianceReport:
        """Verify report exists and return it."""
        report = await self.repo.get_compliance_report_by_id(report_id)
        if not report:
            raise DataNotFoundException(
                f"Compliance report with ID {report_id} not found"
            )
        return report

    async def handle_draft_status(self, report: ComplianceReport, user: UserProfile):
        """Handle actions when a report is set to Draft status."""
        # Implement logic for Draft status
        has_supplier_role = user_has_roles(user, [RoleEnum.SUPPLIER])
        if not has_supplier_role:
            raise HTTPException(status_code=403, detail="Forbidden.")

    async def _handle_return_status(
        self, report_data: ComplianceReportUpdateSchema, report: ComplianceReport
    ) -> Tuple[str, bool]:
        """Handle return status logic and return new status and change flag."""
        # Check if this is a government adjustment being returned to analyst
        if (
            report_data.status == ReturnStatus.ANALYST.value
            and report.supplemental_initiator
            == SupplementalInitiatorType.GOVERNMENT_REASSESSMENT
        ):
            # Government adjustments should return to "Analyst adjustment" status, not "Submitted"
            return ComplianceReportStatusEnum.Analyst_adjustment.value, False

        # Default mapping for all other cases
        mapped_status = RETURN_STATUS_MAPPER.get(report_data.status)
        return mapped_status, False

    async def handle_submitted_status(
        self, report: ComplianceReport, user: UserProfile
    ):
        """Handle actions when a report is submitted."""
        has_supplier_roles = user_has_roles(
            user, [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY]
        )
        if not has_supplier_roles:
            raise HTTPException(status_code=403, detail="Forbidden.")

        # Serialise concurrent submissions of the same report. Without this
        # lock the idempotency check below is a TOCTOU race: two in-flight
        # requests both read transaction_id=NULL, both create a Reserved
        # transaction, and the second UPDATE leaves the first row orphaned
        # (incident 4368 follow-up — the original hotfix only closed the
        # sequential repeat-click window). The lock returns the freshly
        # persisted transaction_id; we sync it back onto the report so the
        # rest of the handler can't act on a stale in-memory value.
        persisted_transaction_id = await self.repo.lock_compliance_report_row(
            report.compliance_report_id
        )
        report.transaction_id = persisted_transaction_id

        # Idempotency guard. If a Reserved transaction already exists for
        # this report, a prior submission already ran — re-running here
        # would mint a duplicate Reserved row, re-send notifications, and
        # corrupt the org's available_balance.
        existing_reserve = await self._fetch_reserved_transaction_for_report(
            report
        )
        if existing_reserve is not None:
            logger.warning(
                "compliance_report.submit.duplicate_blocked",
                report_id=report.compliance_report_id,
                existing_transaction_id=existing_reserve.transaction_id,
                user=user.keycloak_username,
            )
            raise HTTPException(
                status_code=409,
                detail=(
                    "This report has already been submitted. "
                    "Refresh the page to see the current state."
                ),
            )

        # Validate organization details are complete before submission
        await self._validate_organization_details_for_submission(
            report.compliance_report_id
        )

        # FSE reporting did not exist before 2024. Skip all FSE submission logic
        # for legacy years so we do not mutate FSE data or block submission on
        # validations that should not apply.
        compliance_year = int(report.compliance_period.description)
        if compliance_year >= 2024:
            if report.compliance_report_group_uuid:
                await self.final_supply_equipment_repo.sync_reporting_associations_to_latest_equipment(
                    report.compliance_report_group_uuid,
                    report.organization_id,
                )

            # Only act on FSE that were decommissioned before the report's
            # compliance period. Equipment retired during or after the reported
            # year was still valid for that year (e.g. a 2024 report must not be
            # blocked by a 2025 decommission), so it stays reportable. Inside
            # this guard the compliance year is already a valid int.
            if report.supplemental_initiator is None:
                await self.final_supply_equipment_repo.deactivate_decommissioned_fse_for_report(
                    report.compliance_report_group_uuid,
                    compliance_year=compliance_year,
                )

            has_decommissioned_fse = (
                await self.final_supply_equipment_repo.has_decommissioned_fse_in_report(
                    report.compliance_report_group_uuid,
                    only_active=True,
                    compliance_year=compliance_year,
                )
            )
            if has_decommissioned_fse:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "This draft report includes decommissioned FSE. Remove or deactivate those rows before submission."
                    ),
                )

            # Auto-submit all FSE records in Draft or Updated status to Submitted status
            await self.charging_equipment_service.auto_submit_equipment_for_report(
                report.compliance_report_id, report.organization_id
            )

        # Ensure summary exists and snapshot user-entered lines before transaction creation
        calculated_summary = (
            await self.summary_service.calculate_compliance_report_summary(
                report.compliance_report_id
            )
        )
        report.summary = report.summary or calculated_summary

        credit_change = report.summary.line_20_surplus_deficit_units
        reserve_units = await self._create_or_update_reserve_transaction(
            credit_change, report
        )
        await self.repo.update_compliance_report(report)

        return report.summary

    async def handle_analyst_adjustment_status(
        self, report: ComplianceReport, user: UserProfile
    ):
        """Handle actions when a report is Recommended by analyst."""
        # Implement logic for Recommended by analyst status - Directors can also recommend
        has_analyst_or_director_role = user_has_roles(
            user, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST]
        ) or user_has_roles(user, [RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR])
        if not has_analyst_or_director_role:
            raise HTTPException(status_code=403, detail="Forbidden.")

    async def handle_recommended_by_analyst_status(
        self, report: ComplianceReport, user: UserProfile
    ):
        """Handle actions when a report is Recommended by analyst."""
        # Check if a newer draft exists, preventing further action on this report
        existing_draft = await self.repo.get_draft_report_by_group_uuid(
            report.compliance_report_group_uuid
        )
        if existing_draft and existing_draft.version > report.version:
            raise HTTPException(
                status_code=409,
                detail="This report has been superseded by a draft supplemental report and cannot be processed further.",
            )

        # Implement logic for Recommended by analyst status - Directors can also recommend
        has_analyst_or_director_role = user_has_roles(
            user, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST]
        ) or user_has_roles(user, [RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR])
        if not has_analyst_or_director_role:
            raise HTTPException(status_code=403, detail="Forbidden.")

        # FSE reporting did not exist before 2024. Skip FSE auto-validation for
        # legacy years so analyst adjustments/reassessments of pre-2024 reports
        # do not mutate FSE data — mirroring the supplier submission guard in
        # handle_submitted_status.
        compliance_year = int(report.compliance_period.description)
        if compliance_year >= 2024:
            # Auto-validate all submitted FSE records associated with this report
            await self.charging_equipment_service.auto_validate_equipment_for_report(
                report.compliance_report_id, report.organization_id
            )

        # Lock the summary when report is recommended by analyst - this is the snapshot point
        await self._calculate_and_lock_summary(report, user, skip_can_sign_check=True)

        # For analyst adjustments/reassessments, create a Reserved transaction
        # to hold credits while the adjustment is pending director approval.
        # This mirrors the reserve created at submission for supplier reports.
        if (
            report.supplemental_initiator
            == SupplementalInitiatorType.GOVERNMENT_REASSESSMENT
            and report.summary
        ):
            credit_change = report.summary.line_20_surplus_deficit_units
            if credit_change != 0:
                # Same TOCTOU race as supplier submission — two analysts
                # (or one analyst clicking twice) both reading
                # transaction_id=NULL would each mint a Reserved row.
                # Serialise via the same row lock and resync the
                # in-memory transaction_id from the persisted value.
                persisted_transaction_id = (
                    await self.repo.lock_compliance_report_row(
                        report.compliance_report_id
                    )
                )
                report.transaction_id = persisted_transaction_id
                await self._create_or_update_reserve_transaction(
                    credit_change, report
                )

        await self.repo.update_compliance_report(report)

    async def handle_recommended_by_manager_status(
        self, report: ComplianceReport, user: UserProfile
    ):
        """Handle actions when a report is Recommended by manager."""
        # Check if a newer draft exists, preventing further action on this report
        existing_draft = await self.repo.get_draft_report_by_group_uuid(
            report.compliance_report_group_uuid
        )
        if existing_draft and existing_draft.version > report.version:
            raise HTTPException(
                status_code=409,
                detail="This report has been superseded by a draft supplemental report and cannot be processed further.",
            )

        # Implement logic for Recommended by manager status
        # Allow Compliance Managers and Directors to recommend to director
        has_compliance_manager_role = user_has_roles(
            user, [RoleEnum.GOVERNMENT, RoleEnum.COMPLIANCE_MANAGER]
        )
        has_director_role = user_has_roles(
            user, [RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR]
        )
        if not (has_compliance_manager_role or has_director_role):
            raise HTTPException(status_code=403, detail="Forbidden.")

        await self.repo.update_compliance_report(report)

    async def handle_assessed_status(self, report: ComplianceReport, user: UserProfile):
        """Handle actions when a report is Assessed."""
        # Check if a newer draft exists, preventing further action on this report
        existing_draft = await self.repo.get_draft_report_by_group_uuid(
            report.compliance_report_group_uuid
        )
        if existing_draft and existing_draft.version > report.version:
            raise HTTPException(
                status_code=409,
                detail="This report has been superseded by a draft supplemental report and cannot be assessed.",
            )

        has_director_role = user_has_roles(
            user, [RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR]
        )
        if not has_director_role:
            raise HTTPException(status_code=403, detail="Forbidden.")

        # Handle transaction creation/update based on assessment type
        if not report.is_non_assessment:
            # For assessment reports: use already-locked summary to create/update transaction
            # Summary should already be locked from "Recommended by Analyst" step
            if not report.summary or not report.summary.is_locked:
                raise HTTPException(
                    status_code=400,
                    detail="Report summary must be locked before assessment. Please ensure the report was recommended by an analyst first.",
                )

            credit_change = report.summary.line_20_surplus_deficit_units

            # Calculate the final adjustment units, capping negative amounts
            # so the org's balance never goes below zero.
            # The remainder (penalty portion) is assumed paid by the supplier.
            final_units = credit_change
            if credit_change < 0:
                await self.org_service.lock_balance(report.organization_id)
                available_balance = (
                    await self.org_service.calculate_available_balance(
                        report.organization_id
                    )
                )
                # If a reserved transaction already exists, it's already reducing
                # available_balance — add it back to get the effective balance
                if (
                    report.transaction
                    and report.transaction.compliance_units < 0
                    and report.transaction.transaction_action
                    == TransactionActionEnum.Reserved
                ):
                    available_balance += abs(report.transaction.compliance_units)

                final_units = -min(
                    abs(credit_change), max(available_balance, 0)
                )

            if report.transaction:
                report.transaction.transaction_action = (
                    TransactionActionEnum.Adjustment
                )
                report.transaction.compliance_units = final_units
                report.transaction.update_user = user.keycloak_username
            elif final_units != 0:
                # No existing transaction (e.g. analyst adjustment flow)
                # Create directly as Adjustment, bypassing reserve validation
                report.transaction = (
                    await self.trx_service.repo.create_transaction(
                        TransactionActionEnum.Adjustment,
                        final_units,
                        report.organization_id,
                    )
                )
        else:
            # For non-assessment reports: summary should already be locked when flag was set
            # Just ensure no transactions exist
            if report.transaction_id:
                deleted = await self.trx_service.repo.delete_reserved_transaction(
                    report.transaction_id, report.compliance_report_id
                )
                if not deleted:
                    raise HTTPException(status_code=409, detail="The report transaction is not reserved.")
                report.transaction_id = None

        await self.repo.update_compliance_report(report)

    async def handle_exempted_status(self, report: ComplianceReport, user: UserProfile):
        """Handle actions when a report is Exempted.

        Behaves like Assessed (finalized, read-only) but skips all financial
        processing — no transactions or balance adjustments are created.
        Summary lines 4, 11, 18, 20, 21 are blanked out.
        """
        # Check if a newer draft exists, preventing further action on this report
        existing_draft = await self.repo.get_draft_report_by_group_uuid(
            report.compliance_report_group_uuid
        )
        if existing_draft and existing_draft.version > report.version:
            raise HTTPException(
                status_code=409,
                detail="This report has been superseded by a draft supplemental report and cannot be exempted.",
            )

        has_director_role = user_has_roles(
            user, [RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR]
        )
        if not has_director_role:
            raise HTTPException(status_code=403, detail="Forbidden.")

        # No financial processing for exempted reports — delete any existing transaction
        if report.transaction_id:
            deleted = await self.trx_service.repo.delete_reserved_transaction(
                report.transaction_id, report.compliance_report_id
            )
            if not deleted:
                raise HTTPException(status_code=409, detail="The report transaction is not reserved.")
            report.transaction_id = None

        # Blank out summary lines based on which exemption applies
        if report.summary:
            if report.is_renewable_fuel_exempted:
                # Line 4: eligible renewable fuel required
                report.summary.line_4_eligible_renewable_fuel_required_gasoline = 0
                report.summary.line_4_eligible_renewable_fuel_required_diesel = 0
                report.summary.line_4_eligible_renewable_fuel_required_jet_fuel = 0
                # Line 11: non-compliance penalty (renewable fuel target)
                report.summary.line_11_non_compliance_penalty_gasoline = 0
                report.summary.line_11_non_compliance_penalty_diesel = 0
                report.summary.line_11_non_compliance_penalty_jet_fuel = 0
            if report.is_low_carbon_fuel_exempted:
                # Line 18: units to be banked
                report.summary.line_18_units_to_be_banked = 0
                # Line 20: surplus/deficit units
                report.summary.line_20_surplus_deficit_units = 0
                # Line 21: surplus/deficit ratio and non-compliance penalty
                report.summary.line_21_surplus_deficit_ratio = 0
                report.summary.line_21_non_compliance_penalty_payable = 0
                # Line 22: recalculate since Line 20 is now 0
                report.summary.line_22_compliance_units_issued = max(
                    report.summary.line_17_non_banked_units_used, 0
                )

        # Generate dynamic exemption assessment statement
        org_name = (
            report.organization.name if report.organization else "the organization"
        )
        exemption_bullets = []
        if report.is_renewable_fuel_exempted:
            exemption_bullets.append(
                "Exemption from the renewable fuel requirement."
            )
        if report.is_low_carbon_fuel_exempted:
            exemption_bullets.append(
                "Exemption from the low carbon fuel requirement."
            )
        if exemption_bullets:
            bullets_text = "\n".join(f"\u00a0\u00a0\u00a0\u00a0\u2022 {b}" for b in exemption_bullets)
            report.assessment_statement = (
                f"Based on your claim for an exemption, and the information submitted "
                f"in this compliance report, {org_name} has been granted:\n\n"
                f"{bullets_text}\n\n"
                f"Exemptions are based on the accuracy of the information provided by "
                f"your organization, which is subject to inspection under the Act. "
                f"Records must be retained in accordance with the Regulation."
            )

        await self.repo.update_compliance_report(report)

    async def _create_or_update_reserve_transaction(self, credit_change, report):
        # Cap against a balance no concurrent request can spend meanwhile.
        await self.org_service.lock_balance(report.organization_id)
        available_balance = await self.org_service.calculate_available_balance(
            report.organization_id
        )
        deadline_balance = None
        if credit_change < 0:
            deadline_balance = await self._calculate_deadline_balance(report)

        effective_available_balance = available_balance
        if deadline_balance is not None:
            effective_available_balance = min(available_balance, deadline_balance)

        units_to_reserve = credit_change
        if credit_change < 0:
            eligible_units = min(
                abs(credit_change),
                max(effective_available_balance, 0),
            )
            units_to_reserve = -eligible_units

        # Defensive: never trust the in-memory relationship alone. If the
        # report row already has a transaction_id pointing at a Reserved row,
        # update *that* row instead of inserting a new one. This is the second
        # line of defence against the duplicate-submission bug — even if a
        # concurrent request bypasses the idempotency guard above, two writers
        # racing here will both see the same persisted transaction_id and
        # update the same row.
        existing_transaction = await self._fetch_reserved_transaction_for_report(
            report
        )

        if existing_transaction is not None:
            existing_transaction.compliance_units = units_to_reserve
            report.transaction = existing_transaction
            report.transaction_id = existing_transaction.transaction_id
        elif credit_change != 0 and (
            effective_available_balance > 0 or credit_change > 0
        ):
            # Only need a Transaction if they have credits or it's a gain
            report.transaction = await self.org_service.adjust_balance(
                transaction_action=TransactionActionEnum.Reserved,
                compliance_units=units_to_reserve,
                organization_id=report.organization_id,
            )

        return units_to_reserve

    async def _fetch_reserved_transaction_for_report(self, report):
        """Return the persisted Reserved transaction for this report, if any.

        Reads through the DB rather than the SQLAlchemy relationship so it
        catches the case where a prior request already created a transaction
        but this request loaded `report.transaction` as None (stale identity
        map / unflushed session / cross-request reload).
        """
        return await self.trx_service.repo.get_reserved_transaction_by_id(
            report.transaction_id
        )

    async def _calculate_deadline_balance(self, report: ComplianceReport) -> int:
        """Credits the report summary counts as held at the March 31 deadline.

        This is Line 17 plus issuance from earlier versions in the report
        group that Line 17 leaves out, the same balance the summary uses to
        split a Line 20 deficit between credits and the Line 21 penalty.
        Reserving against it keeps In Reserve equal to the debit the summary
        shows. Transaction.create_date can't stand in for it: Line 17 places
        transfers, initiative agreements and admin adjustments by effective
        date, so credits recorded after the deadline can still count.
        """
        line_17 = int(report.summary.line_17_non_banked_units_used or 0)

        deferred_prior_issuance = 0
        report_version = getattr(report, "version", None)
        if (
            isinstance(report_version, int)
            and report_version > 0
            and report.compliance_report_group_uuid
        ):
            deferred_prior_issuance = int(
                await self.trx_service.repo.get_prior_group_adjustments_excluded_from_line_17(
                    report.compliance_report_group_uuid,
                    report.organization_id,
                    report.compliance_report_id,
                    int(report.compliance_period.description),
                    report_version,
                )
            )

        return line_17 + deferred_prior_issuance

    async def _calculate_and_lock_summary(
        self, report, user, skip_can_sign_check=False
    ) -> ComplianceReportSummary:
        # Fetch the existing summary from the database, if any
        existing_summary = await self.summary_repo.get_summary_by_report_id(
            report.compliance_report_id
        )
        # Calculate a new summary based on the current report data
        calculated_summary = (
            await self.summary_service.calculate_compliance_report_summary(
                report.compliance_report_id
            )
        )
        # Skip can_sign check for assessment operations
        if not skip_can_sign_check and not calculated_summary.can_sign:
            raise ServiceException("ComplianceReportSummary is not able to be signed")

        # If there's an existing summary, preserve user-edited values
        if existing_summary:
            for row in calculated_summary.renewable_fuel_target_summary:
                if row.line == 6:
                    # Preserve line 6 values (renewable fuel retained)
                    row.gasoline = (
                        existing_summary.line_6_renewable_fuel_retained_gasoline
                        or row.gasoline
                    )
                    row.diesel = (
                        existing_summary.line_6_renewable_fuel_retained_diesel
                        or row.diesel
                    )
                    row.jet_fuel = (
                        existing_summary.line_6_renewable_fuel_retained_jet_fuel
                        or row.jet_fuel
                    )
                elif row.line == 7:
                    # Preserve line 7 values (previously retained)
                    row.gasoline = (
                        existing_summary.line_7_previously_retained_gasoline
                        or row.gasoline
                    )
                    row.diesel = (
                        existing_summary.line_7_previously_retained_diesel or row.diesel
                    )
                    row.jet_fuel = (
                        existing_summary.line_7_previously_retained_jet_fuel
                        or row.jet_fuel
                    )
                elif row.line == 8:
                    # Preserve line 8 values (obligation deferred)
                    row.gasoline = (
                        existing_summary.line_8_obligation_deferred_gasoline
                        or row.gasoline
                    )
                    row.diesel = (
                        existing_summary.line_8_obligation_deferred_diesel or row.diesel
                    )
                    row.jet_fuel = (
                        existing_summary.line_8_obligation_deferred_jet_fuel
                        or row.jet_fuel
                    )
        # Lock the summary to prevent further edits
        calculated_summary.is_locked = True
        # Save the summary
        if report.summary:
            new_summary = await self.summary_repo.save_compliance_report_summary(
                calculated_summary
            )
            report.summary = new_summary
        else:
            # Create new summary if it doesn't exist
            new_summary = await self.summary_repo.add_compliance_report_summary(
                calculated_summary
            )
            report.summary = new_summary
        return report.summary

    async def handle_reassessed_status(self, report: ComplianceReport):
        """Handle actions when a report is Reassessed."""
        # Implement logic for Reassessed status
        pass

    async def _validate_organization_details_for_submission(
        self, compliance_report_id: int
    ) -> None:
        """
        Validates that all required organization details are complete for report submission.
        """
        try:
            snapshot = await self.org_snapshot_repo.get_by_compliance_report_id(
                compliance_report_id
            )
            # Convert to schema for validation
            snapshot_schema = OrganizationSnapshotSchema.model_validate(snapshot)
        except Exception:
            # If no snapshot found, create empty schema to get all missing fields
            snapshot_schema = OrganizationSnapshotSchema(
                compliance_report_id=compliance_report_id, is_edited=False
            )

        missing_fields = snapshot_schema.get_missing_required_fields()

        if missing_fields:
            missing_list = ", ".join(missing_fields)
            raise HTTPException(
                status_code=400,
                detail=f"Organization details are incomplete. The following required fields are missing: {missing_list}. Please complete all organization details before submitting the compliance report.",
            )
