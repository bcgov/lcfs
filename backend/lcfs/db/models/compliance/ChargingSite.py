from lcfs.db.base import BaseModel, Auditable, Versioning
from lcfs.utils.unique_key_generators import next_base36
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    ForeignKey,
    Table,
    UniqueConstraint,
    Index,
    select,
    event,
    Double,
    func,
    text,
)
from sqlalchemy.orm import relationship, Session

from lcfs.web.api.versioning_query_helper import VersioningQueryHelper


charging_site_document_association = Table(
    "charging_site_document_association",
    BaseModel.metadata,
    Column(
        "charging_site_id",
        Integer,
        ForeignKey("charging_site.charging_site_id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "document_id",
        Integer,
        ForeignKey("document.document_id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class ChargingSite(BaseModel, Auditable, Versioning):
    """
    Model representing a charging site
    """

    __tablename__ = "charging_site"
    __table_args__ = (
        Index("idx_charging_site_group_uuid_org_version", "group_uuid", "organization_id", text("version DESC")),
        Index("ix_charging_site_group_uuid_version_id", "group_uuid", text("version DESC"), text("charging_site_id DESC")),
        Index("idx_charging_site_organization_id", "organization_id"),
        Index("ix_charging_site_allocating_org_id", "allocating_organization_id"),
        Index("idx_charging_site_status_id", "status_id"),
        Index("idx_charging_site_site_code", "site_code"),
        UniqueConstraint(
            "organization_id",
            "site_name",
            "site_code",
            "version",
            name="uq_charging_site_org_name",
        ),
        UniqueConstraint(
            "charging_site_id",
            "version",
            name="uq_charging_site_id_version",
        ),
        {"comment": "Charging sites"},
    )

    charging_site_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the charging site",
    )

    organization_id = Column(
        Integer,
        ForeignKey("organization.organization_id"),
        nullable=False,
        comment="Associated organization ID",
    )

    allocating_organization_id = Column(
        Integer,
        ForeignKey("organization.organization_id"),
        nullable=True,
        comment="FK to allocating organization (null if not matched)",
    )

    allocating_organization_name = Column(
        Text,
        nullable=True,
        comment="Name of the allocating organization (text field, used when ID cannot be matched)",
    )

    status_id = Column(
        Integer,
        ForeignKey("charging_site_status.charging_site_status_id"),
        nullable=False,
        comment="Current status of the charging site",
    )

    site_code = Column(
        String(5),
        nullable=False,
        comment="Auto-generated 5-character alphanumeric site code",
    )

    site_name = Column(
        String(255),
        nullable=False,
        comment="Name of the charging site",
    )

    street_address = Column(
        String(255),
        nullable=False,
        comment="Street address of the charging site",
    )

    city = Column(
        String(100),
        nullable=False,
        comment="City where the charging site is located",
    )

    postal_code = Column(
        String(10),
        nullable=False,
        comment="Postal code of the charging site",
    )

    latitude = Column(
        Double,
        nullable=True,
        comment="Latitude coordinate of the charging site location",
    )

    longitude = Column(
        Double,
        nullable=True,
        comment="Longitude coordinate of the charging site location",
    )

    notes = Column(
        Text,
        nullable=True,
        comment="Optional notes about the charging site",
    )

    # Relationships
    organization = relationship(
        "Organization",
        foreign_keys=[organization_id],
        back_populates="charging_sites",
    )

    allocating_organization = relationship(
        "Organization",
        foreign_keys=[allocating_organization_id],
    )

    status = relationship("ChargingSiteStatus", back_populates="charging_sites")

    documents = relationship(
        "Document",
        secondary=charging_site_document_association,
        back_populates="charging_sites",
    )

    charging_equipment = relationship(
        "ChargingEquipment", back_populates="charging_site"
    )

    def __repr__(self):
        return (
            f"<ChargingSite("
            f"id={self.charging_site_id}, "
            f"site_code='{self.site_code}', "
            f"name='{self.site_name}', "
            f"version={self.version}"
            f")>"
        )


@event.listens_for(ChargingSite, "before_insert")
def generate_site_code(mapper, connection, target):
    # Auto-generates a unique 5-character site code (base-36: 0-9, A-Z).
    # Supports up to 60,466,176 global site codes.
    code = getattr(target, "site_code", None)
    if code and code != "" and code != 'None':
        target.site_code = str(code).upper()
        return

    session = Session(bind=connection)
    try:
        max_code = session.execute(
            select(ChargingSite.site_code)
            .order_by(ChargingSite.site_code.desc())
            .limit(1)
        ).scalar_one_or_none()

        target.site_code = next_base36(max_code, width=5)
    finally:
        session.close()


def latest_charging_site_version_subquery():
    """
    Helper subquery that returns the latest version number for each charging site group UUID.
    Used to ensure queries only work with the most recent version of a site record group.
    """
    return VersioningQueryHelper.latest_version_subquery(
        ChargingSite,
        version_label="latest_version",
    )
