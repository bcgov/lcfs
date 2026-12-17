import pytest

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


def test_organization_transaction_endpoints_do_not_admit_idir_roles():
    assert not has_application_access(
        "/api/organization/transactions", [RoleEnum.GOVERNMENT, RoleEnum.ANALYST]
    )
    assert not has_application_access(
        "/api/organization/transactions/export",
        [RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR],
    )
    assert has_application_access("/api/organization/transactions", [RoleEnum.TRANSFER])
    assert has_application_access(
        "/api/organization/transactions",
        [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
    )
    assert has_application_access(
        "/api/organization/transactions/export",
        [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
    )


def test_manage_users_has_access_to_only_organization_user_mutations():
    assert has_application_access("/api/organization/1/users", [RoleEnum.MANAGE_USERS])
    assert has_application_access(
        "/api/organization/1/users/8", [RoleEnum.MANAGE_USERS]
    )
    assert has_application_access("/api/organization/1/users/list", [RoleEnum.SUPPLIER])
    assert not has_application_access("/api/organization/1", [RoleEnum.MANAGE_USERS])


def test_idir_user_directory_is_admin_only():
    admin_only_paths = (
        "/api/users/list",
        "/api/users/42/roles",
        "/api/users/42/assigned-work",
    )
    general_idir_paths = ("/api/users/export", "/api/users/42")
    general_idir_roles = [
        RoleEnum.ANALYST,
        RoleEnum.DIRECTOR,
        RoleEnum.COMPLIANCE_MANAGER,
        RoleEnum.IA_ANALYST,
        RoleEnum.IA_MANAGER,
    ]

    for path in admin_only_paths:
        for role in general_idir_roles:
            assert not has_application_access(
                path, [RoleEnum.GOVERNMENT, role], [RoleEnum.GOVERNMENT]
            )
        assert has_application_access(
            path,
            [RoleEnum.GOVERNMENT, RoleEnum.ADMINISTRATOR],
            [RoleEnum.ADMINISTRATOR, RoleEnum.SYSTEM_ADMIN],
        )
        assert has_application_access(
            path,
            [RoleEnum.GOVERNMENT, RoleEnum.SYSTEM_ADMIN],
            [RoleEnum.ADMINISTRATOR, RoleEnum.SYSTEM_ADMIN],
        )

    for path in general_idir_paths:
        assert has_application_access(
            path,
            [RoleEnum.GOVERNMENT, RoleEnum.ANALYST],
            [RoleEnum.GOVERNMENT],
        )
        assert not has_application_access(
            path, [RoleEnum.SUPPLIER], [RoleEnum.GOVERNMENT]
        )
        assert not has_application_access(
            path,
            [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST],
            [RoleEnum.GOVERNMENT],
        )
        assert has_application_access(
            path,
            [RoleEnum.GOVERNMENT, RoleEnum.SYSTEM_ADMIN],
            [RoleEnum.ADMINISTRATOR, RoleEnum.SYSTEM_ADMIN],
        )


def test_unclassified_organization_endpoints_fail_closed():
    for path in (
        "/api/organization/1/unclassified",
        "/api/organization/unclassified",
    ):
        assert not has_application_access(path, [RoleEnum.SUPPLIER])
        assert not has_application_access(path, [RoleEnum.ANALYST])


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
    assert has_application_access(
        "/api/organization/1/transfers",
        [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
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


def test_internal_fuel_code_detail_allows_ci_applicant_but_group_is_idir_only():
    detail_path = "/api/fuel-codes/123"
    group_path = "/api/fuel-codes/123/group"
    assert has_application_access(
        detail_path,
        [RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
        ["*"],
    )
    assert not has_application_access(
        detail_path,
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
        ["*"],
    )
    assert has_application_access(
        detail_path,
        [RoleEnum.GOVERNMENT, RoleEnum.ANALYST],
        ["*"],
    )
    assert not has_application_access(
        group_path,
        [RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
        [RoleEnum.GOVERNMENT],
    )
    assert has_application_access(
        group_path,
        [RoleEnum.GOVERNMENT, RoleEnum.ANALYST],
        [RoleEnum.GOVERNMENT],
    )
    assert has_application_access(
        "/api/fuel-codes/bulletins",
        [RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
        ["*"],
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


def test_credit_market_private_endpoints_require_transaction_roles():
    for path in (
        "/api/organizations/credit-market-listings",
        "/api/organizations/current/credit-market",
    ):
        assert not has_application_access(path, [RoleEnum.SUPPLIER], ["*"])
        assert has_application_access(
            path,
            [RoleEnum.SUPPLIER, RoleEnum.TRANSFER],
            ["*"],
        )
        assert has_application_access(
            path,
            [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
            ["*"],
        )
        assert has_application_access(
            path,
            [
                RoleEnum.SUPPLIER,
                RoleEnum.COMPLIANCE_REPORTING,
                RoleEnum.SIGNING_AUTHORITY,
            ],
            ["*"],
        )
        assert has_application_access(
            path,
            [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
            ["*"],
        )
        assert has_application_access(
            path,
            [RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT],
            ["*"],
        )
        assert not has_application_access(
            path,
            [RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
            ["*"],
        )


def test_transaction_status_lookup_is_shared_with_signing_authority():
    for path in ("/api/transactions/statuses", "/api/transactions/statuses/"):
        assert has_application_access(
            path, [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY], ["*"]
        )


def test_validate_link_key_is_shared_with_authenticated_roles():
    path = "/api/organizations/validate-link-key/example-key"
    assert has_application_access(path, [RoleEnum.SUPPLIER], ["*"])
    assert has_application_access(
        path, [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST], ["*"]
    )


def test_ia_staff_can_use_filtered_organization_name_lookups():
    paths = (
        "/api/organizations/names/",
        "/api/organizations/names/initiative_agreement_holder",
        "/api/organizations/names/all",
    )
    for path in paths:
        assert has_application_access(
            path, [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST], [RoleEnum.GOVERNMENT]
        )
        assert has_application_access(
            path, [RoleEnum.GOVERNMENT, RoleEnum.IA_MANAGER], [RoleEnum.GOVERNMENT]
        )
    assert not has_application_access(
        "/api/organizations/", [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST]
    )


def test_compliance_report_documents_require_the_reporting_feature():
    path = "/api/documents/compliance_report/42"
    assert not has_application_access(path, [RoleEnum.SUPPLIER], ["*"])
    assert has_application_access(
        path, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING], ["*"]
    )
    assert has_application_access(
        path, [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY], ["*"]
    )


def test_signing_authority_can_reach_only_internal_comment_document_routes():
    signer = [RoleEnum.SIGNING_AUTHORITY]
    assert has_application_access(
        "/api/documents/internal_comment/42", signer, [RoleEnum.SIGNING_AUTHORITY]
    )
    assert not has_application_access(
        "/api/internal_comments", signer, [RoleEnum.SIGNING_AUTHORITY]
    )


@pytest.mark.parametrize(
    "path",
    [
        "/api/charging-sites/list-all",
        "/api/charging-equipment/list",
    ],
)
def test_charging_area_routes_require_compliance_reporting(path):
    assert not has_application_access(path, [RoleEnum.SUPPLIER], ["*"])
    assert has_application_access(
        path,
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
        ["*"],
    )
    assert has_application_access(
        "/api/charging-sites/intended-users",
        [RoleEnum.SUPPLIER],
        ["*"],
    )


def test_signing_authority_passes_only_explicit_compliance_actions():
    signer_roles = [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY]
    assert has_application_access(
        "/api/reports/123/summary",
        signer_roles,
        [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY],
    )
    assert has_application_access(
        "/api/final-supply-equipments/reporting/list",
        signer_roles,
        [RoleEnum.SUPPLIER, RoleEnum.GOVERNMENT, RoleEnum.SIGNING_AUTHORITY],
    )
    for path in (
        "/api/fuel-supply/table-options",
        "/api/fuel-exports/table-options",
        "/api/notional-transfers/table-options",
        "/api/other-uses/table-options",
        "/api/allocation-agreement/table-options",
    ):
        assert has_application_access(
            path,
            signer_roles,
            [
                RoleEnum.COMPLIANCE_REPORTING,
                RoleEnum.SIGNING_AUTHORITY,
                RoleEnum.GOVERNMENT,
            ],
        )
    assert has_application_access(
        "/api/reports/uuid/changelog/fuel-supplies",
        signer_roles,
        [RoleEnum.SUPPLIER, RoleEnum.GOVERNMENT, RoleEnum.SIGNING_AUTHORITY],
    )
    assert has_application_access(
        "/api/organizations/search",
        signer_roles,
        ["*"],
    )
    assert not has_application_access(
        "/api/final-supply-equipments/reporting/batch",
        signer_roles,
        [RoleEnum.SUPPLIER, RoleEnum.ANALYST],
    )
    assert not has_application_access(
        "/api/charging-sites/names",
        signer_roles,
        [RoleEnum.SUPPLIER, RoleEnum.ANALYST],
    )
    assert not has_application_access(
        "/api/charging-sites/1",
        signer_roles,
        [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY],
    )
    assert not has_application_access(
        "/api/final-supply-equipments/reporting/bulk-update/123",
        signer_roles,
        [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY],
    )
    assert has_application_access("/api/reports/statuses", signer_roles)
    assert not has_application_access(
        "/api/charging-equipment/", signer_roles, [RoleEnum.SUPPLIER]
    )
    assert has_application_access("/api/organizations/search", signer_roles, ["*"])
    assert not has_application_access(
        "/api/reports/compliance-periods", signer_roles, ["*"]
    )


@pytest.mark.parametrize(
    "path",
    [
        "/api/final-supply-equipments/table-options",
        "/api/final-supply-equipments/list-all",
        "/api/final-supply-equipments/save",
        "/api/final-supply-equipments/search",
        "/api/final-supply-equipments/export/42",
        "/api/final-supply-equipments/import/42",
        "/api/final-supply-equipments/template/42",
        "/api/final-supply-equipments/status/42",
    ],
)
def test_signing_authority_can_use_legacy_fse_schedule_endpoints(path):
    assert has_application_access(
        path,
        [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
        [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY],
    )


def test_supplemental_delete_area_gate_requires_reporting_or_signing_role():
    assert not has_application_access(
        "/api/organization/1/2/supplemental", [RoleEnum.SUPPLIER]
    )


def test_signing_authority_transfer_access_is_limited_to_transfer_details():
    signer = [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY]
    assert not has_application_access("/api/transfers/", signer)
    assert has_application_access("/api/transfers/123", signer)
    assert has_application_access(
        "/api/organization/1/transfers/123",
        signer,
        [RoleEnum.TRANSFER, RoleEnum.SIGNING_AUTHORITY],
    )
    assert has_application_access(
        "/api/organization/1/2/supplemental",
        [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
        [RoleEnum.COMPLIANCE_REPORTING, RoleEnum.SIGNING_AUTHORITY],
    )


def test_legacy_award_area_roles_do_not_open_agreement_management_routes():
    assert has_application_access(
        "/api/initiative-agreements/123", [RoleEnum.SUPPLIER, RoleEnum.TRANSFER]
    )
    assert has_application_access(
        "/api/initiative-agreements/", [RoleEnum.GOVERNMENT, RoleEnum.ANALYST]
    )
    assert not has_application_access(
        "/api/initiative-agreements/list", [RoleEnum.GOVERNMENT, RoleEnum.ANALYST]
    )


def test_adjustment_path_fallback_does_not_open_other_api_areas():
    assert has_application_access(
        "/api/admin-adjustments/123", [RoleEnum.SUPPLIER, RoleEnum.TRANSFER]
    )
    assert not has_application_access(
        "/api/admin-adjustments/123/other", [RoleEnum.SUPPLIER, RoleEnum.TRANSFER]
    )


def test_registered_supplier_lookup_requires_a_feature_role():
    path = "/api/organizations/registered/external"
    assert not has_application_access(path, [RoleEnum.SUPPLIER])
    assert has_application_access(path, [RoleEnum.SUPPLIER, RoleEnum.TRANSFER])
    assert has_application_access(path, [RoleEnum.SUPPLIER, RoleEnum.LCJFIP_APPLICANT])
    assert has_application_access(
        path, [RoleEnum.SUPPLIER, RoleEnum.LCJFIP_ADMINISTRATOR]
    )
    for unrelated_roles in (
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
        [RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT],
        [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST],
        [RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR],
    ):
        assert not has_application_access(path, unrelated_roles)


def test_report_openings_are_system_admin_only():
    assert has_application_access(
        "/api/report-openings", [RoleEnum.GOVERNMENT, RoleEnum.SYSTEM_ADMIN]
    )
    assert not has_application_access(
        "/api/report-openings", [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING]
    )


def test_unknown_government_endpoint_does_not_admit_ia_only_idir_users():
    endpoint_roles = [RoleEnum.GOVERNMENT]
    assert not has_application_access(
        "/api/unmapped-government-endpoint",
        [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST],
        endpoint_roles,
    )
    assert has_application_access(
        "/api/unmapped-government-endpoint",
        [RoleEnum.GOVERNMENT, RoleEnum.ANALYST],
        endpoint_roles,
    )


def test_internal_comment_access_is_scoped_to_the_entity_feature():
    ia_only = [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST]
    endpoint_roles = [
        RoleEnum.GOVERNMENT,
        RoleEnum.SUPPLIER,
        RoleEnum.IA_PROPONENT,
        RoleEnum.IA_SIGNER,
    ]
    assert not has_application_access(
        "/api/internal_comments/complianceReport/42", ia_only, endpoint_roles
    )
    assert has_application_access(
        "/api/internal_comments/designatedAction/42", ia_only, endpoint_roles
    )


def test_organization_snapshot_is_compliance_scoped_with_signer_read_access():
    assert not has_application_access(
        "/api/organization_snapshot/42",
        [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST],
        [RoleEnum.SUPPLIER, RoleEnum.GOVERNMENT, RoleEnum.SIGNING_AUTHORITY],
    )
    assert has_application_access(
        "/api/organization_snapshot/42",
        [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
        [RoleEnum.SUPPLIER, RoleEnum.GOVERNMENT, RoleEnum.SIGNING_AUTHORITY],
    )


@pytest.mark.parametrize(
    "path",
    [
        "/api/organization_snapshot/+42",
        "/api/organization_snapshot/-42",
    ],
)
def test_signed_snapshot_ids_remain_compliance_scoped(path):
    endpoint_roles = [
        RoleEnum.SUPPLIER,
        RoleEnum.GOVERNMENT,
        RoleEnum.SIGNING_AUTHORITY,
    ]
    assert not has_application_access(path, [RoleEnum.SUPPLIER], endpoint_roles)
    assert has_application_access(
        path,
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
        endpoint_roles,
    )
    assert has_application_access(
        path,
        [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY],
        endpoint_roles,
    )


def test_global_search_requires_general_idir_or_an_explicit_portal_role():
    assert has_application_access(
        "/api/search/", [RoleEnum.GOVERNMENT, RoleEnum.IA_MANAGER], ["*"]
    )
    assert has_application_access(
        "/api/search/", [RoleEnum.GOVERNMENT, RoleEnum.ANALYST], ["*"]
    )
    assert has_application_access("/api/search/", [RoleEnum.SUPPLIER], ["*"])
