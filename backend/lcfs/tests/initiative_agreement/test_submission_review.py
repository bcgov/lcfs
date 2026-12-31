"""DA/EOC submission review statuses (#5755) and sub-statuses (#5757).

Live API tests against SUBMISSION_TRANSITIONS: every step by every role from
every status, the audit row each step writes, credits issued once on
approval, the designated action's status left alone, the Approved/Rejected
lock, what BCeID sees, the Assigned and Under Review writers, the
first-submit notification, and the in-flight review backfill.
"""

import pytest
from sqlalchemy import func, select, text

from lcfs.db.models.initiative_agreement.DaEocSubmission import (
    EVENT_REVIEW_STATUS_CHANGE,
    EVENT_SUB_STATUS_CHANGE,
    DaEocSubmission,
    DaEocSubmissionHistory,
)
from lcfs.db.models.initiative_agreement.DesignatedAction import DesignatedAction
from lcfs.db.models.initiative_agreement.DesignatedActionHistory import (
    EVENT_SUBMITTED,
    DesignatedActionHistory,
)
from lcfs.db.models.initiative_agreement.EvidenceRequirement import (
    REVIEW_OUTCOME_INFORMATION_REQUESTED,
    REVIEW_OUTCOME_SATISFACTORY,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    InitiativeAgreement,
)
from lcfs.db.models.transaction.Transaction import Transaction
from lcfs.db.models.user.Role import RoleEnum
from lcfs.scripts import da_eoc_review_status_backfill as backfill
from lcfs.tests.initiative_agreement.test_designated_actions_api import (
    IDIR_DIRECTOR,
    IDIR_IA_MANAGER,
    _seed_action,
    _seed_ia_analyst,
)
from lcfs.tests.initiative_agreement.test_eoc_information_request_api import (
    Scenario,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_api import (
    IDIR_IA_ANALYST,
    _action_status_id,
)
from lcfs.web.api.initiative_agreement.repo import _agreement_credit_totals
from lcfs.web.api.initiative_agreement.workflow import (
    SUBMISSION_ACTIONS,
    SUBMISSION_TRANSITIONS,
)

SUBMITTED_TYPE = "IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_SUBMITTED"

STATUSES = (
    "Submitted",
    "Recommended by analyst",
    "Recommended by manager",
    "Approved",
    "Rejected",
)
ROLES = {
    "analyst": IDIR_IA_ANALYST,
    "manager": IDIR_IA_MANAGER,
    "director": IDIR_DIRECTOR,
}
ROLE_ENUMS = {
    "analyst": RoleEnum.IA_ANALYST,
    "manager": RoleEnum.IA_MANAGER,
    "director": RoleEnum.DIRECTOR,
}


class ReviewScenario(Scenario):
    async def build(self, *, submit=True):
        await super().build(submit=submit)
        self.manager = await _seed_ia_analyst(self.db, "ia.manager5755", "Man", "Ager")
        self.director = await _seed_ia_analyst(self.db, "director5755", "Dee", "Rector")
        self.people = {
            "analyst": self.analyst,
            "manager": self.manager,
            "director": self.director,
        }
        self.review_url = str(
            self.app.url_path_for(
                "perform_submission_review",
                designated_action_id=self.action.designated_action_id,
            )
        )
        self.profile_url = str(
            self.app.url_path_for(
                "get_designated_action_profile",
                designated_action_id=self.action.designated_action_id,
            )
        )
        return self

    def as_role(self, role):
        self.as_analyst(self.people[role], roles=ROLES[role])

    async def make_reviewable(self, credits=500):
        """Every EOC satisfactory and a recommended amount saved."""
        for eoc in (self.eoc1, self.eoc2):
            eoc.review_outcome = REVIEW_OUTCOME_SATISFACTORY
        self.action.recommended_credits = credits
        await self.db.flush()

    async def set_status(self, status):
        submission = await self.submission()
        submission.status = status
        await self.db.flush()

    async def review(self, role, action, comment="Because.", **extra):
        self.as_role(role)
        return await self.client.put(
            self.review_url, json={"action": action, "comment": comment, **extra}
        )

    async def history(self, event):
        submission = await self.submission()
        return (
            (
                await self.db.execute(
                    select(DaEocSubmissionHistory)
                    .where(
                        DaEocSubmissionHistory.da_eoc_submission_id
                        == submission.da_eoc_submission_id,
                        DaEocSubmissionHistory.event == event,
                    )
                    .order_by(DaEocSubmissionHistory.da_eoc_submission_history_id)
                    .execution_options(populate_existing=True)
                )
            )
            .scalars()
            .all()
        )

    async def sub_statuses(self):
        return [
            entry.sub_status for entry in await self.history(EVENT_SUB_STATUS_CHANGE)
        ]

    async def da_status(self):
        await self.db.refresh(self.action)
        return await self.db.scalar(
            text(
                "SELECT status FROM designated_action_status WHERE "
                "designated_action_status_id = :id"
            ),
            {"id": self.action.current_status_id},
        )

    async def profile(self):
        response = await self.client.get(self.profile_url)
        assert response.status_code == 200, response.text
        return response.json()


@pytest.fixture
async def review(client, fastapi_app, set_mock_user, dbsession):
    return await ReviewScenario(client, fastapi_app, set_mock_user, dbsession).build()


# --- The transition table ----------------------------------------------------


def test_transition_table_matches_the_ticket():
    """Pinned literally, so the matrix below cannot pass on a typo in the
    table it reads."""
    assert {
        name: (
            tuple(t.roles),
            t.from_status,
            t.to_status,
            t.requires_comment,
            t.issues_credits,
        )
        for name, t in SUBMISSION_TRANSITIONS.items()
    } == {
        "recommend": (
            (RoleEnum.IA_ANALYST,),
            "Submitted",
            "Recommended by analyst",
            False,
            False,
        ),
        "not_recommend": (
            (RoleEnum.IA_ANALYST,),
            "Submitted",
            "Recommended by analyst",
            True,
            False,
        ),
        "recommend_to_director": (
            (RoleEnum.IA_MANAGER,),
            "Recommended by analyst",
            "Recommended by manager",
            False,
            False,
        ),
        "return_to_analyst": (
            (RoleEnum.IA_MANAGER,),
            "Recommended by analyst",
            "Submitted",
            True,
            False,
        ),
        "return_to_manager": (
            (RoleEnum.DIRECTOR,),
            "Recommended by manager",
            "Recommended by analyst",
            True,
            False,
        ),
        "approve": (
            (RoleEnum.DIRECTOR,),
            "Recommended by manager",
            "Approved",
            False,
            True,
        ),
        "reject": (
            (RoleEnum.DIRECTOR,),
            "Recommended by manager",
            "Rejected",
            True,
            False,
        ),
    }


@pytest.mark.anyio
@pytest.mark.parametrize("status", STATUSES)
@pytest.mark.parametrize("role", list(ROLES))
@pytest.mark.parametrize("action", SUBMISSION_ACTIONS)
async def test_every_step_by_every_role_from_every_status(review, action, role, status):
    transition = SUBMISSION_TRANSITIONS[action]
    await review.make_reviewable()
    await review.set_status(status)
    response = await review.review(role, action)
    if ROLE_ENUMS[role] not in transition.roles:
        assert response.status_code == 403, response.text
    elif status != transition.from_status:
        assert response.status_code == 409, response.text
    else:
        assert response.status_code == 200, response.text
        assert response.json()["submissionStatus"] == transition.to_status
    expected = transition.to_status if response.status_code == 200 else status
    assert (await review.submission()).status == expected


@pytest.mark.anyio
async def test_unknown_step_and_missing_submission_are_refused(
    client, fastapi_app, set_mock_user, dbsession
):
    s = await ReviewScenario(client, fastapi_app, set_mock_user, dbsession).build(
        submit=False
    )
    assert (await s.review("analyst", "recommend")).status_code == 409
    assert (await s.review("analyst", "promote")).status_code == 400


# --- A full review, audit and credits ------------------------------------------


@pytest.mark.anyio
async def test_full_review_writes_audit_rows_issues_credits_once_and_leaves_da_status(
    review,
):
    s = review
    da_status = await s.da_status()
    await s.make_reviewable(credits=400)

    recommended = await s.review("analyst", "recommend", comment=None)
    assert recommended.status_code == 200, recommended.text
    assert (
        await s.review("manager", "return_to_analyst", comment="Check EOC 2")
    ).status_code == 200
    assert (await s.review("analyst", "recommend", comment=None)).status_code == 200
    assert (
        await s.review("manager", "recommend_to_director", comment=None)
    ).status_code == 200
    assert (
        await s.review("director", "return_to_manager", comment="Confirm the amount")
    ).status_code == 200
    assert (
        await s.review("manager", "recommend_to_director", comment=None)
    ).status_code == 200
    approved = await s.review("director", "approve", comment=None)
    assert approved.status_code == 200, approved.text
    assert approved.json()["submissionStatus"] == "Approved"

    rows = await s.history(EVENT_REVIEW_STATUS_CHANGE)
    assert [(r.snapshot["from_status"], r.status) for r in rows] == [
        ("Submitted", "Recommended by analyst"),
        ("Recommended by analyst", "Submitted"),
        ("Submitted", "Recommended by analyst"),
        ("Recommended by analyst", "Recommended by manager"),
        ("Recommended by manager", "Recommended by analyst"),
        ("Recommended by analyst", "Recommended by manager"),
        ("Recommended by manager", "Approved"),
    ]
    assert [r.user_profile_id for r in rows] == [
        s.analyst.user_profile_id,
        s.manager.user_profile_id,
        s.analyst.user_profile_id,
        s.manager.user_profile_id,
        s.director.user_profile_id,
        s.manager.user_profile_id,
        s.director.user_profile_id,
    ]
    assert all(r.create_date is not None for r in rows)
    assert rows[1].snapshot["comment"] == "Check EOC 2"
    assert rows[0].snapshot["recommended_credits"] == 400
    assert rows[0].snapshot["recommendation"] is True
    # The Director's return carries the analyst's position back.
    assert rows[4].snapshot["recommendation"] is True
    assert rows[6].snapshot["recommended_credits"] == 400

    # Credits issued once; the action's own status is untouched.
    await s.db.refresh(s.action)
    assert s.action.transaction_id is not None
    transaction = await s.db.get(Transaction, s.action.transaction_id)
    assert transaction.compliance_units == 400
    assert await s.da_status() == da_status

    # The agreement's awarded credits count it.
    totals, _, awarded_credits = _agreement_credit_totals()
    assert (
        await s.db.scalar(
            select(awarded_credits)
            .select_from(InitiativeAgreement)
            .outerjoin(
                totals,
                totals.c.initiative_agreement_id
                == InitiativeAgreement.initiative_agreement_id,
            )
            .where(
                InitiativeAgreement.initiative_agreement_id
                == s.agreement.initiative_agreement_id
            )
        )
        == 400
    )

    # A repeat approval is refused and issues nothing.
    transactions = await s.db.scalar(select(func.count()).select_from(Transaction))
    assert (await s.review("director", "approve", comment=None)).status_code == 409
    assert (
        await s.db.scalar(select(func.count()).select_from(Transaction)) == transactions
    )

    # The submission history panel gets the steps with actor and comment.
    s.as_role("analyst")
    eoc = (await s.client.get(s.eoc_url)).json()
    events = eoc["submissions"][0]["reviewEvents"]
    assert [e["toStatus"] for e in events][-1] == "Approved"
    assert events[1]["comment"] == "Check EOC 2"
    assert events[1]["actor"] == "Man Ager"


@pytest.mark.anyio
async def test_returns_and_rejection_require_a_comment(review):
    await review.make_reviewable()
    await review.set_status("Recommended by analyst")
    assert (
        await review.review("manager", "return_to_analyst", comment="  ")
    ).status_code == 400
    await review.set_status("Recommended by manager")
    assert (
        await review.review("director", "return_to_manager", comment=None)
    ).status_code == 400
    assert (await review.review("director", "reject", comment=None)).status_code == 400
    assert (await review.submission()).status == "Recommended by manager"


@pytest.mark.anyio
async def test_recommend_needs_satisfactory_evidence_credits_and_no_open_request(
    review,
):
    s = review
    assert (await s.review("analyst", "recommend")).status_code == 400
    await s.make_reviewable(credits=None)
    s.action.recommended_credits = None
    await s.db.flush()
    assert (await s.review("analyst", "recommend")).status_code == 400
    assert (
        await s.review("analyst", "recommend", recommendedCredits=2000)
    ).status_code == 400  # over the allocation

    # An EOC waiting on the organization blocks a recommendation.
    assert (await s.request(s.eoc1)).status_code == 201
    await s.make_reviewable()
    assert (await s.review("analyst", "recommend")).status_code == 409
    assert (await s.submission()).status == "Submitted"


@pytest.mark.anyio
async def test_not_recommended_can_be_rejected_but_not_approved(review):
    s = review
    assert (await s.review("analyst", "not_recommend", comment=None)).status_code == 400
    response = await s.review("analyst", "not_recommend", comment="Out of scope")
    assert response.status_code == 200, response.text
    assert (
        await s.review("manager", "recommend_to_director", comment=None)
    ).status_code == 200
    assert (await s.review("director", "approve", comment=None)).status_code == 409
    assert (await s.review("director", "reject", comment="Agreed")).status_code == 200
    await s.db.refresh(s.action)
    assert s.action.transaction_id is None


# --- Locks -------------------------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("final", ["Approved", "Rejected"])
async def test_final_submissions_are_locked_for_every_role(review, final):
    s = review
    await s.set_status(final)

    s.as_role("analyst")
    assessment = await s.client.put(
        str(
            s.app.url_path_for(
                "update_evidence_requirement",
                evidence_requirement_id=s.eoc1.evidence_requirement_id,
            )
        ),
        json={"analystReview": "<p>Late note</p>"},
    )
    assert assessment.status_code == 409, assessment.text
    credits = await s.client.put(
        str(
            s.app.url_path_for(
                "set_designated_action_recommended_credits",
                designated_action_id=s.action.designated_action_id,
            )
        ),
        json={"recommendedCredits": 10},
    )
    assert credits.status_code == 409, credits.text
    assert (await s.request(s.eoc1)).status_code == 409
    assert (await s.profile())["submissionActions"] == []

    s.as_signer()
    page = (await s.client.get(s.eoc_url)).json()
    assert page["canEdit"] is False
    assert page["status"] == final
    assert (
        await s.client.put(s.eoc_url, json={"evidenceResponses": s.original})
    ).status_code == 409


@pytest.mark.anyio
async def test_old_review_steps_are_refused_once_submitted(review):
    s = review
    workflow_url = str(
        s.app.url_path_for(
            "perform_designated_action_workflow",
            designated_action_id=s.action.designated_action_id,
        )
    )
    await s.make_reviewable()
    s.as_role("analyst")
    refused = await s.client.put(
        workflow_url, json={"action": "recommend_to_manager", "recommendedCredits": 5}
    )
    assert refused.status_code == 409, refused.text
    profile = await s.profile()
    assert "recommend_to_manager" not in profile["availableActions"]
    assert profile["submissionActions"] == ["recommend", "not_recommend"]


@pytest.mark.anyio
async def test_manager_return_stays_internal(review):
    s = review
    await s.make_reviewable()
    assert (await s.review("analyst", "recommend", comment=None)).status_code == 200
    assert (
        await s.review("manager", "return_to_analyst", comment="Revise")
    ).status_code == 200
    s.as_signer()
    page = (await s.client.get(s.eoc_url)).json()
    assert page["canEdit"] is False
    assert page["status"] == "Submitted"
    assert page["revisionRequest"] is None


# --- What BCeID sees -------------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize(
    "status,shown",
    [
        ("Submitted", "Submitted"),
        ("Recommended by analyst", "Submitted"),
        ("Recommended by manager", "Submitted"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ],
)
async def test_bceid_sees_the_masked_status_and_no_sub_status(review, status, shown):
    s = review
    s.as_role("director")
    await s.client.put(
        str(
            s.app.url_path_for(
                "assign_designated_action_analyst",
                designated_action_id=s.action.designated_action_id,
            )
        ),
        json={"assignedAnalystId": s.analyst.user_profile_id},
    )
    await s.set_status(status)

    s.as_signer()
    page = (await s.client.get(s.eoc_url)).json()
    assert page["status"] == shown
    assert page["daStatus"] == shown
    assert page["subStatus"] is None
    assert all(sub["status"] == shown for sub in page["submissions"])
    assert all(sub["reviewEvents"] == [] for sub in page["submissions"])

    agreement = (
        await s.client.get(
            str(
                s.app.url_path_for(
                    "get_initiative_agreement_profile",
                    initiative_agreement_id=s.agreement.initiative_agreement_id,
                )
            )
        )
    ).json()
    [row] = agreement["designatedActions"]
    assert row["currentStatus"]["status"] == shown
    assert row["submissionStatus"] == shown
    assert row["submissionSubStatus"] is None


@pytest.mark.anyio
@pytest.mark.parametrize(
    "status,shown",
    [
        ("Submitted", "Submitted"),
        ("Recommended by analyst", "Submitted"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ],
)
async def test_bceid_never_sees_the_actions_own_status_once_submitted(
    review, status, shown
):
    """The action's own status stays where the older workflow left it."""
    s = review
    s.action.current_status_id = await _action_status_id(s.db, "Information requested")
    await s.set_status(status)
    s.as_signer()
    assert (await s.client.get(s.eoc_url)).json()["daStatus"] == shown
    agreement = await s.client.get(
        str(
            s.app.url_path_for(
                "get_initiative_agreement_profile",
                initiative_agreement_id=s.agreement.initiative_agreement_id,
            )
        )
    )
    [row] = agreement.json()["designatedActions"]
    assert row["currentStatus"]["status"] == shown


@pytest.mark.anyio
@pytest.mark.parametrize(
    "status,sub_status,before_underway",
    [
        ("Submitted", None, True),
        ("Submitted", "Assigned", True),
        ("Submitted", "Information requested", False),
        ("Recommended by analyst", "Information requested", False),
    ],
)
async def test_the_grid_sorts_and_filters_on_the_status_it_shows(
    review, status, sub_status, before_underway
):
    """The action's own status is history once something is submitted: here it
    says Approved, which would sort last and match a filter on Approved."""
    s = review
    s.action.current_status_id = await _action_status_id(s.db, "Approved")
    other = await _seed_action(
        s.db,
        s.agreement,
        90,
        "Nothing submitted",
        current_status_id=await _action_status_id(s.db, "Underway"),
    )
    await s.set_status(status)
    if sub_status:
        s.db.add(
            DaEocSubmissionHistory(
                da_eoc_submission_id=(await s.submission()).da_eoc_submission_id,
                event=EVENT_SUB_STATUS_CHANGE,
                sub_status=sub_status,
            )
        )
    await s.db.flush()
    s.as_role("analyst")
    url = str(
        s.app.url_path_for(
            "get_designated_actions",
            initiative_agreement_id=s.agreement.initiative_agreement_id,
        )
    )

    async def listed(sort="asc", **filters):
        response = await s.client.post(
            url,
            json={
                "page": 1,
                "size": 50,
                "sortOrders": [{"field": "currentStatus", "direction": sort}],
                "filters": (
                    [{"field": "currentStatus", "filterType": "text", **filters}]
                    if filters
                    else []
                ),
            },
        )
        assert response.status_code == 200, response.text
        ids = [r["designatedActionId"] for r in response.json()["designatedActions"]]
        mine = (s.action.designated_action_id, other.designated_action_id)
        return [i for i in ids if i in mine]

    submitted, underway = s.action.designated_action_id, other.designated_action_id
    expected = [submitted, underway] if before_underway else [underway, submitted]
    assert await listed() == expected
    assert await listed("desc") == expected[::-1]

    shows_sub_status = sub_status and status == "Submitted"
    label = f"{status} - {sub_status}" if shows_sub_status else status
    assert await listed(type="equals", filter=label) == [submitted]
    assert await listed(type="contains", filter="Approved") == []
    assert await listed(type="equals", filter="Underway") == [underway]


# --- Sub-statuses (#5757) ------------------------------------------------------


@pytest.mark.anyio
async def test_assignment_writes_assigned_and_reassignment_names_the_new_analyst(
    review,
):
    s = review
    other = await _seed_ia_analyst(s.db, "ia.other5757", "Oth", "Er")
    assign_url = str(
        s.app.url_path_for(
            "assign_designated_action_analyst",
            designated_action_id=s.action.designated_action_id,
        )
    )
    s.as_role("manager")
    assert (
        await s.client.put(
            assign_url, json={"assignedAnalystId": s.analyst.user_profile_id}
        )
    ).status_code == 200
    assert (
        await s.client.put(
            assign_url, json={"assignedAnalystId": other.user_profile_id}
        )
    ).status_code == 200
    events = await s.history(EVENT_SUB_STATUS_CHANGE)
    assigned = [e for e in events if e.sub_status == "Assigned"]
    assert [e.snapshot["assigned_analyst_id"] for e in assigned] == [
        s.analyst.user_profile_id,
        other.user_profile_id,
    ]
    assert assigned[1].snapshot["previous_analyst_id"] == s.analyst.user_profile_id

    profile = await s.profile()
    assert profile["submissionStatus"] == "Submitted"
    assert profile["submissionSubStatus"] == "Assigned"

    # Unassigning clears it.
    assert (
        await s.client.put(assign_url, json={"assignedAnalystId": None})
    ).status_code == 200
    assert (await s.sub_statuses())[-1] is None


@pytest.mark.anyio
async def test_reassignment_keeps_an_open_information_request(review):
    s = review
    assign_url = str(
        s.app.url_path_for(
            "assign_designated_action_analyst",
            designated_action_id=s.action.designated_action_id,
        )
    )
    assert (await s.request(s.eoc1)).status_code == 201
    s.as_role("manager")
    await s.client.put(
        assign_url, json={"assignedAnalystId": s.analyst.user_profile_id}
    )
    assert (await s.sub_statuses())[-1] == "Information requested"


@pytest.mark.anyio
async def test_under_review_on_first_submission_when_the_assigned_analyst_opens(
    review,
):
    s = review
    s.as_role("manager")
    await s.client.put(
        str(
            s.app.url_path_for(
                "assign_designated_action_analyst",
                designated_action_id=s.action.designated_action_id,
            )
        ),
        json={"assignedAnalystId": s.analyst.user_profile_id},
    )
    under_review_url = str(
        s.app.url_path_for(
            "mark_designated_action_under_review",
            designated_action_id=s.action.designated_action_id,
        )
    )
    # Someone else opening it changes nothing.
    s.as_role("manager")
    assert (await s.client.put(under_review_url)).status_code == 200
    assert (await s.sub_statuses())[-1] == "Assigned"

    s.as_role("analyst")
    assert (await s.client.put(under_review_url)).status_code == 200
    assert (await s.client.put(under_review_url)).status_code == 200  # once
    assert (await s.sub_statuses())[-2:] == ["Assigned", "Under Review"]
    assert (await s.profile())["submissionSubStatus"] == "Under Review"

    # Leaving Submitted clears the sub-status.
    await s.make_reviewable()
    assert (await s.review("analyst", "recommend", comment=None)).status_code == 200
    assert (await s.sub_statuses())[-1] is None
    assert (await s.profile())["submissionSubStatus"] is None


@pytest.mark.anyio
async def test_first_submit_notifies_all_analysts_when_none_is_assigned(review):
    s = review
    [note] = [
        n
        for n in await s.notifications(SUBMITTED_TYPE)
        if n.related_user_profile_id == s.analyst.user_profile_id
    ]
    assert "linkPath" in note.message
    events = (
        (
            await s.db.execute(
                select(DesignatedActionHistory).where(
                    DesignatedActionHistory.designated_action_id
                    == s.action.designated_action_id,
                    DesignatedActionHistory.event == EVENT_SUBMITTED,
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(events) == 1
    assert events[0].snapshot["first_submission"] is True


@pytest.mark.anyio
async def test_first_submit_notifies_only_the_assigned_analyst(
    client, fastapi_app, set_mock_user, dbsession
):
    s = await ReviewScenario(client, fastapi_app, set_mock_user, dbsession).build(
        submit=False
    )
    other = await _seed_ia_analyst(s.db, "ia.bystander5757", "By", "Stander")
    s.action.assigned_analyst_id = s.analyst.user_profile_id
    await s.db.flush()
    s.as_signer()
    submitted = await s.client.post(
        f"{s.eoc_url}/submit",
        json={"evidenceResponses": s.original, "declarationAccepted": True},
    )
    assert submitted.status_code == 200, submitted.text
    recipients = {
        n.related_user_profile_id for n in await s.notifications(SUBMITTED_TYPE)
    }
    assert s.analyst.user_profile_id in recipients
    assert other.user_profile_id not in recipients
    # Assigned from the start, since an analyst already has the action.
    assert (await s.sub_statuses())[-1] == "Assigned"


# --- In-flight review backfill ---------------------------------------------------


async def _run(dbsession, statements):
    for statement in statements:
        await dbsession.execute(text(statement))


@pytest.mark.anyio
@pytest.mark.parametrize(
    "da_status,expected",
    [
        ("Recommended to manager", "Recommended by analyst"),
        ("Not recommended", "Recommended by analyst"),
        ("Recommended to director", "Recommended by manager"),
        ("Rejected", "Rejected"),
        ("Underway", None),
    ],
)
async def test_backfill_dry_run_apply_and_rollback(review, da_status, expected):
    s = review
    s.action.current_status_id = await _action_status_id(s.db, da_status)
    await s.db.flush()

    plan = (await s.db.execute(text(backfill.plan_query()))).mappings().all()
    mine = [
        r for r in plan if r["designated_action_id"] == s.action.designated_action_id
    ]
    if expected is None:
        assert mine == []
        return
    [row] = mine
    assert row["from_status"] == "Submitted" and row["to_status"] == expected

    await _run(s.db, backfill.patch_statements())
    submission = await s.submission()
    assert submission.status == expected
    [audit] = [
        e
        for e in await s.history(EVENT_REVIEW_STATUS_CHANGE)
        if e.create_user == backfill.AUDIT_USERNAME
    ]
    assert audit.snapshot["from_status"] == "Submitted"
    assert audit.snapshot["da_status"] == da_status
    assert (await s.sub_statuses())[-1] is None
    # Re-running finds nothing more to do.
    replan = (await s.db.execute(text(backfill.plan_query()))).mappings().all()
    assert s.action.designated_action_id not in {
        r["designated_action_id"] for r in replan
    }
    # The designated action's own status is not touched.
    assert await s.da_status() == da_status

    await _run(s.db, backfill.rollback_statements())
    assert (await s.submission()).status == "Submitted"
    assert not [
        e
        for e in await s.history(EVENT_REVIEW_STATUS_CHANGE)
        + await s.history(EVENT_SUB_STATUS_CHANGE)
        if e.create_user == backfill.AUDIT_USERNAME
    ]


async def _backfilled(s, da_status):
    """A review that was in flight at ``da_status`` when the backfill ran."""
    s.action.current_status_id = await _action_status_id(s.db, da_status)
    await s.make_reviewable()
    await _run(s.db, backfill.patch_statements())


@pytest.mark.anyio
@pytest.mark.parametrize(
    "da_status",
    ["Recommended to manager", "Not recommended", "Recommended to director"],
)
async def test_backfilled_review_can_be_returned_and_recommended_again(
    review, da_status
):
    s = review
    await _backfilled(s, da_status)
    if da_status == "Recommended to director":
        assert (await s.review("director", "return_to_manager")).status_code == 200
    assert (await s.review("manager", "return_to_analyst")).status_code == 200
    again = await s.review("analyst", "recommend", recommendedCredits=300)
    assert again.status_code == 200, again.text
    assert again.json()["submissionStatus"] == "Recommended by analyst"
    assert again.json()["recommendedCredits"] == 300


@pytest.mark.anyio
async def test_information_can_be_requested_on_a_returned_backfilled_review(review):
    """The action's own status still reads Recommended to manager."""
    s = review
    await _backfilled(s, "Recommended to manager")
    assert (await s.review("manager", "return_to_analyst")).status_code == 200
    s.eoc1.review_outcome = REVIEW_OUTCOME_INFORMATION_REQUESTED
    s.eoc1.missing_information = "Add the invoice."
    await s.db.flush()
    s.as_role("analyst")
    response = await s.client.put(
        str(
            s.app.url_path_for(
                "perform_designated_action_workflow",
                designated_action_id=s.action.designated_action_id,
            )
        ),
        json={"action": "request_information"},
    )
    assert response.status_code == 200, response.text


@pytest.mark.anyio
async def test_backfill_rerun_leaves_a_returned_submission_alone(review):
    s = review
    await _backfilled(s, "Recommended to manager")
    assert (await s.review("manager", "return_to_analyst")).status_code == 200
    await _run(s.db, backfill.patch_statements())
    assert (await s.submission()).status == "Submitted"
    assert len(await s.history(EVENT_REVIEW_STATUS_CHANGE)) == 2


def test_backfill_writes_dry_run_files(tmp_path):
    assert backfill.main(["--out", str(tmp_path)]) == 0
    patch = (tmp_path / "patch.sql").read_text()
    assert patch.strip().endswith("ROLLBACK;")
    assert (tmp_path / "rollback.sql").read_text().strip().endswith("ROLLBACK;")
    assert "INSERT" not in (tmp_path / "report.sql").read_text()
