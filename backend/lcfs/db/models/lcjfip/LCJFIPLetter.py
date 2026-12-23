import enum

from sqlalchemy import Column, Date, Enum, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from lcfs.db.base import Auditable, BaseModel


class LCJFIPLetterTypeEnum(enum.Enum):
    """The program letters an IDIR analyst issues (#5284, #5285, #5286)."""

    Award = "Award"
    CashDisbursement = "CashDisbursement"
    CreditDisbursement = "CreditDisbursement"


lcjfip_letter_type_enum = Enum(LCJFIPLetterTypeEnum, name="lcjfip_letter_type_enum")


class LCJFIPLetter(BaseModel, Auditable):
    """
    A letter issued from LCJFIP applications.

    The merge data is a snapshot of every value placed in the letter when it
    was issued, so the letter reads the same when it is downloaded later, even
    if the application or organization has changed since. Issued letters are
    never edited: a corrected letter is a new row.
    """

    __tablename__ = "lcjfip_letter"
    __table_args__ = {
        "comment": (
            "Letters issued from LCJFIP applications: incentive award letters "
            "and cash or credit incentive disbursement letters."
        )
    }

    lcjfip_letter_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the issued letter.",
    )
    letter_type = Column(
        lcjfip_letter_type_enum,
        nullable=False,
        comment="Award, CashDisbursement or CreditDisbursement.",
    )
    lcjfip_application_id = Column(
        Integer,
        ForeignKey(
            "lcjfip_application.lcjfip_application_id",
            name="fk_lcjfip_letter_lcjfip_application_id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
        comment="Application whose contact, airline and address the letter is addressed to.",
    )
    reference = Column(
        String(100),
        nullable=True,
        comment="Letter reference ('Ref'), as entered by the analyst.",
    )
    letter_date = Column(
        Date,
        nullable=False,
        comment="Date printed on the letter.",
    )
    template_version = Column(
        String(50),
        nullable=False,
        comment="Version of the letter template the letter was issued with.",
    )
    merge_data = Column(
        JSONB,
        nullable=False,
        comment="Snapshot of every value placed in the letter when it was issued.",
    )

    application = relationship("LCJFIPApplication", lazy="selectin")
    lines = relationship(
        "LCJFIPLetterApplication",
        back_populates="letter",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="LCJFIPLetterApplication.display_order",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<LCJFIPLetter(id={self.lcjfip_letter_id}, type={self.letter_type})>"


class LCJFIPLetterApplication(BaseModel, Auditable):
    """
    An application a letter covers, with the amount the letter states for it:
    the approved incentive in an award letter, the authorized disbursement in a
    disbursement letter. CAD for cash, LCFS credits for credit incentives.
    """

    __tablename__ = "lcjfip_letter_application"
    __table_args__ = {
        "comment": (
            "Applications covered by an issued LCJFIP letter, with the "
            "approved or authorized amount the letter states for each."
        )
    }

    lcjfip_letter_application_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Unique identifier for the letter line.",
    )
    lcjfip_letter_id = Column(
        Integer,
        ForeignKey(
            "lcjfip_letter.lcjfip_letter_id",
            name="fk_lcjfip_letter_application_lcjfip_letter_id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
        comment="Issued letter.",
    )
    lcjfip_application_id = Column(
        Integer,
        ForeignKey(
            "lcjfip_application.lcjfip_application_id",
            name="fk_lcjfip_letter_application_lcjfip_application_id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
        comment="Application the line covers.",
    )
    amount = Column(
        Numeric(15, 2),
        nullable=False,
        comment="Approved incentive (award) or authorized disbursement: CAD for cash, LCFS credits for credit incentives.",
    )
    display_order = Column(
        Integer,
        nullable=False,
        comment="Row order in the letter's table.",
    )

    letter = relationship("LCJFIPLetter", back_populates="lines")
    application = relationship("LCJFIPApplication", lazy="selectin")

    def __repr__(self) -> str:
        return (
            f"<LCJFIPLetterApplication(letter={self.lcjfip_letter_id}, "
            f"application={self.lcjfip_application_id})>"
        )
