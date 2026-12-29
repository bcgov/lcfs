"""Submission notices and the change order behind a status change.

Submission notices (#5782):

- Adds a notification type for each review step an IA manager, IA analyst or
  Director is told about, and one for a manager whose information request is
  answered.
- Gives the two existing DA/EOC notices an owning role, IA Analyst, so they
  appear in that role's settings and can be turned off.
- Turns all of them on for everyone who holds the role now. Users who gain a
  role later get them when it is granted.

Package status history (#5759):

- initiative_agreement_lifecycle_history gains change_order_id: the change
  order whose start, acceptance or discarding set the status.
- Existing rows are matched where the match is certain, and left empty
  otherwise. See _BACKFILL.

Revision ID: a4d7c2e95b16
Revises: f1a6c93b7d28
Create Date: 2026-12-24 10:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "a4d7c2e95b16"
down_revision = "f1a6c93b7d28"
branch_labels = None
depends_on = None

_EXISTING_TYPES = (
    "IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_SUBMITTED",
    "IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_INFORMATION_SUBMITTED",
)

_NEW_TYPES = (
    (
        "IDIR_IA_ANALYST__INITIATIVE_AGREEMENT__SUBMISSION_RETURNED",
        "A DA/EOC submission was returned by the manager or the director",
        "IA_ANALYST",
    ),
    (
        "IDIR_IA_MANAGER__INITIATIVE_AGREEMENT__ANALYST_RECOMMENDATION",
        "An analyst recommended or did not recommend a DA/EOC submission",
        "IA_MANAGER",
    ),
    (
        "IDIR_IA_MANAGER__INITIATIVE_AGREEMENT__SUBMISSION_RETURNED",
        "The director returned a DA/EOC submission to the manager",
        "IA_MANAGER",
    ),
    (
        "IDIR_IA_MANAGER__INITIATIVE_AGREEMENT__EOC_INFORMATION_SUBMITTED",
        "An organization answered a manager's request for more information",
        "IA_MANAGER",
    ),
    (
        "IDIR_DIRECTOR__INITIATIVE_AGREEMENT__MANAGER_RECOMMENDATION",
        "A manager recommended a DA/EOC submission to the director",
        "DIRECTOR",
    ),
)

_NAMES = ", ".join(
    f"'{name}'" for name in (*_EXISTING_TYPES, *(name for name, _, _ in _NEW_TYPES))
)
_EXISTING_NAMES = ", ".join(f"'{name}'" for name in _EXISTING_TYPES)
_NEW_NAMES = ", ".join(f"'{name}'" for name, _, _ in _NEW_TYPES)

_HISTORY = "initiative_agreement_lifecycle_history"
_CHANGE_ORDER = "initiative_agreement_change_order"
_FK = f"fk_{_HISTORY}_change_order_id_{_CHANGE_ORDER}"

# Starting a change order writes one "Change order draft" row, and only
# accepting or discarding it moves the agreement on, to Underway. So an
# agreement's nth such row belongs to its change order n, and the next row
# closes it. That is taken as certain only when:
# - the agreement has as many of those rows as change orders, numbered 1 to n;
# - the row and the change order were written in one transaction, so they
#   carry the same create_date;
# - for the closing row, the change order is closed, the row is Underway, and
#   it names the user who accepted or discarded it.
_BACKFILL = f"""
    WITH history AS (
        SELECT h.initiative_agreement_lifecycle_history_id AS history_id,
               h.initiative_agreement_id,
               h.user_profile_id,
               h.create_date,
               s.status,
               lead(h.initiative_agreement_lifecycle_history_id)
                   OVER agreement AS next_id
          FROM {_HISTORY} h
          JOIN initiative_agreement_lifecycle_status s
            ON s.initiative_agreement_lifecycle_status_id = h.lifecycle_status_id
        WINDOW agreement AS (
            PARTITION BY h.initiative_agreement_id
            ORDER BY h.initiative_agreement_lifecycle_history_id
        )
    ),
    started AS (
        SELECT history.*,
               row_number() OVER (
                   PARTITION BY initiative_agreement_id ORDER BY history_id
               ) AS number,
               count(*) OVER (PARTITION BY initiative_agreement_id) AS total
          FROM history
         WHERE status = 'Change order draft'
    ),
    numbered AS (
        SELECT co.*,
               count(*) OVER (PARTITION BY initiative_agreement_id) AS total,
               max(change_order_number)
                   OVER (PARTITION BY initiative_agreement_id) AS highest
          FROM {_CHANGE_ORDER} co
    ),
    matched AS (
        SELECT started.history_id, started.next_id, co.*
          FROM started
          JOIN numbered co
            ON co.initiative_agreement_id = started.initiative_agreement_id
           AND co.change_order_number = started.number
           AND co.create_date = started.create_date
           AND co.total = started.total
           AND co.highest = co.total
    ),
    links AS (
        SELECT history_id, initiative_agreement_change_order_id AS change_order_id
          FROM matched
         UNION ALL
        SELECT closing.history_id, matched.initiative_agreement_change_order_id
          FROM matched
          JOIN history closing ON closing.history_id = matched.next_id
         WHERE closing.status = 'Underway'
           AND (
               (matched.status = 'Accepted'
                AND closing.user_profile_id = matched.accepted_by_user_id)
               OR (matched.status = 'Discarded'
                   AND closing.user_profile_id = matched.discarded_by_user_id)
           )
    )
    UPDATE {_HISTORY} h
       SET change_order_id = links.change_order_id
      FROM links
     WHERE h.initiative_agreement_lifecycle_history_id = links.history_id
"""


def upgrade() -> None:
    for name, description, role in _NEW_TYPES:
        op.execute(f"""
            INSERT INTO notification_type
                (name, description, email_content, role_id, create_user, update_user)
            SELECT '{name}', '{description.replace("'", "''")}', 'Email content',
                   (SELECT role_id FROM role WHERE name::text = '{role}'),
                   'system', 'system'
             WHERE NOT EXISTS (
                SELECT 1 FROM notification_type WHERE name = '{name}'
             )
            """)
    op.execute(f"""
        UPDATE notification_type
           SET role_id = (SELECT role_id FROM role WHERE name::text = 'IA_ANALYST'),
               update_user = 'system', update_date = now()
         WHERE name IN ({_EXISTING_NAMES})
        """)
    op.execute(f"""
        INSERT INTO notification_channel_subscription
            (is_enabled, user_profile_id, notification_type_id,
             notification_channel_id, create_user, update_user)
        SELECT DISTINCT true, u.user_profile_id, t.notification_type_id,
               c.notification_channel_id, 'system', 'system'
          FROM notification_type t
          JOIN user_role ur ON ur.role_id = t.role_id
          JOIN user_profile u ON u.user_profile_id = ur.user_profile_id
          CROSS JOIN notification_channel c
         WHERE t.name IN ({_NAMES})
           AND u.is_active AND u.organization_id IS NULL
           AND c.enabled AND c.subscribe_by_default
        ON CONFLICT ON CONSTRAINT uq_user_channel_type DO NOTHING
        """)

    op.add_column(
        _HISTORY,
        sa.Column(
            "change_order_id",
            sa.Integer(),
            nullable=True,
            comment=(
                "Change order whose start, acceptance or discarding set the "
                "status; null for any other change"
            ),
        ),
    )
    op.create_foreign_key(
        op.f(_FK),
        _HISTORY,
        _CHANGE_ORDER,
        ["change_order_id"],
        ["initiative_agreement_change_order_id"],
    )
    op.execute(_BACKFILL)


def downgrade() -> None:
    op.drop_constraint(op.f(_FK), _HISTORY, type_="foreignkey")
    op.drop_column(_HISTORY, "change_order_id")

    # The two existing notices ignored subscriptions before this revision.
    op.execute(f"""
        DELETE FROM notification_channel_subscription
         WHERE notification_type_id IN (
            SELECT notification_type_id FROM notification_type
             WHERE name IN ({_NAMES})
         )
        """)
    op.execute(f"""
        UPDATE notification_type SET role_id = NULL
         WHERE name IN ({_EXISTING_NAMES})
        """)
    op.execute(f"""
        DELETE FROM notification_message
         WHERE notification_type_id IN (
            SELECT notification_type_id FROM notification_type
             WHERE name IN ({_NEW_NAMES})
         )
        """)
    op.execute(f"DELETE FROM notification_type WHERE name IN ({_NEW_NAMES})")
