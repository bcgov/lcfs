import uuid

from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    Numeric,
    Date,
    DateTime,
    func,
    Enum,
    text,
)
from lcfs.db.base import (
    ActionTypeEnum,
    Auditable,
    BaseModel,
    EffectiveDates,
    Versioning,
)
from sqlalchemy.orm import relationship
from lcfs.db.models.enum_catalog import catalog_enum
from .FuelType import QUANTITY_UNITS_VALUES, QuantityUnitsEnum


class FuelCode(BaseModel, Auditable, EffectiveDates, Versioning):
    """
    Contains a list of all fuel codes.

    The expiry_notification_sent_at field tracks when an expiry notification
    email was sent for this fuel code. This prevents duplicate notifications
    from being sent on subsequent scheduler runs.
    """

    __tablename__ = "fuel_code"
    __table_args__ = {"comment": "Contains a list of all of fuel codes"}

    group_uuid = Column(
        String(36),
        nullable=True,
        default=lambda: str(uuid.uuid4()),
        comment="UUID that groups all versions of a record series",
    )
    version = Column(
        Integer,
        nullable=True,
        default=0,
        comment="Version number of the record",
    )
    action_type = Column(
        Enum(ActionTypeEnum),
        nullable=True,
        server_default=text("'CREATE'"),
        comment="Action type for this record",
    )

    fuel_code_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the fuel code",
    )
    fuel_status_id = Column(
        Integer,
        ForeignKey("fuel_code_status.fuel_code_status_id"),
        comment="Fuel code status",
    )
    prefix_id = Column(
        Integer,
        ForeignKey("fuel_code_prefix.fuel_code_prefix_id"),
        nullable=False,
        comment="Prefix ID",
    )
    fuel_suffix = Column(String(20), nullable=False, comment="Fuel suffix")

    company = Column(String(500), nullable=False, comment="Company name")
    contact_name = Column(String(500), nullable=True, comment="Contact name")
    contact_email = Column(String(500), nullable=True, comment="Contact email")
    carbon_intensity = Column(
        Numeric(precision=10, scale=2, asdecimal=True), nullable=False
    )
    edrms = Column(String(255), nullable=False, comment="EDRMS #")
    last_updated = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="Date at which the record was last updated.",
    )
    application_date = Column(
        Date, nullable=False, comment="application recorded date."
    )
    approval_date = Column(
        Date, nullable=True, comment="Date at which the record was approved."
    )
    fuel_type_id = Column(
        Integer,
        ForeignKey("fuel_type.fuel_type_id"),
        nullable=False,
        comment="Fuel type ID",
    )
    organization_id = Column(
        Integer,
        ForeignKey("organization.organization_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Owning organisation; NULL for non-registered producers.",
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
    feedstock = Column(String(255), nullable=False, comment="Feedstock")
    feedstock_location = Column(
        String(1000), nullable=False, comment="Feedstock location"
    )
    feedstock_misc = Column(String(500), nullable=True, comment="Feedstock misc")
    co_processed = Column(
        String(50),
        nullable=False,
        server_default="No",
        comment="Whether the fuel is co-processed",
    )

    fuel_production_facility_city = Column(
        String(1000), nullable=True, comment="City of the fuel production"
    )
    fuel_production_facility_province_state = Column(
        String(1000), nullable=True, comment="Province or state of the fuel production"
    )
    fuel_production_facility_country = Column(
        String(1000), nullable=True, comment="Country of the fuel production"
    )

    facility_nameplate_capacity = Column(
        Integer, nullable=True, comment="Nameplate capacity"
    )
    facility_nameplate_capacity_unit = Column(
        catalog_enum(QuantityUnitsEnum, QUANTITY_UNITS_VALUES),
        nullable=True,
        comment="Units of fuel quantity",
    )
    former_company = Column(String(500), nullable=True, comment="Former company")
    notes = Column(String(1000), nullable=True, comment="Notes")
    expiry_notification_sent_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when expiry notification email was sent. Used to prevent duplicate notifications.",
    )

    # Define the relationships
    fuel_code_status = relationship(
        "FuelCodeStatus", back_populates="fuel_codes", lazy="selectin"
    )
    fuel_code_prefix = relationship(
        "FuelCodePrefix", back_populates="fuel_codes", lazy="selectin"
    )
    fuel_type = relationship("FuelType", back_populates="fuel_codes", lazy="selectin")
    organization = relationship("Organization", lazy="selectin")
    fuel_production_facility = relationship(
        "FuelProductionFacility", back_populates="fuel_codes", lazy="selectin"
    )
    ci_application_associations = relationship(
        "CIApplicationFuelCodeAssociation",
        back_populates="fuel_code",
        cascade="all, delete, delete-orphan",
        lazy="selectin",
    )
    additional_attributes = relationship(
        "FuelCodeAdditionalAttribute",
        back_populates="fuel_code",
        cascade="all, delete, delete-orphan",
        lazy="selectin",
    )

    feedstock_fuel_transport_modes = relationship(
        "FeedstockFuelTransportMode",
        back_populates="feedstock_fuel_code",
        primaryjoin="FuelCode.fuel_code_id == FeedstockFuelTransportMode.fuel_code_id",
        cascade="all, delete, delete-orphan",
        lazy="selectin",
    )

    finished_fuel_transport_modes = relationship(
        "FinishedFuelTransportMode",
        back_populates="finished_fuel_code",
        primaryjoin="FuelCode.fuel_code_id == FinishedFuelTransportMode.fuel_code_id",
        cascade="all, delete, delete-orphan",
        lazy="selectin",
    )

    history_records = relationship(
        "FuelCodeHistory",
        back_populates="fuel_code",
        primaryjoin="FuelCode.fuel_code_id == FuelCodeHistory.fuel_code_id",
        foreign_keys="FuelCodeHistory.fuel_code_id",
        lazy="selectin",
        cascade="all, delete, delete-orphan",
    )

    @property
    def fuel_code(self):
        return self.fuel_code_prefix.prefix + self.fuel_suffix
