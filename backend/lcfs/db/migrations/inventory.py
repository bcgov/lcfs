"""Read-only PostgreSQL evidence capture and strict Alembic baseline comparison."""

import argparse
import asyncio
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import asyncpg

from lcfs.settings import settings

APPLICATION_SCHEMA = """
    n.nspname <> 'information_schema' AND n.nspname !~ '^pg_'
"""

CATALOG_QUERIES = {
    "schemas": f"""
        SELECT n.nspname AS identity,
               pg_get_userbyid(n.nspowner) AS owner, n.nspacl::text AS acl,
               obj_description(n.oid, 'pg_namespace') AS comment
        FROM pg_namespace n WHERE {APPLICATION_SCHEMA}
    """,
    "views": f"""
        SELECT format('%I.%I', n.nspname, c.relname) AS identity,
               c.relkind::text AS kind, pg_get_viewdef(c.oid, false) AS definition,
               pg_get_userbyid(c.relowner) AS owner, c.relacl::text AS acl,
               c.reloptions AS options, c.relispopulated AS populated,
               obj_description(c.oid, 'pg_class') AS comment
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE {APPLICATION_SCHEMA} AND c.relkind IN ('v', 'm')
    """,
    "indexes": f"""
        SELECT format('%I.%I', n.nspname, c.relname) AS identity,
               format('%I.%I', tn.nspname, t.relname) AS relation,
               t.relkind::text AS relation_kind, pg_get_indexdef(c.oid) AS definition,
               i.indisvalid AS valid, i.indisready AS ready,
               i.indisreplident AS replica_identity, i.indisclustered AS clustered,
               pg_get_userbyid(c.relowner) AS owner,
               obj_description(c.oid, 'pg_class') AS comment
        FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid
        JOIN pg_class t ON t.oid = i.indrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        JOIN pg_namespace tn ON tn.oid = t.relnamespace
        WHERE {APPLICATION_SCHEMA} AND t.relname <> 'alembic_version'
    """,
    "functions": f"""
        SELECT format('%I.%I(%s)', n.nspname, p.proname,
                      pg_get_function_identity_arguments(p.oid)) AS identity,
               pg_get_functiondef(p.oid) AS definition,
               pg_get_userbyid(p.proowner) AS owner, p.proacl::text AS acl,
               obj_description(p.oid, 'pg_proc') AS comment
        FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE {APPLICATION_SCHEMA} AND p.prokind IN ('f', 'p')
    """,
    "triggers": f"""
        SELECT format('%I.%I.%I', n.nspname, c.relname, t.tgname) AS identity,
               pg_get_triggerdef(t.oid, false) AS definition,
               t.tgenabled::text AS enabled,
               obj_description(t.oid, 'pg_trigger') AS comment
        FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE {APPLICATION_SCHEMA} AND NOT t.tgisinternal
    """,
    "enums": f"""
        SELECT format('%I.%I', n.nspname, t.typname) AS identity,
               pg_get_userbyid(t.typowner) AS owner, t.typacl::text AS acl,
               array_agg(e.enumlabel ORDER BY e.enumsortorder) AS labels,
               obj_description(t.oid, 'pg_type') AS comment
        FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace
        JOIN pg_enum e ON e.enumtypid = t.oid
        WHERE {APPLICATION_SCHEMA}
        GROUP BY n.nspname, t.typname, t.typowner, t.typacl, t.oid
    """,
    "sequences": f"""
        SELECT format('%I.%I', n.nspname, c.relname) AS identity,
               pg_get_userbyid(c.relowner) AS owner, c.relacl::text AS acl,
               format_type(s.seqtypid, NULL) AS data_type,
               s.seqstart AS start, s.seqincrement AS increment,
               s.seqmax AS maximum, s.seqmin AS minimum,
               s.seqcache AS cache, s.seqcycle AS cycle,
               (SELECT format('%I.%I.%I', tn.nspname, tc.relname, a.attname)
                FROM pg_depend d JOIN pg_class tc ON tc.oid = d.refobjid
                JOIN pg_namespace tn ON tn.oid = tc.relnamespace
                JOIN pg_attribute a ON a.attrelid = tc.oid
                                   AND a.attnum = d.refobjsubid
                WHERE d.classid = 'pg_class'::regclass AND d.objid = c.oid
                  AND d.refclassid = 'pg_class'::regclass
                  AND d.deptype IN ('a', 'i')) AS owned_by,
               obj_description(c.oid, 'pg_class') AS comment
        FROM pg_sequence s JOIN pg_class c ON c.oid = s.seqrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE {APPLICATION_SCHEMA}
    """,
    "relation_grants": f"""
        SELECT format('%I.%I', n.nspname, c.relname) AS identity,
               c.relkind::text AS kind,
               pg_get_userbyid(c.relowner) AS owner, c.relacl::text AS acl,
               (SELECT jsonb_object_agg(a.attname, a.attacl::text)
                FROM pg_attribute a WHERE a.attrelid = c.oid
                  AND a.attnum > 0 AND NOT a.attisdropped
                  AND a.attacl IS NOT NULL)::text AS column_acls
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE {APPLICATION_SCHEMA} AND c.relkind IN ('r', 'p', 'v', 'm', 'S', 'f')
          AND c.relname <> 'alembic_version'
    """,
    "database_grants": """
        SELECT 'current_database' AS identity,
               pg_get_userbyid(datdba) AS owner, datacl::text AS acl
        FROM pg_database WHERE datname = current_database()
    """,
    "default_privileges": """
        SELECT format('%I.%s.%s', pg_get_userbyid(d.defaclrole),
                      COALESCE(n.nspname, '*'), d.defaclobjtype) AS identity,
               d.defaclacl::text AS acl
        FROM pg_default_acl d LEFT JOIN pg_namespace n ON n.oid = d.defaclnamespace
    """,
    "roles": """
        SELECT rolname AS identity, rolsuper AS superuser,
               rolinherit AS inherit, rolcreaterole AS create_role,
               rolcreatedb AS create_database, rolcanlogin AS login,
               rolreplication AS replication, rolconnlimit AS connection_limit,
               rolvaliduntil::text AS valid_until, rolbypassrls AS bypass_rls,
               rolconfig AS settings
        FROM pg_roles WHERE rolname !~ '^pg_'
    """,
    "role_memberships": """
        SELECT format('%I.%I.%I', pg_get_userbyid(roleid),
                      pg_get_userbyid(member), pg_get_userbyid(grantor)) AS identity,
               admin_option, inherit_option, set_option
        FROM pg_auth_members
        WHERE pg_get_userbyid(roleid) !~ '^pg_'
           OR pg_get_userbyid(member) !~ '^pg_'
    """,
    "database_role_settings": """
        SELECT jsonb_build_array(
                   CASE WHEN s.setrole = 0 THEN '*' ELSE pg_get_userbyid(s.setrole) END,
                   CASE WHEN s.setdatabase = 0 THEN '*' ELSE 'current_database' END
               )::text AS identity,
               s.setconfig AS settings
        FROM pg_db_role_setting s
        WHERE s.setdatabase = 0 OR s.setdatabase = (
            SELECT oid FROM pg_database WHERE datname = current_database()
        )
    """,
    "extensions": """
        SELECT e.extname AS identity, e.extversion AS version,
               n.nspname AS schema, pg_get_userbyid(e.extowner) AS owner,
               e.extrelocatable AS relocatable,
               obj_description(e.oid, 'pg_extension') AS comment
        FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace
    """,
    "dependencies": """
        SELECT DISTINCT jsonb_build_array(o.type, o.identity, r.type,
                                         r.identity, d.deptype)::text AS identity,
               o.type AS object_type, o.identity AS object,
               r.type AS referenced_type, r.identity AS referenced,
               d.deptype::text AS dependency_type
        FROM pg_depend d
        CROSS JOIN LATERAL pg_identify_object(d.classid, d.objid, d.objsubid) o
        CROSS JOIN LATERAL
            pg_identify_object(d.refclassid, d.refobjid, d.refobjsubid) r
        WHERE (o.schema <> 'information_schema' AND o.schema !~ '^pg_')
           OR (r.schema <> 'information_schema' AND r.schema !~ '^pg_')
    """,
    "view_dependencies": f"""
        SELECT DISTINCT jsonb_build_array(n.nspname, c.relname, rn.nspname,
                                         rc.relname, d.refobjsubid)::text AS identity,
               format('%I.%I', n.nspname, c.relname) AS view,
               format('%I.%I', rn.nspname, rc.relname) AS referenced,
               rc.relkind::text AS dependency_kind,
               a.attname AS referenced_column
        FROM pg_rewrite r JOIN pg_class c ON c.oid = r.ev_class
        JOIN pg_namespace n ON n.oid = c.relnamespace
        JOIN pg_depend d ON d.classid = 'pg_rewrite'::regclass AND d.objid = r.oid
        JOIN pg_class rc ON d.refclassid = 'pg_class'::regclass AND rc.oid = d.refobjid
        JOIN pg_namespace rn ON rn.oid = rc.relnamespace
        LEFT JOIN pg_attribute a ON a.attrelid = rc.oid AND a.attnum = d.refobjsubid
        WHERE {APPLICATION_SCHEMA} AND c.relkind IN ('v', 'm') AND rc.oid <> c.oid
    """,
}


def canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n"


def normalize_schema_dump(source: str) -> str:
    """Remove only random outer pg_dump wrapper keys allowed by #5776."""
    source = re.sub(r"\A((?:--[^\n]*\n|\s)*?)\\restrict \S+(?=\n)", r"\1", source)
    return re.sub(r"(?m)^\\unrestrict \S+(?=\s*\Z)", "", source)


def normalize_deparsed_arrays(source: str) -> str:
    # PostgreSQL 17 rewrites this equivalent text[] cast when parsing pg_dump SQL.
    original_pattern = (
        r"ANY \(\(ARRAY\[(?P<original>"
        r"(?:'[^']*'::character varying(?:, )?)+)"
        r"\]\)::text\[\]\)"
    )
    restored_pattern = (
        r"ANY \(ARRAY\[(?P<restored>"
        r"(?:\('[^']*'::character varying\)::text(?:, )?)+)"
        r"\]\)"
    )
    pattern = re.compile(f"(?:{original_pattern}|{restored_pattern})")

    def replace(match: re.Match[str]) -> str:
        items = re.findall(
            r"'[^']*'", match.group("original") or match.group("restored")
        )
        return "ANY (ARRAY[" + ", ".join(f"{item}::text" for item in items) + "])"

    return pattern.sub(replace, source)


def normalize_schema_for_fingerprint(source: str) -> str:
    return normalize_deparsed_arrays(normalize_schema_dump(source))


def comparable_inventory(source: str) -> str:
    inventory = json.loads(source)
    inventory["dependencies"] = {
        key: value
        for key, value in inventory.get("dependencies", {}).items()
        if value["object_type"] != "toast table"
        and not (
            value["object_type"] == "trigger"
            and value["object"].startswith('"RI_ConstraintTrigger_')
        )
    }
    inventory["view_dependencies"] = {
        canonical_json(
            [
                edge["view"],
                edge["referenced"],
                edge["referenced_column"],
                edge["dependency_kind"],
            ]
        ).strip(): edge
        for edge in inventory.get("view_dependencies", {}).values()
    }
    for view in inventory.get("views", {}).values():
        view["definition"] = normalize_deparsed_arrays(view["definition"])
    return canonical_json(inventory)


def _write_raw_difference(left: Path, right: Path, filename: str) -> None:
    old = (left / filename).read_text(encoding="utf-8")
    new = (right / filename).read_text(encoding="utf-8")
    print(
        "".join(
            difflib.unified_diff(
                old.splitlines(keepends=True),
                new.splitlines(keepends=True),
                fromfile=f"{left / filename} (raw)",
                tofile=f"{right / filename} (raw)",
            )
        ),
        end="",
    )


def compare_snapshots(
    left: Path,
    right: Path,
    schema_only: bool = False,
    allow_reviewed_normalizations: bool = False,
) -> bool:
    """Compare strictly, with explicitly opted-in reviewed catalog normalizations."""
    filenames: tuple[str, ...] = ("inventory.json", "schema.sql")
    metadata_fields = {
        "phase",
        "rows_captured",
        "selected_tables",
        "source_commit",
        "database",
        "server_version",
        "dump_version",
        "alembic_revisions",
    }
    for path in (left, right):
        try:
            metadata = json.loads((path / "metadata.json").read_text(encoding="utf-8"))
        except FileNotFoundError as error:
            raise ValueError(f"Missing capture metadata: {path}") from error
        if (
            not isinstance(metadata, dict)
            or not metadata_fields.issubset(metadata)
            or not isinstance(metadata["rows_captured"], bool)
        ):
            raise ValueError(f"Invalid or incomplete capture metadata: {path}")
        if not schema_only and not metadata["rows_captured"]:
            raise ValueError(f"Full comparison requires row evidence: {path}")
    if not schema_only:
        filenames += ("rows.json", "sequence-state.json")
    equal = True
    for filename in filenames:
        old = (left / filename).read_text(encoding="utf-8")
        new = (right / filename).read_text(encoding="utf-8")
        if filename == "schema.sql":
            old, new = normalize_schema_dump(old), normalize_schema_dump(new)
        if old != new:
            reviewed_equal = False
            if allow_reviewed_normalizations:
                reviewed_left = (left / filename).read_text(encoding="utf-8")
                reviewed_right = (right / filename).read_text(encoding="utf-8")
                if filename == "inventory.json":
                    reviewed_left = comparable_inventory(reviewed_left)
                    reviewed_right = comparable_inventory(reviewed_right)
                elif filename == "schema.sql":
                    reviewed_left = normalize_schema_for_fingerprint(reviewed_left)
                    reviewed_right = normalize_schema_for_fingerprint(reviewed_right)
                reviewed_equal = reviewed_left == reviewed_right
            if reviewed_equal:
                print(
                    f"Reviewed normalization applied to {filename}; raw differences "
                    "remain below and require explicit acceptance."
                )
                _write_raw_difference(left, right, filename)
            else:
                equal = False
                _write_raw_difference(left, right, filename)
    return equal


def snapshot_fingerprints(path: Path) -> dict[str, str]:
    """Hash comparator-equivalent catalog/schema and exact captured rows/sequences."""
    result = {}
    for filename in (
        "inventory.json",
        "schema.sql",
        "rows.json",
        "sequence-state.json",
    ):
        source = (path / filename).read_text(encoding="utf-8")
        if filename == "inventory.json":
            source = comparable_inventory(source)
        elif filename == "schema.sql":
            source = normalize_schema_for_fingerprint(source)
        result[filename] = hashlib.sha256(source.encode("utf-8")).hexdigest()
    return result


def verify_snapshot_fingerprints(path: Path, expected: dict[str, str]) -> bool:
    actual = snapshot_fingerprints(path)
    if actual == expected:
        return True
    for filename in sorted(actual.keys() | expected.keys()):
        if actual.get(filename) != expected.get(filename):
            print(
                f"{filename}: expected {expected.get(filename)}, got {actual.get(filename)}"
            )
    return False


async def capture_snapshot(
    output: Path,
    phase: str,
    source_commit: str,
    tables: tuple[str, ...] = (),
    all_tables: bool = False,
) -> None:
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite snapshot: {output}")
    if phase not in ("migrations", "initialized", "production-copy"):
        raise ValueError(f"Unknown capture phase: {phase}")
    production = phase == "production-copy"
    if production and (tables or all_tables):
        raise ValueError("Production-copy capture must not select application rows")
    if not production and (bool(tables) == all_tables):
        raise ValueError("Select either explicit migration-owned tables or all tables")
    connection = await asyncpg.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_pass,
        database=settings.db_base,
    )
    try:
        async with connection.transaction(isolation="repeatable_read", readonly=True):
            await connection.execute("SET LOCAL search_path = pg_catalog")
            await connection.execute("SET LOCAL row_security = off")
            snapshot = await connection.fetchval("SELECT pg_export_snapshot()")
            inventory: dict[str, dict[str, dict[str, object]]] = {}
            for category, query in CATALOG_QUERIES.items():
                records = await connection.fetch(query)
                inventory[category] = {
                    record["identity"]: {
                        key: value
                        for key, value in dict(record).items()
                        if key != "identity"
                    }
                    for record in sorted(records, key=lambda item: item["identity"])
                }
            relations = await connection.fetch(f"""
                SELECT format('%I.%I', n.nspname, c.relname) AS identity,
                       c.relkind::text AS kind, c.relispopulated AS populated
                FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE {APPLICATION_SCHEMA} AND c.relkind IN ('r', 'p', 'm')
                  AND c.relname <> 'alembic_version' AND NOT c.relispartition
                ORDER BY 1
                """)
            available = {
                record["identity"] for record in relations if record["kind"] != "m"
            }
            missing = set(tables) - available
            if missing:
                raise ValueError(f"Unknown migration-owned tables: {sorted(missing)}")
            rows: dict[str, list[str]] = {}
            for relation in relations if not production else []:
                identity = relation["identity"]
                if relation["kind"] == "m":
                    if not relation["populated"]:
                        continue
                elif not all_tables and identity not in tables:
                    continue
                records = await connection.fetch(
                    f"SELECT to_jsonb(t)::text FROM {identity} t"
                )
                # Keep JSON as PostgreSQL text: decoding numeric values to floats loses precision.
                rows[identity] = sorted(record[0] for record in records)
            sequence_state: dict[str, dict[str, object]] = {}
            for identity in inventory["sequences"] if not production else []:
                record = await connection.fetchrow(
                    f"SELECT last_value, is_called FROM {identity}"
                )
                sequence_state[identity] = dict(record)
            environment = os.environ.copy()
            environment["PGPASSWORD"] = settings.db_pass
            dump = await asyncio.to_thread(
                subprocess.run,
                [
                    "pg_dump",
                    "--host",
                    settings.db_host,
                    "--port",
                    str(settings.db_port),
                    "--username",
                    settings.db_user,
                    "--dbname",
                    settings.db_base,
                    "--schema-only",
                    "--exclude-table=public.alembic_version",
                    f"--snapshot={snapshot}",
                ],
                env=environment,
                check=True,
                capture_output=True,
                text=True,
            )
            metadata = {
                "phase": phase,
                "rows_captured": not production,
                "selected_tables": sorted(available if all_tables else tables),
                "source_commit": source_commit,
                "database": settings.db_base,
                "server_version": await connection.fetchval("SHOW server_version"),
                "dump_version": (
                    await asyncio.to_thread(
                        subprocess.run,
                        ["pg_dump", "--version"],
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                ).stdout.strip(),
                "alembic_revisions": (
                    sorted(
                        record[0]
                        for record in await connection.fetch(
                            "SELECT version_num FROM public.alembic_version"
                        )
                    )
                    if await connection.fetchval(
                        "SELECT to_regclass('public.alembic_version') IS NOT NULL"
                    )
                    else []
                ),
            }
            # Exclusive creation also protects against a concurrent capture of the same path.
            output.mkdir(parents=True, mode=0o700)
            for filename, value in (
                ("inventory.json", inventory),
                ("rows.json", rows),
                ("sequence-state.json", sequence_state),
                ("schema.sql", dump.stdout),
                ("metadata.json", canonical_json(metadata)),
            ):
                with (output / filename).open("x", encoding="utf-8") as stream:
                    stream.write(
                        value if isinstance(value, str) else canonical_json(value)
                    )
                (output / filename).chmod(0o600)
    finally:
        await connection.close()
    print(f"Captured {phase} database into {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("capture")
    capture.add_argument("--output", type=Path, required=True)
    capture.add_argument(
        "--phase",
        choices=("migrations", "initialized", "production-copy"),
        required=True,
    )
    capture.add_argument("--source-commit", required=True)
    selection = capture.add_mutually_exclusive_group()
    selection.add_argument("--table", action="append", default=[])
    selection.add_argument("--all-tables", action="store_true")
    compare = commands.add_parser("compare")
    compare.add_argument("left", type=Path)
    compare.add_argument("right", type=Path)
    compare.add_argument("--schema-only", action="store_true")
    compare.add_argument(
        "--allow-reviewed-normalizations",
        action="store_true",
        help=(
            "Allow documented #5773 catalog/deparser normalizations; raw differences "
            "are still emitted and require explicit acceptance"
        ),
    )
    fingerprint = commands.add_parser("fingerprint")
    fingerprint.add_argument("snapshot", type=Path)
    verify = commands.add_parser("verify-fingerprint")
    verify.add_argument("snapshot", type=Path)
    verify.add_argument("expected", type=Path)
    args = parser.parse_args()
    if args.command == "capture":
        try:
            asyncio.run(
                capture_snapshot(
                    args.output,
                    args.phase,
                    args.source_commit,
                    tuple(args.table),
                    args.all_tables,
                )
            )
        except subprocess.CalledProcessError as error:
            print(error.stdout or "", end="", file=sys.stderr)
            print(error.stderr or "", end="", file=sys.stderr)
            raise SystemExit(error.returncode) from error
    elif args.command == "compare":
        if not compare_snapshots(
            args.left,
            args.right,
            args.schema_only,
            args.allow_reviewed_normalizations,
        ):
            raise SystemExit(1)
    elif args.command == "fingerprint":
        print(canonical_json(snapshot_fingerprints(args.snapshot)), end="")
    elif args.command == "verify-fingerprint":
        expected = json.loads(args.expected.read_text(encoding="utf-8"))
        if not verify_snapshot_fingerprints(args.snapshot, expected):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
