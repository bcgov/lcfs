"""Add BCeID business GUID columns to organization and user login history.

Additive and nullable with no defaults, so running application instances are
unaffected. Nothing reads these columns for login decisions yet.

Revision ID: bbeab7c011cd
Revises: d4e8b21a6c93
Create Date: 2026-12-03 09:52:00
"""

import sqlalchemy as sa
from alembic import op

revision = "bbeab7c011cd"
down_revision = "d4e8b21a6c93"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "organization",
        sa.Column(
            "bceid_business_guid",
            sa.String(length=64),
            nullable=True,
            comment="BCeID business GUID that the organization's BCeID users belong to, stored in upper case. Null until populated.",
        ),
    )
    op.add_column(
        "organization",
        sa.Column(
            "bceid_business_name",
            sa.String(length=500),
            nullable=True,
            comment="BCeID business legal name recorded with the GUID, for display and review only",
        ),
    )
    op.add_column(
        "user_login_history",
        sa.Column(
            "bceid_business_guid",
            sa.String(length=64),
            nullable=True,
            comment="BCeID business GUID from the login token, stored in upper case. Null for IDIR logins.",
        ),
    )
    op.add_column(
        "user_login_history",
        sa.Column(
            "bceid_business_name",
            sa.String(length=500),
            nullable=True,
            comment="BCeID business legal name from the login token. Null for IDIR logins.",
        ),
    )


def downgrade() -> None:
    op.drop_column("user_login_history", "bceid_business_name")
    op.drop_column("user_login_history", "bceid_business_guid")
    op.drop_column("organization", "bceid_business_name")
    op.drop_column("organization", "bceid_business_guid")
