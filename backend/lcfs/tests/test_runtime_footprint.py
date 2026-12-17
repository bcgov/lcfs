"""What the deployed backend image installs and runs at start-up."""

import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]


def test_debugger_is_a_development_dependency_only():
    """The image installs main dependencies only (poetry install --only main)."""
    project = tomllib.loads((BACKEND / "pyproject.toml").read_text())
    poetry = project["tool"]["poetry"]

    assert "debugpy" not in poetry["dependencies"]
    assert "debugpy" in poetry["group"]["dev"]["dependencies"]


def _run_start_script(tmp_path: Path, run_prestart):
    """Run start.sh with its database wait, prestart and app replaced by stubs."""
    log = tmp_path / "calls.log"
    (tmp_path / "lcfs").mkdir()
    shutil.copy(BACKEND / "lcfs" / "start.sh", tmp_path / "lcfs" / "start.sh")
    stubs = {
        tmp_path / "wait-for-it.sh": "wait",
        tmp_path / "lcfs" / "prestart.sh": "prestart",
        tmp_path / "bin" / "poetry": "app",
    }
    for path, name in stubs.items():
        path.parent.mkdir(exist_ok=True)
        path.write_text(f'#!/usr/bin/env bash\necho {name} >> "{log}"\n')
        path.chmod(0o755)

    env = {
        "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}",
        "LCFS_DB_HOST": "db",
    }
    if run_prestart is not None:
        env["LCFS_RUN_PRESTART"] = run_prestart
    subprocess.run(
        ["bash", "lcfs/start.sh"], cwd=tmp_path, env=env, check=True, timeout=30
    )
    return log.read_text().split()


@pytest.mark.parametrize("run_prestart", [None, "true"])
def test_start_runs_migrations_by_default(tmp_path, run_prestart):
    assert _run_start_script(tmp_path, run_prestart) == ["wait", "prestart", "app"]


def test_start_can_leave_migrations_to_a_separate_step(tmp_path):
    assert _run_start_script(tmp_path, "false") == ["wait", "app"]
