from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.core.application_access import has_application_access


def test_bceid_transaction_access_is_additive_without_supplier_wildcard():
    assert not has_application_access("/api/transactions/", [RoleEnum.SUPPLIER])
    assert has_application_access(
        "/api/transactions/",
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
    )
    assert has_application_access(
        "/api/organization/transactions",
        [RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT],
    )


def test_idir_base_role_does_not_grant_general_application_access():
    assert not has_application_access("/api/organizations/", [RoleEnum.GOVERNMENT])
    assert not has_application_access("/api/transactions/", [RoleEnum.GOVERNMENT])
    assert has_application_access(
        "/api/transactions/", [RoleEnum.GOVERNMENT, RoleEnum.ANALYST]
    )
    assert has_application_access(
        "/api/initiative-agreements/", [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST]
    )
    assert not has_application_access(
        "/api/organizations/", [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST]
    )


def test_transfer_mutations_require_transfer_role():
    assert not has_application_access(
        "/api/organization/1/transfers", [RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT]
    )
    assert has_application_access(
        "/api/organization/1/transfers", [RoleEnum.SUPPLIER, RoleEnum.TRANSFER]
    )


def test_ci_application_routes_do_not_follow_general_fuel_code_access():
    assert not has_application_access(
        "/api/ci-applications/table-options",
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
    )
    assert not has_application_access(
        "/api/ci-applications/table-options",
        [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
    )
    assert has_application_access(
        "/api/ci-applications/table-options",
        [RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
    )


def test_bceid_can_read_its_organization_without_general_idir_access():
    assert has_application_access("/api/organizations/1", [RoleEnum.SUPPLIER])
    assert has_application_access(
        "/api/organizations/current/balances", [RoleEnum.SUPPLIER]
    )
    assert not has_application_access("/api/organizations/", [RoleEnum.SUPPLIER])
    assert not has_application_access(
        "/api/organizations/1/penalties/logs/list", [RoleEnum.SUPPLIER]
    )


def test_compliance_organization_search_requires_compliance_access():
    assert not has_application_access("/api/organizations/search", [RoleEnum.SUPPLIER])
    assert has_application_access(
        "/api/organizations/search",
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
    )


def test_registered_supplier_lookup_requires_a_feature_role():
    assert not has_application_access(
        "/api/organizations/registered/external", [RoleEnum.SUPPLIER]
    )
    assert has_application_access(
        "/api/organizations/registered/external",
        [RoleEnum.SUPPLIER, RoleEnum.TRANSFER],
    )
    assert has_application_access(
        "/api/organizations/registered/external",
        [RoleEnum.SUPPLIER, RoleEnum.LCJFIP_APPLICANT],
    )
