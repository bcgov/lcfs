"""Disposable PostgreSQL checks for the activated, frozen Alembic baseline."""

import os
import subprocess
import sys
import uuid
from hashlib import sha256
from pathlib import Path

import asyncpg
import pytest

from lcfs.db.migrations import inventory
from lcfs.settings import settings

ASSETS = Path(__file__).resolve().parents[2] / "db/migrations/baseline_assets"
METABASE = Path(__file__).resolve().parents[2] / "db/sql/views/metabase.sql"
pytestmark = pytest.mark.anyio

# Approved #5773 assets, independently compared with the old-chain capture.
APPROVED_ASSET_DIGESTS = {
    "schema.sql": "fe1af48086090f385fe5e26bf99842cad50f37ea032bc0d22c8675a814a87af7",
    "data.sql": "514b61e06975f373ee2c58e59845ddb6177c6b00671cac298e692edc37e34399",
}


def test_frozen_assets_match_approved_digests():
    for name, expected in APPROVED_ASSET_DIGESTS.items():
        assert sha256((ASSETS / name).read_bytes()).hexdigest() == expected


def alembic(database, *args, check=True, user=None, password=None):
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        env={
            **os.environ,
            "LCFS_DB_HOST": settings.db_host,
            "LCFS_DB_USER": user or settings.db_user,
            "LCFS_DB_PASS": password or settings.db_pass,
            "LCFS_DB_BASE": database,
        },
        capture_output=True,
        text=True,
    )
    if check:
        assert result.returncode == 0, result.stdout + result.stderr
    return result


@pytest.fixture
async def databases():
    if not os.getenv("LCFS_INVENTORY_TEST_HOST"):
        pytest.skip("Requires the pinned disposable PostgreSQL Docker service")
    admin = await asyncpg.connect(
        host=settings.db_host,
        user=settings.db_user,
        password=settings.db_pass,
        database="postgres",
    )
    names = []

    async def create():
        name = "baseline_" + uuid.uuid4().hex
        await admin.execute(f'CREATE DATABASE "{name}"')
        names.append(name)
        return name

    try:
        yield create
    finally:
        for name in names:
            await admin.execute(f'DROP DATABASE "{name}"')
        await admin.close()


async def connect(database):
    return await asyncpg.connect(
        host=settings.db_host,
        user=settings.db_user,
        password=settings.db_pass,
        database=database,
    )


async def capture(monkeypatch, database, path):
    monkeypatch.setattr(inventory.settings, "db_base", database)
    await inventory.capture_snapshot(
        path, "initialized", "607307423f32d8ab462dac344a4089cc195b0bde", all_tables=True
    )


async def test_migration_role_privileges_checked_before_baseline_ddl(databases):
    database = await databases()
    admin = await connect(database)
    maintenance = await connect("postgres")
    password = uuid.uuid4().hex
    try:
        if await maintenance.fetchval(
            "SELECT 1 FROM pg_roles WHERE rolname = 'basic_lcfs_reporting_role'"
        ):
            pytest.skip(
                "Requires a disposable server without a preprovisioned reporting role"
            )
        for can_create_role, can_set_replication, expected in (
            (True, False, "SET privilege on session_replication_role"),
            (False, True, "CREATEROLE or a preprovisioned"),
            (True, True, "SET ROLE privilege for the captured lcfs owner"),
        ):
            role = "baseline_role_" + uuid.uuid4().hex
            try:
                await maintenance.execute(
                    f'CREATE ROLE "{role}" LOGIN '
                    f'{"CREATEROLE" if can_create_role else "NOCREATEROLE"} '
                    f"PASSWORD '{password}'"
                )
                await admin.execute(f'GRANT USAGE, CREATE ON SCHEMA public TO "{role}"')
                if can_set_replication:
                    await maintenance.execute(
                        f'GRANT SET ON PARAMETER session_replication_role TO "{role}"'
                    )
                failure = alembic(
                    database,
                    "upgrade",
                    "head",
                    check=False,
                    user=role,
                    password=password,
                )
                assert failure.returncode != 0
                assert expected in failure.stderr
                assert not await admin.fetchval(
                    "SELECT to_regclass('public.alembic_version')"
                )
                assert not await admin.fetchval(
                    "SELECT to_regclass('public.fuel_type')"
                )
            finally:
                await admin.execute(
                    f'REVOKE USAGE, CREATE ON SCHEMA public FROM "{role}"'
                )
                if can_set_replication:
                    await maintenance.execute(
                        f'REVOKE SET ON PARAMETER session_replication_role FROM "{role}"'
                    )
                await maintenance.execute(f'DROP ROLE IF EXISTS "{role}"')
    finally:
        await admin.close()
        await maintenance.close()


async def test_baseline_equivalence_noop_and_unsupported_downgrade(
    databases, monkeypatch, tmp_path
):
    baseline = await databases()
    admin = await connect("postgres")
    try:
        await admin.execute(
            f'ALTER DATABASE "{baseline}" SET search_path TO public, pg_catalog'
        )
    finally:
        await admin.close()
    alembic(baseline, "upgrade", "head")
    connection = await connect(baseline)
    try:
        counts = await connection.fetchrow("""
            SELECT (SELECT count(*) FROM pg_views WHERE schemaname = 'public'),
                   (SELECT count(*) FROM pg_matviews WHERE schemaname = 'public')
        """)
        assert tuple(counts) == (48, 8)
        assert await connection.fetchval("SELECT version_num FROM alembic_version") == (
            "54225e1186e5"
        )
        assert await connection.fetchval("SHOW search_path") == "public, pg_catalog"
    finally:
        await connection.close()

    admin = await connect("postgres")
    try:
        await admin.execute(f'ALTER DATABASE "{baseline}" RESET search_path')
    finally:
        await admin.close()
    await capture(monkeypatch, baseline, tmp_path / "before")
    assert inventory.compare_snapshots(ASSETS / "reference", tmp_path / "before")
    alembic(baseline, "upgrade", "head")
    alembic(baseline, "upgrade", "head")
    await capture(monkeypatch, baseline, tmp_path / "after")
    assert inventory.compare_snapshots(tmp_path / "before", tmp_path / "after")

    failure = alembic(baseline, "downgrade", "base", check=False)
    assert failure.returncode != 0
    assert "cannot be downgraded" in failure.stderr
    await capture(monkeypatch, baseline, tmp_path / "after-downgrade")
    assert inventory.compare_snapshots(
        tmp_path / "before", tmp_path / "after-downgrade"
    )

    restored = await databases()
    connection = await connect(restored)
    try:
        async with connection.transaction():
            await connection.execute("""
                CREATE TABLE public.alembic_version (
                    version_num varchar(32) NOT NULL,
                    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
                )
            """)
            await connection.execute((ASSETS / "schema.sql").read_text())
            await connection.execute((ASSETS / "data.sql").read_text())
    finally:
        await connection.close()
    await capture(monkeypatch, restored, tmp_path / "restored")
    assert inventory.compare_snapshots(tmp_path / "before", tmp_path / "restored")


async def test_granted_migration_role_can_upgrade(databases):
    database = await databases()
    role = "baseline_role_" + uuid.uuid4().hex
    password = uuid.uuid4().hex
    maintenance = await connect("postgres")
    target = await connect(database)
    try:
        await maintenance.execute(
            f"CREATE ROLE \"{role}\" LOGIN CREATEROLE PASSWORD '{password}'"
        )
        await maintenance.execute(f'GRANT lcfs TO "{role}" WITH INHERIT TRUE, SET TRUE')
        await maintenance.execute(
            f'GRANT SET ON PARAMETER session_replication_role TO "{role}"'
        )
        await target.execute(f'GRANT USAGE, CREATE ON SCHEMA public TO "{role}"')
        await target.execute(f'GRANT CREATE ON DATABASE "{database}" TO "{role}"')
        alembic(database, "upgrade", "head", user=role, password=password)
        assert (
            await target.fetchval("SELECT version_num FROM public.alembic_version")
            == "54225e1186e5"
        )
    finally:
        await target.execute(f'REASSIGN OWNED BY "{role}" TO lcfs')
        await target.execute(f'REVOKE USAGE, CREATE ON SCHEMA public FROM "{role}"')
        await target.execute(f'REVOKE CREATE ON DATABASE "{database}" FROM "{role}"')
        await target.close()
        await maintenance.execute(
            f'REVOKE SET ON PARAMETER session_replication_role FROM "{role}"'
        )
        await maintenance.execute(f'REVOKE lcfs FROM "{role}"')
        await maintenance.execute(f'DROP ROLE "{role}"')
        await maintenance.close()


async def test_nonempty_application_schema_rejects_baseline(databases):
    database = await databases()
    connection = await connect(database)
    try:
        await connection.execute("CREATE TABLE public.existing_data (id integer)")
    finally:
        await connection.close()
    failure = alembic(database, "upgrade", "head", check=False)
    assert failure.returncode != 0
    assert "requires an empty application schema" in failure.stderr
    connection = await connect(database)
    try:
        assert await connection.fetchval("SELECT to_regclass('public.existing_data')")
        assert not await connection.fetchval("SELECT to_regclass('public.fuel_type')")
        assert not await connection.fetchval(
            "SELECT to_regclass('public.alembic_version')"
        )
        await connection.execute("""
            CREATE TABLE public.alembic_version (
                version_num varchar(32) NOT NULL,
                CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
            );
            INSERT INTO public.alembic_version VALUES ('54225e1186e5');
        """)
    finally:
        await connection.close()
    alembic(database, "upgrade", "head")
    connection = await connect(database)
    try:
        assert await connection.fetchval("SELECT to_regclass('public.existing_data')")
        assert not await connection.fetchval("SELECT to_regclass('public.fuel_type')")
    finally:
        await connection.close()


async def test_nonempty_schema_with_domain_rejects_baseline(databases):
    database = await databases()
    connection = await connect(database)
    try:
        await connection.execute("CREATE DOMAIN public.existing_domain AS text")
    finally:
        await connection.close()
    failure = alembic(database, "upgrade", "head", check=False)
    assert failure.returncode != 0
    assert "requires an empty application schema" in failure.stderr
    connection = await connect(database)
    try:
        assert await connection.fetchval("SELECT to_regtype('public.existing_domain')")
        assert not await connection.fetchval(
            "SELECT to_regclass('public.alembic_version')"
        )
    finally:
        await connection.close()


async def test_offline_sql_and_online_upgrade_without_metabase(databases):
    offline, online = await databases(), await databases()
    hidden = METABASE.with_suffix(".sql.hidden")
    METABASE.rename(hidden)
    try:
        sql = alembic(offline, "upgrade", "head", "--sql").stdout
        alembic(online, "upgrade", "head")
    finally:
        hidden.rename(METABASE)
    connection = await connect(offline)
    try:
        await connection.execute(sql)
        assert await connection.fetchval("SELECT version_num FROM alembic_version") == (
            "54225e1186e5"
        )
        assert (
            await connection.fetchval(
                "SELECT count(*) FROM pg_views WHERE schemaname = 'public'"
            )
            == 48
        )
    finally:
        await connection.close()


async def test_cypress_development_seed_and_view_path(databases):
    database = await databases()
    alembic(database, "upgrade", "head")
    env = {
        **os.environ,
        "LCFS_DB_HOST": settings.db_host,
        "LCFS_DB_USER": settings.db_user,
        "LCFS_DB_PASS": settings.db_pass,
        "LCFS_DB_BASE": database,
    }
    for script in (
        "lcfs/db/seeders/seed_database.py",
        "lcfs/db/sql/manage_views.py",
    ):
        result = subprocess.run(
            [sys.executable, script, "dev"], env=env, capture_output=True, text=True
        )
        assert result.returncode == 0, result.stdout + result.stderr
    connection = await connect(database)
    try:
        assert (
            await connection.fetchval(
                "SELECT count(*) FROM pg_views WHERE schemaname = 'public'"
            )
            == 48
        )
    finally:
        await connection.close()
