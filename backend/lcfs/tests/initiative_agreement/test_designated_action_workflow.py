"""Designated action workflow: statuses, recommendations, audit (#4898).

The transition table is the feature, so most of these assert against it
directly: who may act, from where, what lands, and what the audit trail
keeps. Director approval also issues the recommended credits.
"""

import pytest
from fastapi import FastAPI, status
from httpx import AsyncClient
from sqlalchemy import select

from lcfs.db.models.initiative_agreement.DesignatedActionHistory import (
    EVENT_APPROVED,
    EVENT_CREDITS_ISSUED,
    EVENT_CREDITS_RECOMMENDED,
    EVENT_EVIDENCE_REVIEWED,
    EVENT_INFORMATION_REQUESTED,
    EVENT_RETURNED_TO_MANAGER,
    EVENT_STATUS_CHANGE,
    DesignatedActionHistory,
)
from lcfs.db.models.initiative_agreement.EvidenceRequirement import (
    REVIEW_OUTCOME_INFORMATION_REQUESTED,
    REVIEW_OUTCOME_SATISFACTORY,
    EvidenceRequirement,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.tests.initiative_agreement.test_designated_actions_api import (
    IDIR_IA_MANAGER,
    _action_status_id,
    _seed_action,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_api import (
    IDIR_IA_ANALYST,
    _seed_agreement,
    _two_org_ids,
)

IDIR_DIRECTOR = [RoleEnum.DIRECTOR, RoleEnum.GOVERNMENT]


async def _seed_da(dbsession, code, status_name="Underway", credits=1850):
    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org_id, code)
    action = await _seed_action(dbsession, agreement, 1, "Commission station", credits)
    action.current_status_id = await _action_status_id(dbsession, status_name)
    await dbsession.flush()
    return action


async def _seed_requirement(dbsession, action, outcome=REVIEW_OUTCOME_SATISFACTORY):
    requirement = EvidenceRequirement(
        designated_action_id=action.designated_action_id,
        requirement_number=1,
        description="List of major permits",
        analyst_review="Permits verified.",
        review_outcome=outcome,
    )
    dbsession.add(requirement)
    await dbsession.flush()
    return requirement


def _workflow_url(fastapi_app, action):
    return fastapi_app.url_path_for(
        "perform_designated_action_workflow",
        designated_action_id=action.designated_action_id,
    )


async def _status_of(dbsession, action):
    from lcfs.db.models.initiative_agreement.DesignatedActionStatus import (
        DesignatedActionStatus,
    )

    await dbsession.refresh(action)
    return (
        await dbsession.execute(
            select(DesignatedActionStatus.status).where(
                DesignatedActionStatus.designated_action_status_id
                == action.current_status_id
            )
        )
    ).scalar_one()


async def _history(dbsession, action):
    result = await dbsession.execute(
        select(DesignatedActionHistory)
        .where(
            DesignatedActionHistory.designated_action_id == action.designated_action_id
        )
        .order_by(DesignatedActionHistory.designated_action_history_id)
    )
    return list(result.scalars().all())


@pytest.mark.anyio
async def test_requesting_information_keeps_the_round_in_the_audit_trail(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """The snapshot carries the review itself, not just the fact that a
    round happened — otherwise the next round overwrites this one's
    findings and they are gone."""
    action = await _seed_da(dbsession, "IA-26WF1")
    requirement = await _seed_requirement(
        dbsession, action, REVIEW_OUTCOME_INFORMATION_REQUESTED
    )
    requirement.missing_information = (
        "<p>Please send the <strong>signed permit</strong> for stage two.</p>"
    )
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={
            "action": "request_information",
            "comment": "The client-supplied text is not used for EOC requests.",
        },
    )

    assert response.status_code == status.HTTP_200_OK
    assert await _status_of(dbsession, action) == "Information requested"

    entries = await _history(dbsession, action)
    assert [e.event for e in entries] == [EVENT_INFORMATION_REQUESTED]
    snapshot = entries[0].snapshot
    assert snapshot["comment"] == (
        "EOC 1 - List of major permits: "
        "<p>Please send the <strong>signed permit</strong> for stage two.</p>"
    )
    captured = snapshot["evidence_requirements"]
    assert captured[0]["analyst_review"] == "Permits verified."
    assert captured[0]["review_outcome"] == REVIEW_OUTCOME_INFORMATION_REQUESTED
    assert (
        captured[0]["missing_information"]
        == "<p>Please send the <strong>signed permit</strong> for stage two.</p>"
    )
    assert snapshot["requested_eocs"] == [
        {
            "evidence_requirement_id": requirement.evidence_requirement_id,
            "requirement_number": 1,
            "title": requirement.title,
        }
    ]


@pytest.mark.anyio
async def test_requesting_information_combines_all_requested_eocs(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WF1A")
    first = await _seed_requirement(
        dbsession, action, REVIEW_OUTCOME_INFORMATION_REQUESTED
    )
    first.missing_information = "Send the permit."
    second = EvidenceRequirement(
        designated_action_id=action.designated_action_id,
        requirement_number=2,
        title="Risk register",
        description="Risk register",
        review_outcome=REVIEW_OUTCOME_INFORMATION_REQUESTED,
        missing_information="Update the mitigation owners.",
    )
    dbsession.add(second)
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "request_information"}
    )

    assert response.status_code == status.HTTP_200_OK
    entries = await _history(dbsession, action)
    assert entries[0].snapshot["comment"] == (
        "EOC 1 - List of major permits: Send the permit.\n\n"
        "EOC 2 - Risk register: Update the mitigation owners."
    )
    assert [
        eoc["requirement_number"] for eoc in entries[0].snapshot["requested_eocs"]
    ] == [1, 2]


@pytest.mark.anyio
async def test_requesting_information_requires_text_for_each_selected_eoc(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WF1B")
    requirement = await _seed_requirement(
        dbsession, action, REVIEW_OUTCOME_INFORMATION_REQUESTED
    )
    requirement.missing_information = "The permit."
    second = EvidenceRequirement(
        designated_action_id=action.designated_action_id,
        requirement_number=2,
        title="Risk register",
        description="Risk register",
        review_outcome=REVIEW_OUTCOME_INFORMATION_REQUESTED,
    )
    dbsession.add(second)
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "request_information", "comment": "Only one EOC has text."},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "every EOC" in response.json()["detail"]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "missing_information",
    ["<p><br></p>", "<p>&nbsp;</p>", "<p> &#160; </p>"],
)
async def test_requesting_information_rejects_visually_empty_rich_text(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    dbsession,
    missing_information,
):
    action = await _seed_da(dbsession, "IA-26WF1C")
    requirement = await _seed_requirement(
        dbsession, action, REVIEW_OUTCOME_INFORMATION_REQUESTED
    )
    requirement.missing_information = missing_information
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={
            "action": "request_information",
            "comment": "A client-supplied comment cannot replace visible text.",
        },
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "every EOC" in response.json()["detail"]


@pytest.mark.anyio
async def test_requesting_information_requires_saying_what_is_needed(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WF2")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "request_information"}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.anyio
async def test_accepting_evidence_requires_every_requirement_satisfactory(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WF3")
    requirement = await _seed_requirement(
        dbsession, action, REVIEW_OUTCOME_INFORMATION_REQUESTED
    )
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    blocked = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "accept_evidence"}
    )
    assert blocked.status_code == status.HTTP_400_BAD_REQUEST
    assert not await _history(dbsession, action)

    requirement.review_outcome = REVIEW_OUTCOME_SATISFACTORY
    await dbsession.flush()

    accepted = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "accept_evidence"}
    )
    assert accepted.status_code == status.HTTP_200_OK
    entries = await _history(dbsession, action)
    assert [e.event for e in entries] == [EVENT_EVIDENCE_REVIEWED]
    # Accepting records what was accepted; it is not a status hand-off.
    assert entries[0].snapshot["evidence_requirements"][0]["review_outcome"] == (
        REVIEW_OUTCOME_SATISFACTORY
    )


@pytest.mark.anyio
async def test_the_analyst_accepts_and_recommends_with_an_amount(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WF4", credits=1850)
    await _seed_requirement(dbsession, action)
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "recommend_to_manager", "recommendedCredits": 1200},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["recommendedCredits"] == 1200
    assert await _status_of(dbsession, action) == "Recommended to manager"

    entries = await _history(dbsession, action)
    assert len(entries) == 1
    assert entries[-1].event == EVENT_CREDITS_RECOMMENDED
    assert entries[-1].snapshot["recommended_credits"] == 1200
    evidence = entries[-1].snapshot["evidence_requirements"]
    assert len(evidence) == 1
    assert evidence[0]["review_outcome"] == REVIEW_OUTCOME_SATISFACTORY
    assert evidence[0]["analyst_review"] == "Permits verified."


@pytest.mark.anyio
async def test_recommending_needs_an_amount_and_satisfactory_evidence(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WF5")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    # No requirements reviewed yet.
    no_evidence = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "recommend_to_manager", "recommendedCredits": 10},
    )
    assert no_evidence.status_code == status.HTTP_400_BAD_REQUEST

    await _seed_requirement(dbsession, action)
    no_amount = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "recommend_to_manager"}
    )
    assert no_amount.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.anyio
async def test_a_recommendation_cannot_exceed_the_allocation(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WF6", credits=1000)
    await _seed_requirement(dbsession, action)
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "recommend_to_manager", "recommendedCredits": 1001},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.anyio
async def test_zero_is_a_real_recommendation(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """Nought credits is a decision, not a missing value."""
    action = await _seed_da(dbsession, "IA-26WF7", credits=1000)
    await _seed_requirement(dbsession, action)
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "recommend_to_manager", "recommendedCredits": 0},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["recommendedCredits"] == 0


@pytest.mark.anyio
async def test_the_manager_returns_or_advances_to_the_director(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WF8", status_name="Recommended to manager")
    action.recommended_credits = 1200
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)

    returned = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "return", "comment": "Please revisit requirement two."},
    )
    assert returned.status_code == status.HTTP_200_OK
    assert await _status_of(dbsession, action) == "Returned"

    action.current_status_id = await _action_status_id(
        dbsession, "Recommended to manager"
    )
    await dbsession.flush()

    advanced = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "recommend_to_director"}
    )
    assert advanced.status_code == status.HTTP_200_OK
    assert await _status_of(dbsession, action) == "Recommended to director"
    entries = await _history(dbsession, action)
    assert entries[-1].snapshot["recommended_credits"] == 1200


@pytest.mark.anyio
async def test_the_manager_cannot_advance_without_a_recommendation(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(
        dbsession, "IA-26WFNOAMOUNT", status_name="Recommended to manager"
    )
    action.recommended_credits = None
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)

    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "recommend_to_director"},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.anyio
@pytest.mark.parametrize("credits", [-1, 1851], ids=["negative", "over-allocation"])
async def test_the_manager_cannot_advance_with_out_of_bounds_credits(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, credits
):
    action = await _seed_da(
        dbsession, "IA-26WFBOUNDS", status_name="Recommended to manager", credits=1850
    )
    action.recommended_credits = credits
    await dbsession.flush()
    before = [
        entry.designated_action_history_id for entry in await _history(dbsession, action)
    ]
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)

    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "recommend_to_director"},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert await _status_of(dbsession, action) == "Recommended to manager"
    assert action.recommended_credits == credits
    assert [
        entry.designated_action_history_id for entry in await _history(dbsession, action)
    ] == before


@pytest.mark.anyio
async def test_the_manager_cannot_overwrite_recommended_credits(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(
        dbsession, "IA-26WFCREDITS", status_name="Returned"
    )
    action.recommended_credits = 1200
    await _seed_requirement(dbsession, action)
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)

    changed = await client.put(
        fastapi_app.url_path_for(
            "set_designated_action_recommended_credits",
            designated_action_id=action.designated_action_id,
        ),
        json={"recommendedCredits": 1000},
    )
    assert changed.status_code == status.HTTP_403_FORBIDDEN

    resubmitted = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "recommend_to_manager", "recommendedCredits": 1000},
    )
    assert resubmitted.status_code == status.HTTP_403_FORBIDDEN
    await dbsession.refresh(action)
    assert action.recommended_credits == 1200


@pytest.mark.anyio
async def test_director_returns_recommendation_to_manager(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(
        dbsession, "IA-26WFRETURN", status_name="Recommended to director"
    )
    action.recommended_credits = 1200
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "return", "comment": "Please review again."},
    )
    assert response.status_code == status.HTTP_200_OK
    assert await _status_of(dbsession, action) == "Recommended to manager"
    entries = await _history(dbsession, action)
    assert entries[-1].event == EVENT_RETURNED_TO_MANAGER
    assert entries[-1].status_id == await _action_status_id(
        dbsession, "Recommended to manager"
    )
    fastapi_app.middleware_stack = None
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)
    advanced = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "recommend_to_director"}
    )
    assert advanced.status_code == status.HTTP_200_OK
    assert await _status_of(dbsession, action) == "Recommended to director"


@pytest.mark.anyio
async def test_the_director_approves(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(
        dbsession, "IA-26WF9", status_name="Recommended to director"
    )
    action.recommended_credits = 1200
    await _seed_requirement(dbsession, action)
    set_mock_user(fastapi_app, IDIR_DIRECTOR)

    response = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "approve"}
    )

    assert response.status_code == status.HTTP_200_OK
    assert await _status_of(dbsession, action) == "Approved"
    assert response.json()["transactionId"] is not None

    entries = await _history(dbsession, action)
    assert [entry.event for entry in entries] == [
        EVENT_APPROVED,
        EVENT_CREDITS_ISSUED,
    ]
    assert "evidence_requirements" in entries[0].snapshot
    assert entries[1].snapshot["recommended_credits"] == 1200


@pytest.mark.anyio
async def test_the_director_rejects_with_a_reason(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(
        dbsession, "IA-26WFA", status_name="Recommended to director"
    )
    set_mock_user(fastapi_app, IDIR_DIRECTOR)

    no_reason = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "reject"}
    )
    assert no_reason.status_code == status.HTTP_400_BAD_REQUEST

    rejected = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "reject", "comment": "Evidence does not support the claim."},
    )
    assert rejected.status_code == status.HTTP_200_OK
    assert await _status_of(dbsession, action) == "Rejected"


@pytest.mark.anyio
async def test_an_analyst_cannot_approve(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(
        dbsession, "IA-26WFB", status_name="Recommended to director"
    )
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "approve"}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_a_manager_cannot_approve_their_own_recommendation(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """Approval is the director's alone; a manager may only advance it."""
    action = await _seed_da(
        dbsession, "IA-26WFC", status_name="Recommended to director"
    )
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)

    response = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "approve"}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_an_action_cannot_skip_the_chain(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WFD", status_name="Underway")
    set_mock_user(fastapi_app, IDIR_DIRECTOR)

    response = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "approve"}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.anyio
async def test_an_unknown_action_is_refused(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WFE")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "issue_the_credits"}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.anyio
async def test_proponents_are_refused_the_workflow(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WFF")
    set_mock_user(fastapi_app, [RoleEnum.IA_PROPONENT])

    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "request_information", "comment": "hello"},
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_the_profile_offers_only_the_actions_this_caller_can_take(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(
        dbsession, "IA-26WFG", status_name="Recommended to director"
    )
    set_mock_user(fastapi_app, IDIR_DIRECTOR)

    profile = await client.get(
        fastapi_app.url_path_for(
            "get_designated_action_profile",
            designated_action_id=action.designated_action_id,
        )
    )

    available = profile.json()["availableActions"]
    assert set(available) == {"approve", "reject", "return"}


@pytest.mark.anyio
async def test_the_history_endpoint_returns_the_trail_newest_first(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WFH")
    await _seed_requirement(dbsession, action)
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    await client.put(
        _workflow_url(fastapi_app, action), json={"action": "accept_evidence"}
    )
    await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "recommend_to_manager", "recommendedCredits": 5},
    )

    response = await client.get(
        fastapi_app.url_path_for(
            "get_designated_action_history",
            designated_action_id=action.designated_action_id,
        )
    )

    assert response.status_code == status.HTTP_200_OK
    events = [entry["event"] for entry in response.json()]
    assert events == [EVENT_CREDITS_RECOMMENDED, EVENT_EVIDENCE_REVIEWED]


@pytest.mark.anyio
async def test_the_history_names_the_analyst_rather_than_an_id(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """Assignment events store ids; a reader needs names."""
    from lcfs.tests.initiative_agreement.test_designated_actions_api import (
        _seed_ia_analyst,
    )

    action = await _seed_da(dbsession, "IA-26WFI")
    first = await _seed_ia_analyst(dbsession, "hfong", "Harriet", "Fong")
    second = await _seed_ia_analyst(dbsession, "jwills", "Jo", "Willems")
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)

    assign_url = fastapi_app.url_path_for(
        "assign_designated_action_analyst",
        designated_action_id=action.designated_action_id,
    )
    await client.put(assign_url, json={"assignedAnalystId": first.user_profile_id})
    await client.put(assign_url, json={"assignedAnalystId": second.user_profile_id})

    response = await client.get(
        fastapi_app.url_path_for(
            "get_designated_action_history",
            designated_action_id=action.designated_action_id,
        )
    )

    assert response.status_code == status.HTTP_200_OK
    reassignment = response.json()[0]
    assert reassignment["snapshot"]["from_analyst"] == "Harriet Fong"
    assert reassignment["snapshot"]["to_analyst"] == "Jo Willems"
    # The stable ids are still there underneath.
    assert reassignment["snapshot"]["from_analyst_id"] == first.user_profile_id


@pytest.mark.anyio
async def test_an_unassignment_names_only_who_was_removed(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    from lcfs.tests.initiative_agreement.test_designated_actions_api import (
        _seed_ia_analyst,
    )

    action = await _seed_da(dbsession, "IA-26WFJ")
    analyst = await _seed_ia_analyst(dbsession, "kpatel", "Kiran", "Patel")
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)

    assign_url = fastapi_app.url_path_for(
        "assign_designated_action_analyst",
        designated_action_id=action.designated_action_id,
    )
    await client.put(assign_url, json={"assignedAnalystId": analyst.user_profile_id})
    await client.put(assign_url, json={"assignedAnalystId": None})

    response = await client.get(
        fastapi_app.url_path_for(
            "get_designated_action_history",
            designated_action_id=action.designated_action_id,
        )
    )

    unassignment = response.json()[0]
    assert unassignment["snapshot"]["from_analyst"] == "Kiran Patel"
    assert unassignment["snapshot"]["to_analyst"] is None


@pytest.mark.anyio
async def test_the_analyst_does_not_recommend_with_a_reason(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """Not recommended goes to the manager without an amount, and without
    the evidence being satisfactory — evidence falling short is the usual
    reason for it (#5118)."""
    action = await _seed_da(dbsession, "IA-26NR1")
    await _seed_requirement(dbsession, action, REVIEW_OUTCOME_INFORMATION_REQUESTED)
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    no_reason = await client.put(
        _workflow_url(fastapi_app, action), json={"action": "not_recommend"}
    )
    assert no_reason.status_code == status.HTTP_400_BAD_REQUEST
    assert not await _history(dbsession, action)

    response = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "not_recommend", "comment": "The permit was never issued."},
    )

    assert response.status_code == status.HTTP_200_OK
    assert await _status_of(dbsession, action) == "Not recommended"
    assert response.json()["recommendedCredits"] is None

    entries = await _history(dbsession, action)
    assert [e.event for e in entries] == [EVENT_STATUS_CHANGE]
    snapshot = entries[0].snapshot
    assert snapshot["comment"] == "The permit was never issued."
    # The review that led to it is kept, as for a request for information.
    assert snapshot["evidence_requirements"][0]["review_outcome"] == (
        REVIEW_OUTCOME_INFORMATION_REQUESTED
    )


@pytest.mark.anyio
async def test_the_manager_can_return_a_not_recommended_action(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26NR2", status_name="Not recommended")
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)

    profile = await client.get(
        fastapi_app.url_path_for(
            "get_designated_action_profile",
            designated_action_id=action.designated_action_id,
        )
    )
    # Only a positive recommendation can go on to the director.
    assert profile.json()["availableActions"] == ["return"]

    returned = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "return", "comment": "Look at the second permit again."},
    )
    assert returned.status_code == status.HTTP_200_OK
    assert await _status_of(dbsession, action) == "Returned"


@pytest.mark.anyio
async def test_not_recommending_is_refused_outside_the_review(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(
        dbsession, "IA-26NR3", status_name="Recommended to director"
    )
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)
    wrong_status = await client.put(
        _workflow_url(fastapi_app, action),
        json={"action": "not_recommend", "comment": "Too late for this."},
    )
    assert wrong_status.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.anyio
async def test_a_director_cannot_not_recommend(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    underway = await _seed_da(dbsession, "IA-26NR4")
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    wrong_role = await client.put(
        _workflow_url(fastapi_app, underway),
        json={"action": "not_recommend", "comment": "Not the director's call."},
    )
    assert wrong_role.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_designated_action_missing_information_endpoint_is_removed(fastapi_app):
    assert not any(
        route.name == "set_designated_action_missing_information"
        for route in fastapi_app.routes
    )
