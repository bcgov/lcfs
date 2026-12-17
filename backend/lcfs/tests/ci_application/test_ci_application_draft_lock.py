"""
Once a CI application leaves Draft, the applicant can no longer edit Step 1,
edit Step 3 or delete it, and their document uploads, renames and deletes are
refused, with one exception: while government has documentation requested on
a Submitted application, the applicant may change documents and save Step 3,
which closes the request. Government users keep document access throughout.

These run against the database through the API. The document service is
replaced with a recorder so no file storage is needed: a refused write never
reaches it.
"""

import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import func, select

from lcfs.db.models import Organization
from lcfs.db.models.ci_application import CIApplication, CIApplicationStatus
from lcfs.db.models.ci_application.CIApplication import (
    ci_application_document_association,
)
from lcfs.db.models.document import Document
from lcfs.db.models.fuel.FuelType import QuantityUnitsEnum
from lcfs.db.models.fuel.FuelProductionFacility import (
    FuelProductionFacility,
    fuel_production_facility_document_association,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.services.s3.client import DocumentService
from lcfs.services.s3.dependency import get_s3_client
from lcfs.settings import settings
from lcfs.web.api.ci_application.repo import CIApplicationRepository

AFTER_DRAFT = ["Submitted", "Recommended", "Completed", "Withdrawn"]


async def _scalar(dbsession, stmt):
    return (await dbsession.execute(stmt)).scalar_one()


@pytest.fixture
async def own_org(dbsession):
    return await _scalar(
        dbsession,
        select(Organization.organization_id)
        .order_by(Organization.organization_id)
        .limit(1),
    )


@pytest.fixture
def seed_application(dbsession, add_models, own_org):
    async def _seed(
        status_name, document_upload_enabled=False, fuel_production_facility_id=None
    ):
        status_id = await _scalar(
            dbsession,
            select(CIApplicationStatus.ci_application_status_id).where(
                CIApplicationStatus.status == status_name
            ),
        )
        application = CIApplication(
            organization_id=own_org,
            fuel_production_facility_id=fuel_production_facility_id,
            status_id=status_id,
            facility_city="Original City",
            facility_province_state="BC",
            facility_country="Canada",
            facility_nameplate_capacity=1000,
            facility_nameplate_capacity_unit=QuantityUnitsEnum.Litres,
            supporting_document_other="Original notes",
            document_upload_enabled=document_upload_enabled,
            group_uuid=str(uuid.uuid4()),
            version=0,
        )
        await add_models([application])
        return application.ci_application_id

    return _seed


@pytest.fixture
def as_applicant(fastapi_app: FastAPI, set_mock_user, own_org):
    def _sign_in():
        set_mock_user(
            fastapi_app,
            [RoleEnum.CI_APPLICANT, RoleEnum.SIGNING_AUTHORITY],
            {"organization_id": own_org},
        )

    return _sign_in


@pytest.fixture
def as_government(fastapi_app: FastAPI, set_mock_user):
    def _sign_in():
        set_mock_user(fastapi_app, [RoleEnum.ANALYST], {"organization_id": None})

    return _sign_in


class _RecordingDocuments:
    """Stands in for DocumentService behind the document routes."""

    def __init__(self):
        self.calls = []

    @staticmethod
    def _document():
        return SimpleNamespace(document_id=1, file_name="file.pdf", file_size=4)

    async def upload_file(self, file, parent_id, parent_type, user=None, **kwargs):
        self.calls.append(("upload", parent_id))
        return self._document()

    async def rename_file(self, document_id, parent_id, parent_type, display_name):
        self.calls.append(("rename", parent_id))
        return self._document()

    async def delete_file(self, document_id, parent_id, parent_type, **kwargs):
        self.calls.append(("delete", parent_id))
        return True


@pytest.fixture
def documents(fastapi_app: FastAPI):
    recorder = _RecordingDocuments()
    fastapi_app.dependency_overrides[DocumentService] = lambda: recorder
    yield recorder
    fastapi_app.dependency_overrides.pop(DocumentService, None)


def _step1_body():
    return {
        "facilityName": "Example production facility",
        "facilityCity": "Changed City",
        "facilityProvinceState": "BC",
        "facilityCountry": "Canada",
        "facilityNameplateCapacity": 2000,
        "facilityNameplateCapacityUnit": "L",
    }


async def _application_row(dbsession, ci_application_id):
    return (
        await dbsession.execute(
            select(
                CIApplication.facility_city,
                CIApplication.supporting_document_other,
                CIApplication.document_upload_enabled,
            ).where(CIApplication.ci_application_id == ci_application_id)
        )
    ).one()


async def _application_exists(dbsession, ci_application_id):
    return bool(
        await _scalar(
            dbsession,
            select(func.count()).where(
                CIApplication.ci_application_id == ci_application_id
            ),
        )
    )


async def _upload(client, fastapi_app, ci_application_id, parent_type="ci_application"):
    url = fastapi_app.url_path_for(
        "upload_file", parent_type=parent_type, parent_id=ci_application_id
    )
    return await client.post(
        url, files={"file": ("file.pdf", b"%PDF", "application/pdf")}
    )


async def _rename(client, fastapi_app, ci_application_id, parent_type="ci_application"):
    url = fastapi_app.url_path_for(
        "rename_file",
        parent_type=parent_type,
        parent_id=ci_application_id,
        document_id=1,
    )
    return await client.put(url, json={"displayName": "renamed.pdf"})


async def _delete_document(
    client, fastapi_app, ci_application_id, parent_type="ci_application"
):
    url = fastapi_app.url_path_for(
        "delete_file",
        parent_type=parent_type,
        parent_id=ci_application_id,
        document_id=1,
    )
    return await client.delete(url)


# ---------------------------------------------------------------------------
# Step 1, Step 3 and delete
# ---------------------------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", AFTER_DRAFT)
async def test_step1_after_draft_returns_403_and_changes_nothing(
    client: AsyncClient,
    fastapi_app: FastAPI,
    dbsession,
    seed_application,
    as_applicant,
    status_name,
):
    ci_application_id = await seed_application(status_name)
    as_applicant()

    url = fastapi_app.url_path_for(
        "update_ci_application_step1", ci_application_id=ci_application_id
    )
    response = await client.put(url, json=_step1_body())

    assert response.status_code == 403
    row = await _application_row(dbsession, ci_application_id)
    assert row.facility_city == "Original City"


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", AFTER_DRAFT)
async def test_delete_after_draft_returns_403_and_keeps_application(
    client: AsyncClient,
    fastapi_app: FastAPI,
    dbsession,
    seed_application,
    as_applicant,
    status_name,
):
    ci_application_id = await seed_application(status_name)
    as_applicant()

    url = fastapi_app.url_path_for(
        "delete_ci_application", ci_application_id=ci_application_id
    )
    response = await client.delete(url)

    assert response.status_code == 403
    assert await _application_exists(dbsession, ci_application_id)


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", AFTER_DRAFT)
async def test_step3_after_draft_returns_403_and_changes_nothing(
    client: AsyncClient,
    fastapi_app: FastAPI,
    dbsession,
    seed_application,
    as_applicant,
    status_name,
):
    ci_application_id = await seed_application(status_name)
    as_applicant()

    url = fastapi_app.url_path_for(
        "update_ci_application_step3", ci_application_id=ci_application_id
    )
    response = await client.put(url, json={"supportingDocumentOther": "Changed"})

    assert response.status_code == 403
    row = await _application_row(dbsession, ci_application_id)
    assert row.supporting_document_other == "Original notes"


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", ["Recommended", "Completed", "Withdrawn"])
async def test_step3_cannot_close_a_request_outside_submitted(
    client: AsyncClient,
    fastapi_app: FastAPI,
    dbsession,
    seed_application,
    as_applicant,
    status_name,
):
    ci_application_id = await seed_application(
        status_name, document_upload_enabled=True
    )
    as_applicant()

    url = fastapi_app.url_path_for(
        "update_ci_application_step3", ci_application_id=ci_application_id
    )
    response = await client.put(url, json={"supportingDocumentOther": "Changed"})

    assert response.status_code == 403
    row = await _application_row(dbsession, ci_application_id)
    assert row.supporting_document_other == "Original notes"
    assert row.document_upload_enabled is True


@pytest.mark.anyio
async def test_draft_step1_step3_and_delete_still_work(
    client: AsyncClient,
    fastapi_app: FastAPI,
    dbsession,
    seed_application,
    as_applicant,
):
    ci_application_id = await seed_application("Draft")
    as_applicant()

    step1 = await client.put(
        fastapi_app.url_path_for(
            "update_ci_application_step1", ci_application_id=ci_application_id
        ),
        json=_step1_body(),
    )
    step3 = await client.put(
        fastapi_app.url_path_for(
            "update_ci_application_step3", ci_application_id=ci_application_id
        ),
        json={"supportingDocumentOther": "Changed"},
    )

    assert step1.status_code == 200
    assert step3.status_code == 200
    row = await _application_row(dbsession, ci_application_id)
    assert row.facility_city == "Changed City"
    assert row.supporting_document_other == "Changed"

    deleted = await client.delete(
        fastapi_app.url_path_for(
            "delete_ci_application", ci_application_id=ci_application_id
        )
    )

    assert deleted.status_code == 200
    assert not await _application_exists(dbsession, ci_application_id)


@pytest.mark.anyio
async def test_step3_during_documentation_request_saves_and_closes_it(
    client: AsyncClient,
    fastapi_app: FastAPI,
    dbsession,
    seed_application,
    as_applicant,
):
    ci_application_id = await seed_application(
        "Submitted", document_upload_enabled=True
    )
    as_applicant()

    url = fastapi_app.url_path_for(
        "update_ci_application_step3", ci_application_id=ci_application_id
    )
    response = await client.put(url, json={"supportingDocumentOther": "Changed"})

    assert response.status_code == 200
    row = await _application_row(dbsession, ci_application_id)
    assert row.supporting_document_other == "Changed"
    assert row.document_upload_enabled is False


# ---------------------------------------------------------------------------
# Document upload, rename and delete
# ---------------------------------------------------------------------------

DOCUMENT_WRITES = [_upload, _rename]


@pytest.fixture
async def facility(add_models, own_org):
    facility = FuelProductionFacility(
        organization_id=own_org, name="Example production facility"
    )
    await add_models([facility])
    return facility


@pytest.mark.anyio
@pytest.mark.parametrize("write", DOCUMENT_WRITES)
@pytest.mark.parametrize("status_name", AFTER_DRAFT)
async def test_facility_diagram_stays_locked_when_reused_by_a_later_draft(
    client,
    fastapi_app,
    seed_application,
    as_applicant,
    documents,
    facility,
    status_name,
    write,
):
    facility_id = facility.fuel_production_facility_id
    await seed_application(status_name, fuel_production_facility_id=facility_id)
    await seed_application("Draft", fuel_production_facility_id=facility_id)
    as_applicant()

    response = await write(
        client, fastapi_app, facility_id, parent_type="fuel_production_facility"
    )

    assert response.status_code == 403
    assert documents.calls == []


@pytest.mark.anyio
@pytest.mark.parametrize("route_name", ["get_all_documents", "stream_document"])
async def test_government_cannot_list_or_download_draft_only_facility_diagrams(
    client,
    fastapi_app,
    seed_application,
    as_government,
    documents,
    facility,
    route_name,
):
    facility_id = facility.fuel_production_facility_id
    await seed_application("Draft", fuel_production_facility_id=facility_id)
    as_government()
    params = {"parent_type": "fuel_production_facility", "parent_id": facility_id}
    if route_name == "stream_document":
        params["document_id"] = 1

    response = await client.get(fastapi_app.url_path_for(route_name, **params))

    assert response.status_code == 404
    assert documents.calls == []


@pytest.mark.anyio
@pytest.mark.parametrize("write", DOCUMENT_WRITES)
@pytest.mark.parametrize("status_name", AFTER_DRAFT)
async def test_applicant_document_write_after_draft_returns_403(
    client: AsyncClient,
    fastapi_app: FastAPI,
    seed_application,
    as_applicant,
    documents,
    status_name,
    write,
):
    ci_application_id = await seed_application(status_name)
    as_applicant()

    response = await write(client, fastapi_app, ci_application_id)

    assert response.status_code == 403
    assert documents.calls == []


@pytest.mark.anyio
@pytest.mark.parametrize("write", DOCUMENT_WRITES)
@pytest.mark.parametrize(
    ("status_name", "document_upload_enabled"),
    [("Draft", False), ("Submitted", True)],
)
async def test_applicant_document_write_on_draft_or_during_request_still_works(
    client: AsyncClient,
    fastapi_app: FastAPI,
    seed_application,
    as_applicant,
    documents,
    status_name,
    document_upload_enabled,
    write,
):
    ci_application_id = await seed_application(status_name, document_upload_enabled)
    as_applicant()

    response = await write(client, fastapi_app, ci_application_id)

    assert response.status_code in (200, 201)
    assert len(documents.calls) == 1


@pytest.mark.anyio
@pytest.mark.parametrize("write", DOCUMENT_WRITES)
async def test_government_document_write_after_submission_still_works(
    client: AsyncClient,
    fastapi_app: FastAPI,
    seed_application,
    as_government,
    documents,
    write,
):
    ci_application_id = await seed_application("Submitted")
    as_government()

    response = await write(client, fastapi_app, ci_application_id)

    assert response.status_code in (200, 201)
    assert len(documents.calls) == 1


@pytest.mark.anyio
async def test_government_user_can_view_deleted_ci_application_documents(
    client, fastapi_app, dbsession, seed_application, as_government, documents
):
    application_id = await seed_application("Submitted")
    document = Document(
        file_key="ci_application/deleted-evidence.pdf",
        file_name="deleted-evidence.pdf",
        file_size=1024,
        mime_type="application/pdf",
        create_user="mockuser",
    )
    dbsession.add(document)
    await dbsession.flush()
    await dbsession.execute(
        ci_application_document_association.insert().values(
            ci_application_id=application_id,
            document_id=document.document_id,
            document_category="supporting",
        )
    )
    as_government()

    detail_url = fastapi_app.url_path_for(
        "get_ci_application", ci_application_id=application_id
    )
    detail = await client.get(detail_url)
    assert detail.status_code == 200, detail.text
    assert [row["documentId"] for row in detail.json()["documents"]] == [
        document.document_id
    ]

    delete_url = fastapi_app.url_path_for(
        "soft_delete_document",
        parent_type="ci_application",
        parent_id=application_id,
        document_id=document.document_id,
    )
    deleted = await client.delete(delete_url)
    assert deleted.status_code == 204
    detail = await client.get(detail_url)
    assert detail.status_code == 200, detail.text
    assert detail.json()["documents"] == []
    assert (
        await CIApplicationRepository(db=dbsession).get_document_categories(
            application_id
        )
        == []
    )

    bin_url = fastapi_app.url_path_for(
        "get_deleted_documents",
        parent_type="ci_application",
        parent_id=application_id,
    )
    response = await client.get(bin_url)

    assert response.status_code == 200
    assert [row["fileName"] for row in response.json()["documents"]] == [
        "deleted-evidence.pdf"
    ]

    restore_url = fastapi_app.url_path_for(
        "restore_document",
        parent_type="ci_application",
        parent_id=application_id,
        document_id=document.document_id,
    )
    restored = await client.put(restore_url)
    assert restored.status_code == 204
    assert (await client.get(bin_url)).json()["documents"] == []
    assert [
        row["documentId"] for row in (await client.get(detail_url)).json()["documents"]
    ] == [document.document_id]
    assert await CIApplicationRepository(db=dbsession).get_document_categories(
        application_id
    ) == ["supporting"]


@pytest.mark.anyio
async def test_deleted_facility_document_is_hidden_from_application_details(
    client,
    fastapi_app,
    dbsession,
    seed_application,
    as_applicant,
    facility,
    monkeypatch,
):
    facility_id = facility.fuel_production_facility_id
    application_id = await seed_application(
        "Draft", fuel_production_facility_id=facility_id
    )
    document = Document(
        file_key="facility/diagram.pdf",
        file_name="diagram.pdf",
        file_size=1024,
        mime_type="application/pdf",
        create_user="mockuser",
    )
    dbsession.add(document)
    await dbsession.flush()
    await dbsession.execute(
        fuel_production_facility_document_association.insert().values(
            fuel_production_facility_id=facility_id, document_id=document.document_id
        )
    )
    as_applicant()
    detail_url = fastapi_app.url_path_for(
        "get_ci_application", ci_application_id=application_id
    )
    address = {
        "parent_type": "fuel_production_facility",
        "parent_id": facility_id,
        "document_id": document.document_id,
    }
    detail = await client.get(detail_url)
    assert detail.status_code == 200, detail.text
    assert len(detail.json()["fuelProductionFacility"]["documents"]) == 1
    removed = await client.delete(
        fastapi_app.url_path_for("soft_delete_document", **address)
    )
    assert removed.status_code == 204, removed.text
    detail = await client.get(detail_url)
    assert detail.status_code == 200, detail.text
    assert detail.json()["fuelProductionFacility"]["documents"] == []
    fastapi_app.dependency_overrides[get_s3_client] = lambda: MagicMock()
    monkeypatch.setattr(settings, "clamav_enabled", False)
    replacement = await client.post(
        fastapi_app.url_path_for(
            "upload_file", parent_type="fuel_production_facility", parent_id=facility_id
        ),
        files={
            "file": ("replacement.pdf", b"%PDF-1.7\nreplacement", "application/pdf")
        },
    )
    assert replacement.status_code == 201, replacement.text
    blocked = await client.put(fastapi_app.url_path_for("restore_document", **address))
    assert blocked.status_code == 409, blocked.text
    replacement_address = {**address, "document_id": replacement.json()["documentId"]}
    removed_replacement = await client.delete(
        fastapi_app.url_path_for("soft_delete_document", **replacement_address)
    )
    assert removed_replacement.status_code == 204, removed_replacement.text
    bin_response = await client.get(
        fastapi_app.url_path_for(
            "get_deleted_documents",
            parent_type="fuel_production_facility",
            parent_id=facility_id,
        )
    )
    assert bin_response.status_code == 200, bin_response.text
    replacement_bin_entry = next(
        item
        for item in bin_response.json()["documents"]
        if item["documentId"] == replacement.json()["documentId"]
    )
    assert replacement_bin_entry["canHardDelete"] is True
    restored = await client.put(fastapi_app.url_path_for("restore_document", **address))
    assert restored.status_code == 204, restored.text
    assert (
        len(
            (await client.get(detail_url)).json()["fuelProductionFacility"]["documents"]
        )
        == 1
    )


@pytest.mark.anyio
async def test_facility_replacer_can_restore_another_applicants_document(
    client,
    fastapi_app,
    dbsession,
    seed_application,
    as_applicant,
    facility,
    monkeypatch,
):
    facility_id = facility.fuel_production_facility_id
    await seed_application("Draft", fuel_production_facility_id=facility_id)
    original = Document(
        file_key="facility/original.pdf",
        file_name="original.pdf",
        file_size=20,
        mime_type="application/pdf",
        create_user="another_applicant",
    )
    dbsession.add(original)
    await dbsession.flush()
    await dbsession.execute(
        fuel_production_facility_document_association.insert().values(
            fuel_production_facility_id=facility_id, document_id=original.document_id
        )
    )
    as_applicant()
    fastapi_app.dependency_overrides[get_s3_client] = lambda: MagicMock()
    monkeypatch.setattr(settings, "clamav_enabled", False)
    uploaded = await client.post(
        fastapi_app.url_path_for(
            "upload_file", parent_type="fuel_production_facility", parent_id=facility_id
        ),
        params={"replace_document_id": original.document_id},
        files={"file": ("new.pdf", b"%PDF-1.7\nnew", "application/pdf")},
    )
    assert uploaded.status_code == 201, uploaded.text
    address = {
        "parent_type": "fuel_production_facility",
        "parent_id": facility_id,
        "document_id": original.document_id,
    }
    permanent = await client.delete(
        fastapi_app.url_path_for("hard_delete_document", **address)
    )
    assert permanent.status_code == 404, permanent.text
    blocked = await client.put(fastapi_app.url_path_for("restore_document", **address))
    assert blocked.status_code == 409, blocked.text
    removed = await client.delete(
        fastapi_app.url_path_for(
            "soft_delete_document",
            **{**address, "document_id": uploaded.json()["documentId"]},
        )
    )
    assert removed.status_code == 204, removed.text
    restored = await client.put(fastapi_app.url_path_for("restore_document", **address))
    assert restored.status_code == 204, restored.text
    await dbsession.refresh(original)
    assert original.deleted_date is None
