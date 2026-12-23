"""Whole-action information requests and the designated action audit trail.

The designated action review workflow of #4898 is retired (#5760): review runs
on the submission (test_submission_review.py). What stays is the request for
the whole action's evidence to be revised (#5516), pending the business area's
decision on per-EOC requests, and the history it writes.
"""

import pytest
from fastapi import FastAPI, HTTPException, status
from httpx import AsyncClient
from sqlalchemy import select

from lcfs.db.models.initiative_agreement import InitiativeAgreement
from lcfs.db.models.initiative_agreement.DaEocSubmission import DaEocSubmission
from lcfs.db.models.initiative_agreement.DesignatedActionHistory import (
    EVENT_ANALYST_ASSIGNED,
    EVENT_INFORMATION_REQUESTED,
    EVENT_RETURNED_TO_ANALYST,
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
    _seed_ia_analyst,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_api import (
    IDIR_IA_ANALYST,
    _seed_agreement,
    _two_org_ids,
)
from lcfs.web.api.initiative_agreement.repo import InitiativeAgreementRepository
from lcfs.web.api.initiative_agreement.services import InitiativeAgreementServices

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


async def _seed_submission(dbsession, action, status_name="Submitted"):
    """The action's DA/EOC submission, at a review status."""
    agreement = await dbsession.get(InitiativeAgreement, action.initiative_agreement_id)
    submission = DaEocSubmission(
        designated_action_id=action.designated_action_id,
        organization_id=agreement.to_organization_id,
        status=status_name,
    )
    dbsession.add(submission)
    await dbsession.flush()
    return submission


def _request_url(fastapi_app, action):
    return fastapi_app.url_path_for(
        "request_designated_action_information",
        designated_action_id=action.designated_action_id,
    )


def _review_url(fastapi_app, action):
    return fastapi_app.url_path_for(
        "perform_submission_review",
        designated_action_id=action.designated_action_id,
    )


async def _profile(client, fastapi_app, action):
    response = await client.get(
        fastapi_app.url_path_for(
            "get_designated_action_profile",
            designated_action_id=action.designated_action_id,
        )
    )
    assert response.status_code == status.HTTP_200_OK, response.text
    return response.json()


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
        _request_url(fastapi_app, action),
        json={"comment": "The client-supplied text is not used."},
    )

    assert response.status_code == status.HTTP_200_OK
    # Only the package changes the action's status (#5758).
    assert await _status_of(dbsession, action) == "Underway"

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

    response = await client.put(_request_url(fastapi_app, action))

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
        _request_url(fastapi_app, action),
        json={"comment": "Only one EOC has text."},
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
        _request_url(fastapi_app, action),
        json={"comment": "A client-supplied comment cannot replace visible text."},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "every EOC" in response.json()["detail"]


@pytest.mark.anyio
async def test_requesting_information_requires_saying_what_is_needed(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WF2")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(_request_url(fastapi_app, action))

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.anyio
async def test_the_history_endpoint_returns_the_trail_newest_first(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26WFH")
    analyst = await _seed_ia_analyst(dbsession, "trail", "Tess", "Rail")
    requirement = await _seed_requirement(
        dbsession, action, REVIEW_OUTCOME_INFORMATION_REQUESTED
    )
    requirement.missing_information = "Send the permit."
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)

    await client.put(
        fastapi_app.url_path_for(
            "assign_designated_action_analyst",
            designated_action_id=action.designated_action_id,
        ),
        json={"assignedAnalystId": analyst.user_profile_id},
    )
    await client.put(_request_url(fastapi_app, action))

    response = await client.get(
        fastapi_app.url_path_for(
            "get_designated_action_history",
            designated_action_id=action.designated_action_id,
        )
    )

    assert response.status_code == status.HTTP_200_OK
    events = [entry["event"] for entry in response.json()]
    assert events == [EVENT_INFORMATION_REQUESTED, EVENT_ANALYST_ASSIGNED]


@pytest.mark.anyio
async def test_the_history_names_the_analyst_rather_than_an_id(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """Assignment events store ids; a reader needs names."""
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
async def test_designated_action_missing_information_endpoint_is_removed(fastapi_app):
    assert not any(
        route.name == "set_designated_action_missing_information"
        for route in fastapi_app.routes
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    "roles, allowed",
    [
        (IDIR_IA_ANALYST, True),
        (IDIR_IA_MANAGER, True),
        (IDIR_DIRECTOR, False),
        ([RoleEnum.IA_PROPONENT], False),
    ],
    ids=["analyst", "manager", "director", "proponent"],
)
async def test_who_may_request_information(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, roles, allowed
):
    action = await _seed_da(dbsession, "IA-26IR1")
    requirement = await _seed_requirement(
        dbsession, action, REVIEW_OUTCOME_INFORMATION_REQUESTED
    )
    requirement.missing_information = "Send the permit."
    await dbsession.flush()
    set_mock_user(fastapi_app, roles)

    if RoleEnum.GOVERNMENT in roles:
        profile = await _profile(client, fastapi_app, action)
        assert profile["canRequestInformation"] is allowed
    response = await client.put(_request_url(fastapi_app, action))

    assert response.status_code == (200 if allowed else 403), response.text
    assert len(await _history(dbsession, action)) == (1 if allowed else 0)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "submission_status, allowed",
    [
        (None, True),
        ("Submitted", True),
        ("Recommended by analyst", False),
        ("Recommended by manager", False),
        ("Approved", False),
        ("Rejected", False),
    ],
)
async def test_when_information_may_be_requested(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    dbsession,
    submission_status,
    allowed,
):
    action = await _seed_da(dbsession, "IA-26IR2")
    if submission_status:
        await _seed_submission(dbsession, action, submission_status)
    requirement = await _seed_requirement(
        dbsession, action, REVIEW_OUTCOME_INFORMATION_REQUESTED
    )
    requirement.missing_information = "Send the permit."
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    profile = await _profile(client, fastapi_app, action)
    assert profile["canRequestInformation"] is allowed
    response = await client.put(_request_url(fastapi_app, action))
    assert response.status_code == (200 if allowed else 409), response.text


@pytest.mark.anyio
@pytest.mark.parametrize("decided", ["Approved", "Rejected"])
async def test_an_action_decided_before_submissions_takes_no_request(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, decided
):
    action = await _seed_da(dbsession, "IA-26IR3", decided)
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.put(_request_url(fastapi_app, action))

    assert response.status_code == status.HTTP_409_CONFLICT, response.text


# --- The retired review workflow (#5760) --------------------------------------


@pytest.mark.anyio
async def test_the_old_workflow_endpoint_is_gone(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    action = await _seed_da(dbsession, "IA-26RT1")
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    path = str(_request_url(fastapi_app, action)).replace(
        "/information-request", "/workflow"
    )

    response = await client.put(path, json={"action": "approve"})

    assert response.status_code in (404, 405)
    assert not any(route.path.endswith("/workflow") for route in fastapi_app.routes)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "roles, step",
    [
        (IDIR_IA_ANALYST, {"action": "recommend", "recommendedCredits": 100}),
        (IDIR_IA_ANALYST, {"action": "not_recommend", "comment": "No."}),
        (IDIR_IA_MANAGER, {"action": "recommend_to_director"}),
        (IDIR_IA_MANAGER, {"action": "return_to_analyst", "comment": "Again."}),
        (IDIR_DIRECTOR, {"action": "return_to_manager", "comment": "Again."}),
        (IDIR_DIRECTOR, {"action": "approve"}),
        (IDIR_DIRECTOR, {"action": "reject", "comment": "No."}),
    ],
    ids=lambda value: value["action"] if isinstance(value, dict) else "",
)
async def test_no_review_step_or_credits_without_a_submission(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, roles, step
):
    action = await _seed_da(dbsession, "IA-26RT2")
    action.recommended_credits = 100
    await _seed_requirement(dbsession, action)
    set_mock_user(fastapi_app, roles)

    response = await client.put(_review_url(fastapi_app, action), json=step)

    assert response.status_code == status.HTTP_409_CONFLICT, response.text
    assert await _status_of(dbsession, action) == "Underway"
    assert action.transaction_id is None
    assert not await _history(dbsession, action)


@pytest.mark.anyio
@pytest.mark.parametrize("submission_status", [None, "Submitted", "Rejected"])
async def test_issuing_credits_needs_an_approved_submission(
    dbsession, submission_status
):
    """The issuance step itself refuses, whatever calls it."""
    action = await _seed_da(dbsession, "IA-26RT3")
    action.recommended_credits = 100
    submission = (
        await _seed_submission(dbsession, action, submission_status)
        if submission_status
        else None
    )
    service = InitiativeAgreementServices(repo=InitiativeAgreementRepository(dbsession))

    with pytest.raises(HTTPException) as refused:
        await service._issue_designated_action_credits(action, submission, None, "")

    assert refused.value.status_code == 409
    assert action.transaction_id is None


@pytest.mark.anyio
@pytest.mark.parametrize("event", [EVENT_STATUS_CHANGE, EVENT_RETURNED_TO_ANALYST])
@pytest.mark.parametrize("da_status", ["Returned", "Rejected"])
async def test_a_past_return_does_not_reopen_an_action_with_no_submission(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    dbsession,
    event,
    da_status,
):
    action = await _seed_da(dbsession, "IA-26RT4", da_status)
    dbsession.add(
        DesignatedActionHistory(
            designated_action_id=action.designated_action_id,
            designated_action_group_uuid=action.group_uuid,
            event=event,
            status_id=await _action_status_id(dbsession, "Returned"),
            snapshot={"comment": "Internal reason"},
        )
    )
    await dbsession.flush()
    agreement = await dbsession.get(InitiativeAgreement, action.initiative_agreement_id)
    set_mock_user(
        fastapi_app,
        [RoleEnum.IA_SIGNER],
        {"organization_id": agreement.to_organization_id},
    )
    url = str(
        fastapi_app.url_path_for(
            "get_eoc", designated_action_id=action.designated_action_id
        )
    )

    page = await client.get(url)
    assert page.json()["canEdit"] is False
    assert page.json()["revisionRequest"] is None
    submitted = await client.post(
        f"{url}/submit",
        json={"summaryOfWorkCompleted": "Work", "declarationAccepted": True},
    )
    assert submitted.status_code == status.HTTP_409_CONFLICT, submitted.text
