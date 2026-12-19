"""Schemas for the LCJFIP letters API (#5284, #5285, #5286)."""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import Field, field_validator

from lcfs.db.models.lcjfip import LCJFIPLetterTypeEnum
from lcfs.web.api.base import BaseSchema

# lcjfip_letter_application.amount is NUMERIC(15, 2).
MAX_AMOUNT = Decimal("9999999999999.99")


class LCJFIPLetterLineInputSchema(BaseSchema):
    """
    An application the letter covers. The amount is the approved incentive in
    an award letter and the authorized disbursement in a disbursement letter.
    """

    lcjfip_application_id: int
    amount: Optional[Decimal] = Field(None, ge=0, le=MAX_AMOUNT, decimal_places=2)


class LCJFIPLetterRequestSchema(BaseSchema):
    """
    The values an analyst supplies for a letter. Everything else comes from
    the applications. A field left empty shows as an unresolved placeholder in
    the preview and stops the letter from being issued.
    """

    letter_type: LCJFIPLetterTypeEnum
    reference: Optional[str] = Field(None, max_length=100)
    letter_date: Optional[date] = None
    # Empty means the application the letter is generated from, with no amount.
    lines: List[LCJFIPLetterLineInputSchema] = Field(default_factory=list)

    @field_validator("reference", mode="before")
    @classmethod
    def _blank_reference(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class LCJFIPLetterPreviewSchema(BaseSchema):
    """
    The letter as it would be issued. ``missing_fields`` names every required
    value that is still unresolved; the letter can be issued once it is empty.
    """

    html: str
    missing_fields: List[str]
    can_issue: bool


class LCJFIPLetterSchema(BaseSchema):
    """An issued letter."""

    lcjfip_letter_id: int
    letter_type: LCJFIPLetterTypeEnum
    title: str
    reference: Optional[str] = None
    letter_date: date
    application_numbers: List[str]
    template_version: str
    issued_by: Optional[str] = None
    issued_date: Optional[datetime] = None
