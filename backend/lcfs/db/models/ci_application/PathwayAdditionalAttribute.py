from sqlalchemy import Column, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import relationship

from lcfs.db.base import Auditable, BaseModel


class PathwayAdditionalAttribute(BaseModel, Auditable):
    __tablename__ = "pathway_additional_attribute"
    __table_args__ = (
        UniqueConstraint("pathway_id", "additional_attribute_id"),
        {"comment": "Additional attributes associated with a pathway"},
    )

    pathway_additional_attribute_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique pathway attribute association identifier",
    )
    pathway_id = Column(
        Integer,
        ForeignKey("pathway.pathway_id", ondelete="CASCADE"),
        nullable=False,
        comment="Pathway identifier",
    )
    additional_attribute_id = Column(
        Integer,
        ForeignKey("additional_attribute.additional_attribute_id", ondelete="CASCADE"),
        nullable=False,
        comment="Additional attribute identifier",
    )

    pathway = relationship("Pathway", back_populates="additional_attributes")
    # Load the lookup row with each association: the schemas read its name,
    # and a lazy load there fails in an async session.
    additional_attribute = relationship("AdditionalAttribute", lazy="joined")
