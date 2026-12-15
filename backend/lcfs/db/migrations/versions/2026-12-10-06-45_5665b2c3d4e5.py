"""Add co_processed to pathways.

Revision ID: 5665b2c3d4e5
Revises: 5668a1b2c3d4
Create Date: 2026-12-10 06:45:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "5665b2c3d4e5"
down_revision = "5668a1b2c3d4"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "pathway",
        sa.Column(
            "co_processed",
            sa.String(length=50),
            nullable=False,
            server_default="No",
        ),
    )


def downgrade():
    op.drop_column("pathway", "co_processed")
