"""
DA/EOC review status backfill (#5755).

Review used to run on the designated action's status (#4898). It now runs on
the DA/EOC submission's own status, and the designated action's status no
longer changes during review. A designated action that was part-way through
the old review when #5755 deploys has its latest submission still at
Submitted. This backfill moves that submission to the status its action's
review had reached:

    Designated action status          Submission status
    --------------------------------  ----------------------
    Recommended to manager            Recommended by analyst
    Not recommended                   Recommended by analyst (not recommended)
    Returned (last returned by the
      Director to the manager)        Recommended by analyst
    Recommended to director           Recommended by manager
    Approved (credits issued)         Approved
    Rejected                          Rejected

Anything else (Not started, Submission received, Underway, Information
requested, Returned to the analyst, Cancelled) is already Submitted on the
submission, and is left alone. Only actions whose latest non-Draft submission
is Submitted are touched. The designated action's own status is not changed.

Each change writes a REVIEW_STATUS_CHANGE row to da_eoc_submission_history,
tagged ``backfill: "5755"`` and created by ``da-eoc-review-backfill``, with
the old and new status, so the audit trail shows it, and the rollback can
undo exactly what was changed. A submission leaving Submitted also gets a
sub-status clear, as the API writes.

The script never connects to the database. It writes three SQL files:

    cd backend
    poetry run python -m lcfs.scripts.da_eoc_review_status_backfill --out <dir>

- report.sql: read-only. Lists what the patch would change.
- patch.sql: one transaction. Reports, applies, reports again, and ends in
  ROLLBACK, so running it as is is a dry run. Change the last line to COMMIT
  for the real run.
- rollback.sql: one transaction that undoes a committed patch: each
  submission still at the status the patch set returns to its old status,
  and the patch's history rows are deleted. Ends in ROLLBACK as well.

Run per environment, through the usual patch process. Re-running the patch is
safe: a submission with any review step on it, this backfill's or a person's,
is skipped, so one returned to Submitted since stays there.
"""

import argparse
import sys
from pathlib import Path
from typing import List

AUDIT_USERNAME = "da-eoc-review-backfill"
BACKFILL_TAG = "5755"
REVIEW_EVENT = "REVIEW_STATUS_CHANGE"
SUB_STATUS_EVENT = "SUB_STATUS_CHANGE"

# Where each old designated action review status lands on the submission,
# and the analyst's recommendation it carries (None for no recommendation
# step). Returned is handled separately: it depends on who returned it.
STATUS_MAP = (
    ("Recommended to manager", "Recommended by analyst", True),
    ("Not recommended", "Recommended by analyst", False),
    ("Recommended to director", "Recommended by manager", True),
    ("Approved", "Approved", True),
    ("Rejected", "Rejected", None),
)
RETURNED_TO_MANAGER_STATUS = "Recommended by analyst"


def _case(column: str, index: int) -> str:
    def literal(value):
        if value is None:
            return "NULL"
        if isinstance(value, bool):
            return "TRUE" if value else "FALSE"
        return f"'{value}'"

    whens = "\n".join(
        f"            WHEN '{da_status}' THEN {literal(row[index])}"
        for row in STATUS_MAP
        for da_status in (row[0],)
    )
    return f"CASE {column}\n{whens}\n            ELSE NULL\n        END"


def plan_query() -> str:
    """One row per submission the patch would move: the action, the
    submission, its current status, the action's status, the target status
    and the recommendation."""
    to_status = _case("das.status", 1)
    recommendation = _case("das.status", 2)
    return f"""
SELECT * FROM (
    SELECT
        da.designated_action_id,
        latest.da_eoc_submission_id,
        latest.status AS from_status,
        das.status AS da_status,
        CASE
            WHEN das.status = 'Returned'
                AND last_return.event = 'RETURNED_TO_MANAGER'
                THEN '{RETURNED_TO_MANAGER_STATUS}'
            WHEN das.status = 'Approved' AND da.transaction_id IS NULL
                THEN NULL
            ELSE {to_status}
        END AS to_status,
        CASE
            WHEN das.status = 'Returned'
                AND last_return.event = 'RETURNED_TO_MANAGER'
                THEN TRUE
            ELSE {recommendation}
        END AS recommendation
    FROM (
        SELECT DISTINCT ON (s.designated_action_id)
            s.designated_action_id, s.da_eoc_submission_id, s.status
        FROM da_eoc_submission s
        WHERE s.status <> 'Draft'
        ORDER BY s.designated_action_id, s.da_eoc_submission_id DESC
    ) latest
    JOIN designated_action da
        ON da.designated_action_id = latest.designated_action_id
    JOIN designated_action_status das
        ON das.designated_action_status_id = da.current_status_id
    LEFT JOIN (
        SELECT DISTINCT ON (h.designated_action_id)
            h.designated_action_id, h.event
        FROM designated_action_history h
        WHERE h.event IN ('RETURNED_TO_MANAGER', 'RETURNED_TO_ANALYST')
        ORDER BY h.designated_action_id, h.designated_action_history_id DESC
    ) last_return
        ON last_return.designated_action_id = da.designated_action_id
    WHERE latest.status = 'Submitted'
      AND NOT EXISTS (
          SELECT 1 FROM da_eoc_submission_history r
          WHERE r.da_eoc_submission_id = latest.da_eoc_submission_id
            AND r.event = '{REVIEW_EVENT}'
      )
) plan
WHERE plan.to_status IS NOT NULL
ORDER BY plan.designated_action_id
""".strip()


def report_statement() -> str:
    return plan_query() + ";"


def patch_statements() -> List[str]:
    """Apply the plan: history rows first (they read the current status),
    then the submissions from those rows, then the sub-status clears."""
    return [
        f"""
INSERT INTO da_eoc_submission_history
    (da_eoc_submission_id, event, status, snapshot, create_user, update_user)
SELECT
    plan.da_eoc_submission_id,
    '{REVIEW_EVENT}',
    plan.to_status,
    jsonb_build_object(
        'action', 'backfill',
        'backfill', '{BACKFILL_TAG}',
        'from_status', plan.from_status,
        'to_status', plan.to_status,
        'da_status', plan.da_status,
        'recommendation', plan.recommendation
    ),
    '{AUDIT_USERNAME}',
    '{AUDIT_USERNAME}'
FROM ({plan_query()}) plan;
""".strip(),
        f"""
UPDATE da_eoc_submission s
SET status = h.status,
    update_user = '{AUDIT_USERNAME}',
    update_date = now()
FROM da_eoc_submission_history h
WHERE h.da_eoc_submission_id = s.da_eoc_submission_id
  AND h.event = '{REVIEW_EVENT}'
  AND h.create_user = '{AUDIT_USERNAME}'
  AND h.snapshot->>'backfill' = '{BACKFILL_TAG}'
  AND s.status = h.snapshot->>'from_status'
  AND NOT EXISTS (
      SELECT 1 FROM da_eoc_submission_history later
      WHERE later.da_eoc_submission_id = h.da_eoc_submission_id
        AND later.event = '{REVIEW_EVENT}'
        AND later.da_eoc_submission_history_id > h.da_eoc_submission_history_id
  );
""".strip(),
        f"""
INSERT INTO da_eoc_submission_history
    (da_eoc_submission_id, event, sub_status, snapshot, create_user, update_user)
SELECT
    h.da_eoc_submission_id,
    '{SUB_STATUS_EVENT}',
    NULL,
    jsonb_build_object(
        'backfill', '{BACKFILL_TAG}',
        'reason', 'Status changed to ' || h.status
    ),
    '{AUDIT_USERNAME}',
    '{AUDIT_USERNAME}'
FROM da_eoc_submission_history h
WHERE h.event = '{REVIEW_EVENT}'
  AND h.create_user = '{AUDIT_USERNAME}'
  AND h.snapshot->>'backfill' = '{BACKFILL_TAG}'
  AND NOT EXISTS (
      SELECT 1 FROM da_eoc_submission_history c
      WHERE c.da_eoc_submission_id = h.da_eoc_submission_id
        AND c.event = '{SUB_STATUS_EVENT}'
        AND c.create_user = '{AUDIT_USERNAME}'
        AND c.snapshot->>'backfill' = '{BACKFILL_TAG}'
  );
""".strip(),
    ]


def rollback_statements() -> List[str]:
    """Undo a committed patch. A submission that has moved on since (a real
    review step after the backfill) is left as it is."""
    return [
        f"""
UPDATE da_eoc_submission s
SET status = h.snapshot->>'from_status',
    update_user = '{AUDIT_USERNAME}-rollback',
    update_date = now()
FROM da_eoc_submission_history h
WHERE h.da_eoc_submission_id = s.da_eoc_submission_id
  AND h.event = '{REVIEW_EVENT}'
  AND h.create_user = '{AUDIT_USERNAME}'
  AND h.snapshot->>'backfill' = '{BACKFILL_TAG}'
  AND s.status = h.status
  AND NOT EXISTS (
      SELECT 1 FROM da_eoc_submission_history later
      WHERE later.da_eoc_submission_id = h.da_eoc_submission_id
        AND later.event = '{REVIEW_EVENT}'
        AND later.da_eoc_submission_history_id > h.da_eoc_submission_history_id
  );
""".strip(),
        f"""
DELETE FROM da_eoc_submission_history h
USING da_eoc_submission s
WHERE s.da_eoc_submission_id = h.da_eoc_submission_id
  AND h.create_user = '{AUDIT_USERNAME}'
  AND h.snapshot->>'backfill' = '{BACKFILL_TAG}'
  AND s.update_user = '{AUDIT_USERNAME}-rollback';
""".strip(),
    ]


def render(statements: List[str], title: str, *, report: bool) -> str:
    lines = [
        f"-- {title} (#5755), generated by lcfs.scripts.da_eoc_review_status_backfill",
        "-- Ends in ROLLBACK: a dry run. Change the last line to COMMIT to apply.",
        "BEGIN;",
        "",
    ]
    if report:
        lines += ["-- Before", report_statement(), ""]
    for statement in statements:
        lines += [statement, ""]
    if report:
        lines += ["-- After: should list nothing", report_statement(), ""]
    lines.append("ROLLBACK;")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.sql").write_text(
        "-- DA/EOC review status backfill report (#5755): read-only\n"
        + report_statement()
        + "\n"
    )
    (args.out / "patch.sql").write_text(
        render(patch_statements(), "DA/EOC review status backfill", report=True)
    )
    (args.out / "rollback.sql").write_text(
        render(
            rollback_statements(),
            "DA/EOC review status backfill rollback",
            report=False,
        )
    )
    print(f"Wrote report.sql, patch.sql and rollback.sql to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
