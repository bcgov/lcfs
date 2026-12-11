"""Add additional attributes for pathways and fuel codes.

Revision ID: 5668a1b2c3d4
Revises: a8d41c6e2b97
Create Date: 2026-12-10 06:30:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "5668a1b2c3d4"
down_revision = "a8d41c6e2b97"
branch_labels = None
depends_on = None


ATTRIBUTES = [
    ("carbon_capture_and_storage", "Carbon Capture and Storage (CCS)"),
    ("enhanced_oil_recovery", "Enhanced Oil Recovery (EOR)"),
    ("co_processed", "Co-processed"),
    ("unconventional_energy_source", "Unconventional Energy Source"),
    ("unconventional_feedstocks", "Unconventional Feedstocks"),
    ("unconventional_coproducts", "Unconventional Coproducts"),
    ("alternative_method", "Alternative Method"),
    ("linked_pathway", "Linked pathway"),
    ("third_party_verified", "3rd Party Verified"),
    ("winter_mode", "Winter mode"),
    ("summer_mode", "Summer mode"),
    ("other", "Other"),
]


def upgrade():
    op.create_table(
        "additional_attribute",
        sa.Column("additional_attribute_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("key", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("display_order", sa.Integer(), nullable=True),
        sa.Column("create_date", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        sa.Column("update_date", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        sa.Column("create_user", sa.String(), nullable=True),
        sa.Column("update_user", sa.String(), nullable=True),
        sa.UniqueConstraint("key"),
        sa.UniqueConstraint("name"),
        comment="Lookup values for pathway and fuel-code additional attributes",
    )

    attribute_table = sa.table(
        "additional_attribute",
        sa.column("key", sa.String()),
        sa.column("name", sa.String()),
        sa.column("active", sa.Boolean()),
        sa.column("display_order", sa.Integer()),
    )
    op.bulk_insert(
        attribute_table,
        [
            {"key": key, "name": name, "active": True, "display_order": index}
            for index, (key, name) in enumerate(ATTRIBUTES, start=1)
        ],
    )

    op.create_table(
        "pathway_additional_attribute",
        sa.Column("pathway_additional_attribute_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("pathway_id", sa.Integer(), nullable=False),
        sa.Column("additional_attribute_id", sa.Integer(), nullable=False),
        sa.Column("create_date", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        sa.Column("update_date", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        sa.Column("create_user", sa.String(), nullable=True),
        sa.Column("update_user", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(["pathway_id"], ["pathway.pathway_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["additional_attribute_id"],
            ["additional_attribute.additional_attribute_id"],
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("pathway_id", "additional_attribute_id"),
        comment="Additional attributes associated with a pathway",
    )

    op.create_table(
        "fuel_code_additional_attribute",
        sa.Column("fuel_code_additional_attribute_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("fuel_code_id", sa.Integer(), nullable=False),
        sa.Column("additional_attribute_id", sa.Integer(), nullable=False),
        sa.Column("create_date", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        sa.Column("update_date", sa.TIMESTAMP(timezone=True), server_default=sa.text("now()")),
        sa.Column("create_user", sa.String(), nullable=True),
        sa.Column("update_user", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(["fuel_code_id"], ["fuel_code.fuel_code_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["additional_attribute_id"],
            ["additional_attribute.additional_attribute_id"],
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("fuel_code_id", "additional_attribute_id"),
        comment="Additional attributes associated with a fuel code",
    )


def downgrade():
    op.drop_table("fuel_code_additional_attribute")
    op.drop_table("pathway_additional_attribute")
    op.drop_table("additional_attribute")
