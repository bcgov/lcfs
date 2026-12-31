"""Allow the "Information updated" DA/EOC submission sub-status (#5545).

Per-EOC information requests record "Information requested" when raised and
"Information updated" once the proponent has answered the last open request
on the submission (#5503).

Revision ID: 54225e1186e5
Revises: 4aa25ba02e6f
Create Date: 2026-12-15 09:00:00.000000
"""

from alembic import op

revision = "54225e1186e5"
down_revision = "4aa25ba02e6f"
branch_labels = None
depends_on = None

_TABLE = "da_eoc_submission_history"
_CONSTRAINT = "ck_da_eoc_submission_history_sub_status"


def _replace(allowed: str) -> None:
    op.drop_constraint(op.f(_CONSTRAINT), _TABLE, type_="check")
    op.create_check_constraint(
        op.f(_CONSTRAINT),
        _TABLE,
        "sub_status IS NULL OR (event = 'SUB_STATUS_CHANGE' AND "
        f"sub_status IN ({allowed}))",
    )


def upgrade() -> None:
    _replace(
        "'Assigned', 'Under Review', 'Information requested', 'Information updated'"
    )


def downgrade() -> None:
    # Rows recorded as "Information updated" would violate the old
    # constraint. They mark a finished per-EOC cycle, so they become a clear.
    op.execute(
        f"UPDATE {_TABLE} SET sub_status = NULL "
        "WHERE sub_status = 'Information updated'"
    )
    _replace("'Assigned', 'Under Review', 'Information requested'")
