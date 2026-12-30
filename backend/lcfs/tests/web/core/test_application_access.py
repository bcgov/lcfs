import pytest

from lcfs.db.models.user.Role import RoleEnum as Role
from lcfs.web.core.application_access import has_application_access

USERS = {
    "supplier": [Role.SUPPLIER],
    "reporter": [Role.SUPPLIER, Role.COMPLIANCE_REPORTING],
    "proponent": [Role.SUPPLIER, Role.IA_PROPONENT],
    "transfer": [Role.SUPPLIER, Role.TRANSFER],
    "signer": [Role.SUPPLIER, Role.SIGNING_AUTHORITY],
    "reporter_signer": [
        Role.SUPPLIER,
        Role.COMPLIANCE_REPORTING,
        Role.SIGNING_AUTHORITY,
    ],
    "applicant": [Role.SUPPLIER, Role.CI_APPLICANT],
    "lcjfip_applicant": [Role.SUPPLIER, Role.LCJFIP_APPLICANT],
    "lcjfip_admin": [Role.SUPPLIER, Role.LCJFIP_ADMINISTRATOR],
    "manager_without_base": [Role.MANAGE_USERS],
    "transfer_without_base": [Role.TRANSFER],
    "signer_without_base": [Role.SIGNING_AUTHORITY],
    "analyst_without_base": [Role.ANALYST],
    "government": [Role.GOVERNMENT],
    "analyst": [Role.GOVERNMENT, Role.ANALYST],
    "director": [Role.GOVERNMENT, Role.DIRECTOR],
    "compliance_manager": [Role.GOVERNMENT, Role.COMPLIANCE_MANAGER],
    "ia_analyst": [Role.GOVERNMENT, Role.IA_ANALYST],
    "ia_manager": [Role.GOVERNMENT, Role.IA_MANAGER],
    "admin": [Role.GOVERNMENT, Role.ADMINISTRATOR],
    "system_admin": [Role.GOVERNMENT, Role.SYSTEM_ADMIN],
}
DIRECTORY_ROLES = [Role.ADMINISTRATOR, Role.SYSTEM_ADMIN]
REPORT_SIGNER_ROLES = [Role.COMPLIANCE_REPORTING, Role.SIGNING_AUTHORITY]
SNAPSHOT_ROLES = [Role.SUPPLIER, Role.GOVERNMENT, Role.SIGNING_AUTHORITY]
COMMENT_ROLES = [Role.GOVERNMENT, Role.SUPPLIER, Role.IA_PROPONENT, Role.IA_SIGNER]
CREDIT_MARKET_PATHS = [
    "/api/organizations/credit-market-listings",
    "/api/organizations/current/credit-market",
]
USER_DIRECTORY_PATHS = [
    "/api/users/list",
    "/api/users/42/roles",
    "/api/users/42/assigned-work",
]
ORGANIZATION_NAME_PATHS = [
    "/api/organizations/names/",
    "/api/organizations/names/initiative_agreement_holder",
    "/api/organizations/names/all",
]
UNCLASSIFIED_ORGANIZATION_PATHS = [
    "/api/organization/1/unclassified",
    "/api/organization/unclassified",
]
CHARGING_PATHS = ["/api/charging-sites/list-all", "/api/charging-equipment/list"]


@pytest.mark.parametrize(
    "actor,endpoints,allowed,denied",
    [
        (
            "supplier",
            None,
            [
                "/api/organization/1/users/list",
                "/api/organizations/1",
                "/api/organizations/current/balances",
            ],
            [
                "/api/transactions/",
                *UNCLASSIFIED_ORGANIZATION_PATHS,
                "/api/organizations/",
                "/api/organizations/1/penalties/logs/list",
                "/api/organizations/search",
                "/api/organization/1/2/supplemental",
                "/api/organizations/registered/external",
            ],
        ),
        (
            "reporter",
            None,
            [
                "/api/transactions/",
                "/api/organizations/search",
            ],
            [
                "/api/ci-applications/table-options",
                "/api/organizations/registered/external",
                "/api/report-openings",
            ],
        ),
        (
            "proponent",
            None,
            ["/api/organization/transactions"],
            [
                "/api/organization/1/transfers",
                "/api/organizations/registered/external",
            ],
        ),
        (
            "analyst",
            None,
            [
                "/api/transactions/",
                "/api/initiative-agreements/",
            ],
            ["/api/organization/transactions", "/api/initiative-agreements/list"],
        ),
        (
            "director",
            None,
            [],
            [
                "/api/organization/transactions/export",
                "/api/organizations/registered/external",
            ],
        ),
        ("transfer_without_base", None, ["/api/organization/transactions"], []),
        (
            "signer",
            None,
            [
                "/api/organization/transactions",
                "/api/organization/transactions/export",
                "/api/organization/1/transfers",
                "/api/reports/statuses",
                "/api/transfers/",
                "/api/transfers/123",
            ],
            ["/api/ci-applications/table-options"],
        ),
        (
            "manager_without_base",
            None,
            [
                "/api/organization/1/users",
                "/api/organization/1/users/8",
            ],
            ["/api/organization/1"],
        ),
        ("analyst_without_base", None, [], UNCLASSIFIED_ORGANIZATION_PATHS),
        ("government", None, [], ["/api/organizations/", "/api/transactions/"]),
        (
            "ia_analyst",
            None,
            ["/api/initiative-agreements/"],
            [
                "/api/organizations/",
                "/api/organizations/registered/external",
            ],
        ),
        (
            "ia_analyst",
            None,
            ["/api/organizations/1/comments"],
            [],
        ),
        (
            "ia_manager",
            None,
            ["/api/organizations/1/comments"],
            [],
        ),
        (
            "government",
            None,
            [],
            ["/api/organizations/1/comments"],
        ),
        (
            "transfer",
            None,
            [
                "/api/organization/1/transfers",
                "/api/initiative-agreements/123",
                "/api/admin-adjustments/123",
                "/api/organizations/registered/external",
            ],
            ["/api/admin-adjustments/123/other"],
        ),
        ("applicant", None, ["/api/ci-applications/table-options"], []),
        ("lcjfip_applicant", None, ["/api/organizations/registered/external"], []),
        ("lcjfip_admin", None, ["/api/organizations/registered/external"], []),
        ("system_admin", None, ["/api/report-openings"], []),
        (
            "analyst",
            [Role.GOVERNMENT],
            [
                "/api/users/export",
                "/api/users/42",
                "/api/fuel-codes/123/group",
                "/api/unmapped-government-endpoint",
            ],
            USER_DIRECTORY_PATHS,
        ),
        ("director", [Role.GOVERNMENT], [], USER_DIRECTORY_PATHS),
        ("compliance_manager", [Role.GOVERNMENT], [], USER_DIRECTORY_PATHS),
        (
            "ia_analyst",
            [Role.GOVERNMENT],
            ORGANIZATION_NAME_PATHS,
            [
                *USER_DIRECTORY_PATHS,
                "/api/users/export",
                "/api/users/42",
                "/api/unmapped-government-endpoint",
            ],
        ),
        (
            "ia_manager",
            [Role.GOVERNMENT],
            ORGANIZATION_NAME_PATHS,
            USER_DIRECTORY_PATHS,
        ),
        ("admin", DIRECTORY_ROLES, USER_DIRECTORY_PATHS, []),
        (
            "system_admin",
            DIRECTORY_ROLES,
            [
                *USER_DIRECTORY_PATHS,
                "/api/users/export",
                "/api/users/42",
            ],
            [],
        ),
        ("supplier", [Role.GOVERNMENT], [], ["/api/users/export", "/api/users/42"]),
        (
            "applicant",
            ["*"],
            [
                "/api/fuel-codes/123",
                "/api/fuel-codes/bulletins",
            ],
            CREDIT_MARKET_PATHS,
        ),
        (
            "reporter",
            ["*"],
            [
                *CREDIT_MARKET_PATHS,
                "/api/documents/compliance_report/42",
                *CHARGING_PATHS,
            ],
            ["/api/fuel-codes/123"],
        ),
        ("analyst", ["*"], ["/api/fuel-codes/123", "/api/search/"], []),
        ("applicant", [Role.GOVERNMENT], [], ["/api/fuel-codes/123/group"]),
        (
            "supplier",
            ["*"],
            [
                "/api/organizations/validate-link-key/example-key",
                "/api/charging-sites/intended-users",
                "/api/search/",
            ],
            [
                *CREDIT_MARKET_PATHS,
                "/api/documents/compliance_report/42",
                *CHARGING_PATHS,
            ],
        ),
        ("transfer", ["*"], CREDIT_MARKET_PATHS, []),
        (
            "signer",
            ["*"],
            [
                *CREDIT_MARKET_PATHS,
                "/api/transactions/statuses",
                "/api/transactions/statuses/",
                "/api/documents/compliance_report/42",
                "/api/organizations/search",
            ],
            ["/api/reports/compliance-periods"],
        ),
        ("reporter_signer", ["*"], CREDIT_MARKET_PATHS, []),
        ("proponent", ["*"], CREDIT_MARKET_PATHS, []),
        ("ia_analyst", ["*"], ["/api/organizations/validate-link-key/example-key"], []),
        ("ia_manager", ["*"], ["/api/search/"], []),
        (
            "signer_without_base",
            [Role.SIGNING_AUTHORITY],
            [
                "/api/documents/internal_comment/42",
            ],
            ["/api/internal_comments"],
        ),
        (
            "signer",
            REPORT_SIGNER_ROLES,
            [
                "/api/reports/123/summary",
                "/api/organization/1/2/supplemental",
                "/api/final-supply-equipments/table-options",
                "/api/final-supply-equipments/list-all",
                "/api/final-supply-equipments/save",
                "/api/final-supply-equipments/search",
                "/api/final-supply-equipments/export/42",
                "/api/final-supply-equipments/import/42",
                "/api/final-supply-equipments/template/42",
                "/api/final-supply-equipments/status/42",
            ],
            [
                "/api/charging-sites/1",
                "/api/final-supply-equipments/reporting/bulk-update/123",
            ],
        ),
        (
            "signer",
            SNAPSHOT_ROLES,
            [
                "/api/final-supply-equipments/reporting/list",
                "/api/reports/uuid/changelog/fuel-supplies",
                "/api/organization_snapshot/42",
                "/api/organization_snapshot/+42",
                "/api/organization_snapshot/-42",
            ],
            [],
        ),
        (
            "signer",
            [*REPORT_SIGNER_ROLES, Role.GOVERNMENT],
            [
                "/api/fuel-supply/table-options",
                "/api/fuel-exports/table-options",
                "/api/notional-transfers/table-options",
                "/api/other-uses/table-options",
                "/api/allocation-agreement/table-options",
            ],
            [],
        ),
        (
            "signer",
            [Role.SUPPLIER, Role.ANALYST],
            [],
            [
                "/api/final-supply-equipments/reporting/batch",
                "/api/charging-sites/names",
            ],
        ),
        ("signer", [Role.SUPPLIER], [], ["/api/charging-equipment/"]),
        (
            "signer",
            [Role.TRANSFER, Role.SIGNING_AUTHORITY],
            [
                "/api/organization/1/transfers/123",
            ],
            [],
        ),
        (
            "ia_analyst",
            COMMENT_ROLES,
            [
                "/api/internal_comments/designatedAction/42",
            ],
            ["/api/internal_comments/complianceReport/42"],
        ),
        ("ia_analyst", SNAPSHOT_ROLES, [], ["/api/organization_snapshot/42"]),
        (
            "supplier",
            SNAPSHOT_ROLES,
            [],
            [
                "/api/organization_snapshot/+42",
                "/api/organization_snapshot/-42",
            ],
        ),
        (
            "reporter",
            SNAPSHOT_ROLES,
            [
                "/api/organization_snapshot/+42",
                "/api/organization_snapshot/-42",
            ],
            [],
        ),
    ],
)
def test_application_access_matrix(actor, endpoints, allowed, denied):
    for paths, expected in ((allowed, True), (denied, False)):
        for path in paths:
            assert (
                has_application_access(path, USERS[actor], endpoints) is expected
            ), f"{actor}: {path}, endpoint roles: {endpoints}"


def test_signing_authority_access_is_limited_to_declared_actions():
    charging_site_status_roles = [
        Role.GOVERNMENT,
        Role.ANALYST,
        Role.COMPLIANCE_REPORTING,
        Role.SIGNING_AUTHORITY,
    ]
    assert has_application_access(
        "/api/charging-sites/12/status",
        USERS["signer"],
        charging_site_status_roles,
    )
    assert not has_application_access(
        "/api/charging-sites/12",
        USERS["signer"],
        charging_site_status_roles,
    )
    assert not has_application_access(
        "/api/charging-sites/12/status",
        USERS["signer"],
        ["*"],
    )

    assert has_application_access(
        "/api/ci-applications/12/submit",
        USERS["signer"],
        [Role.SIGNING_AUTHORITY],
    )
    assert not has_application_access(
        "/api/ci-applications/12/submit",
        USERS["signer"],
        [Role.CI_APPLICANT],
    )
    assert not has_application_access(
        "/api/ci-applications/12/submit",
        USERS["supplier"],
        [Role.SIGNING_AUTHORITY],
    )


def test_signing_authority_ci_documents_are_read_only_at_application_gate():
    assert has_application_access(
        "/api/documents/ci_application/12",
        USERS["signer"],
        [Role.SIGNING_AUTHORITY],
        method="GET",
    )


def test_idir_user_profile_access_is_limited_to_the_current_user():
    endpoint_roles = [Role.GOVERNMENT]
    assert has_application_access(
        "/api/users/42",
        USERS["ia_analyst"],
        endpoint_roles,
        method="GET",
        user_profile_id=42,
    )
    assert not has_application_access(
        "/api/users/43",
        USERS["ia_analyst"],
        endpoint_roles,
        method="GET",
        user_profile_id=42,
    )
    assert not has_application_access(
        "/api/users/42",
        USERS["ia_analyst"],
        endpoint_roles,
        method="POST",
        user_profile_id=42,
    )
    assert has_application_access(
        "/api/documents/fuel_production_facility/12/34",
        USERS["signer"],
        [Role.SIGNING_AUTHORITY],
        method="GET",
    )
    assert not has_application_access(
        "/api/documents/ci_application/12",
        USERS["signer"],
        [Role.SIGNING_AUTHORITY],
        method="POST",
    )
