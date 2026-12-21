from sqlalchemy import Boolean, Column, Integer, String

from lcfs.db.base import BaseModel, Auditable, DisplayOrder


class AdditionalAttribute(BaseModel, Auditable, DisplayOrder):
    __tablename__ = "additional_attribute"
    __table_args__ = {"comment": "Lookup values for pathway and fuel-code additional attributes"}

    additional_attribute_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique additional attribute identifier",
    )
    key = Column(String(100), nullable=False, unique=True, comment="Stable attribute key")
    name = Column(String(255), nullable=False, unique=True, comment="Display label")
    active = Column(Boolean, nullable=False, server_default="true", comment="Whether the attribute is selectable")
