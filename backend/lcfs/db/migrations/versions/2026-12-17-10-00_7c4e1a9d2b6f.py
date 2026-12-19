"""Add issued LCJFIP letters (#5284, #5285, #5286).

  - lcjfip_letter              one row per issued award or disbursement letter,
                               with a snapshot of the values placed in it
  - lcjfip_letter_application  the applications a letter covers, with the
                               approved or authorized amount for each

Revision ID: 7c4e1a9d2b6f
Revises: e24a1f8ab61c
Create Date: 2026-12-17 10:00:00.000000
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "7c4e1a9d2b6f"
down_revision = "e24a1f8ab61c"
branch_labels = None
depends_on = None

LETTER_TYPE_ENUM = postgresql.ENUM(
    "Award",
    "CashDisbursement",
    "CreditDisbursement",
    name="lcjfip_letter_type_enum",
    create_type=False,
)

TABLES = ["lcjfip_letter", "lcjfip_letter_application"]


def _audit_columns():
    return [
        sa.Column(
            "create_date",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
            comment="Date and time (UTC) when the physical record was created in the database.",
        ),
        sa.Column(
            "update_date",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
            comment="Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.",
        ),
        sa.Column(
            "create_user",
            sa.String(),
            nullable=True,
            comment="The user who created this record in the database.",
        ),
        sa.Column(
            "update_user",
            sa.String(),
            nullable=True,
            comment="The user who last updated this record in the database.",
        ),
    ]


def upgrade() -> None:
    LETTER_TYPE_ENUM.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "lcjfip_letter",
        sa.Column(
            "lcjfip_letter_id",
            sa.Integer(),
            autoincrement=True,
            nullable=False,
            comment="Unique identifier for the issued letter.",
        ),
        sa.Column(
            "letter_type",
            LETTER_TYPE_ENUM,
            nullable=False,
            comment="Award, CashDisbursement or CreditDisbursement.",
        ),
        sa.Column(
            "lcjfip_application_id",
            sa.Integer(),
            nullable=False,
            comment="Application whose contact, airline and address the letter is addressed to.",
        ),
        sa.Column(
            "reference",
            sa.String(length=100),
            nullable=True,
            comment="Letter reference ('Ref'), as entered by the analyst.",
        ),
        sa.Column(
            "letter_date",
            sa.Date(),
            nullable=False,
            comment="Date printed on the letter.",
        ),
        sa.Column(
            "template_version",
            sa.String(length=50),
            nullable=False,
            comment="Version of the letter template the letter was issued with.",
        ),
        sa.Column(
            "merge_data",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            comment="Snapshot of every value placed in the letter when it was issued.",
        ),
        *_audit_columns(),
        sa.ForeignKeyConstraint(
            ["lcjfip_application_id"],
            ["lcjfip_application.lcjfip_application_id"],
            name="fk_lcjfip_letter_lcjfip_application_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("lcjfip_letter_id", name=op.f("pk_lcjfip_letter")),
        comment="Letters issued from LCJFIP applications: incentive award letters and cash or credit incentive disbursement letters.",
    )
    op.create_index(
        op.f("ix_lcjfip_letter_lcjfip_application_id"),
        "lcjfip_letter",
        ["lcjfip_application_id"],
    )

    op.create_table(
        "lcjfip_letter_application",
        sa.Column(
            "lcjfip_letter_application_id",
            sa.Integer(),
            autoincrement=True,
            nullable=False,
            comment="Unique identifier for the letter line.",
        ),
        sa.Column(
            "lcjfip_letter_id",
            sa.Integer(),
            nullable=False,
            comment="Issued letter.",
        ),
        sa.Column(
            "lcjfip_application_id",
            sa.Integer(),
            nullable=False,
            comment="Application the line covers.",
        ),
        sa.Column(
            "amount",
            sa.Numeric(precision=15, scale=2),
            nullable=False,
            comment="Approved incentive (award) or authorized disbursement: CAD for cash, LCFS credits for credit incentives.",
        ),
        sa.Column(
            "display_order",
            sa.Integer(),
            nullable=False,
            comment="Row order in the letter's table.",
        ),
        *_audit_columns(),
        sa.ForeignKeyConstraint(
            ["lcjfip_letter_id"],
            ["lcjfip_letter.lcjfip_letter_id"],
            name="fk_lcjfip_letter_application_lcjfip_letter_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["lcjfip_application_id"],
            ["lcjfip_application.lcjfip_application_id"],
            name="fk_lcjfip_letter_application_lcjfip_application_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "lcjfip_letter_application_id", name=op.f("pk_lcjfip_letter_application")
        ),
        comment="Applications covered by an issued LCJFIP letter, with the approved or authorized amount the letter states for each.",
    )
    op.create_index(
        op.f("ix_lcjfip_letter_application_lcjfip_letter_id"),
        "lcjfip_letter_application",
        ["lcjfip_letter_id"],
    )
    op.create_index(
        op.f("ix_lcjfip_letter_application_lcjfip_application_id"),
        "lcjfip_letter_application",
        ["lcjfip_application_id"],
    )

    op.execute("SELECT ensure_audit_triggers();")

    # Letters carry contact details. Like the other LCJFIP base tables, they
    # stay out of reach of the reporting role that default privileges grant.
    op.execute(f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'basic_lcfs_reporting_role') THEN
                REVOKE ALL ON TABLE {", ".join(TABLES)}
                    FROM basic_lcfs_reporting_role;
            END IF;
        END $$;
        """)


def downgrade() -> None:
    op.drop_table("lcjfip_letter_application")
    op.drop_table("lcjfip_letter")
    LETTER_TYPE_ENUM.drop(op.get_bind(), checkfirst=True)
