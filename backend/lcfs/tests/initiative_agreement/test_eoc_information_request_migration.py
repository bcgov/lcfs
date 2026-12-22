"""Downgrade of the EOC information-request migration (#5545).

notification_message and notification_channel_subscription reference
notification_type without ON DELETE CASCADE, so the downgrade must clear
their rows for the two new types before deleting the types themselves.
"""

import importlib.util
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import IntegrityError

MIGRATIONS = Path(__file__).parents[2] / "db" / "migrations" / "versions"


def _load_migration():
    spec = importlib.util.spec_from_file_location(
        "eoc_information_request_migration",
        MIGRATIONS / "2026-11-27-14-00_4aa25ba02e6f.py",
    )
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    return migration


MIGRATION = _load_migration()
NEW_TYPES = [name for name, _ in MIGRATION._NOTIFICATION_TYPES]
OTHER_TYPE = "UNRELATED_NOTIFICATION_TYPE"


def _database():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _enforce_foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys = ON")

    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE notification_type ("
                "notification_type_id INTEGER PRIMARY KEY, name TEXT NOT NULL)"
            )
        )
        for table, key in (
            (
                "notification_channel_subscription",
                "notification_channel_subscription_id",
            ),
            ("notification_message", "notification_message_id"),
        ):
            connection.execute(
                text(
                    f"CREATE TABLE {table} ({key} INTEGER PRIMARY KEY, "
                    "notification_type_id INTEGER NOT NULL "
                    "REFERENCES notification_type (notification_type_id))"
                )
            )
        for type_id, name in enumerate([*NEW_TYPES, OTHER_TYPE], start=1):
            connection.execute(
                text("INSERT INTO notification_type VALUES (:id, :name)"),
                {"id": type_id, "name": name},
            )
            for table in ("notification_channel_subscription", "notification_message"):
                connection.execute(
                    text(f"INSERT INTO {table} VALUES (:id, :id)"), {"id": type_id}
                )
    return engine


def _type_ids(connection, table):
    return sorted(
        connection.execute(text(f"SELECT notification_type_id FROM {table}")).scalars()
    )


def test_foreign_keys_block_deleting_a_subscribed_type():
    """The fixture enforces the same restriction Postgres does."""
    engine = _database()
    with engine.connect() as connection:
        connection.execute(text("DELETE FROM notification_message"))
        with pytest.raises(IntegrityError, match="FOREIGN KEY"):
            connection.execute(
                text("DELETE FROM notification_type WHERE name = :name"),
                {"name": NEW_TYPES[0]},
            )


def test_downgrade_removes_subscriptions_and_messages_before_the_types():
    engine = _database()
    with engine.begin() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            MIGRATION._remove_notification_types()

    with engine.connect() as connection:
        remaining = connection.execute(
            text("SELECT name FROM notification_type")
        ).scalars()
        assert list(remaining) == [OTHER_TYPE]
        # Only the unrelated type keeps its subscription and message.
        assert _type_ids(connection, "notification_channel_subscription") == [3]
        assert _type_ids(connection, "notification_message") == [3]
