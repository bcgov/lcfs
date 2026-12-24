#!/usr/bin/env bash

set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
project="lcfs-baseline-verify-$(date -u +%s)-$$"
build_log="$(mktemp)"

compose() {
  docker compose --project-name "${project}" \
    --file "${repo_root}/docker-compose.migration-inventory.yml" "$@"
}

cleanup() {
  local result=$?
  trap - EXIT
  if ! compose down; then
    result=1
  fi
  rm -f "${build_log}"
  exit "${result}"
}
trap cleanup EXIT

compose up -d --wait inventory-db
if ! compose build --quiet inventory-tests > "${build_log}" 2>&1; then
  cat "${build_log}" >&2
  exit 1
fi
compose run --no-deps --rm \
  -v "${repo_root}/backend/lcfs/db/migrations/baseline_assets/reference:/app/lcfs/db/migrations/baseline_assets/reference:ro" \
  -e LCFS_DB_HOST=inventory-db \
  -e LCFS_DB_USER=lcfs \
  -e LCFS_DB_PASS=inventory_test_only \
  -e LCFS_DB_BASE=postgres \
  -e LCFS_INVENTORY_TEST_HOST=inventory-db \
  -e LCFS_RESET_TEST_DB=lcfs_dev_baseline_verify \
  -e APP_ENVIRONMENT=dev \
  inventory-tests python -m pytest -q -p no:cacheprovider \
    lcfs/tests/db/test_activated_baseline.py \
    lcfs/tests/db/test_migrate_reset.py \
    lcfs/tests/db/test_migration_inventory.py \
    /repo/scripts/tests/test_migration_baseline.py
