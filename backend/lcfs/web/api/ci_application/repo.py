"""
Repository layer for the Carbon Intensity (CI) application module.

Encapsulates all SQLAlchemy access for ci_application and its related
lookup / history tables. Service-layer code never touches the session
directly so that future steps (Pathways, Documents, Sign & submit,
Government decision) plug into the same data-access surface.
"""

import math
import re
from typing import Dict, List, Optional, Sequence, Tuple

import structlog
from fastapi import Depends
from sqlalchemy import (
    BigInteger,
    Integer,
    String,
    and_,
    asc,
    case,
    cast,
    desc,
    func,
    or_,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.ci_application import (
    CIApplication,
    CIApplicationFuelCodeAssociation,
    CIApplicationHistory,
    CIApplicationStatus,
    Pathway,
    PathwayAdditionalAttribute,
    PathwayApplicationType,
    PathwayFeedstockTransportMode,
    PathwayFinishedFuelTransportMode,
    PathwayFuelCodeType,
)
from lcfs.db.models.ci_application.CIApplication import (
    ci_application_document_association,
)
from lcfs.db.models.document import Document
from lcfs.db.models.comment.CIApplicationInternalComment import (
    CIApplicationInternalComment,
)
from lcfs.db.models.comment.InternalComment import InternalComment
from lcfs.db.models.fuel.FeedstockFuelTransportMode import FeedstockFuelTransportMode
from lcfs.db.models.fuel.FinishedFuelTransportMode import FinishedFuelTransportMode
from lcfs.db.models.fuel.FuelCode import FuelCode
from lcfs.db.models.fuel.FuelProductionFacility import FuelProductionFacility
from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatus, FuelCodeStatusEnum
from lcfs.db.models.fuel.FuelType import FuelType
from lcfs.db.models.fuel.AdditionalAttribute import AdditionalAttribute
from lcfs.db.models.fuel.TransportMode import TransportMode
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.user.Role import Role, RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.user.UserRole import UserRole
from lcfs.web.api.base import (
    PaginationRequestSchema,
    PaginatedQueryBuilder,
    apply_filter_conditions,
    drop_unsupported_filters,
)
from lcfs.web.core.decorators import repo_handler

logger = structlog.get_logger(__name__)

VERIFICATION_LEVEL_EXPR = case(
    (CIApplication.verification_2_date.isnot(None), "VX2"),
    (CIApplication.verification_1_date.isnot(None), "VX1"),
    else_=None,
)

PRIORITY_SCORE_EXPR = func.coalesce(
    CIApplication.verification_2_priority_score,
    CIApplication.priority_score,
)

# Grid-facing filter / sort resolvers. Keys use the post-validation
# snake_case form (FilterModel.field / SortOrder.field route incoming
# values through camel_to_snake). Unknown filters and sorts are ignored
# (filters are logged).
_DIRECT_FILTER_COLUMNS = {
    "ci_application_id": CIApplication.ci_application_id,
    "facility_city": CIApplication.facility_city,
    "facility_country": CIApplication.facility_country,
    "facility_province_state": CIApplication.facility_province_state,
    "facility_nameplate_capacity": CIApplication.facility_nameplate_capacity,
    "proposed_fuel_code_effective_date": CIApplication.proposed_fuel_code_effective_date,
    "priority_score": PRIORITY_SCORE_EXPR,
    "verification_level": VERIFICATION_LEVEL_EXPR,
    "update_date": CIApplication.update_date,
    "create_date": CIApplication.create_date,
}


def _resolve_value(f):
    if f.filter_type == "set":
        return f.values or []
    if f.filter_type == "date":
        if f.type == "inRange":
            return [f.date_from, f.date_to or f.date_from]
        return f.filter or f.date_from
    return f.filter


def _build_ci_application_id_condition(f):
    """Filter ci_application_id while ignoring non-digit input characters."""
    raw = _resolve_value(f)
    if raw is None:
        return None
    digits_only = re.sub(r"\D", "", str(raw))
    if not digits_only:
        return None

    raw_id = cast(CIApplication.ci_application_id, String)
    return apply_filter_conditions(raw_id, digits_only, f.type, "text")


def _build_status_condition(f):
    inner = apply_filter_conditions(
        CIApplicationStatus.status, _resolve_value(f), f.type, f.filter_type
    )
    return CIApplication.ci_application_status.has(inner) if inner is not None else None


def _build_organization_condition(f):
    inner = apply_filter_conditions(
        Organization.name, _resolve_value(f), f.type, f.filter_type
    )
    return CIApplication.organization.has(inner) if inner is not None else None


def _build_production_facility_location_condition(f):
    # concat_ws skips NULLs so rows with partial data still match.
    expr = func.concat_ws(
        " ",
        CIApplication.facility_city,
        CIApplication.facility_province_state,
        CIApplication.facility_country,
    )
    return apply_filter_conditions(expr, _resolve_value(f), f.type, f.filter_type)


_NESTED_FILTER_BUILDERS = {
    "status.status": _build_status_condition,
    "organization.name": _build_organization_condition,
    "production_facility_location": _build_production_facility_location_condition,
}

# The government grid offers these filters but they are not applied server-side
# yet; accept them quietly instead of logging them as unsupported.
_UNAPPLIED_GRID_FILTERS = {"assigned_analyst", "last_comment"}


class CIApplicationRepository:
    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    # ------------------------------------------------------------------
    # Lookup data
    # ------------------------------------------------------------------

    @repo_handler
    async def get_statuses(self) -> Sequence[CIApplicationStatus]:
        result = await self.db.execute(
            select(CIApplicationStatus).order_by(CIApplicationStatus.display_order)
        )
        return result.scalars().all()

    @repo_handler
    async def get_in_progress_counts(self) -> Dict[str, int]:
        """
        Counts CI applications awaiting government action by status.
        """
        query = (
            select(
                CIApplicationStatus.status,
                func.count(CIApplication.ci_application_id),
            )
            .select_from(CIApplication)
            .join(
                CIApplicationStatus,
                CIApplication.status_id == CIApplicationStatus.ci_application_status_id,
            )
            .where(CIApplicationStatus.status.in_(["Submitted", "Recommended"]))
            .group_by(CIApplicationStatus.status)
        )
        result = await self.db.execute(query)
        counts = {row[0]: row[1] for row in result.all()}
        return {
            "submitted": counts.get("Submitted", 0),
            "recommended": counts.get("Recommended", 0),
        }

    @repo_handler
    async def get_status_by_name(self, status: str) -> Optional[CIApplicationStatus]:
        result = await self.db.execute(
            select(CIApplicationStatus).where(CIApplicationStatus.status == status)
        )
        return result.scalar_one_or_none()

    @repo_handler
    async def get_pathway_application_types(
        self,
    ) -> Sequence[PathwayApplicationType]:
        result = await self.db.execute(
            select(PathwayApplicationType).order_by(
                PathwayApplicationType.display_order
            )
        )
        return result.scalars().all()

    @repo_handler
    async def get_pathway_fuel_code_types(self) -> Sequence[PathwayFuelCodeType]:
        result = await self.db.execute(
            select(PathwayFuelCodeType).order_by(PathwayFuelCodeType.display_order)
        )
        return result.scalars().all()

    @repo_handler
    async def get_fuel_types(self) -> Sequence[FuelType]:
        result = await self.db.execute(select(FuelType).order_by(FuelType.fuel_type))
        return result.scalars().all()

    @repo_handler
    async def get_transport_modes(self) -> Sequence[TransportMode]:
        result = await self.db.execute(
            select(TransportMode).order_by(TransportMode.transport_mode)
        )
        return result.scalars().all()

    @repo_handler
    async def get_additional_attributes(self) -> Sequence[AdditionalAttribute]:
        result = await self.db.execute(
            select(AdditionalAttribute)
            .where(AdditionalAttribute.active.is_(True))
            .order_by(AdditionalAttribute.display_order, AdditionalAttribute.name)
        )
        return result.scalars().all()

    @repo_handler
    async def get_approved_fuel_codes(
        self, organization_id: Optional[int] = None
    ) -> Sequence[FuelCode]:
        """
        Approved fuel codes the applicant can renew. Eagerly loads the
        prefix (for display string assembly) and the fuel type (used to
        auto-populate locked grid cells when a renewal row is selected).

        Only the *latest iteration* of each fuel code group is returned. A
        group is a shared prefix + base suffix (the part before the ``.`` in
        ``fuel_suffix``, e.g. ``102`` in ``102.3``); iterations are the numeric
        sub-versions, and a renewal always continues from the most recent one.
        This covers both current and archived fuel codes — an "archived" code
        is still ``Approved`` status, only its effective/expiration dates place
        it outside the current compliance period — so an expired series is
        still renewable from its last iteration.

        When ``organization_id`` is provided, only iterations owned by that
        organization are returned — BCeID CI applicants must not see other
        organizations' fuel codes. ``None`` returns all approved codes
        (government callers).
        """
        base_suffix = func.split_part(FuelCode.fuel_suffix, ".", 1)
        main_version = cast(base_suffix, BigInteger)
        sub_version = cast(func.split_part(FuelCode.fuel_suffix, ".", 2), Integer)

        query = (
            select(FuelCode)
            .options(
                selectinload(FuelCode.fuel_code_prefix),
                selectinload(FuelCode.fuel_code_status),
                selectinload(FuelCode.fuel_type),
            )
            .join(FuelCode.fuel_code_status)
            .where(FuelCodeStatus.status == FuelCodeStatusEnum.Approved)
            # One row per (prefix, base suffix) group, keeping the highest
            # iteration — DISTINCT ON needs the leading ORDER BY to match.
            .distinct(FuelCode.prefix_id, main_version)
            .order_by(
                FuelCode.prefix_id,
                main_version,
                desc(sub_version),
            )
        )
        if organization_id is not None:
            query = query.where(FuelCode.organization_id == organization_id)
        result = await self.db.execute(query)
        return result.scalars().all()

    # ------------------------------------------------------------------
    # CI application CRUD
    # ------------------------------------------------------------------

    @repo_handler
    async def get_by_id(self, ci_application_id: int) -> Optional[CIApplication]:
        result = await self.db.execute(
            select(CIApplication)
            .options(
                selectinload(CIApplication.organization),
                selectinload(CIApplication.organization).selectinload(
                    Organization.org_address
                ),
                selectinload(CIApplication.fuel_production_facility).selectinload(
                    FuelProductionFacility.documents
                ),
                selectinload(CIApplication.ci_application_status),
                selectinload(CIApplication.assigned_analyst),
                selectinload(CIApplication.verification_1_user),
                selectinload(CIApplication.verification_2_user),
                selectinload(CIApplication.recommendation_user),
                selectinload(CIApplication.approval_user),
                selectinload(CIApplication.history_records),
                selectinload(CIApplication.pathways).selectinload(
                    Pathway.application_type
                ),
                selectinload(CIApplication.pathways).selectinload(
                    Pathway.fuel_code_type
                ),
                selectinload(CIApplication.pathways).selectinload(Pathway.fuel_type),
                selectinload(CIApplication.pathways).selectinload(
                    Pathway.fuel_production_facility
                ),
                selectinload(CIApplication.pathways)
                .selectinload(Pathway.fuel_code)
                .selectinload(FuelCode.fuel_code_prefix),
                selectinload(CIApplication.pathways)
                .selectinload(Pathway.fuel_code)
                .selectinload(FuelCode.fuel_type),
                selectinload(CIApplication.pathways)
                .selectinload(Pathway.fuel_code)
                .selectinload(FuelCode.fuel_production_facility),
                selectinload(CIApplication.pathways)
                .selectinload(Pathway.feedstock_transport_modes)
                .selectinload(PathwayFeedstockTransportMode.transport_mode),
                selectinload(CIApplication.pathways)
                .selectinload(Pathway.finished_fuel_transport_modes)
                .selectinload(PathwayFinishedFuelTransportMode.transport_mode),
                selectinload(CIApplication.pathways)
                .selectinload(Pathway.additional_attributes)
                .selectinload(PathwayAdditionalAttribute.additional_attribute),
                selectinload(
                    CIApplication.generated_fuel_code_associations
                ).selectinload(CIApplicationFuelCodeAssociation.pathway),
                selectinload(CIApplication.generated_fuel_code_associations)
                .selectinload(CIApplicationFuelCodeAssociation.fuel_code)
                .selectinload(FuelCode.fuel_code_status),
                selectinload(CIApplication.generated_fuel_code_associations)
                .selectinload(CIApplicationFuelCodeAssociation.fuel_code)
                .selectinload(FuelCode.fuel_code_prefix),
                selectinload(CIApplication.generated_fuel_code_associations)
                .selectinload(CIApplicationFuelCodeAssociation.fuel_code)
                .selectinload(FuelCode.fuel_type),
                selectinload(CIApplication.generated_fuel_code_associations)
                .selectinload(CIApplicationFuelCodeAssociation.fuel_code)
                .selectinload(FuelCode.fuel_production_facility)
                .selectinload(FuelProductionFacility.fuel_codes),
                selectinload(CIApplication.generated_fuel_code_associations)
                .selectinload(CIApplicationFuelCodeAssociation.fuel_code)
                .selectinload(FuelCode.feedstock_fuel_transport_modes)
                .selectinload(FeedstockFuelTransportMode.feedstock_fuel_transport_mode),
                selectinload(CIApplication.generated_fuel_code_associations)
                .selectinload(CIApplicationFuelCodeAssociation.fuel_code)
                .selectinload(FuelCode.finished_fuel_transport_modes)
                .selectinload(FinishedFuelTransportMode.finished_fuel_transport_mode),
            )
            .where(CIApplication.ci_application_id == ci_application_id)
        )
        return result.scalar_one_or_none()

    # Relationships read when serializing or syncing a facility. Loaded
    # explicitly so no lazy load can fire under asyncpg, including on
    # facilities created earlier in the same request.
    FACILITY_RELATIONSHIPS = ("documents", "fuel_codes")

    @staticmethod
    def _facility_load_options():
        # Built per call: evaluating relationship attributes at import time
        # would configure mappers before all models are loaded.
        return [
            selectinload(getattr(FuelProductionFacility, name))
            for name in CIApplicationRepository.FACILITY_RELATIONSHIPS
        ]

    @repo_handler
    async def get_facility_for_organization(
        self, facility_id: int, organization_id: int
    ) -> Optional[FuelProductionFacility]:
        result = await self.db.execute(
            select(FuelProductionFacility)
            .options(*self._facility_load_options())
            .where(
                FuelProductionFacility.fuel_production_facility_id == facility_id,
                FuelProductionFacility.organization_id == organization_id,
            )
        )
        return result.scalar_one_or_none()

    @repo_handler
    async def get_facilities_for_organization(
        self, organization_id: int
    ) -> List[FuelProductionFacility]:
        result = await self.db.execute(
            select(FuelProductionFacility)
            .options(*self._facility_load_options())
            .where(FuelProductionFacility.organization_id == organization_id)
            .order_by(
                FuelProductionFacility.name,
                FuelProductionFacility.fuel_production_facility_id,
            )
        )
        return list(result.scalars().all())

    @repo_handler
    async def get_facility_by_id(
        self, facility_id: int, for_update: bool = False
    ) -> Optional[FuelProductionFacility]:
        query = (
            select(FuelProductionFacility)
            .options(*self._facility_load_options())
            .where(FuelProductionFacility.fuel_production_facility_id == facility_id)
        )
        if for_update:
            query = query.with_for_update(of=FuelProductionFacility)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    @repo_handler
    async def has_non_draft_facility_application(self, facility_id: int) -> bool:
        query = (
            select(CIApplication.ci_application_id)
            .join(CIApplication.ci_application_status)
            .where(
                or_(
                    CIApplication.fuel_production_facility_id == facility_id,
                    CIApplication.pathways.any(
                        Pathway.fuel_production_facility_id == facility_id
                    ),
                ),
                CIApplicationStatus.status != "Draft",
            )
        )
        return bool(await self.db.scalar(select(query.exists())))

    @repo_handler
    async def has_facility_fuel_codes(self, facility_id: int) -> bool:
        query = select(FuelCode.fuel_code_id).where(
            FuelCode.fuel_production_facility_id == facility_id
        )
        return bool(await self.db.scalar(select(query.exists())))

    @repo_handler
    async def create_facility(
        self, facility: FuelProductionFacility
    ) -> FuelProductionFacility:
        self.db.add(facility)
        await self.db.flush()
        # A freshly flushed instance has no loaded collections; refresh them
        # here (inside the greenlet) so later attribute reads do no IO.
        await self.db.refresh(facility, list(self.FACILITY_RELATIONSHIPS))
        return facility

    @repo_handler
    async def create(self, ci_application: CIApplication) -> CIApplication:
        self.db.add(ci_application)
        await self.db.flush()
        await self.db.refresh(
            ci_application,
            [
                "ci_application_status",
                "organization",
                "facility_nameplate_capacity_unit",
            ],
        )
        return ci_application

    @repo_handler
    async def update(self, ci_application: CIApplication) -> CIApplication:
        await self.db.flush()
        await self.db.refresh(
            ci_application,
            [
                "ci_application_status",
                "organization",
                "facility_nameplate_capacity_unit",
            ],
        )
        return ci_application

    @repo_handler
    async def delete(self, ci_application: CIApplication) -> None:
        await self.db.delete(ci_application)
        await self.db.flush()

    @repo_handler
    async def refresh_pathways(self, ci_application: CIApplication) -> None:
        """
        Force a re-load of the parent's ``pathways`` collection so a stale
        cached relationship (left behind by raw ``delete()`` + ``db.add()``
        in ``replace_pathways``) doesn't leak into response serialization.
        """
        await self.db.refresh(ci_application, ["pathways"])

    @repo_handler
    async def replace_pathways(
        self,
        ci_application_id: int,
        pathways: List[Pathway],
        preserve_history: bool = False,
    ) -> List[Pathway]:
        """
        Replace the full set of pathways for a CI application.

        Step 2 always submits the entire grid, so we delete existing rows
        and insert the new ones in one unit of work. The application
        owns its pathways via a delete-orphan cascade, so the simple
        ``DELETE FROM pathway WHERE ci_application_id = :id`` mirrors
        what an ORM-level removal would do without forcing the service
        layer to load every existing row first.
        """
        from sqlalchemy import delete

        if not preserve_history:
            await self.db.execute(
                delete(Pathway).where(Pathway.ci_application_id == ci_application_id)
            )
        for pathway in pathways:
            pathway.ci_application_id = ci_application_id
            self.db.add(pathway)
        await self.db.flush()
        return pathways

    @repo_handler
    async def get_pathways(self, ci_application_id: int) -> List[Pathway]:
        result = await self.db.execute(
            select(Pathway)
            .options(
                selectinload(Pathway.application_type),
                selectinload(Pathway.fuel_code_type),
                selectinload(Pathway.fuel_type),
                selectinload(Pathway.fuel_code).selectinload(FuelCode.fuel_code_prefix),
                selectinload(Pathway.fuel_code).selectinload(FuelCode.fuel_type),
                selectinload(Pathway.feedstock_transport_modes).selectinload(
                    PathwayFeedstockTransportMode.transport_mode
                ),
                selectinload(Pathway.finished_fuel_transport_modes).selectinload(
                    PathwayFinishedFuelTransportMode.transport_mode
                ),
            )
            .where(Pathway.ci_application_id == ci_application_id)
            .order_by(Pathway.pathway_id)
        )
        return list(result.scalars().all())

    @repo_handler
    async def get_document_categories(self, ci_application_id: int) -> List[str]:
        """
        Return just the ``document_category`` values currently linked to
        this CI application. Used by Step 3's required-uploads check; we
        deliberately don't pull Document rows so the validation stays cheap.
        """
        stmt = (
            select(ci_application_document_association.c.document_category)
            .join(
                Document,
                Document.document_id
                == ci_application_document_association.c.document_id,
            )
            .where(
                ci_application_document_association.c.ci_application_id
                == ci_application_id,
                Document.deleted_date.is_(None),
            )
        )
        result = await self.db.execute(stmt)
        return [row[0] for row in result.all()]

    @repo_handler
    async def get_fuel_codes_by_ids(
        self, fuel_code_ids: Sequence[int]
    ) -> List[FuelCode]:
        if not fuel_code_ids:
            return []
        result = await self.db.execute(
            select(FuelCode).where(FuelCode.fuel_code_id.in_(list(fuel_code_ids)))
        )
        return list(result.scalars().all())

    @repo_handler
    async def add_history(
        self,
        ci_application: CIApplication,
        snapshot: Optional[dict] = None,
    ) -> CIApplicationHistory:
        history = CIApplicationHistory(
            ci_application_id=ci_application.ci_application_id,
            status_id=ci_application.status_id,
            ci_application_snapshot=snapshot,
            group_uuid=ci_application.group_uuid,
            version=ci_application.version,
        )
        self.db.add(history)
        await self.db.flush()
        await self.db.refresh(ci_application, ["history_records"])
        return history

    # Step 5 comment thread now lives in the shared internal_comments
    # framework (see lcfs.web.api.internal_comment). The legacy
    # add_comment / list_comments methods that piggybacked on
    # ci_application_history.ci_application_snapshot were removed when CI
    # applications were migrated onto the shared system.

    # ------------------------------------------------------------------
    # Paginated listing
    # ------------------------------------------------------------------

    def _apply_filters(
        self,
        pagination: PaginationRequestSchema,
        include_internal_fields: bool = True,
    ) -> list:
        # Only the allow-listed fields below are filterable; anything else is
        # dropped and logged.
        known_fields = set(_DIRECT_FILTER_COLUMNS) | set(_NESTED_FILTER_BUILDERS)
        internal_fields = {"priority_score", "verification_level"}
        allowed = known_fields | _UNAPPLIED_GRID_FILTERS
        if not include_internal_fields:
            allowed -= internal_fields | _UNAPPLIED_GRID_FILTERS
        pagination = drop_unsupported_filters(pagination, allowed)
        relevant_filters = [f for f in pagination.filters if f.field in known_fields]

        def _direct_filter(column):
            return lambda f: apply_filter_conditions(
                column, _resolve_value(f), f.type, f.filter_type
            )

        custom_filters = {
            **_NESTED_FILTER_BUILDERS,
            "ci_application_id": _build_ci_application_id_condition,
            **{
                field: _direct_filter(column)
                for field, column in _DIRECT_FILTER_COLUMNS.items()
                if field != "ci_application_id"
            },
        }
        builder = PaginatedQueryBuilder(CIApplication, custom_filters=custom_filters)
        return builder.build_conditions(relevant_filters)

    def _apply_sorting(
        self,
        pagination: PaginationRequestSchema,
        include_internal_fields: bool = True,
    ):
        if not pagination.sort_orders:
            return [desc(CIApplication.update_date)]

        order_clauses = []
        hidden_fields = {"priority_score", "verification_level"}
        for s in pagination.sort_orders:
            if not include_internal_fields and s.field in hidden_fields:
                continue
            column = _DIRECT_FILTER_COLUMNS.get(s.field)
            if column is None:
                continue
            order_clauses.append(
                asc(column) if s.direction.lower() == "asc" else desc(column)
            )
        return order_clauses or [desc(CIApplication.update_date)]

    @repo_handler
    async def list_paginated(
        self,
        pagination: PaginationRequestSchema,
        organization_id: Optional[int] = None,
        exclude_draft: bool = False,
        include_internal_fields: bool = True,
    ) -> Tuple[List[CIApplication], int]:
        """
        Returns ``(items, total_count)``. When ``organization_id`` is
        provided the result is restricted to that org (supplier scope);
        government users pass ``None`` to see everything.
        """
        conditions = self._apply_filters(
            pagination, include_internal_fields=include_internal_fields
        )
        if organization_id is not None:
            conditions.append(CIApplication.organization_id == organization_id)
        if exclude_draft:
            conditions.append(
                CIApplication.ci_application_status.has(
                    CIApplicationStatus.status != "Draft"
                )
            )

        order_clauses = self._apply_sorting(
            pagination, include_internal_fields=include_internal_fields
        )
        offset = (pagination.page - 1) * pagination.size

        count_stmt = select(func.count(CIApplication.ci_application_id))
        if conditions:
            count_stmt = count_stmt.where(and_(*conditions))
        total = (await self.db.execute(count_stmt)).scalar_one()

        stmt = (
            select(CIApplication)
            .options(
                selectinload(CIApplication.ci_application_status),
                selectinload(CIApplication.organization),
                selectinload(CIApplication.organization).selectinload(
                    Organization.org_address
                ),
                selectinload(CIApplication.assigned_analyst),
                selectinload(CIApplication.assigned_analyst),
            )
            .order_by(*order_clauses)
            .offset(offset)
            .limit(pagination.size)
        )
        if conditions:
            stmt = stmt.where(and_(*conditions))

        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    @repo_handler
    async def get_latest_comments_by_ci_application_ids(
        self,
        ci_application_ids: Sequence[int],
    ) -> Dict[int, Tuple[InternalComment, str]]:
        if not ci_application_ids:
            return {}

        ranked_subq = (
            select(
                CIApplicationInternalComment.ci_application_id.label(
                    "ci_application_id"
                ),
                InternalComment.internal_comment_id.label("internal_comment_id"),
                func.row_number()
                .over(
                    partition_by=CIApplicationInternalComment.ci_application_id,
                    order_by=desc(InternalComment.create_date),
                )
                .label("rn"),
            )
            .join(
                InternalComment,
                InternalComment.internal_comment_id
                == CIApplicationInternalComment.internal_comment_id,
            )
            .where(
                CIApplicationInternalComment.ci_application_id.in_(
                    list(ci_application_ids)
                )
            )
            .subquery()
        )

        stmt = (
            select(
                ranked_subq.c.ci_application_id,
                InternalComment,
                UserProfile.first_name,
                UserProfile.last_name,
            )
            .join(
                InternalComment,
                InternalComment.internal_comment_id
                == ranked_subq.c.internal_comment_id,
            )
            .join(
                UserProfile,
                UserProfile.keycloak_username == InternalComment.create_user,
                isouter=True,
            )
            .where(ranked_subq.c.rn == 1)
        )
        result = await self.db.execute(stmt)

        out: Dict[int, Tuple[InternalComment, str]] = {}
        for ci_app_id, comment, first, last in result.all():
            full_name = " ".join(p for p in (first, last) if p).strip()
            out[ci_app_id] = (comment, full_name)
        return out

    @repo_handler
    async def get_user_by_id(self, user_profile_id: int) -> Optional[UserProfile]:
        result = await self.db.execute(
            select(UserProfile)
            .options(selectinload(UserProfile.user_roles).selectinload(UserRole.role))
            .where(UserProfile.user_profile_id == user_profile_id)
        )
        return result.scalar_one_or_none()

    @repo_handler
    async def get_active_idir_analysts(self) -> List[UserProfile]:
        result = await self.db.execute(
            select(UserProfile)
            .join(UserRole, UserProfile.user_profile_id == UserRole.user_profile_id)
            .join(Role, UserRole.role_id == Role.role_id)
            .where(
                and_(
                    UserProfile.is_active == True,
                    UserProfile.organization_id.is_(None),
                    Role.name == RoleEnum.ANALYST,
                )
            )
            .order_by(UserProfile.first_name, UserProfile.last_name)
        )
        return list(result.scalars().all())

    @staticmethod
    def total_pages(total: int, size: int) -> int:
        return math.ceil(total / size) if size else 0
