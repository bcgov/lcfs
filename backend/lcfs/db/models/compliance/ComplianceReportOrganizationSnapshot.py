from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    Boolean,
    Float,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import relationship

from lcfs.db.base import BaseModel, Auditable


class ComplianceReportOrganizationSnapshot(BaseModel, Auditable):
    __tablename__ = "compliance_report_organization_snapshot"
    __table_args__ = (
        Index("ix_cr_organization_snapshot_compliance_report_id", "compliance_report_id"),
        UniqueConstraint(
            "compliance_report_id",
            name="uq_compliance_report_organization_snapshot_report",
        ),
        {
            "comment": "Contains organization snapshots that are attached to each compliance report for audit purposes."
        },
    )

    organization_snapshot_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the organization",
    )

    compliance_report_id = Column(
        Integer, ForeignKey("compliance_report.compliance_report_id"), nullable=True
    )

    name = Column(String(500), comment="Organization's legal name")
    operating_name = Column(
        String(500), nullable=True, comment="Organization's Operating name"
    )
    email = Column(String(255), nullable=True, comment="Organization's email address")
    phone = Column(String(50), nullable=True, comment="Organization's phone number")
    contact_name = Column(
        String(500), nullable=True, comment="Organization's contact name"
    )
    head_office_address = Column(
        String(500), nullable=True, comment="Organization's address in BC"
    )
    # Postal service address; the database comment predates this distinction.
    service_address = Column(
        String(500), nullable=True, comment="Organization's address in BC"
    )
    records_address = Column(
        String(500),
        nullable=True,
        comment="Organization's address in BC where records are maintained.",
    )
    # Geocoding prefers records, then service, then head office address.
    latitude = Column(
        Float,
        nullable=True,
        comment="Latitude coordinate for mapping (from records_address, service_address, or head_office_address)",
    )
    longitude = Column(
        Float,
        nullable=True,
        comment="Longitude coordinate for mapping (from records_address, service_address, or head_office_address)",
    )

    is_edited = Column(
        Boolean,
        nullable=False,
        default=False,
        comment="Organization's address for Postal Service",
    )

    compliance_report = relationship(
        "ComplianceReport", back_populates="organization_snapshot"
    )
