"""Designated action workflow transitions (#4898).

The whole workflow is one declarative table: who may take each action,
which statuses it may be taken from, where it lands, and what it records.
Keeping it here rather than scattered through the service means the rules
can be read — and reviewed — in one place, and the tests assert against
the same table the API enforces.

Final director approval also issues the recommended credits through the
existing initiative agreement credit transaction flow.
"""

from fastapi import HTTPException

from lcfs.db.models.initiative_agreement.DesignatedActionHistory import (
    EVENT_CREDITS_RECOMMENDED,
    EVENT_EVIDENCE_REVIEWED,
    EVENT_INFORMATION_REQUESTED,
    EVENT_STATUS_CHANGE,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.role.schema import user_has_roles

# Agreement lifecycle, distinct from the designated action statuses below.
LIFECYCLE_STATUS_DRAFT = "Draft"
LIFECYCLE_STATUS_UNDERWAY = "Underway"
# An underway agreement whose changes are being prepared (#5555). The
# organization keeps seeing the accepted package until the Director accepts.
LIFECYCLE_STATUS_CHANGE_ORDER_DRAFT = "Change order draft"
# The two ways a package ends (#5758). Both are final. The package's status is
# spelled Canceled, as epic #5498 has it; the designated action's is Cancelled.
LIFECYCLE_STATUS_COMPLETED = "Completed"
LIFECYCLE_STATUS_CANCELED = "Canceled"

# Where a new agreement starts, by who starts it; the first rule the creator
# matches wins. Government prepares an agreement as a Draft, and a Director
# sets it Underway once the package is complete (#5553). Nobody else starts
# one.
INITIAL_LIFECYCLE_STATUS_RULES = ((RoleEnum.GOVERNMENT, LIFECYCLE_STATUS_DRAFT),)

# A draft is government's internal preparation, so the organization does not
# see it until it is Underway: not in the grids, the counts, the status
# filter or anything that belongs to the package (#5553). This reverses
# #5186, where a draft was a proponent's application hidden from IDIR.
LIFECYCLE_STATUSES_HIDDEN_FROM_ORGANIZATIONS = (LIFECYCLE_STATUS_DRAFT,)

# Setting an agreement Underway releases the whole package (the agreement,
# its notes, designated actions and evidence requirements) to the
# organization. The package has one lifecycle, the agreement's, so the
# children move with it in the same update (#5553).
SET_UNDERWAY_ROLES = (RoleEnum.DIRECTOR,)
LIFECYCLE_STATUSES_SETTABLE_UNDERWAY = (LIFECYCLE_STATUS_DRAFT,)

# Completing or canceling a package closes it (#5758). A change order draft is
# not Underway, so an open change order has to be accepted or discarded first.
# Pending PO confirmation: that this is the Director's step, that it is taken
# only from Underway, and that a closed package cannot be reopened.
CLOSE_PACKAGE_ROLES = (RoleEnum.DIRECTOR,)
LIFECYCLE_STATUSES_CLOSABLE = (LIFECYCLE_STATUS_UNDERWAY,)
LIFECYCLE_STATUSES_CLOSED = (LIFECYCLE_STATUS_COMPLETED, LIFECYCLE_STATUS_CANCELED)
PACKAGE_ACTION_COMPLETE = "complete"
PACKAGE_ACTION_CANCEL = "cancel"

# The IA package (#5554) is the agreement's information, its notes, its
# designated actions, their evidence of completion list, and the files on the
# agreement and its actions. It can be edited only in these lifecycle
# statuses. Underway is the package the organization has been given, so from
# then on it is read-only and changes only through a change order. In a
# change order draft (#5555) edits are open again, but each one is kept as a
# new version that the organization sees only once the Director accepts.
# The tuple lists what is open, so Underway, Completed, Canceled and any
# status added later stay read-only unless someone opens them here.
LIFECYCLE_STATUSES_EDITABLE = (
    LIFECYCLE_STATUS_DRAFT,
    LIFECYCLE_STATUS_CHANGE_ORDER_DRAFT,
)

# Not every write to an agreement edits its package. These stay open while it
# is Underway, because Underway is when they happen:
# - the analyst review: the TRANSITIONS below, the EOC assessment, the
#   recommended amount and analyst assignment;
# - comments on the agreement and its actions, until it is closed
#   (ensure_package_open_to_comments);
# - the BCeID evidence of completion submission, which Underway opens. The
#   files a proponent or signer puts on their designated action are that
#   submission's evidence, not package attachments, so the submission's own
#   rules govern them (is_eoc_evidence_write).
EOC_SUBMISSION_ROLES = (RoleEnum.IA_PROPONENT, RoleEnum.IA_SIGNER)

# --- Change orders (#5555) --------------------------------------------------
# Staff who prepare an agreement can start a change order on an underway
# one and edit it. Only the Director accepts it. A manager or the Director
# can discard it.
LIFECYCLE_STATUSES_OPEN_TO_CHANGE_ORDERS = (LIFECYCLE_STATUS_UNDERWAY,)
CHANGE_ORDER_START_ROLES = (
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
    RoleEnum.DIRECTOR,
)
CHANGE_ORDER_ACCEPT_ROLES = (RoleEnum.DIRECTOR,)
CHANGE_ORDER_DISCARD_ROLES = (RoleEnum.IA_MANAGER, RoleEnum.DIRECTOR)

CHANGE_ORDER_ACTION_START = "start"
CHANGE_ORDER_ACTION_ACCEPT = "accept"
CHANGE_ORDER_ACTION_DISCARD = "discard"

# Who edits a package's content: analysts and managers, and the Director as
# well while government prepares it as a Draft (#5552) and inside a change
# order (#5555). Any other status uses PACKAGE_EDITOR_ROLES, so the Director
# cannot edit an Underway package even where a test opens it to edits.
PACKAGE_EDITOR_ROLES = (RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER)
DRAFT_EDITOR_ROLES = (
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
    RoleEnum.DIRECTOR,
)
CHANGE_ORDER_EDITOR_ROLES = (
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
    RoleEnum.DIRECTOR,
)
PACKAGE_EDITOR_ROLES_BY_LIFECYCLE = {
    LIFECYCLE_STATUS_DRAFT: DRAFT_EDITOR_ROLES,
    LIFECYCLE_STATUS_CHANGE_ORDER_DRAFT: CHANGE_ORDER_EDITOR_ROLES,
}

# An agreement can only be made with an organization of this type (#5552).
ORG_TYPE_INITIATIVE_AGREEMENT_HOLDER = "initiative_agreement_holder"

# What an organization sees in place of a status it is not shown. While a
# change order is drafted, the organization still has the accepted package,
# and sees it as Underway.
LIFECYCLE_STATUSES_SHOWN_TO_ORGANIZATIONS_AS = {
    LIFECYCLE_STATUS_CHANGE_ORDER_DRAFT: LIFECYCLE_STATUS_UNDERWAY,
}

# Statuses in which the package is in effect, for counts such as the
# dashboards' "underway".
LIFECYCLE_STATUSES_IN_EFFECT = (
    LIFECYCLE_STATUS_UNDERWAY,
    LIFECYCLE_STATUS_CHANGE_ORDER_DRAFT,
)


def has_any_role(user, roles) -> bool:
    return user is not None and any(user_has_roles(user, [role]) for role in roles)


def is_government(user) -> bool:
    return user is not None and user_has_roles(user, [RoleEnum.GOVERNMENT])


def lifecycle_status_aliases(user) -> dict:
    """Statuses this user sees under another name: an organization sees a
    change order draft as Underway. Government sees every status as is."""
    if is_government(user):
        return {}
    return dict(LIFECYCLE_STATUSES_SHOWN_TO_ORGANIZATIONS_AS)


def may_edit_package(user, lifecycle_status) -> bool:
    """Whether this user may change a package's content in this lifecycle
    status. The Director edits only a Draft (#5552) or inside a change
    order (#5555)."""
    roles = PACKAGE_EDITOR_ROLES_BY_LIFECYCLE.get(
        lifecycle_status, PACKAGE_EDITOR_ROLES
    )
    return has_any_role(user, roles)


def change_order_actions(lifecycle_status, user) -> list:
    """The change-order actions this user can take on an agreement in this
    lifecycle status."""
    if not is_government(user):
        return []
    if lifecycle_status in LIFECYCLE_STATUSES_OPEN_TO_CHANGE_ORDERS:
        return (
            [CHANGE_ORDER_ACTION_START]
            if has_any_role(user, CHANGE_ORDER_START_ROLES)
            else []
        )
    if lifecycle_status == LIFECYCLE_STATUS_CHANGE_ORDER_DRAFT:
        actions = []
        if has_any_role(user, CHANGE_ORDER_ACCEPT_ROLES):
            actions.append(CHANGE_ORDER_ACTION_ACCEPT)
        if has_any_role(user, CHANGE_ORDER_DISCARD_ROLES):
            actions.append(CHANGE_ORDER_ACTION_DISCARD)
        return actions
    return []


def package_actions(lifecycle_status, user) -> list:
    """How this user can close a package in this lifecycle status (#5758).
    Complete is offered even while a submission is undecided: the API says
    which designated actions are holding it up."""
    if lifecycle_status in LIFECYCLE_STATUSES_CLOSABLE and has_any_role(
        user, CLOSE_PACKAGE_ROLES
    ):
        return [PACKAGE_ACTION_COMPLETE, PACKAGE_ACTION_CANCEL]
    return []


def initial_lifecycle_status(user):
    """The lifecycle status an agreement this user creates starts in, or
    None when no rule covers them."""
    for role, lifecycle_status in INITIAL_LIFECYCLE_STATUS_RULES:
        if user_has_roles(user, [role]):
            return lifecycle_status
    return None


def hidden_lifecycle_statuses(user):
    """Lifecycle statuses kept out of this user's sight. Anyone who is not
    government, including an unknown caller, does not see drafts."""
    if user is not None and user_has_roles(user, [RoleEnum.GOVERNMENT]):
        return ()
    return LIFECYCLE_STATUSES_HIDDEN_FROM_ORGANIZATIONS


def _lifecycle(agreement):
    return agreement.lifecycle_status.status if agreement.lifecycle_status else None


def is_hidden_from(agreement, user) -> bool:
    """Whether this agreement's lifecycle status keeps it from this user.
    The agreement's lifecycle_status must already be loaded."""
    return _lifecycle(agreement) in hidden_lifecycle_statuses(user)


def is_package_editable(agreement, user=None) -> bool:
    """Whether this agreement's package can be edited (#5554), and with a
    user, whether that user may edit it: the Director edits only a Draft
    (#5552) or inside a change order (#5555). The agreement's
    lifecycle_status must already be loaded."""
    lifecycle = _lifecycle(agreement)
    if lifecycle not in LIFECYCLE_STATUSES_EDITABLE:
        return False
    return user is None or may_edit_package(user, lifecycle)


def ensure_package_editable(agreement, user=None) -> None:
    """Refuse an edit to a package that is not open to one, or, with a user,
    one that user may not edit.

    Every write path that changes the package calls this, so the lock holds
    for an API call as well as the page. A caller who may not edit the
    package in its current state (the Director outside a Draft or a change
    order) is 403. A closed package is 409, not 403: the request is
    understood and allowed for this caller, but the agreement's state
    refuses it, and view_handler would replace a 403's message.
    """
    lifecycle = _lifecycle(agreement)
    if user is not None and not may_edit_package(user, lifecycle):
        raise HTTPException(
            status_code=403,
            detail="You are not permitted to edit this initiative agreement.",
        )
    if lifecycle not in LIFECYCLE_STATUSES_EDITABLE:
        raise HTTPException(
            status_code=409,
            detail=(
                f"This initiative agreement is {lifecycle or 'not set'}, "
                "so its package can't be edited directly."
            ),
        )


# DA/EOC activity runs only while the package is in effect (#5753): review
# transitions, assessments, recommended credits, analyst assignment, and the
# BCeID evidence of completion save and submit. A Draft package has not been
# released to the proponent, and a Completed or Canceled one is closed and
# read-only for every role. A change order draft keeps the package Underway
# for the organization, so the review carries on beside it.
LIFECYCLE_STATUSES_OPEN_TO_DA_ACTIVITY = LIFECYCLE_STATUSES_IN_EFFECT


def is_open_to_da_activity(agreement) -> bool:
    """Whether DA/EOC activity may happen on this agreement's package. The
    agreement's lifecycle_status must already be loaded."""
    return (
        agreement is not None
        and _lifecycle(agreement) in LIFECYCLE_STATUSES_OPEN_TO_DA_ACTIVITY
    )


def ensure_open_to_da_activity(agreement) -> None:
    """Refuse DA/EOC activity on a package that is not Underway. 409, like
    ensure_package_editable: the caller may take the action, but the
    agreement's state refuses it."""
    if not is_open_to_da_activity(agreement):
        lifecycle = _lifecycle(agreement) if agreement is not None else None
        raise HTTPException(
            status_code=409,
            detail=(
                f"This initiative agreement is {lifecycle or 'not set'}. "
                "Designated actions and evidence of completion can be worked "
                "on only while it is Underway."
            ),
        )


def is_package_closed(agreement) -> bool:
    """Whether this agreement is Completed or Canceled. Its lifecycle_status
    must already be loaded."""
    return _lifecycle(agreement) in LIFECYCLE_STATUSES_CLOSED


def ensure_package_open_to_comments(agreement) -> None:
    """Refuse a new or changed comment on a closed package (#5758). Comments
    are open while a package is prepared and while it is Underway, so only
    Completed and Canceled close them."""
    if is_package_closed(agreement):
        raise HTTPException(
            status_code=409,
            detail=(
                f"This initiative agreement is {_lifecycle(agreement)}, so its comments "
                "are read-only."
            ),
        )


def is_eoc_evidence_write(
    parent_type: str, user, *, new_file: bool = False, file_owner=None
) -> bool:
    """Whether a file write belongs to the BCeID evidence of completion
    submission rather than the package (see EOC_SUBMISSION_ROLES): a
    proponent or signer uploading to a designated action, or changing a
    file they uploaded there. Folders, and the files government put on the
    action, stay part of the package."""
    if parent_type != "designatedAction":
        return False
    if user_has_roles(user, [RoleEnum.GOVERNMENT]) or not any(
        user_has_roles(user, [role]) for role in EOC_SUBMISSION_ROLES
    ):
        return False
    username = getattr(user, "keycloak_username", None)
    return new_file or (file_owner is not None and file_owner == username)


def ensure_package_document_writable(
    agreement, parent_type: str, user, *, new_file: bool = False, file_owner=None
) -> None:
    """Refuse a file or folder write on a package that is not open to edits,
    unless it is BCeID evidence (see is_eoc_evidence_write)."""
    if is_eoc_evidence_write(
        parent_type, user, new_file=new_file, file_owner=file_owner
    ):
        return
    ensure_package_editable(agreement)


# Status names as seeded in designated_action_status. A designated action's
# status follows its package (#5758): Underway, then Completed or Cancelled.
# "Approved" is the older review workflow's outcome, not Completed.
STATUS_NOT_STARTED = "Not started"
STATUS_SUBMISSION_RECEIVED = "Submission received"
STATUS_UNDERWAY = "Underway"
STATUS_INFORMATION_REQUESTED = "Information requested"
STATUS_RECOMMENDED_TO_MANAGER = "Recommended to manager"
STATUS_NOT_RECOMMENDED = "Not recommended"
STATUS_RECOMMENDED_TO_DIRECTOR = "Recommended to director"
STATUS_APPROVED = "Approved"
STATUS_RETURNED = "Returned"
STATUS_REJECTED = "Rejected"
STATUS_COMPLETED = "Completed"
STATUS_CANCELLED = "Cancelled"

# The status a package's designated actions take when it enters each lifecycle
# status, in the same transaction (#5758). Notes and evidence requirements have
# no status of their own; they read the agreement's.
DA_STATUS_BY_LIFECYCLE = {
    LIFECYCLE_STATUS_UNDERWAY: STATUS_UNDERWAY,
    LIFECYCLE_STATUS_COMPLETED: STATUS_COMPLETED,
    LIFECYCLE_STATUS_CANCELED: STATUS_CANCELLED,
}

# Where an action can sit while an analyst is still working it.
IN_REVIEW_STATUSES = (
    STATUS_NOT_STARTED,
    STATUS_SUBMISSION_RECEIVED,
    STATUS_UNDERWAY,
    STATUS_INFORMATION_REQUESTED,
    STATUS_RETURNED,
)

# What an organization (BCeID) sees of the DA/EOC review (#5754, #5503).
# Internal review steps read as Submitted: the designated action's review
# statuses, the submission statuses Recommended by analyst and Recommended by
# manager, and every sub-status. Only these pass through unchanged. Every
# API response that carries a DA or submission status to an organization
# goes through organization_da_status or organization_submission_status.
ORGANIZATION_SUBMITTED = "Submitted"
DA_STATUSES_SHOWN_TO_ORGANIZATIONS = (
    STATUS_NOT_STARTED,
    # The package's own status, which the organization already sees (#5758).
    STATUS_UNDERWAY,
    STATUS_COMPLETED,
    STATUS_INFORMATION_REQUESTED,
    STATUS_APPROVED,
    STATUS_REJECTED,
    STATUS_CANCELLED,
)
SUBMISSION_STATUSES_SHOWN_TO_ORGANIZATIONS = (
    "Draft",
    ORGANIZATION_SUBMITTED,
    "Approved",
    "Rejected",
)


def organization_submission_status(status):
    """A DA/EOC submission status as an organization sees it."""
    if status is None or status in SUBMISSION_STATUSES_SHOWN_TO_ORGANIZATIONS:
        return status
    return ORGANIZATION_SUBMITTED


def organization_da_status(status, *, submitted: bool = True):
    """A designated action's status as an organization sees it.

    Every internal review step reads as Submitted once evidence has been
    submitted, and as Not started before. Information requested passes
    through: it is the organization's cue to respond (#5545).
    """
    if status in DA_STATUSES_SHOWN_TO_ORGANIZATIONS:
        return status
    return ORGANIZATION_SUBMITTED if submitted else STATUS_NOT_STARTED


ACTION_ACCEPT_EVIDENCE = "accept_evidence"
ACTION_REQUEST_INFORMATION = "request_information"
ACTION_RECOMMEND_TO_MANAGER = "recommend_to_manager"
ACTION_NOT_RECOMMEND = "not_recommend"
ACTION_RETURN = "return"
ACTION_RECOMMEND_TO_DIRECTOR = "recommend_to_director"
ACTION_APPROVE = "approve"
ACTION_REJECT = "reject"


class Transition:
    """One workflow action.

    ``to_status`` of None means the action records a decision without
    moving the designated action — accepting the evidence is a review
    milestone, not a change of hands.
    """

    def __init__(
        self,
        *,
        roles,
        from_statuses,
        to_status,
        event,
        requires_comment=False,
        requires_credits=False,
        requires_all_evidence_satisfactory=False,
        captures_evidence=False,
        uses_missing_information=False,
    ):
        self.roles = roles
        self.from_statuses = from_statuses
        self.to_status = to_status
        self.event = event
        self.requires_comment = requires_comment
        self.requires_credits = requires_credits
        self.requires_all_evidence_satisfactory = requires_all_evidence_satisfactory
        self.captures_evidence = captures_evidence
        self.uses_missing_information = uses_missing_information


TRANSITIONS = {
    # The analyst concludes the evidence review. Every active requirement
    # must be satisfactory, which is what the wireframe's greyed-out
    # Accept button means.
    ACTION_ACCEPT_EVIDENCE: Transition(
        roles=(RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER),
        from_statuses=IN_REVIEW_STATUSES,
        to_status=STATUS_UNDERWAY,
        event=EVENT_EVIDENCE_REVIEWED,
        requires_all_evidence_satisfactory=True,
        captures_evidence=True,
    ),
    # Sends the action back to the proponent for more evidence. The
    # snapshot carries the full review, so this round's findings survive
    # the next one.
    ACTION_REQUEST_INFORMATION: Transition(
        roles=(RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER),
        from_statuses=IN_REVIEW_STATUSES,
        to_status=STATUS_INFORMATION_REQUESTED,
        event=EVENT_INFORMATION_REQUESTED,
        requires_comment=True,
        captures_evidence=True,
        uses_missing_information=True,
    ),
    ACTION_RECOMMEND_TO_MANAGER: Transition(
        roles=(RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER),
        from_statuses=IN_REVIEW_STATUSES,
        to_status=STATUS_RECOMMENDED_TO_MANAGER,
        event=EVENT_CREDITS_RECOMMENDED,
        requires_credits=True,
        requires_all_evidence_satisfactory=True,
        captures_evidence=True,
    ),
    # The analyst's negative recommendation (#5118). It goes to the
    # manager like a positive one, but carries no amount and does not
    # need the evidence to be satisfactory: evidence falling short is the
    # usual reason for it. The reason is required, and the review is kept.
    ACTION_NOT_RECOMMEND: Transition(
        roles=(RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER),
        from_statuses=IN_REVIEW_STATUSES,
        to_status=STATUS_NOT_RECOMMENDED,
        event=EVENT_STATUS_CHANGE,
        requires_comment=True,
        captures_evidence=True,
    ),
    ACTION_RETURN: Transition(
        roles=(RoleEnum.IA_MANAGER, RoleEnum.DIRECTOR),
        from_statuses=(
            STATUS_RECOMMENDED_TO_MANAGER,
            STATUS_NOT_RECOMMENDED,
            STATUS_RECOMMENDED_TO_DIRECTOR,
        ),
        to_status=STATUS_RETURNED,
        event=EVENT_STATUS_CHANGE,
        requires_comment=True,
    ),
    ACTION_RECOMMEND_TO_DIRECTOR: Transition(
        roles=(RoleEnum.IA_MANAGER,),
        from_statuses=(STATUS_RECOMMENDED_TO_MANAGER,),
        to_status=STATUS_RECOMMENDED_TO_DIRECTOR,
        event=EVENT_STATUS_CHANGE,
    ),
    ACTION_APPROVE: Transition(
        roles=(RoleEnum.DIRECTOR,),
        from_statuses=(STATUS_RECOMMENDED_TO_DIRECTOR,),
        to_status=STATUS_APPROVED,
        event=EVENT_STATUS_CHANGE,
        captures_evidence=True,
    ),
    ACTION_REJECT: Transition(
        roles=(RoleEnum.DIRECTOR,),
        from_statuses=(STATUS_RECOMMENDED_TO_DIRECTOR,),
        to_status=STATUS_REJECTED,
        event=EVENT_STATUS_CHANGE,
        requires_comment=True,
    ),
}

WORKFLOW_ACTIONS = tuple(TRANSITIONS)


# --- DA/EOC submission review (#5755, #5503) ---------------------------------
# Review runs on the submission's own status (da_eoc_submission.status), not
# the designated action's: a submission moves Submitted -> Recommended by
# analyst -> Recommended by manager -> Approved or Rejected, and the
# designated action's status does not change. The IA manager and the
# Director can each send a submission back one step. Like TRANSITIONS above,
# the whole table is here so the rules read in one place and the tests assert
# against the table the API enforces.
SUBMISSION_STATUS_DRAFT = "Draft"
SUBMISSION_STATUS_SUBMITTED = "Submitted"
SUBMISSION_STATUS_RECOMMENDED_BY_ANALYST = "Recommended by analyst"
SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER = "Recommended by manager"
SUBMISSION_STATUS_APPROVED = "Approved"
SUBMISSION_STATUS_REJECTED = "Rejected"

# Approved and Rejected are final: the submission is locked for every role.
SUBMISSION_FINAL_STATUSES = (SUBMISSION_STATUS_APPROVED, SUBMISSION_STATUS_REJECTED)


def is_canceled_undecided(da_status, submission_status) -> bool:
    """Whether the package was canceled before this submission was decided
    (#5758). Nobody can act on it any more, so the designated action shows
    its own status, Cancelled, instead of the submission's. Approved and
    Rejected stay. _shown_da_status applies the same rule in SQL."""
    return (
        da_status == STATUS_CANCELLED
        and submission_status is not None
        and submission_status not in SUBMISSION_FINAL_STATUSES
    )


# Sub-statuses (Assigned, Under Review, Information requested, Information
# updated) are internal workflow tracking that exists only while a
# submission is Submitted (#5757).
SUBMISSION_STATUSES_WITH_SUB_STATUS = (SUBMISSION_STATUS_SUBMITTED,)

SUBMISSION_ACTION_RECOMMEND = "recommend"
SUBMISSION_ACTION_NOT_RECOMMEND = "not_recommend"
SUBMISSION_ACTION_RECOMMEND_TO_DIRECTOR = "recommend_to_director"
SUBMISSION_ACTION_RETURN_TO_ANALYST = "return_to_analyst"
SUBMISSION_ACTION_RETURN_TO_MANAGER = "return_to_manager"
SUBMISSION_ACTION_APPROVE = "approve"
SUBMISSION_ACTION_REJECT = "reject"


class SubmissionTransition:
    """One review action on a DA/EOC submission.

    ``recommendation`` records the analyst's position for the steps after
    it: True for a recommendation with credits, False for "not
    recommended". Both land on Recommended by analyst (see the open PO
    question in #5755); the flag lives on the history row.
    """

    def __init__(
        self,
        *,
        roles,
        from_status,
        to_status,
        requires_comment=False,
        requires_credits=False,
        requires_all_evidence_satisfactory=False,
        recommendation=None,
        issues_credits=False,
    ):
        self.roles = roles
        self.from_status = from_status
        self.to_status = to_status
        self.requires_comment = requires_comment
        self.requires_credits = requires_credits
        self.requires_all_evidence_satisfactory = requires_all_evidence_satisfactory
        self.recommendation = recommendation
        self.issues_credits = issues_credits


SUBMISSION_TRANSITIONS = {
    # The analyst's recommendation, with the amount, once every EOC is
    # satisfactory.
    SUBMISSION_ACTION_RECOMMEND: SubmissionTransition(
        roles=(RoleEnum.IA_ANALYST,),
        from_status=SUBMISSION_STATUS_SUBMITTED,
        to_status=SUBMISSION_STATUS_RECOMMENDED_BY_ANALYST,
        requires_credits=True,
        requires_all_evidence_satisfactory=True,
        recommendation=True,
    ),
    # The analyst's negative recommendation (#5118): no amount, the
    # evidence need not be satisfactory, and the reason is required.
    SUBMISSION_ACTION_NOT_RECOMMEND: SubmissionTransition(
        roles=(RoleEnum.IA_ANALYST,),
        from_status=SUBMISSION_STATUS_SUBMITTED,
        to_status=SUBMISSION_STATUS_RECOMMENDED_BY_ANALYST,
        requires_comment=True,
        recommendation=False,
    ),
    SUBMISSION_ACTION_RECOMMEND_TO_DIRECTOR: SubmissionTransition(
        roles=(RoleEnum.IA_MANAGER,),
        from_status=SUBMISSION_STATUS_RECOMMENDED_BY_ANALYST,
        to_status=SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER,
    ),
    # Returns go back one step and stay internal: the organization keeps
    # seeing Submitted (#5754).
    SUBMISSION_ACTION_RETURN_TO_ANALYST: SubmissionTransition(
        roles=(RoleEnum.IA_MANAGER,),
        from_status=SUBMISSION_STATUS_RECOMMENDED_BY_ANALYST,
        to_status=SUBMISSION_STATUS_SUBMITTED,
        requires_comment=True,
    ),
    SUBMISSION_ACTION_RETURN_TO_MANAGER: SubmissionTransition(
        roles=(RoleEnum.DIRECTOR,),
        from_status=SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER,
        to_status=SUBMISSION_STATUS_RECOMMENDED_BY_ANALYST,
        requires_comment=True,
    ),
    # Approval issues the recommended credits in the same transaction.
    SUBMISSION_ACTION_APPROVE: SubmissionTransition(
        roles=(RoleEnum.DIRECTOR,),
        from_status=SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER,
        to_status=SUBMISSION_STATUS_APPROVED,
        issues_credits=True,
    ),
    SUBMISSION_ACTION_REJECT: SubmissionTransition(
        roles=(RoleEnum.DIRECTOR,),
        from_status=SUBMISSION_STATUS_RECOMMENDED_BY_MANAGER,
        to_status=SUBMISSION_STATUS_REJECTED,
        requires_comment=True,
    ),
}

SUBMISSION_ACTIONS = tuple(SUBMISSION_TRANSITIONS)

# The steps of the designated action workflow (TRANSITIONS) that the
# submission review replaces once evidence has been submitted. The evidence
# steps (accepting the evidence, and #5516's whole-submission revision
# request) stay until #5760 retires that workflow.
REPLACED_BY_SUBMISSION_REVIEW = (
    ACTION_RECOMMEND_TO_MANAGER,
    ACTION_NOT_RECOMMEND,
    ACTION_RETURN,
    ACTION_RECOMMEND_TO_DIRECTOR,
    ACTION_APPROVE,
    ACTION_REJECT,
)


def submission_actions_for(status, user) -> list:
    """The review actions this user may take on a submission in this
    status. Role and status both come from SUBMISSION_TRANSITIONS."""
    if user is None or not is_government(user):
        return []
    return [
        name
        for name, transition in SUBMISSION_TRANSITIONS.items()
        if transition.from_status == status and has_any_role(user, transition.roles)
    ]
