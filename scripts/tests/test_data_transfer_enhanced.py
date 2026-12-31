"""Regression checks for protected imports without accessing Docker or OpenShift."""

import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


SCRIPT = (
    Path(__file__).resolve().parents[2] / "etl" / "data-transfer-enhanced.sh"
).read_text()


class ProtectedImportTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(prefix="lcfs-transfer-test-")
        self.root = Path(self.temp_dir.name)
        self.env = {
            **os.environ,
            "PATH": f"{self.root}:{os.environ['PATH']}",
            "TEST_ROOT": str(self.root),
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def install_stub(self, name, body):
        path = self.root / name
        path.write_text("#!/bin/bash\nset -e\n" + body)
        path.chmod(0o755)

    def run_restore(self, available="f", restore_status="0"):
        self.install_stub("psql", 'printf "%s\\n" "$PGAUDIT_AVAILABLE"\n')
        self.install_stub(
            "pg_restore",
            """
if [[ "$1" == "--list" ]]; then
    cat "$TEST_ROOT/archive.list"
else
    for arg in "$@"; do
        if [[ "$arg" == --use-list=* ]]; then
            cp "${arg#--use-list=}" "$TEST_ROOT/used.list"
        fi
    done
    exit "$RESTORE_STATUS"
fi
""",
        )
        self.install_stub("tee", "cat\n")
        (self.root / "archive.list").write_text(
            "4; 3079 16479 EXTENSION - pgaudit \n"
            "5; 0 0 COMMENT - EXTENSION pgaudit\t \n"
            "6; 3079 16480 EXTENSION - pgcrypto \n"
            "7; 1259 16481 TABLE public organization lcfs\n"
        )
        restore_command = SCRIPT.split("bash -e -o pipefail -c ", 1)[1]
        restore_sql = shlex.split(restore_command)[0]
        return subprocess.run(
            [
                "bash", "-e", "-o", "pipefail", "-c", restore_sql,
                "bash", "lcfs", "lcfs", str(self.root / "dump.tar"),
            ],
            env={
                **self.env,
                "PGAUDIT_AVAILABLE": available,
                "RESTORE_STATUS": restore_status,
            },
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_unavailable_pgaudit_entries_with_whitespace_are_skipped(self):
        result = self.run_restore()
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = (self.root / "used.list").read_text().splitlines()
        self.assertTrue(all(line.startswith(";") for line in lines[:2]))
        self.assertFalse(any(line.startswith(";") for line in lines[2:]))

    def test_available_pgaudit_entries_are_preserved(self):
        result = self.run_restore(available="t")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            (self.root / "used.list").read_text(),
            (self.root / "archive.list").read_text(),
        )

    def test_restore_errors_remain_fatal(self):
        result = self.run_restore(restore_status="1")
        self.assertNotEqual(result.returncode, 0)

    def run_cleanup(self, pending=True, cleanup_status=0, exit_status=1):
        cleanup_function = SCRIPT.split("cleanup_import_dumps() {", 1)[1]
        cleanup_function = cleanup_function.split(
            '\nif [[ "$direction" == "import" ]]', 1
        )[0]
        command = (
            "cleanup_import_dumps() {" + cleanup_function + """
print_error() { echo "$1" >&2; }
print_status() { echo "$1"; }
remote_exec() { return 0; }
docker() {
    printf '%s\\n' "$@" >> "$TEST_ROOT/docker.args"
    return "$CLEANUP_STATUS"
}
local_container=local-test-db
local_db_user=lcfs
db_name=lcfs
file_suffix="$TEST_ROOT/dump"
local_dump_copied=false
trap 'cleanup_import_dumps; exit $?' EXIT
exit "$EXIT_STATUS"
"""
        )
        return subprocess.run(
            ["bash", "-c", command],
            env={
                **self.env,
                "production_restore_pending": str(pending).lower(),
                "CLEANUP_STATUS": str(cleanup_status),
                "EXIT_STATUS": str(exit_status),
            },
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_failed_import_resets_only_public_schema_and_preserves_failure(self):
        result = self.run_cleanup(exit_status=7)
        self.assertEqual(result.returncode, 7, result.stderr)
        args = (self.root / "docker.args").read_text().splitlines()
        self.assertEqual(args[:3], ["exec", "local-test-db", "psql"])
        self.assertEqual(args[args.index("-d") + 1], "lcfs")
        self.assertIn("ON_ERROR_STOP=1", args)
        self.assertIn("--single-transaction", args)
        self.assertEqual(
            args[args.index("-c") + 1],
            "DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public; "
            "GRANT USAGE ON SCHEMA public TO PUBLIC;",
        )

    def test_cleanup_failure_is_reported_and_cannot_succeed(self):
        result = self.run_cleanup(cleanup_status=1, exit_status=0)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CRITICAL: Could not reset the public schema", result.stderr)

    def test_generated_anonymizer_keeps_no_originals_and_masks_kept_tables(self):
        generator = SCRIPT.split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
        source = (
            Path(__file__).resolve().parents[2] / "etl" / "anonymize_nonprod.sql"
        )
        output = self.root / "anonymize_nonprod.sql"
        result = subprocess.run(
            [sys.executable, "-", str(source), str(output)],
            input=generator,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        sql = output.read_text()
        self.assertNotIn("anonymizer_original_values", sql)
        commit = sql.index("COMMIT;")
        for statement in (
            "UPDATE compliance_report_organization_snapshot s",
            "UPDATE fuel_code\n",
            "UPDATE fuel_code_history h",
            "UPDATE fuel_production_facility",
            "UPDATE allocation_agreement",
            "DO $mask_history$",
            "DO $refresh_views$",
        ):
            self.assertIn(statement, sql)
            self.assertLess(sql.index(statement), commit, statement)

    def test_generated_anonymizer_masks_remaining_personal_data(self):
        generator = SCRIPT.split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
        source = (
            Path(__file__).resolve().parents[2] / "etl" / "anonymize_nonprod.sql"
        )
        output = self.root / "anonymize_nonprod.sql"
        result = subprocess.run(
            [sys.executable, "-", str(source), str(output)],
            input=generator,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        sql = output.read_text()

        for statement in (
            "mask_audit_username",
            "UPDATE internal_comment",
            "UPDATE transfer_comment",
            "UPDATE admin_adjustment",
            "UPDATE aggregator_issuance",
            "UPDATE charging_site",
            "UPDATE final_supply_equipment",
            "UPDATE charging_equipment",
            "UPDATE compliance_report_charging_equipment",
            "UPDATE penalty_log",
            "UPDATE document",
            "comment_search_vector",
            "bceid_business_guid = NULL",
            "DO $verify_masks$",
        ):
            self.assertIn(statement, sql)

        self.assertIn("MASKED_USER_", sql)
        self.assertIn("Comment removed for non-production use.", sql)
        self.assertIn("Notes removed for non-production use.", sql)
        self.assertIn("V0V 0V0", sql)
        self.assertIn("document-' || document_id", sql)

    def test_protected_dump_cache_uses_sanitized_v5(self):
        self.assertIn('file_suffix="${file_suffix}_sanitized_v5"', SCRIPT)

    def test_protected_dump_keeps_fuel_codes_and_lookups(self):
        dump = SCRIPT.split("excluded_tables=$(psql", 1)[1].split('")', 1)[0]
        for kept in ("fuel_code", "allocation_agreement", "pathway%", "lcjfip_%"):
            self.assertNotIn(f"\\$\\${kept}\\$\\$", dump)
        for omitted in (
            "user_login_history",
            "ci_application",
            "lcjfip_application",
            "generated_document",
        ):
            self.assertIn(f"\\$\\${omitted}\\$\\$", dump)

    def test_completed_import_does_not_reset_schema(self):
        result = self.run_cleanup(pending=False, exit_status=0)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.root / "docker.args").exists())


if __name__ == "__main__":
    unittest.main()
