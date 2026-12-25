from sqlalchemy import Column, Integer, String, ForeignKey, Numeric, BigInteger
from sqlalchemy import CheckConstraint, UniqueConstraint, Index, text
from sqlalchemy.orm import relationship

from lcfs.db.base import BaseModel, Auditable, DisplayOrder, Versioning


class AllocationAgreement(BaseModel, Auditable, Versioning, DisplayOrder):
    __tablename__ = "allocation_agreement"
    __table_args__ = (
        Index("idx_allocation_agreement_report_group_version_action", "compliance_report_id", "group_uuid", text("version DESC"), "action_type"),
        Index("ix_allocation_agreement_group_uuid", "group_uuid"),
        Index("ix_allocation_agreement_compliance_report_id", "compliance_report_id"),
        UniqueConstraint(
            "group_uuid", "version", name="uq_allocation_agreement_group_uuid_version"
        ),
        CheckConstraint(
            "quantity >= 0 AND q1_quantity >= 0 AND q2_quantity >= 0"
            " AND q3_quantity >= 0 AND q4_quantity >= 0",
            name="quantities_non_negative",
        ),
        {
            "comment": "Records allocation agreements where the reporting obligation is passed from one party to another. Each party must report their end of the transaction."
        },
    )

    allocation_agreement_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the allocation agreement",
    )
    transaction_partner = Column(
        String, nullable=False, comment="Partner involved in the transaction"
    )
    postal_address = Column(
        String, nullable=False, comment="Postal address of the transaction partner"
    )
    transaction_partner_email = Column(
        String, nullable=True, comment="Transaction Partner email"
    )
    transaction_partner_phone = Column(
        String, nullable=True, comment="Transaction Partner phone number"
    )
    ci_of_fuel = Column(
        Numeric(10, 2), nullable=True, comment="The Carbon intensity of fuel"
    )
    quantity = Column(
        BigInteger,
        nullable=True,
        comment="Quantity of fuel involved in the transaction",
    )
    q1_quantity = Column(
        BigInteger,
        nullable=True,
        comment="Quantity of fuel involved in Q1 (early issuance only)",
    )
    q2_quantity = Column(
        BigInteger,
        nullable=True,
        comment="Quantity of fuel involved in Q2 (early issuance only)",
    )
    q3_quantity = Column(
        BigInteger,
        nullable=True,
        comment="Quantity of fuel involved in Q3 (early issuance only)",
    )
    q4_quantity = Column(
        BigInteger,
        nullable=True,
        comment="Quantity of fuel involved in Q4 (early issuance only)",
    )
    quantity_not_sold = Column(
        BigInteger,
        nullable=True,
        comment="Quantity not sold or supplied within the compliance period",
        default=0,
    )
    units = Column(
        String,
        nullable=False,
        comment="Units of the fuel quantity. Auto-selected, locked field.",
    )
    fuel_type_other = Column(
        String(1000), nullable=True, comment="Other fuel type if one provided"
    )

    allocation_transaction_type_id = Column(
        Integer,
        ForeignKey("allocation_transaction_type.allocation_transaction_type_id"),
        nullable=False,
        comment="Foreign key to the transaction type",
    )
    fuel_type_id = Column(
        Integer,
        ForeignKey("fuel_type.fuel_type_id"),
        nullable=False,
        comment="Foreign key to the fuel type",
    )
    fuel_category_id = Column(
        Integer,
        ForeignKey("fuel_category.fuel_category_id"),
        nullable=True,
        comment="Foreign key to the fuel category",
    )
    provision_of_the_act_id = Column(
        Integer,
        ForeignKey("provision_of_the_act.provision_of_the_act_id"),
        nullable=True,
        comment="Foreign key to the provision of the act",
    )
    fuel_code_id = Column(
        Integer,
        ForeignKey("fuel_code.fuel_code_id"),
        nullable=True,
        comment="Foreign key to the fuel code",
    )
    compliance_report_id = Column(
        Integer,
        ForeignKey("compliance_report.compliance_report_id"),
        nullable=False,
        comment="Foreign key to the compliance report",
    )

    allocation_transaction_type = relationship(
        "AllocationTransactionType", lazy="joined"
    )
    fuel_type = relationship("FuelType", lazy="joined")
    fuel_category = relationship("FuelCategory", lazy="joined")
    provision_of_the_act = relationship("ProvisionOfTheAct", lazy="joined")
    fuel_code = relationship("FuelCode", lazy="joined")
    compliance_report = relationship(
        "ComplianceReport", back_populates="allocation_agreements"
    )

    def __repr__(self):
        return f"<AllocationAgreement(id={self.allocation_agreement_id}, transaction_partner={self.transaction_partner})>"
