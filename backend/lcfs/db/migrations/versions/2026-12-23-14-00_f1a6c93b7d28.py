"""Retire the designated action review status machine (#5760).

- Drops evidence_submission and evidence_submission_status, which no API ever
  used. It refuses while either holds a row that would be lost: anything in
  evidence_submission, or a status other than the four seeded ones.
- Designated actions still at a status of the old review take their package's
  status, as #5758 has it. Each change writes a history row naming the old
  status, which downgrade uses to put it back.
  - An action Approved or Rejected with no portal submission keeps that
    status: nothing else records the decision.
  - designated_action_status keeps every row, because history points at them.

It also refuses while the #5755 backfill (lcfs.scripts.
da_eoc_review_status_backfill) still has a review to move onto its submission:
that script reads the statuses this migration replaces. Run it first.

Revision ID: f1a6c93b7d28
Revises: c4e8a1f6d205
Create Date: 2026-12-23 14:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "f1a6c93b7d28"
down_revision = "c4e8a1f6d205"
branch_labels = None
depends_on = None

# Marks the history rows this migration writes.
_MARKER = "f1a6c93b7d28"

_SEEDED_STATUSES = "('Submitted', 'Under review', 'Accepted', 'Rejected')"

# Steps of the old review. They mean nothing once review runs on submissions.
_REVIEW_STEPS = """(
    'Submission received', 'Information requested', 'Recommended to manager',
    'Not recommended', 'Recommended to director', 'Returned'
)"""

_LATEST_SUBMISSION = """
    SELECT DISTINCT ON (s.designated_action_id)
           s.designated_action_id, s.da_eoc_submission_id, s.status
      FROM da_eoc_submission s
     WHERE s.status <> 'Draft'
     ORDER BY s.designated_action_id, s.da_eoc_submission_id DESC
"""

# The reviews the #5755 backfill would still move, by the same rules.
_PENDING_BACKFILL = f"""
    SELECT count(*)
      FROM ({_LATEST_SUBMISSION}) latest
      JOIN designated_action da
        ON da.designated_action_id = latest.designated_action_id
      JOIN designated_action_status das
        ON das.designated_action_status_id = da.current_status_id
     WHERE latest.status = 'Submitted'
       AND NOT EXISTS (
           SELECT 1 FROM da_eoc_submission_history r
            WHERE r.da_eoc_submission_id = latest.da_eoc_submission_id
              AND r.event = 'REVIEW_STATUS_CHANGE'
       )
       AND (
           das.status IN ('Recommended to manager', 'Not recommended',
                          'Recommended to director', 'Rejected')
           OR (das.status = 'Approved' AND da.transaction_id IS NOT NULL)
           OR (das.status = 'Returned' AND (
               SELECT h.event FROM designated_action_history h
                WHERE h.designated_action_id = da.designated_action_id
                  AND h.event IN ('RETURNED_TO_MANAGER', 'RETURNED_TO_ANALYST')
                ORDER BY h.designated_action_history_id DESC
                LIMIT 1
           ) = 'RETURNED_TO_MANAGER')
       )
"""


def _refuse_if(query: str, message: str) -> None:
    count = op.get_bind().execute(sa.text(query)).scalar_one()
    if count:
        raise RuntimeError(f"Migration {revision} stopped: {message} ({count} found).")


def upgrade() -> None:
    # Nothing can be added between the check and the drop.
    op.execute(
        "LOCK TABLE evidence_submission, evidence_submission_status "
        "IN ACCESS EXCLUSIVE MODE"
    )
    _refuse_if(
        "SELECT count(*) FROM evidence_submission",
        "evidence_submission holds rows. Decide what to keep before dropping it",
    )
    _refuse_if(
        "SELECT count(*) FROM evidence_submission_status "
        f"WHERE status NOT IN {_SEEDED_STATUSES}",
        "evidence_submission_status holds statuses that were not seeded",
    )
    _refuse_if(
        _PENDING_BACKFILL,
        "run the #5755 backfill (lcfs.scripts.da_eoc_review_status_backfill) "
        "first, there are reviews to move onto their submissions",
    )

    op.execute(f"""
        WITH plan AS (
            SELECT da.designated_action_id,
                   das.status AS from_status,
                   CASE
                       WHEN da.pending_change_order_id IS NOT NULL
                           THEN 'Not started'
                       WHEN ls.status IN ('Underway', 'Change order draft')
                           THEN 'Underway'
                       WHEN ls.status = 'Completed' THEN 'Completed'
                       WHEN ls.status = 'Canceled' THEN 'Cancelled'
                       ELSE 'Not started'
                   END AS to_status
              FROM designated_action da
              JOIN designated_action_status das
                ON das.designated_action_status_id = da.current_status_id
              JOIN initiative_agreement ia
                ON ia.initiative_agreement_id = da.initiative_agreement_id
              LEFT JOIN initiative_agreement_lifecycle_status ls
                ON ls.initiative_agreement_lifecycle_status_id
                   = ia.lifecycle_status_id
              LEFT JOIN ({_LATEST_SUBMISSION}) latest
                ON latest.designated_action_id = da.designated_action_id
             WHERE das.status IN {_REVIEW_STEPS}
                OR (das.status IN ('Approved', 'Rejected')
                    AND latest.designated_action_id IS NOT NULL)
        ),
        moved AS (
            UPDATE designated_action da
               SET current_status_id = target.designated_action_status_id,
                   update_user = 'system', update_date = now()
              FROM plan
              JOIN designated_action_status target
                ON target.status = plan.to_status
             WHERE da.designated_action_id = plan.designated_action_id
            RETURNING da.designated_action_id, da.group_uuid,
                      da.current_status_id, plan.from_status, plan.to_status
        )
        INSERT INTO designated_action_history
            (designated_action_id, designated_action_group_uuid, event,
             status_id, snapshot, create_user, update_user)
        SELECT designated_action_id, group_uuid, 'STATUS_CHANGE',
               current_status_id,
               jsonb_build_object('from_status', from_status,
                                  'to_status', to_status,
                                  'migration', '{_MARKER}'),
               'system', 'system'
          FROM moved
        """)

    op.drop_table("evidence_submission")
    op.drop_table("evidence_submission_status")


def _audit_columns():
    return [
        sa.Column(
            "create_date",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            comment=(
                "Date and time (UTC) when the physical record was created in "
                "the database."
            ),
        ),
        sa.Column(
            "update_date",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            comment=(
                "Date and time (UTC) when the physical record was updated in "
                "the database. It will be the same as the create_date until "
                "the record is first updated after creation."
            ),
        ),
        sa.Column(
            "create_user",
            sa.String(),
            nullable=True,
            comment="The user who created this record in the database.",
        ),
        sa.Column(
            "update_user",
            sa.String(),
            nullable=True,
            comment="The user who last updated this record in the database.",
        ),
    ]


def downgrade() -> None:
    op.create_table(
        "evidence_submission_status",
        sa.Column(
            "evidence_submission_status_id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
            comment="Unique identifier for the evidence submission status",
        ),
        sa.Column(
            "status",
            sa.String(100),
            nullable=False,
            comment=("Status value (e.g. Submitted, Under review, Accepted, Rejected)"),
        ),
        sa.Column(
            "description",
            sa.String(500),
            nullable=True,
            comment="Optional description of the status",
        ),
        sa.Column(
            "display_order",
            sa.Integer(),
            nullable=True,
            comment="Relative rank in display sorting order",
        ),
        *_audit_columns(),
        comment="Lookup table for evidence submission review statuses",
    )
    op.execute("""
        INSERT INTO evidence_submission_status
            (status, description, display_order, create_user, update_user)
        VALUES
            ('Submitted',    'Evidence has been submitted by the proponent', 10, 'system', 'system'),
            ('Under review', 'Evidence is being reviewed by an analyst',     20, 'system', 'system'),
            ('Accepted',     'Evidence has been accepted',                   30, 'system', 'system'),
            ('Rejected',     'Evidence has been rejected',                   40, 'system', 'system')
        """)
    op.create_table(
        "evidence_submission",
        sa.Column(
            "evidence_submission_id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
            comment="Unique identifier for the evidence submission",
        ),
        sa.Column(
            "designated_action_id",
            sa.Integer(),
            nullable=False,
            comment="Designated action the evidence was submitted against",
        ),
        sa.Column(
            "submission_date",
            sa.Date(),
            nullable=True,
            comment="Date the evidence was submitted",
        ),
        sa.Column(
            "current_status_id",
            sa.Integer(),
            nullable=False,
            comment="Current review status of the submission",
        ),
        sa.Column(
            "submission_method",
            sa.String(100),
            nullable=True,
            comment="How the evidence was submitted (e.g. email, portal)",
        ),
        sa.Column(
            "cover_letter_received",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
            comment="Whether a signed cover letter was received with the submission",
        ),
        sa.Column(
            "comments",
            sa.Text(),
            nullable=True,
            comment="Comments recorded against the submission",
        ),
        sa.Column(
            "submitted_by_user_id",
            sa.Integer(),
            nullable=True,
            comment="Submitting user when submitted through the application",
        ),
        sa.Column(
            "submitted_by",
            sa.String(500),
            nullable=True,
            comment=(
                "Display name of the submitter when not a system user "
                "(legacy/email submissions)"
            ),
        ),
        *_audit_columns(),
        sa.ForeignKeyConstraint(
            ["designated_action_id"],
            ["designated_action.designated_action_id"],
            name=op.f("fk_evidence_submission_designated_action_id"),
        ),
        sa.ForeignKeyConstraint(
            ["current_status_id"],
            ["evidence_submission_status.evidence_submission_status_id"],
            name=op.f("fk_evidence_submission_current_status_id"),
        ),
        sa.ForeignKeyConstraint(
            ["submitted_by_user_id"],
            ["user_profile.user_profile_id"],
            name=op.f("fk_evidence_submission_submitted_by_user_id_user_profile"),
        ),
        comment=(
            "Evidence packages submitted by proponents in support of a "
            "designated action; append-only submission history."
        ),
    )
    op.create_index(
        op.f("ix_evidence_submission_designated_action_id"),
        "evidence_submission",
        ["designated_action_id"],
    )
    op.create_index(
        op.f("ix_evidence_submission_current_status_id"),
        "evidence_submission",
        ["current_status_id"],
    )
    op.execute("SELECT ensure_audit_triggers();")

    # Put back the old review statuses, except where the action has moved with
    # its package since.
    op.execute(f"""
        UPDATE designated_action da
           SET current_status_id = old.designated_action_status_id,
               update_user = 'system', update_date = now()
          FROM designated_action_history h
          JOIN designated_action_status old
            ON old.status = h.snapshot ->> 'from_status'
         WHERE h.designated_action_id = da.designated_action_id
           AND h.snapshot ->> 'migration' = '{_MARKER}'
           AND h.status_id = da.current_status_id
           AND NOT EXISTS (
               SELECT 1 FROM designated_action_history later
                WHERE later.designated_action_id = h.designated_action_id
                  AND later.event = 'STATUS_CHANGE'
                  AND later.designated_action_history_id
                      > h.designated_action_history_id
           )
        """)
    op.execute(f"""
        DELETE FROM designated_action_history
         WHERE snapshot ->> 'migration' = '{_MARKER}'
        """)
