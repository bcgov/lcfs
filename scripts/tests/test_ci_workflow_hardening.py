import re
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_DIRECTORY = REPOSITORY_ROOT / ".github" / "workflows"
UNSAFE_EXPRESSION = re.compile(
    r"\$\{\{\s*(?:"
    r"github\.event(?:\.|_name\b)"
    r"|github\.(?:base_ref|head_ref|ref|ref_name|ref_type|sha|workflow_ref)\b"
    r"|inputs\.(?:git_ref|pr_number)\b"
    r"|env\.GIT_REF\b"
    r")",
    re.IGNORECASE,
)
THIRD_PARTY_ACTIONS = {
    "EnricoMi/publish-unit-test-result-action": "v2.23.0",
    "Mattraks/delete-workflow-runs": "v2.0.6",
    "cypress-io/github-action": "v7.1.8",
    "mikefarah/yq": "v4.52.4",
    "trstringer/manual-approval": "v1.12.0",
}


def workflow_files():
    return sorted(
        list(WORKFLOW_DIRECTORY.glob("*.yaml"))
        + list(WORKFLOW_DIRECTORY.glob("*.yml"))
    )


def run_blocks(source):
    lines = source.splitlines()
    index = 0
    while index < len(lines):
        match = re.match(r"^(\s*)run:\s*(.*)$", lines[index])
        if not match:
            index += 1
            continue

        indentation = len(match.group(1))
        value = match.group(2).strip()
        if re.fullmatch(r"[|>][+-]?", value):
            block = []
            index += 1
            while index < len(lines):
                line = lines[index]
                if line.strip() and len(line) - len(line.lstrip()) <= indentation:
                    break
                block.append(line)
                index += 1
            yield "\n".join(block)
        else:
            yield value
            index += 1


class TestCiWorkflowHardening(unittest.TestCase):
    def test_event_and_ref_values_are_not_interpolated_into_run_scripts(self):
        for path in workflow_files():
            for script in run_blocks(path.read_text(encoding="utf-8")):
                self.assertIsNone(
                    UNSAFE_EXPRESSION.search(script),
                    f"Direct event/ref expression found in a run block in {path}",
                )

    def test_open_shift_logins_verify_a_configured_ca(self):
        sources = {path: path.read_text(encoding="utf-8") for path in workflow_files()}
        logins = [
            (path, script)
            for path, source in sources.items()
            for script in run_blocks(source)
            if re.search(r"\boc\s+login\b", script)
        ]

        self.assertTrue(logins, "No OpenShift login commands were found")
        for path, script in logins:
            self.assertIn(
                ': "${OPENSHIFT_CA_CERT:?OPENSHIFT_CA_CERT secret is required}"',
                script,
                f"OpenShift CA secret is not required in {path}",
            )
            self.assertIn(
                "printf '%s\\n' \"$OPENSHIFT_CA_CERT\" > \"$OPENSHIFT_CA_FILE\"",
                script,
                f"OpenShift CA secret is not written to a CA file in {path}",
            )
            self.assertIn(
                'mktemp --tmpdir="$RUNNER_TEMP" openshift-ca.XXXXXX',
                script,
                f"OpenShift CA file is not created securely in {path}",
            )
            self.assertIn(
                '--certificate-authority="$OPENSHIFT_CA_FILE"',
                script,
                f"OpenShift login does not configure a trusted CA in {path}",
            )
            self.assertNotIn("--insecure-skip-tls-verify", script)

        configured_ca_secrets = sum(
            source.count(
                "OPENSHIFT_CA_CERT: ${{ secrets.OPENSHIFT_CA_CERT }}"
            )
            for source in sources.values()
        )
        self.assertEqual(configured_ca_secrets, len(logins))

    def test_unsecure_node_runtime_override_is_removed(self):
        for path in workflow_files():
            self.assertNotIn(
                "ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION",
                path.read_text(encoding="utf-8"),
            )

    def test_remaining_third_party_actions_are_immutable_sha_pinned(self):
        sources = "\n".join(
            path.read_text(encoding="utf-8") for path in workflow_files()
        )
        for action, version in THIRD_PARTY_ACTIONS.items():
            references = re.findall(
                rf"^\s*uses:\s*{re.escape(action)}@([^\s#]+)(.*)$",
                sources,
                re.MULTILINE,
            )
            self.assertTrue(references, f"No use of {action} was found")
            for revision, comment in references:
                self.assertRegex(revision, r"^[0-9a-f]{40}$")
                self.assertIn(version, comment)

    def test_pr_build_passes_git_ref_as_quoted_shell_data(self):
        source = (WORKFLOW_DIRECTORY / "pr-build.yaml").read_text(
            encoding="utf-8"
        )
        scripts = list(run_blocks(source))
        shell_commands = "\n".join(scripts)

        self.assertGreaterEqual(shell_commands.count('GIT_REF="$GIT_REF"'), 2)
        self.assertNotIn("GIT_REF=${{ env.GIT_REF }}", shell_commands)


if __name__ == "__main__":
    unittest.main()
