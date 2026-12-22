import threading
from datetime import datetime
from unittest.mock import AsyncMock, patch, MagicMock
import os
import uuid
from io import BytesIO

import pytest
from fastapi import UploadFile, HTTPException
from sqlalchemy.dialects import postgresql
from starlette.responses import StreamingResponse
from botocore.exceptions import ClientError

from lcfs.db.models.admin_adjustment.AdminAdjustment import (
    admin_adjustment_document_association,
    AdminAdjustment,
)
from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    initiative_agreement_document_association,
    InitiativeAgreement,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.compliance import ComplianceReport
from lcfs.db.models.document import Document
from lcfs.db.models.compliance.ComplianceReport import (
    compliance_report_document_association,
)
from lcfs.services.s3.client import (
    BUCKET_NAME,
    DOCUMENT_PARENT_ASSOCIATIONS,
    MAX_FILE_SIZE_BYTES,
    DocumentService,
)
from lcfs.services.clamav.client import ClamAVService, ScanUnavailableException
from lcfs.db.models.document.Document import DocumentScanStatusEnum
from lcfs.services.file_inspection import FileRejectedException, MacroReport
from lcfs.tests.services.file_inspection.builders import (
    sample_vba_project,
    xlsm_bytes,
    xlsx_bytes,
)
from lcfs.web.exception.exceptions import DataNotFoundException, DatabaseException

PDF_BYTES = b"%PDF-1.7\nfile-bytes"


@pytest.mark.anyio
async def test_get_document_for_parent_excludes_soft_deleted_documents():
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db = AsyncMock()
    db.execute = AsyncMock(return_value=result)
    service = DocumentService.__new__(DocumentService)
    service.db = db

    with pytest.raises(HTTPException) as exc_info:
        await service._get_document_for_parent(
            document_id=10,
            parent_id=20,
            parent_type="compliance_report",
        )

    assert exc_info.value.status_code == 404
    statement = db.execute.await_args.args[0]
    compiled = str(
        statement.compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    assert "document.deleted_date IS NULL" in compiled


@pytest.fixture
def db_mock():
    db = AsyncMock()
    db.get = AsyncMock()
    db.get_one = AsyncMock()
    db.execute = AsyncMock()
    db.add = MagicMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    db.delete = AsyncMock()
    return db


@pytest.fixture
def s3_client_mock():
    client = MagicMock()
    client.upload_fileobj = MagicMock()
    client.delete_object = MagicMock()
    client.get_object = MagicMock(return_value={"Body": BytesIO(b"test content")})
    client.put_object = MagicMock()
    return client


@pytest.fixture
def clamav_service_mock():
    service = MagicMock(spec=ClamAVService)
    service.scan_file = MagicMock()
    return service


@pytest.fixture
def compliance_report_repo_mock():
    with patch(
        "lcfs.web.api.compliance_report.repo.ComplianceReportRepository"
    ) as mock:
        mock_instance = mock.return_value
        mock_instance.get_compliance_report_by_id = AsyncMock()
        mock_instance.get_related_compliance_report_ids = AsyncMock(return_value=[1])
        return mock_instance


@pytest.fixture
def fuel_supply_repo_mock():
    with patch("lcfs.web.api.fuel_supply.repo.FuelSupplyRepository") as mock:
        return mock.return_value


@pytest.fixture
def admin_adjustment_service_mock():
    with patch(
        "lcfs.web.api.admin_adjustment.services.AdminAdjustmentServices"
    ) as mock:
        mock_instance = mock.return_value
        mock_instance.get_admin_adjustment = AsyncMock()
        return mock_instance


@pytest.fixture
def initiative_agreement_service_mock():
    with patch(
        "lcfs.web.api.initiative_agreement.services.InitiativeAgreementServices"
    ) as mock:
        mock_instance = mock.return_value
        mock_instance.get_initiative_agreement = AsyncMock()
        return mock_instance


@pytest.fixture
def initiative_agreement_repo_mock():
    return AsyncMock()


@pytest.fixture
def document_service(
    db_mock,
    clamav_service_mock,
    s3_client_mock,
    compliance_report_repo_mock,
    fuel_supply_repo_mock,
    admin_adjustment_service_mock,
    initiative_agreement_service_mock,
    initiative_agreement_repo_mock,
):
    return DocumentService(
        db=db_mock,
        clamav_service=clamav_service_mock,
        s3_client=s3_client_mock,
        compliance_report_repo=compliance_report_repo_mock,
        fuel_supply_repo=fuel_supply_repo_mock,
        admin_adjustment_service=admin_adjustment_service_mock,
        initiative_agreement_service=initiative_agreement_service_mock,
        initiative_agreement_repo=initiative_agreement_repo_mock,
    )


@pytest.fixture
def mock_file():
    file = MagicMock(spec=UploadFile)
    file.filename = "test.pdf"
    file.content_type = "application/pdf"
    file.file = MagicMock()
    file.file.fileno = MagicMock(return_value=0)
    file.file.seek = MagicMock()
    file.file.read = MagicMock(return_value=PDF_BYTES)
    return file


@pytest.mark.anyio
async def test_isolate_unshared_charging_site_document_keeps_original(
    document_service, db_mock, s3_client_mock
):
    document = Document(document_id=10, file_key="charging_site/original.pdf")
    db_mock.scalar.side_effect = [1] + [0] * (len(DOCUMENT_PARENT_ASSOCIATIONS) - 1)

    isolated = await document_service.isolate_charging_site_document(document, 20)

    assert isolated is document
    s3_client_mock.copy_object.assert_not_called()
    db_mock.add.assert_not_called()
    db_mock.execute.assert_not_awaited()


@pytest.mark.anyio
async def test_charging_site_copy_failure_preserves_document_and_links(
    document_service, db_mock, s3_client_mock
):
    document = Document(
        document_id=10, file_key="charging_site/original.pdf", create_user="uploader"
    )
    db_mock.scalar.side_effect = [2] + [0] * (len(DOCUMENT_PARENT_ASSOCIATIONS) - 1)
    failure = ClientError(
        {"Error": {"Code": "InternalError", "Message": "Storage copy failed"}},
        "CopyObject",
    )
    s3_client_mock.copy_object.side_effect = failure

    with pytest.raises(DatabaseException) as exc_info:
        await document_service.isolate_charging_site_document(document, 20)

    assert exc_info.value.__cause__ is failure
    assert document.file_key == "charging_site/original.pdf"
    assert document.deleted_date is None
    db_mock.add.assert_not_called()
    db_mock.execute.assert_not_awaited()
    s3_client_mock.delete_object.assert_not_called()


@pytest.fixture
def user_supplier():
    user = MagicMock()
    user.role_names = [RoleEnum.SUPPLIER]
    return user


@pytest.fixture
def user_government():
    user = MagicMock()
    user.role_names = [RoleEnum.GOVERNMENT]
    return user


@pytest.fixture
def compliance_report_mock():
    report = MagicMock(spec=ComplianceReport)
    status = MagicMock()
    status.status = ComplianceReportStatusEnum.Draft
    report.current_status = status
    report.compliance_report_id = 1
    return report


@pytest.fixture
def admin_adjustment_mock():
    adjustment = MagicMock(spec=AdminAdjustment)
    adjustment.admin_adjustment_id = 1
    return adjustment


@pytest.fixture
def initiative_agreement_mock():
    agreement = MagicMock(spec=InitiativeAgreement)
    agreement.initiative_agreement_id = 1
    return agreement


def mock_associated_document(db_mock, document):
    result = MagicMock()
    result.scalar_one_or_none.return_value = document
    db_mock.execute.return_value = result


@pytest.fixture
def document_mock():
    document = MagicMock(spec=Document)
    document.document_id = 1
    document.file_key = "test/key"
    document.file_name = "test.pdf"
    document.file_size = 1024
    document.mime_type = "application/pdf"
    return document


@pytest.mark.anyio
@patch("os.fstat")
@patch("uuid.uuid4")
async def test_upload_file_compliance_report_success(
    mock_uuid,
    mock_fstat,
    document_service,
    mock_file,
    user_supplier,
    compliance_report_mock,
    db_mock,
):
    # Setup
    mock_uuid.return_value = "test-uuid"
    mock_stat = MagicMock()
    mock_stat.st_size = 1024  # 1KB
    mock_fstat.return_value = mock_stat

    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        compliance_report_mock
    )
    db_mock.get.return_value = compliance_report_mock

    # Set up the db refresh mock to simply return its input
    # This way when document_service.upload_file calls db.refresh(document)
    # it will just return the same document object
    db_mock.refresh = AsyncMock(side_effect=lambda x: x)

    # Execute
    result = await document_service.upload_file(
        mock_file, 1, "compliance_report", user_supplier
    )

    # Assert
    assert isinstance(result, Document)
    document_service.compliance_report_repo.get_compliance_report_by_id.assert_called_once_with(
        1
    )
    document_service.s3_client.upload_fileobj.assert_called_once()
    db_mock.add.assert_called_once()
    db_mock.flush.assert_called()
    db_mock.refresh.assert_called_once()


@pytest.mark.anyio
@patch("os.fstat")
@patch("uuid.uuid4")
async def test_upload_file_closed_seek_is_ignored(
    mock_uuid,
    mock_fstat,
    document_service,
    mock_file,
    user_supplier,
    compliance_report_mock,
    db_mock,
):
    mock_uuid.return_value = "test-uuid"
    mock_stat = MagicMock()
    mock_stat.st_size = 1024
    mock_fstat.return_value = mock_stat

    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        compliance_report_mock
    )
    db_mock.get.return_value = compliance_report_mock
    db_mock.refresh = AsyncMock(side_effect=lambda x: x)

    # Inspection and upload seek first; the final seek finds the file closed
    mock_file.file.seek.side_effect = [None, None, ValueError("seek of closed file")]

    result = await document_service.upload_file(
        mock_file, 1, "compliance_report", user_supplier
    )

    assert result.file_name == mock_file.filename
    assert mock_file.file.seek.call_count == 3


@pytest.mark.anyio
@patch("os.fstat")
@patch("uuid.uuid4")
async def test_upload_file_sha256_mismatch_fallback(
    mock_uuid,
    mock_fstat,
    document_service,
    mock_file,
    user_supplier,
    compliance_report_mock,
    db_mock,
):
    mock_uuid.return_value = "test-uuid"
    mock_stat = MagicMock()
    mock_stat.st_size = 1024
    mock_fstat.return_value = mock_stat

    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        compliance_report_mock
    )
    db_mock.get.return_value = compliance_report_mock
    db_mock.refresh = AsyncMock(side_effect=lambda x: x)

    error_response = {
        "Error": {"Code": "XAmzContentSHA256Mismatch", "Message": "mismatch"}
    }
    document_service.s3_client.upload_fileobj.side_effect = ClientError(
        error_response, "PutObject"
    )

    result = await document_service.upload_file(
        mock_file, 1, "compliance_report", user_supplier
    )

    assert result.file_name == mock_file.filename
    document_service.s3_client.put_object.assert_called_once()
    kwargs = document_service.s3_client.put_object.call_args.kwargs
    assert kwargs["Body"] == PDF_BYTES
    assert kwargs["Bucket"] == BUCKET_NAME
    assert kwargs["ContentType"] == mock_file.content_type
    document_service.s3_client.upload_fileobj.assert_called_once()
    assert mock_file.file.seek.call_count >= 2


@pytest.mark.anyio
@patch("os.fstat")
@patch("uuid.uuid4")
async def test_upload_file_stores_detected_type(
    mock_uuid,
    mock_fstat,
    document_service,
    mock_file,
    user_supplier,
    compliance_report_mock,
    db_mock,
):
    """Windows browsers send .csv as application/vnd.ms-excel; store what it really is."""
    mock_uuid.return_value = "test-uuid"
    mock_fstat.return_value = MagicMock(st_size=12)
    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        compliance_report_mock
    )
    db_mock.get.return_value = compliance_report_mock
    db_mock.refresh = AsyncMock(side_effect=lambda x: x)
    mock_file.filename = "volumes.csv"
    mock_file.content_type = "application/vnd.ms-excel"
    mock_file.file.read.return_value = b"fuel,volume\ndiesel,10\n"

    result = await document_service.upload_file(
        mock_file, 1, "compliance_report", user_supplier
    )

    assert result.mime_type == "text/csv"
    kwargs = document_service.s3_client.upload_fileobj.call_args.kwargs
    assert kwargs["ExtraArgs"] == {"ContentType": "text/csv"}


@pytest.mark.anyio
@patch("os.fstat")
async def test_upload_file_rejects_contents_that_do_not_match(
    mock_fstat,
    document_service,
    mock_file,
    user_supplier,
    compliance_report_mock,
):
    """A spreadsheet renamed to .pdf is rejected before it reaches S3."""
    mock_fstat.return_value = MagicMock(st_size=1024)
    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        compliance_report_mock
    )
    mock_file.file.read.return_value = xlsx_bytes()

    with pytest.raises(FileRejectedException) as exc_info:
        await document_service.upload_file(
            mock_file, 1, "compliance_report", user_supplier
        )

    assert exc_info.value.status_code == 400
    assert "don't match" in exc_info.value.detail
    document_service.s3_client.upload_fileobj.assert_not_called()


@pytest.mark.anyio
@patch("os.fstat")
async def test_upload_file_scan_failure_stops_upload(
    mock_fstat,
    document_service,
    mock_file,
    user_supplier,
    compliance_report_mock,
):
    mock_fstat.return_value = MagicMock(st_size=1024)
    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        compliance_report_mock
    )
    document_service.clamav_service.scan_file_async.side_effect = (
        ScanUnavailableException()
    )

    with patch("lcfs.services.s3.client.settings.clamav_enabled", True):
        with pytest.raises(ScanUnavailableException):
            await document_service.upload_file(
                mock_file, 1, "compliance_report", user_supplier
            )

    document_service.clamav_service.scan_file_async.assert_awaited_once()
    document_service.s3_client.upload_fileobj.assert_not_called()


@pytest.mark.anyio
@patch("os.fstat")
async def test_upload_file_runs_s3_upload_off_the_event_loop(
    mock_fstat,
    document_service,
    mock_file,
    user_supplier,
    compliance_report_mock,
    db_mock,
):
    mock_fstat.return_value = MagicMock(st_size=1024)
    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        compliance_report_mock
    )
    db_mock.get.return_value = compliance_report_mock
    db_mock.refresh = AsyncMock(side_effect=lambda x: x)

    event_loop_thread = threading.get_ident()
    upload_threads = []
    document_service.s3_client.upload_fileobj.side_effect = (
        lambda **kwargs: upload_threads.append(threading.get_ident())
    )

    await document_service.upload_file(mock_file, 1, "compliance_report", user_supplier)

    assert upload_threads
    assert event_loop_thread not in upload_threads


@pytest.mark.anyio
@patch("os.fstat")
async def test_upload_file_size_exceeded(
    mock_fstat, document_service, mock_file, user_supplier, compliance_report_mock
):
    # Setup
    # Configure the compliance report mock to be in Draft status
    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        compliance_report_mock
    )

    mock_stat = MagicMock()
    mock_stat.st_size = MAX_FILE_SIZE_BYTES + 1  # Exceed max size
    mock_fstat.return_value = mock_stat

    # Execute and Assert
    with pytest.raises(HTTPException) as exc_info:
        await document_service.upload_file(
            mock_file, 1, "compliance_report", user_supplier
        )

    assert exc_info.value.status_code == 400
    assert "File size exceeds" in exc_info.value.detail


@pytest.mark.anyio
async def test_facility_upload_rejects_second_document_without_replacement(
    document_service, db_mock, s3_client_mock, mock_file, user_supplier
):
    db_mock.scalar = AsyncMock(side_effect=[MagicMock(), 1])

    with pytest.raises(HTTPException) as exc_info:
        await document_service.upload_file(
            mock_file, 1, "fuel_production_facility", user_supplier
        )

    assert exc_info.value.status_code == 409
    s3_client_mock.upload_fileobj.assert_not_called()


@pytest.mark.anyio
@patch("os.fstat")
async def test_facility_replacement_moves_old_document_to_bin(
    mock_fstat,
    document_service,
    db_mock,
    s3_client_mock,
    mock_file,
    user_supplier,
):
    mock_stat = MagicMock()
    mock_stat.st_size = 1024
    mock_fstat.return_value = mock_stat
    db_mock.scalar = AsyncMock(return_value=MagicMock())
    query_result = MagicMock()
    query_result.all.return_value = [7]
    db_mock.scalars = AsyncMock(return_value=query_result)
    replaced_document = MagicMock(deleted_date=None)
    db_mock.get.return_value = replaced_document

    result = await document_service.upload_file(
        mock_file,
        1,
        "fuel_production_facility",
        user_supplier,
        replace_document_id=7,
    )

    assert isinstance(result, Document)
    assert result.create_user == user_supplier.keycloak_username
    s3_client_mock.upload_fileobj.assert_called_once()
    db_mock.get.assert_awaited_once_with(Document, 7)
    assert replaced_document.deleted_date is not None
    assert replaced_document.deleted_by == user_supplier.keycloak_username
    assert replaced_document.update_user == user_supplier.keycloak_username
    s3_client_mock.delete_object.assert_not_called()


@pytest.mark.anyio
async def test_verify_compliance_report_access_not_found(
    document_service, user_supplier
):
    # Setup
    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        None
    )

    # Execute and Assert
    with pytest.raises(HTTPException) as exc_info:
        await document_service._verify_compliance_report_access(1, user_supplier)

    assert exc_info.value.status_code == 404
    assert "not found" in exc_info.value.detail


@pytest.mark.anyio
async def test_verify_compliance_report_access_supplier_not_draft(
    document_service, user_supplier, compliance_report_mock
):
    # Setup
    compliance_report_mock.current_status.status = ComplianceReportStatusEnum.Submitted
    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        compliance_report_mock
    )

    # Execute and Assert
    with pytest.raises(HTTPException) as exc_info:
        await document_service._verify_compliance_report_access(1, user_supplier)

    assert exc_info.value.status_code == 400
    assert "Suppliers can only upload" in exc_info.value.detail


@pytest.mark.anyio
async def test_verify_admin_adjustment_access_government_success(
    document_service, user_government, admin_adjustment_mock
):
    # Setup
    document_service.admin_adjustment_service.get_admin_adjustment.return_value = (
        admin_adjustment_mock
    )

    # Execute
    await document_service._verify_administrative_adjustment_access(1, user_government)

    # Assert - No exception raised
    document_service.admin_adjustment_service.get_admin_adjustment.assert_called_once_with(
        1
    )


@pytest.mark.anyio
async def test_verify_admin_adjustment_access_supplier_failure(
    document_service, user_supplier, admin_adjustment_mock
):
    # Setup
    document_service.admin_adjustment_service.get_admin_adjustment.return_value = (
        admin_adjustment_mock
    )

    # Execute and Assert
    with pytest.raises(HTTPException) as exc_info:
        await document_service._verify_administrative_adjustment_access(
            1, user_supplier
        )

    assert exc_info.value.status_code == 400
    assert "Only Government Staff" in exc_info.value.detail


@pytest.mark.anyio
async def test_verify_initiative_agreement_access_government_success(
    document_service, user_government, initiative_agreement_mock
):
    # Setup
    # Read through the repository: the legacy response schema rejects
    # agreement-management records, which have no award-era fields.
    document_service.initiative_agreement_repo.get_initiative_agreement_by_id.return_value = (
        initiative_agreement_mock
    )

    # Execute
    await document_service._verify_initiative_agreement_access(1, user_government)

    # Assert - No exception raised
    document_service.initiative_agreement_repo.get_initiative_agreement_by_id.assert_called_once_with(
        1
    )


@pytest.mark.anyio
async def test_verify_initiative_agreement_access_supplier_failure(
    document_service, user_supplier, initiative_agreement_mock
):
    # Setup
    document_service.initiative_agreement_repo.get_initiative_agreement_by_id.return_value = (
        initiative_agreement_mock
    )

    # Execute and Assert
    with pytest.raises(HTTPException) as exc_info:
        await document_service._verify_initiative_agreement_access(1, user_supplier)

    assert exc_info.value.status_code == 400
    assert "Only Government Staff" in exc_info.value.detail


def _link_document(db_mock, document, counts):
    """The document resolves through its parent; *counts* are its links in
    each parent association table."""
    lookup = MagicMock()
    lookup.scalar_one_or_none.return_value = document
    db_mock.execute = AsyncMock(return_value=lookup)
    db_mock.scalar = AsyncMock(side_effect=counts)


_TABLES = len(DOCUMENT_PARENT_ASSOCIATIONS)


@pytest.mark.anyio
async def test_delete_file_last_link(document_service, document_mock, db_mock):
    _link_document(db_mock, document_mock, [1] + [0] * (_TABLES - 1))

    await document_service.delete_file(1, 1, "compliance_report")

    document_service.s3_client.delete_object.assert_called_once()
    db_mock.delete.assert_called_once_with(document_mock)
    db_mock.flush.assert_called_once()


@pytest.mark.anyio
async def test_delete_file_can_defer_storage_deletion(
    document_service, document_mock, db_mock
):
    """The document row goes, but its S3 object is left for the caller to
    remove once the transaction has committed."""
    _link_document(db_mock, document_mock, [1] + [0] * (_TABLES - 1))

    file_key = await document_service.delete_file(
        1, 1, "compliance_report", defer_storage_delete=True
    )

    assert file_key == document_mock.file_key
    document_service.s3_client.delete_object.assert_not_called()
    db_mock.delete.assert_called_once_with(document_mock)


def test_delete_storage_objects_continues_after_a_failure(document_service):
    document_service.s3_client.delete_object.side_effect = [Exception("boom"), None]

    document_service.delete_storage_objects(["a", "b"])

    assert document_service.s3_client.delete_object.call_count == 2


@pytest.mark.anyio
async def test_delete_file_multiple_links(document_service, document_mock, db_mock):
    _link_document(db_mock, document_mock, [2] + [0] * (_TABLES - 1))

    await document_service.delete_file(1, 1, "compliance_report")

    document_service.s3_client.delete_object.assert_not_called()
    db_mock.delete.assert_not_called()


@pytest.mark.anyio
async def test_delete_file_counts_links_to_other_parent_types(
    document_service, document_mock, db_mock
):
    """One link here and one on another kind of parent: only this link goes."""
    _link_document(db_mock, document_mock, [1, 0, 0, 0, 1] + [0] * (_TABLES - 5))

    await document_service.delete_file(1, 1, "compliance_report")

    document_service.s3_client.delete_object.assert_not_called()
    db_mock.delete.assert_not_called()


@pytest.mark.anyio
async def test_delete_file_not_linked_to_the_parent(document_service, db_mock):
    """A document that does not hang off the authorized parent reads as
    missing, and nothing is deleted."""
    _link_document(db_mock, None, [])

    with pytest.raises(HTTPException) as exc:
        await document_service.delete_file(1, 1, "compliance_report")

    assert exc.value.status_code == 404
    document_service.s3_client.delete_object.assert_not_called()
    db_mock.delete.assert_not_called()


@pytest.mark.anyio
async def test_delete_file_preserves_cross_parent_type_reference(
    document_service, document_mock, db_mock
):
    """A document shared with another parent type keeps its file; only this
    parent's link goes, and the caller is told nothing was destroyed."""
    _link_document(db_mock, document_mock, [1, 1] + [0] * (_TABLES - 2))

    deleted = await document_service.delete_file(1, 1, "compliance_report")

    assert deleted is False
    document_service.s3_client.delete_object.assert_not_called()
    db_mock.delete.assert_not_called()


@pytest.mark.anyio
async def test_hard_delete_refuses_cross_parent_type_reference(
    document_service, document_mock, db_mock
):
    """Permanent deletion must not silently degrade to unlinking: a shared
    document is left entirely untouched and the caller is told so."""
    _link_document(db_mock, document_mock, [1, 1] + [0] * (_TABLES - 2))

    deleted = await document_service.delete_file(
        1, 1, "compliance_report", require_physical_delete=True
    )

    assert deleted is False
    document_service.s3_client.delete_object.assert_not_called()
    db_mock.delete.assert_not_called()
    # Not even the association row is removed.
    db_mock.execute.assert_awaited_once()


@pytest.mark.anyio
async def test_hard_delete_last_link_reports_physical_delete(
    document_service, document_mock, db_mock
):
    _link_document(db_mock, document_mock, [1] + [0] * (_TABLES - 1))

    deleted = await document_service.delete_file(
        1, 1, "compliance_report", require_physical_delete=True
    )

    assert deleted is True
    document_service.s3_client.delete_object.assert_called_once()
    db_mock.delete.assert_called_once_with(document_mock)


@pytest.mark.anyio
async def test_get_by_id_and_type_compliance_report(document_service, db_mock):
    # Setup
    # Create a mock result with scalars and all methods
    result_mock = MagicMock()

    # Create a mock for the scalars() method
    scalars_mock = MagicMock()
    scalars_mock.all.return_value = [MagicMock(spec=Document)]

    # Configure result.scalars() to return the scalars_mock
    result_mock.scalars.return_value = scalars_mock

    # Set up db_mock.execute to be an AsyncMock that returns result_mock
    db_mock.execute = AsyncMock(return_value=result_mock)

    # Execute
    documents = await document_service.get_by_id_and_type(1, "compliance_report")

    # Assert
    assert len(documents) == 1
    db_mock.execute.assert_called_once()


@pytest.mark.anyio
async def test_get_by_id_and_type_invalid_type(document_service):
    # Execute and Assert - just check that any exception is raised
    with pytest.raises(Exception):
        await document_service.get_by_id_and_type(1, "invalid_type")


@pytest.mark.anyio
async def test_get_object_success(document_service, document_mock, db_mock):
    # Setup
    db_mock.get_one.return_value = document_mock

    # Execute
    response, document = await document_service.get_object(1)

    # Assert
    assert document == document_mock
    db_mock.get_one.assert_called_once_with(Document, 1)
    document_service.s3_client.get_object.assert_called_once()


@pytest.mark.anyio
async def test_get_object_document_not_found(document_service, db_mock):
    # Setup
    db_mock.get_one.return_value = None

    # Execute and Assert
    with pytest.raises(HTTPException) as exc_info:
        await document_service.get_object(1)

    assert exc_info.value.status_code == 404


@pytest.mark.anyio
async def test_get_object_missing_from_storage(
    document_service, document_mock, db_mock
):
    db_mock.get_one.return_value = document_mock
    document_service.s3_client.get_object.side_effect = ClientError(
        {"Error": {"Code": "NoSuchKey", "Message": "not found"}}, "GetObject"
    )

    with pytest.raises(HTTPException) as exc_info:
        await document_service.get_object(1)

    assert exc_info.value.status_code == 404
    assert "storage" in exc_info.value.detail


@pytest.mark.anyio
async def test_copy_documents(document_service, db_mock):
    # Setup
    doc1 = MagicMock()
    doc1.document_id = 1
    doc2 = MagicMock()
    doc2.document_id = 2

    # Create a mock result object that can be iterated over
    result_mock = MagicMock()
    result_mock.all.return_value = [doc1, doc2]

    # Make db_mock.execute return our result_mock
    db_mock.execute = AsyncMock(return_value=result_mock)

    # Execute
    await document_service.copy_documents(1, 2)

    # Assert
    # We expect at least two calls (once for select, and at least once for insert)
    assert db_mock.execute.call_count >= 2


@pytest.mark.anyio
async def test_rename_file_success_ci_application(
    document_service, document_mock, db_mock
):
    mock_associated_document(db_mock, document_mock)
    document_service.get_by_id_and_type = AsyncMock(return_value=[])

    document = await document_service.rename_file(
        1, 5, "ci_application", "My Renamed Report"
    )

    assert document.display_name == "My Renamed Report.pdf"
    assert document.file_name == "test.pdf"
    db_mock.flush.assert_called_once()
    db_mock.refresh.assert_called_once_with(document_mock)


@pytest.mark.anyio
async def test_rename_file_strips_mismatched_extension(
    document_service, document_mock, db_mock
):
    mock_associated_document(db_mock, document_mock)
    document_service.get_by_id_and_type = AsyncMock(return_value=[])

    document = await document_service.rename_file(
        1, 5, "ci_application", "My Report.docx"
    )

    assert document.display_name == "My Report.pdf"


@pytest.mark.anyio
async def test_rename_file_keeps_dots_in_basename(
    document_service, document_mock, db_mock
):
    mock_associated_document(db_mock, document_mock)
    document_service.get_by_id_and_type = AsyncMock(return_value=[])

    document = await document_service.rename_file(
        1, 5, "ci_application", "2026.01 summary"
    )

    assert document.display_name == "2026.01 summary.pdf"


@pytest.mark.anyio
async def test_rename_file_without_original_extension(
    document_service, document_mock, db_mock
):
    document_mock.file_name = "report"
    mock_associated_document(db_mock, document_mock)
    document_service.get_by_id_and_type = AsyncMock(return_value=[])

    document = await document_service.rename_file(
        1, 5, "ci_application", "2026.01 summary"
    )

    assert document.display_name == "2026.01 summary"


@pytest.mark.anyio
async def test_rename_file_disabled_for_parent_type(document_service, db_mock):
    with pytest.raises(HTTPException) as exc_info:
        await document_service.rename_file(1, 5, "compliance_report", "New Name")

    assert exc_info.value.status_code == 403
    db_mock.execute.assert_not_called()


@pytest.mark.anyio
async def test_rename_file_rejects_invalid_characters(
    document_service, document_mock, db_mock
):
    mock_associated_document(db_mock, document_mock)
    document_service.get_by_id_and_type = AsyncMock(return_value=[])

    with pytest.raises(HTTPException) as exc_info:
        await document_service.rename_file(1, 5, "ci_application", "bad/name*.pdf")

    assert exc_info.value.status_code == 400


@pytest.mark.anyio
async def test_rename_file_rejects_empty_name(document_service, document_mock, db_mock):
    mock_associated_document(db_mock, document_mock)
    document_service.get_by_id_and_type = AsyncMock(return_value=[])

    with pytest.raises(HTTPException) as exc_info:
        await document_service.rename_file(1, 5, "ci_application", "   ")

    assert exc_info.value.status_code == 400


@pytest.mark.anyio
async def test_rename_file_rejects_duplicate_display_name(
    document_service, document_mock, db_mock
):
    sibling = MagicMock(spec=Document)
    sibling.document_id = 2
    sibling.file_name = "other.pdf"
    sibling.display_name = "Existing Name.pdf"

    mock_associated_document(db_mock, document_mock)
    document_service.get_by_id_and_type = AsyncMock(return_value=[sibling])

    with pytest.raises(HTTPException) as exc_info:
        await document_service.rename_file(1, 5, "ci_application", "existing name.pdf")

    assert exc_info.value.status_code == 400
    assert "already exists" in exc_info.value.detail


@pytest.mark.anyio
async def test_rename_file_document_not_associated_with_parent(
    document_service, db_mock
):
    mock_associated_document(db_mock, None)

    with pytest.raises(HTTPException) as exc_info:
        await document_service.rename_file(99, 5, "ci_application", "New Name")

    assert exc_info.value.status_code == 404


# --- Macro-enabled workbooks (#5239) -------------------------------------------


@pytest.fixture
def xlsm_upload(mock_file, db_mock):
    """A CI application upload of a real macro-enabled workbook."""
    mock_file.filename = "ghg-model.xlsm"
    # Browsers send the type lower-cased
    mock_file.content_type = "application/vnd.ms-excel.sheet.macroenabled.12"
    mock_file.file.read.return_value = xlsm_bytes(sample_vba_project())
    db_mock.get.return_value = MagicMock(ci_application_id=5)
    db_mock.refresh = AsyncMock(side_effect=lambda x: x)
    return mock_file


@pytest.mark.anyio
@patch("os.fstat")
@pytest.mark.parametrize(
    "roles, expected_status",
    [
        ([RoleEnum.CI_APPLICANT], DocumentScanStatusEnum.pending_approval),
        ([RoleEnum.GOVERNMENT, RoleEnum.ANALYST], DocumentScanStatusEnum.approved),
    ],
)
async def test_macro_workbook_upload_waits_for_approval_unless_staff(
    mock_fstat, document_service, xlsm_upload, roles, expected_status
):
    mock_fstat.return_value = MagicMock(st_size=1024)
    user = MagicMock(role_names=roles, keycloak_username="uploader")

    with patch("lcfs.services.s3.client.settings.feature_macro_uploads", True):
        result = await document_service.upload_file(
            xlsm_upload, 5, "ci_application", user
        )

    assert result.scan_status == expected_status
    assert result.scan_findings[0] == "Contains macros (1 code module)"
    assert result.mime_type == "application/vnd.ms-excel.sheet.macroEnabled.12"
    if expected_status == DocumentScanStatusEnum.approved:
        assert result.scan_reviewed_by == "uploader"
    else:
        assert result.scan_reviewed_by is None


@pytest.mark.anyio
@patch("os.fstat")
@pytest.mark.parametrize(
    "flag, parent_type",
    [(False, "ci_application"), (True, "compliance_report")],
)
async def test_macro_workbook_refused_outside_ci_or_with_flag_off(
    mock_fstat,
    document_service,
    xlsm_upload,
    user_supplier,
    compliance_report_mock,
    flag,
    parent_type,
):
    mock_fstat.return_value = MagicMock(st_size=1024)
    document_service.compliance_report_repo.get_compliance_report_by_id.return_value = (
        compliance_report_mock
    )

    with patch("lcfs.services.s3.client.settings.feature_macro_uploads", flag):
        with pytest.raises(HTTPException) as exc_info:
            await document_service.upload_file(
                xlsm_upload, 5, parent_type, user_supplier
            )

    assert exc_info.value.status_code == 400
    assert "not allowed" in exc_info.value.detail
    document_service.s3_client.upload_fileobj.assert_not_called()


@pytest.mark.anyio
@patch("os.fstat")
async def test_blocked_macro_workbook_is_not_stored(
    mock_fstat, document_service, xlsm_upload, user_supplier
):
    mock_fstat.return_value = MagicMock(st_size=1024)
    blocked = MacroReport(findings=[], block_reason="Altered macro code")

    with patch("lcfs.services.s3.client.settings.feature_macro_uploads", True), patch(
        "lcfs.services.s3.client.analyze_workbook_macros", return_value=blocked
    ):
        with pytest.raises(FileRejectedException) as exc_info:
            await document_service.upload_file(
                xlsm_upload, 5, "ci_application", user_supplier
            )

    assert exc_info.value.detail == "Altered macro code"
    document_service.s3_client.upload_fileobj.assert_not_called()


def _locked_row(document):
    result = MagicMock()
    result.scalar_one.return_value = document
    return result


@pytest.mark.anyio
@pytest.mark.parametrize("approve", [True, False])
async def test_review_scan_records_the_decision(document_service, approve):
    document = Document(
        document_id=7, scan_status=DocumentScanStatusEnum.pending_approval
    )
    document_service.get_by_id_and_type = AsyncMock(return_value=[document])
    document_service.db.execute = AsyncMock(return_value=_locked_row(document))
    document_service.db.refresh = AsyncMock(side_effect=lambda x: x)
    admin = MagicMock(keycloak_username="admin1")

    result = await document_service.review_scan(7, 5, "ci_application", approve, admin)

    assert result.scan_status == (
        DocumentScanStatusEnum.approved if approve else DocumentScanStatusEnum.rejected
    )
    assert result.scan_reviewed_by == "admin1"
    assert result.scan_reviewed_date is not None


@pytest.mark.anyio
async def test_review_scan_only_for_files_waiting_for_approval(document_service):
    document = Document(document_id=7, scan_status=DocumentScanStatusEnum.clean)
    document_service.get_by_id_and_type = AsyncMock(return_value=[document])
    document_service.db.execute = AsyncMock(return_value=_locked_row(document))

    with pytest.raises(HTTPException) as exc_info:
        await document_service.review_scan(
            7, 5, "ci_application", True, MagicMock(keycloak_username="admin1")
        )

    assert exc_info.value.status_code == 400


@pytest.mark.anyio
async def test_review_scan_scoped_to_the_parent(document_service):
    document_service.get_by_id_and_type = AsyncMock(return_value=[])

    with pytest.raises(DataNotFoundException):
        await document_service.review_scan(
            7, 5, "ci_application", True, MagicMock(keycloak_username="admin1")
        )


@pytest.mark.anyio
async def test_review_scan_rechecks_the_locked_row(document_service):
    # The parent's listing still shows the file waiting, but another
    # administrator decided it first: the locked, reloaded row wins.
    listed = Document(
        document_id=7, scan_status=DocumentScanStatusEnum.pending_approval
    )
    decided = Document(document_id=7, scan_status=DocumentScanStatusEnum.rejected)
    document_service.get_by_id_and_type = AsyncMock(return_value=[listed])
    document_service.db.execute = AsyncMock(return_value=_locked_row(decided))

    with pytest.raises(HTTPException) as exc_info:
        await document_service.review_scan(
            7, 5, "ci_application", True, MagicMock(keycloak_username="admin2")
        )

    assert exc_info.value.status_code == 400
    assert decided.scan_status == DocumentScanStatusEnum.rejected
    statement = document_service.db.execute.await_args.args[0]
    sql = str(statement.compile(dialect=postgresql.dialect()))
    assert sql.rstrip().endswith("FOR UPDATE")
    assert statement.get_execution_options()["populate_existing"] is True


@pytest.mark.anyio
async def test_shared_submission_document_is_not_destroyed(
    document_service, document_mock, db_mock
):
    counts = [0] * _TABLES
    keys = list(DOCUMENT_PARENT_ASSOCIATIONS)
    counts[keys.index("compliance_report")] = 1
    counts[keys.index("daEocSubmission")] = 1
    _link_document(db_mock, document_mock, counts)
    assert await document_service.delete_file(1, 1, "compliance_report") is False
    document_service.s3_client.delete_object.assert_not_called()
    db_mock.delete.assert_not_called()


@pytest.mark.anyio
async def test_a_file_a_request_holds_is_not_destroyed(
    document_service, document_mock, db_mock
):
    """A file added answering a request for additional information (#5545)
    is the request's as well as the DA's. Binned during a later revision, it
    cannot be deleted for good: the request's history still lists it."""
    counts = [0] * _TABLES
    keys = list(DOCUMENT_PARENT_ASSOCIATIONS)
    counts[keys.index("designatedAction")] = 1
    counts[keys.index("daEocInformationRequest")] = 1
    _link_document(db_mock, document_mock, counts)
    assert (
        await document_service.delete_file(
            1, 1, "designatedAction", require_physical_delete=True
        )
        is False
    )
    document_service.s3_client.delete_object.assert_not_called()
    db_mock.delete.assert_not_called()
