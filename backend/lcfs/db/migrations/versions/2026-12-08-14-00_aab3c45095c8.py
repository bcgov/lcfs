"""Ensure supplemental_renewable_initialized exists after the v1.3.14 merge-back.

Main's c8e21f6a4d90 and its repair 3dba542ad821 now sit beneath this
branch's 5454e0c00002, so a database that applied this branch's chain first
(dev) never ran either of them. Add the column here when it is missing, with
c8e21f6a4d90's semantics: existing rows count as initialized, new rows start
uninitialized. Everywhere else the column already exists and this is a no-op.

Revision ID: aab3c45095c8
Revises: b61e4928c113
Create Date: 2026-12-08 14:00:00.000000
"""

from alembic import op

revision = "aab3c45095c8"
down_revision = "b61e4928c113"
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
