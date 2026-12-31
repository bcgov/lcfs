"""Complete and cancel initiative agreement packages (#5758).

- The lifecycle status Terminated is renamed Canceled, as epic #5498 has it.
- designated_action_status gains Completed: a designated action's status
  follows its package, so it needs one for a completed package.
- initiative_agreement_lifecycle_history gains a reason, required by the API
  when an agreement is canceled.
- Designated actions still Not started in a package that has been released
  become Underway, as they now do when a package is set Underway.

Revision ID: c4e8a1f6d205
Revises: b7e3d5a91c42
Create Date: 2026-12-23 10:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "c4e8a1f6d205"
down_revision = "b7e3d5a91c42"
branch_labels = None
depends_on = None

_STATUS_COMMENT = "Status value (e.g. Draft, Underway, Completed, {})"

# Marks the history rows this migration writes, so downgrade can undo exactly
# those designated actions.
_MARKER = "c4e8a1f6d205"


def _da_status(name: str) -> str:
    return (
        "(SELECT designated_action_status_id FROM designated_action_status "
        f"WHERE status = '{name}')"
    )


def _rename_lifecycle(old: str, new: str, description: str) -> None:
    op.execute(f"""
        UPDATE initiative_agreement_lifecycle_status
           SET status = '{new}', description = '{description}',
               update_user = 'system', update_date = now()
         WHERE status = '{old}'
        """)
    op.alter_column(
        "initiative_agreement_lifecycle_status",
        "status",
        existing_type=sa.String(100),
        existing_nullable=False,
        existing_comment=_STATUS_COMMENT.format(old),
        comment=_STATUS_COMMENT.format(new),
    )


def upgrade() -> None:
    _rename_lifecycle(
        "Terminated", "Canceled", "Agreement was canceled before completion"
    )

    op.execute("""
        INSERT INTO designated_action_status
            (status, description, display_order, create_user, update_user)
        SELECT 'Completed', 'The initiative agreement was completed', 95,
               'system', 'system'
         WHERE NOT EXISTS (
            SELECT 1 FROM designated_action_status WHERE status = 'Completed'
         )
        """)

    op.add_column(
        "initiative_agreement_lifecycle_history",
        sa.Column(
            "reason",
            sa.Text(),
            nullable=True,
            comment="Why the status was set; required when an agreement is canceled",
        ),
    )

    # A designated action an open change order added waits for acceptance.
    op.execute(f"""
        WITH moved AS (
            UPDATE designated_action da
               SET current_status_id = {_da_status("Underway")},
                   update_user = 'system', update_date = now()
              FROM initiative_agreement ia
              JOIN initiative_agreement_lifecycle_status ls
                ON ls.initiative_agreement_lifecycle_status_id
                   = ia.lifecycle_status_id
             WHERE ia.initiative_agreement_id = da.initiative_agreement_id
               AND ls.status IN ('Underway', 'Change order draft')
               AND da.pending_change_order_id IS NULL
               AND da.action_type <> 'DELETE'
               AND da.current_status_id = {_da_status("Not started")}
            RETURNING da.designated_action_id, da.group_uuid
        )
        INSERT INTO designated_action_history
            (designated_action_id, designated_action_group_uuid, event,
             status_id, snapshot, create_user, update_user)
        SELECT designated_action_id, group_uuid, 'STATUS_CHANGE',
               {_da_status("Underway")},
               jsonb_build_object('package_status', 'Underway',
                                  'migration', '{_MARKER}'),
               'system', 'system'
          FROM moved
        """)


def downgrade() -> None:
    # Undo the alignment for actions nothing has moved since.
    op.execute(f"""
        UPDATE designated_action da
           SET current_status_id = {_da_status("Not started")},
               update_user = 'system', update_date = now()
         WHERE da.current_status_id = {_da_status("Underway")}
           AND EXISTS (
               SELECT 1 FROM designated_action_history h
                WHERE h.designated_action_id = da.designated_action_id
                  AND h.snapshot ->> 'migration' = '{_MARKER}'
                  AND NOT EXISTS (
                      SELECT 1 FROM designated_action_history later
                       WHERE later.designated_action_id = h.designated_action_id
                         AND later.event = 'STATUS_CHANGE'
                         AND later.designated_action_history_id
                             > h.designated_action_history_id
                  )
           )
        """)
    op.execute(f"""
        DELETE FROM designated_action_history
         WHERE snapshot ->> 'migration' = '{_MARKER}'
        """)

    op.drop_column("initiative_agreement_lifecycle_history", "reason")

    # The Completed row cannot go while anything points at it. Actions and
    # history at Completed return to Underway, so this is lossy for them.
    for table, column in (
        ("designated_action", "current_status_id"),
        ("designated_action_history", "status_id"),
    ):
        op.execute(f"""
            UPDATE {table} SET {column} = {_da_status("Underway")}
             WHERE {column} = {_da_status("Completed")}
            """)
    op.execute("DELETE FROM designated_action_status WHERE status = 'Completed'")

    _rename_lifecycle("Canceled", "Terminated", "Agreement was ended before completion")
