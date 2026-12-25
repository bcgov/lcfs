import uuid
from lcfs.db.base import ActionTypeEnum, BaseModel, Auditable
from sqlalchemy import (
    CheckConstraint,
    Column,
    Integer,
    String,
    Text,
    ForeignKey,
    Double,
    DateTime,
    UniqueConstraint,
    Boolean,
    Enum,
    text,
    Index,
)
from sqlalchemy.orm import relationship
from datetime import datetime


# Association table for charging equipment, ComplianceReport, and Organization with additional data
class ComplianceReportChargingEquipment(BaseModel, Auditable):
    """
    Association table linking Charging Equipment, Compliance Report, and Organization
    with supply period and usage data
    """

    __tablename__ = "compliance_report_charging_equipment"
    __table_args__ = (
        Index("idx_crce_org_report_active_equipment_version", "organization_id", "compliance_report_id", "is_active", "charging_equipment_id", "charging_equipment_version"),
        Index("ix_crce_reporting_revision_key", "compliance_report_group_uuid", "charging_equipment_id", "charging_equipment_version", "organization_id", text("version DESC")),
        UniqueConstraint(
            "compliance_report_group_uuid",
            "charging_equipment_id",
            "charging_equipment_version",
            "supply_from_date",
            "supply_to_date",
            "version",
            name="uix_compliance_reporting_equipment_dates",
        ),
        UniqueConstraint(
            "compliance_report_group_uuid",
            "charging_equipment_id",
            "charging_equipment_version",
            "organization_id",
            "version",
            name="uix_compliance_reporting_period_by_org",
        ),
        CheckConstraint(
            "supply_to_date >= supply_from_date", name="check_supply_date_order"
        ),
        {
            "comment": "Association between Charging Equipment, Compliance Report, and Organization with supply data"
        },
    )

    # Primary key
    charging_equipment_compliance_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the charging equipment compliance association",
    )

    # Foreign keys to the three main entities
    charging_equipment_id = Column(
        Integer,
        ForeignKey("charging_equipment.charging_equipment_id", ondelete="CASCADE"),
        nullable=False,
        comment="Reference to charging equipment",
        index=True,
    )
    charging_equipment_version = Column(
        Integer,
        nullable=False,
        comment="Version of the referenced charging equipment when this record was created",
    )

    compliance_report_id = Column(
        Integer,
        ForeignKey("compliance_report.compliance_report_id", ondelete="CASCADE"),
        nullable=False,
        comment="Reference to compliance report",
        index=True,
    )
    compliance_report_group_uuid = Column(
        String(36),
        nullable=False,
        default=lambda: str(uuid.uuid4()),
        comment="UUID that groups all versions of a compliance report",
    )

    organization_id = Column(
        Integer,
        ForeignKey("organization.organization_id"),
        nullable=False,
        comment="Reference to organization",
        index=True,
    )
    version = Column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        comment="Version number for this report-equipment association within its reporting group",
    )
    action_type = Column(
        Enum(ActionTypeEnum, name="actiontypeenum"),
        nullable=False,
        server_default=text("'CREATE'"),
        comment="Action type for this report-equipment association version",
    )

    # Required data columns
    supply_from_date = Column(
        DateTime,
        nullable=False,
        comment="Start date of the supply period",
    )

    supply_to_date = Column(
        DateTime,
        nullable=False,
        comment="End date of the supply period",
    )

    # Optional data columns
    kwh_usage = Column(
        Double,
        nullable=True,
        comment="kWh usage during the supply period (optional)",
    )

    compliance_notes = Column(
        Text,
        nullable=True,
        comment="Optional notes about compliance for this association",
    )
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
        comment="Indicates whether the reporting row is active for compliance",
    )

    # Relationships
    charging_equipment = relationship(
        "ChargingEquipment", back_populates="compliance_associations"
    )
    compliance_report = relationship(
        "ComplianceReport", back_populates="charging_equipment_associations"
    )
    organization = relationship(
        "Organization", back_populates="charging_equipment_compliance_associations"
    )

    def __repr__(self):
        return (
            f"<ComplianceReportChargingEquipment("
            f"id={self.charging_equipment_compliance_id}, "
            f"charging_equipment_id={self.charging_equipment_id}, "
            f"charging_equipment_version={self.charging_equipment_version}, "
            f"compliance_report_id={self.compliance_report_id}, "
            f"organization_id={self.organization_id}, "
            f"supply_period={self.supply_from_date} to {self.supply_to_date}"
            f")>"
        )

    @property
    def supply_period_days(self):
        """Calculate the number of days in the supply period."""
        if self.supply_from_date and self.supply_to_date:
            return (self.supply_to_date - self.supply_from_date).days + 1
        return None
