"""Replace the pathway design data flag with a multi-select data type.

The Yes/No ``design_data`` flag becomes ``data_types``, a list holding one or
more of Operational, Design and Trial (#5664).

Existing rows are mapped as follows:
  - design_data = true  -> {Design}
  - design_data = false -> {Operational}

``false`` meant "operational data" when the flag was added (its column
comment read "based on design data instead of operational data"), and every
such row already carries the operating data dates that Operational requires.

Revision ID: a7c3e9d1b5f2
Revises: 54225e1186e5
Create Date: 2026-12-17 10:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "a7c3e9d1b5f2"
down_revision = "54225e1186e5"
branch_labels = None
depends_on = None

CHECK_NAME = "ck_pathway_data_types_valid"


def upgrade() -> None:
    op.add_column(
        "pathway",
        sa.Column(
            "data_types",
            postgresql.ARRAY(sa.String(length=20)),
            nullable=True,
            comment=(
                "Types of data the pathway is based on: one or more of "
                "Operational, Design, Trial"
            ),
        ),
    )
    op.execute("""
        UPDATE pathway
        SET data_types = CASE
            WHEN design_data THEN ARRAY['Design']::varchar(20)[]
            ELSE ARRAY['Operational']::varchar(20)[]
        END
        """)
    op.alter_column("pathway", "data_types", nullable=False)
    op.create_check_constraint(
        op.f(CHECK_NAME),
        "pathway",
        "cardinality(data_types) >= 1 AND "
        "data_types <@ ARRAY['Operational', 'Design', 'Trial']::varchar(20)[]",
    )
    op.drop_column("pathway", "design_data")


def downgrade() -> None:
    op.add_column(
        "pathway",
        sa.Column(
            "design_data",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
            comment="Whether the pathway is based on design data instead of operational data",
        ),
    )
    # Only a Design-only selection maps back to "Yes"; any selection that
    # includes Operational or Trial needed dates, which was "No".
    op.execute("""
        UPDATE pathway
        SET design_data = (data_types = ARRAY['Design']::varchar(20)[])
        """)
    op.drop_constraint(op.f(CHECK_NAME), "pathway", type_="check")
    op.drop_column("pathway", "data_types")
