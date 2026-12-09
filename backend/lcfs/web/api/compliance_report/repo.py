import asyncio
import structlog
from datetime import datetime, timezone
from time import perf_counter
from fastapi import Depends, HTTPException
from sqlalchemy import (
    Select,
    func,
    select,
    and_,
    Integer,
    String,
    cast,
    Date,
    or_,
    delete,
    exists,
    text,
    bindparam,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, contains_eager, joinedload, selectinload
from typing import List, Optional, TypedDict, Type, Sequence

from lcfs.db.base import ActionTypeEnum
from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models import CompliancePeriod
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.organization.OrganizationType import OrganizationType
from lcfs.db.models.organization.OrganizationTypeAssociation import (
    OrganizationTypeAssociation,
)
from lcfs.db.models.comment import ComplianceReportInternalComment
from lcfs.db.models.comment.InternalComment import InternalComment
from lcfs.db.models.compliance import (
    CompliancePeriod,
    ComplianceReportListView,
    ComplianceReportOrganizationSnapshot,
    FinalSupplyEquipment,
)
from lcfs.db.models.compliance.AllocationAgreement import AllocationAgreement
from lcfs.db.models.document import Document
from lcfs.db.models.compliance.ComplianceReport import (
    ComplianceReport,
    SupplementalInitiatorType,
    compliance_report_document_association,
)
from lcfs.db.models.compliance.ComplianceReportHistory import ComplianceReportHistory
from lcfs.db.models.compliance.ComplianceReportStatus import (
    ComplianceReportStatus,
    ComplianceReportStatusEnum,
)
from lcfs.db.models.compliance.ComplianceReportSummary import ComplianceReportSummary
from lcfs.db.models.compliance.FuelExport import FuelExport
from lcfs.db.models.compliance.FuelSupply import FuelSupply
from lcfs.db.models.compliance.NotionalTransfer import NotionalTransfer
from lcfs.db.models.compliance.OtherUses import OtherUses
from lcfs.db.models.fuel.FuelCode import FuelCode
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.web.api.base import (
    PaginationRequestSchema,
    PaginatedQueryBuilder,
    apply_filter_conditions,
    get_field_for_filter,
    paginate_with_window_count,
)
from lcfs.web.api.compliance_report.schema import (
    ComplianceReportBaseSchema,
    ComplianceReportViewSchema,
    LastCommentSchema,
)
from lcfs.web.api.fuel_supply.repo import FuelSupplyRepository
from lcfs.web.api.role.schema import user_has_roles, is_government_user
from lcfs.web.api.versioning_query_helper import VersioningQueryHelper
from lcfs.web.core.decorators import repo_handler

logger = structlog.get_logger(__name__)


def _pagination_for_report_viewer(
    pagination: PaginationRequestSchema, is_supplier: bool
) -> PaginationRequestSchema:
    """Prevent supplier filters and sorts from probing hidden analyst fields."""
    if not is_supplier:
        return pagination

    def is_hidden_analyst_field(field: str) -> bool:
        return field.startswith("assigned_analyst")

    return pagination.model_copy(
        update={
            "filters": [
                item
                for item in pagination.filters
                if not is_hidden_analyst_field(item.field)
            ],
            "sort_orders": [
                item
                for item in pagination.sort_orders
                if not is_hidden_analyst_field(item.field)
            ],
        }
    )


class ComplianceReportRepository:
    def __init__(
        self,
        db: AsyncSession = Depends(get_async_db_session, scope="function"),
        fuel_supply_repo: FuelSupplyRepository = Depends(),
    ):
        self.db = db
        self.fuel_supply_repo = fuel_supply_repo

    def _get_base_report_options(self, include_transaction: bool = True):
        """
        Get common eager-load options for compliance reports.

        Many-to-one relationships are joined; the ``history`` collection is
        loaded with a separate IN query (see ``_get_history_load_option``).

        Args:
            include_transaction: Whether to include transaction relationship (default: True)
        """
        options = [
            *self._get_minimal_report_options(),
            self._get_history_load_option(),
        ]

        if include_transaction:
            options.append(joinedload(ComplianceReport.transaction))

        return options

    @staticmethod
    def _get_history_load_option():
        """
        Load ``history`` with a second SELECT ... WHERE compliance_report_id IN (...)
        instead of a LEFT OUTER JOIN on the report query.

        ``history`` is the only collection on the report loaders. Joining it
        repeated every report row (including the ~100-column summary) once per
        history entry, and combined with the joined schedule collections in the
        changelog query it produced a cartesian product. The many-to-one hops
        off each history row cannot fan out, so they stay joined inside the
        second query.
        """
        return selectinload(ComplianceReport.history).options(
            joinedload(ComplianceReportHistory.status),
            joinedload(ComplianceReportHistory.user_profile).joinedload(
                UserProfile.organization
            ),
        )

    def _get_minimal_report_options(self):
        """
        Get minimal joinedload options for basic compliance report queries.

        Every relationship here is many-to-one or one-to-one, so joining them
        cannot multiply the report rows.
        """
        return [
            joinedload(ComplianceReport.organization),
            joinedload(ComplianceReport.compliance_period),
            joinedload(ComplianceReport.current_status),
            joinedload(ComplianceReport.summary),
            joinedload(ComplianceReport.assigned_analyst),
        ]

    @repo_handler
    async def get_all_compliance_periods(self) -> Sequence[CompliancePeriod]:
        # Retrieve all compliance periods from the database
        periods = (
            (
                await self.db.execute(
                    select(CompliancePeriod)
                    .where(CompliancePeriod.effective_status == True)
                    .order_by(CompliancePeriod.display_order.desc())
                )
            )
            .scalars()
            .all()
        )
        current_year = str(datetime.now(timezone.utc).year)

        # Check if the current year is already in the list of periods
        if not any(period.description == current_year for period in periods):
            # Get the current maximum display_order value
            max_display_order = await self.db.execute(
                select(func.max(CompliancePeriod.display_order))
            )
            max_display_order_value = max_display_order.scalar() or 0
            # Insert the current year if it doesn't exist
            new_period = CompliancePeriod(
                description=current_year,
                effective_date=datetime.now(timezone.utc).date(),
                display_order=max_display_order_value + 1,
            )
            self.db.add(new_period)

            # Retrieve the updated list of compliance periods
            periods = (
                (
                    await self.db.execute(
                        select(CompliancePeriod)
                        .where(CompliancePeriod.effective_status == True)
                        .order_by(CompliancePeriod.display_order.desc())
                    )
                )
                .scalars()
                .all()
            )

        return periods

    def _previous_active_period_query(
        self, selected_period_id: int
    ) -> Select[tuple[CompliancePeriod]]:
        selected_order = (
            select(CompliancePeriod.display_order)
            .where(CompliancePeriod.compliance_period_id == selected_period_id)
            .scalar_subquery()
        )
        return (
            select(CompliancePeriod)
            .where(
                CompliancePeriod.effective_status == True,
                CompliancePeriod.display_order < selected_order,
            )
            .order_by(CompliancePeriod.display_order.desc())
            .limit(1)
        )

    @repo_handler
    async def get_previous_active_compliance_period(
        self, selected_period_id: int
    ) -> CompliancePeriod | None:
        result = await self.db.execute(
            self._previous_active_period_query(selected_period_id)
        )
        return result.scalar_one_or_none()

    @repo_handler
    async def get_organizations_missing_report(
        self,
        selected_period_id: int | None,
        pagination: PaginationRequestSchema,
        organization_name: str | None = None,
        organization_id: int | None = None,
    ) -> tuple[list[dict], int]:
        current_status_submitted = exists(
            select(1)
            .select_from(ComplianceReportStatus)
            .where(
                ComplianceReportStatus.compliance_report_status_id
                == ComplianceReport.current_status_id,
                ComplianceReportStatus.status == ComplianceReportStatusEnum.Submitted,
            )
        )
        submitted_history = exists(
            select(1)
            .select_from(ComplianceReportHistory)
            .join(
                ComplianceReportStatus,
                ComplianceReportStatus.compliance_report_status_id
                == ComplianceReportHistory.status_id,
            )
            .where(
                ComplianceReportHistory.compliance_report_id
                == ComplianceReport.compliance_report_id,
                ComplianceReportStatus.status == ComplianceReportStatusEnum.Submitted,
            )
        )
        submitted = (
            select(
                ComplianceReport.organization_id,
                CompliancePeriod.compliance_period_id,
                CompliancePeriod.description,
                CompliancePeriod.display_order,
            )
            .join(
                CompliancePeriod,
                ComplianceReport.compliance_period_id
                == CompliancePeriod.compliance_period_id,
            )
            .where(or_(current_status_submitted, submitted_history))
            .distinct()
            .cte("submitted_periods")
        )
        allowed_fields = {"name", "organization_code", "org_type"}
        if any(f.field not in allowed_fields for f in pagination.filters) or any(
            s.field not in allowed_fields for s in pagination.sort_orders
        ):
            raise HTTPException(status_code=422, detail="Unsupported grid field")
        builder = PaginatedQueryBuilder(
            Organization,
            custom_filters={
                "org_type": lambda f: Organization.org_types.any(
                    OrganizationType.org_type == f.filter
                )
            },
            custom_sorts={"org_type": OrganizationType.description},
        )
        query = (
            select(
                Organization.organization_id,
                Organization.organization_code,
                Organization.name,
                OrganizationType.organization_type_id.label("primary_type_id"),
                OrganizationType.org_type.label("primary_type_key"),
                OrganizationType.description.label("primary_type_description"),
                OrganizationType.is_bceid_user.label("primary_type_is_bceid_user"),
            )
            .outerjoin(
                OrganizationType,
                Organization.organization_type_id
                == OrganizationType.organization_type_id,
            )
        )
        if selected_period_id is not None:
            previous_period_id = (
                self._previous_active_period_query(selected_period_id)
                .with_only_columns(CompliancePeriod.compliance_period_id)
                .scalar_subquery()
            )
            previously_submitted = select(submitted.c.organization_id).where(
                submitted.c.compliance_period_id == previous_period_id
            )
            submitted_selected = select(submitted.c.organization_id).where(
                submitted.c.compliance_period_id == selected_period_id
            )
            query = query.where(
                Organization.organization_id.in_(previously_submitted),
                Organization.organization_id.notin_(submitted_selected),
            )
        if organization_name and organization_name.strip():
            query = query.where(
                apply_filter_conditions(
                    Organization.name, organization_name.strip(), "contains", "text"
                )
            )
        if organization_id is not None:
            query = query.where(Organization.organization_id == organization_id)
        query = builder.apply_filters(query, pagination.filters)
        total = await self.db.scalar(select(func.count()).select_from(query.subquery()))
        query = builder.apply_sorting(
            query,
            pagination.sort_orders,
            default_field="name",
            default_direction="asc",
            secondary_field="organization_id",
            secondary_direction="asc",
        )
        offset, limit = builder.offset_limit(pagination)
        result = await self.db.execute(query.offset(offset).limit(limit))
        organizations = [dict(row) for row in result.mappings().all()]
        if organizations:
            for org in organizations:
                type_id = org.pop("primary_type_id")
                type_key = org.pop("primary_type_key")
                description = org.pop("primary_type_description")
                is_bceid_user = org.pop("primary_type_is_bceid_user")
                org["org_type"] = (
                    {
                        "organization_type_id": type_id,
                        "org_type": type_key,
                        "description": description,
                        "is_bceid_user": is_bceid_user,
                    }
                    if type_id is not None
                    else None
                )
                org["org_types"] = []
                org["submitted_periods"] = []
            by_id = {org["organization_id"]: org for org in organizations}
            org_ids = list(by_id)
            type_rows = await self.db.execute(
                select(
                    OrganizationTypeAssociation.organization_id,
                    OrganizationType.organization_type_id,
                    OrganizationType.org_type,
                    OrganizationType.description,
                    OrganizationType.is_bceid_user,
                )
                .join(
                    OrganizationType,
                    OrganizationTypeAssociation.organization_type_id
                    == OrganizationType.organization_type_id,
                )
                .where(OrganizationTypeAssociation.organization_id.in_(org_ids))
                .order_by(
                    OrganizationTypeAssociation.organization_id,
                    OrganizationType.display_order,
                    OrganizationType.organization_type_id,
                )
            )
            for row in type_rows.mappings():
                by_id[row["organization_id"]]["org_types"].append(
                    {key: value for key, value in row.items() if key != "organization_id"}
                )
            history = await self.db.execute(
                select(
                    submitted.c.organization_id,
                    submitted.c.compliance_period_id,
                    submitted.c.description,
                )
                .where(
                    submitted.c.organization_id.in_(org_ids)
                )
                .order_by(submitted.c.organization_id, submitted.c.display_order)
            )
            for row in history.mappings():
                by_id[row["organization_id"]]["submitted_periods"].append(
                    {
                        "compliance_period_id": row["compliance_period_id"],
                        "description": row["description"],
                    }
                )
        return organizations, total or 0

    @repo_handler
    async def get_compliance_period(self, period: str) -> CompliancePeriod:
        """
        Retrieve a compliance period from the database
        """
        result = await self.db.scalar(
            select(CompliancePeriod).where(CompliancePeriod.description == period)
        )
        return result

    @repo_handler
    async def get_compliance_report_status_by_desc(
        self, status: str
    ) -> ComplianceReportStatus:
        """
        Retrieve the compliance report status ID from the database based on the description.
        Replaces spaces with underscores in the status description.
        """
        status_enum = status.replace(" ", "_")  # frontend sends status with spaces
        result = await self.db.execute(
            select(ComplianceReportStatus).where(
                ComplianceReportStatus.status
                == getattr(ComplianceReportStatusEnum, status_enum)
            )
        )
        return result.scalars().first()

    @repo_handler
    async def get_compliance_report_by_period(self, organization_id: int, period: str):
        """
        Identify and retrieve the compliance report of an organization for the given compliance period
        """
        result = await self.db.scalar(
            select(ComplianceReport.compliance_report_id).where(
                and_(
                    ComplianceReport.organization_id == organization_id,
                    CompliancePeriod.description == period,
                    ComplianceReport.compliance_period_id
                    == CompliancePeriod.compliance_period_id,
                )
            )
        )
        return result is not None

    @repo_handler
    async def get_assessed_compliance_report_by_period(
        self, organization_id: int, period: int, exclude_report_id: int | None = None
    ) -> ComplianceReport | None:
        """
        Identify and retrieve the latest assessed compliance report of an organization for the given compliance period
        """
        where_conditions = [
            ComplianceReport.organization_id == organization_id,
            CompliancePeriod.description == str(period),
            ComplianceReportStatus.status.in_(
                [
                    ComplianceReportStatusEnum.Assessed,
                    ComplianceReportStatusEnum.Exempted,
                ]
            ),
        ]

        # Exclude the current report to avoid circular reference
        if exclude_report_id is not None:
            where_conditions.append(
                ComplianceReport.compliance_report_id != exclude_report_id
            )

        result = (
            (
                await self.db.execute(
                    select(ComplianceReport)
                    # compliance_period and current_status are joined below
                    # for the WHERE clause, so load them from those joins
                    # rather than adding a second aliased copy of each table.
                    .options(
                        joinedload(ComplianceReport.organization),
                        contains_eager(ComplianceReport.compliance_period),
                        contains_eager(ComplianceReport.current_status),
                        joinedload(ComplianceReport.summary),
                        joinedload(ComplianceReport.assigned_analyst),
                    )
                    .join(
                        CompliancePeriod,
                        ComplianceReport.compliance_period_id
                        == CompliancePeriod.compliance_period_id,
                    )
                    .join(
                        ComplianceReportStatus,
                        ComplianceReport.current_status_id
                        == ComplianceReportStatus.compliance_report_status_id,
                    )
                    .where(and_(*where_conditions))
                    .order_by(ComplianceReport.version.desc())
                )
            )
            .unique()
            .scalars()
            .first()  # Gets the latest assessed report (excluding current)
        )
        return result

    @repo_handler
    async def get_prior_assessed_compliance_report_in_group(
        self,
        compliance_report_group_uuid: str,
        organization_id: int,
        period: int,
        before_version: int,
        exclude_report_id: int | None = None,
    ) -> ComplianceReport | None:
        """
        Retrieve the latest assessed/exempted report in the same report group
        before the current version.

        This avoids treating a later assessed supplemental as the assessment
        baseline for an earlier locked report in the same chain.
        """
        where_conditions = [
            ComplianceReport.compliance_report_group_uuid
            == compliance_report_group_uuid,
            ComplianceReport.organization_id == organization_id,
            CompliancePeriod.description == str(period),
            ComplianceReport.version < before_version,
            ComplianceReportStatus.status.in_(
                [
                    ComplianceReportStatusEnum.Assessed,
                    ComplianceReportStatusEnum.Exempted,
                ]
            ),
        ]

        if exclude_report_id is not None:
            where_conditions.append(
                ComplianceReport.compliance_report_id != exclude_report_id
            )

        result = (
            (
                await self.db.execute(
                    select(ComplianceReport)
                    .options(
                        joinedload(ComplianceReport.organization),
                        joinedload(ComplianceReport.compliance_period),
                        joinedload(ComplianceReport.current_status),
                        joinedload(ComplianceReport.summary),
                    )
                    .join(
                        CompliancePeriod,
                        ComplianceReport.compliance_period_id
                        == CompliancePeriod.compliance_period_id,
                    )
                    .join(
                        ComplianceReportStatus,
                        ComplianceReport.current_status_id
                        == ComplianceReportStatus.compliance_report_status_id,
                    )
                    .outerjoin(
                        ComplianceReportSummary,
                        ComplianceReport.compliance_report_id
                        == ComplianceReportSummary.compliance_report_id,
                    )
                    .where(and_(*where_conditions))
                    .order_by(ComplianceReport.version.desc())
                )
            )
            .unique()
            .scalars()
            .first()
        )
        return result

    @repo_handler
    async def get_previous_assessed_compliance_reports(
        self, organization_id: int, current_period: int, limit: int | None = None
    ) -> list[ComplianceReport]:
        """
        Retrieve the latest assessed/exempted reports from prior compliance
        years for the organization, ordered newest first.
        """
        ranked_reports = (
            select(
                ComplianceReport.compliance_report_id,
                func.row_number()
                .over(
                    partition_by=ComplianceReport.compliance_period_id,
                    order_by=(
                        ComplianceReport.version.desc(),
                        ComplianceReport.update_date.desc(),
                    ),
                )
                .label("rn"),
            )
            .join(
                CompliancePeriod,
                ComplianceReport.compliance_period_id
                == CompliancePeriod.compliance_period_id,
            )
            .join(
                ComplianceReportStatus,
                ComplianceReport.current_status_id
                == ComplianceReportStatus.compliance_report_status_id,
            )
            .where(
                and_(
                    ComplianceReport.organization_id == organization_id,
                    CompliancePeriod.description.op("~")(r"^\d+$"),
                    cast(CompliancePeriod.description, Integer) < current_period,
                    ComplianceReportStatus.status.in_(
                        [
                            ComplianceReportStatusEnum.Assessed,
                            ComplianceReportStatusEnum.Exempted,
                        ]
                    ),
                )
            )
            .subquery()
        )

        query = (
            select(ComplianceReport)
            .options(
                joinedload(ComplianceReport.organization),
                joinedload(ComplianceReport.compliance_period),
                joinedload(ComplianceReport.current_status),
                joinedload(ComplianceReport.summary),
            )
            .join(
                ranked_reports,
                ComplianceReport.compliance_report_id
                == ranked_reports.c.compliance_report_id,
            )
            .join(
                CompliancePeriod,
                ComplianceReport.compliance_period_id
                == CompliancePeriod.compliance_period_id,
            )
            .where(ranked_reports.c.rn == 1)
            .order_by(cast(CompliancePeriod.description, Integer).desc())
        )

        if limit:
            query = query.limit(limit)

        result = await self.db.execute(query)
        return result.scalars().unique().all()

    @repo_handler
    async def create_compliance_report(self, report: ComplianceReport):
        """
        Add a new compliance report to the database
        """
        self.db.add(report)
        await self.db.flush()
        await self.db.refresh(
            report,
            [
                "compliance_period",
                "fuel_supplies",
                "fuel_exports",
                "history",
                "notional_transfers",
                "organization",
                "other_uses",
                "current_status",
                "summary",
            ],
        )
        return ComplianceReportBaseSchema.model_validate(report)

    @repo_handler
    async def add_compliance_report_history(
        self, report: ComplianceReport, user: UserProfile, *, is_return: bool = False
    ):
        """
        Add a new compliance report history record to the database
        """
        history = ComplianceReportHistory(
            compliance_report_id=report.compliance_report_id,
            status_id=report.current_status_id,
            user_profile_id=user.user_profile_id,
            display_name=f"{user.first_name} {user.last_name}",
            is_return=is_return,
        )
        self.db.add(history)
        await self.db.flush()
        # The report may already have its history loaded in this session.
        # Reload it for the response rather than returning the stale collection.
        if isinstance(report, ComplianceReport):
            self.db.expire(report, ["history"])
        return history

    @repo_handler
    async def get_reports_paginated(
        self,
        pagination: PaginationRequestSchema,
        user: UserProfile,
    ):
        """
        Retrieve a paginated list of the latest compliance reports from each compliance_report_group_uuid.
        Supports pagination, filtering, and sorting.
        """
        conditions = []
        excluded_statuses = []

        is_analyst = user_has_roles(user, [RoleEnum.ANALYST])
        is_supplier = user_has_roles(user, [RoleEnum.SUPPLIER])
        query_pagination = _pagination_for_report_viewer(pagination, is_supplier)
        if not is_analyst:
            excluded_statuses.append(ComplianceReportStatusEnum.Analyst_adjustment)

        if not is_supplier:
            excluded_statuses.append(ComplianceReportStatusEnum.Draft)

        query = await self.get_latest_visible_reports_query(
            excluded_statuses, user.organization_id
        )

        if query_pagination.filters:
            self._apply_filters(query_pagination, conditions)

        # Pagination and offset setup
        offset = 0 if (pagination.page < 1) else (pagination.page - 1) * pagination.size
        limit = pagination.size

        # Build the main query
        query = query.where(and_(*conditions))

        # Apply sorting from pagination
        sort_builder = PaginatedQueryBuilder(
            ComplianceReportListView,
            custom_sorts={
                "status": get_field_for_filter(
                    ComplianceReportListView, "report_status"
                ),
                "organization": get_field_for_filter(
                    ComplianceReportListView, "organization_name"
                ),
                "type": get_field_for_filter(ComplianceReportListView, "report_type"),
                "assigned_analyst": get_field_for_filter(
                    ComplianceReportListView, "assigned_analyst_first_name"
                ),
                "assignedAnalyst": get_field_for_filter(
                    ComplianceReportListView, "assigned_analyst_first_name"
                ),
            },
        )
        query = sort_builder.apply_sorting(
            query, query_pagination.sort_orders, default_field="update_date"
        )

        query_result, total_count = await paginate_with_window_count(
            self.db, query, offset, limit
        )

        # Determine which groups' *latest* version has ever been Submitted. The
        # IDIR "supplemental draft over 30 days old" flag only nudges the
        # organization toward the *initial* submission of a supplemental; once
        # it has been submitted the flag is permanently retired, even if the
        # report is later returned to Draft for analyst-requested revisions
        # (#4630 — matches the report-page banner suppression). A prior
        # Submitted history entry on the latest version is the signal.
        group_uuids = [report.compliance_report_group_uuid for report in query_result]
        submitted_group_uuids: set = set()
        if group_uuids:
            latest_versions = (
                select(
                    ComplianceReport.compliance_report_group_uuid.label("group_uuid"),
                    func.max(ComplianceReport.version).label("max_version"),
                )
                .where(ComplianceReport.compliance_report_group_uuid.in_(group_uuids))
                .group_by(ComplianceReport.compliance_report_group_uuid)
                .subquery()
            )
            submitted_query = (
                select(ComplianceReport.compliance_report_group_uuid)
                .join(
                    latest_versions,
                    and_(
                        ComplianceReport.compliance_report_group_uuid
                        == latest_versions.c.group_uuid,
                        ComplianceReport.version == latest_versions.c.max_version,
                    ),
                )
                .join(
                    ComplianceReportHistory,
                    ComplianceReportHistory.compliance_report_id
                    == ComplianceReport.compliance_report_id,
                )
                .join(
                    ComplianceReportStatus,
                    ComplianceReportHistory.status_id
                    == ComplianceReportStatus.compliance_report_status_id,
                )
                .where(
                    ComplianceReportStatus.status
                    == ComplianceReportStatusEnum.Submitted
                )
                .distinct()
            )
            submitted_result = await self.db.execute(submitted_query)
            submitted_group_uuids = {row[0] for row in submitted_result.all()}

        # Transform results into Pydantic schemas and fetch latest comments
        reports = []
        for report in query_result:
            report_dict = {
                "compliance_report_id": report.compliance_report_id,
                "compliance_report_group_uuid": report.compliance_report_group_uuid,
                "version": report.version,
                "compliance_period_id": report.compliance_period_id,
                "compliance_period": report.compliance_period,
                "organization_id": report.organization_id,
                "organization_name": report.organization_name,
                "report_type": report.report_type,
                "report_status_id": report.report_status_id,
                "report_status": report.report_status,
                "update_date": report.update_date,
                "is_latest": report.is_latest,
                "latest_supplemental_create_date": report.latest_supplemental_create_date,
                "latest_status": report.latest_status,
                "latest_supplemental_has_been_submitted": (
                    report.compliance_report_group_uuid in submitted_group_uuids
                ),
                "assigned_analyst_id": report.assigned_analyst_id,
                "assigned_analyst_first_name": report.assigned_analyst_first_name,
                "assigned_analyst_last_name": report.assigned_analyst_last_name,
            }

            # Get latest comment for this report (only for government users)
            if user_has_roles(user, [RoleEnum.GOVERNMENT]):
                latest_comment = await self._get_latest_comment_for_report(
                    report.compliance_report_id
                )
                report_dict["last_comment"] = latest_comment

            reports.append(ComplianceReportViewSchema.model_validate(report_dict))

        return reports, total_count

    async def _get_latest_comment_for_report(
        self, compliance_report_id: int
    ) -> Optional[LastCommentSchema]:
        """
        Retrieve the latest internal comment for a compliance report
        """
        # Get all related compliance report IDs for this report (including chain)
        related_ids = await self.get_related_compliance_report_ids(compliance_report_id)

        # Query for the latest comment across all related reports
        query = (
            select(
                InternalComment.comment,
                InternalComment.create_date,
                (UserProfile.first_name + " " + UserProfile.last_name).label(
                    "full_name"
                ),
            )
            .join(
                ComplianceReportInternalComment,
                ComplianceReportInternalComment.internal_comment_id
                == InternalComment.internal_comment_id,
            )
            .join(
                UserProfile,
                UserProfile.keycloak_username == InternalComment.create_user,
            )
            .where(
                ComplianceReportInternalComment.compliance_report_id.in_(related_ids)
            )
            .order_by(InternalComment.create_date.desc())
            .limit(1)
        )

        result = await self.db.execute(query)
        row = result.first()

        if row:
            return LastCommentSchema(
                comment=row.comment,
                full_name=row.full_name,
                create_date=row.create_date,
            )

        return None

    def _apply_filters(self, pagination, conditions):
        builder = PaginatedQueryBuilder(
            ComplianceReportListView,
            custom_filters={
                "assignedAnalyst": self._assigned_analyst_filter,
                "assigned_analyst": self._assigned_analyst_filter,
            },
            default_filter=self._generic_report_filter,
        )
        conditions.extend(builder.build_conditions(pagination.filters))

    def _assigned_analyst_filter(self, filter_model):
        filter_value = filter_model.filter
        logger.info(
            f"Handling assignedAnalyst filter with value: '{filter_value}' (type: {type(filter_value)})"
        )
        if filter_value == "" or filter_value is None:
            # Unassigned reports: analyst_id is null
            analyst_id_field = get_field_for_filter(
                ComplianceReportListView, "assigned_analyst_id"
            )
            logger.info(
                "Added condition for unassigned analyst (assigned_analyst_id IS NULL)"
            )
            return analyst_id_field.is_(None)

        logger.info(f"Filtering by analyst initials: '{filter_value}'")
        first_name_field = get_field_for_filter(
            ComplianceReportListView, "assigned_analyst_first_name"
        )
        last_name_field = get_field_for_filter(
            ComplianceReportListView, "assigned_analyst_last_name"
        )
        initials_field = func.concat(
            func.substring(first_name_field, 1, 1),
            func.substring(last_name_field, 1, 1),
        )
        if filter_model.type == "contains":
            logger.info(
                f"Added CONTAINS condition for analyst initials like '%{filter_value}%'"
            )
            return initials_field.ilike(f"%{filter_value}%")
        logger.info(f"Added EQUALS condition for analyst initials = '{filter_value}'")
        return initials_field == filter_value

    def _generic_report_filter(self, filter_model):
        filter_value = filter_model.filter

        def _date_filter_value(value):
            text_value = str(value).strip()
            if len(text_value) >= 10 and text_value[4] == "-" and text_value[7] == "-":
                return text_value[:10]
            return datetime.strptime(text_value, "%Y-%m-%d %H:%M:%S").strftime(
                "%Y-%m-%d"
            )

        if (
            filter_model.filter_type == "set"
            and (not filter_value or filter_value == [])
            and filter_model.values
        ):
            filter_value = filter_model.values
        logger.info(
            f"Processing filter: field={filter_model.field}, value={filter_value}"
        )

        # check if the date string is selected for filter
        if filter_model.filter is None:
            if not filter_model.date_from and not filter_model.date_to:
                logger.info(
                    "Skipping date filter because both 'date_from' and 'date_to' are empty"
                )
                return None

            filter_value = []
            if filter_model.date_from:
                filter_value.append(_date_filter_value(filter_model.date_from))
            if filter_model.date_to:
                filter_value.append(_date_filter_value(filter_model.date_to))

        filter_option = filter_model.type
        filter_type = filter_model.filter_type
        if filter_model.field == "status":
            field = cast(
                get_field_for_filter(ComplianceReportListView, "report_status"),
                String,
            )
            # Check if filter_value is a comma-separated string
            if isinstance(filter_value, str) and "," in filter_value:
                filter_value = [
                    val.strip() for val in filter_value.split(",") if val.strip()
                ]  # Convert to clean list

            if isinstance(filter_value, list):

                def underscore_string(val):
                    """
                    If the item is an enum member, get its `.value`
                    Then do .replace(" ", "_") so we get underscores
                    """
                    if isinstance(val, ComplianceReportStatusEnum):
                        val = val.value  # convert enum to string
                    return val.replace(" ", "_")

                filter_value = [underscore_string(val) for val in filter_value]
                filter_type = "set"
            else:
                if isinstance(filter_value, ComplianceReportStatusEnum):
                    filter_value = filter_value.value
                filter_value = filter_value.replace(" ", "_")

        elif filter_model.field == "type":
            field = get_field_for_filter(ComplianceReportListView, "report_type")
        elif filter_model.field == "organization":
            field = get_field_for_filter(ComplianceReportListView, "organization_name")
        elif filter_model.field in ("compliance_period", "compliancePeriod"):
            field = get_field_for_filter(ComplianceReportListView, "compliance_period")
        elif filter_model.field in ("updateDate", "update_date"):
            field = cast(
                func.timezone(
                    "America/Vancouver",
                    get_field_for_filter(ComplianceReportListView, "update_date"),
                ),
                Date,
            )
        else:
            logger.info(
                f"Unknown filter field: {filter_model.field}, trying to get field from model"
            )
            try:
                field = get_field_for_filter(
                    ComplianceReportListView, filter_model.field
                )
            except Exception as e:
                logger.error(
                    f"Failed to get field '{filter_model.field}' from ComplianceReportListView: {e}"
                )
                return None  # Skip this filter if field doesn't exist

        return apply_filter_conditions(field, filter_value, filter_option, filter_type)

    @repo_handler
    async def get_compliance_report_by_id(self, report_id: int, refresh: bool = False) -> ComplianceReport:
        """
        Retrieve a compliance report from the database by ID
        """
        result = await self.db.execute(
            select(ComplianceReport)
            .options(*self._get_base_report_options())
            .where(ComplianceReport.compliance_report_id == report_id)
            .execution_options(populate_existing=refresh)
        )

        compliance_report = result.scalars().unique().first()
        return compliance_report

    @repo_handler
    async def lock_compliance_report_group(self, report_id: int) -> None:
        """Serialize changes to existing versions in the same report group.

        Acquire this transaction-scoped lock before any report row lock. The
        initial lookup takes no row lock, so deleting a report while a caller
        waits is safe: the caller re-reads the report after taking its row lock.
        A hash collision only serializes unrelated groups.
        """
        await self.db.execute(
            select(func.pg_advisory_xact_lock(
                func.hashtextextended(ComplianceReport.compliance_report_group_uuid, 0)
            )).where(ComplianceReport.compliance_report_id == report_id)
        )

    @repo_handler
    async def lock_compliance_report_row(self, report_id: int) -> Optional[int]:
        """Take a row-level lock on the compliance_report row and return its
        current persisted transaction_id.

        Serialises concurrent handlers that mint a Reserved transaction for
        the same report (incident 4368). Returns the freshly-read
        transaction_id so the caller can detect a sibling writer that
        already committed a Reserved row — using the in-memory ORM value
        would defeat the lock, since it was loaded before we blocked.
        """
        result = await self.db.execute(
            select(ComplianceReport.transaction_id)
            .where(ComplianceReport.compliance_report_id == report_id)
            .with_for_update()
        )
        return result.scalar_one_or_none()

    @repo_handler
    async def get_compliance_report_schema_by_id(
        self, report_id: int
    ) -> ComplianceReportBaseSchema | None:
        """
        Retrieve a compliance report mapped to its schema from the database by ID
        """
        # Do the query and schema conversion in the same session to avoid async context issues
        result = await self.db.execute(
            select(ComplianceReport)
            .options(
                *self._get_base_report_options(),
                # organization_snapshot is a collection on the model; keep it
                # out of the joined query so it cannot multiply rows.
                selectinload(ComplianceReport.organization_snapshot),
            )
            .where(ComplianceReport.compliance_report_id == report_id)
        )

        compliance_report = result.scalars().unique().first()

        if not compliance_report:
            return None

        return ComplianceReportBaseSchema.model_validate(compliance_report)

    @repo_handler
    async def has_supplemental_changes(
        self, compliance_report_id: int, model: Type
    ) -> bool:
        """
        Returns True if any record of the given activity model belongs to a
        supplemental report (version > 0) in this report's chain. Detects
        edits even when the only change was a deletion (which is filtered
        out of normal VIEW responses).
        """
        supplemental_ids = await self.get_supplemental_report_ids_in_chain(
            compliance_report_id
        )
        if not supplemental_ids:
            return False
        result = await self.db.execute(
            select(model.compliance_report_id)
            .where(model.compliance_report_id.in_(supplemental_ids))
            .limit(1)
        )
        return result.scalar() is not None

    async def _get_report_chain_anchor(self, compliance_report_id: int):
        result = await self.db.execute(
            select(
                ComplianceReport.compliance_report_group_uuid,
                ComplianceReport.version,
                ComplianceReport.organization_id,
            ).where(ComplianceReport.compliance_report_id == compliance_report_id)
        )
        return result.first()

    def _get_chain_report_ids_subquery(
        self, compliance_report_group_uuid: str, version: int
    ):
        return select(ComplianceReport.compliance_report_id).where(
            and_(
                ComplianceReport.compliance_report_group_uuid
                == compliance_report_group_uuid,
                ComplianceReport.version <= version,
            )
        )

    @repo_handler
    async def get_supporting_document_count(self, compliance_report_id: int) -> int:
        related_report_ids = await self.get_related_compliance_report_ids(
            compliance_report_id
        )
        if not related_report_ids:
            return 0

        return (
            await self.db.scalar(
                select(
                    func.count(
                        func.distinct(
                            compliance_report_document_association.c.document_id
                        )
                    )
                )
                .select_from(compliance_report_document_association)
                .join(
                    Document,
                    Document.document_id
                    == compliance_report_document_association.c.document_id,
                )
                .where(
                    compliance_report_document_association.c.compliance_report_id.in_(
                        related_report_ids
                    ),
                    Document.deleted_date.is_(None),
                )
            )
        ) or 0

    @repo_handler
    async def get_effective_versioned_record_counts(
        self, compliance_report_id: int, model: Type
    ) -> dict[str, int]:
        anchor = await self._get_report_chain_anchor(compliance_report_id)
        if not anchor or not anchor[0]:
            return {"active_count": 0, "deleted_count": 0}

        group_uuid, version, _ = anchor
        chain_report_ids = self._get_chain_report_ids_subquery(group_uuid, version)

        latest_version_per_group = VersioningQueryHelper.latest_version_subquery(
            model,
            version_label="max_version",
            where_clauses=[model.compliance_report_id.in_(chain_report_ids)],
        )

        latest_records = (
            select(model.action_type)
            .join(
                latest_version_per_group,
                and_(
                    model.group_uuid == latest_version_per_group.c.group_uuid,
                    model.version == latest_version_per_group.c.max_version,
                ),
            )
            .subquery()
        )

        counts = await self.db.execute(
            select(
                func.count().filter(
                    latest_records.c.action_type != ActionTypeEnum.DELETE
                ),
                func.count().filter(
                    latest_records.c.action_type == ActionTypeEnum.DELETE
                ),
            )
        )
        active_count, deleted_count = counts.one()
        return {
            "active_count": active_count or 0,
            "deleted_count": deleted_count or 0,
        }

    @repo_handler
    async def get_effective_versioned_records(
        self, compliance_report_id: int, model: Type
    ) -> list:
        """
        Return the latest active records for a versioned schedule in the report
        chain up to and including the selected report version.
        """
        anchor = await self._get_report_chain_anchor(compliance_report_id)
        if not anchor or not anchor[0]:
            return []

        group_uuid, version, _ = anchor
        chain_report_ids = self._get_chain_report_ids_subquery(group_uuid, version)

        latest_version_per_group = VersioningQueryHelper.latest_version_subquery(
            model,
            version_label="max_version",
            where_clauses=[model.compliance_report_id.in_(chain_report_ids)],
        )

        options = []
        if hasattr(model, "fuel_type"):
            options.append(selectinload(model.fuel_type))
        if hasattr(model, "fuel_category"):
            options.append(selectinload(model.fuel_category))
        if hasattr(model, "fuel_code"):
            options.append(
                selectinload(model.fuel_code).selectinload(FuelCode.fuel_code_status)
            )

        result = await self.db.execute(
            select(model)
            .options(*options)
            .join(
                latest_version_per_group,
                and_(
                    model.group_uuid == latest_version_per_group.c.group_uuid,
                    model.version == latest_version_per_group.c.max_version,
                ),
            )
            .where(model.action_type != ActionTypeEnum.DELETE)
        )
        return result.scalars().unique().all()

    @repo_handler
    async def get_review_schedule_analytics_totals(
        self, compliance_report_id: int
    ) -> dict[str, dict[str, float]]:
        totals_by_report = await self.get_review_schedule_analytics_totals_for_reports(
            [compliance_report_id]
        )
        return totals_by_report.get(
            compliance_report_id,
            {
                "fuel_supplies": {},
                "fuel_exports": {},
                "allocation_agreements": {},
                "notional_transfers": {},
                "other_uses": {},
            },
        )

    @repo_handler
    async def get_review_schedule_analytics_totals_for_reports(
        self, compliance_report_ids: list[int]
    ) -> dict[int, dict[str, dict[str, float]]]:
        """
        Return schedule totals from the reporting analytics views.

        These views rebuild effective schedule state from the compliance report
        group UUID and schedule row versioning, which avoids missing unchanged
        rows carried forward from earlier report versions.
        """
        report_ids = list(dict.fromkeys(compliance_report_ids))
        totals: dict[int, dict[str, dict[str, float]]] = {
            report_id: {
                "fuel_supplies": {},
                "fuel_exports": {},
                "allocation_agreements": {},
                "notional_transfers": {},
                "other_uses": {},
            }
            for report_id in report_ids
        }
        if not report_ids:
            return totals

        queries = {
            "fuel_supplies": text(
                """
                SELECT
                    compliance_report_id,
                    COALESCE(fuel_category::text, 'Unknown fuel category')
                        || ' - ' ||
                    COALESCE(fuel_type::text, 'Unknown fuel type') AS fuel_type,
                    SUM(
                        CASE
                            WHEN COALESCE(quantity, 0) > 0 THEN quantity
                            ELSE COALESCE(q1_quantity, 0)
                               + COALESCE(q2_quantity, 0)
                               + COALESCE(q3_quantity, 0)
                               + COALESCE(q4_quantity, 0)
                        END
                    ) AS total_quantity
                FROM vw_fuel_supply_analytics_base
                WHERE compliance_report_id IN :compliance_report_ids
                GROUP BY
                    compliance_report_id,
                    COALESCE(fuel_category::text, 'Unknown fuel category'),
                    COALESCE(fuel_type::text, 'Unknown fuel type')
                """
            ).bindparams(bindparam("compliance_report_ids", expanding=True)),
            "fuel_exports": text(
                """
                SELECT
                    compliance_report_id,
                    COALESCE(fuel_category::text, 'Unknown fuel category')
                        || ' - ' ||
                    COALESCE(fuel_type::text, 'Unknown fuel type') AS fuel_type,
                    SUM(COALESCE(quantity, 0)) AS total_quantity
                FROM vw_fuel_export_analytics_base
                WHERE compliance_report_id IN :compliance_report_ids
                GROUP BY
                    compliance_report_id,
                    COALESCE(fuel_category::text, 'Unknown fuel category'),
                    COALESCE(fuel_type::text, 'Unknown fuel type')
                """
            ).bindparams(bindparam("compliance_report_ids", expanding=True)),
            "allocation_agreements": text(
                """
                SELECT
                    compliance_report_id,
                    COALESCE(fuel_category::text, 'Unknown fuel category')
                        || ' - ' ||
                    COALESCE(fuel_type::text, fuel_type_other, 'Unknown fuel type') AS fuel_type,
                    SUM(
                        CASE
                            WHEN COALESCE(quantity, 0) > 0 THEN quantity
                            ELSE COALESCE(q1_quantity, 0)
                               + COALESCE(q2_quantity, 0)
                               + COALESCE(q3_quantity, 0)
                               + COALESCE(q4_quantity, 0)
                        END
                    ) AS total_quantity
                FROM vw_allocation_agreement_analytics_base
                WHERE compliance_report_id IN :compliance_report_ids
                GROUP BY
                    compliance_report_id,
                    COALESCE(fuel_category::text, 'Unknown fuel category'),
                    COALESCE(fuel_type::text, fuel_type_other, 'Unknown fuel type')
                """
            ).bindparams(bindparam("compliance_report_ids", expanding=True)),
            "notional_transfers": text(
                """
                SELECT
                    compliance_report_id,
                    COALESCE("Fuel Category"::text, 'Unknown fuel category') AS fuel_type,
                    SUM(COALESCE("Quantity", 0)) AS total_quantity
                FROM vw_notional_transfer_base
                WHERE compliance_report_id IN :compliance_report_ids
                GROUP BY compliance_report_id, COALESCE("Fuel Category"::text, 'Unknown fuel category')
                """
            ).bindparams(bindparam("compliance_report_ids", expanding=True)),
            "other_uses": text(
                """
                SELECT
                    compliance_report_id,
                    COALESCE(category::text, 'Unknown fuel category')
                        || ' - ' ||
                    COALESCE(fuel_type::text, 'Unknown fuel type') AS fuel_type,
                    SUM(COALESCE(quantity_supplied, 0)) AS total_quantity
                FROM vw_fuels_other_use_base
                WHERE compliance_report_id IN :compliance_report_ids
                GROUP BY
                    compliance_report_id,
                    COALESCE(category::text, 'Unknown fuel category'),
                    COALESCE(fuel_type::text, 'Unknown fuel type')
                """
            ).bindparams(bindparam("compliance_report_ids", expanding=True)),
        }

        for key, query in queries.items():
            started_at = perf_counter()
            result = await self.db.execute(query, {"compliance_report_ids": report_ids})
            rows = result.mappings().all()
            for row in rows:
                totals[row["compliance_report_id"]][key][row["fuel_type"]] = float(
                    row["total_quantity"] or 0
                )
            logger.info(
                "compliance_report_review_query_timing",
                query_name=key,
                view_name=self._review_schedule_analytics_view_name(key),
                compliance_report_ids=report_ids,
                report_count=len(report_ids),
                row_count=len(rows),
                duration_ms=round((perf_counter() - started_at) * 1000, 1),
            )

        return totals

    def _review_schedule_analytics_view_name(self, key: str) -> str:
        return {
            "fuel_supplies": "vw_fuel_supply_analytics_base",
            "fuel_exports": "vw_fuel_export_analytics_base",
            "allocation_agreements": "vw_allocation_agreement_analytics_base",
            "notional_transfers": "vw_notional_transfer_base",
            "other_uses": "vw_fuels_other_use_base",
        }[key]

    @repo_handler
    async def get_review_compliance_units_by_fuel(
        self, compliance_report_id: int
    ) -> list[dict]:
        """
        Return current-report compliance units by fuel type and schedule.

        Only schedules with authoritative compliance-unit fields are included.
        """
        query = text(
            """
            SELECT
                schedule,
                fuel_category,
                fuel_type,
                SUM(compliance_units) AS compliance_units
            FROM (
                SELECT
                    'Fuel supply' AS schedule,
                    COALESCE(fuel_category::text, 'Unknown fuel category') AS fuel_category,
                    COALESCE(fuel_type::text, 'Unknown fuel type') AS fuel_type,
                    COALESCE(compliance_units, 0) AS compliance_units
                FROM vw_fuel_supply_analytics_base
                WHERE compliance_report_id = :compliance_report_id

                UNION ALL

                SELECT
                    'Fuel exports' AS schedule,
                    COALESCE(fuel_category::text, 'Unknown fuel category') AS fuel_category,
                    COALESCE(fuel_type::text, 'Unknown fuel type') AS fuel_type,
                    COALESCE(compliance_units, 0) AS compliance_units
                FROM vw_fuel_export_analytics_base
                WHERE compliance_report_id = :compliance_report_id
            ) schedule_units
            GROUP BY schedule, fuel_category, fuel_type
            HAVING SUM(compliance_units) <> 0
            ORDER BY fuel_category, fuel_type, schedule
            """
        )
        started_at = perf_counter()
        result = await self.db.execute(
            query, {"compliance_report_id": compliance_report_id}
        )
        rows = result.mappings().all()
        logger.info(
            "compliance_report_review_query_timing",
            query_name="compliance_units_by_fuel",
            view_name="vw_fuel_supply_analytics_base,vw_fuel_export_analytics_base",
            compliance_report_id=compliance_report_id,
            row_count=len(rows),
            duration_ms=round((perf_counter() - started_at) * 1000, 1),
        )
        return [
            {
                "schedule": row["schedule"],
                "fuel_category": row["fuel_category"],
                "fuel_type": row["fuel_type"],
                "compliance_units": float(row["compliance_units"] or 0),
            }
            for row in rows
        ]

    @repo_handler
    async def get_review_fuel_supply_fuel_code_totals_for_reports(
        self, compliance_report_ids: list[int]
    ) -> dict[int, dict[str, float]]:
        """
        Return fuel supply quantities by fuel code for current and comparison reports.
        """
        report_ids = list(dict.fromkeys(compliance_report_ids))
        totals: dict[int, dict[str, float]] = {
            report_id: {} for report_id in report_ids
        }
        if not report_ids:
            return totals

        query = text(
            """
            SELECT
                compliance_report_id,
                COALESCE(NULLIF(fuel_code::text, ''), 'No fuel code')
                    || ' (' ||
                COALESCE(fuel_category::text, 'Unknown fuel category')
                    || ' - ' ||
                COALESCE(fuel_type::text, 'Unknown fuel type')
                    || ')' AS fuel_code_label,
                SUM(
                    CASE
                        WHEN COALESCE(quantity, 0) > 0 THEN quantity
                        ELSE COALESCE(q1_quantity, 0)
                           + COALESCE(q2_quantity, 0)
                           + COALESCE(q3_quantity, 0)
                           + COALESCE(q4_quantity, 0)
                    END
                ) AS total_quantity
            FROM vw_fuel_supply_analytics_base
            WHERE compliance_report_id IN :compliance_report_ids
              AND NULLIF(fuel_code::text, '') IS NOT NULL
            GROUP BY
                compliance_report_id,
                COALESCE(NULLIF(fuel_code::text, ''), 'No fuel code'),
                COALESCE(fuel_category::text, 'Unknown fuel category'),
                COALESCE(fuel_type::text, 'Unknown fuel type')
            HAVING SUM(
                CASE
                    WHEN COALESCE(quantity, 0) > 0 THEN quantity
                    ELSE COALESCE(q1_quantity, 0)
                       + COALESCE(q2_quantity, 0)
                       + COALESCE(q3_quantity, 0)
                       + COALESCE(q4_quantity, 0)
                END
            ) <> 0
            ORDER BY fuel_code_label
            """
        ).bindparams(bindparam("compliance_report_ids", expanding=True))

        started_at = perf_counter()
        result = await self.db.execute(query, {"compliance_report_ids": report_ids})
        rows = result.mappings().all()
        for row in rows:
            totals[row["compliance_report_id"]][row["fuel_code_label"]] = float(
                row["total_quantity"] or 0
            )
        logger.info(
            "compliance_report_review_query_timing",
            query_name="fuel_supply_fuel_code_totals",
            view_name="vw_fuel_supply_analytics_base",
            compliance_report_ids=report_ids,
            report_count=len(report_ids),
            row_count=len(rows),
            duration_ms=round((perf_counter() - started_at) * 1000, 1),
        )
        return totals

    @repo_handler
    async def get_report_chain_organization_id(
        self, compliance_report_id: int
    ) -> Optional[int]:
        anchor = await self._get_report_chain_anchor(compliance_report_id)
        if not anchor:
            return None
        return anchor[2]

    @repo_handler
    async def get_supplemental_report_ids_in_chain(
        self, compliance_report_id: int
    ) -> List[int]:
        """
        Return ids of compliance reports in the same chain (up to and including
        this report's version) whose version > 0 — i.e. supplemental reports
        that may have edited this chain. Used to flag activity sections as
        edited even when the only change was a deletion.
        """
        anchor = await self.db.execute(
            select(
                ComplianceReport.compliance_report_group_uuid,
                ComplianceReport.version,
            ).where(ComplianceReport.compliance_report_id == compliance_report_id)
        )
        row = anchor.first()
        if not row or not row[0]:
            return []
        group_uuid, version = row

        result = await self.db.execute(
            select(ComplianceReport.compliance_report_id).where(
                and_(
                    ComplianceReport.compliance_report_group_uuid == group_uuid,
                    ComplianceReport.version > 0,
                    ComplianceReport.version <= version,
                )
            )
        )
        return [r[0] for r in result.all()]

    @repo_handler
    async def get_compliance_report_chain(self, group_uuid: str):
        # Build base query with all necessary joins
        query = (
            select(ComplianceReport)
            .options(*self._get_base_report_options())
            .where(ComplianceReport.compliance_report_group_uuid == group_uuid)
        )

        # Ensure ordering by version
        query = query.order_by(ComplianceReport.version.desc())
        result = await self.db.execute(query)
        compliance_reports = result.scalars().unique().all()

        return [
            ComplianceReportBaseSchema.model_validate(report)
            for report in compliance_reports
        ]

    @repo_handler
    async def update_compliance_report(
        self, report: ComplianceReport
    ) -> ComplianceReportBaseSchema:
        """Persists the changes made to the ComplianceReport object to the database."""
        try:
            await self.db.flush()

            # Reload the report with all necessary relationships
            refreshed_report = await self.db.scalar(
                select(ComplianceReport)
                .options(*self._get_base_report_options(include_transaction=False))
                .where(
                    ComplianceReport.compliance_report_id == report.compliance_report_id
                )
            )

            if not refreshed_report:
                raise ValueError(
                    f"Could not reload report {report.compliance_report_id}"
                )

            return ComplianceReportBaseSchema.model_validate(refreshed_report)

        except Exception as e:
            await self.db.rollback()
            logger.error(f"Error updating compliance report: {e}")
            raise

    @repo_handler
    async def get_all_org_reported_years(self, organization_id: int):

        return (
            (
                await self.db.execute(
                    select(CompliancePeriod)
                    .join(
                        ComplianceReport,
                        ComplianceReport.compliance_period_id
                        == CompliancePeriod.compliance_period_id,
                    )
                    .where(ComplianceReport.organization_id == organization_id)
                )
            )
            .scalars()
            .all()
        )

    @repo_handler
    async def get_adjacent_year_reports(
        self,
        organization_id: int,
        current_period_description: str,
        user: UserProfile,
    ) -> tuple[Optional[ComplianceReport], Optional[ComplianceReport]]:
        """
        Returns (prev, next) compliance reports for an org by year, using latest visible per user role.
        """
        excluded_statuses: list[ComplianceReportStatusEnum] = []
        if not any(
            user_has_roles(user, [role])
            for role in (RoleEnum.ANALYST, RoleEnum.DIRECTOR)
        ):
            excluded_statuses.append(ComplianceReportStatusEnum.Analyst_adjustment)
        if not user_has_roles(user, [RoleEnum.SUPPLIER]):
            excluded_statuses.append(ComplianceReportStatusEnum.Draft)

        status_ids: list[int] = []
        for status in excluded_statuses:
            status_row = await self.get_compliance_report_status_by_desc(status.value)
            if status_row is not None:
                status_ids.append(status_row.compliance_report_status_id)

        # Match can_access_report: suppliers see government reassessments only
        # once they are assessed or exempted, regardless of organization metadata.
        hide_gov_reassessments = user_has_roles(user, [RoleEnum.SUPPLIER])
        finalized_status_ids: list[int] = []
        if hide_gov_reassessments:
            for status in (
                ComplianceReportStatusEnum.Assessed,
                ComplianceReportStatusEnum.Exempted,
            ):
                status_row = await self.get_compliance_report_status_by_desc(
                    status.value
                )
                if status_row is not None:
                    finalized_status_ids.append(status_row.compliance_report_status_id)

        # Pick latest version per group, excluding certain statuses and hidden reassessments.
        inner = aliased(ComplianceReport)
        version_conditions = [
            inner.compliance_report_group_uuid
            == ComplianceReport.compliance_report_group_uuid,
        ]
        if status_ids:
            version_conditions.append(inner.current_status_id.notin_(status_ids))

        max_version_subq = select(func.max(inner.version)).where(*version_conditions)
        if hide_gov_reassessments:
            max_version_subq = max_version_subq.where(
                or_(
                    inner.current_status_id.in_(finalized_status_ids),
                    inner.supplemental_initiator
                    != SupplementalInitiatorType.GOVERNMENT_REASSESSMENT,
                    inner.supplemental_initiator.is_(None),
                )
            )
        max_version_subq = max_version_subq.scalar_subquery()

        conditions = [
            ComplianceReport.organization_id == organization_id,
            ComplianceReport.version == max_version_subq,
        ]
        if status_ids:
            conditions.append(ComplianceReport.current_status_id.notin_(status_ids))

        query = (
            select(ComplianceReport)
            .options(
                joinedload(ComplianceReport.compliance_period),
                joinedload(ComplianceReport.current_status),
            )
            .join(
                CompliancePeriod,
                ComplianceReport.compliance_period_id
                == CompliancePeriod.compliance_period_id,
            )
            .where(and_(*conditions))
        )

        result = (await self.db.execute(query)).unique().scalars().all()

        # Keep only the newest-version report per compliance period, in case
        # several groups exist for the same year.
        latest_by_year: dict[str, ComplianceReport] = {}
        for report in result:
            period = report.compliance_period.description
            existing = latest_by_year.get(period)
            if existing is None or (report.version or 0) > (existing.version or 0):
                latest_by_year[period] = report

        def _year_key(period: str) -> int:
            try:
                return int(period)
            except (TypeError, ValueError):
                return 0

        try:
            current_year = int(current_period_description)
        except (TypeError, ValueError):
            return None, None

        previous_report: Optional[ComplianceReport] = None
        next_report: Optional[ComplianceReport] = None
        for period, report in latest_by_year.items():
            year = _year_key(period)
            if year < current_year:
                if previous_report is None or year > _year_key(
                    previous_report.compliance_period.description
                ):
                    previous_report = report
            elif year > current_year:
                if next_report is None or year < _year_key(
                    next_report.compliance_period.description
                ):
                    next_report = report

        return previous_report, next_report

    @repo_handler
    async def get_latest_report_by_group_uuid(
        self, group_uuid: str
    ) -> Optional[ComplianceReport]:
        """
        Retrieve the latest compliance report for a given group_uuid.
        This returns the report with the highest version number within the group.
        """
        result = await self.db.execute(
            select(ComplianceReport)
            .options(*self._get_base_report_options(include_transaction=False))
            .where(ComplianceReport.compliance_report_group_uuid == group_uuid)
            .order_by(ComplianceReport.version.desc())
            .limit(1)
        )
        return result.scalars().first()

    @repo_handler
    async def get_draft_report_by_group_uuid(
        self, group_uuid: str
    ) -> Optional[ComplianceReport]:
        """
        Retrieve a draft compliance report for a given group_uuid if one exists.
        This is used to check if a draft already exists before creating a new one.
        """
        # Query for a draft report in the group
        result = await self.db.execute(
            select(ComplianceReport)
            .options(*self._get_minimal_report_options())
            .where(
                ComplianceReport.compliance_report_group_uuid == group_uuid,
                ComplianceReport.current_status.has(ComplianceReportStatus.status.in_([
                    ComplianceReportStatusEnum.Draft,
                    ComplianceReportStatusEnum.Analyst_adjustment,
                ])),
            )
            .order_by(ComplianceReport.version.desc())
        )
        return result.scalars().first()

    async def _reassign_internal_comments(self, compliance_report_id: int) -> None:
        """
        Move a report's internal comment links to the newest surviving version of
        the same chain before the report itself is deleted (#5087).

        Internal comments are the record of a report's review history, so they have
        to outlive the version they happened to be written on: deleting an analyst
        adjustment used to take the recommend and return comments with it. Comment
        reads already span the whole chain (``get_related_compliance_report_ids``),
        so re-pointing the association is enough for the comments to keep showing.

        When no other version survives there is nothing left to hold the links, so
        they are deleted as before.
        """
        group_uuid = await self.db.scalar(
            select(ComplianceReport.compliance_report_group_uuid).where(
                ComplianceReport.compliance_report_id == compliance_report_id
            )
        )

        target_id = None
        if group_uuid:
            target_id = await self.db.scalar(
                select(ComplianceReport.compliance_report_id)
                .where(
                    ComplianceReport.compliance_report_group_uuid == group_uuid,
                    ComplianceReport.compliance_report_id != compliance_report_id,
                )
                .order_by(ComplianceReport.version.desc())
                .limit(1)
            )

        if target_id is None:
            await self.db.execute(
                delete(ComplianceReportInternalComment).where(
                    ComplianceReportInternalComment.compliance_report_id
                    == compliance_report_id
                )
            )
            return

        # The composite primary key allows one row per (report, comment) pair, so
        # drop any link the target already holds before re-pointing the rest.
        already_linked = select(
            ComplianceReportInternalComment.internal_comment_id
        ).where(ComplianceReportInternalComment.compliance_report_id == target_id)
        await self.db.execute(
            delete(ComplianceReportInternalComment).where(
                ComplianceReportInternalComment.compliance_report_id
                == compliance_report_id,
                ComplianceReportInternalComment.internal_comment_id.in_(already_linked),
            )
        )

        result = await self.db.execute(
            update(ComplianceReportInternalComment)
            .where(
                ComplianceReportInternalComment.compliance_report_id
                == compliance_report_id
            )
            .values(
                compliance_report_id=target_id,
                compliance_report_group_uuid=group_uuid,
            )
        )
        if result.rowcount:
            logger.info(
                f"Moved {result.rowcount} internal comment(s) from compliance report "
                f"{compliance_report_id} to {target_id} before deletion"
            )

    @repo_handler
    async def delete_compliance_report(self, compliance_report_id: int) -> bool:
        """
        Deletes a compliance report and all its related data by ID using concurrent operations.

        This performs a cascading delete of all related entities including:
        - ComplianceReportSummary
        - ComplianceReportHistory
        - ComplianceReportInternalComment (moved to a surviving version when the
          chain has one, rather than deleted - see _reassign_internal_comments)
        - NotionalTransfer
        - FuelSupply
        - FuelExport
        - AllocationAgreement
        - OtherUses
        - FinalSupplyEquipment
        - ComplianceReportOrganizationSnapshot
        - Document associations
        """
        # Internal comments are preserved on a surviving version of the chain
        # where possible, so this runs before (and instead of) deleting them.
        await self._reassign_internal_comments(compliance_report_id)

        # Create a list of delete operations
        delete_operations = [
            # Child tables with no interdependencies
            self.db.execute(
                delete(compliance_report_document_association).where(
                    compliance_report_document_association.c.compliance_report_id
                    == compliance_report_id
                )
            ),
            self.db.execute(
                delete(ComplianceReportOrganizationSnapshot).where(
                    ComplianceReportOrganizationSnapshot.compliance_report_id
                    == compliance_report_id
                )
            ),
            self.db.execute(
                delete(ComplianceReportSummary).where(
                    ComplianceReportSummary.compliance_report_id == compliance_report_id
                )
            ),
            self.db.execute(
                delete(ComplianceReportHistory).where(
                    ComplianceReportHistory.compliance_report_id == compliance_report_id
                )
            ),
            self.db.execute(
                delete(NotionalTransfer).where(
                    NotionalTransfer.compliance_report_id == compliance_report_id
                )
            ),
            self.db.execute(
                delete(FuelSupply).where(
                    FuelSupply.compliance_report_id == compliance_report_id
                )
            ),
            self.db.execute(
                delete(FuelExport).where(
                    FuelExport.compliance_report_id == compliance_report_id
                )
            ),
            self.db.execute(
                delete(AllocationAgreement).where(
                    AllocationAgreement.compliance_report_id == compliance_report_id
                )
            ),
            self.db.execute(
                delete(OtherUses).where(
                    OtherUses.compliance_report_id == compliance_report_id
                )
            ),
            self.db.execute(
                delete(FinalSupplyEquipment).where(
                    FinalSupplyEquipment.compliance_report_id == compliance_report_id
                )
            ),
        ]

        # Execute all child table deletes concurrently
        await asyncio.gather(*delete_operations)

        # After all child records are deleted, delete the parent report
        await self.db.execute(
            delete(ComplianceReport).where(
                ComplianceReport.compliance_report_id == compliance_report_id
            )
        )

        await self.db.flush()
        logger.info(f"Successfully deleted compliance report {compliance_report_id}")
        return True

    async def get_latest_visible_reports_query(
        self,
        excluded_statuses: List[ComplianceReportStatusEnum],
        user_organization_id=None,
    ):
        # Build a correlated subquery to determine the maximum version for each group,
        # filtering only reports with a status not in the excluded list.

        status_ids = []
        for status in excluded_statuses:
            status = await self.get_compliance_report_status_by_desc(status.value)
            status_ids.append(status.compliance_report_status_id)

        max_version_subq = (
            select(func.max(ComplianceReport.version))
            .where(
                ComplianceReportListView.compliance_report_group_uuid
                == ComplianceReport.compliance_report_group_uuid,
                ComplianceReport.current_status_id.notin_(status_ids),
            )
            .scalar_subquery()
        )

        # Hide government reports unless they are assessed
        if user_organization_id is not None:
            assessed = await self.get_compliance_report_status_by_desc(
                ComplianceReportStatusEnum.Assessed.value
            )
            max_version_subq = max_version_subq.where(
                or_(
                    ComplianceReport.current_status_id
                    == assessed.compliance_report_status_id,
                    or_(
                        ComplianceReport.supplemental_initiator
                        != SupplementalInitiatorType.GOVERNMENT_REASSESSMENT,
                        ComplianceReport.supplemental_initiator.is_(None),
                    ),
                )
            )

        # Build the main query filtering out excluded statuses and ensuring that
        # the report version equals the maximum visible version for that group.
        query = select(ComplianceReportListView).where(
            ComplianceReportListView.report_status_id.notin_(status_ids),
            ComplianceReportListView.version == max_version_subq,
        )

        # Optionally filter by organization_id if it is provided.
        if user_organization_id is not None:
            query = query.where(
                ComplianceReportListView.organization_id == user_organization_id
            )

        return query

    @repo_handler
    async def get_compliance_report_statuses(self):
        """
        Retrieve all compliance report statuses from the database
        """
        result = await self.db.execute(select(ComplianceReportStatus))
        return result.scalars().all()

    class ConfigType(TypedDict):
        field: str
        model: Type
        dto_class: Type
        id_field: str
        relationships: List[tuple[str, str]]

    @repo_handler
    async def get_changelog_data(
        self,
        compliance_report_group_uuid: str,
        config: ConfigType,
        user: UserProfile,
    ) -> List:
        try:

            model = config["model"]
            dto = config["dto"]
            relationships = config["relationships"]

            # Build the subquery
            subquery = (
                select(model.compliance_report_id)
                .where(
                    model.compliance_report_id == ComplianceReport.compliance_report_id
                )
                .limit(1)
            )

            # Build base query conditions
            query_conditions = [
                ComplianceReport.compliance_report_group_uuid
                == compliance_report_group_uuid,
                exists(subquery),
                # Always filter out reports with no current_status (NULL)
                ComplianceReport.current_status_id.is_not(None),
            ]

            # Add status filtering for government users
            if is_government_user(user):
                logger.info(
                    "Government user detected, adding draft status filter to query",
                    user_id=user.user_profile_id,
                    username=user.keycloak_username,
                )
                # Filter out draft reports at the database level
                query_conditions.append(
                    ComplianceReport.current_status_id
                    != select(ComplianceReportStatus.compliance_report_status_id)
                    .where(
                        ComplianceReportStatus.status
                        == ComplianceReportStatusEnum.Draft
                    )
                    .scalar_subquery()
                )
            else:
                final_status = select(
                    ComplianceReportStatus.compliance_report_status_id
                ).where(
                    ComplianceReportStatus.status.in_([
                        ComplianceReportStatusEnum.Assessed,
                        ComplianceReportStatusEnum.Exempted,
                    ])
                )
                query_conditions.append(
                    or_(
                        ComplianceReport.supplemental_initiator.is_(None),
                        ComplianceReport.supplemental_initiator
                        != SupplementalInitiatorType.GOVERNMENT_REASSESSMENT,
                        ComplianceReport.current_status_id.in_(final_status),
                    )
                )

            if not (
                user_has_roles(user, [RoleEnum.ANALYST])
                or user_has_roles(user, [RoleEnum.DIRECTOR])
            ):
                query_conditions.append(
                    ComplianceReport.current_status_id.in_(
                        select(ComplianceReportStatus.compliance_report_status_id).where(
                            ComplianceReportStatus.status
                            != ComplianceReportStatusEnum.Analyst_adjustment
                        )
                    )
                )

            # Get the specific schedule relationship for this data type
            schedule_relationships = set()
            for rel, _ in relationships:
                schedule_relationships.add(rel)

            # Build the main query
            reports_query = (
                select(ComplianceReport)
                .where(and_(*query_conditions))
                .options(
                    *self._get_base_report_options(),
                    # Each schedule collection is loaded with its own IN query.
                    # Joining it alongside history multiplied the row count by
                    # (history entries x schedule rows) per report. The
                    # sub-relationships are many-to-one and stay joined inside
                    # that IN query.
                    *[
                        selectinload(getattr(ComplianceReport, rel)).options(
                            *[
                                joinedload(getattr(model, sub_rel))
                                for parent_rel, sub_rel in relationships
                                if parent_rel == rel
                            ]
                        )
                        for rel in schedule_relationships
                    ],
                )
                .order_by(ComplianceReport.version.desc())
            )

            # Execute the query and fetch results
            reports = (await self.db.execute(reports_query)).scalars().unique().all()

            logger.info(
                "Changelog data query executed",
                user_id=user.user_profile_id,
                total_reports_returned=len(reports),
            )

            return reports
        except Exception as e:
            logger.error(f"Error in get_changelog_data: {e}", exc_info=True)
            raise

    @repo_handler
    async def get_related_compliance_report_ids(self, report_id: int) -> List[int]:
        """
        Retrieve all compliance report IDs that belong to the same chain (same group_uuid)
        as the given report_id.

        Args:
            report_id: The compliance report ID to find related reports for

        Returns:
            List of all compliance report IDs in the same chain, ordered by version desc
        """
        # First, get the group_uuid for the given report_id
        group_uuid_result = await self.db.execute(
            select(ComplianceReport.compliance_report_group_uuid)
            .where(ComplianceReport.compliance_report_id == report_id)
            .limit(1)
        )
        group_uuid = group_uuid_result.scalars().first()

        if not group_uuid:
            # Report not found, return empty list
            return []

        # Now get all report IDs with the same group_uuid
        related_reports_result = await self.db.execute(
            select(ComplianceReport.compliance_report_id)
            .where(ComplianceReport.compliance_report_group_uuid == group_uuid)
            .order_by(ComplianceReport.version.desc())
        )

        return related_reports_result.scalars().all()

    @repo_handler
    async def assign_analyst_to_report(
        self, report_id: int, assigned_analyst_id: Optional[int]
    ) -> None:
        """
        Assign or unassign an analyst to/from a compliance report.
        """
        await self.db.execute(
            text(
                "UPDATE compliance_report SET assigned_analyst_id = :analyst_id WHERE compliance_report_id = :report_id"
            ),
            {"analyst_id": assigned_analyst_id, "report_id": report_id},
        )
        await self.db.flush()

    @repo_handler
    async def get_user_by_id(self, user_id: int) -> Optional[UserProfile]:
        """
        Get a user by their ID with roles loaded.
        """
        from lcfs.db.models.user.UserRole import UserRole

        result = await self.db.execute(
            select(UserProfile)
            .options(joinedload(UserProfile.user_roles).joinedload(UserRole.role))
            .where(UserProfile.user_profile_id == user_id)
        )
        return result.unique().scalar_one_or_none()

    @repo_handler
    async def get_active_idir_analysts(self) -> List[UserProfile]:
        """
        Get all active IDIR users with Analyst role for assignment dropdown.
        """
        from lcfs.db.models.user.UserRole import UserRole
        from lcfs.db.models.user.Role import Role

        result = await self.db.execute(
            select(UserProfile)
            .join(UserRole, UserProfile.user_profile_id == UserRole.user_profile_id)
            .join(Role, UserRole.role_id == Role.role_id)
            .where(
                and_(
                    UserProfile.is_active == True,
                    UserProfile.organization_id.is_(
                        None
                    ),  # IDIR users have no organization
                    Role.name == RoleEnum.ANALYST,
                )
            )
            .order_by(UserProfile.first_name, UserProfile.last_name)
        )
        return result.scalars().all()
