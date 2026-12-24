"""Frozen, unseeded baseline at the verified pre-cutover head.

Revision ID: 54225e1186e5
Revises:
"""

from pathlib import Path

from alembic import op
from sqlalchemy.util import await_only

revision = "54225e1186e5"
down_revision = None
branch_labels = None
depends_on = None

ASSETS = Path(__file__).resolve().parent.parent / "baseline_assets"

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
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'lcfs')
       OR NOT pg_catalog.pg_has_role(current_user, 'lcfs', 'SET') THEN
        RAISE EXCEPTION 'Baseline requires SET ROLE privilege for the captured lcfs owner';
    END IF;
END
$$;
"""


def upgrade() -> None:
    op.execute(EMPTY_SCHEMA_GUARD)
    for asset in ("schema.sql", "data.sql"):
        sql = (ASSETS / asset).read_text(encoding="utf-8")
        if op.get_context().as_sql:
            op.execute(sql)
        else:
            await_only(op.get_bind().connection.driver_connection.execute(sql))


def downgrade() -> None:
    raise RuntimeError(
        "Baseline 54225e1186e5 cannot be downgraded; "
        "recreate a disposable local database instead"
    )
