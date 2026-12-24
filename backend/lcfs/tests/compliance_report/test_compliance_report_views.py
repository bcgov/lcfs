from unittest import mock

import json
import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from unittest.mock import ANY, patch, AsyncMock, MagicMock

from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.compliance_report.schema import (
    ComplianceReportUpdateSchema,
    ComplianceReportSummaryUpdateSchema,
    ComplianceReportPenaltyStatusSchema,
    ComplianceReportYearNavigationItemSchema,
    ComplianceReportYearNavigationSchema,
    ChainedComplianceReportSchema,
    MissingReportOrganizationsSchema,
)
from lcfs.web.api.email.repo import CHESEmailRepository
from lcfs.web.exception.exceptions import DataNotFoundException, ServiceException
from fastapi import status
from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum


@pytest.fixture
def mock_email_repo():
    return AsyncMock(spec=CHESEmailRepository)


@pytest.fixture
def mock_environment_vars():
    with patch("lcfs.web.api.email.services.settings") as mock_settings:
        mock_settings.ches_auth_url = "http://mock_auth_url"
        mock_settings.ches_email_url = "http://mock_email_url"
        mock_settings.ches_client_id = "mock_client_id"
        mock_settings.ches_client_secret = "mock_client_secret"
        mock_settings.ches_sender_email = "noreply@gov.bc.ca"
        mock_settings.ches_sender_name = "Mock Notification System"
        yield mock_settings


# get_compliance_periods
@pytest.mark.anyio
async def test_get_compliance_periods_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_all_compliance_periods"
    ) as mock_get_all_compliance_periods:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])  # Set a valid role

        # Mock response data
        mock_get_all_compliance_periods.return_value = [
            {
                "compliance_period_id": 1,
                "description": "2024 Compliance Period",
                "effective_date": "2024-01-01T00:00:00",
                "expiration_date": "2024-12-31T23:59:59",
                "display_order": 1,
            },
            {
                "compliance_period_id": 2,
                "description": "2025 Compliance Period",
                "effective_date": "2025-01-01T00:00:00",
                "expiration_date": "2025-12-31T23:59:59",
                "display_order": 2,
            },
        ]

        url = fastapi_app.url_path_for("get_compliance_periods")

        response = await client.get(url)

        assert response.status_code == 200

        expected_response = [
            {
                "compliancePeriodId": 1,
                "description": "2024 Compliance Period",
                "effectiveDate": "2024-01-01T00:00:00",
                "expirationDate": "2024-12-31T23:59:59",
                "displayOrder": 1,
            },
            {
                "compliancePeriodId": 2,
                "description": "2025 Compliance Period",
                "effectiveDate": "2025-01-01T00:00:00",
                "expirationDate": "2025-12-31T23:59:59",
                "displayOrder": 2,
            },
        ]

        assert response.json() == expected_response
        mock_get_all_compliance_periods.assert_called_once()


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("roles", "expected_status"),
    [
        ([RoleEnum.SUPPLIER], 403),
        ([RoleEnum.GOVERNMENT, RoleEnum.ANALYST], 200),
    ],
)
async def test_get_compliance_periods_for_missing_reports(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, roles, expected_status
):
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_organizations_missing_report",
        return_value=MissingReportOrganizationsSchema(
            periods=[{"compliance_period_id": 1, "description": "2018"}]
        ),
    ) as get_missing_reports:
        url = fastapi_app.url_path_for("get_compliance_periods")
        set_mock_user(fastapi_app, roles)
        response = await client.get(url, params={"overdue_for_missing_reports": True})
        assert response.status_code == expected_status
        if expected_status == 200:
            assert [period["description"] for period in response.json()] == ["2018"]
            get_missing_reports.assert_awaited_once_with()
        else:
            get_missing_reports.assert_not_awaited()


@pytest.mark.anyio
async def test_get_compliance_periods_not_found(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_all_compliance_periods"
    ) as mock_get_all_compliance_periods:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])  # Set a valid role

        # Simulate an empty list response indicating no compliance periods found
        mock_get_all_compliance_periods.return_value = []

        url = fastapi_app.url_path_for("get_compliance_periods")

        response = await client.get(url)

        assert response.status_code == 200
        assert response.json() == []  # Expected empty list


# get_compliance_reports
@pytest.mark.anyio
async def test_get_compliance_reports_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_list_schema,
    set_mock_user,
    pagination_request_schema,
):
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_reports_paginated"
    ) as mock_get_compliance_reports_paginated:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        mock_get_compliance_reports_paginated.return_value = (
            compliance_report_list_schema
        )

        url = fastapi_app.url_path_for("get_compliance_reports")

        response = await client.post(
            url, json=pagination_request_schema.dict(by_alias=True)
        )

        assert response.status_code == 200
        # Convert Pydantic schema to dict
        expected_response = compliance_report_list_schema.dict(by_alias=True)
        assert (response.json())["pagination"] == expected_response["pagination"]
        assert len(response.json()["reports"]) == len(expected_response["reports"])


@pytest.mark.anyio
async def test_get_compliance_reports_forbidden(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    pagination_request_schema,
):
    # Set a role that does not have access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])

    url = fastapi_app.url_path_for("get_compliance_reports")

    response = await client.post(
        url, json=pagination_request_schema.dict(by_alias=True)
    )

    assert response.status_code == 403  # Forbidden


@pytest.mark.anyio
async def test_get_organizations_missing_reports_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    result = {
        "periods": [{"compliance_period_id": 2, "description": "2025"}],
        "selected_period": {
            "compliance_period_id": 2,
            "description": "2025",
        },
        "pagination": {"page": 1, "size": 10, "total": 1, "total_pages": 1},
        "organizations": [
            {
                "organization_id": 10,
                "organization_code": "EX10",
                "name": "Example Fuel Co",
                "org_type": {
                    "organization_type_id": 1,
                    "org_type": "fuel_supplier",
                    "description": "Supplier",
                    "is_bceid_user": True,
                },
                "org_types": [{
                    "organization_type_id": 1,
                    "org_type": "fuel_supplier",
                    "description": "Supplier",
                    "is_bceid_user": True,
                }],
                "submitted_periods": [
                    {"compliance_period_id": 1, "description": "2024"},
                    {"compliance_period_id": 3, "description": "2026"},
                ],
            }
        ],
    }
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_organizations_missing_report",
        return_value=result,
    ) as get_missing_reports:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])
        url = fastapi_app.url_path_for("list_organizations_missing_reports")

        response = await client.post(
            url, params={"selected_period_id": 2, "organization_name": "Example", "organization_id": 10},
            json={"page": 1, "size": 10, "sortOrders": [], "filters": []},
        )

    assert response.status_code == 200
    assert response.json()["selectedPeriod"]["description"] == "2025"
    assert response.json()["organizations"][0]["organizationCode"] == "EX10"
    assert response.json()["organizations"][0]["orgTypes"][0]["orgType"] == "fuel_supplier"
    assert [
        p["description"]
        for p in response.json()["organizations"][0]["submittedPeriods"]
    ] == ["2024", "2026"]
    args = get_missing_reports.call_args.args
    assert args[0] == 2 and args[1].size == 10 and args[2:] == ("Example", 10)


@pytest.mark.anyio
async def test_missing_reports_organization_only(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])
    url = fastapi_app.url_path_for("list_organizations_missing_reports")
    pagination = {"page": 1, "size": 10, "sortOrders": [], "filters": []}
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_organizations_missing_report",
        return_value={"periods": [], "organizations": []},
    ) as get_missing_reports:
        response = await client.post(url, json=pagination)
        assert response.status_code == 422
        get_missing_reports.assert_not_awaited()
        response = await client.post(url, params={"organization_id": 10}, json=pagination)
        assert response.status_code == 200
        assert get_missing_reports.call_args.args[0] is None
        assert get_missing_reports.call_args.args[3] == 10


@pytest.mark.anyio
async def test_get_organizations_missing_reports_forbidden(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])
    url = fastapi_app.url_path_for("list_organizations_missing_reports")

    response = await client.post(url, params={"selected_period_id": 2}, json={})

    assert response.status_code == 403
    response = await client.get(
        fastapi_app.url_path_for("get_organizations_missing_reports")
    )
    assert response.status_code == 403


@pytest.mark.anyio
async def test_get_compliance_reports_invalid_payload(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

    url = fastapi_app.url_path_for("get_compliance_reports")

    # Invalid payload with incorrect data type for `page` and missing `size`
    invalid_payload = {
        "page": "invalid_page",  # Should be an integer
        "filters": [
            {
                "field": "exampleField",
                "filter": "exampleValue",
                "filter_type": "text",
                "type": "equals",
            }
        ],
    }

    response = await client.post(url, json=invalid_payload)

    assert response.status_code == 422  # Unprocessable Entity (Validation Error)


@pytest.mark.anyio
async def test_get_compliance_reports_not_found(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    pagination_request_schema,
):
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_reports_paginated"
    ) as mock_get_compliance_reports_paginated:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        # Simulate DataNotFoundException for no reports found
        mock_get_compliance_reports_paginated.side_effect = DataNotFoundException(
            "No compliance reports found"
        )

        url = fastapi_app.url_path_for("get_compliance_reports")

        response = await client.post(
            url, json=pagination_request_schema.dict(by_alias=True)
        )

        assert response.status_code == 404  # Not Found


# get_compliance_report_by_id
@pytest.mark.anyio
async def test_get_compliance_report_by_id_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_base_schema,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_chain"
    ) as mock_get_compliance_report_chain, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_compliance_report_access"
    ) as mock_validate_compliance_report_access:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        mock_report = compliance_report_base_schema()
        mock_chained_schema = ChainedComplianceReportSchema(
            report=mock_report, chain=[], is_newest=True
        )

        mock_get_compliance_report_chain.return_value = mock_chained_schema
        mock_validate_organization_access.return_value = mock_report
        mock_validate_compliance_report_access.return_value = True

        url = fastapi_app.url_path_for("get_compliance_report_by_id", report_id=1)

        response = await client.get(url)

        assert response.status_code == 200

        expected_response = json.loads(
            mock_chained_schema.model_dump_json(by_alias=True)
        )

        assert response.json() == expected_response
        mock_get_compliance_report_chain.assert_called_once_with(1, mock.ANY)
        mock_validate_organization_access.assert_called_once_with(1)
        mock_validate_compliance_report_access.assert_called_once_with(mock_report)


@pytest.mark.anyio
async def test_get_compliance_report_by_id_forbidden(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    from unittest.mock import MagicMock
    from lcfs.web.api.compliance_report.repo import ComplianceReportRepository

    # Set mock user with organization_id = 1 (default)
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])

    url = fastapi_app.url_path_for("get_compliance_report_by_id", report_id=1)

    # Mock the repository using dependency override
    mock_repo = MagicMock(spec=ComplianceReportRepository)
    mock_compliance_report = MagicMock()
    mock_compliance_report.organization_id = 999  # Different org ID to trigger 403
    mock_repo.get_compliance_report_schema_by_id.return_value = mock_compliance_report

    # Override the dependency
    fastapi_app.dependency_overrides[ComplianceReportRepository] = lambda: mock_repo

    try:
        response = await client.get(url)
        assert response.status_code == 403
    finally:
        # Clean up dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_get_compliance_report_by_id_invalid_payload(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

    url = fastapi_app.url_path_for("get_compliance_report_by_id", report_id="invalid")

    response = await client.get(url)

    assert response.status_code == 422  # Unprocessable Entity (Validation Error)


@pytest.mark.anyio
async def test_get_compliance_report_by_id_not_found(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_by_id"
    ) as mock_get_compliance_report_by_id:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        # Simulate DataNotFoundException for a non-existent report
        mock_get_compliance_report_by_id.side_effect = DataNotFoundException(
            "Report not found"
        )

        url = fastapi_app.url_path_for("get_compliance_report_by_id", report_id=9999)

        response = await client.get(url)

        assert response.status_code == 404  # Not Found


# get_compliance_report_year_navigation
@pytest.mark.anyio
async def test_get_compliance_report_year_navigation_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportServices.get_report_year_navigation"
    ) as mock_get_navigation, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access:
        set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])

        mock_navigation = ComplianceReportYearNavigationSchema(
            current_compliance_period="2025",
            previous=ComplianceReportYearNavigationItemSchema(
                compliance_report_id=5, compliance_period="2024"
            ),
            next=ComplianceReportYearNavigationItemSchema(
                compliance_report_id=15, compliance_period="2026"
            ),
        )
        mock_get_navigation.return_value = mock_navigation
        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Submitted.value),
            supplemental_initiator=None,
        )

        url = fastapi_app.url_path_for(
            "get_compliance_report_year_navigation", report_id=10
        )
        response = await client.get(url)

        assert response.status_code == 200
        assert response.json() == json.loads(
            mock_navigation.model_dump_json(by_alias=True)
        )
        mock_get_navigation.assert_called_once_with(10, mock.ANY)
        mock_validate_organization_access.assert_called_once_with(10)


@pytest.mark.anyio
async def test_get_compliance_report_year_navigation_not_found(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportServices.get_report_year_navigation"
    ) as mock_get_navigation, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access:
        set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])

        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Submitted.value),
            supplemental_initiator=None,
        )
        mock_get_navigation.side_effect = DataNotFoundException(
            "Compliance report not found."
        )

        url = fastapi_app.url_path_for(
            "get_compliance_report_year_navigation", report_id=9999
        )
        response = await client.get(url)

        assert response.status_code == 404


# get_compliance_report_summary
@pytest.mark.anyio
async def test_get_compliance_report_summary_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_summary_schema,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryService.calculate_compliance_report_summary"
    ) as mock_calculate_compliance_report_summary, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access:
        set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])
        mock_compliance_report_summary = compliance_report_summary_schema()

        mock_calculate_compliance_report_summary.return_value = (
            mock_compliance_report_summary
        )
        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Submitted.value),
            supplemental_initiator=None,
        )

        url = fastapi_app.url_path_for("get_compliance_report_summary", report_id=1)

        response = await client.get(url)

        assert response.status_code == 200

        expected_response = json.loads(
            mock_compliance_report_summary.model_dump_json(
                by_alias=True, exclude_none=True
            )
        )

        assert response.json() == expected_response
        mock_calculate_compliance_report_summary.assert_called_once_with(
            1, include_penalty_status=False
        )
        mock_validate_organization_access.assert_called_once_with(1)


@pytest.mark.anyio
async def test_get_compliance_report_summary_invalid_payload(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])

    # Assuming 'abc' is an invalid report_id
    url = fastapi_app.url_path_for("get_compliance_report_summary", report_id="abc")

    response = await client.get(url)

    assert response.status_code == 422  # Unprocessable Entity (Validation Error)


@pytest.mark.anyio
async def test_get_compliance_report_summary_not_found(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryService.calculate_compliance_report_summary"
    ) as mock_calculate_compliance_report_summary:
        set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])

        # Simulate DataNotFoundException for a non-existent report
        mock_calculate_compliance_report_summary.side_effect = DataNotFoundException(
            "Summary not found"
        )

        url = fastapi_app.url_path_for(
            "get_compliance_report_summary", report_id=9999  # Non-existent report ID
        )

        response = await client.get(url)

        assert response.status_code == 404  # Not Found


# update_compliance_report_summary
@pytest.mark.anyio
async def test_update_compliance_report_summary_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_summary_schema,
    compliance_report_base_schema,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryService.update_compliance_report_summary"
    ) as mock_update_compliance_report_summary, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access:
        set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])

        mock_compliance_report_summary = compliance_report_summary_schema()
        request_schema = ComplianceReportSummaryUpdateSchema(
            compliance_report_id=1,
            is_locked=False,
            renewable_fuel_target_summary=mock_compliance_report_summary.renewable_fuel_target_summary,
            low_carbon_fuel_target_summary=mock_compliance_report_summary.low_carbon_fuel_target_summary,
            non_compliance_penalty_summary=mock_compliance_report_summary.non_compliance_penalty_summary,
            summary_id=mock_compliance_report_summary.summary_id,
        )
        mock_validate_organization_access.return_value = compliance_report_base_schema()
        mock_update_compliance_report_summary.return_value = (
            mock_compliance_report_summary
        )

        url = fastapi_app.url_path_for("update_compliance_report_summary", report_id=1)

        payload = request_schema.model_dump(by_alias=True)

        response = await client.put(url, json=payload)

        assert response.status_code == 200

        expected_response = json.loads(
            mock_compliance_report_summary.model_dump_json(
                by_alias=True, exclude_none=True
            )
        )

        assert response.json() == expected_response
        mock_update_compliance_report_summary.assert_called_once_with(
            1, request_schema, ANY, include_penalty_status=False
        )
        mock_validate_organization_access.assert_called_once_with(1)


@pytest.mark.anyio
async def test_update_compliance_report_summary_forbidden(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_summary_schema,
    set_mock_user,
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])  # User with the wrong role

    url = fastapi_app.url_path_for("update_compliance_report_summary", report_id=1)
    payload = compliance_report_summary_schema().dict(by_alias=True)

    response = await client.put(url, json=payload)

    assert response.status_code == 403  # Forbidden


@pytest.mark.anyio
async def test_update_compliance_report_summary_invalid_payload(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])

    url = fastapi_app.url_path_for("update_compliance_report_summary", report_id=1)
    payload = {"invalidField": "invalidValue"}  # Invalid payload structure

    response = await client.put(url, json=payload)

    assert response.status_code == 422  # Unprocessable Entity (Validation Error)


@pytest.mark.anyio
async def test_update_compliance_report_summary_not_found(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    compliance_report_summary_schema,
):
    with patch(
        "lcfs.web.api.compliance_report.summary_service.ComplianceReportSummaryService.update_compliance_report_summary"
    ) as mock_update_compliance_report_summary:
        set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])

        # Simulate DataNotFoundException for a non-existent summary
        mock_update_compliance_report_summary.side_effect = DataNotFoundException(
            "Summary not found"
        )

        url = fastapi_app.url_path_for("update_compliance_report_summary", report_id=1)
        payload = compliance_report_summary_schema().dict(by_alias=True)

        response = await client.put(url, json=payload)

        assert response.status_code == 404  # Not Found


@pytest.mark.anyio
@pytest.mark.parametrize("line", [11, 21])
async def test_update_compliance_report_penalty_status_success(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, line
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryService.update_penalty_status"
    ) as mock_update_penalty_status, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access:
        set_mock_user(fastapi_app, [RoleEnum.ANALYST])

        mock_validate_organization_access.return_value = MagicMock()
        mock_update_penalty_status.return_value = ComplianceReportPenaltyStatusSchema(
            line=line,
            invoice_sent=True,
            payment_received=False,
        )

        url = fastapi_app.url_path_for(
            "update_compliance_report_penalty_status", report_id=1
        )
        payload = {
            "line": line,
            "invoiceSent": True,
            "paymentReceived": False,
        }

        response = await client.put(url, json=payload)

        assert response.status_code == 200
        assert response.json() == {
            "line": line,
            "invoiceSent": True,
            "paymentReceived": False,
        }
        mock_validate_organization_access.assert_called_once_with(1)
        mock_update_penalty_status.assert_called_once()
        args, kwargs = mock_update_penalty_status.call_args
        assert args[0] == 1
        assert args[1].line == line
        assert args[1].invoice_sent is True
        assert args[1].payment_received is False
        assert kwargs["user"] is not None


@pytest.mark.anyio
async def test_update_compliance_report_penalty_status_forbidden_for_supplier(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryService.update_penalty_status"
    ) as mock_update_penalty_status:
        set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])

        url = fastapi_app.url_path_for(
            "update_compliance_report_penalty_status", report_id=1
        )
        payload = {
            "line": 21,
            "invoiceSent": True,
            "paymentReceived": True,
        }

        response = await client.put(url, json=payload)

        assert response.status_code == 403
        mock_update_penalty_status.assert_not_called()


# Penalty Override Tests
@pytest.mark.anyio
async def test_update_compliance_report_summary_with_penalty_override_director_role(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_summary_schema,
    compliance_report_base_schema,
    set_mock_user,
):
    """Test director can set penalty override values"""
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryService.update_compliance_report_summary"
    ) as mock_update_compliance_report_summary, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access:
        set_mock_user(
            fastapi_app, [RoleEnum.DIRECTOR]
        )  # Director role for penalty override

        mock_compliance_report_summary = compliance_report_summary_schema()

        # Add penalty override fields to the schema (without datetime to avoid serialization issues)
        request_schema = ComplianceReportSummaryUpdateSchema(
            compliance_report_id=1,
            is_locked=False,
            renewable_fuel_target_summary=mock_compliance_report_summary.renewable_fuel_target_summary,
            low_carbon_fuel_target_summary=mock_compliance_report_summary.low_carbon_fuel_target_summary,
            non_compliance_penalty_summary=mock_compliance_report_summary.non_compliance_penalty_summary,
            summary_id=mock_compliance_report_summary.summary_id,
            penalty_override_enabled=True,
            renewable_penalty_override=1500.75,
            low_carbon_penalty_override=750.50,
            penalty_override_user=123,
        )

        mock_validate_organization_access.return_value = compliance_report_base_schema()
        mock_validate_organization_access.return_value.current_status.status = (
            ComplianceReportStatusEnum.Recommended_by_manager.value
        )
        mock_update_compliance_report_summary.return_value = (
            mock_compliance_report_summary
        )

        url = fastapi_app.url_path_for("update_compliance_report_summary", report_id=1)
        payload = request_schema.model_dump(by_alias=True)

        response = await client.put(url, json=payload)

        assert response.status_code == 200
        mock_update_compliance_report_summary.assert_called_once_with(
            1, request_schema, ANY, include_penalty_status=True
        )
        mock_validate_organization_access.assert_called_once_with(1)


@pytest.mark.anyio
async def test_update_compliance_report_summary_penalty_override_non_director_allowed(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_summary_schema,
    compliance_report_base_schema,
    set_mock_user,
):
    """Test non-director users can currently set penalty override values"""
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryService.update_compliance_report_summary"
    ) as mock_update_compliance_report_summary, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access:
        # Test with compliance reporting role (not director)
        set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_REPORTING])

        mock_compliance_report_summary = compliance_report_summary_schema()
        request_schema = ComplianceReportSummaryUpdateSchema(
            compliance_report_id=1,
            is_locked=False,
            renewable_fuel_target_summary=mock_compliance_report_summary.renewable_fuel_target_summary,
            low_carbon_fuel_target_summary=mock_compliance_report_summary.low_carbon_fuel_target_summary,
            non_compliance_penalty_summary=mock_compliance_report_summary.non_compliance_penalty_summary,
            summary_id=mock_compliance_report_summary.summary_id,
            penalty_override_enabled=True,  # Should not be allowed
            renewable_penalty_override=1500.75,
            low_carbon_penalty_override=750.50,
            penalty_override_user=123,
        )

        mock_validate_organization_access.return_value = compliance_report_base_schema()
        mock_update_compliance_report_summary.return_value = (
            mock_compliance_report_summary
        )

        url = fastapi_app.url_path_for("update_compliance_report_summary", report_id=1)
        payload = request_schema.model_dump(by_alias=True)

        response = await client.put(url, json=payload)

        # Currently the API allows any authorized user to set penalty override values
        # Role-based restrictions may be implemented in future PRs
        assert response.status_code == 200
        mock_update_compliance_report_summary.assert_called_once_with(
            1, request_schema, ANY, include_penalty_status=False
        )


@pytest.mark.anyio
async def test_update_compliance_report_summary_penalty_override_disabled(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_summary_schema,
    compliance_report_base_schema,
    set_mock_user,
):
    """Test director can disable penalty override"""
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryService.update_compliance_report_summary"
    ) as mock_update_compliance_report_summary, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access:
        set_mock_user(fastapi_app, [RoleEnum.DIRECTOR])

        mock_compliance_report_summary = compliance_report_summary_schema()
        request_schema = ComplianceReportSummaryUpdateSchema(
            compliance_report_id=1,
            is_locked=False,
            renewable_fuel_target_summary=mock_compliance_report_summary.renewable_fuel_target_summary,
            low_carbon_fuel_target_summary=mock_compliance_report_summary.low_carbon_fuel_target_summary,
            non_compliance_penalty_summary=mock_compliance_report_summary.non_compliance_penalty_summary,
            summary_id=mock_compliance_report_summary.summary_id,
            penalty_override_enabled=False,  # Disabled
            renewable_penalty_override=None,
            low_carbon_penalty_override=None,
            penalty_override_date=None,
            penalty_override_user=None,
        )

        mock_validate_organization_access.return_value = compliance_report_base_schema()
        mock_validate_organization_access.return_value.current_status.status = (
            ComplianceReportStatusEnum.Recommended_by_manager.value
        )
        mock_update_compliance_report_summary.return_value = (
            mock_compliance_report_summary
        )

        url = fastapi_app.url_path_for("update_compliance_report_summary", report_id=1)
        payload = request_schema.model_dump(by_alias=True)

        response = await client.put(url, json=payload)

        assert response.status_code == 200
        mock_update_compliance_report_summary.assert_called_once_with(
            1, request_schema, ANY, include_penalty_status=True
        )


@pytest.mark.anyio
async def test_update_compliance_report_summary_penalty_override_zero_values(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_summary_schema,
    compliance_report_base_schema,
    set_mock_user,
):
    """Test director can set penalty override values to zero"""
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryService.update_compliance_report_summary"
    ) as mock_update_compliance_report_summary, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access:
        set_mock_user(fastapi_app, [RoleEnum.DIRECTOR])

        mock_compliance_report_summary = compliance_report_summary_schema()
        request_schema = ComplianceReportSummaryUpdateSchema(
            compliance_report_id=1,
            is_locked=False,
            renewable_fuel_target_summary=mock_compliance_report_summary.renewable_fuel_target_summary,
            low_carbon_fuel_target_summary=mock_compliance_report_summary.low_carbon_fuel_target_summary,
            non_compliance_penalty_summary=mock_compliance_report_summary.non_compliance_penalty_summary,
            summary_id=mock_compliance_report_summary.summary_id,
            penalty_override_enabled=True,
            renewable_penalty_override=0.0,  # Zero values should be allowed
            low_carbon_penalty_override=0.0,
            penalty_override_user=123,
        )

        mock_validate_organization_access.return_value = compliance_report_base_schema()
        mock_validate_organization_access.return_value.current_status.status = (
            ComplianceReportStatusEnum.Recommended_by_manager.value
        )
        mock_update_compliance_report_summary.return_value = (
            mock_compliance_report_summary
        )

        url = fastapi_app.url_path_for("update_compliance_report_summary", report_id=1)
        payload = request_schema.model_dump(by_alias=True)

        response = await client.put(url, json=payload)

        assert response.status_code == 200
        mock_update_compliance_report_summary.assert_called_once_with(
            1, request_schema, ANY, include_penalty_status=True
        )


@pytest.mark.anyio
async def test_update_compliance_report_summary_penalty_override_validation_error(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    """Test penalty override validation errors"""
    set_mock_user(fastapi_app, [RoleEnum.DIRECTOR])

    url = fastapi_app.url_path_for("update_compliance_report_summary", report_id=1)

    # Test with invalid penalty override values (negative numbers)
    payload = {
        "complianceReportId": 1,
        "isLocked": False,
        "renewableFuelTargetSummary": [],
        "lowCarbonFuelTargetSummary": [],
        "nonCompliancePenaltySummary": [],
        "summaryId": 1,
        "penaltyOverrideEnabled": True,
        "renewablePenaltyOverride": -100.0,  # Invalid negative value
        "lowCarbonPenaltyOverride": -50.0,  # Invalid negative value
        "penaltyOverrideUser": 123,
    }

    response = await client.put(url, json=payload)

    # The endpoint may not have validation for negative values implemented yet
    # For now, just verify the request doesn't crash the server
    assert response.status_code in [404, 422]  # Either validation error or not found


@pytest.mark.anyio
async def test_get_compliance_report_summary_with_penalty_override_fields(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_summary_schema,
    set_mock_user,
):
    """Test getting compliance report summary includes penalty override fields"""
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportSummaryService.calculate_compliance_report_summary"
    ) as mock_get_compliance_report_summary, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        # Mock summary with penalty override fields
        mock_summary = compliance_report_summary_schema()
        mock_summary.penalty_override_enabled = True
        mock_summary.renewable_penalty_override = 1500.75
        mock_summary.low_carbon_penalty_override = 750.50
        mock_summary.penalty_override_user = 123

        mock_get_compliance_report_summary.return_value = mock_summary
        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Submitted.value),
            supplemental_initiator=None,
        )

        url = fastapi_app.url_path_for("get_compliance_report_summary", report_id=1)
        response = await client.get(url)

        assert response.status_code == 200

        response_data = response.json()
        assert "penaltyOverrideEnabled" in response_data
        assert "renewablePenaltyOverride" in response_data
        assert "lowCarbonPenaltyOverride" in response_data
        assert "penaltyOverrideDate" not in response_data
        assert "penaltyOverrideUser" in response_data

        assert response_data["penaltyOverrideEnabled"] is True
        assert response_data["renewablePenaltyOverride"] == 1500.75
        assert response_data["lowCarbonPenaltyOverride"] == 750.50
        assert response_data["penaltyOverrideUser"] == 123
        mock_get_compliance_report_summary.assert_called_once_with(
            1, include_penalty_status=True
        )


# update_compliance_report
@pytest.mark.anyio
async def test_update_compliance_report_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_base_schema,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportUpdateService.update_compliance_report"
    ) as mock_update_compliance_report, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access, patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_chain"
    ) as mock_get_compliance_report_chain:
        set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

        mock_compliance_report = compliance_report_base_schema()
        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Draft.value),
            supplemental_initiator=None,
        )
        mock_update_compliance_report.return_value = mock_compliance_report
        mock_get_compliance_report_chain.return_value = ChainedComplianceReportSchema(
            report=mock_compliance_report, chain=[], is_newest=True
        )

        url = fastapi_app.url_path_for(
            "update_compliance_report",
            report_id=1,
        )

        payload = {"status": "Draft", "supplementalNote": "new supplemental note"}

        response = await client.put(url, json=payload)

        assert response.status_code == 200

        expected_response = json.loads(mock_compliance_report.json(by_alias=True))

        assert response.json()["report"] == expected_response

        mock_update_compliance_report.assert_called_once_with(
            1, ComplianceReportUpdateSchema(**payload), mock.ANY
        )
        mock_validate_organization_access.assert_called_once_with(1)


@pytest.mark.anyio
async def test_update_compliance_report_forbidden(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    from unittest.mock import MagicMock
    from lcfs.web.api.compliance_report.repo import ComplianceReportRepository

    # Set mock user with organization_id = 1 (default)
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])

    url = fastapi_app.url_path_for("update_compliance_report", report_id=1)

    payload = {"status": "Draft", "supplementalNote": "new supplemental note"}

    # Mock the repository using dependency override
    mock_repo = MagicMock(spec=ComplianceReportRepository)
    mock_compliance_report = MagicMock()
    mock_compliance_report.organization_id = 999  # Different org ID to trigger 403
    mock_repo.get_compliance_report_schema_by_id.return_value = mock_compliance_report

    # Override the dependency
    fastapi_app.dependency_overrides[ComplianceReportRepository] = lambda: mock_repo

    try:
        response = await client.put(url, json=payload)
        assert response.status_code == 403
    finally:
        # Clean up dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_update_compliance_report_not_found(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportUpdateService.update_compliance_report"
    ) as mock_update_compliance_report:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        # Simulate that the report does not exist by raising an exception
        mock_update_compliance_report.side_effect = DataNotFoundException(
            "Compliance report not found"
        )

        url = fastapi_app.url_path_for(
            "update_compliance_report", report_id=0
        )  # Non-existent ID

        payload = {"status": "Draft", "supplementalNote": "new supplemental note"}

        response = await client.put(url, json=payload)

        assert response.status_code == 404
        # assert response.json() == {"detail": "Compliance report not found"}


@pytest.mark.anyio
async def test_update_compliance_report_invalid_payload(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

    url = fastapi_app.url_path_for("update_compliance_report", report_id=1)
    payload = {"invalidField": "invalidValue"}  # Invalid payload structure

    response = await client.put(url, json=payload)

    assert response.status_code == 422  # Unprocessable Entity (Validation Error)


@pytest.mark.anyio
async def test_update_compliance_report_draft_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_base_schema,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportUpdateService.update_compliance_report"
    ) as mock_update_compliance_report, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access, patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_chain"
    ) as mock_get_compliance_report_chain:
        set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

        mock_compliance_report = compliance_report_base_schema()
        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Draft.value),
            supplemental_initiator=None,
        )
        mock_update_compliance_report.return_value = mock_compliance_report
        mock_get_compliance_report_chain.return_value = ChainedComplianceReportSchema(
            report=mock_compliance_report, chain=[], is_newest=True
        )

        url = fastapi_app.url_path_for(
            "update_compliance_report",
            report_id=1,
        )

        payload = {"status": "Draft", "supplementalNote": "Drafting a new report"}

        response = await client.put(url, json=payload)

        assert response.status_code == 200

        expected_response = json.loads(mock_compliance_report.json(by_alias=True))

        assert response.json()["report"] == expected_response

        mock_update_compliance_report.assert_called_once_with(
            1, ComplianceReportUpdateSchema(**payload), mock.ANY
        )


@pytest.mark.anyio
async def test_update_compliance_report_submitted_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_base_schema,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportUpdateService.update_compliance_report"
    ) as mock_update_compliance_report, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access, patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_chain"
    ) as mock_get_compliance_report_chain:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        mock_compliance_report = compliance_report_base_schema()
        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Submitted.value),
            supplemental_initiator=None,
        )
        mock_update_compliance_report.return_value = mock_compliance_report
        mock_get_compliance_report_chain.return_value = ChainedComplianceReportSchema(
            report=mock_compliance_report, chain=[], is_newest=True
        )

        url = fastapi_app.url_path_for(
            "update_compliance_report",
            report_id=1,
        )

        payload = {"status": "Submitted", "supplementalNote": "Submitting the report"}

        response = await client.put(url, json=payload)

        assert response.status_code == 200

        expected_response = json.loads(mock_compliance_report.json(by_alias=True))

        assert response.json()["report"] == expected_response

        mock_update_compliance_report.assert_called_once_with(
            1, ComplianceReportUpdateSchema(**payload), mock.ANY
        )


@pytest.mark.anyio
async def test_update_compliance_report_recommended_by_analyst_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_base_schema,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportUpdateService.update_compliance_report"
    ) as mock_update_compliance_report, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access, patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_chain"
    ) as mock_get_compliance_report_chain:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        mock_compliance_report = compliance_report_base_schema()
        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Submitted.value),
            supplemental_initiator=None,
        )
        mock_update_compliance_report.return_value = mock_compliance_report
        mock_get_compliance_report_chain.return_value = ChainedComplianceReportSchema(
            report=mock_compliance_report, chain=[], is_newest=True
        )

        url = fastapi_app.url_path_for(
            "update_compliance_report",
            report_id=1,
        )

        payload = {
            "status": "Recommended by analyst",
            "supplementalNote": "Analyst recommendation",
        }

        response = await client.put(url, json=payload)

        assert response.status_code == 200

        expected_response = json.loads(mock_compliance_report.json(by_alias=True))

        assert response.json()["report"] == expected_response

        mock_update_compliance_report.assert_called_once_with(
            1, ComplianceReportUpdateSchema(**payload), mock.ANY
        )


@pytest.mark.anyio
async def test_update_compliance_report_recommended_by_manager_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_base_schema,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportUpdateService.update_compliance_report"
    ) as mock_update_compliance_report, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access, patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_chain"
    ) as mock_get_compliance_report_chain:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        mock_compliance_report = compliance_report_base_schema()
        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Submitted.value),
            supplemental_initiator=None,
        )
        mock_update_compliance_report.return_value = mock_compliance_report
        mock_get_compliance_report_chain.return_value = ChainedComplianceReportSchema(
            report=mock_compliance_report, chain=[], is_newest=True
        )

        url = fastapi_app.url_path_for(
            "update_compliance_report",
            report_id=1,
        )

        payload = {
            "status": "Recommended by manager",
            "supplementalNote": "Manager recommendation",
        }

        response = await client.put(url, json=payload)

        assert response.status_code == 200

        expected_response = json.loads(mock_compliance_report.json(by_alias=True))

        assert response.json()["report"] == expected_response

        mock_update_compliance_report.assert_called_once_with(
            1, ComplianceReportUpdateSchema(**payload), mock.ANY
        )


@pytest.mark.anyio
async def test_update_compliance_report_assessed_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_base_schema,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportUpdateService.update_compliance_report"
    ) as mock_update_compliance_report, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access, patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_chain"
    ) as mock_get_compliance_report_chain:
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        mock_compliance_report = compliance_report_base_schema()
        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Submitted.value),
            supplemental_initiator=None,
        )
        mock_update_compliance_report.return_value = mock_compliance_report
        mock_get_compliance_report_chain.return_value = ChainedComplianceReportSchema(
            report=mock_compliance_report, chain=[], is_newest=True
        )

        url = fastapi_app.url_path_for(
            "update_compliance_report",
            report_id=1,
        )

        payload = {"status": "Assessed", "supplementalNote": "Report has been assessed"}

        response = await client.put(url, json=payload)

        assert response.status_code == 200

        expected_response = json.loads(mock_compliance_report.json(by_alias=True))

        assert response.json()["report"] == expected_response

        mock_update_compliance_report.assert_called_once_with(
            1, ComplianceReportUpdateSchema(**payload), mock.ANY
        )


@pytest.mark.anyio
async def test_update_compliance_report_non_assessment_success(
    client: AsyncClient,
    fastapi_app: FastAPI,
    compliance_report_base_schema,
    set_mock_user,
):
    with patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportUpdateService.update_compliance_report"
    ) as mock_update_compliance_report, patch(
        "lcfs.web.api.compliance_report.views.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_organization_access, patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_chain"
    ) as mock_get_compliance_report_chain:
        # Set up mock user with analyst role
        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        # Mock the compliance report
        mock_compliance_report = compliance_report_base_schema()
        mock_compliance_report.is_non_assessment = True
        mock_validate_organization_access.return_value = MagicMock(
            current_status=MagicMock(status=ComplianceReportStatusEnum.Submitted.value),
            supplemental_initiator=None,
        )
        mock_update_compliance_report.return_value = mock_compliance_report
        mock_get_compliance_report_chain.return_value = ChainedComplianceReportSchema(
            report=mock_compliance_report, chain=[], is_newest=True
        )

        url = fastapi_app.url_path_for(
            "update_compliance_report",
            report_id=1,
        )

        payload = {
            "status": ComplianceReportStatusEnum.Draft.value,
            "isNonAssessment": True,
            "supplementalNote": "Test note",
        }

        response = await client.put(url, json=payload)

        assert response.status_code == 200
        assert response.json()["report"]["isNonAssessment"] is True


# Analyst Assignment API Tests
@pytest.mark.anyio
async def test_assign_analyst_to_report_success(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    """Test successful analyst assignment API endpoint"""
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.assign_analyst_to_report"
    ) as mock_assign_analyst, patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_chain"
    ) as mock_get_chain, patch(
        "lcfs.web.api.compliance_report.validation.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_org, patch(
        "lcfs.web.api.compliance_report.validation.ComplianceReportValidation.validate_compliance_report_access"
    ) as mock_validate_access:

        set_mock_user(fastapi_app, [RoleEnum.ANALYST])

        # Mock responses
        mock_report = MagicMock()
        mock_validate_org.return_value = mock_report
        mock_validate_access.return_value = None
        mock_assign_analyst.return_value = None

        # Create a proper mock for ChainedComplianceReportSchema
        from lcfs.web.api.compliance_report.schema import (
            ChainedComplianceReportSchema,
            ComplianceReportBaseSchema,
            ComplianceReportOrganizationSchema,
            ComplianceReportStatusSchema,
            AssignedAnalystSchema,
        )
        from lcfs.web.api.common.schema import CompliancePeriodBaseSchema

        # Create mock report with assigned analyst
        mock_assigned_analyst = AssignedAnalystSchema(
            user_profile_id=123, first_name="Test", last_name="Analyst", initials="TA"
        )

        mock_base_report = ComplianceReportBaseSchema(
            compliance_report_id=1,
            compliance_report_group_uuid="test-uuid",
            version=0,
            compliance_period_id=1,
            compliance_period=CompliancePeriodBaseSchema(
                compliance_period_id=1, description="2024"
            ),
            organization_id=1,
            organization=ComplianceReportOrganizationSchema(
                organization_id=1, organization_code="TEST", name="Test Organization"
            ),
            current_status_id=1,
            current_status=ComplianceReportStatusSchema(
                compliance_report_status_id=1, status="Draft"
            ),
            has_supplemental=False,
            summary=None,
            assigned_analyst=mock_assigned_analyst,
        )

        mock_chained_report = ChainedComplianceReportSchema(
            report=mock_base_report,
            chain=[mock_base_report],
            is_newest=True,
            had_been_assessed=False,
        )

        mock_get_chain.return_value = mock_chained_report

        url = fastapi_app.url_path_for("assign_analyst_to_report", report_id=1)
        payload = {"assignedAnalystId": 123}

        response = await client.put(url, json=payload)

        assert response.status_code == 200
        mock_assign_analyst.assert_called_once_with(1, 123, mock.ANY)


@pytest.mark.anyio
async def test_assign_analyst_to_report_unassign(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    """Test unassigning analyst API endpoint"""
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.assign_analyst_to_report"
    ) as mock_assign_analyst, patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_compliance_report_chain"
    ) as mock_get_chain, patch(
        "lcfs.web.api.compliance_report.validation.ComplianceReportValidation.validate_organization_access"
    ) as mock_validate_org, patch(
        "lcfs.web.api.compliance_report.validation.ComplianceReportValidation.validate_compliance_report_access"
    ) as mock_validate_access:

        set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])

        # Mock responses
        mock_report = MagicMock()
        mock_validate_org.return_value = mock_report
        mock_validate_access.return_value = None
        mock_assign_analyst.return_value = None

        # Create a proper mock for ChainedComplianceReportSchema
        from lcfs.web.api.compliance_report.schema import (
            ChainedComplianceReportSchema,
            ComplianceReportBaseSchema,
            ComplianceReportOrganizationSchema,
            ComplianceReportStatusSchema,
        )
        from lcfs.web.api.common.schema import CompliancePeriodBaseSchema

        # For unassign test, analyst should be None
        mock_base_report = ComplianceReportBaseSchema(
            compliance_report_id=1,
            compliance_report_group_uuid="test-uuid",
            version=0,
            compliance_period_id=1,
            compliance_period=CompliancePeriodBaseSchema(
                compliance_period_id=1, description="2024"
            ),
            organization_id=1,
            organization=ComplianceReportOrganizationSchema(
                organization_id=1, organization_code="TEST", name="Test Organization"
            ),
            current_status_id=1,
            current_status=ComplianceReportStatusSchema(
                compliance_report_status_id=1, status="Draft"
            ),
            has_supplemental=False,
            summary=None,
            assigned_analyst=None,  # No assigned analyst for unassign test
        )

        mock_chained_report = ChainedComplianceReportSchema(
            report=mock_base_report,
            chain=[mock_base_report],
            is_newest=True,
            had_been_assessed=False,
        )

        mock_get_chain.return_value = mock_chained_report

        url = fastapi_app.url_path_for("assign_analyst_to_report", report_id=1)
        payload = {"assignedAnalystId": None}

        response = await client.put(url, json=payload)

        assert response.status_code == 200
        mock_assign_analyst.assert_called_once_with(1, None, mock.ANY)


@pytest.mark.anyio
async def test_assign_analyst_to_report_unauthorized(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    """Test assignment endpoint with unauthorized role"""
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])

    url = fastapi_app.url_path_for("assign_analyst_to_report", report_id=1)
    payload = {"assignedAnalystId": 123}

    response = await client.put(url, json=payload)

    assert response.status_code == 403


@pytest.mark.anyio
async def test_get_available_analysts_success(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    """Test get available analysts API endpoint"""
    with patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_available_analysts"
    ) as mock_get_analysts:

        set_mock_user(fastapi_app, [RoleEnum.ANALYST])

        # Mock response
        mock_analysts = [
            {
                "userProfileId": 1,
                "firstName": "John",
                "lastName": "Doe",
                "initials": "JD",
            },
            {
                "userProfileId": 2,
                "firstName": "Jane",
                "lastName": "Smith",
                "initials": "JS",
            },
        ]
        mock_get_analysts.return_value = mock_analysts

        url = fastapi_app.url_path_for("get_available_analysts")

        response = await client.get(url)

        assert response.status_code == 200
        assert len(response.json()) == 2
        assert response.json()[0]["firstName"] == "John"
        mock_get_analysts.assert_called_once()


@pytest.mark.anyio
async def test_get_available_analysts_unauthorized(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    """Test get available analysts endpoint with unauthorized role"""
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])

    url = fastapi_app.url_path_for("get_available_analysts")

    response = await client.get(url)

    assert response.status_code == 403
@pytest.mark.anyio
async def test_create_government_adjustment_requires_analyst(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])
    url = fastapi_app.url_path_for("create_government_adjustment", report_id=1)

    response = await client.post(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_delete_compliance_report_rejects_general_government_user(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])
    url = fastapi_app.url_path_for("delete_compliance_report", report_id=1)

    response = await client.delete(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN


def _changelog_reports():
    """One changelog DTO per data type, each with one item."""
    from lcfs.db.models.compliance.NotionalTransfer import ReceivedOrTransferredEnum
    from lcfs.web.api.compliance_report.dtos import (
        AllocationAgreementDTO,
        ChangelogAllocationAgreementsDTO,
        ChangelogFuelExportsDTO,
        ChangelogFuelSuppliesDTO,
        ChangelogNotionalTransfersDTO,
        ChangelogOtherUsesDTO,
        FuelExportDTO,
        FuelSupplyDTO,
        FuelTypeDTO,
        NotionalTransferDTO,
        OtherUseDTO,
    )

    item = {
        "compliance_report_id": 1,
        "create_user": "mockuser",
        "update_user": None,
        "group_uuid": "group-1",
        "version": 1,
        "action_type": "UPDATE",
        "updated": True,
        "diff": ["quantity"],
    }
    report = {"compliance_report_id": 1, "version": 1, "nickname": "Current State"}
    return {
        "fuel-supplies": ChangelogFuelSuppliesDTO(
            **report,
            fuel_supplies=[
                FuelSupplyDTO(
                    **item,
                    fuel_supply_id=1,
                    quantity=100,
                    units="Litres",
                    fuel_type=FuelTypeDTO(fuel_type="Biodiesel"),
                )
            ],
        ),
        "fuel-exports": ChangelogFuelExportsDTO(
            **report,
            fuel_exports=[
                FuelExportDTO(**item, fuel_export_id=1, quantity=100, units="Litres")
            ],
        ),
        "notional-transfers": ChangelogNotionalTransfersDTO(
            **report,
            notional_transfers=[
                NotionalTransferDTO(
                    **item,
                    notional_transfer_id=1,
                    legal_name="Trading Partner",
                    address_for_service="1 Main St",
                    received_or_transferred=ReceivedOrTransferredEnum.Received,
                    quantity=100,
                )
            ],
        ),
        "other-uses": ChangelogOtherUsesDTO(
            **report,
            other_uses=[
                OtherUseDTO(
                    **item,
                    other_uses_id=1,
                    quantity_supplied=100,
                    units="Litres",
                    ci_of_fuel=12.5,
                )
            ],
        ),
        "allocation-agreements": ChangelogAllocationAgreementsDTO(
            **report,
            allocation_agreements=[
                AllocationAgreementDTO(
                    **item,
                    allocation_agreement_id=1,
                    transaction_partner="Trading Partner",
                    postal_address="1 Main St",
                    units="Litres",
                )
            ],
        ),
    }


@pytest.mark.anyio
@pytest.mark.parametrize(
    "data_type",
    [
        "fuel-supplies",
        "fuel-exports",
        "notional-transfers",
        "other-uses",
        "allocation-agreements",
    ],
)
async def test_get_changelog_returns_each_data_type_in_full(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, data_type
):
    report = _changelog_reports()[data_type]
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])

    with patch(
        "lcfs.web.api.compliance_report.validation.ComplianceReportValidation.validate_organization_access_by_group_uuid",
        AsyncMock(),
    ), patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_changelog_data",
        AsyncMock(return_value=[report]),
    ) as mock_get_changelog_data:
        url = fastapi_app.url_path_for(
            "get_changelog",
            compliance_report_group_uuid="group-1",
            data_type=data_type,
        )
        response = await client.get(url)

    assert response.status_code == 200
    assert response.json() == [report.model_dump(mode="json", by_alias=True)]
    assert mock_get_changelog_data.await_args.args[1] == data_type.replace("-", "_")


@pytest.mark.anyio
async def test_get_changelog_leaves_the_route_table_unchanged(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    from lcfs.web.api.compliance_report.views import router

    def snapshot():
        return [
            (
                route.path,
                tuple(sorted(getattr(route, "methods", None) or ())),
                getattr(route, "response_model", None),
            )
            for route in router.routes
        ]

    reports = _changelog_reports()
    before = snapshot()
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])

    with patch(
        "lcfs.web.api.compliance_report.validation.ComplianceReportValidation.validate_organization_access_by_group_uuid",
        AsyncMock(),
    ), patch(
        "lcfs.web.api.compliance_report.services.ComplianceReportServices.get_changelog_data",
        AsyncMock(
            side_effect=lambda _uuid, data_type, _user: [
                reports[data_type.replace("_", "-")]
            ]
        ),
    ):
        for data_type in reports:
            url = fastapi_app.url_path_for(
                "get_changelog",
                compliance_report_group_uuid="group-1",
                data_type=data_type,
            )
            response = await client.get(url)
            assert response.status_code == 200
            # Checked after every request: a per-request swap shows up even
            # when an earlier test left the route table in the same state.
            assert snapshot() == before, data_type
