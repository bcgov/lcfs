"""The migration behind the submission notices (#5782) and the package
status history (#5759).

It runs on this test's own connection, so everything rolls back with it.
"""

import importlib.util
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import select, text

import lcfs
from lcfs.db.models.user.Role import Role, RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.user.UserRole import UserRole
from lcfs.tests.initiative_agreement.test_initiative_agreement_api import (
    _lifecycle_status_id,
    _seed_agreement,
    _two_org_ids,
)
from lcfs.web.api.user.services import SUBMISSION_NOTIFICATIONS_BY_ROLE

DRAFT, UNDERWAY, CHANGE_ORDER = "Draft", "Underway", "Change order draft"
START = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)
EXISTING = (
    "IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_SUBMITTED",
    "IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_INFORMATION_SUBMITTED",
)
OURS = [t.value for types in SUBMISSION_NOTIFICATIONS_BY_ROLE.values() for t in types]


def _run(connection, direction):
    path = (
        Path(lcfs.__file__).parent
        / "db/migrations/versions/2026-12-24-10-00_a4d7c2e95b16.py"
    )
    spec = importlib.util.spec_from_file_location("submission_notices", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    with Operations.context(MigrationContext.configure(connection)):
        getattr(migration, direction)()


async def migrate(dbsession, direction):
    await dbsession.flush()
    connection = await dbsession.connection()
    await connection.run_sync(_run, direction)
    dbsession.expire_all()


async def _user(dbsession, username, *roles, **overrides):
    user = UserProfile(
        keycloak_email=f"{username}@gov.bc.ca",
        keycloak_username=username,
        email=f"{username}@gov.bc.ca",
        first_name=username,
        last_name="Test",
        **{"is_active": True, "organization_id": None, **overrides},
    )
    dbsession.add(user)
    await dbsession.flush()
    for role in roles:
        role_id = await dbsession.scalar(select(Role.role_id).where(Role.name == role))
        dbsession.add(UserRole(user_profile_id=user.user_profile_id, role_id=role_id))
    await dbsession.flush()
    return user.user_profile_id


# --- Notification settings ------------------------------------------------------


async def _settings(dbsession, user_id):
    rows = await dbsession.execute(
        text("""
            SELECT t.name, c.channel_name::text
              FROM notification_channel_subscription s
              JOIN notification_type t USING (notification_type_id)
              JOIN notification_channel c USING (notification_channel_id)
             WHERE s.user_profile_id = :id AND s.is_enabled
            """),
        {"id": user_id},
    )
    return sorted(tuple(row) for row in rows.all())


def _all_on(role):
    return sorted(
        (t.value, channel)
        for t in SUBMISSION_NOTIFICATIONS_BY_ROLE[role]
        for channel in ("EMAIL", "IN_APP")
    )


@pytest.mark.anyio
async def test_current_role_holders_start_with_the_notices_on(dbsession):
    await migrate(dbsession, "downgrade")
    org_id, _ = await _two_org_ids(dbsession)
    ids = {
        role: await _user(dbsession, f"mig.{role.name.lower()}", role)
        for role in SUBMISSION_NOTIFICATIONS_BY_ROLE
    }
    others = [
        await _user(dbsession, "mig.inactive", RoleEnum.IA_ANALYST, is_active=False),
        await _user(dbsession, "mig.other", RoleEnum.ANALYST),
        await _user(
            dbsession, "mig.org", RoleEnum.IA_PROPONENT, organization_id=org_id
        ),
    ]
    # One who already has a row for an existing notice keeps just that one.
    await dbsession.execute(
        text("""
            INSERT INTO notification_channel_subscription
                (is_enabled, user_profile_id, notification_type_id,
                 notification_channel_id)
            SELECT true, :id, t.notification_type_id, c.notification_channel_id
              FROM notification_type t, notification_channel c
             WHERE t.name = :name AND c.channel_name = 'EMAIL'
            """),
        {"id": ids[RoleEnum.IA_ANALYST], "name": EXISTING[0]},
    )

    await migrate(dbsession, "upgrade")

    for role, user_id in ids.items():
        assert await _settings(dbsession, user_id) == _all_on(role)
    for user_id in others:
        assert await _settings(dbsession, user_id) == []


@pytest.mark.anyio
async def test_downgrade_removes_the_new_types_and_keeps_the_old(dbsession):
    user_id = await _user(dbsession, "mig.down", RoleEnum.IA_MANAGER)
    type_ids = (
        await dbsession.execute(
            text("SELECT name, notification_type_id FROM notification_type")
        )
    ).all()
    for name, type_id in type_ids:
        if name in OURS:
            await dbsession.execute(
                text(
                    "INSERT INTO notification_message (type, message, related_transaction_id, is_read, is_warning, "
                    "is_error, is_archived, related_user_profile_id, "
                    "notification_type_id) VALUES "
                    "('Notice', '{}', 'DA1-IA1', false, false, false, false, :user, :type)"
                ),
                {"user": user_id, "type": type_id},
            )

    await migrate(dbsession, "downgrade")

    left = (
        await dbsession.execute(
            text(
                "SELECT t.name, t.role_id, count(m.*) FROM notification_type t "
                "LEFT JOIN notification_message m USING (notification_type_id) "
                "WHERE t.name = ANY(:names) GROUP BY 1, 2 ORDER BY 1"
            ),
            {"names": OURS},
        )
    ).all()
    assert [tuple(row) for row in left] == [
        (name, None, 1) for name in sorted(EXISTING)
    ]
    await migrate(dbsession, "upgrade")


# --- Matching existing history to change orders -----------------------------------


class _Agreement:
    """An agreement whose history and change orders are written by hand, as
    they stood before the migration."""

    def __init__(self, dbsession, director, analyst):
        self.db, self.director, self.analyst = dbsession, director, analyst
        self.clock = START

    async def build(self, code):
        org_id, _ = await _two_org_ids(self.db)
        agreement = await _seed_agreement(self.db, org_id, code)
        self.id = agreement.initiative_agreement_id
        await self.moved(DRAFT, self.analyst)
        await self.moved(UNDERWAY, self.director)
        return self

    async def moved(self, status, user, at=None):
        self.clock += timedelta(hours=1)
        return await self.db.scalar(
            text("""
                INSERT INTO initiative_agreement_lifecycle_history
                    (initiative_agreement_id, lifecycle_status_id,
                     user_profile_id, create_date)
                VALUES (:agreement, :status, :user, :at)
                RETURNING initiative_agreement_lifecycle_history_id
                """),
            {
                "agreement": self.id,
                "status": await _lifecycle_status_id(self.db, status),
                "user": user,
                "at": at or self.clock,
            },
        )

    async def change_order(
        self, number, status, *, closed_by=None, off_by=timedelta(0)
    ):
        """A change order with its start row, and its closing row if closed.
        Returns (change order id, start row id, closing row id)."""
        start = await self.moved(CHANGE_ORDER, self.analyst)
        column = {"Accepted": "accepted", "Discarded": "discarded"}.get(status)
        order = await self.db.scalar(
            text(f"""
                INSERT INTO initiative_agreement_change_order
                    (initiative_agreement_id, change_order_number, status,
                     origin, create_date
                     {f", {column}_by_user_id, {column}_at" if column else ""}
                     {", accepted_date" if status == "Accepted" else ""})
                VALUES (:agreement, :number, :status, 'IDIR', :at
                     {", :closer, :at" if column else ""}
                     {", '2026-12-01'" if status == "Accepted" else ""})
                RETURNING initiative_agreement_change_order_id
                """),
            {
                "agreement": self.id,
                "number": number,
                "status": status,
                "at": self.clock + off_by,
                **({"closer": closed_by or self.director} if column else {}),
            },
        )
        close = await self.moved(UNDERWAY, self.director) if column else None
        return order, start, close

    async def linked(self):
        """The rows the migration matched, as {history id: change order id}."""
        rows = await self.db.execute(
            text(
                "SELECT initiative_agreement_lifecycle_history_id, change_order_id "
                "FROM initiative_agreement_lifecycle_history "
                "WHERE initiative_agreement_id = :id AND change_order_id IS NOT NULL"
            ),
            {"id": self.id},
        )
        return dict(tuple(row) for row in rows.all())


@pytest.fixture
async def before(dbsession):
    """Agreements on the schema before the migration."""
    await migrate(dbsession, "downgrade")
    director = await _user(dbsession, "mig.hist.director", RoleEnum.DIRECTOR)
    analyst = await _user(dbsession, "mig.hist.analyst", RoleEnum.IA_ANALYST)

    async def build(code):
        return await _Agreement(dbsession, director, analyst).build(code)

    build.analyst = analyst
    return build


@pytest.mark.anyio
async def test_backfill_matches_each_change_order_to_its_two_rows(dbsession, before):
    one, two = await before("IA-26MIG1"), await before("IA-26MIG2")
    # Interleaved, so ids do not run in agreement order.
    a1 = await one.change_order(1, "Accepted")
    b1 = await two.change_order(1, "Discarded")
    a2 = await one.change_order(2, "Discarded")
    a3 = await one.change_order(3, "Draft")
    await two.moved("Completed", two.director)

    await migrate(dbsession, "upgrade")

    assert await one.linked() == {
        a1[1]: a1[0],
        a1[2]: a1[0],
        a2[1]: a2[0],
        a2[2]: a2[0],
        a3[1]: a3[0],
    }
    assert await two.linked() == {b1[1]: b1[0], b1[2]: b1[0]}


@pytest.mark.anyio
async def test_backfill_leaves_uncertain_rows_empty(dbsession, before):
    # A start row is missing, so the count no longer lines up.
    missing = await before("IA-26MIG3")
    first = await missing.change_order(1, "Accepted")
    await missing.change_order(2, "Accepted")
    await dbsession.execute(
        text(
            "DELETE FROM initiative_agreement_lifecycle_history "
            "WHERE initiative_agreement_lifecycle_history_id = :id"
        ),
        {"id": first[1]},
    )
    # Numbers that skip one.
    skipped = await before("IA-26MIG4")
    await skipped.change_order(2, "Accepted")
    # Not written together with its change order.
    apart = await before("IA-26MIG5")
    await apart.change_order(1, "Accepted", off_by=timedelta(seconds=1))
    # The next row names someone other than who closed the change order.
    other = await before("IA-26MIG6")
    order, start, _ = await other.change_order(1, "Accepted", closed_by=before.analyst)

    await migrate(dbsession, "upgrade")

    assert await missing.linked() == {}
    assert await skipped.linked() == {}
    assert await apart.linked() == {}
    # Its start is still certain; only the closing row is left empty.
    assert await other.linked() == {start: order}
