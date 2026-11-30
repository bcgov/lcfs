"""Drop initiative_agreement.agreement_type.

Revision ID: a8d41c6e2b97
Revises: 573dc510e543
Create Date: 2026-11-27 10:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "a8d41c6e2b97"
down_revision = "573dc510e543"
branch_labels = None
depends_on = None

DEFAULT_TYPE = "Initiative Agreement"


def upgrade() -> None:
    bind = op.get_bind()
    other_types = bind.execute(
        sa.text(
            "SELECT agreement_type, count(*) FROM initiative_agreement "
            "WHERE agreement_type <> :default GROUP BY agreement_type"
        ),
        {"default": DEFAULT_TYPE},
    ).fetchall()
    if other_types:
        summary = ", ".join(f"{name!r} ({count})" for name, count in other_types)
        raise RuntimeError(
            "initiative_agreement.agreement_type holds values other than "
            f"'{DEFAULT_TYPE}': {summary}. Review these agreements before "
            "dropping the column."
        )

    op.drop_column("initiative_agreement", "agreement_type")


def downgrade() -> None:
    op.add_column(
        "initiative_agreement",
        sa.Column(
            "agreement_type",
            sa.String(100),
            nullable=False,
            server_default=sa.text(f"'{DEFAULT_TYPE}'"),
            comment=(
                "Kind of agreement: 'Initiative Agreement' or migrated legacy "
                "'P3A'. Validated at the API layer."
            ),
        ),
    )
