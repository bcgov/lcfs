from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    String,
    TIMESTAMP,
    UniqueConstraint,
    func,
    text,
)

from lcfs.db.base import Auditable, BaseModel, get_current_user


class ReportOpening(BaseModel, Auditable):
    __tablename__ = "report_opening"
    __table_args__ = (
        UniqueConstraint("compliance_year", name="uq_report_opening_compliance_year"),
        {
            "comment": "Stores per-year configuration for compliance reporting availability and permissions.",
        },
    )

    report_opening_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the report opening row",
    )
    create_date = Column(
        TIMESTAMP(timezone=True),
        server_default=text("now()"),
        comment="Date/time when the record was created",
    )
    update_date = Column(
        TIMESTAMP(timezone=True),
        server_default=text("now()"),
        onupdate=func.now(),
        comment="Date/time when the record was last updated",
    )
    create_user = Column(
        String,
        default=get_current_user,
        comment="User who created the record",
    )
    update_user = Column(
        String,
        default=get_current_user,
        onupdate=get_current_user,
        comment="User who last updated the record",
    )
    compliance_year = Column(
        Integer,
        nullable=False,
        comment="Compliance year that this configuration applies to",
    )
    compliance_reporting_enabled = Column(
        Boolean,
        nullable=False,
        server_default=text("true"),
        default=True,
        comment="If TRUE, suppliers can create compliance reports for this year",
    )
    early_issuance_enabled = Column(
        Boolean,
        nullable=False,
        server_default=text("false"),
        default=False,
        comment="Indicates whether early issuance is enabled for this year",
    )
    create_supplemental_enabled = Column(
        Boolean,
        nullable=False,
        server_default=text("true"),
        default=True,
        comment=(
            "If True, the Create supplemental report button is shown to BCeID "
            "users for this year (when it is otherwise eligible to appear)"
        ),
    )

    def __repr__(self) -> str:  # pragma: no cover - simple repr
        return (
            f"<ReportOpening(year={self.compliance_year}, "
            f"enabled={self.compliance_reporting_enabled})>"
        )
