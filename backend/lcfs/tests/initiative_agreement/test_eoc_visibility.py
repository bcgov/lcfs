"""Who sees what of a DA/EOC submission, enforced by the API (#5754).

IDIR never reads an organization's Draft evidence. BCeID never sees an
internal review status: the designated action's review steps and the
submission statuses Recommended by analyst and Recommended by manager read as
Submitted.
"""

import json

import pytest
from sqlalchemy import select

from lcfs.db.models.initiative_agreement.DaEocSubmission import (
    DaEocSubmission,
    DaEocSubmissionHistory,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.tests.initiative_agreement.test_designated_actions_api import (
    IDIR_DIRECTOR,
    IDIR_IA_MANAGER,
    _action_status_id,
    _seed_action,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_api import (
    IDIR_IA_ANALYST,
    _seed_agreement,
    _two_org_ids,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_comments import (
    _ensure_author_profile,
)
from lcfs.web.api.initiative_agreement.workflow import (
    organization_da_status,
    organization_submission_status,
)

SUBMITTED = {
    "summaryOfWorkCompleted": "Submitted work",
    "howEvidenceMeetsAgreementRequirements": "Submitted reasons",
    "exceptionsLimitationsAndContext": "None",
}
DRAFT = {
    "summaryOfWorkCompleted": "Unsent draft",
    "howEvidenceMeetsAgreementRequirements": "Unsent reasons",
    "exceptionsLimitationsAndContext": "Unsent context",
}


class Eoc:
    def __init__(self, client, app, set_mock_user, db):
        self.client = client
        self.app = app
        self.set_mock_user = set_mock_user
        self.db = db

    def as_user(self, roles, **details):
        self.app.middleware_stack = None
        self.set_mock_user(self.app, roles, details or None)

    def as_bceid(self, role=RoleEnum.IA_PROPONENT):
        self.as_user(
            [role],
            organization_id=self.org,
            user_profile_id=self.signer.user_profile_id,
        )

    async def build(self):
        self.org, _ = await _two_org_ids(self.db)
        agreement = await _seed_agreement(self.db, self.org, "IA-5754-VIS")
        self.action = await _seed_action(self.db, agreement, 1, "Equipment")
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
        self.url = str(
            self.app.url_path_for(
                "get_eoc", designated_action_id=self.action.designated_action_id
            )
        )
        return self

    async def get(self):
        response = await self.client.get(self.url)
        assert response.status_code == 200, response.text
        return response.json()

    async def submit(self, content=SUBMITTED):
        self.as_bceid(RoleEnum.IA_SIGNER)
        submitted = await self.client.post(
            f"{self.url}/submit", json={**content, "declarationAccepted": True}
        )
        assert submitted.status_code == 200, submitted.text

    async def reopen(self):
        """Government asks for the whole submission again (#5516)."""
        submission = (
            (
                await self.db.execute(
                    select(DaEocSubmission).where(
                        DaEocSubmission.designated_action_id
                        == self.action.designated_action_id,
                        DaEocSubmission.status == "Submitted",
                    )
                )
            )
            .scalars()
            .one()
        )
        self.db.add(
            DaEocSubmissionHistory(
                da_eoc_submission_id=submission.da_eoc_submission_id,
                event="SUB_STATUS_CHANGE",
                sub_status="Information requested",
            )
        )
        await self.db.flush()

    async def set_da_status(self, name):
        self.action.current_status_id = await _action_status_id(self.db, name)
        await self.db.flush()
        self.db.expire(self.action, ["current_status"])


@pytest.fixture
async def eoc(client, fastapi_app, set_mock_user, dbsession):
    return await Eoc(client, fastapi_app, set_mock_user, dbsession).build()


INTERNAL_STEPS = [
    "Submission received",
    "Underway",
    "Recommended to manager",
    "Not recommended",
    "Recommended to director",
    "Returned",
]


def _text(page):
    """Every piece of evidence text in an EOC response."""
    values = list((page.get("content") or {}).values())
    for response in (page.get("evidenceResponses") or {}).values():
        values.extend(response.values())
    return " ".join(str(v) for v in values if v)


@pytest.mark.anyio
@pytest.mark.parametrize("roles", [IDIR_IA_ANALYST, IDIR_IA_MANAGER, IDIR_DIRECTOR])
async def test_idir_never_reads_a_first_draft(eoc, roles):
    eoc.as_bceid()
    assert (await eoc.client.put(eoc.url, json=DRAFT)).status_code == 200

    eoc.as_user(roles)
    page = await eoc.get()
    assert "Unsent" not in _text(page)
    assert page["status"] == "Draft"  # read as "not submitted yet"
    assert page["submissions"] == []
    assert page["submittedAt"] is None

    # The organization still reads its own draft.
    eoc.as_bceid()
    assert "Unsent draft" in _text(await eoc.get())


@pytest.mark.anyio
async def test_idir_reads_the_submitted_evidence_while_a_revision_is_drafted(eoc):
    await eoc.submit()
    await eoc.reopen()
    eoc.as_bceid()
    assert (await eoc.client.put(eoc.url, json=DRAFT)).status_code == 200

    eoc.as_user(IDIR_IA_ANALYST)
    page = await eoc.get()
    assert "Unsent" not in _text(page)
    assert "Submitted work" in _text(page)
    assert page["status"] == "Submitted"
    assert [s["status"] for s in page["submissions"]] == ["Submitted"]

    eoc.as_bceid()
    mine = await eoc.get()
    assert mine["status"] == "Draft" and "Unsent draft" in _text(mine)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "da_status",
    INTERNAL_STEPS,
)
async def test_bceid_sees_internal_review_steps_as_submitted(eoc, da_status):
    await eoc.submit()
    await eoc.set_da_status(da_status)

    eoc.as_bceid()
    page = await eoc.get()
    assert page["daStatus"] == "Submitted"
    assert page["status"] == "Submitted"

    # Government reads the submission's status too (#5755).
    eoc.as_user(IDIR_IA_ANALYST)
    assert (await eoc.get())["daStatus"] == "Submitted"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "da_status", ["Information requested", "Approved", "Rejected", "Cancelled"]
)
async def test_only_the_submission_status_shows_once_submitted(eoc, da_status):
    """The action's own status shows before anything is submitted, and is
    history after (#5755)."""
    await eoc.set_da_status(da_status)
    eoc.as_bceid()
    assert (await eoc.get())["daStatus"] == da_status

    await eoc.set_da_status("Not started")
    await eoc.submit()
    await eoc.set_da_status(da_status)
    eoc.as_bceid()
    # Except Cancelled: the package closed before a decision (#5758).
    shown = "Cancelled" if da_status == "Cancelled" else "Submitted"
    assert (await eoc.get())["daStatus"] == shown


@pytest.mark.anyio
async def test_bceid_sees_no_review_step_before_anything_is_submitted(eoc):
    await eoc.set_da_status("Submission received")
    eoc.as_bceid()
    assert (await eoc.get())["daStatus"] == "Not started"


@pytest.mark.anyio
async def test_bceid_sees_the_package_status_before_anything_is_submitted(eoc):
    """Underway is the package's status (#5758), which the organization
    already sees on the agreement."""
    await eoc.set_da_status("Underway")
    eoc.as_bceid()
    assert (await eoc.get())["daStatus"] == "Underway"


@pytest.mark.anyio
async def test_a_reopened_submission_shows_no_internal_status(eoc):
    """A return reopens the evidence; the organization sees its own draft
    and Submitted, never Returned."""
    await eoc.submit()
    await eoc.set_da_status("Returned")
    await eoc.reopen()
    eoc.as_bceid()
    page = await eoc.get()
    assert page["canEdit"] is True
    assert page["status"] == "Draft"
    assert page["daStatus"] == "Submitted"


@pytest.mark.anyio
@pytest.mark.parametrize("da_status", INTERNAL_STEPS)
async def test_agreement_profile_hides_internal_steps_from_bceid(eoc, da_status):
    await eoc.submit()
    await eoc.set_da_status(da_status)
    eoc.action.recommended_credits = 900
    await eoc.db.flush()
    url = str(
        eoc.app.url_path_for(
            "get_initiative_agreement_profile",
            initiative_agreement_id=eoc.action.initiative_agreement_id,
        )
    )

    eoc.as_bceid()
    response = await eoc.client.get(url)
    assert response.status_code == 200, response.text
    [action] = response.json()["designatedActions"]
    assert action["currentStatus"] == {
        "designatedActionStatusId": None,
        "status": "Submitted",
        "displayOrder": None,
    }
    assert action["recommendedCredits"] is None
    assert action["assignedAnalyst"] is None
    assert da_status not in json.dumps(action)

    eoc.as_user(IDIR_IA_ANALYST)
    [action] = (await eoc.client.get(url)).json()["designatedActions"]
    assert action["currentStatus"]["status"] == da_status
    assert action["recommendedCredits"] == 900


@pytest.mark.anyio
@pytest.mark.parametrize("da_status", ["Not started", "Information requested"])
async def test_agreement_profile_shows_organization_statuses(eoc, da_status):
    await eoc.set_da_status(da_status)
    eoc.as_bceid()
    response = await eoc.client.get(
        str(
            eoc.app.url_path_for(
                "get_initiative_agreement_profile",
                initiative_agreement_id=eoc.action.initiative_agreement_id,
            )
        )
    )
    [action] = response.json()["designatedActions"]
    assert action["currentStatus"]["status"] == da_status
    assert action["currentStatus"]["designatedActionStatusId"] is not None


@pytest.mark.parametrize(
    "status, shown",
    [
        (None, None),
        ("Draft", "Draft"),
        ("Submitted", "Submitted"),
        ("Recommended by analyst", "Submitted"),
        ("Recommended by manager", "Submitted"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
        # Sub-statuses are never statuses, but if one were passed it would
        # not get through either.
        ("Assigned", "Submitted"),
        ("Under Review", "Submitted"),
        ("Information updated", "Submitted"),
    ],
)
def test_organization_submission_status(status, shown):
    assert organization_submission_status(status) == shown


@pytest.mark.parametrize(
    "status, submitted, shown",
    [
        ("Not started", False, "Not started"),
        ("Submission received", False, "Not started"),
        ("Submission received", True, "Submitted"),
        ("Underway", False, "Underway"),
        ("Completed", False, "Completed"),
        ("Recommended to director", True, "Submitted"),
        ("Returned", True, "Submitted"),
        ("Information requested", True, "Information requested"),
        ("Approved", True, "Approved"),
        ("Cancelled", True, "Cancelled"),
    ],
)
def test_organization_da_status(status, submitted, shown):
    assert organization_da_status(status, submitted=submitted) == shown
