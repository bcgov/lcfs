from lcfs.web.api.base import BaseSchema
from pydantic import Field


class DirectorReviewCountsSchema(BaseSchema):
    transfers: int
    compliance_reports: int
    initiative_agreements: int
    # Designated actions a manager recommended to the Director (#5017).
    designated_actions: int = 0
    admin_adjustments: int
    fuel_codes: int


class TransactionCountsSchema(BaseSchema):
    transfers: int
    initiative_agreements: int
    admin_adjustments: int


class OrganizarionTransactionCountsSchema(BaseSchema):
    transfers: int


class OrgComplianceReportCountsSchema(BaseSchema):
    in_progress: int
    awaiting_gov_review: int


class ComplianceReportCountsSchema(BaseSchema):
    pending_reviews: int = Field(default=0)


class FuelCodeCountsSchema(BaseSchema):
    draft_fuel_codes: int = Field(default=0)


class OrgFuelCodeCountsSchema(BaseSchema):
    draft: int = Field(default=0)
    submitted: int = Field(default=0)


class CIApplicationCountsSchema(BaseSchema):
    in_progress: int = Field(default=0)


class InitiativeAgreementCountsSchema(BaseSchema):
    # Counts of agreement-kind records by lifecycle status; legacy award
    # rows are excluded (#4895). The card shows only agreements underway.
    underway: int = Field(default=0)


class OrgInitiativeAgreementCountsSchema(BaseSchema):
    # The caller's organization's agreements by lifecycle status, for the
    # BCeID dashboard card (#4893).
    underway: int = Field(default=0)
    completed: int = Field(default=0)
