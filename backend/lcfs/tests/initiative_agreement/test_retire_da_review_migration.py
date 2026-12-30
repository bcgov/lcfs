"""The migration that retires the designated action review statuses (#5760).

It runs on this test's own connection, so everything rolls back with it.
"""

import importlib.util
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import select, text

import lcfs
from lcfs.db.models.initiative_agreement.DaEocSubmission import DaEocSubmission
from lcfs.db.models.initiative_agreement.DesignatedAction import DesignatedAction
from lcfs.db.models.initiative_agreement.DesignatedActionHistory import (
    DesignatedActionHistory,
)
from lcfs.db.models.initiative_agreement.DesignatedActionStatus import (
    DesignatedActionStatus,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementLifecycleStatus import (
    InitiativeAgreementLifecycleStatus,
)
from lcfs.scripts import da_eoc_review_status_backfill as backfill
from lcfs.tests.initiative_agreement.test_designated_action_workflow import _seed_da
from lcfs.db.models.initiative_agreement import InitiativeAgreement

TABLES = ("evidence_submission", "evidence_submission_status")
REVIEW_STEPS = (
    "Submission received",
    "Information requested",
    "Recommended to manager",
    "Not recommended",
    "Recommended to director",
    "Returned",
)


def _run(connection, direction):
    path = (
        Path(lcfs.__file__).parent
        / "db/migrations/versions/2026-12-23-14-00_f1a6c93b7d28.py"
    )
    spec = importlib.util.spec_from_file_location("retire_da_review", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    with Operations.context(MigrationContext.configure(connection)):
        getattr(migration, direction)()


async def migrate(dbsession, direction):
    await dbsession.flush()
    connection = await dbsession.connection()
    await connection.run_sync(_run, direction)
    dbsession.expire_all()


async def _tables(dbsession):
    return set(
        (
            await dbsession.scalars(
                text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public' "
                    "AND tablename LIKE 'evidence_submission%'"
                )
            )
        ).all()
    )


async def _status(dbsession, action_id):
    return await dbsession.scalar(
        select(DesignatedActionStatus.status)
        .join(
            DesignatedAction,
            DesignatedAction.current_status_id
            == DesignatedActionStatus.designated_action_status_id,
        )
        .where(DesignatedAction.designated_action_id == action_id)
    )


async def _submit(dbsession, action, status):
    agreement = await dbsession.get(InitiativeAgreement, action.initiative_agreement_id)
    dbsession.add(
        DaEocSubmission(
            designated_action_id=action.designated_action_id,
            organization_id=agreement.to_organization_id,
            status=status,
        )
    )
    await dbsession.flush()


async def _set_lifecycle(dbsession, action, name):
    agreement = await dbsession.get(InitiativeAgreement, action.initiative_agreement_id)
    agreement.lifecycle_status_id = await dbsession.scalar(
        select(
            InitiativeAgreementLifecycleStatus.initiative_agreement_lifecycle_status_id
        ).where(InitiativeAgreementLifecycleStatus.status == name)
    )
    await dbsession.flush()


@pytest.mark.anyio
async def test_the_tables_are_dropped_and_come_back(dbsession):
    assert await _tables(dbsession) == set()

    await migrate(dbsession, "downgrade")
    assert await _tables(dbsession) == set(TABLES)
    seeded = await dbsession.scalars(
        text("SELECT status FROM evidence_submission_status ORDER BY display_order")
    )
    assert seeded.all() == ["Submitted", "Under review", "Accepted", "Rejected"]
    audited = await dbsession.scalars(
        text(
            "SELECT DISTINCT event_object_table FROM information_schema.triggers "
            "WHERE event_object_table LIKE 'evidence_submission%'"
        )
    )
    assert set(audited.all()) == set(TABLES)

    await migrate(dbsession, "upgrade")
    assert await _tables(dbsession) == set()


@pytest.mark.anyio
async def test_it_refuses_while_evidence_submission_holds_a_row(dbsession):
    action = await _seed_da(dbsession, "IA-26MG1", "Returned")
    action_id = action.designated_action_id
    await migrate(dbsession, "downgrade")
    await dbsession.execute(
        text(
            "INSERT INTO evidence_submission (designated_action_id, current_status_id) "
            "SELECT :action, min(evidence_submission_status_id) "
            "FROM evidence_submission_status"
        ),
        {"action": action_id},
    )

    with pytest.raises(RuntimeError, match="evidence_submission holds rows"):
        await migrate(dbsession, "upgrade")

    assert await _tables(dbsession) == set(TABLES)
    assert await dbsession.scalar(text("SELECT count(*) FROM evidence_submission")) == 1
    assert await _status(dbsession, action_id) == "Returned"


@pytest.mark.anyio
async def test_it_refuses_while_a_status_was_added(dbsession):
    await migrate(dbsession, "downgrade")
    await dbsession.execute(
        text("INSERT INTO evidence_submission_status (status) VALUES ('On paper')")
    )

    with pytest.raises(RuntimeError, match="not seeded"):
        await migrate(dbsession, "upgrade")

    assert await _tables(dbsession) == set(TABLES)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "da_status, returned_to, pending",
    [
        ("Recommended to manager", None, True),
        ("Not recommended", None, True),
        ("Recommended to director", None, True),
        ("Rejected", None, True),
        ("Returned", "RETURNED_TO_MANAGER", True),
        ("Returned", "RETURNED_TO_ANALYST", False),
        # Approved without issued credits is left to the business area.
        ("Approved", None, False),
        ("Information requested", None, False),
        ("Underway", None, False),
    ],
)
async def test_it_waits_for_the_review_backfill(
    dbsession, da_status, returned_to, pending
):
    """Refuses exactly when the #5755 script still has something to move."""
    action = await _seed_da(dbsession, "IA-26MG2", da_status)
    await _submit(dbsession, action, "Submitted")
    if returned_to:
        dbsession.add(
            DesignatedActionHistory(
                designated_action_id=action.designated_action_id,
                designated_action_group_uuid=action.group_uuid,
                event=returned_to,
                status_id=action.current_status_id,
            )
        )
        await dbsession.flush()
    action_id = action.designated_action_id
    planned = (await dbsession.execute(text(backfill.plan_query()))).all()
    assert bool(planned) is pending
    await migrate(dbsession, "downgrade")

    if not pending:
        await migrate(dbsession, "upgrade")
        assert await _status(dbsession, action_id) == "Underway"
        return
    with pytest.raises(RuntimeError, match="5755 backfill"):
        await migrate(dbsession, "upgrade")
    assert await _status(dbsession, action_id) == da_status

    for statement in backfill.patch_statements():
        await dbsession.execute(text(statement))
    await migrate(dbsession, "upgrade")
    assert await _status(dbsession, action_id) == "Underway"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "lifecycle, expected",
    [
        ("Underway", "Underway"),
        ("Change order draft", "Underway"),
        ("Completed", "Completed"),
        ("Canceled", "Cancelled"),
        ("Draft", "Not started"),
    ],
)
@pytest.mark.parametrize("da_status", REVIEW_STEPS)
async def test_review_steps_give_way_to_the_package_status_and_back(
    dbsession, da_status, lifecycle, expected
):
    action = await _seed_da(dbsession, "IA-26MG3", da_status)
    await _set_lifecycle(dbsession, action, lifecycle)
    action_id = action.designated_action_id
    await migrate(dbsession, "downgrade")

    await migrate(dbsession, "upgrade")
    assert await _status(dbsession, action_id) == expected
    history = (
        await dbsession.scalars(
            select(DesignatedActionHistory).where(
                DesignatedActionHistory.designated_action_id == action_id
            )
        )
    ).all()
    assert [entry.snapshot["from_status"] for entry in history] == [da_status]

    await migrate(dbsession, "downgrade")
    assert await _status(dbsession, action_id) == da_status
    assert not (
        await dbsession.scalars(
            select(DesignatedActionHistory).where(
                DesignatedActionHistory.designated_action_id == action_id
            )
        )
    ).all()


@pytest.mark.anyio
@pytest.mark.parametrize("decision", ["Approved", "Rejected"])
async def test_a_decision_is_kept_unless_the_submission_records_it(dbsession, decision):
    on_paper = await _seed_da(dbsession, "IA-26MG4", decision)
    submitted = await _seed_da(dbsession, "IA-26MG5", decision)
    await _submit(dbsession, submitted, decision)
    ids = (on_paper.designated_action_id, submitted.designated_action_id)
    await migrate(dbsession, "downgrade")
    await migrate(dbsession, "upgrade")
    assert [await _status(dbsession, i) for i in ids] == [decision, "Underway"]


@pytest.mark.anyio
async def test_downgrade_leaves_an_action_its_package_has_since_moved(dbsession):
    action = await _seed_da(dbsession, "IA-26MG6", "Returned")
    action_id, group = action.designated_action_id, action.group_uuid
    await migrate(dbsession, "downgrade")
    await migrate(dbsession, "upgrade")
    completed = await dbsession.scalar(
        select(DesignatedActionStatus.designated_action_status_id).where(
            DesignatedActionStatus.status == "Completed"
        )
    )
    action = await dbsession.get(DesignatedAction, action_id)
    action.current_status_id = completed
    dbsession.add(
        DesignatedActionHistory(
            designated_action_id=action_id,
            designated_action_group_uuid=group,
            event="STATUS_CHANGE",
            status_id=completed,
        )
    )
    await migrate(dbsession, "downgrade")
    assert await _status(dbsession, action_id) == "Completed"
