"""Application area authorization shared by API route decorators."""

import re

from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import (
    CI_APPLICATION_ACCESS_ROLES,
    COMPLIANCE_REPORT_ACCESS_ROLES,
    FUEL_CODE_ACCESS_ROLES,
    IDIR_GENERAL_ACCESS_ROLES,
    INITIATIVE_AGREEMENT_ACCESS_ROLES,
    LEGACY_AWARD_READ_ACCESS_ROLES,
    LEGACY_AWARD_WRITE_ACCESS_ROLES,
    LCJFIP_ACCESS_ROLES,
    TRANSACTION_ACCESS_ROLES,
)


def _path_after_api_prefix(path: str) -> str:
    return path[4:] if path.startswith("/api/") else path


def allowed_application_roles(path: str) -> tuple[RoleEnum, ...] | None:
    """Return the feature's outer access roles, or None for shared endpoints.

    Endpoint decorators still enforce action-specific permissions. These area
    checks prevent a broad base role (Supplier or Government) from granting
    access to an entire application area on its own.
    """
    path = _path_after_api_prefix(path)

    if path == "/dashboard" or path.startswith("/dashboard/"):
        return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
    if path == "/credit-market/overview":
        return IDIR_GENERAL_ACCESS_ROLES
    if path in {"/report-openings", "/report-openings/"}:
        return (RoleEnum.SYSTEM_ADMIN,)
    if path in {"/organizations/names/all", "/organizations/names/all/"}:
        return IDIR_GENERAL_ACCESS_ROLES + (
            RoleEnum.IA_ANALYST,
            RoleEnum.IA_MANAGER,
        )
    if path in {
        "/organizations/statuses/",
        "/organizations/types/",
        "/organizations/credit-market-listings",
    }:
        return None
    if path == "/charging-sites/intended-users":
        return (RoleEnum.GOVERNMENT, RoleEnum.SUPPLIER)
    if path == "/organizations/registered/external":
        return TRANSACTION_ACCESS_ROLES + LCJFIP_ACCESS_ROLES
    if path == "/organizations/search":
        return COMPLIANCE_REPORT_ACCESS_ROLES
    if path in {"/organizations", "/organizations/"}:
        return IDIR_GENERAL_ACCESS_ROLES
    if path.startswith("/organizations/current") or path.startswith(
        "/organizations/balances/"
    ):
        return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
    if path.startswith("/organizations/"):
        # Organization scoped reports and transactions use distinct roles.
        if "/penalties/logs" in path:
            return (RoleEnum.GOVERNMENT,)
        if path.startswith("/organizations/") and "/comments" in path:
            return (RoleEnum.GOVERNMENT, RoleEnum.SUPPLIER)
        if path.startswith("/organizations/") and "/reports" in path:
            return COMPLIANCE_REPORT_ACCESS_ROLES
        if path.startswith("/organizations/") and "/transactions" in path:
            return TRANSACTION_ACCESS_ROLES
        if path.startswith("/organizations/") and "/transfers" in path:
            return (RoleEnum.TRANSFER,)
        if path.count("/") == 2:
            return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
        if "/credit-market" in path:
            return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
        return IDIR_GENERAL_ACCESS_ROLES
    if path == "/organization/transactions" or path.startswith(
        "/organization/transactions/"
    ):
        return TRANSACTION_ACCESS_ROLES
    if (
        path.startswith("/organization/")
        and path.endswith("/supplemental")
        and path.count("/") == 4
    ):
        organization_segments = path.split("/")
        if organization_segments[2].isdigit() and organization_segments[3].isdigit():
            return COMPLIANCE_REPORT_ACCESS_ROLES
    if path.startswith("/organization/") and "/reports" in path:
        return COMPLIANCE_REPORT_ACCESS_ROLES
    if path.startswith("/organization/") and "/transfers" in path:
        return (RoleEnum.TRANSFER,)
    if path == "/organization" or path.startswith("/organization/"):
        return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
    if path == "/transactions" or path.startswith("/transactions/"):
        return TRANSACTION_ACCESS_ROLES
    if path == "/transfers" or path.startswith("/transfers/"):
        return TRANSACTION_ACCESS_ROLES
    if path == "/reports/statuses":
        return COMPLIANCE_REPORT_ACCESS_ROLES + (RoleEnum.SIGNING_AUTHORITY,)
    if path == "/reports" or path.startswith("/reports/"):
        return COMPLIANCE_REPORT_ACCESS_ROLES
    if path in {
        "/allocation-agreement",
        "/fuel-exports",
        "/notional-transfers",
        "/fuel-supply",
        "/other-uses",
        "/final-supply-equipments",
        "/charging-sites",
        "/charging-equipment",
        "/report-openings",
    } or any(
        path.startswith(prefix + "/")
        for prefix in (
            "/allocation-agreement",
            "/fuel-exports",
            "/notional-transfers",
            "/fuel-supply",
            "/other-uses",
            "/final-supply-equipments",
            "/charging-sites",
            "/charging-equipment",
            "/report-openings",
        )
    ):
        return COMPLIANCE_REPORT_ACCESS_ROLES
    if path == "/fuel-codes" or path.startswith("/fuel-codes/"):
        return FUEL_CODE_ACCESS_ROLES
    if path == "/ci-applications" or path.startswith("/ci-applications/"):
        return CI_APPLICATION_ACCESS_ROLES
    if path in {"/initiative-agreements", "/initiative-agreements/"}:
        return LEGACY_AWARD_WRITE_ACCESS_ROLES
    legacy_award_id = path.removeprefix("/initiative-agreements/")
    if re.fullmatch(r"[+-]?\d+", legacy_award_id):
        return LEGACY_AWARD_READ_ACCESS_ROLES
    if path == "/initiative-agreements" or path.startswith("/initiative-agreements/"):
        return INITIATIVE_AGREEMENT_ACCESS_ROLES
    if path == "/lcjfip" or path.startswith("/lcjfip/"):
        return LCJFIP_ACCESS_ROLES
    if path == "/credit-ledger" or path.startswith("/credit-ledger/"):
        return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
    if path.startswith("/admin-adjustments/"):
        admin_adjustment_id = path.removeprefix("/admin-adjustments/").strip("/")
        if admin_adjustment_id and "/" not in admin_adjustment_id:
            return TRANSACTION_ACCESS_ROLES
    if path == "/admin-adjustments" or path.startswith("/admin-adjustments/"):
        return IDIR_GENERAL_ACCESS_ROLES
    return None


def has_application_access(
    path: str,
    user_roles: list[RoleEnum],
    endpoint_roles: list[RoleEnum | str] | None = None,
) -> bool:
    allowed_roles = allowed_application_roles(path)
    if allowed_roles is None or any(role in user_roles for role in allowed_roles):
        return True

    # Signing Authority is admitted only when a compliance endpoint explicitly
    # includes it in its own action-level role list. This preserves those
    # report workflows without granting the role to the entire reporting area.
    path = _path_after_api_prefix(path).rstrip("/")
    is_report_endpoint = (
        path.startswith("/reports/")
        or re.fullmatch(r"/organizations/\d+/reports(?:/.*)?", path) is not None
        or re.fullmatch(r"/organization/\d+/reports(?:/.*)?", path) is not None
        or re.fullmatch(r"/organization/\d+/\d+/supplemental", path) is not None
        or path == "/final-supply-equipments/reporting/list"
    )
    return (
        allowed_roles == COMPLIANCE_REPORT_ACCESS_ROLES
        and is_report_endpoint
        and endpoint_roles is not None
        and "*" not in endpoint_roles
        and RoleEnum.SIGNING_AUTHORITY in endpoint_roles
        and RoleEnum.SIGNING_AUTHORITY in user_roles
    )
