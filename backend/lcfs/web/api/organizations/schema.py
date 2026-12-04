from enum import Enum
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from decimal import Decimal
import re

from lcfs.db.models.user.role_domains import ORG_CONTROLLABLE_ROLES
from lcfs.web.api.base import BaseSchema
from pydantic import field_validator
from lcfs.web.api.base import PaginationResponseSchema


# --------------------------------------
# Base Configuration
# --------------------------------------
class BaseConfig:
    from_attributes = True


# --------------------------------------
# Organization Type
# --------------------------------------


class OrganizationTypeBase(BaseSchema):
    organization_type_id: int
    org_type: str
    description: Optional[str] = None
    is_bceid_user: bool


class OrganizationTypeSchema(OrganizationTypeBase):
    pass


ORG_CONTROLLABLE_ROLE_VALUES = {role.value for role in ORG_CONTROLLABLE_ROLES}


class OrganizationTypesAndRolesMixin(BaseSchema):
    """Shared multi-type + available-roles fields for org create/update (#4565).

    Create schemas default ``available_roles`` to an empty list. Update schemas
    override it to ``None`` so a PUT that omits the field leaves the
    organization's role availability untouched instead of withdrawing every
    role (which would also strip them from the organization's users).
    """

    organization_type_ids: List[int]
    available_roles: List[str] = []

    @field_validator("organization_type_ids")
    @classmethod
    def _at_least_one_type(cls, value):
        if not value:
            raise ValueError("At least one organization type is required.")
        return list(dict.fromkeys(value))

    @field_validator("available_roles")
    @classmethod
    def _controllable_roles_only(cls, value):
        if value is None:
            return None
        if not value:
            return []
        canonical = {v.lower(): v for v in ORG_CONTROLLABLE_ROLE_VALUES}
        normalized: List[str] = []
        invalid: List[str] = []
        for role in value:
            match = canonical.get(str(role).lower())
            if match is None:
                invalid.append(str(role))
            elif match not in normalized:
                normalized.append(match)
        if invalid:
            raise ValueError(
                "Roles not controllable per organization: " + ", ".join(sorted(invalid))
            )
        return normalized


class OrganizationPhoneInputMixin(BaseSchema):
    phone: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def _validate_phone(cls, value):
        if value is None:
            return value
        value = value.strip()
        if not value:
            return None
        if len(value) > 50 or not re.fullmatch(
            r"[0-9()+.\-\s]+(?:\s*(?:x|ext\.?|#)\s*[0-9]+)?",
            value,
            re.IGNORECASE,
        ):
            raise ValueError("Invalid phone number format.")
        return value


# --------------------------------------
# Organization Status
# --------------------------------------


class OrganizationStatusEnum(str, Enum):
    UNREGISTERED = "Unregistered"
    REGISTERED = "Registered"
    SUSPENDED = "Suspended"
    CANCELED = "Canceled"


class OrganizationStatusBase(BaseSchema):
    organization_status_id: int
    status: OrganizationStatusEnum
    description: Optional[str] = None


class OrganizationStatusSchema(OrganizationStatusBase):
    pass


# --------------------------------------
# Address Base Model
# Unified Address Model for 'Organization Address' and 'Organization Attorney Address'
# --------------------------------------


class AddressBase(BaseSchema):
    name: str
    street_address: str
    address_other: Optional[str] = None
    city: str
    province_state: str
    country: str
    postalCode_zipCode: Optional[str] = None


class NullableAddressBase(BaseSchema):
    name: Optional[str] = None
    street_address: Optional[str] = None
    address_other: Optional[str] = None
    city: Optional[str] = None
    province_state: Optional[str] = None
    country: Optional[str] = None
    postalCode_zipCode: Optional[str] = None


class OptionalAddressBase(NullableAddressBase):
    @field_validator("postalCode_zipCode")
    @classmethod
    def _validate_optional_postal_code(cls, value):
        if value is None:
            return value
        value = value.strip()
        if not value:
            return None
        if len(value) > 30 or not re.match(r"^[A-Za-z0-9][A-Za-z0-9\s\-]*$", value):
            raise ValueError("Please enter a valid postal / ZIP code.")
        return value


# --------------------------------------
# Organization Address
# --------------------------------------


class OrganizationAddressBase(AddressBase):
    pass


class OrganizationAddressSchema(NullableAddressBase):
    organization_id: Optional[int] = None


class OrganizationAddressCreateSchema(OrganizationAddressBase):
    pass


# Optional address schema for non-BCeID organization types
class OptionalOrganizationAddressCreateSchema(OptionalAddressBase):
    @field_validator("postalCode_zipCode")
    @classmethod
    def _validate_service_postal_code(cls, value):
        if value and not re.fullmatch(
            r"(?:\d{5}-\d{4}|\d{5}|[A-Z]\d[A-Z]\s?\d[A-Z]\d)",
            value,
            re.IGNORECASE,
        ):
            raise ValueError("Please enter a valid postal / ZIP code.")
        return value


# --------------------------------------
# Organization Attorney Address
# --------------------------------------


class OrganizationAttorneyAddressBase(AddressBase):
    pass


class OrganizationAttorneyAddressSchema(NullableAddressBase):
    organization_id: Optional[int] = None


class OrganizationAttorneyAddressCreateSchema(OrganizationAddressBase):
    pass


# Optional attorney address schema for non-BCeID organization types
class OptionalOrganizationAttorneyAddressCreateSchema(OptionalAddressBase):
    pass


# --------------------------------------
# Organization
# --------------------------------------


class OrganizationBase(BaseSchema):
    organization_id: Optional[int] = None
    name: str
    operating_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    contact_name: Optional[str] = None
    has_early_issuance: bool
    edrms_record: Optional[str] = None
    total_balance: Optional[int] = None
    reserved_balance: Optional[int] = None
    organization_status_id: int
    organization_type_id: Optional[int] = None
    credit_market_contact_name: Optional[str] = None
    credit_market_contact_email: Optional[str] = None
    credit_market_contact_phone: Optional[str] = None
    credit_market_is_seller: Optional[bool] = False
    credit_market_is_buyer: Optional[bool] = False
    credits_to_sell: Optional[int] = 0
    display_in_credit_market: Optional[bool] = False


class OrganizationSchema(OrganizationBase):
    organization_address_id: Optional[int] = None
    organization_attorney_address_id: Optional[int] = None
    org_type: Optional[OrganizationTypeSchema] = None
    org_types: Optional[List[OrganizationTypeSchema]] = None
    org_status: Optional[OrganizationStatusSchema] = None


class OrganizationListSchema(BaseSchema):
    pagination: PaginationResponseSchema
    organizations: List[OrganizationSchema]


class OrganizationCreateSchema(
    OrganizationPhoneInputMixin, OrganizationTypesAndRolesMixin
):
    name: str
    operating_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    contact_name: Optional[str] = None
    edrms_record: Optional[str] = None
    # Deprecated and ignored: early issuance is changed only through
    # PUT /organizations/{id}/early-issuance (Compliance Manager / Director).
    has_early_issuance: Optional[bool] = None
    organization_status_id: int
    records_address: Optional[str] = None
    credit_market_contact_name: Optional[str] = None
    credit_market_contact_email: Optional[str] = None
    credit_market_contact_phone: Optional[str] = None
    credit_market_is_seller: Optional[bool] = False
    credit_market_is_buyer: Optional[bool] = False
    credits_to_sell: Optional[int] = 0
    display_in_credit_market: Optional[bool] = False
    address: Optional[OptionalOrganizationAddressCreateSchema] = None
    attorney_address: Optional[OptionalOrganizationAttorneyAddressCreateSchema] = None


# Schema for non-BCeID organization types
class NonBCeIDOrganizationCreateSchema(
    OrganizationPhoneInputMixin, OrganizationTypesAndRolesMixin
):
    name: str
    operating_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    contact_name: Optional[str] = None
    edrms_record: Optional[str] = None
    # Deprecated and ignored: early issuance is changed only through
    # PUT /organizations/{id}/early-issuance (Compliance Manager / Director).
    has_early_issuance: Optional[bool] = None
    organization_status_id: int
    records_address: Optional[str] = None
    credit_market_contact_name: Optional[str] = None
    credit_market_contact_email: Optional[str] = None
    credit_market_contact_phone: Optional[str] = None
    credit_market_is_seller: Optional[bool] = False
    credit_market_is_buyer: Optional[bool] = False
    credits_to_sell: Optional[int] = 0
    display_in_credit_market: Optional[bool] = False
    address: Optional[OptionalOrganizationAddressCreateSchema] = (
        None  # Address is optional for non-BCeID types
    )
    attorney_address: Optional[OptionalOrganizationAttorneyAddressCreateSchema] = (
        None  # Attorney address is optional for non-BCeID types
    )


class OrganizationUpdateSchema(OrganizationTypesAndRolesMixin):
    available_roles: Optional[List[str]] = None
    name: Optional[str] = None
    operating_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    contact_name: Optional[str] = None
    edrms_record: Optional[str] = None
    # Deprecated and ignored: early issuance is changed only through
    # PUT /organizations/{id}/early-issuance (Compliance Manager / Director).
    has_early_issuance: Optional[bool] = None
    organization_status_id: Optional[int] = None
    records_address: Optional[str] = None
    credit_market_contact_name: Optional[str] = None
    credit_market_contact_email: Optional[str] = None
    credit_market_contact_phone: Optional[str] = None
    credit_market_is_seller: Optional[bool] = False
    credit_market_is_buyer: Optional[bool] = False
    credits_to_sell: Optional[int] = 0
    display_in_credit_market: Optional[bool] = False
    address: Optional[NullableAddressBase] = None
    attorney_address: Optional[NullableAddressBase] = None


# Update schema for non-BCeID organization types with relaxed validation
class NonBCeIDOrganizationUpdateSchema(OrganizationTypesAndRolesMixin):
    available_roles: Optional[List[str]] = None
    name: Optional[str] = None
    operating_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    contact_name: Optional[str] = None
    edrms_record: Optional[str] = None
    # Deprecated and ignored: early issuance is changed only through
    # PUT /organizations/{id}/early-issuance (Compliance Manager / Director).
    has_early_issuance: Optional[bool] = None
    organization_status_id: Optional[int] = None
    records_address: Optional[str] = None
    credit_market_contact_name: Optional[str] = None
    credit_market_contact_email: Optional[str] = None
    credit_market_contact_phone: Optional[str] = None
    credit_market_is_seller: Optional[bool] = False
    credit_market_is_buyer: Optional[bool] = False
    credits_to_sell: Optional[int] = 0
    display_in_credit_market: Optional[bool] = False
    address: Optional[NullableAddressBase] = (
        None  # Address is optional for non-BCeID types
    )
    attorney_address: Optional[NullableAddressBase] = (
        None  # Attorney address is optional for non-BCeID types
    )


class OrganizationEarlyIssuanceUpdateSchema(BaseSchema):
    has_early_issuance: bool


class OrganizationRepresentativeAgreementUpdateSchema(BaseSchema):
    has_representative_agreement: bool
    representative_organization_name: Optional[str] = None


class OrganizationResponseSchema(BaseSchema):
    organization_id: int
    name: str
    operating_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    contact_name: Optional[str] = None
    edrms_record: Optional[str] = None
    has_early_issuance: bool
    has_representative_agreement: bool = False
    representative_organization_name: Optional[str] = None
    total_balance: Optional[int] = None
    reserved_balance: Optional[int] = None
    credit_market_contact_name: Optional[str] = None
    credit_market_contact_email: Optional[str] = None
    credit_market_contact_phone: Optional[str] = None
    credit_market_is_seller: Optional[bool] = False
    credit_market_is_buyer: Optional[bool] = False
    credits_to_sell: Optional[int] = 0
    display_in_credit_market: Optional[bool] = False
    organization_type_id: Optional[int] = None
    org_status: Optional[OrganizationStatusSchema] = None
    org_type: Optional[OrganizationTypeSchema] = None
    org_types: Optional[List[OrganizationTypeSchema]] = None
    available_roles: List[str] = []
    records_address: Optional[str] = None
    org_address: Optional[OrganizationAddressSchema] = None
    org_attorney_address: Optional[OrganizationAttorneyAddressSchema] = None

    @field_validator("has_representative_agreement", mode="before")
    @classmethod
    def _default_representative_agreement(cls, value):
        """Unflushed ORM rows carry None until the server default applies."""
        return bool(value)

    @field_validator("available_roles", mode="before")
    @classmethod
    def _flatten_available_roles(cls, value):
        """Accept Role ORM objects (org.available_roles) or plain strings."""
        if not value:
            return []
        flattened = []
        for item in value:
            name = getattr(item, "name", None)
            if name is not None:
                flattened.append(getattr(name, "value", str(name)))
            elif isinstance(item, str):
                flattened.append(item)
        return flattened


class OrganizationSummaryResponseSchema(BaseSchema):
    organization_id: int
    name: Optional[str] = None
    operating_name: Optional[str] = None
    total_balance: Optional[int] = None
    reserved_balance: Optional[int] = None
    org_status: Optional[OrganizationStatusSchema] = None
    org_type: Optional[str] = None
    org_types: Optional[List[str]] = None

    @field_validator("org_type", mode="before")
    @classmethod
    def _normalize_org_type(cls, value):
        if value is None:
            return value
        if isinstance(value, str):
            return value
        extracted = getattr(value, "org_type", None)
        if isinstance(extracted, str):
            return extracted
        return None

    @field_validator("org_types", mode="before")
    @classmethod
    def _normalize_org_types(cls, value):
        """Accept OrganizationType ORM objects or plain type-key strings."""
        if not value:
            return None
        normalized = []
        for item in value:
            if isinstance(item, str):
                normalized.append(item)
            else:
                extracted = getattr(item, "org_type", None)
                if isinstance(extracted, str):
                    normalized.append(extracted)
        return normalized or None


class OrganizationCreateResponseSchema(BaseSchema):
    organization_id: int


class OrganizationBalanceResponseSchema(BaseSchema):
    name: str
    registered: bool
    organization_id: int
    total_balance: int
    reserved_balance: int


class OrganizationDetailsSchema(BaseSchema):
    name: str
    address: Optional[str]
    email: Optional[str]
    phone: Optional[str]


class OrganizationCreditMarketUpdateSchema(BaseSchema):
    credit_market_contact_name: Optional[str] = None
    credit_market_contact_email: Optional[str] = None
    credit_market_contact_phone: Optional[str] = None
    credit_market_is_seller: Optional[bool] = False
    credit_market_is_buyer: Optional[bool] = False
    credits_to_sell: Optional[int] = 0
    display_in_credit_market: Optional[bool] = False


class OrganizationCreditMarketListingSchema(BaseSchema):
    """Schema for credit market listings - public data only"""

    organization_id: int
    organization_name: str
    credits_to_sell: Optional[int] = 0
    display_in_credit_market: bool
    credit_market_is_seller: bool
    credit_market_is_buyer: bool
    credit_market_contact_name: Optional[str] = None
    credit_market_contact_email: Optional[str] = None
    credit_market_contact_phone: Optional[str] = None


class CreditMarketAuditChangeSchema(BaseSchema):
    """A single field change recorded in a credit market audit entry."""

    field: str
    old_value: Optional[Union[str, int, bool]] = None
    new_value: Optional[Union[str, int, bool]] = None


class CreditMarketAuditLogItemSchema(BaseSchema):
    credit_market_audit_log_id: int
    organization_name: str
    credits_to_sell: int
    role_in_market: Optional[str] = None
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    display_in_credit_market: bool = False
    action: Optional[str] = None
    changes: List[CreditMarketAuditChangeSchema] = []
    changed_by: Optional[str] = None
    uploaded_date: Optional[datetime] = None


class CreditMarketAuditLogListResponseSchema(BaseSchema):
    pagination: PaginationResponseSchema
    credit_market_audit_logs: List[CreditMarketAuditLogItemSchema]


# --------------------------------------
# Penalty Analytics
# --------------------------------------


class PenaltyYearlySummarySchema(BaseSchema):
    compliance_period_id: int
    compliance_year: Optional[Union[int, str]] = None
    report_status: Optional[str] = None
    assessed_date: Optional[datetime] = None
    auto_renewable: float
    auto_low_carbon: float
    total_automatic: float
    renewable_invoice_sent: Optional[bool] = None
    renewable_payment_received: Optional[bool] = None
    low_carbon_invoice_sent: Optional[bool] = None
    low_carbon_payment_received: Optional[bool] = None


class PenaltyTotalsSchema(BaseSchema):
    auto_renewable: float
    auto_low_carbon: float
    discretionary: float
    total_automatic: float
    total: float


class PenaltyLogEntrySchema(BaseSchema):
    penalty_log_id: int
    compliance_period_id: int
    compliance_year: Optional[Union[int, str]] = None
    contravention_type: str
    offence_history: bool
    deliberate: bool
    efforts_to_correct: bool
    economic_benefit_derived: bool
    efforts_to_prevent_recurrence: bool
    notes: Optional[str] = None
    penalty_amount: float


class PenaltyAnalyticsResponseSchema(BaseSchema):
    yearly_penalties: List[PenaltyYearlySummarySchema]
    totals: PenaltyTotalsSchema
    penalty_logs: List[PenaltyLogEntrySchema]


class AllocationAgreementYearMetricsSchema(BaseSchema):
    compliance_year: Optional[Union[int, str]] = None
    allocated_organization_count: int
    allocated_organizations: List[str]
    added_organizations: List[str]
    removed_organizations: List[str]
    total_fse: float
    prior_year_fse: Optional[float] = None
    fse_change: Optional[float] = None
    fse_pct_change: Optional[float] = None


class AllocationAgreementAnalyticsResponseSchema(BaseSchema):
    allocator_organization_id: int
    allocator_organization_name: str
    years: List[AllocationAgreementYearMetricsSchema]


class PenaltyLogListResponseSchema(BaseSchema):
    pagination: PaginationResponseSchema
    penalty_logs: List[PenaltyLogEntrySchema]


class ContraventionTypeEnum(str, Enum):
    SINGLE = "Single contravention"
    CONTINUOUS = "Continuous contravention"


class PenaltyLogBaseSchema(BaseSchema):
    compliance_period_id: int
    contravention_type: ContraventionTypeEnum
    offence_history: bool = False
    deliberate: bool = False
    efforts_to_correct: bool = False
    economic_benefit_derived: bool = False
    efforts_to_prevent_recurrence: bool = False
    notes: Optional[str] = None
    penalty_amount: Decimal


class PenaltyLogCreateSchema(PenaltyLogBaseSchema):
    pass


class PenaltyLogUpdateSchema(PenaltyLogBaseSchema):
    pass


# --------------------------------------
# Link Key Operations
# --------------------------------------


class OrganizationLinkKeyBaseSchema(BaseSchema):
    """Base schema for organization link keys"""

    link_key_id: Optional[int] = None
    organization_id: int
    form_id: int
    link_key: str


class OrganizationLinkKeyCreateSchema(BaseSchema):
    """Schema for creating organization link keys"""

    form_id: int


class OrganizationLinkKeyResponseSchema(OrganizationLinkKeyBaseSchema):
    """Schema for organization link key responses"""

    link_key_id: int
    form_name: str
    form_slug: str
    create_date: datetime
    update_date: datetime


class OrganizationLinkKeysListSchema(BaseSchema):
    """Schema for listing organization link keys"""

    organization_id: int
    organization_name: str
    link_keys: List[OrganizationLinkKeyResponseSchema]


class LinkKeyOperationResponseSchema(BaseSchema):
    """Schema for link key operation responses (generate/regenerate)"""

    link_key: str
    form_id: int
    form_name: str
    form_slug: str


class LinkKeyValidationSchema(BaseSchema):
    """Schema for validating link key access"""

    organization_id: int
    form_id: int
    form_name: str
    form_slug: str
    organization_name: str
    is_valid: bool


class AvailableFormsSchema(BaseSchema):
    """Schema for available forms"""

    forms: Dict[int, Dict[str, Any]]
