"""Focused integration checks for the explicit disposable-database reset CLI."""

import asyncio
import os
from pathlib import Path
import re
import subprocess

import asyncpg
import pytest

from lcfs.settings import settings

SCRIPT = Path(__file__).resolve().parents[3] / "migrate.sh"
TEST_DB = os.getenv("LCFS_RESET_TEST_DB")
pytestmark = pytest.mark.skipif(
    not TEST_DB, reason="Requires an explicitly named isolated Docker test database"
)


def run_cli(
    *args,
    db_name=None,
    fail_seed=False,
    fail_upgrade=False,
    environment="dev",
    db_host=None,
):
    env = os.environ.copy()
    env.update(
        LCFS_DB_BASE=db_name or TEST_DB,
        LCFS_DB_HOST=db_host or settings.db_host,
        LCFS_TEST_FAIL_SEED="1" if fail_seed else "0",
        LCFS_TEST_FAIL_UPGRADE="1" if fail_upgrade else "0",
    )
    if environment is None:
        env.pop("APP_ENVIRONMENT", None)
    else:
        env["APP_ENVIRONMENT"] = environment
    return subprocess.run(
        [
            "bash",
            "-c",
            """poetry() {
                if [[ "$1" == install ]]; then return 0; fi
                if [[ "$1 $2" == "run alembic" ]]; then
                    echo "MOCK UPGRADE $3 $4"
                    [[ "$LCFS_TEST_FAIL_UPGRADE" != 1 ]]
                    return
                fi
                if [[ "$1 $2" == "run python" && "$3" != "-" ]]; then
                    echo "MOCK SEED"
                    [[ "$LCFS_TEST_FAIL_SEED" != 1 ]]
                    return
                fi
                if [[ "$1 $2 $3" == "run python -" ]]; then
                    shift 2
                    command python "$@"
                    return
                fi
                return 99
            }
            source "$1" "${@:2}" """,
            "bash",
            str(SCRIPT),
            *args,
        ],
        cwd=SCRIPT.parent,
        env=env,
        capture_output=True,
        text=True,
    )


async def maintenance():
    return await asyncpg.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_pass,
        database="postgres",
    )


@pytest.fixture
def disposable_db():
    assert re.fullmatch(r"lcfs_dev_[a-z0-9_]+", TEST_DB)

    async def create():
        connection = await maintenance()
        try:
            assert not await connection.fetchval(
                "SELECT 1 FROM pg_database WHERE datname = $1", TEST_DB
            ), f"{TEST_DB} already exists; refusing to touch it"
            await connection.execute(f'CREATE DATABASE "{TEST_DB}"')
        finally:
            await connection.close()
        database = await asyncpg.connect(
            host=settings.db_host,
            port=settings.db_port,
            user=settings.db_user,
            password=settings.db_pass,
            database=TEST_DB,
        )
        try:
            await database.execute("CREATE TABLE reset_marker (id integer)")
        finally:
            await database.close()

    async def remove():
        connection = await maintenance()
        try:
            await connection.execute(f'DROP DATABASE "{TEST_DB}"')
        finally:
            await connection.close()

    asyncio.run(create())
    try:
        yield
    finally:
        asyncio.run(remove())


def marker_exists():
    async def check():
        connection = await asyncpg.connect(
            host=settings.db_host,
            port=settings.db_port,
            user=settings.db_user,
            password=settings.db_pass,
            database=TEST_DB,
        )
        try:
            return await connection.fetchval("SELECT to_regclass('reset_marker')")
        finally:
            await connection.close()

    return asyncio.run(check()) is not None


def test_reset_refuses_mismatch_and_non_dev(disposable_db):
    for args, options in [
        (("-s", "lcfs_dev_other"), {}),
        (("-s", TEST_DB), {"db_name": "lcfs_dev_other"}),
        (("-s", TEST_DB), {"environment": "prod"}),
        (("-s", TEST_DB), {"environment": None}),
        (("-s", TEST_DB), {"db_host": "remote.example.org"}),
        (("-s", "lcfs_production"), {"db_name": "lcfs_production"}),
        (("-s", "lcfs"), {"db_name": "lcfs"}),
    ]:
        result = run_cli(*args, **options)
        assert result.returncode != 0
        assert "Reset refused" in result.stderr
        assert marker_exists()
    assert run_cli("-s").returncode != 0
    assert run_cli("-d").returncode != 0
    assert marker_exists()


def test_reset_refuses_active_connections(disposable_db):
    async def check():
        connection = await asyncpg.connect(
            host=settings.db_host,
            port=settings.db_port,
            user=settings.db_user,
            password=settings.db_pass,
            database=TEST_DB,
        )
        try:
            result = run_cli("-s", TEST_DB)
            assert result.returncode != 0
            assert "being accessed by other users" in result.stderr
            assert "MOCK UPGRADE" not in result.stdout
        finally:
            await connection.close()

    asyncio.run(check())
    assert marker_exists()


def test_reset_recreates_then_upgrades_and_seeds(disposable_db):
    result = run_cli("-s", TEST_DB)
    assert result.returncode == 0, result.stderr
    assert not marker_exists()
    assert result.stdout.index("MOCK UPGRADE") < result.stdout.index("MOCK SEED")


def test_seed_failure_retains_recreated_database(disposable_db):
    result = run_cli("-s", TEST_DB, fail_seed=True)
    assert result.returncode != 0
    assert "Seeding failed. Database retained" in result.stderr
    assert "MOCK UPGRADE" in result.stdout
    assert not marker_exists()


def test_upgrade_failure_does_not_seed(disposable_db):
    result = run_cli("-s", TEST_DB, fail_upgrade=True)
    assert result.returncode != 0
    assert "Database upgrade failed" in result.stdout
    assert "MOCK SEED" not in result.stdout
    assert not marker_exists()
