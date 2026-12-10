"""Query-level dashboard count tests."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy import select

from lcfs.db.models.compliance.ComplianceReportListView import (
    ComplianceReportListView,
)
from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.web.api.dashboard.repo import DashboardRepository


@pytest.mark.anyio
@pytest.mark.parametrize("is_analyst", [True, False])
async def test_compliance_report_count_matches_index_visibility(is_analyst):
    result = MagicMock()
    result.scalar_one.return_value = 41
    mock_db = MagicMock()
    mock_db.execute = AsyncMock(return_value=result)
    report_repo = MagicMock()
    report_repo.get_latest_visible_reports_query = AsyncMock(
        return_value=select(ComplianceReportListView)
    )
    repo = DashboardRepository(
        db=mock_db,
        ci_application_repo=MagicMock(),
        compliance_report_repo=report_repo,
    )

    counts = await repo.get_compliance_report_counts(is_analyst)

    query = mock_db.execute.call_args.args[0]
    sql = str(query.compile(compile_kwargs={"literal_binds": True}))
    assert counts == {"pending_reviews": 41}
    excluded_statuses = report_repo.get_latest_visible_reports_query.await_args.args[0]
    if is_analyst:
        assert excluded_statuses == [ComplianceReportStatusEnum.Draft]
    else:
        assert excluded_statuses == [
            ComplianceReportStatusEnum.Analyst_adjustment,
            ComplianceReportStatusEnum.Draft,
        ]
    assert "report_status IN" in sql
