"""Disposable PostgreSQL checks for the activated, frozen Alembic baseline."""

import json
import os
import shutil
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
REFERENCE_FINGERPRINTS = json.loads(
    (ASSETS / "reference-fingerprints.json").read_text(encoding="utf-8")
)
METABASE = Path(__file__).resolve().parents[2] / "db/sql/views/metabase.sql"
pytestmark = pytest.mark.anyio

# Approved #5773 assets, independently compared with the old-chain capture.
APPROVED_ASSET_DIGESTS = {
    "schema.sql": "fe1af48086090f385fe5e26bf99842cad50f37ea032bc0d22c8675a814a87af7",
    "data.sql": "514b61e06975f373ee2c58e59845ddb6177c6b00671cac298e692edc37e34399",
    "reference-fingerprints.json": "e1c870a91877a902b0f3289b28e90b126ae6791ab8bb1da9a9653a81f8a60287",
}


def test_frozen_assets_match_approved_digests():
    for name, expected in APPROVED_ASSET_DIGESTS.items():
        assert sha256((ASSETS / name).read_bytes()).hexdigest() == expected
    provenance = json.loads((ASSETS / "provenance.json").read_text(encoding="utf-8"))
    assert (
        provenance["reference_fingerprints_sha256"]
        == APPROVED_ASSET_DIGESTS["reference-fingerprints.json"]
    )


def alembic(
    database,
    *args,
    check=True,
    user=None,
    password=None,
    baseline_now=None,
    app_environment=None,
):
    env = {
        **os.environ,
        "LCFS_DB_HOST": settings.db_host,
        "LCFS_DB_USER": user or settings.db_user,
        "LCFS_DB_PASS": password or settings.db_pass,
        "LCFS_DB_BASE": database,
    }
    if baseline_now is not None:
        env["LCFS_BASELINE_TEST_UTC_NOW"] = baseline_now
    if app_environment is not None:
        env["APP_ENVIRONMENT"] = app_environment
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        env=env,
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


async def restore_frozen_assets(database):
    connection = await connect(database)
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


def expected_for_utc_year(restored, expected, year):
    shutil.copytree(restored, expected)
    rows_path = expected / "rows.json"
    rows = json.loads(rows_path.read_text(encoding="utf-8"))
    report_opening = rows["public.report_opening"]
    for index, encoded in enumerate(report_opening):
        row = json.loads(encoded)
        row["create_supplemental_enabled"] = row["compliance_year"] >= year
        report_opening[index] = json.dumps(row)
    rows_path.write_text(inventory.canonical_json(rows), encoding="utf-8")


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
            (True, True, "must run as the captured lcfs owner"),
        ):
            role = "baseline_role_" + uuid.uuid4().hex
            try:
                await maintenance.execute(
                    f'CREATE ROLE "{role}" LOGIN '
                    f'{"CREATEROLE" if can_create_role else "NOCREATEROLE"} '
                    f"PASSWORD '{password}'"
                )
                await admin.execute(f'GRANT USAGE, CREATE ON SCHEMA public TO "{role}"')
                if can_create_role and can_set_replication:
                    await maintenance.execute(
                        f'GRANT lcfs TO "{role}" WITH INHERIT TRUE, SET TRUE'
                    )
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
                if can_create_role and can_set_replication:
                    await maintenance.execute(f'REVOKE lcfs FROM "{role}"')
                await maintenance.execute(f'DROP ROLE IF EXISTS "{role}"')
    finally:
        await admin.close()
        await maintenance.close()


async def test_baseline_equivalence_noop_and_unsupported_downgrade(
    databases, monkeypatch, tmp_path
):
    baseline, restored = await databases(), await databases()
    await restore_frozen_assets(restored)
    await capture(monkeypatch, restored, tmp_path / "restored")
    assert inventory.verify_snapshot_fingerprints(
        tmp_path / "restored", REFERENCE_FINGERPRINTS
    )

    admin = await connect("postgres")
    try:
        await admin.execute(
            f'ALTER DATABASE "{baseline}" SET search_path TO public, pg_catalog'
        )
    finally:
        await admin.close()
    alembic(
        baseline,
        "upgrade",
        "head",
        baseline_now="2026-06-01T00:00:00+00:00",
    )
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
        for relation in ("public.alembic_version", "public.fuel_type"):
            assert (
                await connection.fetchval(
                    "SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid = $1::regclass",
                    relation,
                )
                == "lcfs"
            )
        assert (
            await connection.fetchval(
                "SELECT pg_get_userbyid(extowner) FROM pg_extension WHERE extname = 'uuid-ossp'"
            )
            == "lcfs"
        )
    finally:
        await connection.close()

    admin = await connect("postgres")
    try:
        await admin.execute(f'ALTER DATABASE "{baseline}" RESET search_path')
    finally:
        await admin.close()
    await capture(monkeypatch, baseline, tmp_path / "before")
    assert inventory.verify_snapshot_fingerprints(
        tmp_path / "before", REFERENCE_FINGERPRINTS
    )
    for baseline_now in (
        "2027-01-01T00:00:00+00:00",
        "2028-01-01T00:00:00+00:00",
    ):
        alembic(baseline, "upgrade", "head", baseline_now=baseline_now)
    await capture(monkeypatch, baseline, tmp_path / "after")
    assert inventory.compare_snapshots(tmp_path / "before", tmp_path / "after")

    failure = alembic(baseline, "downgrade", "base", check=False)
    assert failure.returncode != 0
    assert "cannot be downgraded" in failure.stderr
    await capture(monkeypatch, baseline, tmp_path / "after-downgrade")
    assert inventory.compare_snapshots(
        tmp_path / "before", tmp_path / "after-downgrade"
    )

    assert inventory.compare_snapshots(
        tmp_path / "before",
        tmp_path / "restored",
        allow_reviewed_normalizations=True,
    )


@pytest.mark.parametrize(
    ("instant", "expected_year"),
    (
        ("2018-06-01T12:00:00+00:00", 2018),
        ("2019-01-01T00:00:00+00:00", 2019),
        ("2026-06-01T12:00:00+00:00", 2026),
        ("2027-01-01T00:00:00+00:00", 2027),
        ("2026-12-31T23:30:00-07:00", 2027),
        ("2027-01-01T00:30:00+14:00", 2026),
        ("2030-12-31T23:59:59+00:00", 2030),
        ("2031-01-01T00:00:00+00:00", 2031),
    ),
)
async def test_fresh_activation_has_only_source_derived_year_difference(
    databases, monkeypatch, tmp_path, instant, expected_year
):
    restored, activated = await databases(), await databases()
    await restore_frozen_assets(restored)
    await capture(monkeypatch, restored, tmp_path / "restored")
    assert inventory.verify_snapshot_fingerprints(
        tmp_path / "restored", REFERENCE_FINGERPRINTS
    )

    alembic(activated, "upgrade", "head", baseline_now=instant)
    await capture(monkeypatch, activated, tmp_path / "activated")
    expected_for_utc_year(tmp_path / "restored", tmp_path / "expected", expected_year)
    assert inventory.compare_snapshots(
        tmp_path / "expected",
        tmp_path / "activated",
        allow_reviewed_normalizations=True,
    )

    alembic(
        activated,
        "upgrade",
        "head",
        baseline_now="2099-01-01T00:00:00+00:00",
    )
    await capture(monkeypatch, activated, tmp_path / "after-noop")
    assert inventory.compare_snapshots(tmp_path / "activated", tmp_path / "after-noop")


async def test_year_override_is_rejected_outside_disposable_environments(databases):
    database = await databases()
    failure = alembic(
        database,
        "upgrade",
        "head",
        baseline_now="2027-01-01T00:00:00+00:00",
        app_environment="production",
        check=False,
    )
    assert failure.returncode != 0
    assert "restricted to disposable development/test runs" in failure.stderr
    connection = await connect(database)
    try:
        assert not await connection.fetchval(
            "SELECT to_regclass('public.alembic_version')"
        )
        assert not await connection.fetchval("SELECT to_regclass('public.fuel_type')")
    finally:
        await connection.close()


@pytest.mark.parametrize(
    ("override", "message"),
    (
        ("not-an-instant", "must be an ISO-8601 instant"),
        ("2027-01-01T00:00:00", "must include a UTC offset"),
    ),
)
async def test_invalid_year_override_rejects_before_ddl(databases, override, message):
    database = await databases()
    failure = alembic(
        database,
        "upgrade",
        "head",
        baseline_now=override,
        check=False,
    )
    assert failure.returncode != 0
    assert message in failure.stderr
    connection = await connect(database)
    try:
        assert not await connection.fetchval(
            "SELECT to_regclass('public.alembic_version')"
        )
        assert not await connection.fetchval("SELECT to_regclass('public.fuel_type')")
    finally:
        await connection.close()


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
    instant = "2027-06-01T00:00:00+00:00"
    hidden = METABASE.with_suffix(".sql.hidden")
    METABASE.rename(hidden)
    try:
        sql = alembic(offline, "upgrade", "head", "--sql", baseline_now=instant).stdout
        alembic(online, "upgrade", "head", baseline_now=instant)
    finally:
        hidden.rename(METABASE)
    connection = await connect(offline)
    try:
        async with connection.transaction():
            await connection.execute("SET LOCAL session_replication_role = origin")
            await connection.execute(sql)
            assert (
                await connection.fetchval("SHOW session_replication_role") == "origin"
            )
            assert (
                await connection.fetchval("SELECT version_num FROM alembic_version")
                == "54225e1186e5"
            )
            assert (
                await connection.fetchval(
                    "SELECT count(*) FROM pg_views WHERE schemaname = 'public'"
                )
                == 48
            )
            assert [
                row["create_supplemental_enabled"]
                for row in await connection.fetch(
                    "SELECT create_supplemental_enabled FROM report_opening "
                    "ORDER BY compliance_year"
                )
            ] == [False] * 8 + [True] * 4
            audit_count = await connection.fetchval("SELECT count(*) FROM audit_log")
            await connection.execute("""
                UPDATE report_opening
                SET create_supplemental_enabled = true
                WHERE compliance_year = 2019
            """)
            assert await connection.fetchval("SELECT count(*) FROM audit_log") == (
                audit_count + 1
            )
    finally:
        await connection.close()
    connection = await connect(online)
    try:
        assert [
            row["create_supplemental_enabled"]
            for row in await connection.fetch(
                "SELECT create_supplemental_enabled FROM report_opening "
                "ORDER BY compliance_year"
            )
        ] == [False] * 8 + [True] * 4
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
        assert (
            await connection.fetchval(
                "SELECT name FROM public.organization WHERE organization_id = 1"
            )
            == "TFS1 Fuel Supplier"
        )
        assert (
            await connection.fetchval(
                "SELECT organization_id FROM public.compliance_report "
                "WHERE compliance_report_id = 1"
            )
            == 1
        )
        assert (
            await connection.fetchval("SELECT count(*) FROM public.vw_fuel_code_base")
            > 0
        )
    finally:
        await connection.close()
