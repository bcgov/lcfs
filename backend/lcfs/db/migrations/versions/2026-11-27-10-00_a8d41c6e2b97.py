"""Drop initiative_agreement.agreement_type.

Also drops the change order copy of it in initiative_agreement_version
(#5555).

Revision ID: a8d41c6e2b97
Revises: c7d8e9f0a1b2
Create Date: 2026-11-27 10:00:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "a8d41c6e2b97"
down_revision = "c7d8e9f0a1b2"
branch_labels = None
depends_on = None

DEFAULT_TYPE = "Initiative Agreement"

# Tables holding the column, the agreement itself first. A change order
# (#5555) keeps its own copy of the agreement's details in the version table.
TABLES = ("initiative_agreement", "initiative_agreement_version")


def upgrade() -> None:
    bind = op.get_bind()
    for table in TABLES:
        other_types = bind.execute(
            sa.text(
                f"SELECT agreement_type, count(*) FROM {table} "
                "WHERE agreement_type <> :default GROUP BY agreement_type"
            ),
            {"default": DEFAULT_TYPE},
        ).fetchall()
        if other_types:
            summary = ", ".join(f"{name!r} ({count})" for name, count in other_types)
            raise RuntimeError(
                f"{table}.agreement_type holds values other than "
                f"'{DEFAULT_TYPE}': {summary}. Review these agreements before "
                "dropping the column."
            )

    for table in TABLES:
        op.drop_column(table, "agreement_type")


def downgrade() -> None:
    op.add_column(
        "initiative_agreement_version",
        sa.Column("agreement_type", sa.String(length=100), comment="Kind of agreement"),
    )
    # Every version held the default type when the column was dropped.
    op.execute(
        sa.text(
            "UPDATE initiative_agreement_version SET agreement_type = :default"
        ).bindparams(default=DEFAULT_TYPE)
    )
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
