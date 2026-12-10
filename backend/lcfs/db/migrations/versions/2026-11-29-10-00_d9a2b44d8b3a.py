"""Add generated_document and generated_document_file (#4810)

Generated documents, starting with the CI application approval summary, are
issued records: the body HTML, the merge data and the template version are
frozen at generation. File outputs (PDF first) are rendered from that snapshot
once, stored in S3 through the document table, and served from storage after
that, so every download is the same file.

Rows are append-only. A re-issue adds a new version and marks the previous one
superseded, and at most one version per parent and type is current. Triggers
refuse changes to issued content and to stored files. Both tables get the audit trigger.

Revision ID: d9a2b44d8b3a
Revises: aab3c45095c8
Create Date: 2026-11-29 10:00:00.000000
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d9a2b44d8b3a"
down_revision = "aab3c45095c8"
branch_labels = None
depends_on = None

STATUSES = ("current", "superseded", "void")

# The tables this migration creates; each gets the audit trigger.
AUDITED_TABLES = ("generated_document", "generated_document_file")


def _audit_columns() -> list[sa.Column]:
    return [
        sa.Column(
            "create_date",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            comment="Date and time (UTC) when the physical record was created in the database.",
        ),
        sa.Column(
            "update_date",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            comment=(
                "Date and time (UTC) when the physical record was updated in the "
                "database. It will be the same as the create_date until the record "
                "is first updated after creation."
            ),
        ),
        sa.Column(
            "create_user",
            sa.String(),
            comment="The user who created this record in the database.",
        ),
        sa.Column(
            "update_user",
            sa.String(),
            comment="The user who last updated this record in the database.",
        ),
    ]


def _add_audit_triggers() -> None:
    """Audit this migration's tables only. ensure_audit_triggers() would also
    attach the trigger to every other table that has none, which is not this
    migration's business (and breaks tables with a text key)."""
    for table in AUDITED_TABLES:
        trigger = f"audit_{table}_insert_update_delete"[:63]
        op.execute(f"""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM pg_proc
                    WHERE proname = 'audit_trigger_func'
                      AND pronamespace = 'public'::regnamespace
                ) THEN
                    CREATE TRIGGER {trigger}
                        AFTER INSERT OR UPDATE OR DELETE ON {table}
                        FOR EACH ROW EXECUTE FUNCTION audit_trigger_func();
                END IF;
            END $$;
            """)


def upgrade() -> None:
    postgresql.ENUM(*STATUSES, name="generated_document_status_enum").create(
        op.get_bind(), checkfirst=True
    )
    op.create_table(
        "generated_document",
        sa.Column(
            "generated_document_id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
            comment="Unique identifier for the generated document",
        ),
        sa.Column(
            "document_type",
            sa.String(100),
            nullable=False,
            comment="Registered document type key, e.g. ci_application.approval_summary",
        ),
        sa.Column(
            "parent_type",
            sa.String(50),
            nullable=False,
            comment="Kind of record the document was generated for, e.g. ci_application",
        ),
        sa.Column(
            "parent_id",
            sa.Integer(),
            nullable=False,
            comment="Primary key of the record the document was generated for",
        ),
        sa.Column(
            "version",
            sa.Integer(),
            nullable=False,
            comment="1 for the first issuance for this parent and type, then 2, 3, ...",
        ),
        sa.Column(
            "status",
            postgresql.ENUM(name="generated_document_status_enum", create_type=False),
            nullable=False,
            server_default="current",
            comment="current, superseded by a later version, or void",
        ),
        sa.Column(
            "template_key",
            sa.String(200),
            nullable=False,
            comment="Template the body was rendered from",
        ),
        sa.Column(
            "template_version",
            sa.String(80),
            nullable=False,
            comment="SHA-256 of the template sources used for the body",
        ),
        sa.Column(
            "content_html",
            sa.Text(),
            nullable=False,
            comment="Frozen body HTML, shown in the portal and used for file outputs",
        ),
        sa.Column(
            "context",
            postgresql.JSONB(),
            nullable=False,
            comment="Frozen merge data the body was rendered from",
        ),
        sa.Column(
            "generated_by_user_id",
            sa.Integer(),
            sa.ForeignKey("user_profile.user_profile_id"),
            nullable=True,
            comment="User whose action generated the document",
        ),
        *_audit_columns(),
        sa.UniqueConstraint(
            "document_type",
            "parent_type",
            "parent_id",
            "version",
            name="uq_generated_document_version",
        ),
        comment=(
            "System-generated documents (e.g. approval summaries). Rows are "
            "append-only records of what was issued."
        ),
    )
    op.create_index(
        "uq_generated_document_current",
        "generated_document",
        ["document_type", "parent_type", "parent_id"],
        unique=True,
        postgresql_where=sa.text("status = 'current'"),
    )
    op.create_index(
        "ix_generated_document_parent",
        "generated_document",
        ["parent_type", "parent_id"],
    )

    op.create_table(
        "generated_document_file",
        sa.Column(
            "generated_document_file_id",
            sa.Integer(),
            primary_key=True,
            autoincrement=True,
            comment="Unique identifier for the generated document file",
        ),
        sa.Column(
            "generated_document_id",
            sa.Integer(),
            sa.ForeignKey("generated_document.generated_document_id"),
            nullable=False,
            comment="Generated document this file was rendered from",
        ),
        sa.Column(
            "output_format",
            sa.String(20),
            nullable=False,
            comment="Output format, e.g. pdf",
        ),
        sa.Column(
            "document_id",
            sa.Integer(),
            sa.ForeignKey("document.document_id"),
            nullable=False,
            comment="Stored object in the document table (S3)",
        ),
        sa.Column(
            "sha256",
            sa.String(64),
            nullable=False,
            comment="SHA-256 of the stored bytes, checked on every download",
        ),
        sa.Column(
            "renderer_info",
            postgresql.JSONB(),
            nullable=False,
            comment="Engine, version and settings the file was rendered with",
        ),
        *_audit_columns(),
        sa.UniqueConstraint(
            "generated_document_id",
            "output_format",
            name="uq_generated_document_file_format",
        ),
        comment="Stored file outputs of generated documents, one per format",
    )

    # Issued content is a record. Only the status (to supersede or void) and
    # the audit columns of a generated document may change, and a stored file
    # never changes.
    op.execute("""
        CREATE OR REPLACE FUNCTION generated_document_freeze_content()
        RETURNS trigger AS $$
        BEGIN
            IF NEW.document_type     IS DISTINCT FROM OLD.document_type
            OR NEW.parent_type       IS DISTINCT FROM OLD.parent_type
            OR NEW.parent_id         IS DISTINCT FROM OLD.parent_id
            OR NEW.version           IS DISTINCT FROM OLD.version
            OR NEW.template_key      IS DISTINCT FROM OLD.template_key
            OR NEW.template_version  IS DISTINCT FROM OLD.template_version
            OR NEW.content_html      IS DISTINCT FROM OLD.content_html
            OR NEW.context           IS DISTINCT FROM OLD.context
            OR NEW.generated_by_user_id IS DISTINCT FROM OLD.generated_by_user_id
            THEN
                RAISE EXCEPTION
                    'generated_document % is an issued record; its content cannot change',
                    OLD.generated_document_id;
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """)
    op.execute("""
        CREATE TRIGGER generated_document_freeze_content
        BEFORE UPDATE ON generated_document
        FOR EACH ROW EXECUTE FUNCTION generated_document_freeze_content();
        """)
    op.execute("""
        CREATE OR REPLACE FUNCTION generated_document_file_write_once()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION
                'generated_document_file % is a stored record and cannot change',
                OLD.generated_document_file_id;
        END;
        $$ LANGUAGE plpgsql;
        """)
    op.execute("""
        CREATE TRIGGER generated_document_file_write_once
        BEFORE UPDATE ON generated_document_file
        FOR EACH ROW EXECUTE FUNCTION generated_document_file_write_once();
        """)

    _add_audit_triggers()


def downgrade() -> None:
    op.drop_table("generated_document_file")
    op.drop_table("generated_document")
    op.execute("DROP FUNCTION IF EXISTS generated_document_file_write_once();")
    op.execute("DROP FUNCTION IF EXISTS generated_document_freeze_content();")
    postgresql.ENUM(name="generated_document_status_enum").drop(
        op.get_bind(), checkfirst=True
    )
