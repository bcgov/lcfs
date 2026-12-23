"""Release guard: production can't issue documents with placeholder wording."""

import os
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[5]
RELEASE_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "release.yml"
CI_APPLICATION_TEMPLATES = (
    REPO_ROOT / "backend/lcfs/services/document_generation/templates/ci_application"
)


def ci_applications_enabled(workflow: str) -> bool:
    values = re.findall(r"\bciApplications:\s*(\w+)", workflow)
    assert values, "ciApplications is no longer set in release.yml; update this test."
    return any(value.lower() != "false" for value in values)


def placeholder_templates(root: Path) -> list[str]:
    return sorted(
        path.name
        for path in root.rglob("*.j2")
        if "placeholder" in path.read_text(encoding="utf-8").lower()
    )


def test_ci_applications_stay_off_in_production_until_the_wording_is_approved():
    """
    The approval summary's text is frozen when the Director approves, and there
    is no way to re-issue it. The approved wording therefore has to replace the
    placeholder before ciApplications is turned on in production (#4810).
    """
    if not RELEASE_WORKFLOW.exists():
        assert not os.getenv("GITHUB_ACTIONS"), (
            "release.yml is missing from the CI checkout, so this guard can't run. "
            "Add .github/workflows to the job's sparse-checkout."
        )
        pytest.skip("Runs from a full checkout; the backend image has no workflows.")

    assert CI_APPLICATION_TEMPLATES.is_dir()
    if ci_applications_enabled(RELEASE_WORKFLOW.read_text(encoding="utf-8")):
        assert placeholder_templates(CI_APPLICATION_TEMPLATES) == [], (
            "ciApplications is on in release.yml, but these templates still have "
            "placeholder wording. Add the approved wording first (#4810)."
        )


@pytest.mark.parametrize(
    "flags,enabled",
    [
        ("{ ciApplications: false, manageFse: true }", False),
        ("{ manageFse: true, ciApplications: true }", True),
    ],
)
def test_reads_the_flag_from_the_workflow(flags, enabled):
    assert ci_applications_enabled(flags) is enabled


def test_finds_placeholder_wording(tmp_path):
    (tmp_path / "draft.html.j2").write_text("<p>[Placeholder wording]</p>")
    (tmp_path / "final.html.j2").write_text("<p>Approved.</p>")
    assert placeholder_templates(tmp_path) == ["draft.html.j2"]
