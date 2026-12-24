import io
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, UploadFile
from starlette import status
from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatusEnum
from lcfs.db.models.document.Document import DocumentScanStatusEnum
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    RECORD_KIND_AGREEMENT,
    RECORD_KIND_LEGACY_AWARD,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementStatus import (
    InitiativeAgreementStatusEnum,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.services.clamav.client import (
    FileTooLargeToScanException,
    ScanUnavailableException,
    VirusScanException,
)
from lcfs.services.file_inspection import FileRejectedException
from lcfs.services.s3.client import DocumentService
from lcfs.web.api.compliance_report.validation import ComplianceReportValidation
from lcfs.web.api.initiative_agreement.validation import InitiativeAgreementValidation
from lcfs.web.api.admin_adjustment.validation import AdminAdjustmentValidation
from lcfs.web.api.document.access import ci_application_validator


class DummyDocument:
    def __init__(self, file_name: str, document_id: int, file_size: int):
        self.file_name = file_name
        self.document_id = document_id
        self.file_size = file_size
        self.display_name = None
        self.create_date = "2024-01-01T00:00:00Z"
        self.create_user = "tester"
        self.scan_status = DocumentScanStatusEnum.clean


class FakeDocumentService:
    async def get_by_id_and_type(self, parent_id: int, parent_type: str):
        return [
            {
                "document_id": 1,
                "file_name": "test.pdf",
                "file_size": 123,
                "create_date": "2024-01-01T00:00:00Z",
                "create_user": "tester",
            }
        ]

    async def upload_file(
        self,
        file: UploadFile,
        parent_id: int,
        parent_type: str,
        user,
        document_category=None,
        replace_document_id=None,
    ):
        return {
            "document_id": 2,
            "file_name": "uploaded.pdf",
            "file_size": 456,
            "create_date": "2024-01-01T00:00:00Z",
            "create_user": "tester",
        }

    async def get_uploading_organization_codes(self, usernames):
        # tester belongs to a supplier organization in these fixtures.
        return {"tester": "ABCD"} if "tester" in usernames else {}

    async def get_object(self, document_id: int):
        file = {
            "ContentLength": 789,
            # Wrap the bytes in a list so that iteration yields a bytes chunk.
            "Body": [b"streamed content"],
            "ContentType": "application/pdf",
        }
        document = DummyDocument("document.pdf", document_id=10, file_size=789)
        return file, document

    async def get_object_for_parent(
        self, document_id: int, parent_id: int, parent_type: str
    ):
        # Mirrors the real service: the document must belong to the parent.
        FakeDocumentService.last_scoped_fetch = {
            "document_id": document_id,
            "parent_id": parent_id,
            "parent_type": parent_type,
        }
        return await self.get_object(document_id)

    async def delete_file(self, document_id: int, parent_id: int, parent_type: str):
        return

    async def get_designated_action_agreement_id(self, parent_id: int):
        # An action's audience is its agreement's audience.
        return 2

    async def rename_file(
        self, document_id: int, parent_id: int, parent_type: str, display_name: str
    ):
        FakeDocumentService.last_rename = {
            "document_id": document_id,
            "parent_id": parent_id,
            "parent_type": parent_type,
            "display_name": display_name,
        }
        document = DummyDocument("stored.pdf", document_id=document_id, file_size=789)
        document.display_name = display_name
        return document

    async def verify_internal_comment_access(self, parent_id, user, write=False):
        # Records the most recent call so tests can assert the view invoked
        # the internal-comment access check.
        FakeDocumentService.last_internal_comment_access = {
            "parent_id": parent_id,
            "write": write,
        }
        return None


class FakeForbiddenDocumentService(FakeDocumentService):
    async def verify_internal_comment_access(self, parent_id, user, write=False):
        from fastapi import HTTPException

        raise HTTPException(status_code=403, detail="Forbidden resource")


class FakeComplianceReportValidation:
    async def validate_compliance_report_access(self, report):
        return

    async def validate_organization_access(self, parent_id: int):
        return SimpleNamespace(
            current_status=SimpleNamespace(status=ComplianceReportStatusEnum.Draft)
        )


class FakeInitiativeAgreementRepo:
    # Ordinary document tests use a modern agreement. Legacy behavior is
    # enabled explicitly by the record-kind test below.
    record_kind = RECORD_KIND_AGREEMENT

    async def get_initiative_agreement_by_id(self, initiative_agreement_id: int):
        return SimpleNamespace(
            record_kind=FakeInitiativeAgreementRepo.record_kind,
            current_status=SimpleNamespace(
                status=InitiativeAgreementStatusEnum.Approved
            ),
        )


class FakeInitiativeAgreementValidation:
    last_write_parent_id = None

    def __init__(self):
        self.repo = FakeInitiativeAgreementRepo()
        self.service = self

    async def validate_eoc_write(self, parent_id: int):
        type(self).last_write_parent_id = parent_id

    async def validate_organization_access(self, parent_id: int):
        return await self.repo.get_initiative_agreement_by_id(parent_id)

    async def validate_package_document_write(self, *args, **kwargs):
        # The package lock (#5554) has its own tests.
        return


class FakeAdminAdjustmentValidation:
    async def validate_organization_access(self, parent_id: int):
        return


@pytest.fixture(autouse=True)
def override_dependencies(fastapi_app):
    fastapi_app.dependency_overrides[DocumentService] = lambda: FakeDocumentService()
    fastapi_app.dependency_overrides[ComplianceReportValidation] = (
        lambda: FakeComplianceReportValidation()
    )
    fastapi_app.dependency_overrides[InitiativeAgreementValidation] = (
        lambda: FakeInitiativeAgreementValidation()
    )
    fastapi_app.dependency_overrides[AdminAdjustmentValidation] = (
        lambda: FakeAdminAdjustmentValidation()
    )
    yield
    fastapi_app.dependency_overrides = {}


@pytest.fixture(autouse=True)
def mock_user(fastapi_app, set_mock_user):
    # Set the request user with the SUPPLIER role.
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])


@pytest.mark.anyio
async def test_get_all_documents(fastapi_app, client, set_mock_user):
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])
    url = fastapi_app.url_path_for(
        "get_all_documents", parent_type="compliance_report", parent_id=1
    )
    response = await client.get(url)
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 1
    doc = data[0]
    # Assert using alias keys as returned in JSON.
    assert doc["documentId"] == 1
    assert doc["fileName"] == "test.pdf"
    assert doc["fileSize"] == 123
    assert doc["createDate"] == "2024-01-01T00:00:00Z"
    assert doc["createUser"] == "tester"
    assert doc["uploadingOrganizationCode"] == "ABCD"


@pytest.mark.anyio
async def test_upload_file_success(fastapi_app, client, set_mock_user):
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])
    url = fastapi_app.url_path_for(
        "upload_file", parent_type="compliance_report", parent_id=1
    )
    file_content = b"file content"
    files = {"file": ("test.txt", io.BytesIO(file_content), "text/plain")}
    response = await client.post(url, files=files)
    assert response.status_code == status.HTTP_201_CREATED

    data = response.json()
    assert data["documentId"] == 2
    assert data["fileName"] == "uploaded.pdf"
    assert data["fileSize"] == 456
    assert data["createDate"] == "2024-01-01T00:00:00Z"
    assert data["createUser"] == "tester"


@pytest.mark.anyio
async def test_upload_file_uses_shared_write_access_rules(
    fastapi_app, client, set_mock_user
):
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER])
    url = fastapi_app.url_path_for(
        "upload_file", parent_type="designatedAction", parent_id=1
    )
    files = {"file": ("test.txt", io.BytesIO(b"file content"), "text/plain")}

    response = await client.post(url, files=files)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json()["detail"] == "Insufficient permissions"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "exception, expected_status, expected_detail",
    [
        (
            VirusScanException(),
            422,
            "Viruses detected in file, please upload another",
        ),
        (FileTooLargeToScanException(), 422, FileTooLargeToScanException.detail),
        (ScanUnavailableException(), 503, ScanUnavailableException.detail),
        (FileRejectedException("Contents don't match"), 400, "Contents don't match"),
    ],
)
async def test_upload_file_scan_outcomes(
    fastapi_app,
    client,
    set_mock_user,
    monkeypatch,
    exception,
    expected_status,
    expected_detail,
):
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    async def refuse(self, *args, **kwargs):
        raise exception

    monkeypatch.setattr(FakeDocumentService, "upload_file", refuse)
    url = fastapi_app.url_path_for(
        "upload_file", parent_type="compliance_report", parent_id=1
    )
    files = {"file": ("test.txt", io.BytesIO(b"file content"), "text/plain")}

    response = await client.post(url, files=files)

    assert response.status_code == expected_status
    assert response.json()["detail"] == expected_detail


@pytest.mark.anyio
async def test_upload_file_missing_file(fastapi_app, client):
    url = fastapi_app.url_path_for(
        "upload_file", parent_type="compliance_report", parent_id=1
    )
    # Not sending a file triggers a validation error.
    response = await client.post(url, data={})
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.anyio
async def test_stream_document_compliance_report(fastapi_app, client, set_mock_user):
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])
    url = fastapi_app.url_path_for(
        "stream_document", parent_type="compliance_report", parent_id=1, document_id=10
    )
    response = await client.get(url)
    assert response.status_code == status.HTTP_200_OK

    cd = response.headers.get("Content-Disposition")
    assert cd == "attachment; filename=\"document.pdf\"; filename*=UTF-8''document.pdf"
    cl = response.headers.get("content-length")
    assert cl == "789"
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("Content-Security-Policy") == "sandbox"

    body = await response.aread()
    assert body == b"streamed content"


@pytest.mark.anyio
async def test_stream_document_initiative_agreement(fastapi_app, client, set_mock_user):
    # The record is a modern IA; base Government access does not authorize
    # its package attachments.
    set_mock_user(fastapi_app, [RoleEnum.IA_ANALYST, RoleEnum.GOVERNMENT])
    url = fastapi_app.url_path_for(
        "stream_document",
        parent_type="initiativeAgreement",
        parent_id=2,
        document_id=20,
    )
    response = await client.get(url)
    assert response.status_code == status.HTTP_200_OK

    cd = response.headers.get("Content-Disposition")
    assert cd == "attachment; filename=\"document.pdf\"; filename*=UTF-8''document.pdf"
    cl = response.headers.get("content-length")
    assert cl == "789"

    body = await response.aread()
    assert body == b"streamed content"


@pytest.mark.anyio
async def test_stream_document_filename_outside_latin1(
    fastapi_app, client, set_mock_user
):
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    class NonLatin1FilenameDocumentService(FakeDocumentService):
        async def get_object(self, document_id: int):
            file = {
                "ContentLength": 789,
                "Body": [b"streamed content"],
                "ContentType": "image/png",
            }
            document = DummyDocument(
                "Screenshot 2026-08-13 at 11.33.24\u202fAM.png",
                document_id=10,
                file_size=789,
            )
            return file, document

    fastapi_app.dependency_overrides[DocumentService] = (
        lambda: NonLatin1FilenameDocumentService()
    )

    url = fastapi_app.url_path_for(
        "stream_document", parent_type="compliance_report", parent_id=1, document_id=10
    )
    response = await client.get(url)

    assert response.status_code == status.HTTP_200_OK
    cd = response.headers.get("Content-Disposition")
    assert cd is not None
    assert "filename*=UTF-8''" in cd
    body = await response.aread()
    assert body == b"streamed content"


@pytest.mark.anyio
async def test_stream_document_admin_adjustment(fastapi_app, client, set_mock_user):
    set_mock_user(fastapi_app, [RoleEnum.ANALYST, RoleEnum.GOVERNMENT])
    url = fastapi_app.url_path_for(
        "stream_document", parent_type="adminAdjustment", parent_id=3, document_id=30
    )
    response = await client.get(url)
    assert response.status_code == status.HTTP_200_OK

    cd = response.headers.get("Content-Disposition")
    assert cd == "attachment; filename=\"document.pdf\"; filename*=UTF-8''document.pdf"
    cl = response.headers.get("content-length")
    assert cl == "789"

    body = await response.aread()
    assert body == b"streamed content"


@pytest.mark.anyio
@pytest.mark.parametrize("parent_type", ["ci_application", "fuel_production_facility"])
async def test_signing_authority_can_read_own_ci_parent_documents(
    fastapi_app, client, set_mock_user, parent_type
):
    class SameOrganizationCIValidation:
        async def validate_access(self, parent_id):
            if parent_id != 1:
                raise HTTPException(status_code=403)

        async def validate_facility_access(self, parent_id, write=False):
            if parent_id != 1:
                raise HTTPException(status_code=403)

    _set_exact_document_roles(fastapi_app, set_mock_user, [RoleEnum.SIGNING_AUTHORITY])
    fastapi_app.dependency_overrides[ci_application_validator] = (
        lambda: SameOrganizationCIValidation()
    )
    listed = await client.get(
        fastapi_app.url_path_for(
            "get_all_documents", parent_type=parent_type, parent_id=1
        )
    )
    streamed = await client.get(
        fastapi_app.url_path_for(
            "stream_document",
            parent_type=parent_type,
            parent_id=1,
            document_id=10,
        )
    )
    other_parent = await client.get(
        fastapi_app.url_path_for(
            "get_all_documents", parent_type=parent_type, parent_id=2
        )
    )

    assert listed.status_code == status.HTTP_200_OK
    assert streamed.status_code == status.HTTP_200_OK
    assert other_parent.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
@pytest.mark.parametrize("parent_type", ["ci_application", "fuel_production_facility"])
@pytest.mark.parametrize("operation", ["upload", "rename"])
async def test_signing_authority_cannot_write_ci_parent_documents(
    fastapi_app, client, set_mock_user, parent_type, operation
):
    _set_exact_document_roles(fastapi_app, set_mock_user, [RoleEnum.SIGNING_AUTHORITY])
    if operation == "upload":
        url = fastapi_app.url_path_for(
            "upload_file", parent_type=parent_type, parent_id=1
        )
        response = await client.post(
            url, files={"file": ("evidence.pdf", b"test", "application/pdf")}
        )
    else:
        url = fastapi_app.url_path_for(
            "rename_file",
            parent_type=parent_type,
            parent_id=1,
            document_id=10,
        )
        response = await client.put(url, json={"displayName": "Signed.pdf"})

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("parent_type", "roles"),
    [
        (
            "compliance_report",
            [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
        ),
        ("initiativeAgreement", [RoleEnum.GOVERNMENT]),
        ("administrativeAdjustment", [RoleEnum.GOVERNMENT]),
        ("ci_application", [RoleEnum.ANALYST]),
    ],
)
async def test_delete_file_routes_bin_enabled_types_to_the_bin(
    fastapi_app, client, set_mock_user, parent_type, roles
):
    set_mock_user(fastapi_app, roles)
    url = fastapi_app.url_path_for(
        "delete_file", parent_type=parent_type, parent_id=1, document_id=100
    )
    response = await client.delete(url)
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_delete_file_invalid_parent_type(fastapi_app, client, set_mock_user):
    """
    An unsupported parent type is refused with a 403 response. This used to
    raise http.client.HTTPException, which is not an HTTP error class, so the
    exception escaped the handler and surfaced as an unhandled server error.

    The wording now comes from the shared parent-access guard, which this
    route delegates to rather than carrying its own copy of the dispatch.
    """
    set_mock_user(fastapi_app, [RoleEnum.ANALYST, RoleEnum.GOVERNMENT])
    url = fastapi_app.url_path_for(
        "delete_file", parent_type="invalid", parent_id=1, document_id=100
    )
    response = await client.delete(url)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json()["detail"] == "Forbidden resource"


@pytest.mark.anyio
@pytest.mark.parametrize("operation", ["upload", "rename", "delete"])
async def test_document_writes_reject_read_only_role(
    fastapi_app, client, set_mock_user, operation
):
    set_mock_user(fastapi_app, [RoleEnum.READ_ONLY])

    if operation == "upload":
        url = fastapi_app.url_path_for(
            "upload_file", parent_type="compliance_report", parent_id=1
        )
        response = await client.post(
            url, files={"file": ("note.pdf", io.BytesIO(b"data"), "application/pdf")}
        )
    else:
        url = fastapi_app.url_path_for(
            "rename_file" if operation == "rename" else "delete_file",
            parent_type="compliance_report",
            parent_id=1,
            document_id=100,
        )
        if operation == "rename":
            response = await client.put(url, json={"displayName": "note.pdf"})
        else:
            response = await client.delete(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json()["detail"] == "Insufficient permissions"


@pytest.mark.anyio
async def test_delete_file_supplier_requires_draft_compliance_report(
    fastapi_app, client, set_mock_user
):
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    class SubmittedComplianceReportValidation(FakeComplianceReportValidation):
        async def validate_organization_access(self, parent_id: int):
            return SimpleNamespace(
                current_status=SimpleNamespace(
                    status=ComplianceReportStatusEnum.Submitted
                )
            )

    fastapi_app.dependency_overrides[ComplianceReportValidation] = (
        lambda: SubmittedComplianceReportValidation()
    )

    class FailingDocumentService(FakeDocumentService):
        async def delete_file(self, *args, **kwargs):
            pytest.fail("delete_file must not run when the report is not editable")

    fastapi_app.dependency_overrides[DocumentService] = lambda: FailingDocumentService()
    url = fastapi_app.url_path_for(
        "delete_file", parent_type="compliance_report", parent_id=1, document_id=100
    )

    response = await client.delete(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json()["detail"] == "Forbidden resource"


class FakeRecordingDocumentService(FakeDocumentService):
    """Records physical deletes so a test can prove none happened."""

    deleted = []

    async def delete_file(self, document_id: int, parent_id: int, parent_type: str):
        FakeRecordingDocumentService.deleted.append(
            (parent_type, parent_id, document_id)
        )


@pytest.mark.anyio
async def test_delete_file_refuses_folder_enabled_parent_type(
    fastapi_app, client, set_mock_user
):
    """
    Designated actions delete through the document bin, whose hard-delete
    route only lets the file's owner destroy a file they themselves binned.
    This shared route destroys the S3 object on parent access alone, so a
    user who merely shares the agreement could use it to bypass those
    ownership checks. It must refuse folder-enabled parents outright, before
    even resolving parent access, and nothing may reach the service.
    """
    set_mock_user(fastapi_app, [RoleEnum.IA_ANALYST])
    FakeRecordingDocumentService.deleted = []
    fastapi_app.dependency_overrides[DocumentService] = (
        lambda: FakeRecordingDocumentService()
    )

    url = fastapi_app.url_path_for(
        "delete_file", parent_type="designatedAction", parent_id=1, document_id=100
    )
    response = await client.delete(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json()["detail"] == "Forbidden resource"
    assert FakeRecordingDocumentService.deleted == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    "record_kind",
    [
        RECORD_KIND_AGREEMENT,
        # Legacy awards share the parent type and now use the same bin.
        RECORD_KIND_LEGACY_AWARD,
    ],
)
async def test_delete_file_initiative_agreement_by_record_kind(
    fastapi_app,
    client,
    set_mock_user,
    monkeypatch,
    record_kind,
):
    set_mock_user(fastapi_app, [RoleEnum.IA_ANALYST, RoleEnum.GOVERNMENT])
    monkeypatch.setattr(FakeInitiativeAgreementRepo, "record_kind", record_kind)
    FakeRecordingDocumentService.deleted = []
    fastapi_app.dependency_overrides[DocumentService] = (
        lambda: FakeRecordingDocumentService()
    )

    url = fastapi_app.url_path_for(
        "delete_file", parent_type="initiativeAgreement", parent_id=1, document_id=100
    )
    response = await client.delete(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert FakeRecordingDocumentService.deleted == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    "record_kind,role,expected_status",
    [
        (RECORD_KIND_LEGACY_AWARD, RoleEnum.TRANSFER, status.HTTP_200_OK),
        (RECORD_KIND_LEGACY_AWARD, RoleEnum.CI_APPLICANT, status.HTTP_403_FORBIDDEN),
        (RECORD_KIND_AGREEMENT, RoleEnum.TRANSFER, status.HTTP_403_FORBIDDEN),
        (RECORD_KIND_AGREEMENT, RoleEnum.IA_PROPONENT, status.HTTP_200_OK),
    ],
)
async def test_initiative_agreement_document_read_roles_follow_record_kind(
    fastapi_app,
    client,
    set_mock_user,
    monkeypatch,
    record_kind,
    role,
    expected_status,
):
    monkeypatch.setattr(FakeInitiativeAgreementRepo, "record_kind", record_kind)
    _set_exact_document_roles(fastapi_app, set_mock_user, [role])

    url = fastapi_app.url_path_for(
        "get_all_documents", parent_type="initiativeAgreement", parent_id=1
    )
    response = await client.get(url)

    assert response.status_code == expected_status


@pytest.mark.anyio
@pytest.mark.parametrize("operation", ["upload", "rename"])
async def test_general_analyst_cannot_write_modern_agreement_documents(
    fastapi_app, client, set_mock_user, operation
):
    _set_exact_document_roles(fastapi_app, set_mock_user, [RoleEnum.ANALYST])
    if operation == "upload":
        url = fastapi_app.url_path_for(
            "upload_file", parent_type="initiativeAgreement", parent_id=1
        )
        response = await client.post(
            url, files={"file": ("agreement.pdf", b"test", "application/pdf")}
        )
    else:
        url = fastapi_app.url_path_for(
            "rename_file",
            parent_type="initiativeAgreement",
            parent_id=1,
            document_id=88,
        )
        response = await client.put(url, json={"displayName": "Changed.pdf"})

    assert response.status_code == status.HTTP_403_FORBIDDEN


# --- internal_comment attachments (issue #4514) ------------------------------


@pytest.mark.anyio
async def test_get_all_documents_internal_comment(fastapi_app, client):
    FakeDocumentService.last_internal_comment_access = None
    url = fastapi_app.url_path_for(
        "get_all_documents", parent_type="internal_comment", parent_id=7
    )
    response = await client.get(url)
    assert response.status_code == status.HTTP_200_OK
    assert isinstance(response.json(), list)
    # The read access check ran with write=False.
    assert FakeDocumentService.last_internal_comment_access == {
        "parent_id": 7,
        "write": False,
    }


@pytest.mark.anyio
@pytest.mark.parametrize(
    "role", [RoleEnum.LCJFIP_APPLICANT, RoleEnum.LCJFIP_ADMINISTRATOR]
)
async def test_lcjfip_role_can_access_comment_attachments_only(
    fastapi_app, client, set_mock_user, role
):
    set_mock_user(fastapi_app, [role])
    comment_url = fastapi_app.url_path_for(
        "get_all_documents", parent_type="internal_comment", parent_id=7
    )
    report_url = fastapi_app.url_path_for(
        "get_all_documents", parent_type="compliance_report", parent_id=1
    )
    report_delete_url = fastapi_app.url_path_for(
        "delete_file", parent_type="compliance_report", parent_id=1, document_id=100
    )
    files = {"file": ("note.pdf", io.BytesIO(b"data"), "application/pdf")}

    assert (await client.get(comment_url)).status_code == status.HTTP_200_OK
    assert (
        await client.post(comment_url, files=files)
    ).status_code == status.HTTP_201_CREATED
    assert (await client.get(report_url)).status_code == status.HTTP_403_FORBIDDEN
    assert (
        await client.delete(report_delete_url)
    ).status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_upload_file_internal_comment(fastapi_app, client):
    url = fastapi_app.url_path_for(
        "upload_file", parent_type="internal_comment", parent_id=7
    )
    files = {"file": ("note.pdf", io.BytesIO(b"data"), "application/pdf")}
    response = await client.post(url, files=files)
    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["documentId"] == 2


@pytest.mark.anyio
async def test_delete_file_internal_comment_must_use_the_bin(fastapi_app, client):
    FakeDocumentService.last_internal_comment_access = None
    url = fastapi_app.url_path_for(
        "delete_file", parent_type="internal_comment", parent_id=7, document_id=100
    )
    response = await client.delete(url)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    # The direct route refuses bin-enabled types before parent authorization.
    assert FakeDocumentService.last_internal_comment_access is None


@pytest.mark.anyio
async def test_get_internal_comment_documents_forbidden(fastapi_app, client):
    # When the access check rejects, the endpoint returns a 403 response.
    fastapi_app.dependency_overrides[DocumentService] = (
        lambda: FakeForbiddenDocumentService()
    )
    url = fastapi_app.url_path_for(
        "get_all_documents", parent_type="internal_comment", parent_id=7
    )
    response = await client.get(url)
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_rename_file_for_designated_action(fastapi_app, client, set_mock_user):
    """
    Renaming a designated action's document is allowed.

    The rename route used to carry its own copy of the parent-access
    dispatch, and that copy never learned about designatedAction — so every
    rename on the initiative agreements document tree fell through to the
    catch-all 403. It delegates to the shared guard now.
    """
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST])
    url = fastapi_app.url_path_for(
        "rename_file",
        parent_type="designatedAction",
        parent_id=9,
        document_id=88,
    )
    response = await client.put(url, json={"displayName": "Signed permit.pdf"})

    assert response.status_code == status.HTTP_200_OK
    # The stored name is untouched — a rename sets display_name, so the S3
    # object keeps the key it was written under.
    assert response.json()["displayName"] == "Signed permit.pdf"
    assert response.json()["fileName"] == "stored.pdf"
    assert FakeDocumentService.last_rename["display_name"] == "Signed permit.pdf"
    assert FakeInitiativeAgreementValidation.last_write_parent_id == 9


@pytest.mark.anyio
async def test_rename_file_rejects_an_unsupported_parent_type(fastapi_app, client):
    url = fastapi_app.url_path_for(
        "rename_file", parent_type="invalid", parent_id=1, document_id=100
    )
    response = await client.put(url, json={"displayName": "anything.pdf"})

    assert response.status_code == status.HTTP_403_FORBIDDEN


def _set_exact_document_roles(application, set_mock_user, roles):
    """Exercise IA-only permission grants without the fixture's Supplier role."""
    application.middleware_stack = None
    set_mock_user(application, roles, {"organization_id": 1})
    backend = next(
        item.kwargs["backend"]
        for item in application.user_middleware
        if "backend" in item.kwargs
    )
    authenticate = backend.authenticate

    async def exact_authenticate(request):
        credentials, user = await authenticate(request)
        user.user_roles = [link for link in user.user_roles if link.role.name in roles]
        return credentials, user

    backend.authenticate = exact_authenticate


@pytest.mark.anyio
@pytest.mark.parametrize("role", [RoleEnum.IA_PROPONENT, RoleEnum.IA_SIGNER])
@pytest.mark.parametrize(
    "parent_type",
    [
        "compliance_report",
        "initiativeAgreement",
        "charging_site",
        "ci_application",
        "adminAdjustment",
        "internal_comment",
    ],
)
@pytest.mark.parametrize("operation", ["upload", "rename"])
async def test_ia_only_document_write_roles_do_not_grant_other_parent_access(
    fastapi_app, client, set_mock_user, role, parent_type, operation
):
    # The user and allowed parent validators are in the same organization;
    # a missing legacy role must still be rejected before any document write.
    _set_exact_document_roles(fastapi_app, set_mock_user, [role])
    if operation == "upload":
        url = fastapi_app.url_path_for(
            "upload_file", parent_type=parent_type, parent_id=1
        )
        response = await client.post(
            url, files={"file": ("evidence.pdf", b"test", "application/pdf")}
        )
    else:
        url = fastapi_app.url_path_for(
            "rename_file", parent_type=parent_type, parent_id=1, document_id=88
        )
        response = await client.put(url, json={"displayName": "Changed.pdf"})
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
@pytest.mark.parametrize("role", [RoleEnum.IA_PROPONENT, RoleEnum.IA_SIGNER])
@pytest.mark.parametrize("operation", ["upload", "rename"])
async def test_ia_only_document_write_roles_allow_designated_action(
    fastapi_app, client, set_mock_user, monkeypatch, role, operation
):
    """SEC-016's exception: a proponent or signer changes their own evidence
    of completion on a designated action."""
    _set_exact_document_roles(fastapi_app, set_mock_user, [role])
    FakeInitiativeAgreementValidation.last_write_parent_id = None

    async def owned_document(self, *args):
        document = DummyDocument("stored.pdf", 88, 123)
        document.create_user = "mockuser"
        return document

    monkeypatch.setattr(
        FakeDocumentService, "_get_document_for_parent", owned_document, raising=False
    )
    if operation == "upload":
        url = fastapi_app.url_path_for(
            "upload_file", parent_type="designatedAction", parent_id=9
        )
        response = await client.post(
            url, files={"file": ("evidence.pdf", b"test", "application/pdf")}
        )
        assert response.status_code == status.HTTP_201_CREATED
    else:
        url = fastapi_app.url_path_for(
            "rename_file", parent_type="designatedAction", parent_id=9, document_id=88
        )
        response = await client.put(url, json={"displayName": "Signed.pdf"})
        assert response.status_code == status.HTTP_200_OK
    # The EOC lock was consulted for the action.
    assert FakeInitiativeAgreementValidation.last_write_parent_id == 9


@pytest.mark.anyio
@pytest.mark.parametrize(
    "roles",
    [
        [RoleEnum.SUPPLIER],
        [RoleEnum.CI_APPLICANT],
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
    ],
    ids=["supplier", "ci_applicant", "compliance_reporting"],
)
@pytest.mark.parametrize("operation", ["upload", "rename"])
async def test_other_bceid_roles_cannot_change_designated_action_files(
    fastapi_app, client, set_mock_user, roles, operation
):
    """SEC-016 still holds for every non-government role but the two
    evidence of completion roles."""
    _set_exact_document_roles(fastapi_app, set_mock_user, roles)
    FakeInitiativeAgreementValidation.last_write_parent_id = None
    if operation == "upload":
        url = fastapi_app.url_path_for(
            "upload_file", parent_type="designatedAction", parent_id=9
        )
        response = await client.post(
            url, files={"file": ("evidence.pdf", b"test", "application/pdf")}
        )
    else:
        url = fastapi_app.url_path_for(
            "rename_file", parent_type="designatedAction", parent_id=9, document_id=88
        )
        response = await client.put(url, json={"displayName": "Changed.pdf"})
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert FakeInitiativeAgreementValidation.last_write_parent_id is None


@pytest.mark.anyio
@pytest.mark.parametrize(
    "roles",
    [
        [RoleEnum.IA_PROPONENT, RoleEnum.SUPPLIER],
        [RoleEnum.IA_SIGNER, RoleEnum.SUPPLIER],
    ],
    ids=["proponent", "signer"],
)
@pytest.mark.parametrize("operation", ["upload", "rename"])
async def test_ia_roles_cannot_change_agreement_files(
    fastapi_app, client, set_mock_user, roles, operation
):
    """The exception covers a designated action's evidence only: the
    agreement's own files stay government-only to change."""
    _set_exact_document_roles(fastapi_app, set_mock_user, roles)
    if operation == "upload":
        url = fastapi_app.url_path_for(
            "upload_file", parent_type="initiativeAgreement", parent_id=1
        )
        response = await client.post(
            url, files={"file": ("evidence.pdf", b"test", "application/pdf")}
        )
    else:
        url = fastapi_app.url_path_for(
            "rename_file",
            parent_type="initiativeAgreement",
            parent_id=1,
            document_id=88,
        )
        response = await client.put(url, json={"displayName": "Changed.pdf"})
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
@pytest.mark.parametrize("role", [RoleEnum.IA_PROPONENT, RoleEnum.IA_SIGNER])
async def test_ia_roles_rename_only_files_they_created(
    fastapi_app, client, set_mock_user, monkeypatch, role
):
    _set_exact_document_roles(fastapi_app, set_mock_user, [role])

    async def government_document(self, *args):
        document = DummyDocument("permit.pdf", 88, 123)
        document.create_user = "analyst"
        return document

    monkeypatch.setattr(
        FakeDocumentService,
        "_get_document_for_parent",
        government_document,
        raising=False,
    )
    FakeDocumentService.last_rename = None
    url = fastapi_app.url_path_for(
        "rename_file", parent_type="designatedAction", parent_id=9, document_id=88
    )
    response = await client.put(url, json={"displayName": "Changed.pdf"})

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert FakeDocumentService.last_rename is None


@pytest.mark.anyio
@pytest.mark.parametrize("operation", ["upload", "rename"])
async def test_ia_evidence_writes_stop_at_the_eoc_lock(
    fastapi_app, client, set_mock_user, monkeypatch, operation
):
    """Once the submission is locked, validate_eoc_write refuses the write
    and nothing reaches storage."""
    from fastapi import HTTPException

    _set_exact_document_roles(fastapi_app, set_mock_user, [RoleEnum.IA_PROPONENT])

    async def locked(self, parent_id):
        raise HTTPException(
            status_code=409,
            detail="This evidence is read-only until government requests a revision",
        )

    async def refuse_upload(self, *args, **kwargs):
        pytest.fail("upload_file must not run once the EOC is locked")

    async def refuse_rename(self, *args, **kwargs):
        pytest.fail("rename_file must not run once the EOC is locked")

    monkeypatch.setattr(FakeInitiativeAgreementValidation, "validate_eoc_write", locked)
    monkeypatch.setattr(FakeDocumentService, "upload_file", refuse_upload)
    monkeypatch.setattr(FakeDocumentService, "rename_file", refuse_rename)
    if operation == "upload":
        url = fastapi_app.url_path_for(
            "upload_file", parent_type="designatedAction", parent_id=9
        )
        response = await client.post(
            url, files={"file": ("evidence.pdf", b"test", "application/pdf")}
        )
    else:
        url = fastapi_app.url_path_for(
            "rename_file", parent_type="designatedAction", parent_id=9, document_id=88
        )
        response = await client.put(url, json={"displayName": "Changed.pdf"})

    assert response.status_code == status.HTTP_409_CONFLICT


@pytest.mark.anyio
@pytest.mark.parametrize("parent_type", ["initiativeAgreement", "designatedAction"])
async def test_ia_signer_reads_agreement_and_action_files(
    fastapi_app, client, set_mock_user, parent_type
):
    _set_exact_document_roles(fastapi_app, set_mock_user, [RoleEnum.IA_SIGNER])
    listed = await client.get(
        fastapi_app.url_path_for(
            "get_all_documents", parent_type=parent_type, parent_id=1
        )
    )
    streamed = await client.get(
        fastapi_app.url_path_for(
            "stream_document", parent_type=parent_type, parent_id=1, document_id=10
        )
    )
    assert listed.status_code == status.HTTP_200_OK
    assert streamed.status_code == status.HTTP_200_OK


@pytest.mark.anyio
@pytest.mark.parametrize(
    "parent_type",
    [
        "compliance_report",
        "ci_application",
        "charging_site",
        "adminAdjustment",
        "fuel_production_facility",
        "internal_comment",
    ],
)
async def test_ia_signer_reads_no_other_files(
    fastapi_app, client, set_mock_user, parent_type
):
    """The signer's read grant is held to initiative agreement files."""
    _set_exact_document_roles(fastapi_app, set_mock_user, [RoleEnum.IA_SIGNER])
    listed = await client.get(
        fastapi_app.url_path_for(
            "get_all_documents", parent_type=parent_type, parent_id=1
        )
    )
    streamed = await client.get(
        fastapi_app.url_path_for(
            "stream_document", parent_type=parent_type, parent_id=1, document_id=10
        )
    )
    expected_status = (
        status.HTTP_200_OK
        if parent_type == "adminAdjustment"
        else status.HTTP_403_FORBIDDEN
    )
    assert listed.status_code == expected_status
    assert streamed.status_code == expected_status


@pytest.mark.anyio
@pytest.mark.parametrize(
    "role",
    [
        RoleEnum.COMPLIANCE_REPORTING,
        RoleEnum.SIGNING_AUTHORITY,
        RoleEnum.ANALYST,
    ],
)
@pytest.mark.parametrize("operation", ["upload", "rename"])
async def test_legacy_document_roles_keep_same_org_compliance_report_access(
    fastapi_app, client, set_mock_user, role, operation
):
    _set_exact_document_roles(fastapi_app, set_mock_user, [role])
    if operation == "upload":
        url = fastapi_app.url_path_for(
            "upload_file", parent_type="compliance_report", parent_id=1
        )
        response = await client.post(
            url, files={"file": ("evidence.pdf", b"test", "application/pdf")}
        )
        assert response.status_code == status.HTTP_201_CREATED
    else:
        url = fastapi_app.url_path_for(
            "rename_file", parent_type="compliance_report", parent_id=1, document_id=88
        )
        response = await client.put(url, json={"displayName": "Signed.pdf"})
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.anyio
@pytest.mark.parametrize("role", [RoleEnum.IA_PROPONENT, RoleEnum.IA_SIGNER])
@pytest.mark.parametrize(
    "parent_type",
    [
        "compliance_report",
        "initiativeAgreement",
        "charging_site",
        "ci_application",
        "administrativeAdjustment",
        "internal_comment",
    ],
)
async def test_ia_only_roles_cannot_delete_documents_of_other_parents(
    fastapi_app, client, set_mock_user, role, parent_type
):
    _set_exact_document_roles(fastapi_app, set_mock_user, [role])
    FakeRecordingDocumentService.deleted = []
    fastapi_app.dependency_overrides[DocumentService] = (
        lambda: FakeRecordingDocumentService()
    )
    url = fastapi_app.url_path_for(
        "delete_file", parent_type=parent_type, parent_id=1, document_id=88
    )
    response = await client.delete(url)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert FakeRecordingDocumentService.deleted == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    "user_roles",
    [
        [RoleEnum.SUPPLIER],
        [RoleEnum.CI_APPLICANT],
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING],
        [RoleEnum.GOVERNMENT],
        [RoleEnum.ANALYST],
        [RoleEnum.GOVERNMENT, RoleEnum.ANALYST],
        [RoleEnum.IA_PROPONENT, RoleEnum.SUPPLIER],
        [RoleEnum.IA_SIGNER, RoleEnum.SUPPLIER],
    ],
)
@pytest.mark.parametrize(
    "parent_type",
    ["compliance_report", "initiativeAgreement", "administrativeAdjustment"],
)
async def test_bin_enabled_parent_documents_reject_direct_delete_for_all_roles(
    fastapi_app, client, set_mock_user, user_roles, parent_type
):
    _set_exact_document_roles(fastapi_app, set_mock_user, user_roles)
    FakeRecordingDocumentService.deleted = []
    fastapi_app.dependency_overrides[DocumentService] = (
        lambda: FakeRecordingDocumentService()
    )
    url = fastapi_app.url_path_for(
        "delete_file", parent_type=parent_type, parent_id=1, document_id=88
    )
    response = await client.delete(url)
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert FakeRecordingDocumentService.deleted == []
