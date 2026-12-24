from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import ConfigDict, StrictBool

from lcfs.web.api.base import BaseSchema


class ManagedFeatureFlag(str, Enum):
    """
    Frontend feature flags a System Admin may override. Keep in step with
    FEATURE_FLAGS in frontend/src/constants/config.ts.

    Some flags are left out on purpose and stay deploy-managed. The backend
    would reject what two of them show: macroEnabledUploads is enforced
    through LCFS_FEATURE_MACRO_UPLOADS, and roleSwitcher saves a user's own
    roles, which the backend refuses. Nothing in the frontend reads
    allocationAgreementImportExport, reporting2025Enabled or
    internalCommentSearch, so switching them would change nothing.
    """

    SUPPLEMENTAL_REPORTING = "supplementalReporting"
    FSE_IMPORT_EXPORT = "fseImportExport"
    GOVERNMENT_ADJUSTMENT = "governmentAdjustment"
    OBFUSCATED_LINKS = "obfuscatedLinks"
    MANAGE_CHARGING_SITES = "manageChargingSites"
    MANAGE_FSE = "manageFse"
    LEGACY_SUPPLEMENTAL_LOCK = "legacySupplementalLock"
    CI_APPLICATIONS = "ciApplications"
    DETERMINISTIC_REPORT_SUMMARY = "deterministicReportSummary"
    CREDIT_MARKET_LOGIN_PAGE = "creditMarketLoginPage"
    PUBLIC_MARKET_DATA = "publicMarketData"
    INITIATIVE_AGREEMENTS = "initiativeAgreements"
    LCJFIP = "lcjfip"


class FeatureFlagChange(str, Enum):
    """What one change in a flag's history did."""

    TURNED_ON = "turned_on"
    TURNED_OFF = "turned_off"
    RESET_TO_DEFAULT = "reset_to_default"


class FeatureFlagHistoryEntrySchema(BaseSchema):
    """One change to a feature flag."""

    change: FeatureFlagChange
    changed_by: Optional[str] = None
    changed_at: datetime


class FeatureFlagOverrideSchema(BaseSchema):
    """
    A System Admin override of one feature flag, as served publicly: the
    value only, never who set it.
    """

    model_config = ConfigDict(from_attributes=True)

    name: str
    enabled: bool


class FeatureFlagOverrideDetailSchema(FeatureFlagOverrideSchema):
    """An override with who last changed it and when, for System Admins."""

    changed_by: Optional[str] = None
    changed_at: Optional[datetime] = None


class FeatureFlagUpdateSchema(BaseSchema):
    """Body for turning a feature flag on or off."""

    enabled: StrictBool
