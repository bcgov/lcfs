#!/usr/bin/env bash

set -euo pipefail
umask 077
exec 3>&2

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
project="lcfs-baseline-verify-$(date -u +%s)-$$"
assets="backend/lcfs/db/migrations/baseline_assets"

if [[ -n "${LCFS_BASELINE_EVIDENCE_DIR:-}" ]]; then
  if [[ "${LCFS_BASELINE_EVIDENCE_DIR}" != /* ]]; then
    echo "LCFS_BASELINE_EVIDENCE_DIR must be an absolute path outside the repository" >&2
    exit 1
  fi
  evidence_parent="$(cd "$(dirname "${LCFS_BASELINE_EVIDENCE_DIR}")" && pwd -P)"
  evidence_dir="${evidence_parent}/$(basename "${LCFS_BASELINE_EVIDENCE_DIR}")"
  case "${evidence_dir}" in
    "${repo_root}" | "${repo_root}/"*)
      echo "Baseline evidence must remain outside the repository" >&2
      exit 1
      ;;
  esac
  if git -C "${evidence_parent}" rev-parse --is-inside-work-tree > /dev/null 2>&1; then
    echo "Baseline evidence must remain outside Git worktrees" >&2
    exit 1
  fi
  mkdir -m 700 "${evidence_dir}"
else
  evidence_parent="${XDG_STATE_HOME:-${HOME}/.local/state}/lcfs-baseline-verify"
  mkdir -p -m 700 "${evidence_parent}"
  evidence_parent="$(cd "${evidence_parent}" && pwd -P)"
  case "${evidence_parent}" in
    "${repo_root}" | "${repo_root}/"*)
      echo "Baseline evidence must remain outside the repository" >&2
      exit 1
      ;;
  esac
  if git -C "${evidence_parent}" rev-parse --is-inside-work-tree > /dev/null 2>&1; then
    echo "Baseline evidence must remain outside Git worktrees" >&2
    exit 1
  fi
  evidence_dir="$(mktemp -d "${evidence_parent}/run.XXXXXXXX")"
fi

compose() {
  docker compose --project-name "${project}" \
    --file "${repo_root}/docker-compose.migration-inventory.yml" "$@"
}

cleanup() {
  local result=$?
  local failed_stage="${stage:-initializing evidence}"
  local cleanup_issue=""
  trap - EXIT
  if [[ -d "${evidence_dir}/pytest" ]]; then
    if ! compose run --no-deps --rm -v "${evidence_dir}:/evidence" \
      inventory-tests chown -R "$(id -u):$(id -g)" /evidence/pytest \
      > "${evidence_dir}/ownership.log" 2>&1; then
      result=1
      cleanup_issue+=" snapshot ownership;"
    fi
    if ! chmod -R go-rwx "${evidence_dir}/pytest"; then
      result=1
      cleanup_issue+=" snapshot permissions;"
    fi
  fi
  if ! compose logs --no-color > "${evidence_dir}/compose.log" 2>&1; then
    result=1
    cleanup_issue+=" Compose logs;"
  fi
  if ! compose down > "${evidence_dir}/compose-down.log" 2>&1; then
    result=1
    cleanup_issue+=" Compose teardown;"
  fi
  printf 'exit_code=%s\nstage=%s\ncleanup_issues=%s\n' \
    "${result}" "${failed_stage}" "${cleanup_issue}" \
    >> "${evidence_dir}/run-info.txt"
  printf 'Baseline verifier exit %s (stage: %s; cleanup issues:%s); restricted evidence: %s\n' \
    "${result}" "${failed_stage}" "${cleanup_issue}" "${evidence_dir}" >&3
  exit "${result}"
}
trap cleanup EXIT

stage="recording source provenance"
cp "${repo_root}/${assets}/provenance.json" "${evidence_dir}/original-provenance.json"
(
  cd "${repo_root}"
  {
    find \
      "${assets}" \
      backend/lcfs/db/seeders \
      backend/lcfs/db/sql \
      -type f -print0 | LC_ALL=C sort -z | xargs -0 shasum -a 256
    find \
      backend/lcfs/db/migrations \
      backend/lcfs/tests/db \
      -type f \( \
        -name 'inventory.py' \
        -o -name '*baseline*.py' \
        -o -name 'test_migrate_reset.py' \
        -o -name 'test_migration_inventory.py' \
      \) -print0 | LC_ALL=C sort -z | xargs -0 shasum -a 256
    shasum -a 256 \
      .github/workflows/baseline-verify.yml \
      backend/Dockerfile \
      backend/poetry.lock \
      backend/pyproject.toml \
      backend/migrate.sh \
      backend/lcfs/prestart.sh \
      docker-compose.migration-inventory.yml \
      scripts/review_baseline_replay.py \
      scripts/tests/test_migration_baseline.py \
      scripts/tests/test_review_baseline_replay.py \
      scripts/verify-activated-baseline.sh
  } > "${evidence_dir}/input-sha256.txt"
  git status --short > "${evidence_dir}/worktree-status.txt"
  printf 'command=bash scripts/verify-activated-baseline.sh\n' > "${evidence_dir}/run-info.txt"
  printf 'head=%s\nproject=%s\n' "$(git rev-parse HEAD)" "${project}" \
    >> "${evidence_dir}/run-info.txt"
)

stage="starting disposable PostgreSQL"
compose up -d --wait inventory-db > "${evidence_dir}/compose-up.log" 2>&1
stage="recording PostgreSQL image"
compose config --images > "${evidence_dir}/image-refs.txt"
docker inspect --format '{{.Image}}' "$(compose ps -q inventory-db)" \
  > "${evidence_dir}/postgres-image-id.txt"
stage="building verifier image"
compose build --quiet inventory-tests > "${evidence_dir}/build.log" 2>&1
stage="recording image and server versions"
compose exec -T inventory-db psql -U lcfs -d postgres -Atqc \
  'SHOW server_version' > "${evidence_dir}/postgres-version.txt"
docker image inspect "${project}-inventory-tests" \
  --format '{{.Id}}' > "${evidence_dir}/verifier-image-id.txt"
mkdir -m 700 "${evidence_dir}/pytest"
printf 'pytest_command=python -m pytest -q -p no:cacheprovider --basetemp=/evidence/pytest lcfs/tests/db/test_activated_baseline.py lcfs/tests/db/test_migrate_reset.py lcfs/tests/db/test_migration_inventory.py /repo/scripts/tests/test_migration_baseline.py /repo/scripts/tests/test_review_baseline_replay.py\n' \
  >> "${evidence_dir}/run-info.txt"
stage="running focused pytest"
if compose run --no-deps --rm \
  -v "${evidence_dir}:/evidence" \
  -e LCFS_DB_HOST=inventory-db \
  -e LCFS_DB_USER=lcfs \
  -e LCFS_DB_PASS=inventory_test_only \
  -e LCFS_DB_BASE=postgres \
  -e LCFS_INVENTORY_TEST_HOST=inventory-db \
  -e LCFS_RESET_TEST_DB=lcfs_dev_baseline_verify \
  -e APP_ENVIRONMENT=dev \
  inventory-tests python -m pytest -q -p no:cacheprovider \
    --basetemp=/evidence/pytest \
    lcfs/tests/db/test_activated_baseline.py \
    lcfs/tests/db/test_migrate_reset.py \
    lcfs/tests/db/test_migration_inventory.py \
    /repo/scripts/tests/test_migration_baseline.py \
    /repo/scripts/tests/test_review_baseline_replay.py \
  > "${evidence_dir}/pytest.log" 2>&1; then
  :
else
  test_result=$?
  printf 'Pytest exited %s; full output is in restricted evidence. Failure identifiers:\n' \
    "${test_result}" >&3
  python3 - "${evidence_dir}/pytest.log" >&3 <<'PY'
import re
import sys

with open(sys.argv[1], encoding="utf-8", errors="replace") as output:
    for line in output:
        if line.startswith(("FAILED ", "ERROR ")):
            status, rest = line.split(" ", 1)
            identifier = rest.split(" - ", 1)[0].strip()
            if re.fullmatch(
                r"(?:lcfs/tests/db|/repo/scripts/tests)/[A-Za-z0-9_./:-]+"
                r"(?:\[[A-Za-z0-9_.,:-]+\])?",
                identifier,
            ):
                print(f"{status} {identifier}")
PY
  exit "${test_result}"
fi
stage="completed focused pytest"
