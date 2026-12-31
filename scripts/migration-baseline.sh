#!/usr/bin/env bash

set -euo pipefail
umask 077

usage() {
  cat <<'EOF'
Usage: scripts/migration-baseline.sh <before|after|compare> [evidence-directory]

before   Build the current migration chain, initialize existing views, and capture it.
after    Build the current checkout's proposed baseline and capture it without view initialization.
compare  Compare the saved before/after captures; exit nonzero on differences or errors.

Each capture uses its own disposable PostgreSQL server and cleans it up automatically.
Run before on main before baseline activation. After the baseline PR stack has merged
into main, update that checkout and run after, then compare. This script does not switch
branches, generate a baseline, seed an environment, or modify an existing database.
Evidence defaults to a worktree-specific directory outside the repository.
Existing captures are never overwritten. Docker Compose, Git, and Python 3 are required.
EOF
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi
if [[ "$#" -lt 1 || "$#" -gt 2 ]]; then
  usage >&2
  exit 2
fi
action="$1"
case "${action}" in
  before|after|compare) ;;
  *) usage >&2; exit 2 ;;
esac

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
worktree_id="$(python3 - "${repo_root}" <<'PY'
import hashlib
import sys

print(hashlib.sha256(sys.argv[1].encode()).hexdigest()[:10])
PY
)"
evidence_root="${2:-${XDG_STATE_HOME:-${HOME}/.local/state}/lcfs-migration-baseline/${worktree_id}}"
mkdir -p "${evidence_root}"
evidence_root="$(cd "${evidence_root}" && pwd)"

if [[ "${action}" == "compare" ]]; then
  for phase in before after; do
    for file in metadata.json inventory.json rows.json sequence-state.json schema.sql; do
      if [[ ! -f "${evidence_root}/${phase}/${file}" ]]; then
        printf 'Missing evidence: %s/%s/%s. Run before and after first.\n' \
          "${evidence_root}" "${phase}" "${file}" >&2
        exit 1
      fi
    done
  done
elif [[ -e "${evidence_root}/${action}" || -L "${evidence_root}/${action}" ]]; then
  printf 'Refusing to overwrite capture: %s/%s\n' "${evidence_root}" "${action}" >&2
  exit 1
fi

run_id="$(date -u '+%Y%m%d%H%M%S')-$$"
project="lcfs-baseline-${worktree_id}-${run_id}"
logs="${evidence_root}/logs/${action}-${run_id}"
mkdir -p "${logs}"
printf 'Evidence: %s\nLogs: %s\n' "${evidence_root}" "${logs}"

compose() {
  docker compose --project-name "${project}" \
    --file "${repo_root}/docker-compose.migration-inventory.yml" "$@"
}

cleanup() {
  local result=$?
  trap - EXIT
  if compose down > "${logs}/cleanup.log" 2>&1; then
    :
  else
    cat "${logs}/cleanup.log" >&2
    printf 'Could not clean up disposable project %s.\n' "${project}" >&2
    if [[ "${result}" -eq 0 ]]; then
      result=1
    fi
  fi
  exit "${result}"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

run_logged() {
  local label="$1"
  local logfile="$2"
  shift 2
  printf '%s...\n' "${label}"
  if "$@" > "${logfile}" 2>&1; then
    return 0
  else
    local result=$?
    cat "${logfile}" >&2
    return "${result}"
  fi
}

tools() {
  compose run --no-deps --rm \
    --user "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e LCFS_DB_HOST=inventory-db \
    -e LCFS_DB_PORT=5432 \
    -e LCFS_DB_USER=lcfs \
    -e LCFS_DB_PASS=inventory_test_only \
    -e LCFS_DB_BASE=baseline_check \
    -v "${evidence_root}:/evidence" \
    inventory-tests "$@"
}

source_revision=""
source_status=""
source_commit=""
if [[ "${action}" != "compare" ]]; then
  source_revision="$(git -C "${repo_root}" rev-parse HEAD)"
  source_status="$(git -C "${repo_root}" status --porcelain)"
  source_commit="${source_revision}"
  if [[ -n "${source_status}" ]]; then
    source_commit="${source_commit}-dirty"
    printf 'Warning: capturing an uncommitted checkout; provenance is marked dirty.\n' >&2
  fi
fi

run_logged "Building tooling" "${logs}/build.log" compose build --quiet inventory-tests

if [[ "${action}" == "compare" ]]; then
  if tools python -m lcfs.db.migrations.inventory compare \
      /evidence/before /evidence/after \
      > "${logs}/comparison.diff" 2> "${logs}/compare.log"; then
    printf 'Match: before and after database state matches (inventory, schema, rows, and sequence state); provenance metadata was not compared.\n'
  else
    result=$?
    printf 'Comparison failed. Full differences: %s/comparison.diff\nErrors: %s/compare.log\n' \
      "${logs}" "${logs}" >&2
    exit "${result}"
  fi
  exit 0
fi

current_revision="$(git -C "${repo_root}" rev-parse HEAD)"
current_status="$(git -C "${repo_root}" status --porcelain)"
if [[ "${current_revision}" != "${source_revision}" ||
      "${current_status}" != "${source_status}" ]]; then
  printf 'Source changed while building migration tools; refusing to capture.\n' >&2
  exit 1
fi

run_logged "Starting disposable PostgreSQL" "${logs}/database.log" \
  compose up -d --wait inventory-db
run_logged "Creating empty database" "${logs}/create.log" \
  compose exec -T inventory-db createdb -U lcfs baseline_check
run_logged "Applying current checkout's migrations" "${logs}/migrations.log" \
  tools python -m alembic upgrade head

phase=initialized
if [[ "${action}" == "before" ]]; then
  run_logged "Initializing reference views (without seeders)" "${logs}/views.log" \
    tools python lcfs/db/sql/manage_views.py
else
  phase=migrations
fi
run_logged "Capturing ${action}" "${logs}/capture.log" \
  tools python -m lcfs.db.migrations.inventory capture \
    --phase "${phase}" --source-commit "${source_commit}" --all-tables \
    --output "/evidence/${action}"
printf 'Captured %s: %s/%s\n' "${action}" "${evidence_root}" "${action}"
