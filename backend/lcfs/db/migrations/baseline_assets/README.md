# Frozen baseline candidate for #5773 (inactive)

The source was an unseeded, disposable PostgreSQL 17.12 database: main commit
`607307423f32d8ab462dac344a4089cc195b0bde` migrated through Alembic head
`54225e1186e5`, followed by the existing view initializer. `provenance.json`
records source/tooling archive and image digests. This is a local rehearsal,
not an agreed team migration freeze or deployment approval. Re-capture and
re-review if the agreed cutover head changes.

Only `schema.sql` and `data.sql` execute at upgrade time. The schema contains
48 ordinary views, eight materialized views, grants/default privileges, the
reporting role and 76 explicit owner-only ACLs; data includes 3,378
migration-produced rows (1,787 audit records), 128 sequence states and
refreshes the eight MVs. Neither asset reads mutable `metabase.sql` or ORM
metadata. No development, pytest or Cypress seeders ran.

## Evidence and exact comparisons

`reference-fingerprints.json` is derived **only from the independently verified,
approved old-chain plus view-initialization capture**, not from migration-file
guesses, a candidate baseline restore or a fresh replay. It contains
SHA-256 digests of four full reference files: catalog and schema after only
the documented PostgreSQL comparator normalizations in `inventory.py`, and **unmodified**
`rows.json` (including populated MVs and literal migration-generated
timestamps) and `sequence-state.json`. The digest algorithm and CLI are in
`lcfs.db.migrations.inventory`. `provenance.json` binds the exact fingerprint
file SHA-256 to the approved source/tooling commits and archive/image digests,
raw reference file hashes, comparator normalizations and the **2026 UTC
logical year** at capture. Migration
`f3b1b9f03c9a` uses the current UTC year for `report_opening` roles, later
mapped by `d3e4f5a6b7c8` to `create_supplemental_enabled`; the captured
2019-2025 flags are false and 2026-2030 flags true. A fresh replay can
therefore change both wall-clock timestamps **and business rows**. Do **not**
normalize those values, regenerate the golden digest from a candidate
restore, substitute a replay for the reference, or call such a replay an
exact match. Only an approved new cutover capture and independent review
may replace the golden manifest.

The original 26-file approved evidence bundle, including the full reference,
migrations-only, cold and restored captures and complete comparison results,
remains preserved locally outside Git. It is **not** yet a durable,
access-controlled reviewer/CI archive. Use the evidence in two separate verification gates:

1. **Historical asset gate (owned by this PR).** Restore only the unchanged
   `schema.sql` and `data.sql`, add the documented disposable Alembic
   bookkeeping scaffold, and capture that database. It must match
   `reference-fingerprints.json` exactly across the documented comparator
   representation of catalog and schema plus byte-identical rows, populated
   MVs and sequences. This is **not** a claim that the raw inventory JSON or
   schema dump is byte-identical. These digests include every captured
   timestamp, including audit values; a candidate-generated manifest must never
   replace the pinned original.
2. **Fresh activation gate (owned by the activation PR).** Run the actual
   frozen baseline on an empty database and select an explicit,
   timezone-aware activation instant in the test. Derive `activation_utc_year`
   after conversion to UTC, then calculate
   `report_opening.create_supplemental_enabled` exactly as the old chain did:
   `compliance_year >= activation_utc_year`. Compare the resulting capture to
   a copy of the unadjusted historical asset capture with **only** that
   source-derived flag transformation applied. Any difference in another
   value, table, audit row or sequence, timestamp, populated MV, schema,
   catalog object, or version state fails the gate. The activation-time update
   must suppress audit triggers transaction-locally (`SET LOCAL
   session_replication_role = replica`) so it creates no audit rows and
   advances no audit sequence beyond the frozen asset state. Existing databases
   at the reused head must remain a no-op even when the runtime UTC year
   differs. This gate does not mutate the SQL assets or the historical
   fingerprint and is a fresh-install-only exception.

The second gate is not a new reference fingerprint and must not regenerate or
rewrite `reference-fingerprints.json`. It also must not normalize clock or
business-row differences into the historical comparison. The fingerprint
verification avoids checking in multi-megabyte snapshots. A mismatch reports
the affected file but cannot show a row-level diff without retrieving the
original capture. To review that evidence or investigate a mismatch, obtain
the hash-verified original bundle from an approved durable store and run
`inventory compare` on complete captures. No such store has been designated;
previously published Git history still contains the omitted snapshots. This
limitation remains open before release.

## Comparison normalization scope and approval gate

The #5776 acceptance criterion permits only random outer `pg_dump` restriction
keys by default. `inventory compare` therefore applies that normalization
automatically and otherwise compares raw captures strictly. The separate
#5773 fingerprint policy additionally accounts for PostgreSQL 17 dump/restore
representation differences reviewed in the approved captures:

- 135 TOAST-table dependency records and 1,104 internal
  `RI_ConstraintTrigger_*` records are omitted from the **normalized
  comparison view**. Their raw OIDs and trigger names remain in the captures.
- 1,675 view-dependency keys are rebuilt from view, referenced relation,
  column and dependency kind rather than relation-specific attribute position.
- Seven schema SQL expressions plus two catalog view definitions are rewritten
  from the PostgreSQL text-array cast round-trip to equivalent casts.

These rules are not byte normalization. They are a broader semantic comparison
policy than #5776's stated restriction-key allowance. The command
`inventory compare --allow-reviewed-normalizations` emits the complete raw
diff and exits successfully only when the resulting reviewed representation
matches; the ordinary compare command remains strict. `verify-fingerprint`
uses the pinned four-value result of that policy.

The raw `inventory.json` and `schema.sql` captures remain authoritative
evidence and differ between the historical and restored databases: 3,973,706
versus 3,973,730 bytes for inventory JSON and 1,124,652 versus 1,124,782 bytes
for schema SQL in the approved pair. Do not describe the broad normalized
comparison as byte-identical dump equivalence. **Pending gate:** the product
and migration owners must explicitly approve the TOAST/internal-FK dependency
and deparser/attribute-position normalization scope before the broad
normalized comparison is accepted as satisfying #5776/#5773. This proposal
does not silently treat that approval as granted.

The original full-bundle manifest aggregate (26 LF-terminated `sha256sum`
lines with repository-relative paths, sorted in C locale) is
`e36505d5535308b4994200c89cc308727c17eb18e1062250372cdc38368f8fa9`.
Raw `reference/rows.json` SHA-256 is
`9310894052e384d158ed4ab1a65dbd71fde3417b37643c841a7d1088972ced44`.
The restored capture matched the original catalog, schema, rows/MVs and
sequence state; a cold asset-only capture differed by the five missing
`alembic_version` dependency edges. Original and restored captures both
match `reference-fingerprints.json` without dropping timestamp differences.

## Reproduce in disposable Docker databases

From the repository root, create a private evidence directory **outside
Git** and a unique Compose project name. Keep these variables in the same
shell for the subsequent commands. The following runs the frozen assets in
a fresh `baseline_check` database owned by `lcfs`:

```sh
export EVIDENCE_DIR="$(mktemp -d "${HOME}/lcfs-baseline-evidence.XXXXXX")"
export BASELINE_REVIEW_PROJECT="lcfs-baseline-review-$(date +%s)-$$"
docker compose -p "$BASELINE_REVIEW_PROJECT" -f docker-compose.migration-inventory.yml build --quiet inventory-tests
docker compose -p "$BASELINE_REVIEW_PROJECT" -f docker-compose.migration-inventory.yml up -d --wait inventory-db
docker compose -p "$BASELINE_REVIEW_PROJECT" -f docker-compose.migration-inventory.yml exec -T inventory-db createdb -U lcfs -O lcfs baseline_check
cat backend/lcfs/db/migrations/baseline_assets/schema.sql backend/lcfs/db/migrations/baseline_assets/data.sql |
  docker compose -p "$BASELINE_REVIEW_PROJECT" -f docker-compose.migration-inventory.yml exec -T inventory-db \
    psql -U lcfs -d baseline_check -v ON_ERROR_STOP=1 -1 -q
```

Do not run these files against an existing application database. The
schema creates the reporting role before applying the dump. The migration
role needs `SET` permission for `session_replication_role`, `CREATEROLE`
(or a preprovisioned reporting role), and appropriate DDL/ownership rights.
Both SQL assets restore caller settings before Alembic writes its version row;
UTF8/LATIN1 and `standard_conforming_strings` on/off are covered by tests.

Alembic normally creates and stamps `public.alembic_version` itself. For an
asset-only restore, add its equivalent **only in the disposable restore
database** before capture:

```sql
CREATE TABLE public.alembic_version (
    version_num varchar(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);
INSERT INTO public.alembic_version VALUES ('54225e1186e5');
```

Execute the preceding scaffold with `docker compose ... exec -T inventory-db
psql -U lcfs -d baseline_check -v ON_ERROR_STOP=1`, then capture and verify
with the pinned PostgreSQL 17.12 `inventory-tests` image:

```sh
docker compose -p "$BASELINE_REVIEW_PROJECT" -f docker-compose.migration-inventory.yml run --no-deps --rm \
  --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -e LCFS_DB_HOST=inventory-db -e LCFS_DB_USER=lcfs -e LCFS_DB_PASS=inventory_test_only \
  -e LCFS_DB_BASE=baseline_check -v "$EVIDENCE_DIR:/evidence" \
  inventory-tests python -m lcfs.db.migrations.inventory capture \
    --phase initialized --all-tables \
    --source-commit 607307423f32d8ab462dac344a4089cc195b0bde \
    --output /evidence/restored
docker compose -p "$BASELINE_REVIEW_PROJECT" -f docker-compose.migration-inventory.yml run --no-deps --rm \
  -v "$EVIDENCE_DIR:/evidence:ro" inventory-tests \
  python -m lcfs.db.migrations.inventory verify-fingerprint \
    /evidence/restored /app/lcfs/db/migrations/baseline_assets/reference-fingerprints.json
docker compose -p "$BASELINE_REVIEW_PROJECT" -f docker-compose.migration-inventory.yml down
```

For a full row-level comparison **when the original capture is available**:

```sh
docker compose -p "$BASELINE_REVIEW_PROJECT" -f docker-compose.migration-inventory.yml run --no-deps --rm \
  -v "$EVIDENCE_DIR:/evidence:ro" inventory-tests \
  python -m lcfs.db.migrations.inventory compare /evidence/reference /evidence/restored
```

Do not claim exact old-chain equivalence merely because two fresh restores
match each other: verify the pinned original fingerprint as well. Captured
timestamps are literal data in `data.sql`, not recomputed at upgrade. The
fingerprint covers all captured rows, populated MVs and sequence values.
`data.sql` contains migration-derived identifiable system-account email,
notification templates and audit evidence; handle the SQL and any external
archive as identifiable application data. No production-copy data was used.
