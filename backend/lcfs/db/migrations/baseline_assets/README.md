# Frozen baseline candidate for #5773 (inactive)

Reference: main commit `607307423f32d8ab462dac344a4089cc195b0bde`,
Alembic head `54225e1186e5`, PostgreSQL/pg_dump 17.12. This directory is **not** an
Alembic revision. Keep the old chain intact until activation and removal can
be done atomically. This is a **local rehearsal**, not an agreed team migration
freeze or approval to deploy; recapture all assets if the agreed cutover head
changes.

- `provenance.json` records the immutable main-source and tooling archives and
  image digests used to produce the reference. The captured reference was
  compared against a repeat capture of the same database before export.
- `reference/` contains the catalog, schema-only `pg_dump`, all non-Alembic
  table rows, populated MV rows, sequence settings/state and provenance from
  the **old migrations + existing view initialization** rehearsal database.
- `migrations-only/` captures a separate old-chain-only database, before view
  initialization, solely to distinguish its 19 ordinary views from the
  29 startup-only ordinary views. Both states have eight materialized views.
  The issue's original `aab3c45095c8`/`e6c59de44` provenance instead had 18
  migration-time and 30 startup-only views; `e24a1f8ab61c` moved
  `vw_fuel_code_base` into the migration-time state.
- `schema.sql` is the executable dependency-ordered schema dump, with the
  reporting role created before grants and the 76 explicit owner-only table
  ACLs restored from the catalog (pg_dump omits them). It contains all 48
  ordinary views and eight materialized views, along with their indexes,
  functions, triggers, enums, extensions, sequence definitions, and grants.
- `data.sql` contains **only** rows in the unseeded reference capture,
  including 1,787 audit records. It loads the literal PostgreSQL JSONB row
  representations from `reference/rows.json` with
  `jsonb_populate_recordset`, locally suppressing triggers during the insert
  so replay does not create duplicate audit rows. It restores the captured sequence
  values and then refreshes the eight MVs in catalog dependency order. The
  restored rows, MV contents and sequence states compare exactly to the
  captured reference. Neither development, pytest nor Cypress seeders ran.
- `cold-restored/` captures an asset-only restore with no Alembic table;
  `cold-comparison.diff` retains the five expected missing dependency edges
  for `public.alembic_version`. Its metadata has **no** Alembic revision.
- `restored/` captures that disposable database after adding the Alembic
  bookkeeping table and head row, as Alembic would during an upgrade.
  `comparison.txt` records the exact passing comparison and evidence digests.

## Capture and restore contract

The BEFORE reference was produced from an immutable archive of **main**
`607307423f32d8ab462dac344a4089cc195b0bde`, not from this older tooling
checkout (`0939a24cc`). In a disposable PostgreSQL 17.12 database named
`baseline_check`, the runner applied that archived revision chain through
`54225e1186e5`, ran `lcfs/db/sql/manage_views.py` without seeders, then ran
`lcfs.db.migrations.inventory capture --phase initialized --all-tables`
with the main commit as `--source-commit`. A second capture from the same
database matched before cleanup. `migrations-only/` was captured before
running the view initializer. The immutable source/tooling archive and image
digests are in `provenance.json`.

To reproduce the **restoration** in another isolated PostgreSQL 17.12
database, create the empty `baseline_check` database as role `lcfs`, then
apply `schema.sql` and `data.sql` in that order with `psql -v ON_ERROR_STOP=1
-1 -q` (or in one asyncpg transaction). Do not run these assets on an existing
database. The schema creates the reporting role before applying the dump.
The pg_dump session settings and data-load replication role use transaction-
local settings; **both assets require an explicit transaction**. Each asset
restores its caller's settings before returning within that transaction,
including `search_path`, `default_tablespace` and
`default_table_access_method` before Alembic writes its version row. Settings
also return to their prior session values after commit or rollback.
Both frozen SQL files use only ASCII bytes: non-ASCII view/comment literals
use PostgreSQL `E'...'` Unicode escapes (safe even when the caller has
`standard_conforming_strings = off`) and captured JSONB rows use JSON Unicode
escapes. This preserves exact Unicode values even when a client sends the
entire file as one query while using LATIN1; the server parses and converts
the whole query before it processes an embedded `SET LOCAL`. Schema and data
still set UTF-8 client encoding locally and restore the caller's settings
before returning.
Restoring the SQL alone does not create `public.alembic_version`; Alembic
normally creates and stamps that table itself. The evidence runner explicitly
added its equivalent **only in the disposable restore database** before the
`restored/` capture:

```sql
CREATE TABLE public.alembic_version (
    version_num varchar(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);
INSERT INTO public.alembic_version VALUES ('54225e1186e5');
```

It then captured `--phase initialized --source-commit
607307423f32d8ab462dac344a4089cc195b0bde --all-tables` and compared
the resulting catalog, schema, rows/MVs and sequences against `reference/`.
Here `initialized` labels the **database state**, not a second execution of
`manage_views.py` on the restored database; the restored capture's
`source_commit` identifies the frozen asset provenance, not a replay of the
old chain. The cold asset-only catalog differs only by the five Alembic-owned
dependency edges; no application-object difference is normalized away.
The data load uses `session_replication_role`, which requires superuser or
explicit `SET` permission. Creating `basic_lcfs_reporting_role` requires
`CREATEROLE` (or superuser); a migration role without that privilege needs
the reporting role preprovisioned before the baseline. Activation must check
these privileges and enforce empty-database, transactional execution.

Migration-generated timestamps, including those in audit records, are
**literal values captured from this one approved database**, not values
recomputed using `now()` on baseline upgrade. This is necessary for exact
row-for-row comparison: independently replaying the old migrations produces
different wall-clock timestamps. Neither frozen SQL asset imports live ORM
metadata or reads `metabase.sql`; the subsequent activation revision must
execute these frozen files without running startup view initialization again.
The baseline is for **empty** databases only; existing databases must never
replay the schema/data.

Captured rows include one migration-produced system account with a
`lcfs.gov.bc.ca` email and 35 notification email templates; the account and
templates also occur in migration audit records. Treat the evidence as
identifiable application data during review, even though no development,
pytest, Cypress or production-copy data was included.

The comparator retains raw captures but excludes PostgreSQL-generated TOAST
and internal FK-trigger OIDs from the comparison, identifies view dependencies
by referenced column name rather than relation-specific attribute numbers,
and normalizes the PostgreSQL 17 `ANY ((ARRAY[...])::text[])` deparser
round-trip to its equivalent text-array rendering. All application objects,
grants, comments, rows, populated MV contents and sequence states remain
strictly compared. This explains why a direct byte comparison of independent
catalog dumps is not meaningful; the raw reference and restored evidence
remain available for review. `reference/schema.sql` and
`restored/schema.sql` show the eight constraint/view deparser round-trips.

The assets were exercised in separate Docker Compose projects using
`docker-compose.migration-inventory.yml`: old-chain upgrade and view
initialization for the reference, schema/data restoration on another
PostgreSQL server, and `python -m lcfs.db.migrations.inventory compare
/evidence/baseline_assets/reference /evidence/baseline_assets/restored`.
Both assets also execute together inside one transaction through asyncpg,
the Alembic driver's underlying PostgreSQL client. A focused synthetic
Alembic upgrade test executes both assets with a nondefault `search_path`,
checks unqualified SQL, a following table under caller-selected tablespace
and access method, and restored caller settings before and after commit, then
verifies Alembic's actual version-row insert after the revision returns.
