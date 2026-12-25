from sqlalchemy import Boolean, Column, Integer, String, Date, ForeignKey, Numeric, Index
from sqlalchemy.orm import relationship

from lcfs.db.base import BaseModel, Auditable, Versioning


class Pathway(BaseModel, Auditable, Versioning):
    __tablename__ = "pathway"
    __table_args__ = (
        Index("ix_pathway_ci_application_id", "ci_application_id"),
        Index("ix_pathway_fuel_code_id", "fuel_code_id"),
        Index("ix_pathway_fuel_type_id", "fuel_type_id"),
        {"comment": "CI pathway details for a CI application, including fuel type, feedstock, transport, and proposed carbon intensity."},
    )

    pathway_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the pathway record",
    )

    # ---------- Parent application ----------
    ci_application_id = Column(
        Integer,
        ForeignKey("ci_application.ci_application_id"),
        nullable=False,
        comment="CI application this pathway belongs to",
    )
    fuel_production_facility_id = Column(
        Integer,
        ForeignKey(
            "fuel_production_facility.fuel_production_facility_id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    # ---------- Application type / fuel code type ----------
    application_type_id = Column(
        Integer,
        ForeignKey("pathway_application_type.pathway_application_type_id"),
        nullable=False,
        comment="Whether this pathway is for a new application or a renewal",
    )
    fuel_code_type_id = Column(
        Integer,
        ForeignKey("pathway_fuel_code_type.pathway_fuel_code_type_id"),
        nullable=False,
        comment="Duration type of the proposed fuel code",
    )
    design_data = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        comment="Whether the pathway is based on design data instead of operational data",
    )

    # ---------- Operating data collection window ----------
    operating_data_from = Column(
        Date,
        nullable=True,
        comment="Start date of the operating data collection period",
    )
    operating_data_to = Column(
        Date,
        nullable=True,
        comment="End date of the operating data collection period",
    )

    # ---------- Renewal: link to existing fuel code ----------
    fuel_code_id = Column(
        Integer,
        ForeignKey("fuel_code.fuel_code_id"),
        nullable=True,
        comment="Existing fuel code being renewed; null for new applications",
    )

    # ---------- Proposed carbon intensity ----------
    proposed_ci = Column(
        Numeric(precision=10, scale=2, asdecimal=True),
        nullable=False,
        comment="Proposed carbon intensity value in gCO2e/MJ",
    )

    # ---------- Fuel type ----------
    fuel_type_id = Column(
        Integer,
        ForeignKey("fuel_type.fuel_type_id"),
        nullable=False,
        comment="Type of fuel produced",
    )

    # ---------- Feedstock ----------
    feedstock = Column(
        String(500),
        nullable=False,
        comment="Feedstock used to produce the fuel",
    )
    feedstock_region = Column(
        String(500),
        nullable=False,
        comment="Geographic region from which the feedstock is sourced",
    )
    # ---------- Co-products ----------
    coproducts = Column(
        String(1000),
        nullable=True,
        comment="Description of co-products produced alongside the main fuel (if any)",
    )
    co_processed = Column(
        String(50),
        nullable=False,
        server_default="No",
        default="No",
    )

    # ---------- Relationships ----------
    ci_application = relationship(
        "CIApplication",
        back_populates="pathways",
        lazy="selectin",
    )
    fuel_production_facility = relationship(
        "FuelProductionFacility",
        back_populates="pathways",
        lazy="selectin",
    )
    application_type = relationship(
        "PathwayApplicationType",
        back_populates="pathways",
        lazy="selectin",
    )
    fuel_code_type = relationship(
        "PathwayFuelCodeType",
        back_populates="pathways",
        lazy="selectin",
    )
    fuel_code = relationship(
        "FuelCode",
        lazy="selectin",
    )
    fuel_type = relationship(
        "FuelType",
        lazy="selectin",
    )
    feedstock_transport_modes = relationship(
        "PathwayFeedstockTransportMode",
        back_populates="pathway",
        cascade="all, delete, delete-orphan",
        lazy="selectin",
    )
    finished_fuel_transport_modes = relationship(
        "PathwayFinishedFuelTransportMode",
        back_populates="pathway",
        cascade="all, delete, delete-orphan",
        lazy="selectin",
    )
    additional_attributes = relationship(
        "PathwayAdditionalAttribute",
        back_populates="pathway",
        cascade="all, delete, delete-orphan",
        lazy="selectin",
    )
