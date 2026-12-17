import pytest
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy import select

from lcfs.db.models.compliance import (
    CompliancePeriod,
    ComplianceReport,
    ComplianceReportListView,
    ComplianceReportStatus,
    ComplianceReportHistory,
)
from lcfs.db.models.compliance.ComplianceReport import (
    ReportingFrequency,
    compliance_report_document_association,
)
from lcfs.db.models.comment import ComplianceReportInternalComment
from lcfs.db.models.comment.InternalComment import InternalComment
from lcfs.db.models.document.Document import Document
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.organization.OrganizationType import OrganizationType
from lcfs.db.models.organization.OrganizationTypeAssociation import OrganizationTypeAssociation
from lcfs.db.models.user import UserProfile
from lcfs.web.api.base import (
    FilterModel,
    PaginationRequestSchema,
    SortOrder,
)
from lcfs.web.api.compliance_report.repo import _pagination_for_report_viewer
from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.compliance_report.schema import ComplianceReportBaseSchema
from lcfs.web.api.compliance_report.schema import (
    ComplianceReportViewSchema,
)
from lcfs.web.exception.exceptions import DatabaseException
from lcfs.web.api.compliance_report.repo import ComplianceReportRepository
from lcfs.web.api.dashboard.repo import DashboardRepository


# Fixtures
@pytest.mark.anyio
async def test_history_repository_appends_repeated_status_events():
    db = AsyncMock()
    db.add = MagicMock()
    repo = ComplianceReportRepository(db=db)
    report = SimpleNamespace(compliance_report_id=10, current_status_id=2)
    original = SimpleNamespace(user_profile_id=1, first_name="First", last_name="User")
    returning = SimpleNamespace(user_profile_id=2, first_name="Second", last_name="User")

    first = await repo.add_compliance_report_history(report, original)
    second = await repo.add_compliance_report_history(report, returning, is_return=True)

    assert first is not second
    assert (first.user_profile_id, first.display_name) == (1, "First User")
    assert (second.user_profile_id, second.display_name) == (2, "Second User")
    assert first.is_return is False
    assert second.is_return is True
    assert db.add.call_count == 2
    assert db.flush.await_count == 2


def test_supplier_report_pagination_drops_hidden_analyst_filters_and_sorts():
    pagination = PaginationRequestSchema(
        page=1,
        size=10,
        sort_orders=[
            SortOrder(field="assignedAnalyst", direction="asc"),
            SortOrder(field="updateDate", direction="desc"),
        ],
        filters=[
            FilterModel(field="assignedAnalystFirstName", filter="Alex"),
            FilterModel(field="assignedAnalyst", filter="AZ"),
            FilterModel(field="reportStatus", filter="Submitted"),
        ],
    )

    supplier_pagination = _pagination_for_report_viewer(pagination, is_supplier=True)
    government_pagination = _pagination_for_report_viewer(
        pagination, is_supplier=False
    )

    assert [item.field for item in supplier_pagination.filters] == ["report_status"]
    assert [item.field for item in supplier_pagination.sort_orders] == ["update_date"]
    assert len(pagination.filters) == 3
    assert government_pagination is pagination


@pytest.fixture
async def users(dbsession):
    users = [
        UserProfile(user_profile_id=998, keycloak_username="user998", is_active=True),
        UserProfile(user_profile_id=999, keycloak_username="user999", is_active=True),
    ]

    dbsession.add_all(users)
    await dbsession.commit()
    for user in users:
        await dbsession.refresh(user)
    return users


@pytest.fixture
async def compliance_report_statuses(dbsession):
    statuses = [
        ComplianceReportStatus(compliance_report_status_id=997, status="Assessed"),
        ComplianceReportStatus(compliance_report_status_id=998, status="Draft"),
        ComplianceReportStatus(
            compliance_report_status_id=999, status="Recommended_by_analyst"
        ),
    ]
    dbsession.add_all(statuses)
    await dbsession.commit()
    for status in statuses:
        await dbsession.refresh(status)
    return statuses


# Tests
@pytest.mark.anyio
async def test_get_all_compliance_periods(compliance_report_repo, compliance_periods):

    periods = await compliance_report_repo.get_all_compliance_periods()
    assert (
        next(
            (
                period
                for period in periods
                if period.description == compliance_periods[0].description
            ),
            False,
        )
        == compliance_periods[0]
    )


@pytest.mark.anyio
async def test_get_organizations_missing_report_uses_submitted_history(
    dbsession,
    compliance_report_repo,
    compliance_reports,
    compliance_periods,
    compliance_report_statuses,
    organizations,
):
    submitted_status = ComplianceReportStatus(
        compliance_report_status_id=996,
        status=ComplianceReportStatusEnum.Submitted,
    )
    compliance_periods[0].display_order = 10000
    compliance_periods[0].description = "2023"
    compliance_periods[1].display_order = 10002
    compliance_periods[1].description = "2025"
    intervening_period = CompliancePeriod(
        compliance_period_id=997, description="2024", display_order=10001
    )
    future_period = CompliancePeriod(
        compliance_period_id=996, description="2026", display_order=10003
    )
    previous_report = compliance_reports[0]
    previous_supplemental = ComplianceReport(
        compliance_report_id=993,
        compliance_period_id=compliance_periods[0].compliance_period_id,
        organization_id=organizations[0].organization_id,
        nickname="draft supplemental",
        reporting_frequency=ReportingFrequency.ANNUAL,
        current_status_id=submitted_status.compliance_report_status_id,
        compliance_report_group_uuid=previous_report.compliance_report_group_uuid,
        version=2,
    )
    current_draft = ComplianceReport(
        compliance_report_id=992,
        compliance_period_id=compliance_periods[1].compliance_period_id,
        organization_id=organizations[0].organization_id,
        nickname="current draft",
        reporting_frequency=ReportingFrequency.ANNUAL,
        current_status_id=compliance_report_statuses[1].compliance_report_status_id,
        compliance_report_group_uuid=str(uuid.uuid4()),
        version=1,
    )
    future_report = ComplianceReport(
        compliance_report_id=991,
        compliance_period_id=future_period.compliance_period_id,
        organization_id=organizations[0].organization_id,
        nickname="future submitted",
        reporting_frequency=ReportingFrequency.ANNUAL,
        current_status_id=submitted_status.compliance_report_status_id,
        compliance_report_group_uuid=str(uuid.uuid4()),
        version=1,
    )
    future_only_report = ComplianceReport(
        compliance_report_id=990,
        compliance_period_id=future_period.compliance_period_id,
        organization_id=organizations[1].organization_id,
        nickname="future only",
        reporting_frequency=ReportingFrequency.ANNUAL,
        current_status_id=submitted_status.compliance_report_status_id,
        compliance_report_group_uuid=str(uuid.uuid4()),
        version=1,
    )
    dbsession.add_all(
        [
            submitted_status,
            intervening_period,
            future_period,
            previous_supplemental,
            current_draft,
            future_report,
            future_only_report,
        ]
    )
    await dbsession.flush()
    dbsession.add(
        ComplianceReportHistory(
            compliance_report_id=previous_report.compliance_report_id,
            status_id=submitted_status.compliance_report_status_id,
        )
    )
    await dbsession.flush()

    pagination = PaginationRequestSchema()
    missing, total = await compliance_report_repo.get_organizations_missing_report(
        compliance_periods[1].compliance_period_id,
        pagination,
    )
    assert missing == [] and total == 0

    intervening_period.effective_status = False
    await dbsession.flush()
    previous = await compliance_report_repo.get_previous_active_compliance_period(
        compliance_periods[1].compliance_period_id
    )
    assert previous.compliance_period_id == compliance_periods[0].compliance_period_id
    missing, total = await compliance_report_repo.get_organizations_missing_report(
        compliance_periods[1].compliance_period_id, pagination
    )
    assert total == 1
    assert [row["organization_id"] for row in missing] == [
        organizations[0].organization_id
    ]
    assert (
        await compliance_report_repo.get_previous_active_compliance_period(-1)
        is None
    )
    intervening_period.effective_status = True
    await dbsession.flush()

    missing_intervening, total = await compliance_report_repo.get_organizations_missing_report(
        intervening_period.compliance_period_id, pagination
    )
    assert total == 1
    assert [row["organization_id"] for row in missing_intervening] == [
        organizations[0].organization_id
    ]
    assert [p["description"] for p in missing_intervening[0]["submitted_periods"]] == ["2023", "2026"]

    intervening_report = ComplianceReport(
        compliance_report_id=989,
        compliance_period_id=intervening_period.compliance_period_id,
        organization_id=organizations[0].organization_id,
        reporting_frequency=ReportingFrequency.ANNUAL,
        current_status_id=submitted_status.compliance_report_status_id,
        compliance_report_group_uuid=str(uuid.uuid4()),
        version=1,
    )
    dbsession.add(intervening_report)
    await dbsession.flush()
    missing, total = await compliance_report_repo.get_organizations_missing_report(
        compliance_periods[1].compliance_period_id, pagination
    )
    assert total == 1
    assert [p["description"] for p in missing[0]["submitted_periods"]] == [
        "2023", "2024", "2026"
    ]

    current_submission_history = ComplianceReportHistory(
        compliance_report_id=current_draft.compliance_report_id,
        status_id=submitted_status.compliance_report_status_id,
    )
    dbsession.add(current_submission_history)
    await dbsession.flush()
    no_missing, total = await compliance_report_repo.get_organizations_missing_report(
        compliance_periods[1].compliance_period_id,
        pagination,
    )
    assert no_missing == [] and total == 0

    await dbsession.delete(current_submission_history)
    current_draft.current_status_id = submitted_status.compliance_report_status_id
    await dbsession.flush()
    no_missing_with_current_submitted_status, total = (
        await compliance_report_repo.get_organizations_missing_report(
            compliance_periods[1].compliance_period_id,
            pagination,
        )
    )
    assert no_missing_with_current_submitted_status == [] and total == 0
    history, total = await compliance_report_repo.get_organizations_missing_report(
        None, pagination, organization_id=organizations[0].organization_id
    )
    assert total == 1
    assert [p["description"] for p in history[0]["submitted_periods"]] == [
        "2023", "2024", "2025", "2026"
    ]
    future_only, total = await compliance_report_repo.get_organizations_missing_report(
        None, pagination, organization_id=organizations[1].organization_id
    )
    assert total == 1
    assert [p["description"] for p in future_only[0]["submitted_periods"]] == ["2026"]


@pytest.mark.anyio
async def test_missing_reports_paginate_organizations_before_loading_history(
    dbsession, compliance_report_repo, compliance_periods, compliance_report_statuses
):
    compliance_periods[0].display_order = 10000
    compliance_periods[1].display_order = 10001
    submitted = ComplianceReportStatus(
        compliance_report_status_id=996, status=ComplianceReportStatusEnum.Submitted
    )
    type_a = OrganizationType(
        organization_type_id=996, org_type="test_supplier",
        description="A supplier", display_order=1, is_bceid_user=True,
    )
    type_b = OrganizationType(
        organization_type_id=997, org_type="test_aggregator",
        description="B aggregator", display_order=2, is_bceid_user=True,
    )
    dbsession.add_all([submitted, type_a, type_b])
    for i in range(12):
        org = Organization(
            organization_id=1100 + i,
            organization_code=f"EX{i:02}",
            name=f"Example {i:02}",
            total_balance=0,
            reserved_balance=0,
            count_transfers_in_progress=0,
            organization_type_id=997 if i == 11 else 996,
        )
        dbsession.add(org)
        await dbsession.flush()
        dbsession.add(OrganizationTypeAssociation(
            organization_id=org.organization_id,
            organization_type_id=org.organization_type_id,
        ))
        if i == 1:
            dbsession.add(OrganizationTypeAssociation(
                organization_id=org.organization_id, organization_type_id=997
            ))
        dbsession.add(ComplianceReport(
            compliance_report_id=1100 + i,
            compliance_period_id=compliance_periods[0].compliance_period_id,
            organization_id=org.organization_id,
            reporting_frequency=ReportingFrequency.ANNUAL,
            current_status_id=submitted.compliance_report_status_id,
            compliance_report_group_uuid=str(uuid.uuid4()),
            version=1,
        ))
    await dbsession.flush()
    period_id = compliance_periods[1].compliance_period_id
    first, total = await compliance_report_repo.get_organizations_missing_report(
        period_id, PaginationRequestSchema(page=1, size=10)
    )
    second, second_total = await compliance_report_repo.get_organizations_missing_report(
        period_id, PaginationRequestSchema(page=2, size=10)
    )
    assert total == second_total == 12
    assert len(first) == 10 and len(second) == 2
    assert all(len(org["submitted_periods"]) == 1 for org in first + second)
    assert first[1]["org_type"]["org_type"] == "test_supplier"
    assert [t["org_type"] for t in first[1]["org_types"]] == [
        "test_supplier", "test_aggregator"
    ]
    reverse, _ = await compliance_report_repo.get_organizations_missing_report(
        period_id,
        PaginationRequestSchema(
            page=1, size=1, sort_orders=[SortOrder(field="name", direction="desc")]
        ),
    )
    assert reverse[0]["name"] == "Example 11"
    beyond, beyond_total = await compliance_report_repo.get_organizations_missing_report(
        period_id, PaginationRequestSchema(page=3, size=10)
    )
    assert beyond == [] and beyond_total == 12
    filtered, filtered_total = await compliance_report_repo.get_organizations_missing_report(
        period_id,
        PaginationRequestSchema(
            page=1, size=10,
            filters=[
                FilterModel(
                    field="organizationCode",
                    filter=first[1]["organization_code"].lower(),
                    type="contains",
                )
            ],
            sort_orders=[SortOrder(field="name", direction="desc")],
        ),
        "EXAMPLE",
    )
    assert filtered_total == 1
    assert filtered[0]["name"] == "Example 01"
    type_filtered, type_total = await compliance_report_repo.get_organizations_missing_report(
        period_id,
        PaginationRequestSchema(
            page=1, size=10,
            filters=[FilterModel(field="orgType", filter="test_aggregator", type="equals")],
            sort_orders=[SortOrder(field="orgType", direction="desc")],
        ),
    )
    assert type_total == 2
    assert [org["name"] for org in type_filtered] == ["Example 11", "Example 01"]
    selected, selected_total = await compliance_report_repo.get_organizations_missing_report(
        period_id, PaginationRequestSchema(page=1, size=10), organization_id=1101
    )
    assert selected_total == 1
    assert [org["organization_id"] for org in selected] == [1101]
    missing, missing_total = await compliance_report_repo.get_organizations_missing_report(
        period_id, PaginationRequestSchema(page=1, size=10), organization_id=999999
    )
    assert missing == [] and missing_total == 0


@pytest.mark.anyio
async def test_get_compliance_period_success(
    compliance_report_repo, compliance_periods
):

    period = await compliance_report_repo.get_compliance_period(
        period=compliance_periods[0].description
    )

    assert isinstance(period, CompliancePeriod)
    assert period == compliance_periods[0]


@pytest.mark.anyio
async def test_get_compliance_period_not_found(compliance_report_repo):
    period = await compliance_report_repo.get_compliance_period(period="1000")

    assert period is None


@pytest.mark.anyio
async def test_get_compliance_report_success(
    compliance_report_repo, compliance_reports
):

    report = await compliance_report_repo.get_compliance_report_by_id(
        report_id=compliance_reports[0].compliance_report_id
    )
    assert isinstance(report, ComplianceReport)
    assert report.compliance_report_id == compliance_reports[0].compliance_report_id


@pytest.mark.anyio
async def test_get_compliance_report_not_found(compliance_report_repo):

    report = await compliance_report_repo.get_compliance_report_by_id(report_id=1000)

    assert report is None


@pytest.mark.anyio
@pytest.mark.parametrize("deleted", [False, True])
async def test_get_supporting_document_count_includes_report_chain_documents(
    dbsession,
    compliance_report_repo,
    compliance_reports,
    deleted,
):
    original_report = compliance_reports[0]
    supplemental_report = ComplianceReport(
        compliance_report_id=996,
        compliance_period_id=original_report.compliance_period_id,
        organization_id=original_report.organization_id,
        nickname="supplemental",
        reporting_frequency=original_report.reporting_frequency,
        current_status_id=original_report.current_status_id,
        compliance_report_group_uuid=original_report.compliance_report_group_uuid,
        version=original_report.version + 1,
    )
    document = Document(
        file_key="lcfs-docs/compliance_report/994/supporting.pdf",
        file_name="supporting.pdf",
        file_size=2048,
        mime_type="application/pdf",
        deleted_date=datetime.now(timezone.utc) if deleted else None,
    )
    dbsession.add_all([supplemental_report, document])
    await dbsession.flush()
    await dbsession.execute(
        compliance_report_document_association.insert().values(
            compliance_report_id=original_report.compliance_report_id,
            document_id=document.document_id,
        )
    )
    await dbsession.commit()

    count = await compliance_report_repo.get_supporting_document_count(
        supplemental_report.compliance_report_id
    )

    assert count == (0 if deleted else 1)


@pytest.mark.anyio
async def test_get_compliance_report_status_by_desc_success(
    compliance_report_repo, compliance_report_statuses
):
    status = await compliance_report_repo.get_compliance_report_status_by_desc(
        status="Recommended by analyst"
    )

    assert isinstance(status, ComplianceReportStatus)
    assert status.status == compliance_report_statuses[2].status


@pytest.mark.anyio
async def test_get_compliance_report_status_by_desc_unknown_status(
    compliance_report_repo,
):

    with pytest.raises(DatabaseException):
        await compliance_report_repo.get_compliance_report_status_by_desc(
            status="Not a real status"
        )


@pytest.mark.anyio
async def test_add_compliance_report_success(
    compliance_report_repo,
    compliance_periods,
    organizations,
    compliance_report_statuses,
):

    new_report = ComplianceReport(
        compliance_period_id=compliance_periods[0].compliance_period_id,
        organization_id=organizations[0].organization_id,
        reporting_frequency=ReportingFrequency.ANNUAL,
        current_status_id=compliance_report_statuses[0].compliance_report_status_id,
        compliance_report_group_uuid=str(uuid.uuid4()),
        version=1,
    )

    report = await compliance_report_repo.create_compliance_report(report=new_report)

    assert isinstance(report, ComplianceReportBaseSchema)
    assert report.compliance_period_id == compliance_periods[0].compliance_period_id
    assert report.organization_id == organizations[0].organization_id
    assert (
        report.current_status_id
        == compliance_report_statuses[0].compliance_report_status_id
    )


@pytest.mark.anyio
async def test_add_compliance_report_exception(
    compliance_report_repo,
):

    new_report = ComplianceReport()

    with pytest.raises(DatabaseException):
        await compliance_report_repo.create_compliance_report(report=new_report)


@pytest.mark.anyio
async def test_add_compliance_report_history_success(
    compliance_report_repo,
    users,
    compliance_reports,
):

    history = await compliance_report_repo.add_compliance_report_history(
        report=compliance_reports[0], user=users[0]
    )

    assert isinstance(history, ComplianceReportHistory)
    assert history.compliance_report_id == compliance_reports[0].compliance_report_id
    assert history.user_profile_id == users[0].user_profile_id
    assert history.status_id == compliance_reports[0].current_status_id


@pytest.mark.anyio
async def test_history_preserves_repeated_destination_events(
    compliance_report_repo, users, compliance_reports, dbsession
):
    report = compliance_reports[0]
    first = await compliance_report_repo.add_compliance_report_history(report, users[0])
    first_name = first.display_name
    second = await compliance_report_repo.add_compliance_report_history(
        report, users[1], is_return=True
    )

    assert first.compliance_report_history_id != second.compliance_report_history_id
    assert first.status_id == second.status_id
    await dbsession.refresh(first)
    assert first.display_name == first_name
    assert first.user_profile_id == users[0].user_profile_id
    assert not first.is_return
    assert second.is_return


@pytest.mark.anyio
async def test_add_compliance_report_history_exception(
    compliance_report_repo,
):
    with pytest.raises(DatabaseException):
        await compliance_report_repo.add_compliance_report_history(
            report=None, user=None
        )


@pytest.mark.anyio
async def test_get_reports_paginated_success(
    compliance_report_repo,
    compliance_reports,
):
    pagination = PaginationRequestSchema(
        page=1,
        size=10,
        sort_orders=[],
        filters=[],
    )

    reports, total_count = await compliance_report_repo.get_reports_paginated(
        pagination, UserProfile()
    )

    assert isinstance(reports, list)
    assert len(reports) > 0
    assert isinstance(reports[0], ComplianceReportViewSchema)
    assert total_count >= len(reports)


@pytest.mark.anyio
async def test_get_reports_paginated_sort_by_assigned_analyst(
    compliance_report_repo,
    compliance_reports,
):
    pagination = PaginationRequestSchema(
        page=1,
        size=10,
        sort_orders=[SortOrder(field="assignedAnalyst", direction="asc")],
        filters=[],
    )

    reports, total_count = await compliance_report_repo.get_reports_paginated(
        pagination, UserProfile()
    )

    assert isinstance(reports, list)
    assert len(reports) > 0
    assert isinstance(reports[0], ComplianceReportViewSchema)
    assert total_count >= len(reports)


@pytest.mark.anyio
async def test_get_reports_paginated_excludes_analyst_adjustment_for_supplier(
    compliance_report_repo, monkeypatch
):
    pagination = PaginationRequestSchema(
        page=1,
        size=10,
        sort_orders=[],
        filters=[],
    )
    supplier_user = SimpleNamespace(role_names=[RoleEnum.SUPPLIER], organization_id=1)

    latest_visible_query = AsyncMock(return_value=select(ComplianceReportListView))
    monkeypatch.setattr(
        compliance_report_repo,
        "get_latest_visible_reports_query",
        latest_visible_query,
    )
    monkeypatch.setattr(
        "lcfs.web.api.compliance_report.repo.paginate_with_window_count",
        AsyncMock(return_value=([], 0)),
    )

    await compliance_report_repo.get_reports_paginated(pagination, supplier_user)

    latest_visible_query.assert_awaited_once_with(
        [ComplianceReportStatusEnum.Analyst_adjustment],
        supplier_user.organization_id,
    )


@pytest.mark.anyio
async def test_get_reports_paginated_excludes_analyst_adjustment_for_non_supplier_non_analyst(
    compliance_report_repo, monkeypatch
):
    pagination = PaginationRequestSchema(
        page=1,
        size=10,
        sort_orders=[],
        filters=[],
    )
    government_user = SimpleNamespace(
        role_names=[RoleEnum.GOVERNMENT], organization_id=None
    )

    latest_visible_query = AsyncMock(return_value=select(ComplianceReportListView))
    monkeypatch.setattr(
        compliance_report_repo,
        "get_latest_visible_reports_query",
        latest_visible_query,
    )
    monkeypatch.setattr(
        "lcfs.web.api.compliance_report.repo.paginate_with_window_count",
        AsyncMock(return_value=([], 0)),
    )

    await compliance_report_repo.get_reports_paginated(pagination, government_user)

    latest_visible_query.assert_awaited_once_with(
        [
            ComplianceReportStatusEnum.Analyst_adjustment,
            ComplianceReportStatusEnum.Draft,
        ],
        government_user.organization_id,
    )


@pytest.mark.anyio
async def test_dashboard_count_matches_latest_visible_report_for_hidden_adjustment(
    compliance_report_repo,
    compliance_reports,
    dbsession,
):
    original = compliance_reports[0]
    submitted_status = (
        await compliance_report_repo.get_compliance_report_status_by_desc(
            ComplianceReportStatusEnum.Submitted.value
        )
    )
    adjustment_status = (
        await compliance_report_repo.get_compliance_report_status_by_desc(
            ComplianceReportStatusEnum.Analyst_adjustment.value
        )
    )

    original.current_status_id = submitted_status.compliance_report_status_id
    adjustment = ComplianceReport(
        compliance_report_id=996,
        compliance_period_id=original.compliance_period_id,
        organization_id=original.organization_id,
        nickname="test adjustment",
        reporting_frequency=ReportingFrequency.ANNUAL,
        current_status_id=adjustment_status.compliance_report_status_id,
        compliance_report_group_uuid=original.compliance_report_group_uuid,
        version=2,
    )
    dbsession.add(adjustment)
    await dbsession.commit()

    dashboard_repo = DashboardRepository(
        db=dbsession,
        compliance_report_repo=compliance_report_repo,
    )
    pending_statuses = (
        "Submitted,Recommended by analyst,Recommended by manager,Analyst adjustment"
    )
    pagination = PaginationRequestSchema(
        page=1,
        size=10,
        sort_orders=[],
        filters=[
            FilterModel(
                field="status",
                filter_type="text",
                type="equals",
                filter=pending_statuses,
            )
        ],
    )

    for is_analyst, role in (
        (True, RoleEnum.ANALYST),
        (False, RoleEnum.COMPLIANCE_MANAGER),
    ):
        user = SimpleNamespace(
            role_names=[RoleEnum.GOVERNMENT, role],
            organization_id=None,
        )
        reports, total_count = await compliance_report_repo.get_reports_paginated(
            pagination.model_copy(deep=True), user
        )
        dashboard_counts = await dashboard_repo.get_compliance_report_counts(is_analyst)

        assert dashboard_counts["pending_reviews"] == total_count == 1
        assert len(reports) == 1
        assert (
            reports[0].compliance_report_group_uuid
            == original.compliance_report_group_uuid
        )
        if is_analyst:
            assert reports[0].report_status == "Analyst adjustment"
        else:
            assert reports[0].report_status == "Submitted"


@pytest.mark.anyio
async def test_get_compliance_report_schema_by_id_success(
    compliance_report_repo,
    compliance_reports,
):

    report = await compliance_report_repo.get_compliance_report_schema_by_id(
        report_id=compliance_reports[0].compliance_report_id
    )

    assert isinstance(report, ComplianceReportBaseSchema)
    assert report.compliance_report_id == compliance_reports[0].compliance_report_id


@pytest.mark.anyio
async def test_get_compliance_report_by_id_success_is_model(
    compliance_report_repo,
    compliance_reports,
):
    report = await compliance_report_repo.get_compliance_report_by_id(
        report_id=compliance_reports[0].compliance_report_id
    )

    assert isinstance(report, ComplianceReport)
    assert report.compliance_report_id == compliance_reports[0].compliance_report_id


@pytest.mark.anyio
async def test_get_compliance_report_by_id_success_not_found(
    compliance_report_repo,
):

    report = await compliance_report_repo.get_compliance_report_by_id(report_id=1000)

    assert report is None


@pytest.mark.anyio
async def test_update_compliance_report_success(
    compliance_report_repo, compliance_reports, compliance_periods
):

    compliance_reports[0].compliance_period_id = compliance_periods[
        1
    ].compliance_period_id

    report = await compliance_report_repo.update_compliance_report(
        report=compliance_reports[0]
    )

    assert isinstance(report, ComplianceReportBaseSchema)
    assert report.compliance_period_id == compliance_periods[1].compliance_period_id


@pytest.mark.anyio
async def test_get_all_org_reported_years_success(
    compliance_report_repo, compliance_reports, compliance_periods
):
    periods = await compliance_report_repo.get_all_org_reported_years(
        organization_id=compliance_reports[0].organization_id
    )

    assert len(periods) == 1
    assert isinstance(periods[0], CompliancePeriod)
    assert periods[0] == compliance_periods[0]


@pytest.mark.anyio
async def test_get_all_org_reported_years_not_found(
    compliance_report_repo,
):
    periods = await compliance_report_repo.get_all_org_reported_years(
        organization_id=1000
    )

    assert len(periods) == 0


@pytest.fixture
async def chain_with_comments(
    dbsession, organizations, compliance_periods, compliance_report_statuses
):
    """A two-version chain (v0 surviving, v1 to be deleted) with an internal
    comment on each version."""
    group_uuid = str(uuid.uuid4())
    reports = [
        ComplianceReport(
            compliance_report_id=9101,
            compliance_period_id=compliance_periods[0].compliance_period_id,
            organization_id=organizations[0].organization_id,
            nickname="v0",
            reporting_frequency=ReportingFrequency.ANNUAL,
            current_status_id=compliance_report_statuses[0].compliance_report_status_id,
            compliance_report_group_uuid=group_uuid,
            version=0,
        ),
        ComplianceReport(
            compliance_report_id=9102,
            compliance_period_id=compliance_periods[0].compliance_period_id,
            organization_id=organizations[0].organization_id,
            nickname="v1",
            reporting_frequency=ReportingFrequency.ANNUAL,
            current_status_id=compliance_report_statuses[0].compliance_report_status_id,
            compliance_report_group_uuid=group_uuid,
            version=1,
        ),
    ]
    comments = [
        InternalComment(
            internal_comment_id=9201,
            comment="on the surviving version",
            audience_scope="Analyst",
        ),
        InternalComment(
            internal_comment_id=9202,
            comment="recommend acceptance",
            audience_scope="Compliance Manager",
        ),
        InternalComment(
            internal_comment_id=9203,
            comment="returning, see concerns",
            audience_scope="Director",
        ),
    ]
    dbsession.add_all(reports + comments)
    await dbsession.flush()
    dbsession.add_all(
        [
            ComplianceReportInternalComment(
                compliance_report_id=9101, internal_comment_id=9201
            ),
            ComplianceReportInternalComment(
                compliance_report_id=9102, internal_comment_id=9202
            ),
            ComplianceReportInternalComment(
                compliance_report_id=9102, internal_comment_id=9203
            ),
        ]
    )
    await dbsession.commit()
    return SimpleNamespace(group_uuid=group_uuid, surviving_id=9101, deleted_id=9102)


async def _linked_comment_ids(dbsession, report_id):
    result = await dbsession.execute(
        select(ComplianceReportInternalComment.internal_comment_id).where(
            ComplianceReportInternalComment.compliance_report_id == report_id
        )
    )
    return sorted(result.scalars().all())


@pytest.mark.anyio
async def test_delete_compliance_report_moves_comments_to_surviving_version(
    compliance_report_repo, dbsession, chain_with_comments
):
    """#5087: deleting a version must not take its internal comments with it -
    they move to the newest surviving version of the same chain."""
    await compliance_report_repo.delete_compliance_report(
        chain_with_comments.deleted_id
    )
    await dbsession.commit()

    # Both comments from the deleted version now hang off the surviving one,
    # alongside the comment that was already there.
    assert await _linked_comment_ids(dbsession, chain_with_comments.surviving_id) == [
        9201,
        9202,
        9203,
    ]
    assert await _linked_comment_ids(dbsession, chain_with_comments.deleted_id) == []

    # The comments themselves are untouched.
    remaining = await dbsession.execute(
        select(InternalComment.internal_comment_id).where(
            InternalComment.internal_comment_id.in_([9201, 9202, 9203])
        )
    )
    assert sorted(remaining.scalars().all()) == [9201, 9202, 9203]


@pytest.mark.anyio
async def test_delete_compliance_report_stamps_group_uuid_on_moved_comments(
    compliance_report_repo, dbsession, chain_with_comments
):
    """The denormalised group uuid follows the comment to its new version."""
    await compliance_report_repo.delete_compliance_report(
        chain_with_comments.deleted_id
    )
    await dbsession.commit()

    result = await dbsession.execute(
        select(ComplianceReportInternalComment.compliance_report_group_uuid).where(
            ComplianceReportInternalComment.internal_comment_id.in_([9202, 9203])
        )
    )
    assert set(result.scalars().all()) == {chain_with_comments.group_uuid}


@pytest.mark.anyio
async def test_delete_compliance_report_keeps_one_link_per_comment(
    compliance_report_repo, dbsession, chain_with_comments
):
    """A comment linked to both versions must not violate the composite primary
    key when the deleted version's link is moved."""
    dbsession.add(
        ComplianceReportInternalComment(
            compliance_report_id=chain_with_comments.surviving_id,
            internal_comment_id=9202,
        )
    )
    await dbsession.commit()

    await compliance_report_repo.delete_compliance_report(
        chain_with_comments.deleted_id
    )
    await dbsession.commit()

    assert await _linked_comment_ids(dbsession, chain_with_comments.surviving_id) == [
        9201,
        9202,
        9203,
    ]


@pytest.mark.anyio
async def test_delete_compliance_report_drops_comments_when_no_version_survives(
    compliance_report_repo, dbsession, chain_with_comments
):
    """With nothing left in the chain to hold them, the links go as before."""
    await compliance_report_repo.delete_compliance_report(
        chain_with_comments.surviving_id
    )
    await compliance_report_repo.delete_compliance_report(
        chain_with_comments.deleted_id
    )
    await dbsession.commit()

    result = await dbsession.execute(
        select(ComplianceReportInternalComment.internal_comment_id).where(
            ComplianceReportInternalComment.internal_comment_id.in_([9201, 9202, 9203])
        )
    )
    assert result.scalars().all() == []


@pytest.mark.anyio
async def test_delete_compliance_report_success(compliance_report_repo, dbsession):
    """Test successful deletion of a compliance report"""

    compliance_report_id = 996  # Use an existing ID from compliance reports fixture

    # Mock `execute` and `flush` calls
    dbsession.execute = AsyncMock(return_value=None)
    dbsession.flush = AsyncMock(return_value=None)

    # Call the delete function
    result = await compliance_report_repo.delete_compliance_report(compliance_report_id)

    # Ensure all delete operations were executed
    assert result is True
    dbsession.execute.assert_called()  # Ensure delete commands were called
    dbsession.flush.assert_awaited_once()  # Ensure flush was called to commit changes


# Analyst Assignment Tests
@pytest.mark.anyio
async def test_assign_analyst_to_report_success(
    compliance_report_repo, compliance_reports, users, dbsession
):
    """Test successful analyst assignment to a compliance report"""
    report_id = compliance_reports[0].compliance_report_id
    analyst_id = users[0].user_profile_id

    # Mock flush
    dbsession.flush = AsyncMock()

    # Call the assignment function
    await compliance_report_repo.assign_analyst_to_report(report_id, analyst_id)

    # Verify the assignment was made
    dbsession.flush.assert_awaited_once()


@pytest.mark.anyio
async def test_assign_analyst_to_report_unassign(
    compliance_report_repo, compliance_reports, dbsession
):
    """Test unassigning an analyst from a compliance report (null value)"""
    report_id = compliance_reports[0].compliance_report_id

    # Mock flush
    dbsession.flush = AsyncMock()

    # Call the assignment function with None to unassign
    await compliance_report_repo.assign_analyst_to_report(report_id, None)

    # Verify the unassignment was made
    dbsession.flush.assert_awaited_once()


@pytest.mark.anyio
async def test_get_user_by_id_success(compliance_report_repo, users):
    """Test successful user retrieval by ID"""
    user_id = users[0].user_profile_id

    user = await compliance_report_repo.get_user_by_id(user_id)

    assert user is not None
    assert user.user_profile_id == user_id
    assert user.keycloak_username == users[0].keycloak_username


@pytest.mark.anyio
async def test_get_user_by_id_not_found(compliance_report_repo):
    """Test user retrieval when user doesn't exist"""
    non_existent_id = 99999

    user = await compliance_report_repo.get_user_by_id(non_existent_id)

    assert user is None


@pytest.mark.anyio
async def test_get_active_idir_analysts_success(compliance_report_repo, dbsession):
    """Test retrieving active IDIR analysts"""
    from lcfs.db.models.user.UserRole import UserRole
    from lcfs.db.models.user.Role import Role, RoleEnum
    from sqlalchemy import select

    # Get existing analyst role or create if it doesn't exist
    existing_role = await dbsession.scalar(
        select(Role).where(Role.name == RoleEnum.ANALYST)
    )

    if not existing_role:
        analyst_role = Role(role_id=997, name=RoleEnum.ANALYST, description="Analyst")
        dbsession.add(analyst_role)
        await dbsession.flush()
        await dbsession.refresh(analyst_role)
        analyst_role_id = analyst_role.role_id
    else:
        analyst_role_id = existing_role.role_id

    # Create IDIR analyst user (no organization_id)
    analyst_user = UserProfile(
        user_profile_id=997,
        keycloak_username="analyst@idir",
        first_name="John",
        last_name="Analyst",
        is_active=True,
        organization_id=None  # IDIR user
    )
    dbsession.add(analyst_user)

    # Create user role assignment
    user_role = UserRole(
        user_profile_id=997,
        role_id=analyst_role_id
    )
    dbsession.add(user_role)

    await dbsession.commit()
    await dbsession.refresh(analyst_user)

    # Test the function
    analysts = await compliance_report_repo.get_active_idir_analysts()

    assert isinstance(analysts, list)
    assert len(analysts) >= 1
    # Verify it's an IDIR user with analyst role
    found_analyst = next((a for a in analysts if a.user_profile_id == 997), None)
    assert found_analyst is not None
    assert found_analyst.organization_id is None


@pytest.mark.anyio
async def test_get_active_idir_analysts_empty(compliance_report_repo):
    """Test retrieving analysts when none exist"""

    analysts = await compliance_report_repo.get_active_idir_analysts()

    assert isinstance(analysts, list)
    # Could be empty or have existing test data, but should return a list
    assert isinstance(analysts, list)


@pytest.mark.anyio
async def test_get_latest_comment_for_report_no_comments(
    compliance_report_repo, compliance_reports
):
    """Test _get_latest_comment_for_report when no comments exist"""

    # Test with a report that has no comments
    result = await compliance_report_repo._get_latest_comment_for_report(
        compliance_reports[0].compliance_report_id
    )

    assert result is None


@pytest.mark.anyio
async def test_get_reports_paginated_includes_last_comment_for_government_user(
    compliance_report_repo, compliance_reports
):
    """Test that get_reports_paginated includes last_comment field for government users"""
    from lcfs.db.models.user import UserProfile
    from lcfs.db.models.user.Role import RoleEnum
    from lcfs.web.api.base import PaginationRequestSchema
    from lcfs.web.api.compliance_report.schema import ComplianceReportViewSchema

    # Create a government user
    government_user = UserProfile(
        user_profile_id=1000, keycloak_username="gov_user", is_active=True
    )
    # Mock the user_has_roles function to return True for government roles
    with patch(
        "lcfs.web.api.compliance_report.repo.user_has_roles"
    ) as mock_user_has_roles:
        mock_user_has_roles.return_value = True

        pagination = PaginationRequestSchema(
            page=1,
            size=10,
            sort_orders=[],
            filters=[],
        )

        reports, total_count = await compliance_report_repo.get_reports_paginated(
            pagination, government_user
        )

        assert isinstance(reports, list)
        if len(reports) > 0:
            assert isinstance(reports[0], ComplianceReportViewSchema)
            # Check that last_comment field is present (even if None)
            assert hasattr(reports[0], "last_comment")


@pytest.mark.anyio
async def test_get_reports_paginated_excludes_last_comment_for_supplier_user(
    compliance_report_repo, compliance_reports
):
    """Test that get_reports_paginated excludes last_comment field for supplier users"""
    from lcfs.db.models.user import UserProfile
    from lcfs.web.api.base import PaginationRequestSchema
    from lcfs.web.api.compliance_report.schema import ComplianceReportViewSchema

    # Create a supplier user
    supplier_user = UserProfile(
        user_profile_id=1001, keycloak_username="supplier_user", is_active=True
    )

    # Mock the user_has_roles function to return False for government roles
    with patch(
        "lcfs.web.api.compliance_report.repo.user_has_roles"
    ) as mock_user_has_roles:
        mock_user_has_roles.return_value = False

        pagination = PaginationRequestSchema(
            page=1,
            size=10,
            sort_orders=[],
            filters=[],
        )

        reports, total_count = await compliance_report_repo.get_reports_paginated(
            pagination, supplier_user
        )

        assert isinstance(reports, list)
        if len(reports) > 0:
            assert isinstance(reports[0], ComplianceReportViewSchema)
            # Check that last_comment field is not present or is None
            if hasattr(reports[0], "last_comment"):
                assert reports[0].last_comment is None
