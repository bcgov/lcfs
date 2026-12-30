from sqlalchemy import (
    TIMESTAMP,
    Boolean,
    Column,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.orm import relationship

from lcfs.db.base import Auditable, BaseModel


class DocumentFolder(BaseModel, Auditable):
    """
    A folder in a per-parent document tree (#4925).

    Folders are a layer beside the document system, not a change to it: the
    document table and the six association tables carry no folder state, and
    dropping this table (with document_folder_item) removes the feature
    completely. parent_type/parent_id are polymorphic on purpose — extending
    folders to another surface is one string in FOLDER_ENABLED_PARENT_TYPES,
    not a migration.
    """

    __tablename__ = "document_folder"
    __table_args__ = (
        Index("ix_document_folder_parent", "parent_type", "parent_id"),
        # Case-insensitive sibling uniqueness. parent_folder_id is NULL at
        # the root, and NULLs never collide in a plain unique index, so the
        # root level coalesces to 0 to get the same guarantee.
        # Live folders only: a binned folder may be restored beside a
        # replacement that has since taken its name.
        Index(
            "uq_document_folder_sibling_name",
            "parent_type",
            "parent_id",
            text("coalesce(parent_folder_id, 0)"),
            func.lower(text("name")),
            unique=True,
            postgresql_where=text("deleted_date IS NULL"),
        ),
        Index("ix_document_folder_deleted_group_uuid", "deleted_group_uuid"),
        {
            "comment": (
                "Folder tree for parent-scoped document organisation; "
                "documents place into folders via document_folder_item."
            )
        },
    )

    folder_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    # Owning surface; see FOLDER_ENABLED_PARENT_TYPES.
    parent_type = Column(
        String(50),
        nullable=False,
    )
    parent_id = Column(
        Integer,
        nullable=False,
    )
    # NULL identifies the root of the tree.
    parent_folder_id = Column(
        Integer,
        ForeignKey("document_folder.folder_id", ondelete="CASCADE"),
        nullable=True,
    )
    name = Column(String(255), nullable=False)
    sort_order = Column(
        Integer,
        nullable=False,
        server_default=text("0"),
    )
    # Seeded system folders reject rename, move and delete.
    is_system = Column(
        Boolean,
        nullable=False,
        server_default=text("false"),
    )
    deleted_date = Column(
        TIMESTAMP(timezone=True),
        nullable=True,
        comment="When the folder was sent to the bin; NULL while it is live",
    )
    deleted_by = Column(
        String(255),
        nullable=True,
        comment="Username that sent the folder to the bin",
    )
    # Restore only matching rows in the target subtree, preserving earlier deletions.
    deleted_group_uuid = Column(
        String(36),
        nullable=True,
        comment=(
            "Groups every row removed by one delete action, so a restore can un-delete exactly what went together and not rows that were removed separately beforehand."
        ),
    )

    parent_folder = relationship(
        "DocumentFolder", remote_side=[folder_id], back_populates="child_folders"
    )
    child_folders = relationship(
        "DocumentFolder",
        back_populates="parent_folder",
        cascade="all, delete-orphan",
    )
    items = relationship(
        "DocumentFolderItem",
        back_populates="folder",
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        return f"<DocumentFolder id={self.folder_id} name={self.name!r}>"
