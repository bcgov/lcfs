"""Add feature flag override and change log tables for System Admin management.

Revision ID: 1c8958dc9580
Revises: 54225e1186e5
Create Date: 2026-12-16 10:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "1c8958dc9580"
down_revision = "54225e1186e5"
branch_labels = None
depends_on = None

TABLE = "feature_flag_override"
CHANGE_LOG_TABLE = "feature_flag_change_log"


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column(
            "feature_flag_override_id",
            sa.Integer(),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "name",
            sa.String(100),
            nullable=False,
            comment="Feature flag key as used by the frontend, e.g. 'ciApplications'",
        ),
        sa.Column(
            "enabled",
            sa.Boolean(),
            nullable=False,
            comment="Whether the feature is turned on in this environment",
        ),
        sa.Column(
            "create_date",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column(
            "update_date",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column("create_user", sa.String(), nullable=True),
        sa.Column("update_user", sa.String(), nullable=True),
        sa.PrimaryKeyConstraint("feature_flag_override_id"),
        sa.UniqueConstraint("name", name="uq_feature_flag_override_name"),
        comment=(
            "Stores System Admin overrides of LCFS application feature flags "
            "for this environment. A flag with no row here keeps the value "
            "from the deployment configuration."
        ),
    )

    op.create_table(
        CHANGE_LOG_TABLE,
        sa.Column(
            "feature_flag_change_log_id",
            sa.Integer(),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "name",
            sa.String(100),
            nullable=False,
            comment="Feature flag key as used by the frontend, e.g. 'ciApplications'",
        ),
        sa.Column(
            "enabled",
            sa.Boolean(),
            nullable=True,
            comment=(
                "The value the flag was set to; NULL when it was reset to the "
                "deployment default"
            ),
        ),
        sa.Column(
            "create_date",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column(
            "update_date",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column("create_user", sa.String(), nullable=True),
        sa.Column("update_user", sa.String(), nullable=True),
        sa.PrimaryKeyConstraint("feature_flag_change_log_id"),
        comment=(
            "One row per System Admin change to a feature flag: who changed "
            "it, when, and to what. Read by the flag's history on the admin "
            "page."
        ),
    )
    op.create_index(
        "ix_feature_flag_change_log_name_create_date",
        CHANGE_LOG_TABLE,
        ["name", "create_date"],
    )


def downgrade() -> None:
    op.drop_table(CHANGE_LOG_TABLE)
    op.drop_table(TABLE)
