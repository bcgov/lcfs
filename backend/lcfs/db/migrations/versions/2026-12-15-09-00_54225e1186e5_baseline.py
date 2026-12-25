"""Frozen, unseeded baseline at the verified pre-cutover head.

Revision ID: 54225e1186e5
Revises:
"""

import os
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
from sqlalchemy.util import await_only

revision = "54225e1186e5"
down_revision = None
branch_labels = None
depends_on = None

ASSETS = Path(__file__).resolve().parent.parent / "baseline_assets"

TEST_UTC_NOW_ENV = "LCFS_BASELINE_TEST_UTC_NOW"

EMPTY_SCHEMA_GUARD = """
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE (n.nspname NOT IN ('information_schema', 'public')
               AND n.nspname !~ '^pg_')
           OR (n.nspname = 'public'
               AND c.relname NOT IN ('alembic_version', 'alembic_version_pkc'))
    ) OR EXISTS (
        SELECT 1 FROM pg_type t
        JOIN pg_namespace n ON n.oid = t.typnamespace
        WHERE n.nspname = 'public'
          AND NOT EXISTS (
              SELECT 1 FROM pg_class v
              JOIN pg_type vt ON vt.typrelid = v.oid
              WHERE v.relnamespace = n.oid
                AND v.relname = 'alembic_version'
                AND (t.oid = vt.oid OR t.typelem = vt.oid)
          )
    ) OR EXISTS (
        SELECT 1 FROM pg_proc p
        JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
    ) OR EXISTS (
        SELECT 1 FROM pg_namespace n
        WHERE n.nspname NOT IN ('information_schema', 'public')
          AND n.nspname !~ '^pg_'
    ) THEN
        RAISE EXCEPTION 'Baseline 54225e1186e5 requires an empty application schema';
    END IF;
    IF NOT pg_catalog.has_parameter_privilege(current_user, 'session_replication_role', 'SET') THEN
        RAISE EXCEPTION 'Baseline requires SET privilege on session_replication_role';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'basic_lcfs_reporting_role')
       AND NOT EXISTS (
           SELECT 1 FROM pg_catalog.pg_roles
           WHERE rolname = current_user AND (rolsuper OR rolcreaterole)
       ) THEN
        RAISE EXCEPTION 'Baseline requires CREATEROLE or a preprovisioned basic_lcfs_reporting_role';
    END IF;
    IF current_user <> 'lcfs' THEN
        RAISE EXCEPTION 'Baseline must run as the captured lcfs owner';
    END IF;
END
$$;
"""


def fresh_install_utc_year() -> int:
    override = os.getenv(TEST_UTC_NOW_ENV)
    if not override:
        return datetime.now(timezone.utc).year
    if os.getenv("APP_ENVIRONMENT") not in {"dev", "pytest", "test"}:
        raise RuntimeError(
            f"{TEST_UTC_NOW_ENV} is restricted to disposable development/test runs"
        )
    try:
        instant = datetime.fromisoformat(override.replace("Z", "+00:00"))
    except ValueError as error:
        raise RuntimeError(f"{TEST_UTC_NOW_ENV} must be an ISO-8601 instant") from error
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise RuntimeError(f"{TEST_UTC_NOW_ENV} must include a UTC offset")
    return instant.astimezone(timezone.utc).year


def report_opening_year_adjustment() -> str:
    year = fresh_install_utc_year()
    return f"""
-- Reproduce the old chain's year-dependent values for a fresh install only.
UPDATE public.report_opening
SET create_supplemental_enabled = (compliance_year >= {year})
WHERE create_supplemental_enabled IS DISTINCT FROM (compliance_year >= {year});
"""


def suppress_and_restore_triggers(adjustment: str) -> None:
    op.execute(
        "SELECT pg_catalog.set_config("
        "'lcfs_baseline.activation_replication_role', "
        "pg_catalog.current_setting('session_replication_role'), true)"
    )
    op.execute("SET LOCAL session_replication_role = replica")
    op.execute(adjustment)
    op.execute(
        "SELECT pg_catalog.set_config("
        "'session_replication_role', "
        "pg_catalog.current_setting('lcfs_baseline.activation_replication_role'), "
        "true)"
    )


def upgrade() -> None:
    op.execute(EMPTY_SCHEMA_GUARD)
    for asset in ("schema.sql", "data.sql"):
        sql = (ASSETS / asset).read_text(encoding="utf-8")
        if op.get_context().as_sql:
            op.execute(sql)
        else:
            await_only(op.get_bind().connection.driver_connection.execute(sql))
    adjustment = report_opening_year_adjustment()
    suppress_and_restore_triggers(adjustment)


def downgrade() -> None:
    raise RuntimeError(
        "Baseline 54225e1186e5 cannot be downgraded; "
        "recreate a disposable local database instead"
    )
