from sqlalchemy import Column, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import relationship

from lcfs.db.base import Auditable, BaseModel


class FuelCodeAdditionalAttribute(BaseModel, Auditable):
    __tablename__ = "fuel_code_additional_attribute"
    __table_args__ = (
        UniqueConstraint("fuel_code_id", "additional_attribute_id"),
        {"comment": "Additional attributes associated with a fuel code"},
    )

    fuel_code_additional_attribute_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique fuel-code attribute association identifier",
    )
    fuel_code_id = Column(
        Integer,
        ForeignKey("fuel_code.fuel_code_id", ondelete="CASCADE"),
        nullable=False,
        comment="Fuel code identifier",
    )
    additional_attribute_id = Column(
        Integer,
        ForeignKey("additional_attribute.additional_attribute_id", ondelete="CASCADE"),
        nullable=False,
        comment="Additional attribute identifier",
    )

    fuel_code = relationship("FuelCode", back_populates="additional_attributes")
    # Load the lookup row with each association: the schemas read its name,
    # and a lazy load there fails in an async session.
    additional_attribute = relationship("AdditionalAttribute", lazy="joined")
