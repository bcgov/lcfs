"""Application area authorization shared by API route decorators."""

import re

from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import (
    CI_APPLICATION_ACCESS_ROLES,
    COMPLIANCE_REPORT_ACCESS_ROLES,
    CREDIT_MARKET_ACCESS_ROLES,
    FUEL_CODE_ACCESS_ROLES,
    IDIR_GENERAL_ACCESS_ROLES,
    INITIATIVE_AGREEMENT_ACCESS_ROLES,
    INITIATIVE_AGREEMENT_COMMENT_READ_ACCESS_ROLES,
    LCJFIP_ACCESS_ROLES,
    LEGACY_AWARD_READ_ACCESS_ROLES,
    LEGACY_AWARD_WRITE_ACCESS_ROLES,
    ORGANIZATION_TRANSACTION_READ_ACCESS_ROLES,
    TRANSACTION_ACCESS_ROLES,
    TRANSFER_READ_ACCESS_ROLES,
)

INTERNAL_COMMENT_PORTAL_ROLES = (
    RoleEnum.SUPPLIER,
    RoleEnum.TRANSFER,
    RoleEnum.COMPLIANCE_REPORTING,
    RoleEnum.IA_PROPONENT,
    RoleEnum.IA_SIGNER,
    RoleEnum.CI_APPLICANT,
    RoleEnum.LCJFIP_APPLICANT,
    RoleEnum.LCJFIP_ADMINISTRATOR,
)
INTERNAL_COMMENT_IA_ROLES = (RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER)
REGISTERED_EXTERNAL_ORGANIZATION_ACCESS_ROLES = (
    RoleEnum.TRANSFER,
    RoleEnum.LCJFIP_APPLICANT,
    RoleEnum.LCJFIP_ADMINISTRATOR,
)
INTERNAL_COMMENT_ACCESS_ROLES = (
    IDIR_GENERAL_ACCESS_ROLES
    + INTERNAL_COMMENT_PORTAL_ROLES
    + INTERNAL_COMMENT_IA_ROLES
)
GLOBAL_SEARCH_ACCESS_ROLES = (
    IDIR_GENERAL_ACCESS_ROLES
    + INTERNAL_COMMENT_PORTAL_ROLES
    + INTERNAL_COMMENT_IA_ROLES
    + (RoleEnum.SIGNING_AUTHORITY,)
)
USER_DIRECTORY_ACCESS_ROLES = (RoleEnum.ADMINISTRATOR, RoleEnum.SYSTEM_ADMIN)
REPORT_SCHEDULE_PREFIXES = (
    "/allocation-agreement",
    "/fuel-exports",
    "/notional-transfers",
    "/fuel-supply",
    "/other-uses",
    "/final-supply-equipments",
)


def _path_after_api_prefix(path: str) -> str:
    return path[4:] if path.startswith("/api/") else path


def _is_path_within(path: str, *prefixes: str) -> bool:
    return any(path == prefix or path.startswith(prefix + "/") for prefix in prefixes)


def allowed_application_roles(path: str) -> tuple[RoleEnum, ...] | None:
    """Return the feature's outer access roles, or None for shared endpoints.

    Endpoint decorators still enforce action-specific permissions. These area
    checks prevent a broad base role (Supplier or Government) from granting
    access to an entire application area on its own.
    """
    path = _path_after_api_prefix(path)

    if _is_path_within(path, "/dashboard"):
        return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
    if path in {"/transactions/statuses", "/transactions/statuses/"}:
        return None
    if path == "/credit-market/overview":
        return IDIR_GENERAL_ACCESS_ROLES
    if path in {"/report-openings", "/report-openings/"}:
        return (RoleEnum.SYSTEM_ADMIN,)
    if path == "/users/list" or re.fullmatch(
        r"/users/\d+/(?:roles|assigned-work)", path
    ):
        return USER_DIRECTORY_ACCESS_ROLES
    if path == "/users/export" or re.fullmatch(r"/users/\d+", path):
        return IDIR_GENERAL_ACCESS_ROLES
    if _is_path_within(path, "/organizations/names"):
        return IDIR_GENERAL_ACCESS_ROLES + INTERNAL_COMMENT_IA_ROLES
    if path.startswith("/organizations/validate-link-key/"):
        return None
    if path in {
        "/organizations/statuses/",
        "/organizations/types/",
    }:
        return None
    if path in {
        "/organizations/credit-market-listings",
        "/organizations/current/credit-market",
    }:
        return CREDIT_MARKET_ACCESS_ROLES
    if path == "/charging-sites/intended-users":
        return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
    if _is_path_within(path, "/charging-sites", "/charging-equipment"):
        return COMPLIANCE_REPORT_ACCESS_ROLES
    if path == "/search" or path == "/search/":
        return GLOBAL_SEARCH_ACCESS_ROLES
    if _is_path_within(path, "/organization_snapshot"):
        if re.fullmatch(r"/organization_snapshot/\d+", path):
            return COMPLIANCE_REPORT_ACCESS_ROLES + (
                RoleEnum.SUPPLIER,
                RoleEnum.SIGNING_AUTHORITY,
            )
        return COMPLIANCE_REPORT_ACCESS_ROLES
    if path in {"/internal_comments", "/internal_comments/"}:
        return INTERNAL_COMMENT_ACCESS_ROLES
    if path == "/internal_comments/categories":
        return INTERNAL_COMMENT_ACCESS_ROLES
    if path == "/internal_comments/mentionable-users":
        return IDIR_GENERAL_ACCESS_ROLES + INTERNAL_COMMENT_IA_ROLES
    if path.startswith("/internal_comments/"):
        segments = path.strip("/").split("/")
        if len(segments) == 3 and segments[2].isdigit():
            entity_type = segments[1].lower()
            if entity_type == "compliancereport":
                return COMPLIANCE_REPORT_ACCESS_ROLES + (RoleEnum.SIGNING_AUTHORITY,)
            if entity_type == "ciapplication":
                return CI_APPLICATION_ACCESS_ROLES
            if entity_type == "initiativeagreement":
                return (
                    INITIATIVE_AGREEMENT_ACCESS_ROLES + LEGACY_AWARD_READ_ACCESS_ROLES
                )
            if entity_type == "designatedaction":
                return INITIATIVE_AGREEMENT_COMMENT_READ_ACCESS_ROLES
            if entity_type == "lcjfipapplication":
                return LCJFIP_ACCESS_ROLES
            if entity_type in {"transfer", "administrativeadjustment"}:
                return TRANSACTION_ACCESS_ROLES
            return IDIR_GENERAL_ACCESS_ROLES
        if len(segments) == 2 and segments[1].isdigit():
            return INTERNAL_COMMENT_ACCESS_ROLES
        return IDIR_GENERAL_ACCESS_ROLES
    if path.startswith("/documents/internal_comment/"):
        return INTERNAL_COMMENT_ACCESS_ROLES + (RoleEnum.SIGNING_AUTHORITY,)
    if path.startswith("/documents/"):
        document_segments = path.strip("/").split("/")
        if len(document_segments) >= 2:
            parent_type = document_segments[1].lower()
            if parent_type in {"compliance_report", "compliance-report"}:
                return COMPLIANCE_REPORT_ACCESS_ROLES + (RoleEnum.SIGNING_AUTHORITY,)
            if parent_type == "initiativeagreement":
                return (
                    INITIATIVE_AGREEMENT_ACCESS_ROLES + LEGACY_AWARD_READ_ACCESS_ROLES
                )
            if parent_type == "designatedaction":
                return INITIATIVE_AGREEMENT_ACCESS_ROLES
            if parent_type in {"adminadjustment", "administrativeadjustment"}:
                return TRANSACTION_ACCESS_ROLES
            if parent_type in {"charging_site", "charging-site"}:
                return COMPLIANCE_REPORT_ACCESS_ROLES
            if parent_type in {"ci_application", "fuel_production_facility"}:
                return CI_APPLICATION_ACCESS_ROLES
        return IDIR_GENERAL_ACCESS_ROLES
    if path == "/organizations/registered/external":
        return REGISTERED_EXTERNAL_ORGANIZATION_ACCESS_ROLES
    if path == "/organizations/search":
        return COMPLIANCE_REPORT_ACCESS_ROLES + (RoleEnum.SIGNING_AUTHORITY,)
    if path in {"/organizations", "/organizations/"}:
        return IDIR_GENERAL_ACCESS_ROLES
    if path.startswith("/organizations/current") or path.startswith(
        "/organizations/balances/"
    ):
        return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
    if path.startswith("/organizations/"):
        # Organization scoped reports and transactions use distinct roles.
        if "/penalties/logs" in path:
            return IDIR_GENERAL_ACCESS_ROLES
        if "/comments" in path:
            return (
                IDIR_GENERAL_ACCESS_ROLES
                + INTERNAL_COMMENT_IA_ROLES
                + (RoleEnum.SUPPLIER,)
            )
        if "/reports" in path:
            return COMPLIANCE_REPORT_ACCESS_ROLES
        if "/transactions" in path:
            return TRANSACTION_ACCESS_ROLES
        if "/transfers" in path:
            return (RoleEnum.TRANSFER, RoleEnum.SIGNING_AUTHORITY)
        if path.count("/") == 2 or "/credit-market" in path:
            return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
        return IDIR_GENERAL_ACCESS_ROLES
    if _is_path_within(path, "/organization/transactions"):
        return ORGANIZATION_TRANSACTION_READ_ACCESS_ROLES
    if re.fullmatch(r"/organization/\d+/users(?:/list|/\d+)?", path):
        return (
            RoleEnum.SUPPLIER,
            RoleEnum.MANAGE_USERS,
        ) + IDIR_GENERAL_ACCESS_ROLES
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
        return (RoleEnum.TRANSFER, RoleEnum.SIGNING_AUTHORITY)
    if _is_path_within(path, "/organization"):
        # Keep unknown singular-organization endpoints closed until their
        # feature-specific roles are explicitly classified above.
        return ()
    if _is_path_within(path, "/transactions"):
        return TRANSACTION_ACCESS_ROLES
    if path in {"/transfers", "/transfers/"}:
        return TRANSFER_READ_ACCESS_ROLES
    if re.fullmatch(r"/transfers/[+-]?\d+", path):
        return TRANSACTION_ACCESS_ROLES + (RoleEnum.SIGNING_AUTHORITY,)
    if path == "/reports/statuses":
        return COMPLIANCE_REPORT_ACCESS_ROLES + (RoleEnum.SIGNING_AUTHORITY,)
    if _is_path_within(path, "/reports", *REPORT_SCHEDULE_PREFIXES):
        return COMPLIANCE_REPORT_ACCESS_ROLES
    if _is_path_within(path, "/fuel-codes"):
        if re.fullmatch(r"/fuel-codes/[+-]?\d+(?:/group)?", path):
            if path.endswith("/group"):
                return IDIR_GENERAL_ACCESS_ROLES
            return IDIR_GENERAL_ACCESS_ROLES + (RoleEnum.CI_APPLICANT,)
        return FUEL_CODE_ACCESS_ROLES
    if _is_path_within(path, "/ci-applications"):
        return CI_APPLICATION_ACCESS_ROLES
    if path in {"/initiative-agreements", "/initiative-agreements/"}:
        return LEGACY_AWARD_WRITE_ACCESS_ROLES
    legacy_award_id = path.removeprefix("/initiative-agreements/")
    if re.fullmatch(r"[+-]?\d+", legacy_award_id):
        return LEGACY_AWARD_READ_ACCESS_ROLES
    if _is_path_within(path, "/initiative-agreements"):
        return INITIATIVE_AGREEMENT_ACCESS_ROLES
    if _is_path_within(path, "/lcjfip"):
        return LCJFIP_ACCESS_ROLES
    if _is_path_within(path, "/credit-ledger"):
        return (RoleEnum.SUPPLIER,) + IDIR_GENERAL_ACCESS_ROLES
    if path.startswith("/admin-adjustments/"):
        admin_adjustment_id = path.removeprefix("/admin-adjustments/").strip("/")
        if admin_adjustment_id and "/" not in admin_adjustment_id:
            return TRANSACTION_ACCESS_ROLES
    if _is_path_within(path, "/admin-adjustments"):
        return IDIR_GENERAL_ACCESS_ROLES
    return None


def has_application_access(
    path: str,
    user_roles: list[RoleEnum],
    endpoint_roles: list[RoleEnum | str] | None = None,
    method: str | None = None,
    user_profile_id: int | None = None,
) -> bool:
    allowed_roles = allowed_application_roles(path)
    if allowed_roles is None:
        # Shared endpoints may use a wildcard, but an unmapped endpoint that
        # names Government must not inherit the base role of an IA-only user.
        if (
            endpoint_roles is not None
            and "*" not in endpoint_roles
            and RoleEnum.GOVERNMENT in endpoint_roles
        ):
            return any(role in user_roles for role in IDIR_GENERAL_ACCESS_ROLES) or any(
                role in user_roles
                for role in endpoint_roles
                if role != RoleEnum.GOVERNMENT
            )
        return True
    if any(role in user_roles for role in allowed_roles):
        return True

    path = _path_after_api_prefix(path).rstrip("/")
    self_user_path = re.fullmatch(r"/users/(\d+)", path)
    if (
        allowed_roles == IDIR_GENERAL_ACCESS_ROLES
        and method == "GET"
        and self_user_path is not None
        and user_profile_id is not None
        and int(self_user_path.group(1)) == user_profile_id
        and RoleEnum.GOVERNMENT in user_roles
        and endpoint_roles is not None
        and RoleEnum.GOVERNMENT in endpoint_roles
    ):
        return True

    # Signing Authority is admitted only when a compliance endpoint explicitly
    # includes it in its own action-level role list. This preserves those
    # report workflows without granting the role to the entire reporting area.
    is_charging_site_status = re.fullmatch(r"/charging-sites/\d+/status", path)
    if (
        allowed_roles == COMPLIANCE_REPORT_ACCESS_ROLES
        and is_charging_site_status
        and endpoint_roles is not None
        and "*" not in endpoint_roles
        and RoleEnum.SIGNING_AUTHORITY in endpoint_roles
        and RoleEnum.SIGNING_AUTHORITY in user_roles
    ):
        return True

    is_ci_submit = re.fullmatch(r"/ci-applications/\d+/submit", path)
    if (
        allowed_roles == CI_APPLICATION_ACCESS_ROLES
        and is_ci_submit
        and endpoint_roles is not None
        and "*" not in endpoint_roles
        and RoleEnum.SIGNING_AUTHORITY in endpoint_roles
        and RoleEnum.SIGNING_AUTHORITY in user_roles
    ):
        return True

    is_ci_document_read = (
        method == "GET"
        and re.fullmatch(
            r"/documents/(?:ci_application|fuel_production_facility)/\d+(?:/\d+)?",
            path,
        )
        is not None
    )
    if (
        allowed_roles == CI_APPLICATION_ACCESS_ROLES
        and is_ci_document_read
        and endpoint_roles is not None
        and "*" not in endpoint_roles
        and RoleEnum.SIGNING_AUTHORITY in endpoint_roles
        and RoleEnum.SIGNING_AUTHORITY in user_roles
    ):
        return True

    is_report_endpoint = (
        path.startswith("/reports/")
        or path.startswith("/allocation-agreement/")
        or path.startswith("/fuel-exports/")
        or path.startswith("/fuel-supply/")
        or path.startswith("/notional-transfers/")
        or path.startswith("/other-uses/")
        or re.fullmatch(r"/organizations/\d+/reports(?:/.*)?", path) is not None
        or re.fullmatch(r"/organization/\d+/reports(?:/.*)?", path) is not None
        or re.fullmatch(r"/organization/\d+/\d+/supplemental", path) is not None
        or path == "/final-supply-equipments/reporting/list"
        or path
        in {
            "/final-supply-equipments/table-options",
            "/final-supply-equipments/list-all",
            "/final-supply-equipments/save",
            "/final-supply-equipments/search",
        }
        or re.fullmatch(
            r"/final-supply-equipments/(?:export|import|template|status)/[^/]+",
            path,
        )
        or path.startswith("/organization_snapshot/")
        or path.startswith("/documents/compliance_report/")
        or path.startswith("/documents/internal_comment/")
    )
    return (
        allowed_roles == COMPLIANCE_REPORT_ACCESS_ROLES
        and is_report_endpoint
        and endpoint_roles is not None
        and "*" not in endpoint_roles
        and RoleEnum.SIGNING_AUTHORITY in endpoint_roles
        and RoleEnum.SIGNING_AUTHORITY in user_roles
    )
