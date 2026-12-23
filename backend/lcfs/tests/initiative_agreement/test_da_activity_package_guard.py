"""DA/EOC activity runs only while the IA package is Underway (#5753).

Each action is tried against each package lifecycle status. A change order
draft keeps the package Underway for the organization, so the review carries
on beside it. Draft, Completed and Canceled refuse
every action with 409, or, for BCeID on a Draft, read as missing.
"""

import pytest
from sqlalchemy import select

from lcfs.db.models.initiative_agreement.DaEocSubmission import DaEocSubmission
from lcfs.db.models.initiative_agreement.DesignatedActionHistory import (
    EVENT_UNDER_REVIEW,
    DesignatedActionHistory,
)
from lcfs.db.models.initiative_agreement.EvidenceRequirement import (
    REVIEW_OUTCOME_INFORMATION_REQUESTED,
    REVIEW_OUTCOME_SATISFACTORY,
    EvidenceRequirement,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.tests.initiative_agreement.test_designated_actions_api import (
    IDIR_IA_MANAGER,
    _action_status_id,
    _seed_action,
    _seed_ia_analyst,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_api import (
    IDIR_IA_ANALYST,
    _lifecycle_status_id,
    _seed_agreement,
    _two_org_ids,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_comments import (
    _ensure_author_profile,
)

OPEN = ["Underway", "Change order draft"]
CLOSED = ["Draft", "Completed", "Canceled"]
LIFECYCLES = OPEN + CLOSED

EOC = {
    "summaryOfWorkCompleted": "Work",
    "howEvidenceMeetsAgreementRequirements": "Meets requirements",
    "exceptionsLimitationsAndContext": "None",
}


class Package:
    def __init__(self, client, app, set_mock_user, db):
        self.client = client
        self.app = app
        self.set_mock_user = set_mock_user
        self.db = db

    def as_user(self, roles, **details):
        self.app.middleware_stack = None
        self.set_mock_user(self.app, roles, details or None)

    def as_bceid(self, role):
        self.as_user(
            [role],
            organization_id=self.org,
            user_profile_id=self.signer.user_profile_id,
        )

    async def build(self, lifecycle, status="Underway"):
        self.org, _ = await _two_org_ids(self.db)
        self.agreement = await _seed_agreement(self.db, self.org, "IA-5753-GUARD")
        self.action = await _seed_action(self.db, self.agreement, 1, "Equipment")
        self.action.current_status_id = await _action_status_id(self.db, status)
        self.requirement = EvidenceRequirement(
            designated_action_id=self.action.designated_action_id,
            requirement_number=1,
            description="Commissioning evidence",
        )
        self.db.add(self.requirement)
        self.analyst = await _seed_ia_analyst(self.db, "ia.analyst5753", "Ana", "Lyst")
        await _ensure_author_profile(self.db)
        self.signer = (
            (
                await self.db.execute(
                    select(UserProfile).where(
                        UserProfile.keycloak_username == "mockuser"
                    )
                )
            )
            .scalars()
            .one()
        )
        self.agreement.lifecycle_status_id = await _lifecycle_status_id(
            self.db, lifecycle
        )
        await self.db.flush()
        return self

    def url(self, name, **params):
        params.setdefault("designated_action_id", self.action.designated_action_id)
        return str(self.app.url_path_for(name, **params))

    async def status_id(self):
        await self.db.refresh(self.action)
        return self.action.current_status_id


@pytest.fixture
def package(client, fastapi_app, set_mock_user, dbsession):
    async def build(lifecycle, **kwargs):
        return await Package(client, fastapi_app, set_mock_user, dbsession).build(
            lifecycle, **kwargs
        )

    return build


def _expect(response, lifecycle):
    if lifecycle in OPEN:
        assert response.status_code == 200, response.text
    else:
        assert response.status_code == 409, response.text
        assert "Underway" in response.json()["detail"]


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", LIFECYCLES)
async def test_information_request(package, lifecycle):
    p = await package(lifecycle)
    p.requirement.review_outcome = REVIEW_OUTCOME_INFORMATION_REQUESTED
    p.requirement.missing_information = "Send the permit."
    await p.db.flush()
    before = await p.status_id()
    p.as_user(IDIR_IA_ANALYST, user_profile_id=p.analyst.user_profile_id)
    response = await p.client.put(p.url("request_designated_action_information"))
    _expect(response, lifecycle)
    assert await p.status_id() == before


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", LIFECYCLES)
async def test_recommended_credits(package, lifecycle):
    p = await package(lifecycle)
    p.as_user(IDIR_IA_ANALYST)
    response = await p.client.put(
        p.url("set_designated_action_recommended_credits"),
        json={"recommendedCredits": 250},
    )
    _expect(response, lifecycle)
    await p.db.refresh(p.action)
    assert p.action.recommended_credits == (250 if lifecycle in OPEN else None)


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", LIFECYCLES)
async def test_evidence_assessment(package, lifecycle):
    p = await package(lifecycle)
    p.as_user(IDIR_IA_ANALYST)
    response = await p.client.put(
        str(
            p.app.url_path_for(
                "update_evidence_requirement",
                evidence_requirement_id=p.requirement.evidence_requirement_id,
            )
        ),
        json={
            "analystReview": "Verified.",
            "reviewOutcome": REVIEW_OUTCOME_SATISFACTORY,
        },
    )
    _expect(response, lifecycle)
    await p.db.refresh(p.requirement)
    assert p.requirement.review_outcome == (
        REVIEW_OUTCOME_SATISFACTORY if lifecycle in OPEN else None
    )


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", LIFECYCLES)
async def test_analyst_assignment(package, lifecycle):
    p = await package(lifecycle)
    p.as_user(IDIR_IA_MANAGER)
    response = await p.client.put(
        p.url("assign_designated_action_analyst"),
        json={"assignedAnalystId": p.analyst.user_profile_id},
    )
    _expect(response, lifecycle)
    await p.db.refresh(p.action)
    assert p.action.assigned_analyst_id == (
        p.analyst.user_profile_id if lifecycle in OPEN else None
    )


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", LIFECYCLES)
async def test_opening_is_a_quiet_no_op_outside_underway(package, lifecycle):
    """Marking under review fires when the page opens, so outside an
    Underway package it changes nothing and raises nothing."""
    p = await package(lifecycle)
    p.action.assigned_analyst_id = p.analyst.user_profile_id
    p.db.add(
        DaEocSubmission(
            designated_action_id=p.action.designated_action_id,
            organization_id=p.org,
            status="Submitted",
        )
    )
    await p.db.flush()
    p.as_user(
        IDIR_IA_ANALYST,
        user_profile_id=p.analyst.user_profile_id,
        keycloak_username=p.analyst.keycloak_username,
    )
    response = await p.client.put(p.url("mark_designated_action_under_review"))
    assert response.status_code == 200, response.text
    recorded = (
        (
            await p.db.execute(
                select(DesignatedActionHistory).where(
                    DesignatedActionHistory.designated_action_id
                    == p.action.designated_action_id,
                    DesignatedActionHistory.event == EVENT_UNDER_REVIEW,
                )
            )
        )
        .scalars()
        .all()
    )
    assert bool(recorded) is (lifecycle in OPEN)


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", LIFECYCLES)
async def test_bceid_eoc_save_and_submit(package, lifecycle):
    p = await package(lifecycle)
    responses = {str(p.requirement.evidence_requirement_id): EOC}
    url = p.url("get_eoc")

    p.as_bceid(RoleEnum.IA_PROPONENT)
    page = await p.client.get(url)
    saved = await p.client.put(url, json={"evidenceResponses": responses})
    p.as_bceid(RoleEnum.IA_SIGNER)
    submitted = await p.client.post(
        f"{url}/submit",
        json={"evidenceResponses": responses, "declarationAccepted": True},
    )

    rows = (await p.db.execute(select(DaEocSubmission))).scalars().all()
    if lifecycle == "Draft":
        # A Draft package is hidden from the organization altogether.
        assert page.status_code == 404
        assert saved.status_code == 404 and submitted.status_code == 404
        assert rows == []
    elif lifecycle in CLOSED:
        assert page.status_code == 200 and page.json()["canEdit"] is False
        _expect(saved, lifecycle)
        _expect(submitted, lifecycle)
        assert rows == []
    else:
        assert page.json()["canEdit"] is True
        _expect(saved, lifecycle)
        _expect(submitted, lifecycle)
        assert [row.status for row in rows] == ["Submitted"]


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", LIFECYCLES)
async def test_profile_offers_actions_only_while_underway(package, lifecycle):
    p = await package(lifecycle)
    p.as_user(IDIR_IA_ANALYST)
    profile = (await p.client.get(p.url("get_designated_action_profile"))).json()
    assert profile["daActivityOpen"] is (lifecycle in OPEN)
    assert profile["canRequestInformation"] is (lifecycle in OPEN)


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", LIFECYCLES)
async def test_list_rows_say_whether_assignment_is_open(package, lifecycle):
    p = await package(lifecycle)
    p.as_user(IDIR_IA_MANAGER)
    rows = (
        await p.client.post(
            str(p.app.url_path_for("get_all_designated_actions")),
            json={"page": 1, "size": 100, "sortOrders": [], "filters": []},
        )
    ).json()["designatedActions"]
    [row] = [
        r for r in rows if r["designatedActionId"] == p.action.designated_action_id
    ]
    assert row["daActivityOpen"] is (lifecycle in OPEN)
