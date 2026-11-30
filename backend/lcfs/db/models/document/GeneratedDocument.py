import enum

from sqlalchemy import (
    Column,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from lcfs.db.base import Auditable, BaseModel


class GeneratedDocumentStatusEnum(enum.Enum):
    current = "current"
    superseded = "superseded"
    void = "void"


class GeneratedDocument(BaseModel, Auditable):
    """
    One issuance of a system-generated document, such as a CI application's
    approval summary. The body HTML, the merge data and the template version
    are frozen when the row is created and never change (a database trigger
    enforces this). The portal shows the frozen HTML; file outputs are
    rendered from it once and kept in ``generated_document_file``.
    """

    __tablename__ = "generated_document"
    __table_args__ = (
        UniqueConstraint(
            "document_type",
            "parent_type",
            "parent_id",
            "version",
            name="uq_generated_document_version",
        ),
        Index(
            "uq_generated_document_current",
            "document_type",
            "parent_type",
            "parent_id",
            unique=True,
            postgresql_where=text("status = 'current'"),
        ),
        Index("ix_generated_document_parent", "parent_type", "parent_id"),
        {
            "comment": (
                "System-generated documents (e.g. approval summaries). Rows are "
                "append-only records of what was issued."
            )
        },
    )

    generated_document_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the generated document",
    )
    document_type = Column(
        String(100),
        nullable=False,
        comment="Registered document type key, e.g. ci_application.approval_summary",
    )
    parent_type = Column(
        String(50),
        nullable=False,
        comment="Kind of record the document was generated for, e.g. ci_application",
    )
    parent_id = Column(
        Integer,
        nullable=False,
        comment="Primary key of the record the document was generated for",
    )
    version = Column(
        Integer,
        nullable=False,
        comment="1 for the first issuance for this parent and type, then 2, 3, ...",
    )
    status = Column(
        Enum(
            GeneratedDocumentStatusEnum,
            name="generated_document_status_enum",
            values_callable=lambda members: [m.value for m in members],
        ),
        nullable=False,
        default=GeneratedDocumentStatusEnum.current,
        server_default=GeneratedDocumentStatusEnum.current.value,
        comment="current, superseded by a later version, or void",
    )
    template_key = Column(
        String(200),
        nullable=False,
        comment="Template the body was rendered from",
    )
    template_version = Column(
        String(80),
        nullable=False,
        comment="SHA-256 of the template sources used for the body",
    )
    content_html = Column(
        Text,
        nullable=False,
        comment="Frozen body HTML, shown in the portal and used for file outputs",
    )
    context = Column(
        JSONB,
        nullable=False,
        comment="Frozen merge data the body was rendered from",
    )
    generated_by_user_id = Column(
        Integer,
        ForeignKey("user_profile.user_profile_id"),
        nullable=True,
        comment="User whose action generated the document",
    )

    files = relationship(
        "GeneratedDocumentFile",
        back_populates="generated_document",
        lazy="selectin",
    )
    generated_by = relationship("UserProfile", foreign_keys=[generated_by_user_id])

    @property
    def reference(self) -> str:
        """Document number printed on the document, e.g. GD-000123."""
        return f"GD-{self.generated_document_id:06d}"


class GeneratedDocumentFile(BaseModel, Auditable):
    """A stored file output (e.g. the PDF) of a generated document. Write-once."""

    __tablename__ = "generated_document_file"
    __table_args__ = (
        UniqueConstraint(
            "generated_document_id",
            "output_format",
            name="uq_generated_document_file_format",
        ),
        {"comment": "Stored file outputs of generated documents, one per format"},
    )

    generated_document_file_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the generated document file",
    )
    generated_document_id = Column(
        Integer,
        ForeignKey("generated_document.generated_document_id"),
        nullable=False,
        comment="Generated document this file was rendered from",
    )
    output_format = Column(
        String(20),
        nullable=False,
        comment="Output format, e.g. pdf",
    )
    document_id = Column(
        Integer,
        ForeignKey("document.document_id"),
        nullable=False,
        comment="Stored object in the document table (S3)",
    )
    sha256 = Column(
        String(64),
        nullable=False,
        comment="SHA-256 of the stored bytes, checked on every download",
    )
    renderer_info = Column(
        JSONB,
        nullable=False,
        comment="Engine, version and settings the file was rendered with",
    )

    generated_document = relationship("GeneratedDocument", back_populates="files")
    document = relationship("Document")
