from datetime import datetime
from enum import Enum
from pydantic import Field
from typing import ClassVar, Optional, Union, Literal, Any
from typing import List, NamedTuple

from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.web.api.base import BaseSchema, FilterModel, SortOrder
from lcfs.web.api.base import PaginationResponseSchema
from lcfs.web.api.common.schema import CompliancePeriodBaseSchema
from lcfs.web.api.organizations.schema import OrganizationTypeSchema
from lcfs.web.api.compliance_report.constants import FORMATS
from lcfs.web.api.fuel_code.schema import EndUseTypeSchema, EndUserTypeSchema

"""
Base - all shared attributes of a resource
Create - attributes required to create a new resource - used at POST requests
Update - attributes that can be updated - used at PUT requests
InDB - attributes present on any resource coming out of the database
Public - attributes present on public facing resources being returned from GET, POST, and PUT requests
"""


class ReturnStatus(Enum):
    ANALYST = "Return to analyst"
    MANAGER = "Return to manager"
    SUPPLIER = "Return to supplier"


RETURN_STATUS_MAPPER = {
    ReturnStatus.ANALYST.value: ComplianceReportStatusEnum.Submitted.value,
    ReturnStatus.MANAGER.value: ComplianceReportStatusEnum.Recommended_by_analyst.value,
    ReturnStatus.SUPPLIER.value: ComplianceReportStatusEnum.Draft.value,
}


class SupplementalInitiatorType(str, Enum):
    SUPPLIER_SUPPLEMENTAL = "Supplier Supplemental"
    GOVERNMENT_REASSESSMENT = "Government Reassessment"
    GOVERNMENT_INITIATED = "Government Initiated"


class ReportingFrequency(str, Enum):
    ANNUAL = "Annual"
    QUARTERLY = "Quarterly"


class PortsEnum(str, Enum):
    SINGLE_PORT = "Single port"
    DUAL_PORT = "Dual port"


class SummarySchema(BaseSchema):
    summary_id: int
    is_locked: bool
    line_11_non_compliance_penalty_payable: float = 0
    line_11_fossil_derived_base_fuel_total: Optional[float] = 0
    line_21_non_compliance_penalty_payable: float = 0
    total_renewable_fuel_supplied: Optional[float] = 0
    has_renewable_fuel_requirement: Optional[bool] = True

    class Config:
        extra = "ignore"


class ComplianceReportStatusSchema(BaseSchema):
    compliance_report_status_id: int
    status: str


class SnapshotSchema(BaseSchema):
    pass


class ComplianceReportOrganizationSchema(BaseSchema):
    organization_id: int
    organization_code: str
    name: str


class ComplianceReportUserSchema(BaseSchema):
    first_name: str
    last_name: str
    organization: Optional[ComplianceReportOrganizationSchema] = None


class AssignedAnalystSchema(BaseSchema):
    user_profile_id: int
    first_name: str
    last_name: str
    initials: Optional[str] = None
    full_name: Optional[str] = None

    @classmethod
    def model_validate(cls, analyst):
        if analyst is None:
            return None

        # Handle both dictionary and object inputs
        if isinstance(analyst, dict):
            user_profile_id = analyst.get("user_profile_id")
            first_name = analyst.get("first_name", "") or ""
            last_name = analyst.get("last_name", "") or ""
        else:
            user_profile_id = analyst.user_profile_id
            first_name = analyst.first_name or ""
            last_name = analyst.last_name or ""

        initials = f"{first_name[0] if first_name else ''}{last_name[0] if last_name else ''}".upper()
        full_name = (
            f"{initials} - {first_name} {last_name}" if initials else "Unassigned"
        )

        return cls(
            user_profile_id=user_profile_id,
            first_name=first_name,
            last_name=last_name,
            initials=initials,
            full_name=full_name,
        )


class ComplianceReportHistorySchema(BaseSchema):
    compliance_report_history_id: int
    compliance_report_id: int
    status: ComplianceReportStatusSchema
    user_profile: ComplianceReportUserSchema
    display_name: Optional[str] = None
    is_return: bool = False
    create_date: datetime


class NotionalTransfersSchema(BaseSchema):
    pass


class FuelSuppliesSchema(BaseSchema):
    pass


class AllocationAgreementSchema(BaseSchema):
    pass


class LevelOfEquipmentSchema(BaseSchema):
    level_of_equipment_id: int
    name: str
    description: Optional[str] = None
    display_order: int


class FSEOptionsSchema(BaseSchema):
    intended_use_types: List[EndUseTypeSchema]
    intended_user_types: List[EndUserTypeSchema]
    levels_of_equipment: List[LevelOfEquipmentSchema]
    ports: ClassVar[List[str]] = [port.value for port in PortsEnum]


class ComplianceReportBaseSchema(BaseSchema):
    compliance_report_id: int
    compliance_report_group_uuid: Optional[str]
    version: Optional[int]
    supplemental_initiator: Optional[SupplementalInitiatorType] = None
    compliance_period_id: int
    compliance_period: CompliancePeriodBaseSchema
    organization_id: int
    organization: ComplianceReportOrganizationSchema
    summary: Optional[SummarySchema]
    current_status_id: int
    current_status: ComplianceReportStatusSchema
    transaction_id: Optional[int] = None
    nickname: Optional[str] = None
    supplemental_note: Optional[str] = None
    reporting_frequency: Optional[ReportingFrequency] = None
    update_date: Optional[datetime] = None
    history: Optional[List[ComplianceReportHistorySchema]] = None
    has_supplemental: bool = False
    legacy_id: Optional[int] = None
    assessment_statement: Optional[str] = None
    is_non_assessment: Optional[bool] = False
    is_renewable_fuel_exempted: Optional[bool] = False
    is_low_carbon_fuel_exempted: Optional[bool] = False
    assigned_analyst: Optional[AssignedAnalystSchema] = None

    @classmethod
    def model_validate(cls, obj):
        # Handle assigned analyst conversion for the detailed view
        assigned_analyst = None
        if hasattr(obj, "assigned_analyst") and obj.assigned_analyst:
            assigned_analyst = AssignedAnalystSchema.model_validate(
                obj.assigned_analyst
            )

        # Get the base dictionary and remove private SQLAlchemy attributes
        if hasattr(obj, "__dict__"):
            data = {k: v for k, v in obj.__dict__.items() if not k.startswith("_")}
        else:
            data = {
                field: getattr(obj, field, None) for field in cls.model_fields.keys()
            }

        data["assigned_analyst"] = assigned_analyst

        return cls(**data)


class LastCommentSchema(BaseSchema):
    comment: str
    full_name: str
    create_date: datetime


class ComplianceReportViewSchema(BaseSchema):
    compliance_report_id: int
    compliance_report_group_uuid: str
    version: int
    compliance_period_id: int
    compliance_period: str
    organization_id: int
    organization_name: str
    report_type: str
    report_status_id: int
    report_status: str
    update_date: datetime
    last_comment: Optional[LastCommentSchema] = None
    supplemental_initiator: Optional[SupplementalInitiatorType] = None
    report_frequency: Optional[ReportingFrequency] = None
    legacy_id: Optional[int] = None
    transaction_id: Optional[int] = None
    assessment_statement: Optional[str] = None
    is_latest: bool
    latest_report_supplemental_initiator: Optional[SupplementalInitiatorType] = None
    latest_supplemental_create_date: Optional[datetime] = None
    latest_status: Optional[str] = None
    latest_supplemental_has_been_submitted: bool = False
    assigned_analyst: Optional[AssignedAnalystSchema] = None

    @classmethod
    def model_validate(cls, obj):
        # Handle assigned analyst conversion from database view fields
        assigned_analyst = None

        # Handle both dictionary and object inputs
        if isinstance(obj, dict):
            assigned_analyst_id = obj.get("assigned_analyst_id")
            if assigned_analyst_id:
                first_name = obj.get("assigned_analyst_first_name", "") or ""
                last_name = obj.get("assigned_analyst_last_name", "") or ""
                initials = f"{first_name[0] if first_name else ''}{last_name[0] if last_name else ''}".upper()

                assigned_analyst = AssignedAnalystSchema(
                    user_profile_id=assigned_analyst_id,
                    first_name=first_name,
                    last_name=last_name,
                    initials=initials,
                )
            data = obj.copy()
        else:
            # Handle object inputs
            if hasattr(obj, "assigned_analyst_id") and obj.assigned_analyst_id:
                first_name = getattr(obj, "assigned_analyst_first_name", "") or ""
                last_name = getattr(obj, "assigned_analyst_last_name", "") or ""
                initials = f"{first_name[0] if first_name else ''}{last_name[0] if last_name else ''}".upper()

                assigned_analyst = AssignedAnalystSchema(
                    user_profile_id=obj.assigned_analyst_id,
                    first_name=first_name,
                    last_name=last_name,
                    initials=initials,
                )

            # Get the base dictionary from object
            if hasattr(obj, "__dict__"):
                data = obj.__dict__.copy()
            else:
                data = {
                    field: getattr(obj, field, None)
                    for field in cls.model_fields.keys()
                }

        data["assigned_analyst"] = assigned_analyst

        return cls(**data)


class ChainedComplianceReportSchema(BaseSchema):
    report: ComplianceReportBaseSchema
    chain: Optional[List[ComplianceReportBaseSchema]] = []
    is_newest: bool
    had_been_assessed: Optional[bool] = False
    has_government_reassessment_in_progress: Optional[bool] = False
    create_supplemental_enabled: Optional[bool] = None


class ComplianceReportScheduleOverviewItemSchema(BaseSchema):
    count: int = 0
    active_count: int = 0
    deleted_count: int = 0
    was_edited: bool = False
    has_charging_equipment: bool = False


class ComplianceReportScheduleOverviewSchema(BaseSchema):
    supporting_docs: ComplianceReportScheduleOverviewItemSchema
    fuel_supplies: ComplianceReportScheduleOverviewItemSchema
    final_supply_equipments: ComplianceReportScheduleOverviewItemSchema
    allocation_agreements: ComplianceReportScheduleOverviewItemSchema
    notional_transfers: ComplianceReportScheduleOverviewItemSchema
    other_uses: ComplianceReportScheduleOverviewItemSchema
    fuel_exports: ComplianceReportScheduleOverviewItemSchema


class ComplianceReportYearNavigationItemSchema(BaseSchema):
    compliance_report_id: int
    compliance_period: str


class ComplianceReportYearNavigationSchema(BaseSchema):
    current_compliance_period: str
    previous: Optional[ComplianceReportYearNavigationItemSchema] = None
    next: Optional[ComplianceReportYearNavigationItemSchema] = None


class ComplianceReportReviewMetricSchema(BaseSchema):
    label: str
    value: Optional[Union[str, float, int]] = None
    comparison_value: Optional[Union[str, float, int]] = None
    delta: Optional[float] = None
    percent_change: Optional[float] = None
    units: Optional[str] = None


class ComplianceReportReviewFindingSchema(BaseSchema):
    review_area: str
    severity: Literal["informational", "review", "concern"]
    title: str
    detail: str
    source: str
    evidence: List[ComplianceReportReviewMetricSchema] = Field(default_factory=list)
    suggested_follow_up: Optional[str] = None
    confidence: Literal["high", "medium", "low"] = "high"


class ComplianceReportReviewSectionSchema(BaseSchema):
    section: str
    status: Literal["clear", "review", "concern"]
    findings: List[ComplianceReportReviewFindingSchema] = Field(default_factory=list)


class ComplianceReportReviewPolicySchema(BaseSchema):
    should: List[str]
    should_not: List[str]


class ComplianceReportReviewComparisonPointSchema(BaseSchema):
    label: str
    current_value: float = 0
    comparison_value: float = 0
    delta: float = 0
    percent_change: Optional[float] = None
    units: Optional[str] = None


class ComplianceReportReviewComparisonSeriesSchema(BaseSchema):
    title: str
    current_label: str
    comparison_label: str
    points: List[ComplianceReportReviewComparisonPointSchema] = Field(
        default_factory=list
    )


class ComplianceReportReviewComplianceUnitPointSchema(BaseSchema):
    fuel_type: str
    fuel_category: str = "Unknown fuel category"
    schedule: str
    compliance_units: float = 0


class ComplianceReportReviewChartDataSchema(BaseSchema):
    historical_variance: List[ComplianceReportReviewComparisonSeriesSchema] = Field(
        default_factory=list
    )
    renewable_liquid_fuel_volume: List[ComplianceReportReviewComparisonSeriesSchema] = (
        Field(default_factory=list)
    )
    supplemental_impact: List[ComplianceReportReviewComparisonSeriesSchema] = Field(
        default_factory=list
    )
    compliance_units_by_fuel: List[ComplianceReportReviewComplianceUnitPointSchema] = (
        Field(default_factory=list)
    )


class ComplianceReportReviewSummarySchema(BaseSchema):
    compliance_report_id: int
    generated_at: datetime
    summary: str
    sections: List[ComplianceReportReviewSectionSchema]
    top_follow_up_questions: List[str]
    chart_data: ComplianceReportReviewChartDataSchema
    ai_usage_policy: ComplianceReportReviewPolicySchema
    llm_context: dict[str, Any]


class ComplianceReportCreateSchema(BaseSchema):
    compliance_period: str
    organization_id: int
    nickname: Optional[str] = None


class ComplianceReportListSchema(BaseSchema):
    pagination: PaginationResponseSchema
    reports: List[ComplianceReportViewSchema]


class MissingReportOrganizationSchema(BaseSchema):
    organization_id: int
    organization_code: str
    name: Optional[str] = None
    org_type: Optional[OrganizationTypeSchema] = None
    org_types: List[OrganizationTypeSchema] = Field(default_factory=list)
    submitted_periods: List[CompliancePeriodBaseSchema] = Field(default_factory=list)


class MissingReportOrganizationsSchema(BaseSchema):
    periods: List[CompliancePeriodBaseSchema] = Field(default_factory=list)
    selected_period: Optional[CompliancePeriodBaseSchema] = None
    previous_period: Optional[CompliancePeriodBaseSchema] = None
    pagination: Optional[PaginationResponseSchema] = None
    organizations: List[MissingReportOrganizationSchema] = Field(
        default_factory=list
    )


class ComplianceReportSummaryRowSchema(BaseSchema):
    line: Optional[Union[int, str]] = None
    description: Optional[str] = ""
    field: Optional[str] = ""
    gasoline: Optional[float] = 0
    diesel: Optional[float] = 0
    jet_fuel: Optional[float] = 0
    value: Optional[float] = 0
    units: Optional[str] = ""
    bold: Optional[bool] = False
    total_value: Optional[float] = 0
    format: Optional[str] = FORMATS.NUMBER.value
    max_gasoline: Optional[float] = None
    max_diesel: Optional[float] = None
    max_jet_fuel: Optional[float] = None
    invoice_sent: Optional[bool] = None
    payment_received: Optional[bool] = None
    penalty_status_updated_by: Optional[str] = None
    penalty_status_updated_at: Optional[datetime] = None


class ComplianceReportSummarySchema(BaseSchema):
    renewable_fuel_target_summary: List[ComplianceReportSummaryRowSchema]
    low_carbon_fuel_target_summary: List[ComplianceReportSummaryRowSchema]
    non_compliance_penalty_summary: List[ComplianceReportSummaryRowSchema]
    can_sign: bool = False
    summary_id: Optional[int] = None
    compliance_report_id: Optional[int] = None
    version: Optional[int] = None
    is_locked: Optional[bool] = False
    quarter: Optional[int] = None
    early_issuance_summary: Optional[List[ComplianceReportSummaryRowSchema]] = None

    # Penalty override fields
    penalty_override_enabled: Optional[bool] = False
    renewable_penalty_override: Optional[float] = None
    low_carbon_penalty_override: Optional[float] = None
    penalty_override_date: Optional[datetime] = None
    penalty_override_user: Optional[int] = None

    # Lines 7 & 9 locking for 2025+ reports
    lines_7_and_9_locked: Optional[bool] = False
    # Lines 6 & 8 locking when summary/report is locked
    lines_6_and_8_locked: Optional[bool] = False


class ComplianceReportSummaryUpdateSchema(BaseSchema):
    compliance_report_id: int
    is_locked: Optional[bool] = False
    renewable_fuel_target_summary: List[ComplianceReportSummaryRowSchema]
    low_carbon_fuel_target_summary: List[ComplianceReportSummaryRowSchema]
    non_compliance_penalty_summary: List[ComplianceReportSummaryRowSchema]
    summary_id: int
    is_locked: bool

    # Penalty override fields
    penalty_override_enabled: Optional[bool] = False
    renewable_penalty_override: Optional[float] = None
    low_carbon_penalty_override: Optional[float] = None
    penalty_override_date: Optional[datetime] = None
    penalty_override_user: Optional[int] = None


class ComplianceReportPenaltyStatusUpdateSchema(BaseSchema):
    line: int
    invoice_sent: Optional[bool] = None
    payment_received: Optional[bool] = None


class ComplianceReportPenaltyStatusSchema(BaseSchema):
    line: int
    invoice_sent: bool
    payment_received: bool


class CommonPaginatedReportRequestSchema(BaseSchema):
    compliance_report_id: int = Field(..., alias="complianceReportId")
    filters: Optional[List[FilterModel]] = []
    page: Optional[int] = 1
    size: Optional[int] = 10
    sort_orders: Optional[List[SortOrder]] = []


class ComplianceReportUpdateSchema(BaseSchema):
    status: str
    supplemental_note: Optional[str] = None
    assessment_statement: Optional[str] = None
    is_non_assessment: Optional[bool] = None
    is_renewable_fuel_exempted: Optional[bool] = None
    is_low_carbon_fuel_exempted: Optional[bool] = None


class AssignAnalystSchema(BaseSchema):
    assigned_analyst_id: Optional[int] = None


class ExportColumn(NamedTuple):
    label: str
    key: str = None


# Summary section constants
RENEWABLE_REQUIREMENT_TITLE = "Renewable fuel target summary"
LOW_CARBON_SUMMARY_TITLE = "Low carbon fuel target summary"
PENALTY_SUMMARY_TITLE = "Non-compliance penalty payable summary"

# Table style constants
TABLE_STYLE = "TableStyleLight15"
SHOW_ROW_STRIPES = False
SHOW_COL_STRIPES = False

# Sheet names
SUMMARY_SHEET = "Summary"
FUEL_SUPPLY_SHEET = "Fuel supply"
NOTIONAL_TRANSFER_SHEET = "Notional transfer"
OTHER_USES_SHEET = "Other uses"
EXPORT_FUEL_SHEET = "Export fuel"
ALLOCATION_AGREEMENTS_SHEET = "Allocation agreements"
FSE_EXPORT_SHEET = "Final supply equipment"

# Column definitions for each sheet
FUEL_SUPPLY_COLUMNS = [
    ExportColumn("Compliance units"),
    ExportColumn("Fuel type"),
    ExportColumn("Fuel category"),
    ExportColumn("End use"),
    ExportColumn("Determining carbon intensity"),
    ExportColumn("Fuel code"),
    ExportColumn("Fuel produced in Canada"),
    ExportColumn("Supplied in Q1"),
    ExportColumn("Quantity supplied"),
    ExportColumn("Units"),
    ExportColumn("Target CI"),
    ExportColumn("RCI"),
    ExportColumn("UCI"),
    ExportColumn("Energy density"),
    ExportColumn("EER"),
    ExportColumn("Energy content"),
]

# Quarterly column definitions for early issuance reports
FUEL_SUPPLY_QUARTERLY_COLUMNS = [
    ExportColumn("Compliance units"),
    ExportColumn("Fuel type"),
    ExportColumn("Fuel category"),
    ExportColumn("End use"),
    ExportColumn("Determining carbon intensity"),
    ExportColumn("Fuel code"),
    ExportColumn("Fuel produced in Canada"),
    ExportColumn("Supplied in Q1"),
    ExportColumn("Q1 Quantity"),
    ExportColumn("Q2 Quantity"),
    ExportColumn("Q3 Quantity"),
    ExportColumn("Q4 Quantity"),
    ExportColumn("Total Quantity"),
    ExportColumn("Units"),
    ExportColumn("Target CI"),
    ExportColumn("RCI"),
    ExportColumn("UCI"),
    ExportColumn("Energy density"),
    ExportColumn("EER"),
    ExportColumn("Energy content"),
]

NOTIONAL_TRANSFER_COLUMNS = [
    ExportColumn("Legal name of trading partner"),
    ExportColumn("Address for service"),
    ExportColumn("Fuel category"),
    ExportColumn("Received OR Transferred"),
    ExportColumn("Quantity"),
]

NOTIONAL_TRANSFER_QUARTERLY_COLUMNS = [
    ExportColumn("Legal name of trading partner"),
    ExportColumn("Address for service"),
    ExportColumn("Fuel category"),
    ExportColumn("Received OR Transferred"),
    ExportColumn("Q1 Quantity"),
    ExportColumn("Q2 Quantity"),
    ExportColumn("Q3 Quantity"),
    ExportColumn("Q4 Quantity"),
    ExportColumn("Total Quantity"),
]

OTHER_USES_COLUMNS = [
    ExportColumn("Fuel type"),
    ExportColumn("Fuel category"),
    ExportColumn("Determining carbon intensity"),
    ExportColumn("Fuel code"),
    ExportColumn("Fuel produced in Canada"),
    ExportColumn("Supplied in Q1"),
    ExportColumn("Quantity supplied"),
    ExportColumn("Units"),
    ExportColumn("RCI"),
    ExportColumn("Expected use"),
    ExportColumn("If other, enter expected use"),
]

EXPORT_FUEL_COLUMNS = [
    ExportColumn("Compliance units"),
    ExportColumn("Fuel type"),
    ExportColumn("Fuel category"),
    ExportColumn("End use"),
    ExportColumn("Determining carbon intensity"),
    ExportColumn("Fuel code"),
    ExportColumn("Export date"),
    ExportColumn("Quantity supplied"),
    ExportColumn("Units"),
    ExportColumn("Target CI"),
    ExportColumn("RCI"),
    ExportColumn("UCI"),
    ExportColumn("Energy density"),
    ExportColumn("EER"),
    ExportColumn("Energy content"),
]

ALLOCATION_AGREEMENT_COLUMNS = [
    ExportColumn("Responsibility"),
    ExportColumn("Legal name of transaction partner"),
    ExportColumn("Address for service"),
    ExportColumn("Email"),
    ExportColumn("Phone"),
    ExportColumn("Fuel type"),
    ExportColumn("Fuel type other"),
    ExportColumn("Fuel category"),
    ExportColumn("Determining carbon intensity"),
    ExportColumn("Fuel code"),
    ExportColumn("RCI"),
    ExportColumn("Quantity"),
    ExportColumn("Units"),
]

ALLOCATION_AGREEMENT_QUARTERLY_COLUMNS = [
    ExportColumn("Responsibility"),
    ExportColumn("Legal name of transaction partner"),
    ExportColumn("Address for service"),
    ExportColumn("Email"),
    ExportColumn("Phone"),
    ExportColumn("Fuel type"),
    ExportColumn("Fuel type other"),
    ExportColumn("Fuel category"),
    ExportColumn("Determining carbon intensity"),
    ExportColumn("Fuel code"),
    ExportColumn("RCI"),
    ExportColumn("Q1 Quantity"),
    ExportColumn("Q2 Quantity"),
    ExportColumn("Q3 Quantity"),
    ExportColumn("Q4 Quantity"),
    ExportColumn("Total Quantity"),
    ExportColumn("Units"),
]

FSE_EXPORT_COLUMNS = [
    ExportColumn("Status"),
    ExportColumn("Organization"),
    ExportColumn("Allocating organization"),
    ExportColumn("Dates of supply from"),
    ExportColumn("Dates of supply to"),
    ExportColumn("kWh usage"),
    ExportColumn("Serial #"),
    ExportColumn("Manufacturer"),
    ExportColumn("Model"),
    ExportColumn("Level of equipment"),
    ExportColumn("Ports"),
    ExportColumn("Intended use"),
    ExportColumn("Intended users"),
    ExportColumn("Street address"),
    ExportColumn("City"),
    ExportColumn("Postal code"),
    ExportColumn("Latitude"),
    ExportColumn("Longitude"),
    ExportColumn("Notes"),
]
