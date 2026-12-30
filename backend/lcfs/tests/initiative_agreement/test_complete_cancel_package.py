"""Completing and canceling an initiative agreement package (#5758).

A Director closes an Underway package. Its designated actions follow it in the
same transaction, Completed or Cancelled, and from then on it is read-only for
every role.
"""

import asyncio
import importlib.util
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import delete, select, text

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.initiative_agreement import (
    InitiativeAgreement,
    InitiativeAgreementLifecycleHistory,
)
from lcfs.db.models.initiative_agreement.DaEocSubmission import (
    EVENT_SUB_STATUS_CHANGE,
    DaEocSubmission,
    DaEocSubmissionHistory,
)
from lcfs.db.models.initiative_agreement.DesignatedAction import DesignatedAction
from lcfs.db.models.initiative_agreement.DesignatedActionHistory import (
    EVENT_STATUS_CHANGE,
    DesignatedActionHistory,
)
from lcfs.db.models.initiative_agreement.EvidenceRequirement import EvidenceRequirement
from lcfs.db.models.initiative_agreement.InitiativeAgreementChangeOrder import (
    InitiativeAgreementChangeOrder,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.tests.initiative_agreement.test_change_orders import (
    ANALYST,
    DIRECTOR,
    _own_transactions,
    _service,
)
from lcfs.tests.initiative_agreement.test_designated_actions_api import (
    IDIR_DIRECTOR,
    IDIR_IA_MANAGER,
    _action_status_id,
    _seed_action,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_api import (
    IDIR_IA_ANALYST,
    PAGINATION_BODY,
    _lifecycle_status_id,
    _seed_agreement,
    _two_org_ids,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_comments import (
    _ensure_author_profile,
    _post_comment,
)
from lcfs.web.api.initiative_agreement import services as ia_services
from lcfs.web.api.initiative_agreement.schema import (
    DesignatedActionCreateSchema,
)

BCEID_SIGNER = [RoleEnum.SUPPLIER, RoleEnum.IA_SIGNER]
COMPLETE, CANCEL = "complete", "cancel"
# What each step leaves the agreement and its designated actions at. The two
# spellings are deliberate.
OUTCOME = {COMPLETE: ("Completed", "Completed"), CANCEL: ("Canceled", "Cancelled")}
STEPS = [COMPLETE, CANCEL]
LIFECYCLES = ["Draft", "Underway", "Change order draft", "Completed", "Canceled"]


async def _seed(
    db, code, *, lifecycle="Underway", submissions=("Approved", "Rejected")
):
    """A package with one designated action per entry in ``submissions``: the
    statuses of its submissions, oldest first; None for nothing submitted."""
    org_id, _ = await _two_org_ids(db)
    agreement = await _seed_agreement(
        db, org_id, code, lifecycle_status_id=await _lifecycle_status_id(db, lifecycle)
    )
    underway = await _action_status_id(db, "Underway")
    actions = []
    for number, statuses in enumerate(submissions, start=1):
        action = await _seed_action(
            db, agreement, number, f"Action {number}", current_status_id=underway
        )
        db.add(
            EvidenceRequirement(
                designated_action_id=action.designated_action_id,
                requirement_number=1,
                description="Commissioning evidence",
            )
        )
        if isinstance(statuses, str):
            statuses = (statuses,)
        for submission_status in statuses or ():
            db.add(
                DaEocSubmission(
                    designated_action_id=action.designated_action_id,
                    organization_id=org_id,
                    status=submission_status,
                )
            )
            await db.flush()
        actions.append(action)
    await db.flush()
    return SimpleNamespace(
        org_id=org_id,
        id=agreement.initiative_agreement_id,
        agreement=agreement,
        actions=actions,
        action_ids=[a.designated_action_id for a in actions],
    )


async def _close(client, app, agreement_id, step, reason="Funding withdrawn."):
    return await client.put(
        app.url_path_for(f"{step}_agreement", initiative_agreement_id=agreement_id),
        json={"reason": reason} if step == CANCEL else None,
    )


async def _state(db, agreement_id):
    """The package as the database holds it: its status, each designated
    action's, and how much history each has."""
    lifecycle = await db.scalar(
        text(
            "SELECT s.status FROM initiative_agreement a JOIN "
            "initiative_agreement_lifecycle_status s ON "
            "s.initiative_agreement_lifecycle_status_id = a.lifecycle_status_id "
            "WHERE a.initiative_agreement_id = :id"
        ),
        {"id": agreement_id},
    )
    actions = (
        await db.execute(
            text(
                "SELECT s.status FROM designated_action d JOIN "
                "designated_action_status s ON "
                "s.designated_action_status_id = d.current_status_id "
                "WHERE d.initiative_agreement_id = :id ORDER BY d.action_number"
            ),
            {"id": agreement_id},
        )
    ).scalars()
    lifecycle_rows = await db.scalar(
        text(
            "SELECT count(*) FROM initiative_agreement_lifecycle_history "
            "WHERE initiative_agreement_id = :id"
        ),
        {"id": agreement_id},
    )
    action_rows = await db.scalar(
        text(
            "SELECT count(*) FROM designated_action_history h JOIN "
            "designated_action d USING (designated_action_id) "
            "WHERE d.initiative_agreement_id = :id"
        ),
        {"id": agreement_id},
    )
    return lifecycle, list(actions), lifecycle_rows, action_rows


# --- The transitions ----------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("step", STEPS)
async def test_a_director_closes_an_underway_package(
    client, fastapi_app, set_mock_user, dbsession, step
):
    package = await _seed(dbsession, "IA-5758-DO")
    set_mock_user(fastapi_app, IDIR_DIRECTOR)

    response = await _close(client, fastapi_app, package.id, step)

    assert response.status_code == 200, response.text
    lifecycle, da_status = OUTCOME[step]
    body = response.json()
    assert body["lifecycleStatus"]["status"] == lifecycle
    assert [a["currentStatus"]["status"] for a in body["designatedActions"]] == [
        da_status,
        da_status,
    ]
    # Closed for good: nothing more is offered.
    assert body["packageActions"] == []
    assert body["changeOrderActions"] == []
    assert body["packageEditable"] is False
    assert await _state(dbsession, package.id) == (lifecycle, [da_status] * 2, 1, 2)

    entry = (
        (
            await dbsession.execute(
                select(InitiativeAgreementLifecycleHistory).where(
                    InitiativeAgreementLifecycleHistory.initiative_agreement_id
                    == package.id
                )
            )
        )
        .scalars()
        .one()
    )
    assert entry.lifecycle_status_id == await _lifecycle_status_id(dbsession, lifecycle)
    assert entry.user_profile_id == 1
    assert entry.display_name == "Test User"
    assert entry.reason == ("Funding withdrawn." if step == CANCEL else None)

    events = (
        (
            await dbsession.execute(
                select(DesignatedActionHistory).where(
                    DesignatedActionHistory.designated_action_id.in_(package.action_ids)
                )
            )
        )
        .scalars()
        .all()
    )
    assert {(e.event, e.snapshot["package_status"]) for e in events} == {
        (EVENT_STATUS_CHANGE, lifecycle)
    }
    assert {e.status_id for e in events} == {
        await _action_status_id(dbsession, da_status)
    }
    # The submissions keep the decisions made on them.
    statuses = (
        await dbsession.execute(
            select(DaEocSubmission.status)
            .where(DaEocSubmission.designated_action_id.in_(package.action_ids))
            .order_by(DaEocSubmission.da_eoc_submission_id)
        )
    ).scalars()
    assert list(statuses) == ["Approved", "Rejected"]


ROLES = {
    "director": IDIR_DIRECTOR,
    "ia_manager": IDIR_IA_MANAGER,
    "ia_analyst": IDIR_IA_ANALYST,
    "government": [RoleEnum.GOVERNMENT],
    "administrator": [RoleEnum.GOVERNMENT, RoleEnum.ADMINISTRATOR],
    "ia_proponent": [RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT],
    "ia_signer": BCEID_SIGNER,
}


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", LIFECYCLES)
@pytest.mark.parametrize("role", list(ROLES))
@pytest.mark.parametrize("step", STEPS)
async def test_every_role_from_every_status(
    client, fastapi_app, set_mock_user, dbsession, step, role, lifecycle
):
    """Only a Director, and only from Underway; anything else changes
    nothing."""
    package = await _seed(dbsession, "IA-5758-MATRIX", lifecycle=lifecycle)
    before = await _state(dbsession, package.id)
    bceid = role in ("ia_proponent", "ia_signer")
    set_mock_user(
        fastapi_app, ROLES[role], {"organization_id": package.org_id} if bceid else None
    )

    response = await _close(client, fastapi_app, package.id, step)

    after = await _state(dbsession, package.id)
    if role != "director":
        assert response.status_code == 403, response.text
        assert after == before
    elif lifecycle != "Underway":
        assert response.status_code == 409, response.text
        assert lifecycle in response.json()["detail"]
        assert after == before
    else:
        assert response.status_code == 200, response.text
        assert after[0] == OUTCOME[step][0]


@pytest.mark.anyio
@pytest.mark.parametrize("step", STEPS)
async def test_the_service_checks_the_role_itself(dbsession, step):
    """Not only the route: a manager calling the service is refused too."""
    package = await _seed(dbsession, "IA-5758-SVC")
    service = _service(dbsession, ANALYST)
    args = (package.id, "Why", ANALYST) if step == CANCEL else (package.id, ANALYST)
    with pytest.raises(Exception) as error:
        await getattr(service, f"{step}_agreement")(*args)
    assert error.value.status_code == 403


@pytest.mark.anyio
@pytest.mark.parametrize("step", STEPS)
async def test_an_open_change_order_holds_the_package_open(
    client, fastapi_app, set_mock_user, dbsession, step
):
    package = await _seed(dbsession, "IA-5758-CO")
    service = _service(dbsession, ANALYST)
    await service.change_orders.start(package.id, ANALYST)
    set_mock_user(fastapi_app, IDIR_DIRECTOR)

    refused = await _close(client, fastapi_app, package.id, step)
    assert refused.status_code == 409
    assert "open change order" in refused.json()["detail"]
    assert (await _state(dbsession, package.id))[0] == "Change order draft"

    # The row decides even if the status had already gone back to Underway.
    package.agreement.lifecycle_status_id = await _lifecycle_status_id(
        dbsession, "Underway"
    )
    await dbsession.flush()
    assert (await _close(client, fastapi_app, package.id, step)).status_code == 409
    package.agreement.lifecycle_status_id = await _lifecycle_status_id(
        dbsession, "Change order draft"
    )
    await dbsession.flush()

    # Discarded, it is out of the way.
    await _service(dbsession, DIRECTOR).change_orders.discard(package.id, DIRECTOR)
    response = await _close(client, fastapi_app, package.id, step)
    assert response.status_code == 200, response.text


@pytest.mark.anyio
@pytest.mark.parametrize("step", STEPS)
async def test_a_missing_agreement_and_a_legacy_award_are_not_found(
    client, fastapi_app, set_mock_user, dbsession, step
):
    org_id, _ = await _two_org_ids(dbsession)
    award = InitiativeAgreement(to_organization_id=org_id, compliance_units=100)
    dbsession.add(award)
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    for agreement_id in (award.initiative_agreement_id, 99999999):
        response = await _close(client, fastapi_app, agreement_id, step)
        assert response.status_code == 404, response.text


@pytest.mark.anyio
@pytest.mark.parametrize(
    "submissions, held_by",
    [
        (("Approved", "Rejected"), None),
        ((), None),
        # The latest submission counts, not an earlier one.
        ((("Rejected", "Approved"),), None),
        ((("Approved", "Submitted"),), "1"),
        # An unsent draft is the organization's working copy.
        ((("Approved", "Draft"),), None),
        (("Draft",), "1"),
        (("Approved", "Submitted"), "2"),
        (("Recommended by analyst", "Approved"), "1"),
        (("Approved", "Recommended by manager"), "2"),
        # Nothing submitted, so nothing decided.
        (("Approved", None), "2"),
        ((None, "Submitted"), "1, 2"),
    ],
)
async def test_complete_needs_every_latest_submission_decided(
    client, fastapi_app, set_mock_user, dbsession, submissions, held_by
):
    package = await _seed(dbsession, "IA-5758-DECIDED", submissions=submissions)
    before = await _state(dbsession, package.id)
    set_mock_user(fastapi_app, IDIR_DIRECTOR)

    response = await _close(client, fastapi_app, package.id, COMPLETE)

    if held_by is None:
        assert response.status_code == 200, response.text
        return
    assert response.status_code == 409, response.text
    assert response.json()["detail"].endswith(f"designated action {held_by}.")
    assert await _state(dbsession, package.id) == before


@pytest.mark.anyio
async def test_a_removed_action_does_not_hold_completion(
    client, fastapi_app, set_mock_user, dbsession
):
    package = await _seed(dbsession, "IA-5758-GONE", submissions=("Approved", None))
    package.actions[1].action_type = "DELETE"
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    response = await _close(client, fastapi_app, package.id, COMPLETE)
    assert response.status_code == 200, response.text
    # It is not in the package, so it does not follow it.
    assert (await _state(dbsession, package.id))[1] == ["Completed", "Underway"]


@pytest.mark.anyio
async def test_cancel_takes_a_package_with_work_in_progress(
    client, fastapi_app, set_mock_user, dbsession
):
    package = await _seed(
        dbsession,
        "IA-5758-WIP",
        submissions=(None, "Draft", "Submitted", "Recommended by manager"),
    )
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    response = await _close(client, fastapi_app, package.id, CANCEL)
    assert response.status_code == 200, response.text
    assert (await _state(dbsession, package.id))[:2] == ("Canceled", ["Cancelled"] * 4)


@pytest.mark.anyio
@pytest.mark.parametrize("reason", [None, "", "   ", "<p>&nbsp;</p>"])
async def test_cancel_needs_a_reason(
    client, fastapi_app, set_mock_user, dbsession, reason
):
    package = await _seed(dbsession, "IA-5758-WHY")
    before = await _state(dbsession, package.id)
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    response = await _close(client, fastapi_app, package.id, CANCEL, reason)
    assert response.status_code == 400, response.text
    assert "reason is required" in response.json()["detail"]
    assert await _state(dbsession, package.id) == before


@pytest.mark.anyio
@pytest.mark.parametrize(
    "lifecycle, roles, offered",
    [
        ("Underway", IDIR_DIRECTOR, ["complete", "cancel"]),
        ("Underway", IDIR_IA_MANAGER, []),
        ("Draft", IDIR_DIRECTOR, []),
        ("Change order draft", IDIR_DIRECTOR, []),
        ("Canceled", IDIR_DIRECTOR, []),
    ],
)
async def test_the_profile_offers_the_steps_the_api_allows(
    client, fastapi_app, set_mock_user, dbsession, lifecycle, roles, offered
):
    package = await _seed(dbsession, "IA-5758-OFFER", lifecycle=lifecycle)
    set_mock_user(fastapi_app, roles)
    profile = await client.get(
        fastapi_app.url_path_for(
            "get_initiative_agreement_profile", initiative_agreement_id=package.id
        )
    )
    assert profile.json()["packageActions"] == offered


# --- Designated actions follow the package ------------------------------------


@pytest.mark.anyio
async def test_an_action_added_by_a_change_order_is_underway_once_accepted(dbsession):
    package = await _seed(dbsession, "IA-5758-ADD")
    service = _service(dbsession, ANALYST)
    await service.change_orders.start(package.id, ANALYST)
    added = await service.create_designated_action(
        package.id,
        DesignatedActionCreateSchema(name="A third action", credit_allocation=10),
        ANALYST,
    )
    assert (await _state(dbsession, package.id))[1][-1] == "Not started"

    await _service(dbsession, DIRECTOR).accept_change_order(
        package.id, date(2026, 1, 15), DIRECTOR
    )

    assert (await _state(dbsession, package.id))[1] == ["Underway"] * 3
    moved = await dbsession.scalar(
        select(DesignatedActionHistory).where(
            DesignatedActionHistory.designated_action_id == added.designated_action_id,
            DesignatedActionHistory.event == EVENT_STATUS_CHANGE,
        )
    )
    assert moved.snapshot == {"package_status": "Underway"}


@pytest.mark.anyio
async def test_opening_an_underway_action_records_no_review_before_a_submission(
    client, fastapi_app, set_mock_user, dbsession
):
    """Underway is the package's status now, not a sign of review."""
    package = await _seed(dbsession, "IA-5758-OPEN", submissions=(None,))
    package.actions[0].assigned_analyst_id = 1
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)
    response = await client.put(
        fastapi_app.url_path_for(
            "mark_designated_action_under_review",
            designated_action_id=package.action_ids[0],
        )
    )
    assert response.status_code == 200, response.text
    assert (await _state(dbsession, package.id))[3] == 0


# --- Read-only once closed ----------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("step", STEPS)
async def test_a_closed_package_takes_no_comments_from_anyone(
    client, fastapi_app, set_mock_user, dbsession, step
):
    """The review, evidence, assignment, edit and change order routes are
    covered per lifecycle in test_da_activity_package_guard,
    test_package_edit_lock and test_change_orders."""
    package = await _seed(dbsession, "IA-5758-TALK")
    await _ensure_author_profile(dbsession)
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    first = await _post_comment(client, fastapi_app, package.id, "While Underway")
    assert first.status_code == 201, first.text
    comment_id = first.json()["internalCommentId"]
    assert (await _close(client, fastapi_app, package.id, step)).status_code == 200

    on_agreement = await _post_comment(client, fastapi_app, package.id, "Too late")
    on_action = await client.post(
        fastapi_app.url_path_for("create_comment"),
        json={
            "entityType": "designatedAction",
            "entityId": package.action_ids[0],
            "comment": "Too late",
        },
    )
    edited = await client.put(
        fastapi_app.url_path_for("update_comment", internal_comment_id=comment_id),
        json={"comment": "Rewritten"},
    )
    attached = await client.post(
        fastapi_app.url_path_for(
            "upload_file", parent_type="internal_comment", parent_id=comment_id
        ),
        files={"file": ("late.pdf", b"%PDF-1.4 late", "application/pdf")},
    )
    fastapi_app.middleware_stack = None
    set_mock_user(fastapi_app, BCEID_SIGNER, {"organization_id": package.org_id})
    from_organization = await client.post(
        fastapi_app.url_path_for("create_comment"),
        json={
            "entityType": "designatedAction",
            "entityId": package.action_ids[0],
            "comment": "Too late",
            "visibility": "Public",
        },
    )
    for response in (on_agreement, on_action, edited, attached, from_organization):
        assert response.status_code == 409, response.text
        assert "read-only" in response.json()["detail"]

    evidence = await client.get(
        fastapi_app.url_path_for("get_eoc", designated_action_id=package.action_ids[0])
    )
    assert evidence.status_code == 200, evidence.text
    assert evidence.json()["commentsOpen"] is False
    assert evidence.json()["canEdit"] is False

    # What was said before stays readable.
    fastapi_app.middleware_stack = None
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    thread = await client.get(
        fastapi_app.url_path_for(
            "get_comments", entity_type="initiativeAgreement", entity_id=package.id
        )
    )
    assert [c["comment"] for c in thread.json()] == ["While Underway"]


# --- One transaction ----------------------------------------------------------


async def _committed(factory, code, **kwargs):
    async with factory() as setup:
        async with setup.begin():
            package = await _seed(setup, code, **kwargs)
            return SimpleNamespace(id=package.id, action_ids=package.action_ids)


async def _purge(factory, package):
    async with factory() as cleanup:
        async with cleanup.begin():
            for model, column, ids in (
                (DesignatedActionHistory, "designated_action_id", package.action_ids),
                (DaEocSubmission, "designated_action_id", package.action_ids),
                (EvidenceRequirement, "designated_action_id", package.action_ids),
                (DesignatedAction, "designated_action_id", package.action_ids),
                (
                    InitiativeAgreementLifecycleHistory,
                    "initiative_agreement_id",
                    [package.id],
                ),
                (
                    InitiativeAgreementChangeOrder,
                    "initiative_agreement_id",
                    [package.id],
                ),
                (InitiativeAgreement, "initiative_agreement_id", [package.id]),
            ):
                await cleanup.execute(
                    delete(model).where(getattr(model, column).in_(ids))
                )


@pytest.mark.anyio
@pytest.mark.parametrize("step", STEPS + ["underway"])
async def test_a_failure_part_way_leaves_nothing_changed(
    client, fastapi_app, set_mock_user, dbsession_factory, monkeypatch, step
):
    """Each request has its own real transaction here. The agreement, its
    history and the first designated action are already written when the
    second one fails."""
    package = await _committed(
        dbsession_factory,
        "IA-5758-FAIL",
        lifecycle="Draft" if step == "underway" else "Underway",
    )
    previous = _own_transactions(fastapi_app, dbsession_factory)
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    move = ia_services.move_actions_with_package
    written = {}

    async def fail_on_the_second(db, actions, lifecycle, user, **kwargs):
        first, *_ = actions
        # Any other status, so that there is a change to lose.
        await move(db, [first], "Completed", user, **kwargs)
        written["state"] = await _state(db, package.id)
        raise RuntimeError("the second designated action failed")

    monkeypatch.setattr(ia_services, "move_actions_with_package", fail_on_the_second)
    try:
        async with dbsession_factory() as check:
            before = await _state(check, package.id)
        if step == "underway":
            response = await client.put(
                fastapi_app.url_path_for(
                    "set_agreement_underway", initiative_agreement_id=package.id
                )
            )
        else:
            response = await _close(client, fastapi_app, package.id, step)
        assert response.status_code == 500, response.text
        # The failure really was part way through ...
        assert written["state"][0] != before[0]
        assert written["state"][1] != before[1]
        assert written["state"][2:] == (before[2] + 1, before[3] + 1)
        # ... and none of it was kept.
        async with dbsession_factory() as check:
            assert await _state(check, package.id) == before
    finally:
        fastapi_app.dependency_overrides[get_async_db_session] = previous
        await _purge(dbsession_factory, package)


@pytest.mark.anyio
@pytest.mark.parametrize("step", STEPS)
async def test_an_action_being_updated_refuses_instead_of_deadlocking(
    client, fastapi_app, set_mock_user, dbsession_factory, step
):
    """An approval holds an action's row, then takes the agreement's. Closing
    takes them the other way round, so it must not wait for the action."""
    package = await _committed(dbsession_factory, "IA-5758-BUSY")
    previous = _own_transactions(fastapi_app, dbsession_factory)
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    try:
        async with dbsession_factory() as review:
            async with review.begin():
                await review.execute(
                    select(DesignatedAction.designated_action_id)
                    .where(
                        DesignatedAction.designated_action_id == package.action_ids[1]
                    )
                    .with_for_update()
                )
                busy = await asyncio.wait_for(
                    _close(client, fastapi_app, package.id, step), timeout=10
                )
        assert busy.status_code == 409, busy.text
        assert "Try again" in busy.json()["detail"]
        retried = await _close(client, fastapi_app, package.id, step)
        assert retried.status_code == 200, retried.text
    finally:
        fastapi_app.dependency_overrides[get_async_db_session] = previous
        await _purge(dbsession_factory, package)


@pytest.mark.anyio
async def test_an_assignment_racing_a_cancel_waits_and_is_refused(
    client, fastapi_app, set_mock_user, dbsession_factory
):
    package = await _committed(dbsession_factory, "IA-5758-RACE")
    previous = _own_transactions(fastapi_app, dbsession_factory)
    set_mock_user(fastapi_app, IDIR_IA_MANAGER)
    try:
        async with dbsession_factory() as closing:
            async with closing.begin():
                await _service(closing, DIRECTOR).cancel_agreement(
                    package.id, "Funding withdrawn.", DIRECTOR
                )
                assignment = asyncio.create_task(
                    client.put(
                        fastapi_app.url_path_for(
                            "assign_designated_action_analyst",
                            designated_action_id=package.action_ids[0],
                        ),
                        json={"assignedAnalystId": None},
                    )
                )
                await asyncio.sleep(1)
                assert not assignment.done()
        response = await asyncio.wait_for(assignment, timeout=10)
        assert response.status_code == 409, response.text
    finally:
        fastapi_app.dependency_overrides[get_async_db_session] = previous
        await _purge(dbsession_factory, package)


# --- Audit, counts and the migration ------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("step", STEPS)
async def test_the_audit_triggers_capture_every_change(
    client, fastapi_app, set_mock_user, dbsession, step
):
    package = await _seed(dbsession, "IA-5758-AUDIT")
    start = await dbsession.scalar(
        text("SELECT coalesce(max(audit_log_id), 0) FROM audit_log")
    )
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    assert (await _close(client, fastapi_app, package.id, step)).status_code == 200

    rows = (
        await dbsession.execute(
            text(
                "SELECT table_name, operation, new_values FROM audit_log "
                "WHERE audit_log_id > :start"
            ),
            {"start": start},
        )
    ).all()
    logged = [(row.table_name, row.operation) for row in rows]
    assert logged.count(("initiative_agreement", "UPDATE")) == 1
    assert logged.count(("initiative_agreement_lifecycle_history", "INSERT")) == 1
    assert logged.count(("designated_action", "UPDATE")) == 2
    assert logged.count(("designated_action_history", "INSERT")) == 2
    [history] = [
        row.new_values
        for row in rows
        if row.table_name == "initiative_agreement_lifecycle_history"
    ]
    assert history["reason"] == ("Funding withdrawn." if step == CANCEL else None)


@pytest.mark.anyio
@pytest.mark.parametrize("step", STEPS)
async def test_the_dashboard_counts_and_the_grid_follow(
    client, fastapi_app, set_mock_user, dbsession, step
):
    package = await _seed(dbsession, "IA-5758-COUNT")

    async def counts():
        fastapi_app.middleware_stack = None
        set_mock_user(
            fastapi_app,
            [RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT],
            {"organization_id": package.org_id},
        )
        response = await client.get(
            fastapi_app.url_path_for("get_org_initiative_agreement_counts")
        )
        assert response.status_code == 200, response.text
        return response.json()

    before = await counts()
    fastapi_app.middleware_stack = None
    set_mock_user(fastapi_app, IDIR_DIRECTOR)
    assert (await _close(client, fastapi_app, package.id, step)).status_code == 200
    listed = await client.post(
        fastapi_app.url_path_for("get_initiative_agreements"),
        json={
            **PAGINATION_BODY,
            "filters": [
                {
                    "field": "lifecycleStatus.status",
                    "filterType": "text",
                    "type": "equals",
                    "filter": OUTCOME[step][0],
                }
            ],
        },
    )
    assert "IA-5758-COUNT" in [
        row["iaCode"] for row in listed.json()["initiativeAgreements"]
    ]
    after = await counts()
    assert after["underway"] == before["underway"] - 1
    assert after["completed"] == before["completed"] + (1 if step == COMPLETE else 0)


@pytest.mark.anyio
async def test_cancel_takes_undecided_submissions_off_the_directors_list(
    client, fastapi_app, set_mock_user, dbsession
):
    """Nobody can act on them any more, so they read Cancelled in the list,
    its filter and sort, the dashboard count and every API row. Decided ones
    keep their status."""
    statuses = (
        "Submitted",
        "Recommended by analyst",
        "Recommended by manager",
        "Approved",
        "Rejected",
        None,
    )
    package = await _seed(dbsession, "IA-5758-UNDECIDED", submissions=statuses)
    submitted = await dbsession.scalar(
        select(DaEocSubmission).where(
            DaEocSubmission.designated_action_id == package.action_ids[0]
        )
    )
    dbsession.add(
        DaEocSubmissionHistory(
            da_eoc_submission_id=submitted.da_eoc_submission_id,
            event=EVENT_SUB_STATUS_CHANGE,
            sub_status="Under Review",
        )
    )
    await dbsession.flush()

    def as_user(roles, details=None):
        fastapi_app.middleware_stack = None
        set_mock_user(fastapi_app, roles, details)

    async def count():
        response = await client.get(
            fastapi_app.url_path_for("get_director_review_counts")
        )
        assert response.status_code == 200, response.text
        return response.json()["designatedActions"]

    async def listed(status=None, module_wide=False):
        response = await client.post(
            (
                fastapi_app.url_path_for("get_all_designated_actions")
                if module_wide
                else fastapi_app.url_path_for(
                    "get_designated_actions", initiative_agreement_id=package.id
                )
            ),
            json={
                "page": 1,
                "size": 200,
                "sortOrders": [{"field": "currentStatus", "direction": "asc"}],
                "filters": (
                    [
                        {
                            "field": "currentStatus",
                            "filterType": "text",
                            "type": "equals",
                            "filter": status,
                        }
                    ]
                    if status
                    else []
                ),
            },
        )
        assert response.status_code == 200, response.text
        return [
            row
            for row in response.json()["designatedActions"]
            if row["designatedActionId"] in package.action_ids
        ]

    def numbers(rows):
        return [row["actionNumber"] for row in rows]

    async def evidence(number):
        response = await client.get(
            fastapi_app.url_path_for(
                "get_eoc", designated_action_id=package.action_ids[number - 1]
            )
        )
        assert response.status_code == 200, response.text
        return response.json()

    as_user(IDIR_DIRECTOR)
    before = await count()
    for module_wide in (False, True):
        assert numbers(await listed("Recommended by manager", module_wide)) == [3]
    assert numbers(await listed("Submitted - Under Review")) == [1]
    assert (await evidence(1))["subStatus"] == "Under Review"

    assert (await _close(client, fastapi_app, package.id, CANCEL)).status_code == 200

    assert await count() == before - 1
    for module_wide in (False, True):
        for gone in (
            "Submitted - Under Review",
            "Recommended by analyst",
            "Recommended by manager",
        ):
            assert await listed(gone, module_wide) == []
        assert sorted(numbers(await listed("Cancelled", module_wide))) == [1, 2, 3, 6]
        assert numbers(await listed("Approved", module_wide)) == [4]
        assert numbers(await listed("Rejected", module_wide)) == [5]
    # Sorted by the status shown: decided ones first, then the Cancelled.
    rows = await listed()
    assert numbers(rows)[:2] == [4, 5]

    # The rows carry what the list filters on.
    for row in rows:
        assert row["currentStatus"]["status"] == "Cancelled"
        assert row["submissionStatus"] == statuses[row["actionNumber"] - 1]
        assert row["submissionSubStatus"] is None
        assert row["submissionRecommended"] is None
    shown = ["Cancelled"] * 3 + ["Approved", "Rejected", "Cancelled"]
    for number, status in enumerate(shown, start=1):
        page = await evidence(number)
        assert (page["daStatus"], page["subStatus"]) == (status, None)

    # The organization reads the same.
    as_user(BCEID_SIGNER, {"organization_id": package.org_id})
    profile = await client.get(
        fastapi_app.url_path_for(
            "get_initiative_agreement_profile", initiative_agreement_id=package.id
        )
    )
    assert profile.status_code == 200, profile.text
    assert {
        row["actionNumber"]: row["currentStatus"]["status"]
        for row in profile.json()["designatedActions"]
    } == dict(enumerate(shown, start=1))
    for number, status in enumerate(shown, start=1):
        assert (await evidence(number))["daStatus"] == status


def _run_migration(connection, direction):
    path = (
        Path(__file__).parents[2]
        / "db/migrations/versions/2026-12-23-10-00_c4e8a1f6d205.py"
    )
    spec = importlib.util.spec_from_file_location("complete_cancel_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    with Operations.context(MigrationContext.configure(connection)):
        getattr(migration, direction)()


@pytest.mark.anyio
async def test_the_migration_goes_down_and_up_again(dbsession):
    """On the real schema, inside the test's transaction."""
    connection = await dbsession.connection()

    async def lifecycle_names():
        return set(
            (
                await dbsession.execute(
                    text("SELECT status FROM initiative_agreement_lifecycle_status")
                )
            ).scalars()
        )

    async def set_actions(package, status):
        await dbsession.execute(
            text(
                "UPDATE designated_action SET current_status_id = "
                "(SELECT designated_action_status_id FROM designated_action_status "
                "WHERE status = :status) WHERE initiative_agreement_id = :id"
            ),
            {"status": status, "id": package.id},
        )

    canceled = await _seed(dbsession, "IA-5758-MIG1", lifecycle="Canceled")
    completed = await _seed(dbsession, "IA-5758-MIG2", lifecycle="Completed")
    await set_actions(completed, "Completed")
    released = await _seed(dbsession, "IA-5758-MIG3")
    in_change_order = await _seed(
        dbsession, "IA-5758-MIG4", lifecycle="Change order draft"
    )
    draft = await _seed(dbsession, "IA-5758-MIG5", lifecycle="Draft")
    reviewed = await _seed(dbsession, "IA-5758-MIG6")
    await set_actions(reviewed, "Recommended to manager")

    await connection.run_sync(_run_migration, "downgrade")
    assert "Terminated" in await lifecycle_names()
    assert "Canceled" not in await lifecycle_names()
    assert (await _state(dbsession, canceled.id))[0] == "Terminated"
    assert (await _state(dbsession, completed.id))[1] == ["Underway"] * 2
    assert not await dbsession.scalar(
        text("SELECT count(*) FROM designated_action_status WHERE status = 'Completed'")
    )
    assert not await dbsession.scalar(
        text(
            "SELECT count(*) FROM information_schema.columns WHERE column_name = "
            "'reason' AND table_name = 'initiative_agreement_lifecycle_history'"
        )
    )

    for package in (released, in_change_order, draft):
        await set_actions(package, "Not started")
    await connection.run_sync(_run_migration, "upgrade")
    assert "Canceled" in await lifecycle_names()
    assert "Terminated" not in await lifecycle_names()
    assert (await _state(dbsession, canceled.id))[0] == "Canceled"
    # Released packages' actions are brought into line, with a history row.
    for package in (released, in_change_order):
        assert (await _state(dbsession, package.id))[1::2] == (["Underway"] * 2, 2)
    assert (await _state(dbsession, draft.id))[1::2] == (["Not started"] * 2, 0)
    assert (await _state(dbsession, reviewed.id))[1::2] == (
        ["Recommended to manager"] * 2,
        0,
    )

    await connection.run_sync(_run_migration, "downgrade")
    for package in (released, in_change_order):
        assert (await _state(dbsession, package.id))[1::2] == (["Not started"] * 2, 0)
