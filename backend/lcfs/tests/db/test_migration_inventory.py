import asyncio
import json
import os
import subprocess
import sys
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import asyncpg
import pytest
from alembic import command
from alembic.config import Config

from lcfs.db.migrations import inventory


@pytest.mark.anyio
@pytest.mark.parametrize("replication_role", ["origin", "replica"])
@pytest.mark.parametrize("client_encoding", ["UTF8", "LATIN1"])
@pytest.mark.parametrize("standard_strings", ["on", "off"])
async def test_baseline_assets_leave_alembic_transaction_settings_intact(
    tmp_path, replication_role, client_encoding, standard_strings
):
    host = os.environ.get("LCFS_INVENTORY_TEST_HOST")
    if not host:
        pytest.skip("Run with docker-compose.migration-inventory.yml")

    database = "baseline_" + uuid.uuid4().hex
    admin = await asyncpg.connect(
        host=host, user="lcfs", password="inventory_test_only", database="postgres"
    )
    role_existed = await admin.fetchval(
        "SELECT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'basic_lcfs_reporting_role')"
    )
    await admin.execute(f'CREATE DATABASE "{database}"')
    tablespace = "baseline_space_" + uuid.uuid4().hex
    access_method = "baseline_heap_" + uuid.uuid4().hex
    await admin.execute(f"COPY (SELECT 1) TO PROGRAM 'mkdir -m 700 /tmp/{tablespace}'")
    await admin.execute(f"CREATE TABLESPACE {tablespace} LOCATION '/tmp/{tablespace}'")
    setup = await asyncpg.connect(
        host=host, user="lcfs", password="inventory_test_only", database=database
    )
    try:
        await setup.execute(
            f"CREATE ACCESS METHOD {access_method} TYPE TABLE HANDLER heap_tableam_handler"
        )
    finally:
        await setup.close()
    assets = Path(__file__).resolve().parents[2] / "db/migrations/baseline_assets"
    versions = tmp_path / "versions"
    versions.mkdir()
    (tmp_path / "env.py").write_text(f"""import asyncio
from alembic import context
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

async def run():
    engine = create_async_engine(context.config.get_main_option("sqlalchemy.url"))
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SET search_path TO public, pg_catalog"))
            await connection.execute(text("SET client_encoding = '{client_encoding}'"))
            await connection.execute(text("SET standard_conforming_strings = {standard_strings}"))
            await connection.execute(text("SET default_tablespace = {tablespace}"))
            await connection.execute(text("SET default_table_access_method = {access_method}"))
            await connection.commit()
            await connection.execute(text("SET LOCAL statement_timeout = '90s'"))
            await connection.execute(text("SET LOCAL client_min_messages = error"))
            await connection.execute(
                text("SELECT set_config('session_replication_role', :role, true)"),
                {{"role": {replication_role!r}}},
            )
            def migrate(sync_connection):
                context.configure(connection=sync_connection, transaction_per_migration=True)
                with context.begin_transaction():
                    context.run_migrations()
            await connection.run_sync(migrate)
            await connection.commit()
            assert (await connection.execute(text("SHOW search_path"))).scalar() == "public, pg_catalog"
            assert (await connection.execute(text("SHOW client_encoding"))).scalar() == "{client_encoding}"
            assert (await connection.execute(text("SHOW standard_conforming_strings"))).scalar() == "{standard_strings}"
            assert (await connection.execute(text("SHOW default_tablespace"))).scalar() == "{tablespace}"
            assert (await connection.execute(text("SHOW default_table_access_method"))).scalar() == "{access_method}"
    finally:
        await engine.dispose()

asyncio.run(run())
""")
    (versions / "baseline.py").write_text(f"""from pathlib import Path
from alembic import op
from sqlalchemy import text
from sqlalchemy.util.concurrency import await_only

revision = "baseline_test"
down_revision = None
branch_labels = None
depends_on = None
assets = Path({str(assets)!r})

def upgrade():
    connection = op.get_bind()
    driver = connection.connection.driver_connection
    for asset in ("schema.sql", "data.sql"):
        await_only(driver.execute((assets / asset).read_text()))
    assert connection.execute(text("SHOW search_path")).scalar() == "public, pg_catalog"
    assert connection.execute(text("SHOW statement_timeout")).scalar() == "90s"
    assert connection.execute(text("SHOW client_min_messages")).scalar() == "error"
    assert connection.execute(text("SELECT count(*) FROM compliance_period")).scalar() > 0
    assert connection.execute(text("SHOW session_replication_role")).scalar() == {replication_role!r}
    assert connection.execute(text("SHOW client_encoding")).scalar() == "{client_encoding}"
    assert connection.execute(text("SHOW standard_conforming_strings")).scalar() == "{standard_strings}"
    assert connection.execute(text("SHOW default_tablespace")).scalar() == "{tablespace}"
    assert connection.execute(text("SHOW default_table_access_method")).scalar() == "{access_method}"
    connection.execute(text("CREATE TABLE following_baseline (id integer)"))
    assert connection.execute(text("SELECT t.spcname FROM pg_class c JOIN pg_tablespace t ON t.oid = c.reltablespace WHERE c.relname = 'following_baseline'")).scalar() == "{tablespace}"
    assert connection.execute(text("SELECT a.amname FROM pg_class c JOIN pg_am a ON a.oid = c.relam WHERE c.relname = 'following_baseline'")).scalar() == "{access_method}"

def downgrade():
    raise NotImplementedError
""")
    config = Config()
    config.set_main_option("script_location", str(tmp_path))
    config.set_main_option(
        "sqlalchemy.url",
        f"postgresql+asyncpg://lcfs:inventory_test_only@{host}/{database}",
    )
    try:
        await asyncio.to_thread(command.upgrade, config, "head")
        connection = await asyncpg.connect(
            host=host, user="lcfs", password="inventory_test_only", database=database
        )
        try:
            assert (
                await connection.fetchval(
                    "SELECT version_num FROM public.alembic_version"
                )
                == "baseline_test"
            )
            assert (
                await connection.fetchval(
                    "SELECT count(*) FROM public.compliance_period"
                )
                > 0
            )
            rows = await connection.fetch(
                "SELECT to_jsonb(u)::text AS row FROM public.unit_of_measure AS u"
            )
            names = {json.loads(row["row"])["name"] for row in rows}
            assert {"MJ/m\u00b3 (15\u00b0C and 1 atm)", "gCO\u00b2e/MJ"} <= names
        finally:
            await connection.close()
    finally:
        await admin.execute(f'DROP DATABASE "{database}" WITH (FORCE)')
        await admin.execute(f"DROP TABLESPACE {tablespace}")
        await admin.execute(f"COPY (SELECT 1) TO PROGRAM 'rmdir /tmp/{tablespace}'")
        if not role_existed:
            await admin.execute("DROP ROLE IF EXISTS basic_lcfs_reporting_role")
        await admin.close()


@pytest.mark.anyio
async def test_historical_asset_restore_matches_pinned_fingerprints(
    tmp_path, monkeypatch
):
    host = os.environ.get("LCFS_INVENTORY_TEST_HOST")
    if not host:
        pytest.skip("Run with docker-compose.migration-inventory.yml")

    database = "baseline_" + uuid.uuid4().hex
    assets = Path(__file__).resolve().parents[2] / "db/migrations/baseline_assets"
    manifest = assets / "reference-fingerprints.json"
    admin = await asyncpg.connect(
        host=host, user="lcfs", password="inventory_test_only", database="postgres"
    )
    role_existed = await admin.fetchval(
        "SELECT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'basic_lcfs_reporting_role')"
    )
    database_created = False
    try:
        await admin.execute(f'CREATE DATABASE "{database}"')
        database_created = True
        connection = await asyncpg.connect(
            host=host, user="lcfs", password="inventory_test_only", database=database
        )
        try:
            async with connection.transaction():
                await connection.execute("""
                    CREATE TABLE public.alembic_version (
                        version_num varchar(32) NOT NULL,
                        CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
                    );
                    INSERT INTO public.alembic_version VALUES ('54225e1186e5');
                    """)
                await connection.execute((assets / "schema.sql").read_text())
                await connection.execute((assets / "data.sql").read_text())
        finally:
            await connection.close()

        capture = tmp_path / "historical-restore"
        monkeypatch.setattr(inventory.settings, "db_host", host)
        monkeypatch.setattr(inventory.settings, "db_pass", "inventory_test_only")
        monkeypatch.setattr(inventory.settings, "db_base", database)
        await inventory.capture_snapshot(
            capture,
            "initialized",
            "607307423f32d8ab462dac344a4089cc195b0bde",
            all_tables=True,
        )
        command_result = await asyncio.to_thread(
            subprocess.run,
            [
                sys.executable,
                "-m",
                "lcfs.db.migrations.inventory",
                "verify-fingerprint",
                str(capture),
                str(manifest),
            ],
            capture_output=True,
            text=True,
        )
        assert command_result.returncode == 0, (
            command_result.stdout + command_result.stderr
        )
    finally:
        if database_created:
            await admin.execute(f'DROP DATABASE "{database}" WITH (FORCE)')
        if not role_existed:
            await admin.execute("DROP ROLE IF EXISTS basic_lcfs_reporting_role")
        await admin.close()


def snapshot(path, *, rows=True, definition="SELECT 1"):
    path.mkdir()
    (path / "metadata.json").write_text(
        inventory.canonical_json(
            {
                "phase": "migrations" if rows else "production-copy",
                "rows_captured": rows,
                "selected_tables": [],
                "source_commit": "test-commit",
                "database": "test-database",
                "server_version": "17",
                "dump_version": "pg_dump 17",
                "alembic_revisions": [],
            }
        )
    )
    (path / "inventory.json").write_text(
        inventory.canonical_json(
            {"views": {"public.example": {"definition": definition}}}
        )
    )
    (path / "rows.json").write_text("{}\n")
    (path / "sequence-state.json").write_text("{}\n")
    (path / "schema.sql").write_text(
        f"-- PostgreSQL database dump\n\n\\restrict {path.name}\n"
        f"CREATE VIEW example AS {definition};\n\\unrestrict {path.name}\n"
    )


def test_fingerprint_preserves_exact_row_timestamps(tmp_path, capsys):
    snapshot(tmp_path / "original")
    snapshot(tmp_path / "restored")
    for side in ("original", "restored"):
        (tmp_path / side / "rows.json").write_text(
            inventory.canonical_json(
                {"public.audit_log": [{"id": 1, "created_at": "2026-12-24T19:41:53Z"}]}
            )
        )
    expected = inventory.snapshot_fingerprints(tmp_path / "original")
    assert inventory.verify_snapshot_fingerprints(tmp_path / "restored", expected)

    rows = tmp_path / "restored" / "rows.json"
    rows.write_text(
        inventory.canonical_json(
            {"public.audit_log": [{"id": 1, "created_at": "2026-12-25T19:41:53Z"}]}
        )
    )
    assert not inventory.verify_snapshot_fingerprints(tmp_path / "restored", expected)
    assert "rows.json: expected" in capsys.readouterr().out


def test_fingerprint_preserves_captured_year_dependent_flags(tmp_path):
    snapshot(tmp_path / "original")
    snapshot(tmp_path / "restored")
    for side in ("original", "restored"):
        (tmp_path / side / "rows.json").write_text(
            inventory.canonical_json(
                {
                    "public.report_opening": [
                        {"compliance_year": 2026, "create_supplemental_enabled": True}
                    ]
                }
            )
        )
    expected = inventory.snapshot_fingerprints(tmp_path / "original")
    assert inventory.verify_snapshot_fingerprints(tmp_path / "restored", expected)

    (tmp_path / "restored" / "rows.json").write_text(
        inventory.canonical_json(
            {
                "public.report_opening": [
                    {"compliance_year": 2026, "create_supplemental_enabled": False}
                ]
            }
        )
    )
    assert not inventory.verify_snapshot_fingerprints(tmp_path / "restored", expected)


@pytest.mark.parametrize(
    ("filename", "replacement"),
    [
        ("inventory.json", '{"views": {}}\n'),
        ("schema.sql", "CREATE VIEW example AS SELECT 2;\n"),
        ("sequence-state.json", '{"public.example_id_seq": {"last_value": 2}}\n'),
    ],
)
def test_fingerprint_rejects_other_reference_drift(
    tmp_path, capsys, filename, replacement
):
    snapshot(tmp_path / "original")
    snapshot(tmp_path / "restored")
    expected = inventory.snapshot_fingerprints(tmp_path / "original")
    (tmp_path / "restored" / filename).write_text(replacement)
    assert not inventory.verify_snapshot_fingerprints(tmp_path / "restored", expected)
    assert f"{filename}: expected" in capsys.readouterr().out


def test_compare_ignores_only_outer_random_restriction_keys(tmp_path):
    snapshot(tmp_path / "old")
    snapshot(tmp_path / "new")
    assert inventory.compare_snapshots(tmp_path / "old", tmp_path / "new")
    dump = (
        "-- PostgreSQL database dump\n\n\\restrict outer\n"
        "CREATE FUNCTION example() RETURNS text LANGUAGE sql AS $$\n"
        "SELECT '\n\\restrict meaningful\n\\unrestrict meaningful\n';\n"
        "$$;\nCOMMENT ON FUNCTION example() IS 'retain';\n"
        "GRANT EXECUTE ON FUNCTION example() TO reporting;\n\\unrestrict outer\n\n"
    )
    normalized = inventory.normalize_schema_dump(dump)
    assert "\\restrict outer" not in normalized
    assert "\\unrestrict outer" not in normalized
    assert "\\restrict meaningful\n\\unrestrict meaningful" in normalized
    assert "COMMENT ON FUNCTION" in normalized
    assert "GRANT EXECUTE" in normalized


def test_compare_requires_explicit_review_of_catalog_and_deparser_normalizations(
    tmp_path, capsys
):
    snapshot(tmp_path / "old")
    snapshot(tmp_path / "new")
    for side, oid, position, cast in (
        ("old", "123", 1, "ANY ((ARRAY['Draft'::character varying])::text[])"),
        ("new", "456", 7, "ANY (ARRAY[('Draft'::character varying)::text])"),
    ):
        path = tmp_path / side
        catalog = json.loads((path / "inventory.json").read_text())
        catalog["dependencies"] = {
            f"toast_{oid}": {
                "object_type": "toast table",
                "object": f"pg_toast.pg_toast_{oid}",
            },
            f"fk_{oid}": {
                "object_type": "trigger",
                "object": f'"RI_ConstraintTrigger_c_{oid}" on public.lookup',
            },
            "application": {
                "object_type": "trigger",
                "object": "audit on public.lookup",
            },
        }
        catalog["view_dependencies"] = {
            str(position): {
                "view": "public.example",
                "referenced": "public.lookup",
                "referenced_column": "status",
                "dependency_kind": "r",
            }
        }
        catalog["views"]["public.example"]["definition"] = f"SELECT {cast}"
        (path / "inventory.json").write_text(inventory.canonical_json(catalog))
        (path / "schema.sql").write_text(f"CREATE VIEW example AS SELECT {cast};\n")
    assert not inventory.compare_snapshots(tmp_path / "old", tmp_path / "new")
    assert "toast_123" in capsys.readouterr().out
    assert inventory.compare_snapshots(
        tmp_path / "old",
        tmp_path / "new",
        allow_reviewed_normalizations=True,
    )
    output = capsys.readouterr().out
    assert "Reviewed normalization applied to inventory.json" in output
    assert "toast_123" in output
    assert "Reviewed normalization applied to schema.sql" in output

    new = tmp_path / "new" / "inventory.json"
    catalog = json.loads(new.read_text())
    catalog["dependencies"]["application"]["object"] = "changed audit trigger"
    new.write_text(inventory.canonical_json(catalog))
    assert not inventory.compare_snapshots(
        tmp_path / "old",
        tmp_path / "new",
        allow_reviewed_normalizations=True,
    )


def test_deparser_normalization_handles_all_reviewed_array_items():
    original = (
        "ANY ((ARRAY['Draft'::character varying, "
        "'Recommended by analyst'::character varying])::text[])"
    )
    restored = (
        "ANY (ARRAY[('Draft'::character varying)::text, "
        "('Recommended by analyst'::character varying)::text])"
    )
    expected = "ANY (ARRAY['Draft'::text, 'Recommended by analyst'::text])"
    assert inventory.normalize_deparsed_arrays(original) == expected
    assert inventory.normalize_deparsed_arrays(restored) == expected


@pytest.mark.parametrize(
    "filename", ["inventory.json", "rows.json", "sequence-state.json", "schema.sql"]
)
def test_compare_retains_complete_differences(tmp_path, capsys, filename):
    snapshot(tmp_path / "old")
    snapshot(tmp_path / "new")
    replacement = "first difference\n" + "unchanged\n" * 20 + "last difference\n"
    if filename == "inventory.json":
        (tmp_path / "new" / filename).write_text(
            inventory.canonical_json(
                {"views": {"public.example": {"definition": replacement}}}
            )
        )
    else:
        (tmp_path / "new" / filename).write_text(replacement)
    assert not inventory.compare_snapshots(tmp_path / "old", tmp_path / "new")
    output = capsys.readouterr().out
    assert "first difference" in output and "last difference" in output


@pytest.mark.parametrize(
    "statement",
    [
        "COMMENT ON VIEW example IS 'changed';",
        "GRANT SELECT ON example TO reporting;",
        "ALTER VIEW example OWNER TO another_owner;",
        "-- Dumped from database version 17.13",
    ],
)
def test_compare_preserves_comments_ownership_permissions_and_versions(
    tmp_path, statement
):
    snapshot(tmp_path / "old")
    snapshot(tmp_path / "new")
    with (tmp_path / "new" / "schema.sql").open("a") as stream:
        stream.write(statement + "\n")
    assert not inventory.compare_snapshots(tmp_path / "old", tmp_path / "new")


def test_production_evidence_requires_schema_only_comparison(tmp_path):
    snapshot(tmp_path / "old", rows=False)
    snapshot(tmp_path / "new", rows=False)
    assert inventory.compare_snapshots(
        tmp_path / "old", tmp_path / "new", schema_only=True
    )
    with pytest.raises(ValueError, match="requires row evidence"):
        inventory.compare_snapshots(tmp_path / "old", tmp_path / "new")


def test_schema_only_comparison_rejects_missing_capture_metadata(tmp_path):
    snapshot(tmp_path / "old", rows=False)
    snapshot(tmp_path / "new", rows=False)
    (tmp_path / "new" / "metadata.json").unlink()

    with pytest.raises(ValueError, match="capture metadata"):
        inventory.compare_snapshots(
            tmp_path / "old", tmp_path / "new", schema_only=True
        )

    (tmp_path / "new" / "metadata.json").write_text(
        inventory.canonical_json({"rows_captured": False})
    )
    with pytest.raises(ValueError, match="incomplete capture metadata"):
        inventory.compare_snapshots(
            tmp_path / "old", tmp_path / "new", schema_only=True
        )


def test_cli_comparison_exits_nonzero_with_diff(tmp_path):
    snapshot(tmp_path / "old")
    snapshot(tmp_path / "new", definition="SELECT 2")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "lcfs.db.migrations.inventory",
            "compare",
            str(tmp_path / "old"),
            str(tmp_path / "new"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "-CREATE VIEW example AS SELECT 1;" in result.stdout
    assert "+CREATE VIEW example AS SELECT 2;" in result.stdout


@pytest.mark.anyio
async def test_overwrite_is_rejected_before_connecting(tmp_path, monkeypatch):
    async def connect(**options):
        pytest.fail("Existing evidence must be rejected before connecting")

    monkeypatch.setattr(inventory.asyncpg, "connect", connect)
    with pytest.raises(FileExistsError):
        await inventory.capture_snapshot(
            tmp_path, "migrations", "commit", all_tables=True
        )


@pytest.mark.anyio
@pytest.mark.parametrize(
    "phase,tables,all_tables",
    [
        ("production-copy", ("public.lookup",), False),
        ("production-copy", (), True),
        ("migrations", (), False),
        ("initialized", ("public.lookup",), True),
    ],
)
async def test_unsafe_or_ambiguous_selection_is_rejected(
    tmp_path, phase, tables, all_tables
):
    with pytest.raises(ValueError):
        await inventory.capture_snapshot(
            tmp_path / "evidence", phase, "commit", tables, all_tables
        )


@pytest.fixture
async def isolated_catalog(monkeypatch):
    host = os.environ.get("LCFS_INVENTORY_TEST_HOST")
    if not host:
        pytest.skip(
            "Run with docker-compose.migration-inventory.yml for isolated PostgreSQL tests"
        )
    admin = await asyncpg.connect(
        host=host, user="lcfs", password="inventory_test_only", database="postgres"
    )
    name = "inventory_" + uuid.uuid4().hex
    reader = name + "_reader"
    reporting = name + "_reporting"
    await admin.execute(f'CREATE DATABASE "{name}"')
    connection = await asyncpg.connect(
        host=host, user="lcfs", password="inventory_test_only", database=name
    )
    try:
        await connection.execute(f"""
            CREATE ROLE "{reader}" LOGIN PASSWORD 'inventory_test_only';
            CREATE ROLE "{reporting}";
            GRANT "{reporting}" TO "{reader}" WITH INHERIT TRUE, SET TRUE;
            CREATE TYPE public.grade AS ENUM ('second', 'first');
            CREATE TABLE public.lookup (
                id bigint GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                amount numeric, grade public.grade
            );
            INSERT INTO public.lookup(amount, grade)
                VALUES (0.123456789012345678901234567890, 'first');
            CREATE TABLE public.application_data (secret text);
            INSERT INTO public.application_data VALUES ('not reference data');
            CREATE VIEW public.example AS SELECT id, amount FROM public.lookup;
            CREATE MATERIALIZED VIEW public.cached AS SELECT id, amount FROM public.lookup;
            CREATE UNIQUE INDEX cached_id ON public.cached (id);
            CREATE MATERIALIZED VIEW public.unpopulated AS SELECT id FROM public.lookup WITH NO DATA;
            CREATE FUNCTION public.touch_lookup() RETURNS trigger
                LANGUAGE plpgsql AS $$ BEGIN RETURN NEW; END $$;
            CREATE TRIGGER touch_lookup BEFORE UPDATE ON public.lookup
                FOR EACH ROW EXECUTE FUNCTION public.touch_lookup();
            ALTER TABLE public.lookup DISABLE TRIGGER touch_lookup;
            COMMENT ON TABLE public.lookup IS 'migration reference';
            GRANT USAGE ON SCHEMA public TO "{reader}";
            GRANT SELECT ON public.lookup, public.example, public.cached TO "{reader}";
            GRANT SELECT ON SEQUENCE public.lookup_id_seq TO "{reader}";
            GRANT SELECT (secret) ON public.application_data TO "{reporting}";
            ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO "{reporting}";
        """)
        monkeypatch.setattr(inventory.settings, "db_host", host)
        monkeypatch.setattr(inventory.settings, "db_port", 5432)
        monkeypatch.setattr(inventory.settings, "db_base", name)
        monkeypatch.setattr(inventory.settings, "db_user", "lcfs")
        monkeypatch.setattr(inventory.settings, "db_pass", "inventory_test_only")
        yield connection, reader, reporting
    finally:
        await connection.close()
        await admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')
        await admin.execute(f'DROP ROLE IF EXISTS "{reader}", "{reporting}"')
        await admin.close()


async def capture(path, phase="migrations"):
    await inventory.capture_snapshot(
        path,
        phase,
        "test-commit",
        tables=("public.lookup",) if phase != "production-copy" else (),
    )
    return json.loads((path / "inventory.json").read_text())


@pytest.mark.anyio
async def test_real_catalog_precision_permissions_mvs_and_repeatability(
    isolated_catalog, tmp_path
):
    connection, reader, reporting = isolated_catalog
    catalog = await capture(tmp_path / "first")
    await capture(tmp_path / "second")
    metadata = json.loads((tmp_path / "first" / "metadata.json").read_text())
    assert metadata["rows_captured"] is True
    assert metadata["phase"] == "migrations"
    assert inventory.compare_snapshots(tmp_path / "first", tmp_path / "second")
    rows = json.loads((tmp_path / "first" / "rows.json").read_text())
    assert "0.123456789012345678901234567890" in rows["public.lookup"][0]
    assert "0.123456789012345678901234567890" in rows["public.cached"][0]
    assert "public.application_data" not in rows
    assert "public.unpopulated" not in rows
    assert catalog["views"]["public.unpopulated"]["populated"] is False
    assert catalog["indexes"]["public.cached_id"]["relation_kind"] == "m"
    assert catalog["triggers"]["public.lookup.touch_lookup"]["enabled"] == "D"
    assert catalog["enums"]["public.grade"]["labels"] == ["second", "first"]
    assert (
        catalog["sequences"]["public.lookup_id_seq"]["owned_by"] == "public.lookup.id"
    )
    assert catalog["default_privileges"]
    assert reader in catalog["roles"] and reporting in catalog["roles"]
    assert catalog["role_memberships"] and catalog["extensions"]
    assert any(
        edge["referenced"] == "public.lookup"
        for edge in catalog["view_dependencies"].values()
    )
    assert any(
        edge["object_type"] == "trigger" for edge in catalog["dependencies"].values()
    )
    assert (
        reporting
        in catalog["relation_grants"]["public.application_data"]["column_acls"]
    )
    schema = (tmp_path / "first" / "schema.sql").read_text()
    assert "COMMENT ON TABLE public.lookup" in schema and "OWNER TO lcfs" in schema
    assert "GRANT SELECT" in schema
    assert (tmp_path / "first").stat().st_mode & 0o777 == 0o700
    assert (tmp_path / "first" / "rows.json").stat().st_mode & 0o777 == 0o600
    await connection.execute("UPDATE public.lookup SET amount = 2")
    await capture(tmp_path / "stale")
    assert not inventory.compare_snapshots(tmp_path / "first", tmp_path / "stale")
    await connection.execute("REFRESH MATERIALIZED VIEW public.cached")
    await capture(tmp_path / "refreshed")
    assert not inventory.compare_snapshots(tmp_path / "stale", tmp_path / "refreshed")


@pytest.mark.anyio
async def test_real_production_mode_never_reads_rows_or_sequence_values(
    isolated_catalog, tmp_path, monkeypatch
):
    connection, reader, _ = isolated_catalog
    await connection.execute(
        f'GRANT SELECT ON ALL TABLES IN SCHEMA public TO "{reader}";'
        f'REVOKE SELECT ON SEQUENCE public.lookup_id_seq FROM "{reader}"'
    )
    monkeypatch.setattr(inventory.settings, "db_user", reader)
    catalog = await capture(tmp_path / "production", "production-copy")
    assert catalog["sequences"]["public.lookup_id_seq"]
    assert json.loads((tmp_path / "production" / "rows.json").read_text()) == {}
    assert (
        json.loads((tmp_path / "production" / "sequence-state.json").read_text()) == {}
    )
    assert "not reference data" not in "".join(
        path.read_text() for path in (tmp_path / "production").iterdir()
    )


@pytest.mark.anyio
async def test_real_sequence_state_and_trigger_drift(isolated_catalog, tmp_path):
    connection, _, _ = isolated_catalog
    await capture(tmp_path / "before")
    await connection.execute(
        "SELECT nextval('public.lookup_id_seq');"
        "ALTER TABLE public.lookup ENABLE ALWAYS TRIGGER touch_lookup"
    )
    catalog = await capture(tmp_path / "after")
    assert catalog["triggers"]["public.lookup.touch_lookup"]["enabled"] == "A"
    assert not inventory.compare_snapshots(tmp_path / "before", tmp_path / "after")
    assert json.loads((tmp_path / "after" / "sequence-state.json").read_text())[
        "public.lookup_id_seq"
    ] == {"last_value": 2, "is_called": True}


@pytest.mark.anyio
async def test_real_database_and_role_database_setting_drift(
    isolated_catalog, tmp_path
):
    connection, reader, _ = isolated_catalog
    await capture(tmp_path / "before")
    database = inventory.settings.db_base
    await connection.execute(
        f'ALTER ROLE "{reader}" IN DATABASE "{database}" SET search_path = pg_catalog;'
        f"ALTER DATABASE \"{database}\" SET statement_timeout = '45s'"
    )
    catalog = await capture(tmp_path / "after")
    settings = catalog["database_role_settings"]
    assert settings[json.dumps([reader, "current_database"])] == {
        "settings": ["search_path=pg_catalog"]
    }
    assert settings[json.dumps(["*", "current_database"])] == {
        "settings": ["statement_timeout=45s"]
    }
    assert not inventory.compare_snapshots(tmp_path / "before", tmp_path / "after")


@pytest.mark.anyio
async def test_real_rls_cannot_silently_omit_rows(
    isolated_catalog, tmp_path, monkeypatch
):
    connection, reader, _ = isolated_catalog
    await connection.execute(
        "ALTER TABLE public.lookup ENABLE ROW LEVEL SECURITY;"
        "CREATE POLICY hidden ON public.lookup FOR SELECT USING (false)"
    )
    monkeypatch.setattr(inventory.settings, "db_user", reader)
    with pytest.raises(asyncpg.InsufficientPrivilegeError, match="row-level security"):
        await capture(tmp_path / "rls")
    assert not (tmp_path / "rls").exists()


@pytest.mark.anyio
async def test_dump_failure_retains_stderr_without_creating_evidence(
    isolated_catalog, tmp_path, monkeypatch
):
    def run(command, **options):
        raise subprocess.CalledProcessError(
            1, command, output="", stderr="complete pg_dump permission failure"
        )

    monkeypatch.setattr(inventory.subprocess, "run", run)
    with pytest.raises(subprocess.CalledProcessError) as error:
        await capture(tmp_path / "failed")
    assert error.value.stderr == "complete pg_dump permission failure"
    assert not (tmp_path / "failed").exists()


@pytest.mark.anyio
async def test_real_insufficient_permissions_fail_without_evidence(
    isolated_catalog, tmp_path, monkeypatch
):
    connection, reader, _ = isolated_catalog
    await connection.execute(f'REVOKE SELECT ON public.lookup FROM "{reader}"')
    monkeypatch.setattr(inventory.settings, "db_user", reader)
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await capture(tmp_path / "denied")
    assert not (tmp_path / "denied").exists()


@pytest.mark.anyio
async def test_real_exported_snapshot_is_shared_with_dump_and_readonly(
    isolated_catalog, tmp_path, monkeypatch
):
    connection, _, _ = isolated_catalog
    original_run = inventory.subprocess.run
    original_connect = inventory.asyncpg.connect
    transaction_options = []

    class Connection:
        def __init__(self, wrapped):
            self.wrapped = wrapped

        def __getattr__(self, name):
            return getattr(self.wrapped, name)

        @asynccontextmanager
        async def transaction(self, **options):
            transaction_options.append(options)
            async with self.wrapped.transaction(**options):
                assert await self.wrapped.fetchval("SHOW transaction_read_only") == "on"
                assert (
                    await self.wrapped.fetchval("SHOW transaction_isolation")
                    == "repeatable read"
                )
                yield

    async def connect(**options):
        return Connection(await original_connect(**options))

    monkeypatch.setattr(inventory.asyncpg, "connect", connect)

    def run(command, **options):
        if "--schema-only" in command:
            snapshot_id = next(
                arg.split("=", 1)[1] for arg in command if arg.startswith("--snapshot=")
            )

            async def inspect_and_change():
                other = await asyncpg.connect(
                    host=inventory.settings.db_host,
                    user="lcfs",
                    password="inventory_test_only",
                    database=inventory.settings.db_base,
                )
                try:
                    async with other.transaction(
                        isolation="repeatable_read", readonly=True
                    ):
                        await other.execute(f"SET TRANSACTION SNAPSHOT '{snapshot_id}'")
                        assert (
                            await other.fetchval(
                                "SELECT amount::text FROM public.lookup"
                            )
                            == "0.123456789012345678901234567890"
                        )
                        with pytest.raises(asyncpg.ReadOnlySQLTransactionError):
                            await other.execute(
                                "INSERT INTO public.lookup(amount) VALUES (3)"
                            )
                    await other.execute("UPDATE public.lookup SET amount = 9")
                finally:
                    await other.close()

            asyncio.run(inspect_and_change())
        return original_run(command, **options)

    monkeypatch.setattr(inventory.subprocess, "run", run)
    await capture(tmp_path / "consistent")
    rows = json.loads((tmp_path / "consistent" / "rows.json").read_text())
    assert "0.123456789012345678901234567890" in rows["public.lookup"][0]
    assert await connection.fetchval("SELECT amount FROM public.lookup") == 9
    assert transaction_options[0] == {"isolation": "repeatable_read", "readonly": True}


@pytest.mark.anyio
async def test_real_unknown_selection_and_output_race_fail(
    isolated_catalog, tmp_path, monkeypatch
):
    with pytest.raises(ValueError, match="Unknown migration-owned"):
        await inventory.capture_snapshot(
            tmp_path / "unknown", "migrations", "commit", ("public.missing",)
        )
    output = tmp_path / "race"
    original_run = inventory.subprocess.run

    def run(command, **options):
        if "--schema-only" in command:
            output.mkdir()
            (output / "sentinel").write_text("preserved")
        return original_run(command, **options)

    monkeypatch.setattr(inventory.subprocess, "run", run)
    with pytest.raises(FileExistsError):
        await capture(output)
    assert (output / "sentinel").read_text() == "preserved"
    assert not (output / "rows.json").exists()
