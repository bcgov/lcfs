"""Checks the three-command wrapper without touching existing Docker resources."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

LAUNCHER = Path(__file__).resolve().parents[1] / "migration-baseline.sh"


class MigrationBaselineTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(prefix="lcfs-baseline-test-")
        self.root = Path(self.temp_dir.name)
        self.bin_dir = self.root / "bin"
        self.bin_dir.mkdir()
        self.evidence = self.root / "evidence"
        self.docker_log = self.root / "docker.jsonl"
        self.install_stub(
            "git",
            """
import os, sys
if sys.argv[-2:] == ['rev-parse', 'HEAD']:
    revision_file = os.environ.get('TEST_GIT_REVISION_FILE')
    if revision_file:
        print(open(revision_file).read().strip())
    else:
        print('a' * 40)
elif 'status' in sys.argv:
    status_file = os.environ.get('TEST_GIT_STATUS_FILE')
    if status_file:
        print(open(status_file).read().strip())
    elif os.environ.get('TEST_DIRTY'):
        print(' M backend/lcfs/db/migrations/example.py')
""",
        )
        self.install_stub(
            "docker",
            """
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
with open(os.environ['TEST_DOCKER_LOG'], 'a') as stream:
    stream.write(json.dumps(args) + '\\n')
if 'build' in args and os.environ.get('TEST_CHANGE_GIT_REVISION'):
    Path(os.environ['TEST_GIT_REVISION_FILE']).write_text(
        os.environ['TEST_CHANGE_GIT_REVISION']
    )
if 'build' in args and os.environ.get('TEST_CHANGE_GIT_STATUS'):
    Path(os.environ['TEST_GIT_STATUS_FILE']).write_text(
        os.environ['TEST_CHANGE_GIT_STATUS']
    )
if 'build' in args and os.environ.get('TEST_CHANGE_AND_RESTORE_REVISION'):
    revision_path = Path(os.environ['TEST_GIT_REVISION_FILE'])
    original_revision = revision_path.read_text()
    revision_path.write_text(os.environ['TEST_CHANGE_AND_RESTORE_REVISION'])
    revision_path.write_text(original_revision)
failure = os.environ.get('TEST_FAIL')
if failure and failure in args:
    print('complete failure output: ' + failure, file=sys.stderr)
    raise SystemExit(9)
if 'capture' in args:
    assert args[args.index('--user') + 1] == f'{os.getuid()}:{os.getgid()}'
    mount = args[args.index('-v') + 1].removesuffix(':/evidence')
    output = args[args.index('--output') + 1].removeprefix('/evidence/')
    target = Path(mount) / output
    target.mkdir(mode=0o700)
    for name in ['metadata.json', 'inventory.json', 'rows.json', 'sequence-state.json', 'schema.sql']:
        (target / name).write_text('{}\\n')
        (target / name).chmod(0o600)
if 'compare' in args:
    result = int(os.environ.get('TEST_COMPARE_RESULT', '0'))
    if result:
        print('--- before\\n+++ after\\n-complete old row\\n+complete new row')
        print('comparison diagnostic', file=sys.stderr)
    raise SystemExit(result)
""",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def install_stub(self, name, source):
        path = self.bin_dir / name
        path.write_text(f"#!{sys.executable}\n" + source)
        path.chmod(0o755)

    def run_wrapper(self, action, *, default_directory=False, **overrides):
        environment = os.environ.copy()
        environment.update(
            PATH=f"{self.bin_dir}:{environment['PATH']}",
            XDG_STATE_HOME=str(self.root / "state"),
            TEST_DOCKER_LOG=str(self.docker_log),
            LCFS_DB_HOST="must-not-use-live-host",
            LCFS_DB_BASE="must-not-use-live-database",
            **overrides,
        )
        args = [action]
        if not default_directory:
            args.append(str(self.evidence))
        return subprocess.run(
            ["bash", str(LAUNCHER), *args],
            capture_output=True,
            text=True,
            env=environment,
            timeout=30,
        )

    def docker_calls(self):
        if not self.docker_log.exists():
            return []
        return [json.loads(line) for line in self.docker_log.read_text().splitlines()]

    def prepare_captures(self):
        for phase in ("before", "after"):
            path = self.evidence / phase
            path.mkdir(parents=True)
            for name in (
                "metadata.json",
                "inventory.json",
                "rows.json",
                "sequence-state.json",
                "schema.sql",
            ):
                (path / name).write_text("{}\n")

    def test_before_builds_initializes_captures_and_cleans_up(self):
        result = self.run_wrapper("before", TEST_DIRTY="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.docker_calls()
        self.assertTrue(any("build" in call for call in calls))
        self.assertTrue(any("createdb" in call for call in calls))
        self.assertTrue(any("upgrade" in call for call in calls))
        self.assertTrue(any("lcfs/db/sql/manage_views.py" in call for call in calls))
        capture = next(call for call in calls if "capture" in call)
        self.assertIn("initialized", capture)
        self.assertIn("a" * 40 + "-dirty", capture)
        self.assertIn("marked dirty", result.stderr)
        self.assertIn("LCFS_DB_HOST=inventory-db", capture)
        self.assertIn("LCFS_DB_BASE=baseline_check", capture)
        self.assertEqual(
            capture[capture.index("--user") + 1], f"{os.getuid()}:{os.getgid()}"
        )
        self.assertNotIn("must-not-use-live-host", capture)
        self.assertIn("--all-tables", capture)
        self.assertIn("down", calls[-1])
        self.assertTrue((self.evidence / "before" / "schema.sql").exists())
        self.assertEqual((self.evidence / "before").stat().st_uid, os.getuid())
        self.assertEqual((self.evidence / "before").stat().st_mode & 0o777, 0o700)
        self.assertTrue(os.access(self.evidence / "before" / "schema.sql", os.R_OK))
        self.assertFalse(any("seed_database" in " ".join(call) for call in calls))

    def test_after_does_not_initialize_views_or_seed(self):
        result = self.run_wrapper("after")
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.docker_calls()
        self.assertTrue(any("upgrade" in call for call in calls))
        self.assertFalse(any("manage_views.py" in " ".join(call) for call in calls))
        capture = next(call for call in calls if "capture" in call)
        self.assertIn("migrations", capture)
        self.assertIn("/evidence/after", capture)
        self.assertIn("down", calls[-1])

    def test_build_aborts_if_source_revision_changes(self):
        revision_file = self.root / "revision"
        revision_file.write_text("a" * 40)
        result = self.run_wrapper(
            "before",
            TEST_GIT_REVISION_FILE=str(revision_file),
            TEST_CHANGE_GIT_REVISION="b" * 40,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Source changed while building", result.stderr)
        calls = self.docker_calls()
        self.assertTrue(any("build" in call for call in calls))
        self.assertFalse(any("createdb" in call for call in calls))
        self.assertFalse(any("capture" in call for call in calls))
        self.assertIn("down", calls[-1])

    def test_build_aborts_if_worktree_status_changes(self):
        status_file = self.root / "status"
        status_file.write_text("")
        result = self.run_wrapper(
            "after",
            TEST_GIT_STATUS_FILE=str(status_file),
            TEST_CHANGE_GIT_STATUS=" M backend/lcfs/db/migrations/example.py",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Source changed while building", result.stderr)
        calls = self.docker_calls()
        self.assertFalse(any("createdb" in call for call in calls))
        self.assertFalse(any("capture" in call for call in calls))
        self.assertIn("down", calls[-1])

    def test_build_change_and_restore_during_build_is_not_detected(self):
        # Characterization test for the documented residual limitation: the
        # wrapper compares revision/status endpoints around the build, so a
        # change restored before the recheck escapes detection (see README).
        revision_file = self.root / "revision"
        revision_file.write_text("a" * 40)
        result = self.run_wrapper(
            "before",
            TEST_GIT_REVISION_FILE=str(revision_file),
            TEST_CHANGE_AND_RESTORE_REVISION="b" * 40,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.docker_calls()
        capture = next(call for call in calls if "capture" in call)
        self.assertIn("a" * 40, capture)

    def test_readme_describes_endpoint_only_provenance_check(self):
        readme = LAUNCHER.parents[1] / "backend" / "README.md"
        normalized = " ".join(readme.read_text().split())
        self.assertIn(
            "change made and restored during the build is not detected",
            normalized,
        )
        self.assertNotIn("aborts if either changes before capture", normalized)

    def test_database_healthcheck_requires_tcp_readiness(self):
        compose_file = LAUNCHER.parents[1] / "docker-compose.migration-inventory.yml"
        compose_source = compose_file.read_text()
        self.assertIn(
            "pg_isready -h 127.0.0.1 -U lcfs -d postgres",
            compose_source,
        )

    def test_projects_are_unique_between_captures(self):
        self.assertEqual(self.run_wrapper("before").returncode, 0)
        self.assertEqual(self.run_wrapper("after").returncode, 0)
        projects = {
            call[call.index("--project-name") + 1] for call in self.docker_calls()
        }
        self.assertEqual(len(projects), 2)
        self.assertTrue(
            all(project.startswith("lcfs-baseline-") for project in projects)
        )

    def test_existing_evidence_is_rejected_without_docker(self):
        path = self.evidence / "before"
        path.mkdir(parents=True)
        (path / "sentinel").write_text("preserve")
        result = self.run_wrapper("before")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Refusing to overwrite", result.stderr)
        self.assertEqual((path / "sentinel").read_text(), "preserve")
        self.assertEqual(self.docker_calls(), [])

    def test_compare_requires_complete_captures_without_docker(self):
        result = self.run_wrapper("compare")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing evidence", result.stderr)
        self.assertEqual(self.docker_calls(), [])

    def test_compare_success_starts_no_database(self):
        self.prepare_captures()
        result = self.run_wrapper("compare")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Match:", result.stdout)
        self.assertIn("database state matches", result.stdout)
        self.assertIn("provenance metadata was not compared", result.stdout)
        self.assertNotIn("evidence are identical", result.stdout)
        calls = self.docker_calls()
        self.assertTrue(any("compare" in call for call in calls))
        self.assertFalse(any("up" in call or "createdb" in call for call in calls))

    def test_compare_failure_preserves_full_diff_and_status(self):
        self.prepare_captures()
        result = self.run_wrapper("compare", TEST_COMPARE_RESULT="1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Comparison failed", result.stderr)
        diff = next((self.evidence / "logs").glob("compare-*/comparison.diff"))
        self.assertIn("+complete new row", diff.read_text())
        self.assertIn(
            "comparison diagnostic", (diff.parent / "compare.log").read_text()
        )
        self.assertIn("down", self.docker_calls()[-1])

    def test_migration_failure_is_visible_and_cleaned_up(self):
        result = self.run_wrapper("before", TEST_FAIL="upgrade")
        self.assertEqual(result.returncode, 9)
        self.assertIn("complete failure output: upgrade", result.stderr)
        self.assertIn("down", self.docker_calls()[-1])
        self.assertFalse((self.evidence / "before").exists())

    def test_cleanup_failure_cannot_report_success(self):
        result = self.run_wrapper("after", TEST_FAIL="down")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Could not clean up", result.stderr)
        self.assertTrue((self.evidence / "after" / "schema.sql").exists())

    def test_default_evidence_is_outside_the_repository(self):
        result = self.run_wrapper("before", default_directory=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            len(
                list(
                    (self.root / "state").glob(
                        "lcfs-migration-baseline/*/before/schema.sql"
                    )
                )
            ),
            1,
        )

    def test_invalid_action_exits_before_running_docker(self):
        result = self.run_wrapper("deploy")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.docker_calls(), [])


if __name__ == "__main__":
    unittest.main()
