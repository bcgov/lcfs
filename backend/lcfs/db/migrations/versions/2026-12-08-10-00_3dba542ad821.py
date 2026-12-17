"""Ensure supplemental_renewable_initialized exists after the main back-merge.

c8e21f6a4d90 shipped to main beside this branch's chain and now sits beneath
it, so a database that applied this chain first never ran it. Add the column
here when it is missing, with c8e21f6a4d90's semantics: existing rows count as
initialized, new rows start uninitialized.

Revision ID: 3dba542ad821
Revises: c7d8e9f0a1b2
Create Date: 2026-12-08 10:00:00.000000
"""

from alembic import op

revision = "3dba542ad821"
down_revision = "c7d8e9f0a1b2"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "ALTER TABLE compliance_report_summary "
        "ADD COLUMN IF NOT EXISTS supplemental_renewable_initialized "
        "BOOLEAN NOT NULL DEFAULT true"
    )
    op.execute(
        "ALTER TABLE compliance_report_summary "
        "ALTER COLUMN supplemental_renewable_initialized SET DEFAULT false"
    )


def downgrade():
    # c8e21f6a4d90 owns the column; this repair cannot tell whether it added it.
    pass
