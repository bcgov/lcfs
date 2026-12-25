from sqlalchemy import (
    TIMESTAMP,
    Column,
    Enum,
    ForeignKey,
    Integer,
    String,
    Table,
    func,
    text,
)
from sqlalchemy.orm import relationship

from lcfs.db.base import Auditable, BaseModel
from lcfs.db.models.enum_catalog import catalog_enum
from lcfs.db.models.fuel.FuelType import QUANTITY_UNITS_VALUES, QuantityUnitsEnum

fuel_production_facility_document_association = Table(
    "fuel_production_facility_document_association",
    BaseModel.metadata,
    Column(
        "fuel_production_facility_id",
        Integer,
        ForeignKey("fuel_production_facility.fuel_production_facility_id"),
        primary_key=True,
    ),
    Column(
        "document_id",
        Integer,
        ForeignKey("document.document_id"),
        primary_key=True,
    ),
)


class FuelProductionFacility(BaseModel, Auditable):
    __tablename__ = "fuel_production_facility"
    __table_args__ = {
        "comment": "Production facilities associated with organizations and fuel codes"
    }

    fuel_production_facility_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    create_date = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    update_date = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("now()"),
        onupdate=func.now(),
    )
    organization_id = Column(
        Integer,
        ForeignKey("organization.organization_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    name = Column(String(500), nullable=True)
    city = Column(String(1000), nullable=True)
    province_state = Column(String(1000), nullable=True)
    country = Column(String(1000), nullable=True)
    iso = Column(String(10), nullable=True)
    nameplate_capacity = Column(Integer, nullable=True)
    nameplate_capacity_unit = Column(
        catalog_enum(QuantityUnitsEnum, QUANTITY_UNITS_VALUES),
        nullable=True,
    )
    contact_name = Column(String(500), nullable=True)
    contact_email = Column(String(500), nullable=True)

    organization = relationship(
        "Organization", back_populates="fuel_production_facilities"
    )
    fuel_codes = relationship("FuelCode", back_populates="fuel_production_facility")
    ci_applications = relationship(
        "CIApplication",
        back_populates="fuel_production_facility",
    )
    pathways = relationship(
        "Pathway",
        back_populates="fuel_production_facility",
    )
    documents = relationship(
        "Document",
        secondary=fuel_production_facility_document_association,
        back_populates="fuel_production_facilities",
    )
