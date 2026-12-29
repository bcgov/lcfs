import operator
from datetime import date as date_type
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Dict, List, Optional, Sequence, Tuple

from fastapi import Depends
from sqlalchemy import BigInteger
from sqlalchemy import Date as SADate
from sqlalchemy import (
    Numeric,
    String,
    and_,
    asc,
    case,
    cast,
    desc,
    exists,
    func,
    or_,
    select,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from lcfs.db.base import ActionTypeEnum
from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.comment.DesignatedActionInternalComment import (
    DesignatedActionInternalComment,
)
from lcfs.db.models.comment.InitiativeAgreementInternalComment import (
    InitiativeAgreementInternalComment,
)
from lcfs.db.models.comment.InternalComment import InternalComment
from lcfs.db.models.document import Document
from lcfs.db.models.initiative_agreement.ChangeOrderVersion import (
    InitiativeAgreementNoteVersion,
)
from lcfs.db.models.initiative_agreement.DesignatedAction import (
    DesignatedAction,
    designated_action_document_association,
)
from lcfs.db.models.initiative_agreement.DesignatedActionHistory import (
    DesignatedActionHistory,
)
from lcfs.db.models.initiative_agreement.DesignatedActionStatus import (
    DesignatedActionStatus,
)
from lcfs.db.models.initiative_agreement.EvidenceRequirement import EvidenceRequirement
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    RECORD_KIND_AGREEMENT,
    InitiativeAgreement,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementChangeOrder import (
    InitiativeAgreementChangeOrder,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementHistory import (
    InitiativeAgreementHistory,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementLifecycleHistory import (
    InitiativeAgreementLifecycleHistory,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementLifecycleStatus import (
    InitiativeAgreementLifecycleStatus,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementNote import (
    InitiativeAgreementNote,
    InitiativeAgreementNoteDesignatedAction,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementStatus import (
    InitiativeAgreementStatus,
)
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.user.Role import Role, RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.user.UserRole import UserRole
from lcfs.web.api.base import (
    FilterModel,
    PaginationRequestSchema,
    log_unsupported_filter,
)
from lcfs.web.api.initiative_agreement.schema import (
    CreateInitiativeAgreementHistorySchema,
)
from lcfs.web.api.internal_comment.schema import CommentVisibilityEnum
from lcfs.web.core.decorators import repo_handler
from lcfs.web.exception.exceptions import DataNotFoundException


def _agreement_credit_totals():
    """
    Per-agreement credit totals calculated from the designated actions, in
    one aggregate rather than a subquery per row, so the grid can sort and
    filter on them and pages stay cheap.

    Only each action's current version counts, an action whose current
    version is a delete drops out, and so does one a change order has added
    but the Director has not yet accepted (#5555). The denormalized totals
    on initiative_agreement are caches and are not read here.

    Returns the aggregate and the two columns derived from it.

    - total_credits: the compliance units to be issued, in any status.
    - awarded_credits: the recommended credits of the actions whose approval
      issued a credit transaction. Approval is the only step that sets
      transaction_id, whether it ran on the submission (#5755) or, before
      that, on the action's own status.
    """
    # Built per call: aliasing a mapped class at import time forces mapper
    # configuration before every model module has loaded.
    action = aliased(DesignatedAction)
    newer_version = aliased(DesignatedAction)
    totals = (
        select(
            action.initiative_agreement_id.label("initiative_agreement_id"),
            func.sum(action.credit_allocation).label("total_credits"),
            func.sum(
                case(
                    (
                        action.transaction_id.isnot(None),
                        action.recommended_credits,
                    ),
                    else_=0,
                )
            ).label("awarded_credits"),
        )
        .where(
            action.action_type != ActionTypeEnum.DELETE,
            _in_package(action.pending_change_order_id),
            ~exists().where(
                newer_version.group_uuid == action.group_uuid,
                newer_version.version > action.version,
            ),
        )
        .group_by(action.initiative_agreement_id)
        .subquery("agreement_credit_totals")
    )
    # An agreement with no designated actions has no row in the aggregate.
    total_credits = cast(func.coalesce(totals.c.total_credits, 0), BigInteger)
    awarded_credits = cast(func.coalesce(totals.c.awarded_credits, 0), BigInteger)
    return totals, total_credits, awarded_credits


# Grid field names (snake_cased by PaginationRequestSchema) -> filter/sort columns
LIST_FIELD_COLUMNS = {
    "status": InitiativeAgreementLifecycleStatus.status,
    "lifecycle_status.status": InitiativeAgreementLifecycleStatus.status,
    "organization": Organization.name,
    "organization.name": Organization.name,
    "ia_code": InitiativeAgreement.ia_code,
    "title": InitiativeAgreement.title,
    "contact_name": InitiativeAgreement.contact_name,
    "entry_date": InitiativeAgreement.entry_date,
    "agreement_start_date": InitiativeAgreement.agreement_start_date,
    "agreement_end_date": InitiativeAgreement.agreement_end_date,
    "update_date": InitiativeAgreement.update_date,
    "create_date": InitiativeAgreement.create_date,
    "total_credits_allocated": InitiativeAgreement.total_credits_allocated,
    "total_credits_issued": InitiativeAgreement.total_credits_issued,
}
_DATE_FIELDS = {
    "entry_date",
    "agreement_start_date",
    "agreement_end_date",
    "update_date",
    "create_date",
}
_NUMBER_OPERATORS = {
    "equals": operator.eq,
    "notEqual": operator.ne,
    "lessThan": operator.lt,
    "lessThanOrEqual": operator.le,
    "greaterThan": operator.gt,
    "greaterThanOrEqual": operator.ge,
}


# Keys are snake_case: FilterModel converts incoming camelCase field names.
DA_LIST_FIELD_COLUMNS = {
    "action_number": DesignatedAction.action_number,
    "name": DesignatedAction.name,
    "credit_allocation": DesignatedAction.credit_allocation,
    "update_date": DesignatedAction.update_date,
    # The date for completion (#5203).
    "specified_date": DesignatedAction.specified_date,
    # The parent agreement's organization and code, for the module-wide
    # tab's columns (#5203).
    "organization": Organization.name,
    "organization.name": Organization.name,
    "ia_code": InitiativeAgreement.ia_code,
    # The floating select filter sends the analyst's user_profile_id.
    "assigned_analyst": DesignatedAction.assigned_analyst_id,
    # current_status is the status the grid shows, so it depends on the
    # latest submission: see _shown_da_status.
}

DA_DATE_FIELDS = {"update_date", "specified_date"}


def _shown_da_status():
    """The status the designated action grids show, as (label, progress).

    Once something is submitted it is the latest submission's status and
    sub-status (#5755, #5757), as reviewStatusLabel builds it in the
    frontend; before that, the action's own. Progress puts the submission's
    statuses on the lookup's display_order scale, so sorting follows the
    workflow, not the alphabet: 'Not started' before 'Underway' before
    'Approved'."""
    # Imported here, like the other submission queries: the models import
    # one another.
    from lcfs.db.models.initiative_agreement.DaEocSubmission import (
        EVENT_SUB_STATUS_CHANGE,
        SUB_STATUS_ASSIGNED,
        SUB_STATUS_INFORMATION_REQUESTED,
        SUB_STATUS_INFORMATION_UPDATED,
        SUB_STATUS_UNDER_REVIEW,
        DaEocSubmission,
        DaEocSubmissionHistory,
    )
    from lcfs.web.api.initiative_agreement.workflow import (
        SUBMISSION_STATUS_APPROVED,
        SUBMISSION_STATUS_DRAFT,
        SUBMISSION_STATUS_RECOMMENDED_BY_ANALYST,
        SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER,
        SUBMISSION_STATUS_REJECTED,
        SUBMISSION_STATUSES_WITH_SUB_STATUS,
    )

    def latest(column):
        return (
            select(column)
            .where(
                DaEocSubmission.designated_action_id
                == DesignatedAction.designated_action_id,
                DaEocSubmission.status != SUBMISSION_STATUS_DRAFT,
            )
            .order_by(DaEocSubmission.da_eoc_submission_id.desc())
            .limit(1)
            .correlate(DesignatedAction)
            .scalar_subquery()
        )

    status = latest(DaEocSubmission.status)
    # The latest event wins, a NULL clear included.
    last_sub_status = (
        select(DaEocSubmissionHistory.sub_status)
        .where(
            DaEocSubmissionHistory.da_eoc_submission_id
            == latest(DaEocSubmission.da_eoc_submission_id),
            DaEocSubmissionHistory.event == EVENT_SUB_STATUS_CHANGE,
        )
        .order_by(DaEocSubmissionHistory.da_eoc_submission_history_id.desc())
        .limit(1)
        .correlate(DesignatedAction)
        .scalar_subquery()
    )
    sub_status = case(
        (status.in_(SUBMISSION_STATUSES_WITH_SUB_STATUS), last_sub_status)
    )
    label = case(
        (status.is_(None), DesignatedActionStatus.status),
        (sub_status.isnot(None), status + " - " + sub_status),
        else_=status,
    )
    progress = case(
        (status.is_(None), DesignatedActionStatus.display_order),
        (status == SUBMISSION_STATUS_RECOMMENDED_BY_ANALYST, 50),
        (status == SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER, 60),
        (status == SUBMISSION_STATUS_APPROVED, 70),
        (status == SUBMISSION_STATUS_REJECTED, 90),
        # Submitted, by what is happening to it.
        (sub_status == SUB_STATUS_ASSIGNED, 25),
        (sub_status == SUB_STATUS_UNDER_REVIEW, 30),
        (sub_status == SUB_STATUS_INFORMATION_REQUESTED, 40),
        (sub_status == SUB_STATUS_INFORMATION_UPDATED, 45),
        else_=20,
    )
    return label, progress


def _not_in_statuses(status_column, hidden_statuses):
    """Rows whose lifecycle status is not hidden. A row with no status at
    all is kept: NOT IN would drop it as NULL."""
    return or_(status_column.is_(None), status_column.notin_(hidden_statuses))


def _in_package(pending_column, change_order_id=None):
    """Rows in the accepted package, plus, when change_order_id is given,
    the rows that change order added (#5555). A record an unaccepted change
    order added is never part of what an organization sees, nor of the
    package's totals."""
    if change_order_id is None:
        return pending_column.is_(None)
    return or_(pending_column.is_(None), pending_column == change_order_id)


def _status_column(aliases):
    """The lifecycle status as the caller sees it: an organization sees a
    change order draft as Underway (#5555), and filters and sorts that way."""
    column = InitiativeAgreementLifecycleStatus.status
    if not aliases:
        return column
    return case(
        *[(column == shown, alias) for shown, alias in aliases.items()],
        else_=column,
    )


def _parse_date(value: str) -> "date_type | None":
    """
    Parse an ISO-8601 date string (e.g. '2026-09-15' or '2026-09-15T00:00:00')
    into a Python date object.  Returns None when the value is blank or
    unparseable so callers can skip the filter rather than raise.
    """
    if not value:
        return None
    try:
        # Accept both 'YYYY-MM-DD' and 'YYYY-MM-DDTHH:MM:SS…'
        return date_type.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def _build_list_filter(filter_model, columns=None, date_fields=None):
    """Translate one AG-Grid filter model into a SQLAlchemy condition."""
    columns = LIST_FIELD_COLUMNS if columns is None else columns
    date_fields = _DATE_FIELDS if date_fields is None else date_fields
    column = columns.get(filter_model.field)
    if column is None:
        log_unsupported_filter(filter_model.field)
        return None

    if filter_model.filter_type == "date" or filter_model.field in date_fields:
        date_col = cast(column, SADate)
        if filter_model.type == "inRange":
            date_from = _parse_date(filter_model.date_from)
            date_to = _parse_date(filter_model.date_to)
            if date_from is None or date_to is None:
                return None
            return and_(date_col >= date_from, date_col <= date_to)
        value = _parse_date(filter_model.date_from or filter_model.filter)
        if value is None:
            return None
        if filter_model.type == "equals":
            return date_col == value
        if filter_model.type == "lessThan":
            return date_col < value
        if filter_model.type == "greaterThan":
            return date_col > value
        return None

    if filter_model.filter_type == "number":
        operation = _NUMBER_OPERATORS.get(filter_model.type)
        try:
            value = Decimal(str(filter_model.filter))
        except (InvalidOperation, ValueError):
            return None
        if operation is None or not value.is_finite():
            return None
        # Cast so a fractional value (e.g. 99.5) compares instead of being
        # bound as an integer.
        return operation(cast(column, Numeric), value)

    value = filter_model.filter
    if value is None:
        return None
    if filter_model.type == "contains":
        return column.ilike(f"%{value}%")
    if filter_model.type == "startsWith":
        return column.ilike(f"{value}%")
    if filter_model.type == "endsWith":
        return column.ilike(f"%{value}")
    if filter_model.type in ("equals", "notEqual"):
        condition = column == value
        return ~condition if filter_model.type == "notEqual" else condition
    return None


class InitiativeAgreementRepository:
    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    @repo_handler
    async def get_initiative_agreement_by_id(
        self, initiative_agreement_id: int, *, for_update: bool = False
    ) -> Optional[InitiativeAgreement]:
        """The agreement, or None. ``for_update`` locks its row until the
        transaction ends and re-reads it, so a lifecycle change sees the
        status another request may have just committed."""
        query = (
            select(InitiativeAgreement)
            .options(
                selectinload(InitiativeAgreement.to_organization).selectinload(
                    Organization.org_address
                ),
                selectinload(InitiativeAgreement.current_status),
                # Agreement-management callers read the lifecycle status;
                # a lazy load of it here raises MissingGreenlet.
                selectinload(InitiativeAgreement.lifecycle_status),
                selectinload(InitiativeAgreement.history).selectinload(
                    InitiativeAgreementHistory.user_profile
                ),
                selectinload(InitiativeAgreement.history).selectinload(
                    InitiativeAgreementHistory.initiative_agreement_status
                ),
            )
            .where(
                InitiativeAgreement.initiative_agreement_id == initiative_agreement_id
            )
        )
        if for_update:
            query = query.with_for_update(of=InitiativeAgreement).execution_options(
                populate_existing=True
            )
        result = await self.db.execute(query)
        return result.scalars().first()

    @repo_handler
    async def lock_agreement_for_package_edit(
        self, initiative_agreement_id: int
    ) -> Optional[InitiativeAgreement]:
        """The agreement, its row held until the transaction ends and its
        lifecycle re-read, for a package edit to check against (#5554).

        FOR KEY SHARE conflicts with the FOR UPDATE a lifecycle change takes
        (Set to Underway), so the two cannot interleave: the edit either
        finishes first or waits and then sees the new status. It does not
        conflict with the plain updates the review workflow makes to the
        agreement's credit totals, so an approval and a package edit never
        deadlock over the row.
        """
        result = await self.db.execute(
            select(InitiativeAgreement)
            .options(selectinload(InitiativeAgreement.lifecycle_status))
            .where(
                InitiativeAgreement.initiative_agreement_id == initiative_agreement_id
            )
            .with_for_update(key_share=True, of=InitiativeAgreement)
            .execution_options(populate_existing=True)
        )
        return result.scalars().first()

    @repo_handler
    async def create_initiative_agreement(
        self, initiative_agreement: InitiativeAgreement
    ) -> InitiativeAgreement:
        self.db.add(initiative_agreement)
        await self.db.flush()
        await self.db.refresh(
            initiative_agreement,
            [
                "to_organization",
                "current_status",
                "history",
            ],
        )  # Ensures that all specified relations are up-to-date
        return initiative_agreement

    @repo_handler
    async def update_initiative_agreement(
        self, initiative_agreement: InitiativeAgreement
    ) -> InitiativeAgreement:
        merged_initiative_agreement = await self.db.merge(initiative_agreement)
        await self.db.flush()
        return merged_initiative_agreement

    @repo_handler
    async def get_initiative_agreement_status_by_name(
        self, status_name: str
    ) -> InitiativeAgreementStatus:
        query = await self.db.execute(
            select(InitiativeAgreementStatus).where(
                InitiativeAgreementStatus.status == status_name
            )
        )
        status = query.scalars().first()

        if not status:
            raise DataNotFoundException(
                f"Initiative Agreement status '{status_name}' not found"
            )

        return status

    @repo_handler
    async def add_initiative_agreement_history(
        self, history: CreateInitiativeAgreementHistorySchema
    ) -> InitiativeAgreementHistory:
        """
        Adds a new record to the initiative agreement history in the database.

        Args:
            initiative_agreement_id (int): The ID of the initiative agreement to which this history record relates.
            initiative_agreement_status_id (int): The status ID that describes the current state of the initiative agreement.
            user_profile_id (int): The ID of the user who made the change.

        Returns:
            InitiativeAgreementHistory: The newly created initiative agreement history record.
        """
        new_history_record = InitiativeAgreementHistory(
            initiative_agreement_id=history.initiative_agreement_id,
            initiative_agreement_status_id=history.initiative_agreement_status_id,
            user_profile_id=history.user_profile_id,
            display_name=history.display_name,
        )
        self.db.add(new_history_record)
        await self.db.flush()
        return new_history_record

    @repo_handler
    async def update_initiative_agreement_history(
        self, history: CreateInitiativeAgreementHistorySchema
    ) -> InitiativeAgreementHistory:
        """
        Updates an initiative agreement history record in the database.

        Args:
            initiative_agreement_id (int): The ID of the initiative agreement to which this history record relates.
            initiative_agreement_status_id (int): The status ID that describes the current state of the initiative agreement.
            user_profile_id (int): The ID of the user who made the change.

        Returns:
            InitiativeAgreementHistory: The updated initiative agreement history record.
        """
        existing_history = await self.db.scalar(
            select(InitiativeAgreementHistory).where(
                and_(
                    InitiativeAgreementHistory.initiative_agreement_id
                    == history.initiative_agreement_id,
                    InitiativeAgreementHistory.initiative_agreement_status_id
                    == history.initiative_agreement_status_id,
                )
            )
        )
        existing_history.create_date = datetime.now(timezone.utc)
        existing_history.update_date = datetime.now(timezone.utc)
        existing_history.user_profile_id = history.user_profile_id
        existing_history.display_name = history.display_name
        self.db.add(existing_history)
        await self.db.flush()
        return existing_history

    @repo_handler
    async def refresh_initiative_agreement(
        self, initiative_agreement: InitiativeAgreement
    ) -> InitiativeAgreement:
        """
        Commits and refreshes an initiative agreement object in db session

        """
        await self.db.flush()
        await self.db.refresh(initiative_agreement)
        return initiative_agreement

    @repo_handler
    async def get_initiative_agreements_paginated(
        self,
        pagination: PaginationRequestSchema,
        organization_id: Optional[int] = None,
        hidden_statuses: Sequence[str] = (),
        status_aliases: Optional[Dict[str, str]] = None,
    ) -> Tuple[List[Tuple[InitiativeAgreement, int, int]], int]:
        """
        Paginated, filterable agreements query for the agreement-management
        grid. When organization_id is provided the result is scoped to that
        organization (non-government callers). Agreements in any of
        hidden_statuses are left out. status_aliases maps a status to the one
        the caller sees in its place, for filtering and sorting.

        Each row is (agreement, total_credits, awarded_credits); the credit
        totals are calculated from the designated actions in the query so
        they paginate, sort and filter like any other column.
        """
        credit_totals, total_credits, awarded_credits = _agreement_credit_totals()
        query = (
            select(
                InitiativeAgreement,
                total_credits.label("total_credits"),
                awarded_credits.label("awarded_credits"),
            )
            # Outer join: agreement records carry a lifecycle status, not the
            # credit-award status, and it is nullable until one is set.
            .outerjoin(InitiativeAgreement.lifecycle_status)
            # Outer join: an agreement can be saved before its organization
            # is known (#5186).
            .outerjoin(InitiativeAgreement.to_organization)
            # Outer join: an agreement with no designated actions has no
            # totals row; it shows 0.
            .outerjoin(
                credit_totals,
                credit_totals.c.initiative_agreement_id
                == InitiativeAgreement.initiative_agreement_id,
            )
            # Excludes the legacy one-row-per-credit-award records that share
            # this table until the transaction-flow cutover.
            .where(InitiativeAgreement.record_kind == RECORD_KIND_AGREEMENT)
        )
        if organization_id is not None:
            query = query.where(
                InitiativeAgreement.to_organization_id == organization_id
            )
        if hidden_statuses:
            query = query.where(
                _not_in_statuses(
                    InitiativeAgreementLifecycleStatus.status, hidden_statuses
                )
            )
        status_column = _status_column(status_aliases)
        list_columns = {
            **LIST_FIELD_COLUMNS,
            "status": status_column,
            "lifecycle_status.status": status_column,
            "total_credits": total_credits,
            "awarded_credits": awarded_credits,
        }
        for filter_model in pagination.filters:
            condition = _build_list_filter(filter_model, columns=list_columns)
            if condition is not None:
                query = query.where(condition)

        order_by_clauses = []
        for order in pagination.sort_orders:
            column = list_columns.get(order.field)
            if column is None:
                continue
            order_by_clauses.append(
                desc(column) if order.direction == "desc" else asc(column)
            )
        if not order_by_clauses:
            order_by_clauses = [desc(InitiativeAgreement.update_date)]
        # Credit totals tie often; without a unique tiebreaker rows can
        # repeat or vanish across pages.
        order_by_clauses.append(asc(InitiativeAgreement.initiative_agreement_id))

        count_query = select(func.count()).select_from(
            query.with_only_columns(
                InitiativeAgreement.initiative_agreement_id
            ).subquery()
        )
        total_count = (await self.db.execute(count_query)).scalar_one()

        offset = (pagination.page - 1) * pagination.size
        result = await self.db.execute(
            query.options(
                selectinload(InitiativeAgreement.lifecycle_status),
                selectinload(InitiativeAgreement.to_organization),
            )
            .order_by(*order_by_clauses)
            .offset(offset)
            .limit(pagination.size)
        )
        return [tuple(row) for row in result.all()], total_count

    @repo_handler
    async def get_initiative_agreement_profile(
        self, initiative_agreement_id: int
    ) -> Optional[InitiativeAgreement]:
        """Agreement with organization, status and designated actions loaded."""
        query = (
            select(InitiativeAgreement)
            .options(
                # The detail card renders the organization's address block, so
                # it must be eager-loaded; a lazy load raises MissingGreenlet.
                selectinload(InitiativeAgreement.to_organization).selectinload(
                    Organization.org_address
                ),
                selectinload(InitiativeAgreement.lifecycle_status),
                selectinload(InitiativeAgreement.designated_actions).selectinload(
                    DesignatedAction.current_status
                ),
                selectinload(InitiativeAgreement.designated_actions).selectinload(
                    DesignatedAction.assigned_analyst
                ),
            )
            .where(
                InitiativeAgreement.initiative_agreement_id == initiative_agreement_id
            )
        )
        result = await self.db.execute(query)
        return result.scalars().first()

    @repo_handler
    async def get_current_designated_actions(
        self,
        initiative_agreement_id: int,
        include_change_order_id: Optional[int] = None,
    ) -> List[DesignatedAction]:
        """
        The current version of each designated action in the accepted
        package, plus those include_change_order_id's change order added.

        Change orders keep each action's row and record its versions in
        designated_action_version (#5555), so a group holds one row; the
        latest-version-per-group join is kept for rows written before that.
        """
        latest = (
            select(
                DesignatedAction.group_uuid,
                func.max(DesignatedAction.version).label("max_version"),
            )
            .where(DesignatedAction.initiative_agreement_id == initiative_agreement_id)
            .group_by(DesignatedAction.group_uuid)
            .subquery()
        )
        query = (
            select(DesignatedAction)
            .join(
                latest,
                and_(
                    DesignatedAction.group_uuid == latest.c.group_uuid,
                    DesignatedAction.version == latest.c.max_version,
                ),
            )
            .options(
                selectinload(DesignatedAction.current_status),
                selectinload(DesignatedAction.assigned_analyst),
            )
            .where(
                DesignatedAction.initiative_agreement_id == initiative_agreement_id,
                DesignatedAction.action_type != ActionTypeEnum.DELETE,
                _in_package(
                    DesignatedAction.pending_change_order_id,
                    include_change_order_id,
                ),
            )
            .order_by(asc(DesignatedAction.action_number))
        )
        result = await self.db.execute(query)
        return result.scalars().all()

    @repo_handler
    async def get_designated_action_document_targets(
        self, initiative_agreement_id: int, username: str
    ) -> List[Tuple[int, int]]:
        """Return only action versions with deleted files visible to this user."""
        visible_document = (
            select(Document.document_id)
            .join(
                designated_action_document_association,
                designated_action_document_association.c.document_id
                == Document.document_id,
            )
            .where(
                designated_action_document_association.c.designated_action_id
                == DesignatedAction.designated_action_id,
                Document.deleted_date.is_not(None),
                or_(Document.create_user == username, Document.deleted_by == username),
            )
            .exists()
        )
        result = await self.db.execute(
            select(
                DesignatedAction.designated_action_id,
                DesignatedAction.action_number,
            )
            .where(
                DesignatedAction.initiative_agreement_id == initiative_agreement_id,
                visible_document,
            )
            .order_by(
                DesignatedAction.action_number,
                DesignatedAction.version,
            )
        )
        return [(row[0], row[1]) for row in result.all()]

    @repo_handler
    async def get_latest_comments_by_agreement_ids(
        self,
        initiative_agreement_ids: Sequence[int],
        include_internal: bool,
    ) -> Dict[int, Tuple[InternalComment, str]]:
        """
        The newest comment visible to the caller, per agreement.

        One query for the whole page rather than one per row.

        ``include_internal`` is false for non-government callers, and the
        visibility filter is applied *before* ranking on purpose: filtering
        afterwards would return nothing for an agreement whose newest comment
        is internal, rather than the newest comment that caller may actually
        see.
        """
        if not initiative_agreement_ids:
            return {}

        ranked = (
            select(
                InitiativeAgreementInternalComment.initiative_agreement_id.label(
                    "initiative_agreement_id"
                ),
                InternalComment.internal_comment_id.label("internal_comment_id"),
                func.row_number()
                .over(
                    partition_by=(
                        InitiativeAgreementInternalComment.initiative_agreement_id
                    ),
                    order_by=desc(InternalComment.create_date),
                )
                .label("rn"),
            )
            .join(
                InternalComment,
                InternalComment.internal_comment_id
                == InitiativeAgreementInternalComment.internal_comment_id,
            )
            .where(
                InitiativeAgreementInternalComment.initiative_agreement_id.in_(
                    list(initiative_agreement_ids)
                )
            )
        )
        if not include_internal:
            ranked = ranked.where(
                InternalComment.visibility == CommentVisibilityEnum.PUBLIC.value
            )

        ranked_subq = ranked.subquery()

        stmt = (
            select(
                ranked_subq.c.initiative_agreement_id,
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

        latest: Dict[int, Tuple[InternalComment, str]] = {}
        for agreement_id, comment, first_name, last_name in result.all():
            full_name = " ".join(p for p in (first_name, last_name) if p).strip()
            latest[agreement_id] = (comment, full_name)
        return latest

    @repo_handler
    async def get_designated_actions_paginated(
        self,
        initiative_agreement_id: Optional[int],
        pagination: PaginationRequestSchema,
        hidden_statuses: Sequence[str] = (),
        include_change_order_id: Optional[int] = None,
    ) -> Tuple[List[DesignatedAction], int]:
        """
        Paginated current-version designated actions. Scoped to one
        agreement for its detail-page grid, or across every agreement
        when *initiative_agreement_id* is None for the module's Designated
        actions tab (#5078). Change orders append rows sharing group_uuid,
        so the base set is the highest version per group. Actions of
        agreements in any of hidden_statuses are left out, as are actions a
        change order has added but not had accepted, unless it is
        include_change_order_id's (#5555).
        """
        latest = select(
            DesignatedAction.group_uuid,
            func.max(DesignatedAction.version).label("max_version"),
        )
        if initiative_agreement_id is not None:
            latest = latest.where(
                DesignatedAction.initiative_agreement_id == initiative_agreement_id
            )
        latest = latest.group_by(DesignatedAction.group_uuid).subquery()
        query = (
            select(DesignatedAction)
            .join(
                latest,
                and_(
                    DesignatedAction.group_uuid == latest.c.group_uuid,
                    DesignatedAction.version == latest.c.max_version,
                ),
            )
            .join(
                DesignatedActionStatus,
                DesignatedAction.current_status_id
                == DesignatedActionStatus.designated_action_status_id,
            )
            # The parent agreement, its organization and its lifecycle
            # status, for the organization and IA name columns (#5203) and
            # the hidden-status rule. Each is at most one row per action.
            .join(
                InitiativeAgreement,
                DesignatedAction.initiative_agreement_id
                == InitiativeAgreement.initiative_agreement_id,
            )
            .outerjoin(
                Organization,
                InitiativeAgreement.to_organization_id == Organization.organization_id,
            )
            .outerjoin(
                InitiativeAgreementLifecycleStatus,
                InitiativeAgreement.lifecycle_status_id
                == InitiativeAgreementLifecycleStatus.initiative_agreement_lifecycle_status_id,
            )
            .where(
                DesignatedAction.action_type != ActionTypeEnum.DELETE,
                _in_package(
                    DesignatedAction.pending_change_order_id,
                    include_change_order_id,
                ),
            )
        )
        if initiative_agreement_id is not None:
            query = query.where(
                DesignatedAction.initiative_agreement_id == initiative_agreement_id
            )
        if hidden_statuses:
            query = query.where(
                _not_in_statuses(
                    InitiativeAgreementLifecycleStatus.status, hidden_statuses
                )
            )
        shown_status, status_progress = _shown_da_status()
        filter_columns = {**DA_LIST_FIELD_COLUMNS, "current_status": shown_status}
        sort_columns = {**DA_LIST_FIELD_COLUMNS, "current_status": status_progress}
        for filter_model in pagination.filters:
            # The analyst floating filter's value crosses the wire as a
            # string; the column is an integer FK.
            if (
                filter_model.field == "assigned_analyst"
                and isinstance(filter_model.filter, str)
                and filter_model.filter.isdigit()
            ):
                filter_model.filter = int(filter_model.filter)
            condition = _build_list_filter(
                filter_model, columns=filter_columns, date_fields=DA_DATE_FIELDS
            )
            if condition is not None:
                query = query.where(condition)

        order_by_clauses = []
        for order in pagination.sort_orders:
            column = sort_columns.get(order.field)
            if column is None:
                continue
            order_by_clauses.append(
                desc(column) if order.direction == "desc" else asc(column)
            )
        if not order_by_clauses:
            order_by_clauses = [asc(DesignatedAction.action_number)]

        count_query = select(func.count()).select_from(
            query.with_only_columns(DesignatedAction.designated_action_id).subquery()
        )
        total_count = (await self.db.execute(count_query)).scalar_one()

        offset = (pagination.page - 1) * pagination.size
        result = await self.db.execute(
            query.options(
                selectinload(DesignatedAction.current_status),
                selectinload(DesignatedAction.assigned_analyst),
                # The module-wide grid shows which agreement each row
                # belongs to and its organization; loaded here so the
                # schema never lazy-loads.
                selectinload(DesignatedAction.initiative_agreement).selectinload(
                    InitiativeAgreement.to_organization
                ),
                # Whether the row's actions are open to DA activity (#5753).
                selectinload(DesignatedAction.initiative_agreement).selectinload(
                    InitiativeAgreement.lifecycle_status
                ),
            )
            .order_by(*order_by_clauses)
            .offset(offset)
            .limit(pagination.size)
        )
        return result.scalars().all(), total_count

    @repo_handler
    async def count_designated_actions_awaiting_director(self) -> int:
        """Designated actions forwarded for the Director's decision (#5017).

        Counted by the module-wide list's own query, so the dashboard count
        always equals the filtered list its link opens."""
        from lcfs.web.api.initiative_agreement.workflow import (
            SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER,
        )

        _, total = await self.get_designated_actions_paginated(
            None,
            PaginationRequestSchema(
                page=1,
                size=1,
                filters=[
                    FilterModel(
                        field="current_status",
                        filter_type="text",
                        type="equals",
                        filter=SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER,
                    )
                ],
            ),
        )
        return total

    @repo_handler
    async def get_designated_action_by_id(
        self, designated_action_id: int, *, for_update: bool = False
    ) -> Optional[DesignatedAction]:
        query = (
            select(DesignatedAction)
            .options(
                selectinload(DesignatedAction.current_status),
                selectinload(DesignatedAction.assigned_analyst),
                # The agreement's lifecycle decides who may see the action.
                selectinload(DesignatedAction.initiative_agreement).selectinload(
                    InitiativeAgreement.lifecycle_status
                ),
            )
            .where(DesignatedAction.designated_action_id == designated_action_id)
            # Refresh relationships even when the row is already in the
            # identity map — the assignment flow re-reads after mutating.
            .execution_options(populate_existing=True)
        )
        if for_update:
            query = query.with_for_update(of=DesignatedAction)
        result = await self.db.execute(query)
        return result.scalars().first()

    @repo_handler
    async def add_issued_credits(
        self, initiative_agreement_id: int, credits: int
    ) -> None:
        """Avoid lost totals when different actions issue concurrently."""
        await self.db.execute(
            update(InitiativeAgreement)
            .where(
                InitiativeAgreement.initiative_agreement_id == initiative_agreement_id
            )
            .values(
                total_credits_issued=InitiativeAgreement.total_credits_issued + credits
            )
        )

    @repo_handler
    async def get_latest_comments_by_designated_action_ids(
        self,
        designated_actions: Sequence[DesignatedAction],
        include_internal: bool,
    ) -> Dict[int, Tuple[InternalComment, str]]:
        """
        The newest comment visible to the caller, per designated action.

        Comments associate by concrete id and carry a denormalized
        group_uuid so they survive change-order version rows — match either.
        The visibility filter is applied before ranking, as with agreements.
        """
        if not designated_actions:
            return {}
        ids = [da.designated_action_id for da in designated_actions]
        group_uuids = [da.group_uuid for da in designated_actions if da.group_uuid]

        assoc_matches = DesignatedActionInternalComment.designated_action_id.in_(ids)
        if group_uuids:
            assoc_matches = assoc_matches | (
                DesignatedActionInternalComment.designated_action_group_uuid.in_(
                    group_uuids
                )
            )

        ranked = (
            select(
                DesignatedActionInternalComment.designated_action_id.label(
                    "designated_action_id"
                ),
                DesignatedActionInternalComment.designated_action_group_uuid.label(
                    "designated_action_group_uuid"
                ),
                InternalComment.internal_comment_id.label("internal_comment_id"),
                func.row_number()
                .over(
                    partition_by=func.coalesce(
                        DesignatedActionInternalComment.designated_action_group_uuid,
                        func.cast(
                            DesignatedActionInternalComment.designated_action_id,
                            String,
                        ),
                    ),
                    order_by=desc(InternalComment.create_date),
                )
                .label("rn"),
            )
            .join(
                InternalComment,
                InternalComment.internal_comment_id
                == DesignatedActionInternalComment.internal_comment_id,
            )
            .where(assoc_matches)
        )
        if not include_internal:
            ranked = ranked.where(
                InternalComment.visibility == CommentVisibilityEnum.PUBLIC.value
            )
        ranked_subq = ranked.subquery()

        stmt = (
            select(
                ranked_subq.c.designated_action_id,
                ranked_subq.c.designated_action_group_uuid,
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

        by_group = {da.group_uuid: da.designated_action_id for da in designated_actions}
        latest: Dict[int, Tuple[InternalComment, str]] = {}
        for da_id, group_uuid, comment, first_name, last_name in result.all():
            full_name = " ".join(p for p in (first_name, last_name) if p).strip()
            key = by_group.get(group_uuid, da_id)
            latest[key] = (comment, full_name)
        return latest

    @repo_handler
    async def get_evidence_requirements(
        self,
        designated_action_id: int,
        include_inactive: bool = False,
        include_change_order_id: Optional[int] = None,
    ) -> List[EvidenceRequirement]:
        """Requirements for one action, in their business numbering order:
        those in the accepted package, plus any include_change_order_id's
        change order added (#5555)."""
        query = select(EvidenceRequirement).where(
            EvidenceRequirement.designated_action_id == designated_action_id,
            _in_package(
                EvidenceRequirement.pending_change_order_id, include_change_order_id
            ),
        )
        if not include_inactive:
            query = query.where(EvidenceRequirement.is_active.is_(True))
        result = await self.db.execute(
            query.options(selectinload(EvidenceRequirement.reviewed_by)).order_by(
                asc(EvidenceRequirement.requirement_number),
                asc(EvidenceRequirement.evidence_requirement_id),
            )
        )
        return list(result.scalars().all())

    @repo_handler
    async def get_user_profile_by_id(
        self, user_profile_id: int
    ) -> Optional[UserProfile]:
        result = await self.db.execute(
            select(UserProfile).where(UserProfile.user_profile_id == user_profile_id)
        )
        return result.scalars().first()

    @repo_handler
    async def get_evidence_requirement(
        self, evidence_requirement_id: int
    ) -> Optional[EvidenceRequirement]:
        result = await self.db.execute(
            select(EvidenceRequirement)
            .options(selectinload(EvidenceRequirement.reviewed_by))
            .where(
                EvidenceRequirement.evidence_requirement_id == evidence_requirement_id
            )
            .execution_options(populate_existing=True)
        )
        return result.scalars().first()

    @repo_handler
    async def next_requirement_number(self, designated_action_id: int) -> int:
        """Next business number for an action, counting inactive rows so a
        deactivated requirement's number is never silently reused."""
        highest = (
            await self.db.execute(
                select(func.max(EvidenceRequirement.requirement_number)).where(
                    EvidenceRequirement.designated_action_id == designated_action_id
                )
            )
        ).scalar()
        return (highest or 0) + 1

    @repo_handler
    async def add_evidence_requirement(
        self, requirement: EvidenceRequirement
    ) -> EvidenceRequirement:
        self.db.add(requirement)
        await self.db.flush()
        await self.db.refresh(requirement)
        return requirement

    async def _lock_agreement(self, initiative_agreement_id: int) -> None:
        """Row-lock the agreement so concurrent note saves queue up rather
        than both passing the number check."""
        locked = await self.db.scalar(
            select(InitiativeAgreement.initiative_agreement_id)
            .where(
                InitiativeAgreement.initiative_agreement_id == initiative_agreement_id
            )
            .with_for_update()
        )
        if locked is None:
            raise DataNotFoundException(
                f"Initiative Agreement with id {initiative_agreement_id} not found"
            )

    async def _ensure_note_number_free(
        self,
        initiative_agreement_id: int,
        note_number: Decimal,
        exclude_note_id: Optional[int] = None,
    ) -> None:
        query = select(InitiativeAgreementNote.initiative_agreement_note_id).where(
            InitiativeAgreementNote.initiative_agreement_id == initiative_agreement_id,
            InitiativeAgreementNote.note_number == note_number,
            InitiativeAgreementNote.is_active.is_(True),
        )
        if exclude_note_id is not None:
            query = query.where(
                InitiativeAgreementNote.initiative_agreement_note_id != exclude_note_id
            )
        if await self.db.scalar(query) is not None:
            raise ValueError(
                f"Note number {note_number} is already in use for this "
                "initiative agreement."
            )

    @repo_handler
    async def next_note_number(self, initiative_agreement_id: int) -> Decimal:
        """The number after the agreement's highest active note."""
        highest = await self.db.scalar(
            select(func.max(InitiativeAgreementNote.note_number)).where(
                InitiativeAgreementNote.initiative_agreement_id
                == initiative_agreement_id,
                InitiativeAgreementNote.is_active.is_(True),
            )
        )
        return (highest or Decimal(0)) + Decimal(1)

    @repo_handler
    async def get_notes_with_editors(
        self,
        initiative_agreement_id: int,
        note_id: Optional[int] = None,
        include_change_order_id: Optional[int] = None,
    ) -> List[Tuple[InitiativeAgreementNote, Optional[UserProfile]]]:
        """An agreement's active notes in number order, each with the user
        who last edited it. Notes record that user as the audit
        ``update_user`` (a Keycloak username), so the profile is joined on
        it; it is None for a user no longer on file. Notes a change order
        added are included only for include_change_order_id (#5555)."""
        query = (
            select(InitiativeAgreementNote, UserProfile)
            .outerjoin(
                UserProfile,
                UserProfile.keycloak_username == InitiativeAgreementNote.update_user,
            )
            .where(
                InitiativeAgreementNote.initiative_agreement_id
                == initiative_agreement_id,
                InitiativeAgreementNote.is_active.is_(True),
                _in_package(
                    InitiativeAgreementNote.pending_change_order_id,
                    include_change_order_id,
                ),
            )
            .order_by(asc(InitiativeAgreementNote.note_number))
            .execution_options(populate_existing=True)
        )
        if note_id is not None:
            query = query.where(
                InitiativeAgreementNote.initiative_agreement_note_id == note_id
            )
        return [(note, editor) for note, editor in (await self.db.execute(query)).all()]

    @repo_handler
    async def update_initiative_agreement_note(
        self,
        initiative_agreement_id: int,
        note_id: int,
        note_text: str,
        note_number: Decimal,
        username: Optional[str] = None,
    ) -> InitiativeAgreementNote:
        """Change a note's number or text; the editor is recorded as the
        audit ``update_user``."""
        await self._lock_agreement(initiative_agreement_id)
        note = await self.db.scalar(
            select(InitiativeAgreementNote)
            .where(
                InitiativeAgreementNote.initiative_agreement_note_id == note_id,
                InitiativeAgreementNote.initiative_agreement_id
                == initiative_agreement_id,
            )
            .execution_options(populate_existing=True)
        )
        if note is None or not note.is_active:
            raise DataNotFoundException(f"Note with id {note_id} not found")

        if note.note_number == note_number and note.note_text == note_text:
            # Nothing changed, so the last edit must not move to this user.
            return note
        if note.note_number != note_number:
            await self._ensure_note_number_free(
                initiative_agreement_id, note_number, exclude_note_id=note_id
            )
        note.note_number = note_number
        note.note_text = note_text
        note.update_user = username
        await self.db.flush()
        await self.db.refresh(note)
        return note

    @repo_handler
    async def delete_initiative_agreement_note(
        self, initiative_agreement_id: int, note_id: int
    ) -> None:
        note = await self.db.scalar(
            select(InitiativeAgreementNote).where(
                InitiativeAgreementNote.initiative_agreement_note_id == note_id,
                InitiativeAgreementNote.initiative_agreement_id
                == initiative_agreement_id,
            )
        )
        if note is None or not note.is_active:
            raise DataNotFoundException(f"Note with id {note_id} not found")
        has_versions = await self.db.scalar(
            select(InitiativeAgreementNoteVersion.initiative_agreement_note_version_id)
            .where(
                InitiativeAgreementNoteVersion.initiative_agreement_note_id == note_id
            )
            .limit(1)
        )
        if has_versions is not None:
            # A change order has versioned it, so its history is kept (#5555).
            note.is_active = False
        else:
            await self.db.delete(note)
        await self.db.flush()

    @repo_handler
    async def add_initiative_agreement_note(
        self,
        initiative_agreement_id: int,
        note_text: str,
        note_number: Optional[Decimal] = None,
        username: Optional[str] = None,
        pending_change_order_id: Optional[int] = None,
        taken_numbers: Optional[set] = None,
        designated_action_ids: Sequence[int] = (),
    ) -> InitiativeAgreementNote:
        """Create a note, serializing number allocation per agreement.

        A note a change order adds carries its pending_change_order_id, and
        taken_numbers holds the numbers that change order's notes use, which
        are not all in the live rows yet (#5555)."""
        await self._lock_agreement(initiative_agreement_id)

        if note_number is None:
            note_number = await self.next_note_number(initiative_agreement_id)
            if taken_numbers:
                note_number = max(note_number, max(taken_numbers) + Decimal(1))
        await self._ensure_note_number_free(initiative_agreement_id, note_number)
        if taken_numbers and Decimal(note_number) in taken_numbers:
            raise ValueError(
                f"Note number {note_number} is already in use for this "
                "initiative agreement."
            )

        action_ids = tuple(dict.fromkeys(designated_action_ids or ()))
        actions = []
        if action_ids:
            actions = list(
                (
                    await self.db.scalars(
                        select(DesignatedAction).where(
                            DesignatedAction.initiative_agreement_id
                            == initiative_agreement_id,
                            DesignatedAction.designated_action_id.in_(action_ids),
                        )
                    )
                ).all()
            )
            if len(actions) != len(action_ids):
                raise ValueError(
                    "Every designated action must belong to this initiative agreement."
                )
            if len({action.group_uuid for action in actions}) != len(actions):
                raise ValueError(
                    "Only one version of each designated action may be linked."
                )

        note = InitiativeAgreementNote(
            initiative_agreement_id=initiative_agreement_id,
            note_number=note_number,
            note_text=note_text,
            pending_change_order_id=pending_change_order_id,
            create_user=username,
            update_user=username,
        )
        self.db.add(note)
        await self.db.flush()

        self.db.add_all(
            InitiativeAgreementNoteDesignatedAction(
                initiative_agreement_note_id=note.initiative_agreement_note_id,
                initiative_agreement_id=initiative_agreement_id,
                designated_action_id=action.designated_action_id,
                designated_action_group_uuid=action.group_uuid,
            )
            for action in actions
        )
        await self.db.flush()
        return note

    @repo_handler
    async def get_active_ia_analysts(self) -> List[UserProfile]:
        """Active IDIR users holding the IA Analyst role, for assignment."""
        result = await self.db.execute(
            select(UserProfile)
            .join(UserRole, UserProfile.user_profile_id == UserRole.user_profile_id)
            .join(Role, UserRole.role_id == Role.role_id)
            .where(
                and_(
                    UserProfile.is_active == True,
                    UserProfile.organization_id.is_(None),
                    Role.name == RoleEnum.IA_ANALYST,
                )
            )
            .order_by(UserProfile.first_name, UserProfile.last_name)
        )
        return list(result.scalars().all())

    @repo_handler
    async def is_ia_manager(self, user_profile_id: Optional[int]) -> bool:
        """Whether the user holds the IA Manager role."""
        return bool(
            await self.db.scalar(
                select(
                    exists()
                    .where(UserRole.user_profile_id == user_profile_id)
                    .where(UserRole.role_id == Role.role_id)
                    .where(Role.name == RoleEnum.IA_MANAGER)
                )
            )
        )

    @repo_handler
    async def next_action_number(self, initiative_agreement_id: int) -> int:
        """Next display number for an agreement's actions.

        Counts every version row, so a number belonging to a superseded
        change-order row is never handed out twice.
        """
        highest = (
            await self.db.execute(
                select(func.max(DesignatedAction.action_number)).where(
                    DesignatedAction.initiative_agreement_id == initiative_agreement_id
                )
            )
        ).scalar()
        return (highest or 0) + 1

    @repo_handler
    async def add_designated_action(self, action: DesignatedAction) -> DesignatedAction:
        self.db.add(action)
        await self.db.flush()
        await self.db.refresh(action)
        return action

    @repo_handler
    async def get_designated_action_status_by_name(
        self, status: str
    ) -> Optional[DesignatedActionStatus]:
        result = await self.db.execute(
            select(DesignatedActionStatus).where(
                DesignatedActionStatus.status == status
            )
        )
        return result.scalars().first()

    @repo_handler
    async def get_designated_action_history(
        self, designated_action_id: int
    ) -> List[DesignatedActionHistory]:
        """The action's audit trail, newest first."""
        result = await self.db.execute(
            select(DesignatedActionHistory)
            .options(selectinload(DesignatedActionHistory.status))
            .where(DesignatedActionHistory.designated_action_id == designated_action_id)
            .order_by(desc(DesignatedActionHistory.designated_action_history_id))
        )
        return list(result.scalars().all())

    @repo_handler
    async def get_history_users(self, user_profile_ids) -> Dict[int, dict]:
        """Names and usernames for a set of history participants."""
        ids = [i for i in set(user_profile_ids) if i is not None]
        if not ids:
            return {}
        result = await self.db.execute(
            select(
                UserProfile.user_profile_id,
                UserProfile.first_name,
                UserProfile.last_name,
                UserProfile.keycloak_username,
            ).where(UserProfile.user_profile_id.in_(ids))
        )
        users = {}
        for user_profile_id, first_name, last_name, username in result.all():
            full = " ".join(p for p in (first_name, last_name) if p).strip()
            users[user_profile_id] = {"name": full or None, "username": username}
        return users

    @repo_handler
    async def add_designated_action_history(
        self, history: DesignatedActionHistory
    ) -> DesignatedActionHistory:
        snapshot = dict(history.snapshot or {})
        ids = [
            history.user_profile_id,
            snapshot.get("from_analyst_id"),
            snapshot.get("to_analyst_id"),
        ]
        users = await self.get_history_users(ids)
        for key, user_id in zip(
            ("actor_username", "from_analyst_username", "to_analyst_username"), ids
        ):
            username = users.get(user_id, {}).get("username")
            if username:
                snapshot[key] = username
        history.snapshot = snapshot or None
        self.db.add(history)
        await self.db.flush()
        return history

    @repo_handler
    async def get_lifecycle_statuses(self) -> List[InitiativeAgreementLifecycleStatus]:
        """Lifecycle statuses for the agreement grid's status filter."""
        result = await self.db.execute(
            select(InitiativeAgreementLifecycleStatus).order_by(
                asc(InitiativeAgreementLifecycleStatus.display_order)
            )
        )
        return result.scalars().all()

    @repo_handler
    async def get_agreement_by_ia_code(
        self, ia_code: str
    ) -> Optional[InitiativeAgreement]:
        """An agreement by its business code, for the uniqueness check."""
        result = await self.db.execute(
            select(InitiativeAgreement).where(
                func.lower(InitiativeAgreement.ia_code) == ia_code.lower()
            )
        )
        return result.scalars().first()

    @repo_handler
    async def add_agreement(
        self, agreement: InitiativeAgreement
    ) -> InitiativeAgreement:
        self.db.add(agreement)
        await self.db.flush()
        await self.db.refresh(agreement)
        return agreement

    @repo_handler
    async def add_lifecycle_history(
        self, history: InitiativeAgreementLifecycleHistory
    ) -> InitiativeAgreementLifecycleHistory:
        self.db.add(history)
        await self.db.flush()
        return history

    @repo_handler
    async def get_lifecycle_history(self, initiative_agreement_id: int):
        """The agreement's status changes, newest first (#5759). Each row's
        from status is the one the row before it entered."""
        history = InitiativeAgreementLifecycleHistory
        result = await self.db.execute(
            select(
                history.initiative_agreement_lifecycle_history_id,
                func.lag(InitiativeAgreementLifecycleStatus.status)
                .over(order_by=history.initiative_agreement_lifecycle_history_id)
                .label("from_status"),
                InitiativeAgreementLifecycleStatus.status.label("to_status"),
                history.display_name,
                history.create_date,
                InitiativeAgreementChangeOrder.change_order_number,
                history.reason,
            )
            .join(history.lifecycle_status)
            .outerjoin(history.change_order)
            .where(history.initiative_agreement_id == initiative_agreement_id)
            .order_by(history.initiative_agreement_lifecycle_history_id.desc())
        )
        return result.mappings().all()

    @repo_handler
    async def get_lifecycle_status_by_name(
        self, status: str
    ) -> Optional[InitiativeAgreementLifecycleStatus]:
        result = await self.db.execute(
            select(InitiativeAgreementLifecycleStatus).where(
                InitiativeAgreementLifecycleStatus.status == status
            )
        )
        return result.scalars().first()

    @repo_handler
    async def get_portal_evidence_submissions(
        self, designated_action_id: int, *, for_update=False
    ):
        from lcfs.db.models.initiative_agreement.DaEocSubmission import DaEocSubmission

        query = (
            select(DaEocSubmission)
            .options(
                selectinload(DaEocSubmission.documents),
                selectinload(DaEocSubmission.history),
            )
            .where(DaEocSubmission.designated_action_id == designated_action_id)
            .order_by(DaEocSubmission.da_eoc_submission_id.desc())
            .execution_options(populate_existing=True)
        )
        if for_update:
            query = query.with_for_update(of=DaEocSubmission)
        return list((await self.db.execute(query)).scalars().all())

    @repo_handler
    async def get_submission_review_states(
        self, designated_action_ids: Sequence[int]
    ) -> Dict[int, dict]:
        """Each action's latest non-Draft DA/EOC submission (#5755, #5757):
        its id, status, current sub-status and whether the analyst
        recommended it, keyed by action id. Actions with nothing submitted
        are absent. A sub-status is reported only while the submission is
        Submitted, and the recommendation only while one awaits a decision
        (#5017)."""
        from lcfs.db.models.initiative_agreement.DaEocSubmission import (
            EVENT_REVIEW_STATUS_CHANGE,
            EVENT_SUB_STATUS_CHANGE,
            DaEocSubmission,
            DaEocSubmissionHistory,
        )
        from lcfs.web.api.initiative_agreement.workflow import (
            SUBMISSION_STATUS_DRAFT,
            SUBMISSION_STATUS_RECOMMENDED_BY_ANALYST,
            SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER,
            SUBMISSION_STATUSES_WITH_SUB_STATUS,
        )

        ids = sorted({i for i in designated_action_ids if i is not None})
        if not ids:
            return {}
        latest = (
            await self.db.execute(
                select(
                    DaEocSubmission.designated_action_id,
                    DaEocSubmission.da_eoc_submission_id,
                    DaEocSubmission.status,
                )
                .where(
                    DaEocSubmission.designated_action_id.in_(ids),
                    DaEocSubmission.status != SUBMISSION_STATUS_DRAFT,
                )
                .distinct(DaEocSubmission.designated_action_id)
                .order_by(
                    DaEocSubmission.designated_action_id,
                    DaEocSubmission.da_eoc_submission_id.desc(),
                )
            )
        ).all()
        states = {
            action_id: {
                "submission_id": submission_id,
                "status": status,
                "sub_status": None,
                "recommended": None,
            }
            for action_id, submission_id, status in latest
        }
        open_ids = [
            state["submission_id"]
            for state in states.values()
            if state["status"] in SUBMISSION_STATUSES_WITH_SUB_STATUS
        ]
        if open_ids:
            # The latest sub-status event wins, a NULL clear included (see
            # current_sub_status_query).
            sub_statuses = dict(
                (
                    await self.db.execute(
                        select(
                            DaEocSubmissionHistory.da_eoc_submission_id,
                            DaEocSubmissionHistory.sub_status,
                        )
                        .where(
                            DaEocSubmissionHistory.da_eoc_submission_id.in_(open_ids),
                            DaEocSubmissionHistory.event == EVENT_SUB_STATUS_CHANGE,
                        )
                        .distinct(DaEocSubmissionHistory.da_eoc_submission_id)
                        .order_by(
                            DaEocSubmissionHistory.da_eoc_submission_id,
                            DaEocSubmissionHistory.da_eoc_submission_history_id.desc(),
                        )
                    )
                ).all()
            )
            for state in states.values():
                state["sub_status"] = sub_statuses.get(state["submission_id"])
        recommended_ids = [
            state["submission_id"]
            for state in states.values()
            if state["status"]
            in (
                SUBMISSION_STATUS_RECOMMENDED_BY_ANALYST,
                SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER,
            )
        ]
        if recommended_ids:
            # The latest step that took a position wins, as in the approval
            # guard (_latest_recommendation).
            recommendation = DaEocSubmissionHistory.snapshot["recommendation"]
            recommendations = dict(
                (
                    await self.db.execute(
                        select(
                            DaEocSubmissionHistory.da_eoc_submission_id,
                            recommendation.as_boolean(),
                        )
                        .where(
                            DaEocSubmissionHistory.da_eoc_submission_id.in_(
                                recommended_ids
                            ),
                            DaEocSubmissionHistory.event == EVENT_REVIEW_STATUS_CHANGE,
                            recommendation.as_boolean().isnot(None),
                        )
                        .distinct(DaEocSubmissionHistory.da_eoc_submission_id)
                        .order_by(
                            DaEocSubmissionHistory.da_eoc_submission_id,
                            DaEocSubmissionHistory.da_eoc_submission_history_id.desc(),
                        )
                    )
                ).all()
            )
            for state in states.values():
                state["recommended"] = recommendations.get(state["submission_id"])
        return states

    @repo_handler
    async def get_eoc_document_snapshot(self, designated_action_id: int):
        from lcfs.db.models.document import DocumentFolder, DocumentFolderItem

        folders = (
            (
                await self.db.execute(
                    select(DocumentFolder).where(
                        DocumentFolder.parent_type == "designatedAction",
                        DocumentFolder.parent_id == designated_action_id,
                    )
                )
            )
            .scalars()
            .all()
        )
        by_id = {folder.folder_id: folder for folder in folders}
        rows = (
            await self.db.execute(
                select(Document, DocumentFolderItem.folder_id)
                .join(
                    designated_action_document_association,
                    designated_action_document_association.c.document_id
                    == Document.document_id,
                )
                .outerjoin(
                    DocumentFolderItem,
                    DocumentFolderItem.document_id == Document.document_id,
                )
                .where(
                    designated_action_document_association.c.designated_action_id
                    == designated_action_id,
                    Document.deleted_date.is_(None),
                )
            )
        ).all()
        snapshot = []
        for document, folder_id in rows:
            path = []
            seen = set()
            while folder_id in by_id and folder_id not in seen:
                seen.add(folder_id)
                folder = by_id[folder_id]
                path.insert(0, folder.name)
                folder_id = folder.parent_folder_id
            snapshot.append(
                {
                    "document_id": document.document_id,
                    "file_name": document.display_name or document.file_name,
                    "original_file_name": document.file_name,
                    "display_name": document.display_name,
                    "file_size": document.file_size,
                    "mime_type": document.mime_type,
                    "folder_path": path,
                }
            )
        return snapshot

    @repo_handler
    async def get_submission_document(
        self, designated_action_id, submission_id, document_id
    ):
        from lcfs.db.models.initiative_agreement.DaEocSubmission import (
            DaEocSubmission,
            da_eoc_submission_document_association,
        )

        result = await self.db.execute(
            select(Document)
            .join(
                da_eoc_submission_document_association,
                da_eoc_submission_document_association.c.document_id
                == Document.document_id,
            )
            .join(
                DaEocSubmission,
                DaEocSubmission.da_eoc_submission_id
                == da_eoc_submission_document_association.c.da_eoc_submission_id,
            )
            .where(
                DaEocSubmission.designated_action_id == designated_action_id,
                DaEocSubmission.da_eoc_submission_id == submission_id,
                Document.document_id == document_id,
            )
        )
        return result.scalars().first()
