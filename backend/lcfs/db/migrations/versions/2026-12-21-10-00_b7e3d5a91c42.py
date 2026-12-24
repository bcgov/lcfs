"""Notify IDIR when a DA/EOC is submitted (#5757).

Adds the IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_SUBMITTED notification
type. It is sent directly to the assigned analyst, or to every active IA
analyst when none is assigned, so no subscriptions are created.

Revision ID: b7e3d5a91c42
Revises: 54225e1186e5
Create Date: 2026-12-21 10:00:00.000000
"""

from alembic import op

revision = "b7e3d5a91c42"
down_revision = "54225e1186e5"
branch_labels = None
depends_on = None

_NOTIFICATION_TYPES = (
    (
        "IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_SUBMITTED",
        "A proponent submitted evidence of completion for a designated action",
    ),
)


def upgrade() -> None:
    for name, description in _NOTIFICATION_TYPES:
        op.execute(f"""
            INSERT INTO notification_type (name, description, email_content, create_user, update_user)
            SELECT '{name}', '{description}', 'Email content', 'system', 'system'
            WHERE NOT EXISTS (
                SELECT 1 FROM notification_type WHERE name = '{name}'
            );
            """)


def downgrade() -> None:
    # notification_message and notification_channel_subscription do not
    # cascade from notification_type, so their rows go first.
    for name, _ in _NOTIFICATION_TYPES:
        for table in ("notification_message", "notification_channel_subscription"):
            op.execute(f"""
                DELETE FROM {table}
                WHERE notification_type_id IN (
                    SELECT notification_type_id FROM notification_type WHERE name = '{name}'
                );
                """)
        op.execute(f"DELETE FROM notification_type WHERE name = '{name}';")
