"""Designated action workflow transitions (#4898).

The whole workflow is one declarative table: who may take each action,
which statuses it may be taken from, where it lands, and what it records.
Keeping it here rather than scattered through the service means the rules
can be read — and reviewed — in one place, and the tests assert against
the same table the API enforces.

Final director approval also issues the recommended credits through the
existing initiative agreement credit transaction flow.
"""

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

# Designated actions can be added while an agreement is being drafted or is
# underway. A completed or terminated agreement takes no new ones.
LIFECYCLE_STATUSES_OPEN_TO_NEW_ACTIONS = (
    LIFECYCLE_STATUS_DRAFT,
    LIFECYCLE_STATUS_UNDERWAY,
)

PACKAGE_AUTHOR_ROLES = (RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER)
DRAFT_ONLY_PACKAGE_AUTHOR_ROLES = (RoleEnum.DIRECTOR,)

ORG_TYPE_INITIATIVE_AGREEMENT_HOLDER = "initiative_agreement_holder"


def may_author_package(user, agreement) -> bool:
    """Whether this user may edit the agreement's package in its current
    lifecycle status. The agreement's lifecycle_status must be loaded."""
    if any(user_has_roles(user, [role]) for role in PACKAGE_AUTHOR_ROLES):
        return True
    lifecycle = (
        agreement.lifecycle_status.status if agreement.lifecycle_status else None
    )
    return lifecycle == LIFECYCLE_STATUS_DRAFT and any(
        user_has_roles(user, [role]) for role in DRAFT_ONLY_PACKAGE_AUTHOR_ROLES
    )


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


def is_hidden_from(agreement, user) -> bool:
    """Whether this agreement's lifecycle status keeps it from this user.
    The agreement's lifecycle_status must already be loaded."""
    lifecycle = (
        agreement.lifecycle_status.status if agreement.lifecycle_status else None
    )
    return lifecycle in hidden_lifecycle_statuses(user)


# Status names as seeded in designated_action_status. "Approved" is the
# terminal reviewed state — the ticket calls it "Completed"; there is one
# status and these are two names for it.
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
STATUS_CANCELLED = "Cancelled"

# Where an action can sit while an analyst is still working it.
IN_REVIEW_STATUSES = (
    STATUS_NOT_STARTED,
    STATUS_SUBMISSION_RECEIVED,
    STATUS_UNDERWAY,
    STATUS_INFORMATION_REQUESTED,
    STATUS_RETURNED,
)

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
