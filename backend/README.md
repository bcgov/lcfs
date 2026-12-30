# lcfs

This project was generated using fastapi_template.

## Python version

[`backend/.python-version`](.python-version) is the source of truth for the
application's Python major/minor version, and backend CI setup reads it
directly. The standalone ETL tool remains independently pinned to Python
3.11.10 in [`etl/python_migration/.python-version`](../etl/python_migration/.python-version);
changing the backend version does not change the ETL runtime.
We follow production's minor-version policy, allowing patch updates within that
minor release.

Docker must select its base image before it can read files from the build
context, and Poetry requires a literal compatibility range. Keep the Dockerfile
image tags and Poetry compatibility range manually aligned with this version
file. The CI setup steps use this file for their interpreter, but do not verify
those two literal declarations. To change the Python version:

```bash
# Edit backend/.python-version, both Dockerfile base-image tags, and
# backend/pyproject.toml's Python constraint together.
cd backend
poetry env use "$(cat .python-version)"
poetry lock  # Use the Poetry 2.x release pinned in the Dockerfiles and CI.
poetry check --lock
cd ..
```

Commit the version file, declarations, and updated lockfile together. Existing
Docker Compose and OpenShift builds use the checked-in Dockerfiles without
additional arguments.

## Poetry

This project uses poetry. It's a modern dependency management
tool.

To run the project use this set of commands:

```bash
poetry install
poetry run python -m lcfs
```

This will start the server on the configured host.

You can find swagger documentation at `/api/docs`.

You can read more about poetry here: https://python-poetry.org/

## Alembic inventory evidence

### Old-chain replay and candidate capture (structural cross-check)

From the repository root in two clean checkouts, with Docker running, use
the **same private evidence directory outside Git** for both captures:

```bash
export EVIDENCE_DIR="$(mktemp -d "${HOME}/lcfs-before-after.XXXXXX")"
# In a clean #5776 tooling checkout (#5779), while old revisions still exist:
scripts/migration-baseline.sh before "$EVIDENCE_DIR"
# In the stacked baseline candidate checkout (or promoted main afterward):
scripts/migration-baseline.sh after "$EVIDENCE_DIR"
```

`before` automatically builds the tooling, starts a disposable pinned PostgreSQL
server, applies the current migration chain, initializes existing views without
seeders, captures the result, and removes its server. `after` does the same on a
separate fresh server but **does not initialize views**: the proposed baseline
must supply them itself. Neither command touches existing databases.
Capture containers run as the invoking UID/GID, so private evidence remains
readable by that user on Linux as well as Docker Desktop.

Run `before` from the #5776 tooling checkout, which still has the old
migration chain; bare main commit `607307423` predates this wrapper.
The **approved original reference** was captured from that main commit
at head `54225e1186e5` using a separate immutable tooling archive, not
from this new replay. `after` may run on the verified stacked candidate
**without merging it**; both commands only use separate disposable
PostgreSQL servers. A new replay of the old chain generates new wall-clock
migration timestamps and, in another UTC year, can also change the
`report_opening` supplemental-role flags. Its rows will **not** exactly
match the frozen baseline's literal rows. The wrapper's `compare` action
is a strict full comparison and is **not** a passing fresh-replay gate;
retain its complete private diff and do not normalize timestamps or business
flags to force a match. Independently check the fresh captures' normalized
schema/catalog and **strict sequence-state.json equality**, then review every
raw row difference, including nested audit JSON paths, against its stable
primary key and migration source. Record each explained clock variance and
any year-dependent business difference separately; unexplained differences,
missing or duplicate rows, and changed non-clock values block release. This
row-difference review is a manual release gate, not an automated passing check
in the verifier. Do not call a resulting mismatch baseline drift. For the exact
approved-reference check, run the activated-baseline verifier below. It first
restores only the unchanged frozen SQL assets and checks that capture against
all four fingerprints of the archived original. A fresh Alembic activation is
checked separately: its catalog/schema, rows other than
`report_opening.create_supplemental_enabled`, populated MVs and sequence states
must exactly match that verified restore, while the allowed column must equal
the source-derived `compliance_year >= UTC year` values. A row-level diff
against the old chain requires the original approved capture from a
hash-verified restricted archive, which has not yet been designated.
The approved exception is limited to fresh installs. The baseline restores the
frozen 2026 rows, then transaction-locally updates
`report_opening.create_supplemental_enabled` from the current UTC year using the
same rule as the old chain. Trigger firing is disabled only for this bootstrap
update, so audit rows, timestamps, MVs and sequences remain unchanged. Existing
databases at the reused head never execute the revision or this update.
`ensure_year` preserves existing rows and supplemental-report creation enforces
the resulting flag. Do not normalize another column or regenerate fingerprints
from an activated candidate.
Fresh before/after captures can be compared for structure only with
`inventory compare --schema-only`; separately compare their
`sequence-state.json` files byte-for-byte. The schema-only command does **not**
check rows or sequences.

Run the following from the candidate checkout after both captures. Keep
`EVIDENCE_DIR` set to the same private directory. The full comparison normally
exits nonzero; its complete diff stays in the printed `logs` directory.
The schema and sequence checks must both succeed:

```bash
scripts/migration-baseline.sh compare "$EVIDENCE_DIR"
export LCFS_REVIEW_IMAGE="lcfs-migration-tools-review-$(date +%s)-$$"
docker build --target migration-tools -t "$LCFS_REVIEW_IMAGE" backend
umask 077
docker run --rm -v "$EVIDENCE_DIR:/evidence:ro" "$LCFS_REVIEW_IMAGE" \
  python -m lcfs.db.migrations.inventory compare \
  /evidence/before /evidence/after --schema-only \
  > "$EVIDENCE_DIR/schema-only.diff"
docker run --rm -v "$EVIDENCE_DIR:/evidence:ro" "$LCFS_REVIEW_IMAGE" \
  sh -c 'cmp -s /evidence/before/sequence-state.json /evidence/after/sequence-state.json || { echo "Sequence states differ" >&2; exit 1; }'
```

The full comparison may contain identifiable rows, including nested audit
values. Retain the captures, full diff, schema result, and source-linked
variance review together in approved restricted storage; do not attach them
to the PR or publish them in CI logs.
If the agreed schema changes, recapture and review the assets and
fingerprints instead of suppressing differences.

Evidence defaults to a worktree-specific directory under
`${XDG_STATE_HOME:-$HOME/.local/state}/lcfs-migration-baseline`,
outside the repository. Optionally pass the same approved evidence directory as
the second argument to all three commands (also needed across different worktrees).
Existing captures are refused, not overwritten; use a new directory for another run.
Full build/migration/capture/comparison logs are retained under its `logs` directory,
even on failure. Uncommitted checkouts are explicitly marked dirty in provenance;
use committed source revisions for reviewable reference evidence.

Do not commit the full `before`/`after` capture directories. Keep them in approved
storage through review and cutover; updating `main` does not remove them.
The PR stack retains old/new source in Git history, not the captured database
states. #5773 commits the frozen SQL and the original capture's fingerprints,
not its raw reference files or production data.

`compare` needs no database server. It prints a match or fails with the paths to
the complete diff/error logs; with independently replayed old-chain rows,
failure is expected from timestamps and potentially year-dependent business
flags. The diff still requires the manual review above; it does not by itself
reject a PR or roll back a database.
The wrapper does not switch branches, generate/activate a baseline, or deploy.
The baseline is supplied by #5773/#5777, not this tooling PR.

After retaining the full strict diff, run the fail-closed row variance reviewer
from a checkout containing the child implementation:

```bash
python3 scripts/review_baseline_replay.py \
  --before "$EVIDENCE_DIR/before" \
  --after "$EVIDENCE_DIR/after" \
  --replay-utc-year 2026 \
  --historical-utc-year 2026 \
  --ledger "$EVIDENCE_DIR/replay-variance-ledger.json"
```

Use the actual UTC years for the fresh replay and approved historical capture.
The script does not normalize timestamps or rows. It pairs every changed row by
a stable ID, refuses missing/duplicate IDs and sequence drift, records every
exact nested JSON path in a mode-0600 ledger outside Git, and accepts only
server-clock fields, the old chain's documented `CURRENT_DATE` EER seed and
source-derived `report_opening` audit/flag values. Any other value fails closed.
The ledger is restricted identifiable evidence; retain it with the complete
raw diff and source-linked review, never in the PR or CI console.

The reviewed 2026 UTC fresh replay produced 3,386 rows in 168 captured
relations. Exactly 53 relations differed, with **10,800** nested
`create_date`/`update_date` clock leaves and **12** `effective_date` leaves.
The latter are three `energy_effectiveness_ratio` rows plus nine audit
snapshot leaves, all sourced from the old chain's `CURRENT_DATE` seed in
`2025-01-20-14-40_ec826b9226df.py:737`. Sequence state was byte-identical,
and the reviewer found no other row paths. Every retained variance is keyed
by stable primary ID and full JSON path in the private ledger. This result is
evidence for that controlled replay only; a later replay can additionally
change the separately documented year-dependent report-opening flags.

### Advanced capture and comparison

`python -m lcfs.db.migrations.inventory` is **read-only**. It never runs migrations,
seeders, view initialization, or baseline DDL. Historical revisions were active
when the #5776 reference tooling was introduced; only the baseline remains active
after #5777.
Build its non-mutating Docker target from the repository root:

```bash
docker build --target migration-tools -t lcfs-migration-tools backend
docker run --rm lcfs-migration-tools  # CLI help, not application startup
```

The dump executable and verification server both come from
`postgres:17.12-trixie@sha256:1b1eb5b6a5814539681da4115da7c68dba070af277f94e0a771b05d3b2ff4b3a`.
Use that exact image for reference and candidate servers. Server/client version
headers are retained and compared, not normalized; changing the toolchain requires
regenerating and reviewing evidence. Application runtime images are unchanged.

Configure `LCFS_DB_HOST`, `LCFS_DB_PORT`, `LCFS_DB_USER`, `LCFS_DB_PASS`, and
`LCFS_DB_BASE` for the intended isolated database. Supply secrets through approved
environment/secret storage, not command history. Mount approved evidence storage
at `/evidence` and join the isolated database's Docker network. Example commands
inside the tooling container:

```bash
python -m lcfs.db.migrations.inventory capture \
  --phase migrations --source-commit <exact-source-commit> \
  --table public.reference_table --output /evidence/migrations
python -m lcfs.db.migrations.inventory capture \
  --phase initialized --source-commit <exact-source-commit> \
  --table public.reference_table --output /evidence/initialized
python -m lcfs.db.migrations.inventory compare \
  /evidence/initialized /evidence/candidate > /evidence/equivalence.diff
python -m lcfs.db.migrations.inventory capture \
  --phase production-copy --source-commit <exact-source-commit> \
  --output /evidence/production-schema
python -m lcfs.db.migrations.inventory compare --schema-only \
  /evidence/initialized /evidence/production-schema > /evidence/production-drift.diff
```

Repeat `--table` for verified migration-owned tables, using catalog-qualified
identifiers (including SQL identifier quotes when needed). Populated materialized
view contents are always included in non-production capture; unpopulated MVs are
identified in the inventory and never queried. `--all-tables` is an alternative
**only for an isolated, unseeded old-chain database**: its rows are migration-owned
by construction. Capture does not determine row provenance or sanitize a seeded
database. Unknown tables, ambiguous selection, and any attempted evidence overwrite
fail explicitly.

Construct two disposable reference databases separately: one from the pinned old
chain alone, one from that chain plus the existing `manage_views.py` initialization,
**without environment seeders**. Do not use application startup as a reconstruction
shortcut: it seeds data and recreates views. The approved #5330 reference had
18 ordinary views before initialization, 48 afterward, and 8 MVs at commit
`e6c59de44cc3abd9a6a00c332e499cea47c77dd9`, head `aab3c45095c8`.
Refresh the exact commit/head, object counts, PostgreSQL/extension versions, and
role setup when the chain advances; these historical counts are not assertions
about today's checkout. Capture both states and report their differences rather
than concealing the initialization delta.

For this tooling change, the refreshed reference is commit
`607307423f32d8ab462dac344a4089cc195b0bde`, head `54225e1186e5`.
Its unseeded initialized state still has 48 ordinary views and 8 MVs.

Capture uses a read-only repeatable-read transaction and passes its exported
snapshot to `pg_dump`. **Quiesce writers, DDL, MV refreshes, and sequence consumers**
throughout capture. Sequence values are not MVCC snapshot-consistent; exported
snapshots cannot freeze `nextval`, `setval`, or sequence caches. There is no promise
of consistent live sequence capture. Production-copy mode reads neither application
rows/MV contents nor live sequence values, and rejects row selection.

The schema dump retains ownership, grants, and comments. Catalog evidence includes
roles/memberships and database/role-database settings (but no password hashes),
database/schema/relation/column grants,
default privileges, views/MVs and indexes, functions, trigger enabled states, enum
label order, sequence definitions/ownership, extensions, and dependency edges.
Use an approved account with catalog access, schema usage, and sufficient table
privileges for `pg_dump`'s locks; non-production capture additionally needs SELECT
on selected tables, populated MVs, and sequences. RLS-filtered exports fail rather
than silently omit rows. `pg_dump` does not export cluster role creation SQL;
role inventory must be reviewed separately before reconstruction.

Evidence directories/files are created with modes 0700/0600. Keep row evidence in
approved storage; never commit application data or production copies. JSON rows
are stored as PostgreSQL JSON text to retain numeric precision; row multisets are
sorted without deduplication. Catalog identities are sorted, but semantic arrays
(enum labels, ACLs, role settings) and dump ordering remain intact. The only dump
normalization removes the random outer `psql` restriction keys. Comparison prints
all differences and exits nonzero on drift or missing evidence; retain both stdout
and stderr. Capture writes `metadata.json` last; comparisons require complete
capture metadata, including in schema-only mode. Provenance metadata is retained
for review, not treated as schema.
Production evidence requires `--schema-only`; it cannot pass a full equivalence check.

Run the focused inventory and activated-baseline tests against the verifier's
separate pinned, ephemeral PostgreSQL service (not the shared/default Compose
project):

```bash
bash scripts/verify-activated-baseline.sh
```

Integration fixtures create/drop only their unique disposable databases and roles.
They skip outside this explicit test host; the Compose verifier runs them all.

## Project structure

```bash
$ tree "lcfs"
lcfs
├── conftest.py  # Fixtures for all tests.
├── db  # module contains db configurations
│   ├── migrations  # Alembic migrations used to seed the database.
│   └── models  # Package contains different models for ORMs.
├── __main__.py  # Startup script. Starts uvicorn.
├── services  # Package for different external services such as redis, S3, CHES, etc.
├── settings.py  # Main configuration settings for project.
├── static  # Static content.
├── tests  # Tests for project.
└── web  # Package contains web server. Handlers, startup config.
    ├── api  # Package with all handlers.
    │   └── router.py  # Main router.
    ├── application.py  # FastAPI application configuration.
    └── lifetime.py  # Contains actions to perform on startup and shutdown.
```

## Configuration

This application can be configured with environment variables.

You can create `.env` file in the root directory and place all
environment variables here.

All environment variables should start with "LCFS\_" prefix.

For example if you see in your "lcfs/settings.py" a variable named like
`random_parameter`, you should provide the "LCFS_RANDOM_PARAMETER"
variable to configure the value. This behaviour can be changed by overriding `env_prefix` property
in `lcfs.settings.Settings.Config`.

You can read more about BaseSettings class here: https://pydantic-docs.helpmanual.io/usage/settings/

## Pre-commit

To install pre-commit simply run inside the shell:

```bash
pre-commit install
```

pre-commit is very useful to check your code before publishing it.
It's configured using .pre-commit-config.yaml file.

By default it runs:

- black (formats your code);
- mypy (validates types);
- isort (sorts imports in all files);
- flake8 (spots possibe bugs);

You can read more about pre-commit here: https://pre-commit.com/

## Rate limiting

Public (unauthenticated) endpoints are protected by a Redis-backed
fixed-window rate limiter that shares state across every replica via
the existing `redis_url` connection. The limiter is wired into the
`public_view_handler` decorator, so any route decorated with it is
automatically capped at the global default
(`LCFS_RATE_LIMIT_DEFAULT_TIMES` requests per
`LCFS_RATE_LIMIT_DEFAULT_SECONDS` seconds, default `60 / 60`).

Routes decorated with `view_handler` (i.e. all authenticated routes)
are **not** rate-limited by default. Health (`/api/health`) and
Prometheus (`/metrics`) endpoints are also exempt because they do not
use `public_view_handler`.

### Tighten a public route

```python
from lcfs.web.core.decorators import public_view_handler
from lcfs.web.core.rate_limit import RateLimit

@router.post("/expensive-export")
@public_view_handler(rate_limit=RateLimit(times=5, seconds=60))
async def expensive_export(request: Request, ...):
    ...
```

### Key on user instead of IP (for authenticated public-ish routes)

```python
@public_view_handler(rate_limit=RateLimit(times=30, seconds=60, scope="user"))
```

`scope="user"` falls back to the IP when the request is anonymous.

### Opt a route out entirely

```python
from lcfs.web.core.rate_limit import RATE_LIMIT_EXEMPT

@public_view_handler(rate_limit=RATE_LIMIT_EXEMPT)
async def cheap_endpoint(...):
    ...
```

### Tuning knobs (env vars)

| Variable                          | Default | Purpose                                                                                                                         |
| --------------------------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `LCFS_RATE_LIMIT_ENABLED`         | `True`  | Master kill-switch.                                                                                                             |
| `LCFS_RATE_LIMIT_DEFAULT_TIMES`   | `60`    | Global per-window cap.                                                                                                          |
| `LCFS_RATE_LIMIT_DEFAULT_SECONDS` | `60`    | Global window size, in seconds.                                                                                                 |

The limiter keys on `request.client.host`, which Uvicorn populates from
`X-Forwarded-For` because the app is started with `--proxy-headers
--forwarded-allow-ips="*"` (see `lcfs/__main__.py`). That `*` is safe
only under the assumption that LCFS pods are never directly reachable
from the internet — the OpenShift router is the only possible TCP peer.
If a pod is ever exposed via a NodePort/LoadBalancer that bypasses the
router, tighten `forwarded_allow_ips` to the router subnet or header
spoofing becomes trivial.

The limiter is best-effort: if Redis is unreachable the request is
allowed through and a warning is logged, rather than failing closed.

## Migrations

### Frozen baseline cutover (#5777)

The sole active revision is `54225e1186e5` (`down_revision = None`), reusing
the locally reviewed #5773 rehearsal head from main commit `607307423` and
its frozen PostgreSQL 17.12 schema and migration-owned data from
`lcfs/db/migrations/baseline_assets/`. It creates 48 ordinary views and eight
materialized views. Old revisions remain available in Git history, not in
`versions/`. Baseline upgrade rejects a nonempty application schema; downgrade
is deliberately unsupported and raises without dropping anything. For local
development, use the explicitly named disposable database reset below instead.

An existing environment **verified to be at `54225e1186e5` must not be
stamped or have baseline DDL rerun**: `alembic upgrade head` is a no-op there.
This candidate is not a team freeze or authorization to deploy. Before any rollout,
coordinate the migration freeze and verify that each deployed database reaches
the agreed cutover head through the old Alembic chain **before** deploying
code that removes its history. `main` is the source for normal promotion to
`release`; independent source-branch head alignment is not a release gate.
If the agreed migration head advances, recapture and review #5773 assets
before activation. Rebase every open migration-bearing PR onto the new
baseline, and compare a production-copy schema with the approved old-chain
evidence. The parent #5330 empty-autogenerate
gate remains blocked on #5775 ORM/schema alignment; do not suppress that drift
or interpret this cutover as production approval. A fresh baseline restore
requires the migration to execute as the captured `lcfs` owner, so Alembic's
version table and extensions retain the same owner as the frozen schema.
That effective role needs `SET` privilege on `session_replication_role`, plus
`CREATEROLE` unless
`basic_lcfs_reporting_role` is already preprovisioned. Both frozen SQL assets
must run inside Alembic's transaction; preflight rejects missing privileges and
a nonempty application schema before baseline DDL.

Run `bash scripts/verify-activated-baseline.sh` from the repository root for
the pinned, isolated Docker verification of the unchanged asset-only restore
against the original reference's four-file SHA-256 fingerprint manifest and
the strictly constrained UTC-year fresh-activation transformation,
repeated no-op upgrades, nonempty-schema rejection, offline SQL execution,
unsupported downgrade, reset, and the development seed/view startup path used
by Cypress. The original reference capture is **not** committed or mounted in
CI; the full archived evidence remains local pending a designated durable,
restricted reviewer store.

#### Reviewer rehearsal and release sequence

The following checkout procedure applies only after the parent and child
changes have been published. The currently published draft does not contain
the unpublished reference-free verifier described here.

From a **new, empty checkout directory**, inspect the stacked draft and run
only its disposable Docker verifier (Docker and GitHub CLI required):

```bash
gh repo clone bcgov/lcfs lcfs-baseline-review
cd lcfs-baseline-review
gh pr checkout 5799 --repo bcgov/lcfs
gh pr view 5799 --repo bcgov/lcfs --json baseRefName,headRefOid,isDraft \
  --jq '{base: .baseRefName, head: .headRefOid, draft: .isDraft}'
git rev-parse HEAD
git merge-base --is-ancestor origin/issue-5773-generate-frozen-alembic-baseline HEAD
bash scripts/verify-activated-baseline.sh
```

For this rehearsal, expect base `issue-5773-generate-frozen-alembic-baseline`,
draft `true`, and the same head SHA from `gh` and `git rev-parse`.
The merge-base check must exit 0; recheck the base/head after any
stack update. The stack is
[#5779](https://github.com/bcgov/lcfs/pull/5779) →
[#5797](https://github.com/bcgov/lcfs/pull/5797) →
[#5799](https://github.com/bcgov/lcfs/pull/5799); retarget each child after
its parent merges. The verifier builds a disposable `postgres:17.12-trixie`
Compose project with a unique name, uses tmpfs storage, and cleans it up.
It first restores the unchanged frozen assets and checks comparator-normalized
catalog/schema plus exact rows, populated MVs and sequence states against the
committed fingerprint manifest. It then captures fresh Alembic activations at
controlled 2026, 2027 and boundary instants (including UTC-offset crossings)
and requires every difference from the verified restore to be exactly the
source-derived `report_opening.create_supplemental_enabled` values. It also
tests repeated upgrades at a different injected year without changes, proving
that an existing head is a no-op, and checks 48 public views, eight MVs,
offline SQL, a rejected nonempty database, and the dev seed/view path. Read
the adjacent `README.md` and `provenance.json` for capture
provenance, digest semantics and the reproducible isolated asset-only
restore command. A fresh replay of the old chain generates different
timestamps and can change year-dependent business rows: it is **not** an
exact full-row oracle. Do not normalize those
timestamps or claim that matching a digest grants access to the original
row-level evidence. Exact raw old-chain review/diff needs the archived
reference; there is no designated durable restricted store yet. This
rehearsal never connects to a deployed database or runs a live stamp.

The verifier prints its restricted evidence location on exit. By default it
creates a new mode-0700 directory under
`${XDG_STATE_HOME:-$HOME/.local/state}/lcfs-baseline-verify/`; optionally set
`LCFS_BASELINE_EVIDENCE_DIR` to an **absolute, unused path outside Git** whose
parent already exists. It retains complete build, pytest, Compose and cleanup
logs, pytest's locally captured catalogs/rows/MVs/sequence states, command
and exit status, source HEAD/dirty-file list, original capture provenance,
frozen SQL, fingerprint, verifier and comparator SHA-256 hashes,
PostgreSQL version and Docker
image references/IDs on success **and failure**. Logs remain in private
files; on test failure, CI prints only the exit status and sanitized failing
test identifiers, not row-level diffs or tracebacks. Failures before pytest
identify their stage without exposing the private build/database output.
Treat all
captures and logs as identifiable application data; do not commit them.
CI runners discard their full local diagnostics when the job ends: a designated
restricted artifact store/access policy is still required for durable
review of CI failures or the original raw reference archive.

The combined, unpublished parent/child implementation passed **81 focused
tests** in pinned disposable Docker locally; CI has **not** run against it.
That dirty-tree rehearsal is not independently reproducible from its recorded
HEAD and input hashes alone. Reviewable evidence must be generated from a clean
checkout of the exact published candidate; retain its HEAD and all verifier
logs in the approved restricted archive.
The full backend suite passed locally in the disposable Docker layout
(**5,762 passed, 12 skipped**). The earlier pinned baseline CI check passed on
implementation head `236262183` **before** the reference-capture removal.
Authenticated Cypress suites were not run, and the separate dependency audit
failed on locked Pillow 13.0.0. Do not interpret these focused/local checks as
clearing CI, the pending owner approval for the reviewed catalog
normalization policy, or the production-copy gate.

An empty disposable restore must run as effective `lcfs` (owner of the
schema, `uuid-ossp` and Alembic version table), with `SET` on
`session_replication_role` and `CREATEROLE` unless
`basic_lcfs_reporting_role` is preprovisioned. `SET ROLE lcfs` permission
alone does not satisfy the owner check. For an **existing** database already
at the agreed reused head, verify its revision and schema through the
approved read-only deployment procedure: upgrading it to the *same* head
does nothing, with no baseline SQL and **no stamp**. The Docker verifier
proves this on its own disposable database, not on a production copy.

For the actual cutover, #5774 must first refresh the open migration-PR
inventory and coordinate the team freeze/head; finish the old-chain upgrade
on **each deployed database**, confirm its recorded head, and compare a
production copy with the approved frozen reference. Independently clear the
#5775 empty-autogenerate drift, production-copy and rollout approvals,
the separate dependency-audit failure, and durable restricted evidence
archive gap. Keep a verified pre-cutover backup/snapshot, the previous
application image and its historical migration files available for recovery.
Only after those gates are cleared should the stack be merged in order and
promoted from `main` to `release` by the authorized release owner. Existing
databases at the agreed head must not replay the baseline or be stamped;
new empty databases use the baseline once with the required role.
If deployment must be reversed while the database is still at that same
head and no incompatible writes or later migrations occurred, retain/use the
prior image and old chain under the approved rollback plan. Otherwise use
the reviewed backup/recovery plan; **do not run Alembic downgrade or the
disposable `migrate.sh -s` reset on a deployed database**. This is an
ordering checklist, not approval to merge or deploy this rehearsal draft.

## Documentation for `migrate.sh`

### Purpose

The `migrate.sh` script generates migrations, upgrades the database, and recreates a disposable local development database. The single baseline revision does not support downgrades.

### Features

- **Virtual Environment Management**: Automatically creates and manages a virtual environment for migration operations.
- **Dependency Management**: Installs project dependencies using Poetry.
- **Migration Generation**: Generates Alembic migration files based on SQLAlchemy model changes.
- **Database Upgrade**: Upgrades the database schema to a specified revision or the latest version.
- **Local Reset**: Drops and recreates an explicitly named, matching disposable local development database, then upgrades and seeds it. All data in that database is lost.

### Usage

1. **Make Script Executable**

```bash
chmod +x migrate.sh
```

2. **Generating Migrations**
   Generate a new migration with a descriptive message:

```bash
./migrate.sh -g "Description of changes"
```

3. **Upgrading Database**
   Upgrade the database to a specific revision or to the latest version:

```bash
./migrate.sh -u [revision]
```

Omit `[revision]` to upgrade to the latest version (head).

4. **Resetting a disposable local development database**
   Ensure `APP_ENVIRONMENT=dev`, `LCFS_DB_HOST` is `localhost`, `127.0.0.1`, `::1`, or the isolated Compose service `db`/`inventory-db`, and `LCFS_DB_BASE` names a dedicated disposable database (`lcfs_dev_*`, never the default `lcfs`). Pass that same name explicitly:

```bash
LCFS_DB_BASE=lcfs_dev_my_work ./migrate.sh -s lcfs_dev_my_work
```

`-s` requires the database name and refuses mismatches, other environment/host values, and other database names. It connects to the `postgres` maintenance database to drop and create the target without `FORCE` or terminating connections. Active connections cause the drop to fail; close them and retry only when it is safe. An upgrade or seed error stops the reset, leaving the database available for diagnosis. This is **not** a rollback or production recovery procedure. `-d` is unsupported because the baseline cannot be downgraded.

5. **Help Manual**
   Display the help manual for script usage:

```bash
./migrate.sh -h
```

### Notes

- Use the Python version specified in `.python-version` and install Poetry.
- The script assumes that it is located in the same directory as `alembic.ini`.
- Always test migrations in a development environment before applying them to production.
- The script installs dependencies with Poetry before running migrations or reset.

## Running Tests

To ensure the quality and correctness of the code, it's important to run tests regularly. This project uses `pytest` for testing. Follow these steps to run tests on your local machine:

### Prerequisites

Before running the tests, ensure the following prerequisites are met:

1. **PostgreSQL Instance**: A running instance of PostgreSQL is required. Ideally, use the provided `docker-compose` file to start a PostgreSQL container. This ensures consistency in the testing environment.

2. **Python Environment**: Make sure your Python environment is set up with all necessary dependencies. This can be achieved using Poetry:

    ```bash
    poetry install
    ```

### Running Tests with Pytest

The project's tests can be executed using the `pytest` command. Our testing framework is configured to handle the setup and teardown of the test environment automatically. Here's what happens when you run the tests:

- **Test Database Setup**: A test database is automatically created. This is separate from your development or production databases to avoid any unintended data modifications.

- **Database Migrations**: Alembic migrations are run against the test database to ensure it has the correct schema.

- **Data Seeding**: The `test_seeder` is used to populate the test database with necessary data for the tests.

- **Test Execution**: All test cases are run against the configured test database.

- **Teardown**: After the tests have completed, the test database is dropped to clean up the environment.

To run the tests, use the following command in your terminal:

```bash
poetry run pytest -s -v
```

Options:

- `-s`: Disables per-test capturing of stdout/stderr. This is useful for observing print statements and other console outputs in real time.
- `-v`: Verbose mode. Provides detailed information about each test being run...
