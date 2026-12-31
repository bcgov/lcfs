"""Request additional information on one EOC of a submitted DA/EOC (#5545).

Live API tests: IDIR requests, only that EOC opens to the proponent, the
proponent answers (response and files), the analyst is notified, and the
cycle repeats without overwriting earlier cycles.
"""

from datetime import date, datetime, timezone
from io import BytesIO
from unittest.mock import MagicMock

import pytest
from sqlalchemy import select

from lcfs.db.models.document.Document import Document
from lcfs.db.models.initiative_agreement.ChangeOrderVersion import (
    DesignatedActionVersion,
)
from lcfs.db.models.initiative_agreement.DaEocInformationRequest import (
    DaEocInformationRequest,
    da_eoc_information_request_document_association,
)
from lcfs.db.models.initiative_agreement.DaEocSubmission import (
    DaEocSubmission,
    DaEocSubmissionHistory,
)
from lcfs.db.models.initiative_agreement.EvidenceRequirement import (
    REVIEW_OUTCOME_INFORMATION_REQUESTED,
    EvidenceRequirement,
)
from lcfs.db.models.notification.NotificationMessage import NotificationMessage
from lcfs.db.models.notification.NotificationType import NotificationType
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.services.s3.dependency import get_s3_client
from lcfs.tests.initiative_agreement.test_designated_actions_api import (
    IDIR_DIRECTOR,
    IDIR_IA_MANAGER,
    _seed_action,
    _seed_ia_analyst,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_api import (
    IDIR_IA_ANALYST,
    _action_status_id,
    _lifecycle_status_id,
    _seed_agreement,
    _two_org_ids,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_comments import (
    _ensure_author_profile,
)

BCEID_TYPE = "BCEID__INITIATIVE_AGREEMENT__EOC_INFORMATION_REQUESTED"
IDIR_TYPE = "IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_INFORMATION_SUBMITTED"


def _response(summary, how="How it meets", exceptions="None"):
    return {
        "summaryOfWorkCompleted": summary,
        "howEvidenceMeetsAgreementRequirements": how,
        "exceptionsLimitationsAndContext": exceptions,
    }


class Scenario:
    """A DA with two EOCs whose DA/EOC submission the signer has submitted."""

    def __init__(self, client, fastapi_app, set_mock_user, dbsession):
        self.client = client
        self.app = fastapi_app
        self.set_mock_user = set_mock_user
        self.db = dbsession

    def as_user(self, roles, **details):
        self.app.middleware_stack = None
        self.set_mock_user(self.app, roles, details)

    def as_signer(self):
        self.as_user(
            [RoleEnum.IA_SIGNER],
            organization_id=self.org,
            user_profile_id=self.signer.user_profile_id,
        )

    def as_proponent(self, **details):
        self.as_user(
            [RoleEnum.IA_PROPONENT],
            organization_id=self.org,
            user_profile_id=self.signer.user_profile_id,
            **details,
        )

    def as_analyst(self, analyst=None, roles=IDIR_IA_ANALYST):
        analyst = analyst or self.analyst
        self.as_user(
            roles,
            organization_id=None,
            user_profile_id=analyst.user_profile_id,
            keycloak_username=analyst.keycloak_username,
            first_name=analyst.first_name,
            last_name=analyst.last_name,
        )

    async def build(self, *, submit=True):
        self.org, self.other_org = await _two_org_ids(self.db)
        agreement = await _seed_agreement(self.db, self.org, "IA-5545-REQ")
        self.agreement = agreement
        self.action = await _seed_action(self.db, agreement, 1, "Equipment")
        self.eoc1 = EvidenceRequirement(
            designated_action_id=self.action.designated_action_id,
            requirement_number=1,
            title="Commissioning",
            description="Commissioning evidence",
        )
        self.eoc2 = EvidenceRequirement(
            designated_action_id=self.action.designated_action_id,
            requirement_number=2,
            title="Invoices",
            description="Invoices",
        )
        self.db.add_all([self.eoc1, self.eoc2])
        await self.db.flush()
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
        self.analyst = await _seed_ia_analyst(self.db, "ia.analyst5545", "Ana", "Lyst")
        self.eoc_url = str(
            self.app.url_path_for(
                "get_eoc", designated_action_id=self.action.designated_action_id
            )
        )
        self.original = {
            str(self.eoc1.evidence_requirement_id): _response("Original one"),
            str(self.eoc2.evidence_requirement_id): _response("Original two"),
        }
        if submit:
            self.as_signer()
            submitted = await self.client.post(
                f"{self.eoc_url}/submit",
                json={"evidenceResponses": self.original, "declarationAccepted": True},
            )
            assert submitted.status_code == 200, submitted.text
            assert submitted.json()["status"] == "Submitted"
        return self

    def request_url(self, requirement):
        return str(
            self.app.url_path_for(
                "request_eoc_information",
                designated_action_id=self.action.designated_action_id,
                evidence_requirement_id=requirement.evidence_requirement_id,
            )
        )

    def response_url(self, request_id):
        return str(
            self.app.url_path_for(
                "save_eoc_information_response",
                designated_action_id=self.action.designated_action_id,
                request_id=request_id,
            )
        )

    def documents_url(self, request_id):
        return str(
            self.app.url_path_for(
                "upload_eoc_information_document",
                designated_action_id=self.action.designated_action_id,
                request_id=request_id,
            )
        )

    async def request(self, requirement, text="<p>Please add the invoices</p>"):
        self.as_analyst()
        return await self.client.post(
            self.request_url(requirement), json={"missingInformation": text}
        )

    async def submission(self):
        return (
            (
                await self.db.execute(
                    select(DaEocSubmission)
                    .where(
                        DaEocSubmission.designated_action_id
                        == self.action.designated_action_id
                    )
                    .order_by(DaEocSubmission.da_eoc_submission_id.desc())
                    .execution_options(populate_existing=True)
                )
            )
            .scalars()
            .first()
        )

    async def rows(self):
        return (
            (
                await self.db.execute(
                    select(DaEocInformationRequest)
                    .order_by(DaEocInformationRequest.da_eoc_information_request_id)
                    .execution_options(populate_existing=True)
                )
            )
            .scalars()
            .all()
        )

    async def notifications(self, type_name):
        return (
            (
                await self.db.execute(
                    select(NotificationMessage)
                    .join(
                        NotificationType,
                        NotificationType.notification_type_id
                        == NotificationMessage.notification_type_id,
                    )
                    .where(NotificationType.name == type_name)
                    .order_by(NotificationMessage.notification_message_id)
                )
            )
            .scalars()
            .all()
        )


@pytest.fixture
async def scenario(client, fastapi_app, set_mock_user, dbsession):
    return await Scenario(client, fastapi_app, set_mock_user, dbsession).build()


@pytest.mark.anyio
async def test_request_resubmit_cycle_repeats_without_overwriting(scenario):
    s = scenario
    eoc1_id = str(s.eoc1.evidence_requirement_id)
    eoc2_id = str(s.eoc2.evidence_requirement_id)

    # IDIR requests information on EOC 1 only.
    requested = await s.request(s.eoc1)
    assert requested.status_code == 201, requested.text
    body = requested.json()
    assert body["status"] == "Submitted"
    [open_request] = body["informationRequests"]
    assert open_request["status"] == "Requested"
    assert open_request["evidenceRequirementId"] == s.eoc1.evidence_requirement_id
    assert open_request["requestedBy"] == "Ana Lyst"
    # The proponent's working copy is not government's to read.
    assert open_request["response"] is None
    assert open_request["canEdit"] is False
    await s.db.refresh(s.eoc1)
    assert s.eoc1.review_outcome == REVIEW_OUTCOME_INFORMATION_REQUESTED
    assert "invoices" in s.eoc1.missing_information

    # The submitter is alerted, by name, on the BCeID side.
    [alert] = await s.notifications(BCEID_TYPE)
    assert alert.related_user_profile_id == s.signer.user_profile_id
    assert alert.related_organization_id == s.org
    assert "linkPath" in alert.message

    # Asking twice for the same EOC is refused while the first is open.
    assert (await s.request(s.eoc1)).status_code == 409

    # The proponent sees only EOC 1 open; the submission stays read-only.
    s.as_proponent()
    page = (await s.client.get(s.eoc_url)).json()
    assert page["status"] == "Submitted" and page["canEdit"] is False
    [mine] = page["informationRequests"]
    assert mine["canEdit"] is True and mine["canSubmit"] is False
    assert mine["requestedBy"] is None  # no IDIR names for organizations
    assert mine["response"]["summaryOfWorkCompleted"] == "Original one"
    assert (
        await s.client.put(s.eoc_url, json={"evidenceResponses": s.original})
    ).status_code == 409

    # A proponent saves a draft answer; nothing reaches the submission yet.
    saved = await s.client.put(
        s.response_url(mine["id"]), json=_response("Draft answer")
    )
    assert saved.status_code == 200, saved.text
    submission = await s.submission()
    assert (
        submission.evidence_responses[eoc1_id]["summary_of_work_completed"]
        == "Original one"
    )
    # Only a signer submits.
    assert (
        await s.client.post(
            f"{s.response_url(mine['id'])}/submit", json=_response("Draft answer")
        )
    ).status_code == 403

    s.as_signer()
    answered = await s.client.post(
        f"{s.response_url(mine['id'])}/submit", json=_response("<p>First answer</p>")
    )
    assert answered.status_code == 200, answered.text
    answered_request = answered.json()["informationRequests"][0]
    assert answered_request["status"] == "Submitted"
    assert answered_request["canEdit"] is False
    submission = await s.submission()
    assert submission.status == "Submitted"
    assert (
        submission.evidence_responses[eoc1_id]["summary_of_work_completed"]
        == "<p>First answer</p>"
    )
    assert (
        submission.evidence_responses[eoc2_id]["summary_of_work_completed"]
        == "Original two"
    )
    await s.db.refresh(s.eoc1)
    assert s.eoc1.review_outcome is None and s.eoc1.missing_information is None

    # No assigned analyst: the analyst who asked is notified.
    [notice] = await s.notifications(IDIR_TYPE)
    assert notice.related_user_profile_id == s.analyst.user_profile_id

    # The request is closed to further edits.
    assert (
        await s.client.put(s.response_url(mine["id"]), json=_response("Late"))
    ).status_code == 409

    # Second cycle on the same EOC, now with an assigned analyst.
    assigned = await _seed_ia_analyst(s.db, "ia.assigned5545", "Asa", "Signed")
    s.action.assigned_analyst_id = assigned.user_profile_id
    await s.db.flush()
    again = await s.request(s.eoc1, "<p>Invoice dates are missing</p>")
    assert again.status_code == 201, again.text
    second_id = again.json()["informationRequests"][1]["id"]
    s.as_signer()
    assert (
        await s.client.post(
            f"{s.response_url(second_id)}/submit", json=_response("Second answer")
        )
    ).status_code == 200

    first, second = await s.rows()
    assert first.response["summary_of_work_completed"] == "<p>First answer</p>"
    assert first.previous_response["summary_of_work_completed"] == "Original one"
    assert second.previous_response["summary_of_work_completed"] == (
        "<p>First answer</p>"
    )
    assert second.response["summary_of_work_completed"] == "Second answer"
    assert first.missing_information != second.missing_information
    assert first.requested_by_user_id == s.analyst.user_profile_id
    assert first.submitted_by_user_id == s.signer.user_profile_id
    assert first.submitted_at and second.submitted_at

    # The original submission snapshot is untouched.
    event = (
        (
            await s.db.execute(
                select(DaEocSubmissionHistory).where(
                    DaEocSubmissionHistory.da_eoc_submission_id
                    == submission.da_eoc_submission_id,
                    DaEocSubmissionHistory.event == "STATUS_CHANGE",
                )
            )
        )
        .scalars()
        .one()
    )
    assert (
        event.snapshot["evidence_responses"][eoc1_id]["summary_of_work_completed"]
        == "Original one"
    )
    notices = await s.notifications(IDIR_TYPE)
    assert notices[-1].related_user_profile_id == assigned.user_profile_id

    # IDIR reads both cycles, in order, with the answers.
    s.as_analyst()
    page = (await s.client.get(s.eoc_url)).json()
    assert [r["status"] for r in page["informationRequests"]] == [
        "Submitted",
        "Submitted",
    ]
    assert (
        page["informationRequests"][1]["response"]["summaryOfWorkCompleted"]
        == "Second answer"
    )
    assert page["submissionInformationRequests"][str(submission.da_eoc_submission_id)]
    assert page["informationRequestAvailable"] is True


@pytest.mark.anyio
async def test_request_validation_and_review_state(scenario):
    s = scenario
    # Missing information is required, after stripping empty markup.
    empty = await s.request(s.eoc1, "<p><br></p>")
    assert empty.status_code == 422
    # Absent text falls back to the EOC's saved field, which is empty here.
    s.as_analyst()
    assert (await s.client.post(s.request_url(s.eoc1), json={})).status_code == 422

    # An EOC of another action, or an inactive one, is not found.
    s.eoc2.is_active = False
    await s.db.flush()
    assert (await s.request(s.eoc2)).status_code == 404

    # Directors see the review but do not request; BCeID cannot request.
    s.as_analyst(roles=IDIR_DIRECTOR)
    assert (
        await s.client.post(s.request_url(s.eoc1), json={"missingInformation": "x"})
    ).status_code == 403
    s.as_signer()
    assert (
        await s.client.post(s.request_url(s.eoc1), json={"missingInformation": "x"})
    ).status_code == 403

    # A manager may cover for the analyst.
    s.as_analyst(roles=IDIR_IA_MANAGER)
    assert (
        await s.client.post(
            s.request_url(s.eoc1), json={"missingInformation": "<p>More</p>"}
        )
    ).status_code == 201

    # Once the action leaves analyst review, no request can be raised.
    s.action.current_status_id = await _action_status_id(s.db, "Recommended to manager")
    await s.db.flush()
    s.eoc2.is_active = True
    await s.db.flush()
    assert (await s.request(s.eoc2)).status_code == 409


@pytest.mark.anyio
async def test_request_needs_a_submitted_submission(
    client, fastapi_app, set_mock_user, dbsession
):
    s = await Scenario(client, fastapi_app, set_mock_user, dbsession).build(
        submit=False
    )
    assert (await s.request(s.eoc1)).status_code == 409
    # A draft alone is not a submission either.
    s.as_proponent()
    assert (
        await s.client.put(s.eoc_url, json={"evidenceResponses": s.original})
    ).status_code == 200
    assert (await s.request(s.eoc1)).status_code == 409
    s.as_analyst()
    page = (await s.client.get(s.eoc_url)).json()
    assert page["informationRequestAvailable"] is False


@pytest.mark.anyio
async def test_proponent_writes_are_scoped_to_the_open_request(scenario):
    s = scenario
    request_id = (await s.request(s.eoc1)).json()["informationRequests"][0]["id"]

    # Another organization's proponent cannot reach it.
    s.as_user(
        [RoleEnum.IA_PROPONENT],
        organization_id=s.other_org,
        user_profile_id=s.signer.user_profile_id,
    )
    assert (
        await s.client.put(s.response_url(request_id), json=_response("x"))
    ).status_code == 403

    # A request ID from elsewhere reads as missing on this action.
    s.as_proponent()
    assert (
        await s.client.put(s.response_url(request_id + 999), json=_response("x"))
    ).status_code == 404

    # IDIR cannot answer for the proponent.
    s.as_analyst()
    assert (
        await s.client.put(s.response_url(request_id), json=_response("x"))
    ).status_code == 403

    # Only the requested EOC is open: EOC 2 has no request at all.
    s.as_proponent()
    page = (await s.client.get(s.eoc_url)).json()
    assert {r["evidenceRequirementId"] for r in page["informationRequests"]} == {
        s.eoc1.evidence_requirement_id
    }

    # Unsafe markup is stripped from the answer.
    saved = await s.client.put(
        s.response_url(request_id),
        json=_response(
            '<p>ok</p><script>alert(1)</script><a href="javascript:x">l</a>'
        ),
    )
    assert saved.status_code == 200
    [row] = await s.rows()
    assert "script" not in row.response["summary_of_work_completed"]
    assert "javascript" not in row.response["summary_of_work_completed"]

    # Leaving analyst review closes the request to the proponent.
    s.action.current_status_id = await _action_status_id(s.db, "Recommended to manager")
    await s.db.flush()
    assert (
        await s.client.put(s.response_url(request_id), json=_response("x"))
    ).status_code == 409


@pytest.mark.anyio
async def test_request_files_add_rename_remove_and_freeze(scenario):
    s = scenario
    storage = MagicMock()
    s.app.dependency_overrides[get_s3_client] = lambda: storage
    try:
        request_id = (await s.request(s.eoc1)).json()["informationRequests"][0]["id"]
        s.as_proponent()
        uploaded = await s.client.post(
            s.documents_url(request_id),
            files={"file": ("invoice.pdf", b"%PDF-1.4 test", "application/pdf")},
        )
        assert uploaded.status_code == 201, uploaded.text
        document_id = uploaded.json()["documentId"]
        page = (await s.client.get(s.eoc_url)).json()
        [document] = page["informationRequests"][0]["documents"]
        assert document["documentId"] == document_id
        assert document["canChange"] is True

        file_url = f"{s.documents_url(request_id)}/{document_id}"
        renamed = await s.client.put(file_url, json={"displayName": "Invoices"})
        assert renamed.status_code == 200, renamed.text
        assert renamed.json()["displayName"] == "Invoices.pdf"

        # Someone else at the organization cannot change it.
        s.as_proponent(keycloak_username="colleague", username="colleague")
        assert (
            await s.client.put(file_url, json={"displayName": "Mine"})
        ).status_code == 403
        assert (await s.client.delete(file_url)).status_code == 403

        # The generic document routes stay closed to the proponent while one
        # EOC is open: SEC-016 lets their evidence through (#5516), but the
        # submission itself is still Submitted, so the EOC lock refuses it,
        # even for a BCeID user with the base Supplier role.
        s.as_user(
            [RoleEnum.IA_PROPONENT, RoleEnum.SUPPLIER],
            organization_id=s.org,
            user_profile_id=s.signer.user_profile_id,
        )
        generic = await s.client.post(
            str(
                s.app.url_path_for(
                    "upload_file",
                    parent_type="designatedAction",
                    parent_id=s.action.designated_action_id,
                )
            ),
            files={"file": ("other.pdf", b"%PDF-1.4 test", "application/pdf")},
        )
        assert generic.status_code == 409, generic.text

        # The per-EOC route still takes that same user's file.
        second = await s.client.post(
            s.documents_url(request_id),
            files={"file": ("photo.pdf", b"%PDF-1.4 test", "application/pdf")},
        )
        assert second.status_code == 201
        assert (await s.client.delete(file_url)).status_code == 200
        links = (
            (
                await s.db.execute(
                    select(
                        da_eoc_information_request_document_association.c.document_id
                    )
                )
            )
            .scalars()
            .all()
        )
        assert links == [second.json()["documentId"]]

        s.as_signer()
        answered = await s.client.post(
            f"{s.response_url(request_id)}/submit", json=_response("With files")
        )
        assert answered.status_code == 200
        [row] = await s.rows()
        assert [d["file_name"] for d in row.documents] == ["photo.pdf"]
        assert (
            await s.client.post(
                s.documents_url(request_id),
                files={"file": ("late.pdf", b"%PDF-1.4 test", "application/pdf")},
            )
        ).status_code == 409
        assert (
            await s.client.delete(
                f"{s.documents_url(request_id)}/{second.json()['documentId']}"
            )
        ).status_code == 409
    finally:
        s.app.dependency_overrides.pop(get_s3_client, None)


@pytest.mark.anyio
async def test_whole_resubmission_supersedes_open_requests(scenario):
    s = scenario
    request_id = (await s.request(s.eoc1)).json()["informationRequests"][0]["id"]
    submission = await s.submission()

    # Government reopens the whole submission (#5516's route): the per-EOC
    # request gives way to the full revision.
    s.db.add(
        DaEocSubmissionHistory(
            da_eoc_submission_id=submission.da_eoc_submission_id,
            event="SUB_STATUS_CHANGE",
            sub_status="Information requested",
            user_profile_id=s.analyst.user_profile_id,
        )
    )
    await s.db.flush()
    s.as_proponent()
    page = (await s.client.get(s.eoc_url)).json()
    assert page["canEdit"] is True
    assert page["informationRequests"][0]["canEdit"] is False
    assert (
        await s.client.put(s.response_url(request_id), json=_response("x"))
    ).status_code == 409

    s.as_signer()
    resubmitted = await s.client.post(
        f"{s.eoc_url}/submit",
        json={"evidenceResponses": s.original, "declarationAccepted": True},
    )
    assert resubmitted.status_code == 200, resubmitted.text
    [row] = await s.rows()
    assert row.status == "Superseded"
    # The request closed unanswered: what it holds was never sent, so
    # government does not read it.
    s.as_analyst()
    history = (await s.client.get(s.eoc_url)).json()["submissionInformationRequests"]
    [closed] = history[str(row.da_eoc_submission_id)]
    assert closed["status"] == "Superseded" and closed["response"] is None
    # The new submission starts with no open request; IDIR may ask again.
    assert resubmitted.json()["informationRequests"] == []
    assert (await s.request(s.eoc1)).status_code == 201


@pytest.mark.anyio
async def test_one_open_request_per_eoc_is_enforced_by_the_database(scenario):
    from sqlalchemy.exc import IntegrityError

    s = scenario
    assert (await s.request(s.eoc1)).status_code == 201
    submission = await s.submission()
    nested = await s.db.begin_nested()
    s.db.add(
        DaEocInformationRequest(
            da_eoc_submission_id=submission.da_eoc_submission_id,
            evidence_requirement_id=s.eoc1.evidence_requirement_id,
            status="Requested",
            missing_information="Duplicate",
            requested_by_user_id=s.analyst.user_profile_id,
        )
    )
    with pytest.raises(IntegrityError):
        await s.db.flush()
    await nested.rollback()


@pytest.mark.anyio
async def test_request_files_defer_to_the_package_lock(scenario, monkeypatch):
    """The agreement is Underway, so its package is read-only (#5554). A
    proponent's per-EOC file is evidence, which the lock's exemption lets
    through. With that exemption taken away the same upload is refused,
    which shows these routes ask the lock rather than bypass it."""
    from lcfs.web.api.initiative_agreement import workflow

    s = scenario
    storage = MagicMock()
    s.app.dependency_overrides[get_s3_client] = lambda: storage
    try:
        request_id = (await s.request(s.eoc1)).json()["informationRequests"][0]["id"]
        s.as_proponent()
        upload = {"file": ("invoice.pdf", b"%PDF-1.4 test", "application/pdf")}
        assert (
            await s.client.post(s.documents_url(request_id), files=upload)
        ).status_code == 201

        monkeypatch.setattr(workflow, "is_eoc_evidence_write", lambda *a, **k: False)
        refused = await s.client.post(s.documents_url(request_id), files=upload)
        assert refused.status_code == 409, refused.text
    finally:
        s.app.dependency_overrides.pop(get_s3_client, None)


# --- Change orders on the agreement (#5555) ---------------------------------


async def _change_order_service(dbsession, user):
    from lcfs.tests.initiative_agreement.test_change_orders import _service

    return _service(dbsession, user)


@pytest.mark.anyio
async def test_an_eoc_a_change_order_adds_is_not_the_proponents_to_answer(scenario):
    """An EOC an unaccepted change order added is not part of the accepted
    package: no request can be raised on it and the proponent never sees it.
    The rest of the submission carries on as before."""
    from lcfs.tests.initiative_agreement.test_change_orders import ANALYST
    from lcfs.web.api.initiative_agreement.schema import (
        EvidenceRequirementCreateSchema,
    )

    s = scenario
    analyst = await _change_order_service(s.db, ANALYST)
    await analyst.start_change_order(s.action.initiative_agreement_id, ANALYST)
    await analyst.create_evidence_requirement(
        s.action.designated_action_id,
        EvidenceRequirementCreateSchema(title="Site photos", description="Photos"),
        ANALYST,
    )
    added = (
        (
            await s.db.execute(
                select(EvidenceRequirement).where(
                    EvidenceRequirement.designated_action_id
                    == s.action.designated_action_id,
                    EvidenceRequirement.pending_change_order_id.is_not(None),
                )
            )
        )
        .scalars()
        .one()
    )

    assert (await s.request(added)).status_code == 404
    # Accepted EOCs can still be asked about during the change order.
    assert (await s.request(s.eoc1)).status_code == 201

    s.as_proponent()
    page = (await s.client.get(s.eoc_url)).json()
    assert added.evidence_requirement_id not in {r["id"] for r in page["requirements"]}
    assert {r["evidenceRequirementId"] for r in page["informationRequests"]} == {
        s.eoc1.evidence_requirement_id
    }


@pytest.mark.anyio
async def test_an_eoc_a_change_order_removes_is_not_asked_about_and_its_request_is_withdrawn(
    scenario,
):
    """An EOC an open change order removes is still in the accepted package,
    so an open request on it can still be answered, but no new one can be
    raised. Once the Director accepts, the EOC is gone and a request still
    open on it is withdrawn, kept in the history."""
    from lcfs.tests.initiative_agreement.test_change_orders import ANALYST, DIRECTOR

    s = scenario
    request_id = (await s.request(s.eoc1)).json()["informationRequests"][0]["id"]

    analyst = await _change_order_service(s.db, ANALYST)
    await analyst.start_change_order(s.action.initiative_agreement_id, ANALYST)
    for eoc in (s.eoc1, s.eoc2):
        await analyst.deactivate_evidence_requirement(
            eoc.evidence_requirement_id, ANALYST
        )

    refused = await s.request(s.eoc2)
    assert refused.status_code == 409, refused.text
    assert "change order" in refused.json()["detail"]

    # Until acceptance the proponent can still work on the open request.
    s.as_proponent()
    assert (
        await s.client.put(s.response_url(request_id), json=_response("Draft"))
    ).status_code == 200

    director = await _change_order_service(s.db, DIRECTOR)
    await director.accept_change_order(
        s.action.initiative_agreement_id, date(2026, 1, 15), DIRECTOR
    )
    [row] = await s.rows()
    assert row.status == "Withdrawn"
    assert row.response["summary_of_work_completed"] == "Draft"

    # The draft was never submitted, so government does not read it.
    s.as_analyst()
    [closed] = (await s.client.get(s.eoc_url)).json()["informationRequests"]
    assert closed["status"] == "Withdrawn" and closed["response"] is None

    s.as_proponent()
    assert (
        await s.client.put(s.response_url(request_id), json=_response("Late"))
    ).status_code == 409
    page = (await s.client.get(s.eoc_url)).json()
    [shown] = page["informationRequests"]
    assert shown["status"] == "Withdrawn" and shown["canEdit"] is False


@pytest.mark.anyio
async def test_accepting_an_eoc_removal_holds_its_action_first(scenario):
    """Answering a request holds the action, then the request, then updates
    its EOC. Accepting a change order that removes only that EOC updates the
    EOC, then withdraws the request. Without the action in acceptance's
    lock set the two could deadlock; with it, both take the action first."""
    from lcfs.tests.initiative_agreement.test_change_orders import ANALYST, DIRECTOR

    s = scenario
    assert (await s.request(s.eoc1)).status_code == 201
    analyst = await _change_order_service(s.db, ANALYST)
    await analyst.start_change_order(s.action.initiative_agreement_id, ANALYST)
    await analyst.deactivate_evidence_requirement(
        s.eoc1.evidence_requirement_id, ANALYST
    )

    director = await _change_order_service(s.db, DIRECTOR)
    change_order = await director.change_orders.get_open_change_order(
        s.action.initiative_agreement_id
    )
    change_order_id = change_order.initiative_agreement_change_order_id
    # Only the EOC changes: the action itself has no version.
    assert (
        await s.db.execute(
            select(DesignatedActionVersion).where(
                DesignatedActionVersion.change_order_id == change_order_id
            )
        )
    ).first() is None
    locked = await director.change_orders._lock_actions_or_409(change_order_id)
    assert locked == [s.action.designated_action_id]


@pytest.mark.anyio
async def test_a_submitted_requests_files_outlive_a_later_revision(scenario):
    """A file submitted with a request stays the request's: binned during a
    later whole revision it cannot be deleted for good, and the request's
    own route still serves it for the history, to the agreement's
    organization and government only."""
    from lcfs.services.s3.client import DocumentService

    s = scenario
    storage = MagicMock()
    s.app.dependency_overrides[get_s3_client] = lambda: storage
    try:
        request_id = (await s.request(s.eoc1)).json()["informationRequests"][0]["id"]
        s.as_proponent()
        uploaded = await s.client.post(
            s.documents_url(request_id),
            files={"file": ("invoice.pdf", b"%PDF-1.4 test", "application/pdf")},
        )
        assert uploaded.status_code == 201, uploaded.text
        document_id = uploaded.json()["documentId"]
        file_url = f"{s.documents_url(request_id)}/{document_id}"

        def stored():
            storage.get_object.return_value = {
                "Body": BytesIO(b"%PDF-1.4 test"),
                "ContentLength": 13,
                "ContentType": "application/pdf",
            }

        # While the request is open, its file downloads from here.
        stored()
        assert (await s.client.get(file_url)).status_code == 200

        s.as_signer()
        assert (
            await s.client.post(
                f"{s.response_url(request_id)}/submit", json=_response("Files")
            )
        ).status_code == 200

        # A later revision: removing the file for good is refused while the
        # submitted request holds it, and binning it leaves it in place.
        documents = DocumentService(db=s.db, s3_client=storage)
        assert (
            await documents.delete_file(
                document_id,
                s.action.designated_action_id,
                "designatedAction",
                require_physical_delete=True,
            )
            is False
        )
        storage.delete_object.assert_not_called()
        document = await s.db.get(Document, document_id)
        document.deleted_date = datetime.now(timezone.utc)
        await s.db.flush()

        # The DA's route skips binned files; the request's still serves it.
        s.as_analyst()
        da_route = str(
            s.app.url_path_for(
                "stream_document",
                parent_type="designatedAction",
                parent_id=s.action.designated_action_id,
                document_id=document_id,
            )
        )
        assert (await s.client.get(da_route)).status_code == 404
        stored()
        downloaded = await s.client.get(file_url)
        assert downloaded.status_code == 200, downloaded.text
        assert downloaded.content == b"%PDF-1.4 test"
        assert "invoice.pdf" in downloaded.headers["Content-Disposition"]
        assert downloaded.headers["Content-Security-Policy"] == "sandbox"

        # A file the request does not list reads as missing.
        missing = f"{s.documents_url(request_id)}/{document_id + 999}"
        assert (await s.client.get(missing)).status_code == 404

        # Another organization cannot reach the action at all.
        s.as_user(
            [RoleEnum.IA_PROPONENT],
            organization_id=s.other_org,
            user_profile_id=s.signer.user_profile_id,
        )
        assert (await s.client.get(file_url)).status_code == 403
    finally:
        s.app.dependency_overrides.pop(get_s3_client, None)


@pytest.mark.anyio
async def test_an_unanswered_requests_files_are_not_served(scenario):
    """A request closed unanswered lists no files, so none download from
    it, for government or the organization."""
    s = scenario
    storage = MagicMock()
    s.app.dependency_overrides[get_s3_client] = lambda: storage
    try:
        request_id = (await s.request(s.eoc1)).json()["informationRequests"][0]["id"]
        s.as_proponent()
        uploaded = await s.client.post(
            s.documents_url(request_id),
            files={"file": ("draft.pdf", b"%PDF-1.4 test", "application/pdf")},
        )
        assert uploaded.status_code == 201, uploaded.text
        file_url = f"{s.documents_url(request_id)}/{uploaded.json()['documentId']}"
        [row] = await s.rows()
        row.status = "Withdrawn"
        await s.db.flush()

        s.as_analyst()
        assert (await s.client.get(file_url)).status_code == 404
        s.as_proponent()
        assert (await s.client.get(file_url)).status_code == 404
    finally:
        s.app.dependency_overrides.pop(get_s3_client, None)


async def _sub_status_events(s):
    submission = await s.submission()
    return (
        (
            await s.db.execute(
                select(DaEocSubmissionHistory)
                .where(
                    DaEocSubmissionHistory.da_eoc_submission_id
                    == submission.da_eoc_submission_id,
                    DaEocSubmissionHistory.event == "SUB_STATUS_CHANGE",
                )
                .order_by(DaEocSubmissionHistory.da_eoc_submission_history_id)
                .execution_options(populate_existing=True)
            )
        )
        .scalars()
        .all()
    )


async def _da_status_id(s):
    await s.db.refresh(s.action)
    return s.action.current_status_id


@pytest.mark.anyio
async def test_request_cycle_records_eoc_sub_statuses(scenario):
    """#5503: Information requested when raised, Information updated once the
    last open request on the submission is answered. Neither reopens the
    whole submission, and neither changes the DA's status."""
    s = scenario
    da_status = await _da_status_id(s)

    assert (await s.request(s.eoc1)).status_code == 201
    assert (await s.request(s.eoc2)).status_code == 201
    events = await _sub_status_events(s)
    requested = [e for e in events if e.sub_status == "Information requested"]
    assert len(requested) == 2
    assert all(e.snapshot["scope"] == "eoc" for e in requested)
    assert {e.snapshot["evidence_requirement_id"] for e in requested} == {
        s.eoc1.evidence_requirement_id,
        s.eoc2.evidence_requirement_id,
    }
    assert all(e.user_profile_id == s.analyst.user_profile_id for e in requested)

    # Only the two EOCs open; the submission as a whole stays locked.
    s.as_proponent()
    page = (await s.client.get(s.eoc_url)).json()
    assert page["status"] == "Submitted" and page["canEdit"] is False
    assert all(r["canEdit"] for r in page["informationRequests"])

    first, second = await s.rows()
    s.as_signer()
    answered = await s.client.post(
        f"{s.response_url(first.da_eoc_information_request_id)}/submit",
        json=_response("First answer"),
    )
    assert answered.status_code == 200, answered.text
    # EOC 2 is still waiting on the proponent.
    assert (await _sub_status_events(s))[-1].sub_status == "Information requested"

    answered = await s.client.post(
        f"{s.response_url(second.da_eoc_information_request_id)}/submit",
        json=_response("Second answer"),
    )
    assert answered.status_code == 200, answered.text
    latest = (await _sub_status_events(s))[-1]
    assert latest.sub_status == "Information updated"
    assert latest.snapshot["scope"] == "eoc"
    assert latest.user_profile_id == s.signer.user_profile_id

    s.as_proponent()
    page = (await s.client.get(s.eoc_url)).json()
    assert page["status"] == "Submitted" and page["canEdit"] is False
    assert await _da_status_id(s) == da_status

    # A new cycle starts from Information requested again.
    assert (await s.request(s.eoc1)).status_code == 201
    assert (await _sub_status_events(s))[-1].sub_status == "Information requested"


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", ["Draft", "Completed", "Terminated"])
async def test_requests_refused_unless_package_underway(scenario, lifecycle):
    s = scenario
    request_id = (await s.request(s.eoc1)).json()["informationRequests"][0]["id"]
    s.agreement.lifecycle_status_id = await _lifecycle_status_id(s.db, lifecycle)
    await s.db.flush()

    refused = await s.request(s.eoc2)
    assert refused.status_code == 409, refused.text
    assert "Underway" in refused.json()["detail"]

    if lifecycle != "Draft":  # A Draft package is hidden from the proponent.
        s.as_signer()
        assert (
            await s.client.post(
                f"{s.response_url(request_id)}/submit", json=_response("Late")
            )
        ).status_code == 409
    [row] = await s.rows()
    assert row.status == "Requested"


@pytest.mark.anyio
async def test_requests_allowed_while_a_change_order_draft_is_open(scenario):
    """BCeID keeps seeing a package with a change order draft as Underway,
    and the request flow already handles EOCs a change order removes."""
    s = scenario
    s.agreement.lifecycle_status_id = await _lifecycle_status_id(
        s.db, "Change order draft"
    )
    await s.db.flush()
    assert (await s.request(s.eoc1)).status_code == 201
