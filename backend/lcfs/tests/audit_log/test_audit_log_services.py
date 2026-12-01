from unittest.mock import AsyncMock

import pytest

from lcfs.db.models.audit.AuditLog import AuditLog
from lcfs.web.api.audit_log.repo import AuditLogRepository
from lcfs.web.api.audit_log.schema import AuditLogListSchema, AuditLogSchema
from lcfs.web.api.audit_log.services import AuditLogService
from lcfs.web.api.base import FilterModel, PaginationRequestSchema
from lcfs.web.exception.exceptions import DataNotFoundException


@pytest.fixture
def mock_repo():
    return AsyncMock(spec=AuditLogRepository)


@pytest.fixture
def audit_log_service(mock_repo):
    service = AuditLogService()
    service.repo = mock_repo
    return service


@pytest.mark.anyio
async def test_get_audit_logs_paginated_success(audit_log_service, mock_repo):
    # Arrange
    pagination = PaginationRequestSchema(page=1, size=10, filters=[], sort_orders=[])
    expected_audit_logs = [
        AuditLog(
            audit_log_id=1,
            table_name="users",
            operation="INSERT",
            row_id=123,
            delta={"name": "John Doe"},
            create_date="2023-11-01",
            create_user="admin",
        ),
        AuditLog(
            audit_log_id=2,
            table_name="orders",
            operation="UPDATE",
            row_id=456,
            delta={"status": "completed"},
            create_date="2023-11-02",
            create_user="manager",
        ),
    ]
    expected_total_count = 2
    mock_repo.get_audit_logs_paginated.return_value = (
        expected_audit_logs,
        expected_total_count,
    )

    # Act
    result = await audit_log_service.get_audit_logs_paginated(pagination)

    # Assert
    assert isinstance(result, AuditLogListSchema)
    assert len(result.audit_logs) == 2
    assert result.pagination.total == expected_total_count
    mock_repo.get_audit_logs_paginated.assert_called_once()


@pytest.mark.anyio
async def test_get_audit_logs_paginated_no_data(audit_log_service, mock_repo):
    # Arrange
    pagination = PaginationRequestSchema(page=1, size=10, filters=[], sort_orders=[])
    mock_repo.get_audit_logs_paginated.return_value = ([], 0)

    # Act
    result = await audit_log_service.get_audit_logs_paginated(pagination)

    # Assert
    assert result.audit_logs == [], "Should return an empty list of audit logs"
    assert result.pagination.total == 0, "Total should be zero if no records"
    assert result.pagination.page == pagination.page
    assert result.pagination.size == pagination.size
    assert result.pagination.total_pages == 0


@pytest.mark.anyio
async def test_get_audit_log_by_id_success(audit_log_service, mock_repo):
    # Arrange
    audit_log_id = 1
    expected_audit_log = AuditLog(
        audit_log_id=audit_log_id,
        table_name="users",
        operation="INSERT",
        row_id=123,
        delta={"name": "John Doe"},
        create_date="2023-11-01",
        create_user="admin",
    )
    mock_repo.get_audit_log_by_id.return_value = expected_audit_log

    # Act
    result = await audit_log_service.get_audit_log_by_id(audit_log_id)

    # Assert
    assert isinstance(result, AuditLogSchema)
    assert result.audit_log_id == audit_log_id
    assert result.table_name == "users"
    mock_repo.get_audit_log_by_id.assert_called_once_with(audit_log_id)


@pytest.mark.anyio
@pytest.mark.parametrize("row_id", ["reindex_compliance_report_tables", "123", 123])
async def test_audit_log_accepts_text_and_integer_row_ids(
    audit_log_service, mock_repo, row_id
):
    log = AuditLog(
        audit_log_id=1,
        table_name="scheduled_job_lease",
        operation="INSERT",
        row_id=row_id,
    )
    mock_repo.get_audit_logs_paginated.return_value = ([log], 1)
    mock_repo.get_audit_log_by_id.return_value = log

    result = await audit_log_service.get_audit_logs_paginated(
        PaginationRequestSchema(page=1, size=10, filters=[], sort_orders=[])
    )
    detail = await audit_log_service.get_audit_log_by_id(1)

    assert result.audit_logs[0].row_id == row_id
    assert type(result.audit_logs[0].row_id) is type(row_id)
    assert detail.row_id == row_id
    assert type(detail.row_id) is type(row_id)


@pytest.mark.anyio
async def test_get_audit_log_by_id_not_found(audit_log_service, mock_repo):
    # Arrange
    audit_log_id = 999
    mock_repo.get_audit_log_by_id.return_value = None

    # Act & Assert
    with pytest.raises(DataNotFoundException):
        await audit_log_service.get_audit_log_by_id(audit_log_id)


@pytest.mark.anyio
async def test_apply_audit_log_filters(audit_log_service):
    # Arrange
    pagination = PaginationRequestSchema(
        page=1,
        size=10,
        filters=[
            FilterModel(
                field="operation", filter_type="text", type="equals", filter="UPDATE"
            ),
            FilterModel(
                field="createDate",
                filter_type="date",
                type="greaterThan",
                date_from="2021-01-01",
            ),
        ],
        sort_orders=[],
    )
    conditions = []

    # Act
    audit_log_service.apply_audit_log_filters(pagination, conditions)

    # Assert
    assert len(conditions) == 2  # Two filters applied
