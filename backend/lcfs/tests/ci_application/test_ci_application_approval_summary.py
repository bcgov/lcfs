"""CI application approval summary (#4810): context, template, service, endpoints."""

import io
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from botocore.exceptions import ClientError
from fastapi import FastAPI, HTTPException
from httpx import AsyncClient
from pydantic_core import to_jsonable_python
from sqlalchemy import select
from starlette import status

from lcfs.db.models.ci_application import CIApplication, CIApplicationStatus
from lcfs.db.models.ci_application.CIApplicationFuelCodeAssociation import (
    CIApplicationFuelCodeAssociation,
)
from lcfs.db.models.fuel.FuelCode import FuelCode
from lcfs.db.models.fuel.FuelCodePrefix import FuelCodePrefix
from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatus, FuelCodeStatusEnum
from lcfs.db.models.fuel.FuelType import FuelType, QuantityUnitsEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.services.document_generation import (
    DocumentGenerationService,
    DocumentRenderTimeoutError,
    OutputFormat,
    RenderedFile,
    StoredDocumentIntegrityError,
    document_types,
)
from lcfs.services.document_generation.repo import GeneratedDocumentRepository
from lcfs.services.document_generation.templates import FileTemplateStore
from lcfs.web.api.ci_application import approval_summary
from lcfs.web.api.ci_application.approval_summary import (
    APPROVAL_SUMMARY,
    build_approval_summary_context,
)
from lcfs.web.api.ci_application.repo import CIApplicationRepository
from lcfs.web.api.ci_application.schema import (
    CIApplicationApprovalSummaryPreviewSchema,
    CIApplicationApprovalSummarySchema,
)
from lcfs.web.api.ci_application.services import CIApplicationServices

APPROVED_AT = datetime(2026, 11, 27, 22, 5, tzinfo=timezone.utc)


def _fuel_code(suffix, status_value, ci="18.42"):
    return SimpleNamespace(
        fuel_suffix=suffix,
        fuel_code_prefix=SimpleNamespace(prefix="BCLCF"),
        fuel_code_status=SimpleNamespace(status=FuelCodeStatusEnum(status_value)),
        fuel_type=SimpleNamespace(fuel_type="Renewable diesel"),
        feedstock="Canola oil",
        feedstock_location="Saskatchewan",
        carbon_intensity=Decimal(ci),
        effective_date=date(2026, 12, 1),
        expiration_date=date(2029, 11, 30),
    )


def _ci(status_name="Completed", approved=True, fuel_codes=None):
    fuel_codes = (
        fuel_codes
        if fuel_codes is not None
        else [
            _fuel_code("410.0", "Approved"),
            _fuel_code("411.0", "Deleted", "99.00"),
        ]
    )
    return SimpleNamespace(
        ci_application_id=42,
        status_id=3,
        status_name=status_name,
        ci_application_status=SimpleNamespace(status=status_name),
        organization=SimpleNamespace(name="Example Fuels <Ltd>"),
        fuel_production_facility=SimpleNamespace(name="Example Biorefinery"),
        facility_city="Anytown",
        facility_province_state="BC",
        facility_country="Canada",
        facility_nameplate_capacity=1500000,
        facility_nameplate_capacity_unit=QuantityUnitsEnum.Litres,
        signature_user="signer_username",
        signature_date_time=datetime(2026, 10, 3, 17, 0, tzinfo=timezone.utc),
        recommendation_date=datetime(2026, 11, 20, 17, 0, tzinfo=timezone.utc),
        approval_date=APPROVED_AT if approved else None,
        approval_user_id=21 if approved else None,
        approver=(
            SimpleNamespace(first_name="Alex", last_name="Director")
            if approved
            else None
        ),
        generated_fuel_code_associations=[
            SimpleNamespace(fuel_code=fuel_code) for fuel_code in fuel_codes
        ],
    )


def _db_for(ci):
    """The session: status and approver are looked up by id, not relationship."""
    db = AsyncMock()
    db.scalar.return_value = ci.status_name
    db.get.return_value = ci.approver
    return db


async def _context_for(ci):
    with patch.object(
        approval_summary.CIApplicationRepository,
        "get_by_id",
        new=AsyncMock(return_value=ci),
    ), patch.object(
        approval_summary.UserRepository,
        "get_full_name",
        new=AsyncMock(return_value="Sam Signer "),
    ):
        return await build_approval_summary_context(_db_for(ci), ci.ci_application_id)


def _render(context):
    return FileTemplateStore().render(
        "ci_application/approval_summary.html.j2", to_jsonable_python(context)
    )


# --- Context builder and template ---------------------------------------------


@pytest.mark.anyio
async def test_context_collects_the_application_and_its_fuel_codes():
    context = await _context_for(_ci())

    assert context["application"]["id"] == 42
    assert context["application"]["status"] == "Completed"
    assert context["application"]["signed_by"] == "Sam Signer"
    assert context["organization"]["name"] == "Example Fuels <Ltd>"
    assert context["facility"] == {
        "name": "Example Biorefinery",
        "location": "Anytown, BC, Canada",
        "nameplate_capacity": 1500000,
        "nameplate_capacity_unit": "L",
    }
    assert context["approval"] == {
        "approved_at": APPROVED_AT,
        "director": "Alex Director",
    }
    # Deleted codes are left out.
    assert [row["code"] for row in context["fuel_codes"]] == ["BCLCF410.0"]
    assert context["fuel_codes"][0]["carbon_intensity"] == Decimal("18.42")


@pytest.mark.anyio
async def test_preview_context_lists_draft_codes_before_approval():
    ci = _ci(
        status_name="Recommended",
        approved=False,
        fuel_codes=[_fuel_code("410.0", "Draft")],
    )
    context = await _context_for(ci)
    assert context["approval"] == {"approved_at": None, "director": None}
    assert [row["code"] for row in context["fuel_codes"]] == ["BCLCF410.0"]


@pytest.mark.anyio
async def test_context_for_a_missing_application_fails():
    from lcfs.web.exception.exceptions import DataNotFoundException

    with patch.object(
        approval_summary.CIApplicationRepository,
        "get_by_id",
        new=AsyncMock(return_value=None),
    ):
        with pytest.raises(DataNotFoundException):
            await build_approval_summary_context(object(), 404)


@pytest.mark.anyio
async def test_approved_summary_renders_facts_codes_and_approval():
    html = _render(await _context_for(_ci()))

    assert "Example Fuels &lt;Ltd&gt;" in html
    assert "Example Biorefinery" in html and "Anytown, BC, Canada" in html
    assert "1,500,000 L" in html
    assert "October 3, 2026" in html and "by Sam Signer" in html
    assert "Approved by Alex Director on November 27, 2026" in html
    assert "<h2>Approved fuel codes</h2>" in html
    assert "<td>BCLCF410.0</td>" in html
    assert "18.42" in html
    assert "<td>2026-12-01</td>" in html and "<td>2029-11-30</td>" in html
    assert "<td>Canola oil<br>Saskatchewan</td>" in html
    assert "BCLCF411.0" not in html
    assert "[Placeholder wording" in html
    assert "approved by Alex Director, Director, on November 27, 2026" in html


@pytest.mark.anyio
async def test_preview_summary_renders_as_awaiting_approval():
    ci = _ci(
        status_name="Recommended",
        approved=False,
        fuel_codes=[_fuel_code("410.0", "Draft")],
    )
    html = _render(await _context_for(ci))
    assert "Awaiting Director approval" in html
    assert "<h2>Fuel codes for approval</h2>" in html
    assert "will take effect once the Director approves" in html


@pytest.mark.anyio
async def test_summary_without_fuel_codes_says_so():
    html = _render(await _context_for(_ci(fuel_codes=[])))
    assert "No fuel codes are recorded for this application." in html
    assert "<table" not in html


def test_document_type_is_registered():
    definition = document_types.get(APPROVAL_SUMMARY)
    assert definition.parent_type == "ci_application"
    assert definition.title == "Carbon Intensity Application Approval Summary"
    assert OutputFormat.PDF in definition.formats
    assert (
        definition.filename_stem({"application": {"id": 42}})
        == "LCFS-CI-Approval-Summary-42"
    )


# --- Service methods ----------------------------------------------------------


@pytest.fixture
def document_generation():
    return AsyncMock()


@pytest.fixture
def ci_service(document_generation):
    return CIApplicationServices(
        repo=AsyncMock(),
        user_repo=AsyncMock(),
        fuel_repo=AsyncMock(),
        geocoder=AsyncMock(),
        notification_service=AsyncMock(),
        document_generation=document_generation,
    )


def _generated():
    return SimpleNamespace(
        generated_document_id=7,
        reference="GD-000007",
        version=1,
        create_date=APPROVED_AT,
        template_version="a" * 64,
        content_html="<section>Issued</section>",
    )


@pytest.mark.anyio
async def test_get_approval_summary_returns_the_issued_summary(
    ci_service, document_generation
):
    document_generation.get_current.return_value = _generated()

    result = await ci_service.get_approval_summary(_ci())

    document_generation.get_current.assert_awaited_once_with(APPROVAL_SUMMARY, 42)
    assert result == CIApplicationApprovalSummarySchema(
        generated_document_id=7,
        reference="GD-000007",
        version=1,
        generated_at=APPROVED_AT,
        template_version="a" * 64,
        content_html="<section>Issued</section>",
    )


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", ["Draft", "Submitted", "Recommended"])
async def test_get_approval_summary_404_unless_completed(
    ci_service, document_generation, status_name
):
    document_generation.get_current.return_value = _generated()
    with pytest.raises(HTTPException) as exc:
        await ci_service.get_approval_summary(_ci(status_name=status_name))
    assert exc.value.status_code == 404
    document_generation.get_current.assert_not_called()


@pytest.mark.anyio
async def test_get_approval_summary_404_when_none_was_issued(
    ci_service, document_generation
):
    # e.g. an application approved before the summary existed
    document_generation.get_current.return_value = None
    with pytest.raises(HTTPException) as exc:
        await ci_service.get_approval_summary(_ci())
    assert exc.value.status_code == 404


@pytest.mark.anyio
async def test_pdf_is_served_from_the_issued_summary(ci_service, document_generation):
    generated = _generated()
    document_generation.get_current.return_value = generated
    rendered = RenderedFile(b"%PDF-x", "application/pdf", "x.pdf")
    document_generation.get_file.return_value = rendered

    assert await ci_service.get_approval_summary_pdf(_ci()) is rendered
    document_generation.get_file.assert_awaited_once_with(generated, OutputFormat.PDF)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "error, expected",
    [
        (DocumentRenderTimeoutError("slow"), 504),
        (StoredDocumentIntegrityError("changed"), 500),
    ],
)
async def test_pdf_errors_map_to_http_statuses(
    ci_service, document_generation, error, expected
):
    document_generation.get_current.return_value = _generated()
    document_generation.get_file.side_effect = error
    with pytest.raises(HTTPException) as exc:
        await ci_service.get_approval_summary_pdf(_ci())
    assert exc.value.status_code == expected


@pytest.mark.anyio
async def test_preview_renders_for_recommended_applications(
    ci_service, document_generation
):
    document_generation.preview.return_value = "<section>Preview</section>"
    result = await ci_service.preview_approval_summary(
        _ci(status_name="Recommended", approved=False)
    )
    assert result == CIApplicationApprovalSummaryPreviewSchema(
        content_html="<section>Preview</section>"
    )
    document_generation.preview.assert_awaited_once_with(APPROVAL_SUMMARY, 42)
    document_generation.generate.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", ["Submitted", "Completed", "Withdrawn"])
async def test_preview_404_unless_recommended(
    ci_service, document_generation, status_name
):
    with pytest.raises(HTTPException) as exc:
        await ci_service.preview_approval_summary(_ci(status_name=status_name))
    assert exc.value.status_code == 404
    document_generation.preview.assert_not_called()


# --- Endpoints ----------------------------------------------------------------

_VALIDATE = (
    "lcfs.web.api.ci_application.validation.CIApplicationValidation.validate_access"
)
_SERVICE = "lcfs.web.api.ci_application.services.CIApplicationServices"


@pytest.fixture
def set_user_role(fastapi_app, set_mock_user):
    def _set(role):
        set_mock_user(fastapi_app, [role])

    return _set


@pytest.mark.anyio
async def test_summary_endpoint_returns_the_summary(
    client: AsyncClient, fastapi_app: FastAPI, set_user_role
):
    set_user_role(RoleEnum.SUPPLIER)
    summary = CIApplicationApprovalSummarySchema(
        generated_document_id=7,
        reference="GD-000007",
        version=1,
        generated_at=APPROVED_AT,
        template_version="a" * 64,
        content_html="<section>Issued</section>",
    )
    with patch(_VALIDATE, new=AsyncMock(return_value=_ci())) as validate, patch(
        f"{_SERVICE}.get_approval_summary", new=AsyncMock(return_value=summary)
    ):
        response = await client.get("/api/ci-applications/42/approval-summary")

    assert response.status_code == status.HTTP_200_OK
    validate.assert_awaited_once_with(42)
    body = response.json()
    assert body["reference"] == "GD-000007"
    assert body["contentHtml"] == "<section>Issued</section>"
    assert body["generatedDocumentId"] == 7


@pytest.mark.anyio
async def test_summary_endpoint_enforces_application_access(
    client: AsyncClient, fastapi_app: FastAPI, set_user_role
):
    set_user_role(RoleEnum.SUPPLIER)
    denied = HTTPException(status_code=403, detail="No access")
    with patch(_VALIDATE, new=AsyncMock(side_effect=denied)), patch(
        f"{_SERVICE}.get_approval_summary", new=AsyncMock()
    ) as service:
        summary = await client.get("/api/ci-applications/42/approval-summary")
        pdf = await client.get("/api/ci-applications/42/approval-summary/pdf")

    assert summary.status_code == status.HTTP_403_FORBIDDEN
    assert pdf.status_code == status.HTTP_403_FORBIDDEN
    service.assert_not_called()


@pytest.mark.anyio
async def test_pdf_endpoint_streams_the_file_as_an_attachment(
    client: AsyncClient, fastapi_app: FastAPI, set_user_role
):
    set_user_role(RoleEnum.GOVERNMENT)
    rendered = RenderedFile(
        b"%PDF-1.7 test", "application/pdf", "LCFS-CI-Approval-Summary-42.pdf"
    )
    with patch(_VALIDATE, new=AsyncMock(return_value=_ci())), patch(
        f"{_SERVICE}.get_approval_summary_pdf", new=AsyncMock(return_value=rendered)
    ):
        response = await client.get("/api/ci-applications/42/approval-summary/pdf")

    assert response.status_code == status.HTTP_200_OK
    assert response.content == b"%PDF-1.7 test"
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == (
        'attachment; filename="LCFS-CI-Approval-Summary-42.pdf"'
    )


@pytest.mark.anyio
async def test_preview_endpoint_is_government_only(
    client: AsyncClient, fastapi_app: FastAPI, set_user_role
):
    set_user_role(RoleEnum.SUPPLIER)
    response = await client.get("/api/ci-applications/42/approval-summary/preview")
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_preview_endpoint_for_government(
    client: AsyncClient, fastapi_app: FastAPI, set_user_role
):
    set_user_role(RoleEnum.GOVERNMENT)
    preview = CIApplicationApprovalSummaryPreviewSchema(content_html="<p>p</p>")
    with patch(_VALIDATE, new=AsyncMock(return_value=_ci())), patch(
        f"{_SERVICE}.preview_approval_summary", new=AsyncMock(return_value=preview)
    ):
        response = await client.get("/api/ci-applications/42/approval-summary/preview")
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"contentHtml": "<p>p</p>"}


# --- End to end against the database ----------------------------------------------


class _FakeS3:
    def __init__(self):
        self.objects = {}

    def put_object(self, Bucket, Key, Body, ContentType):
        self.objects[Key] = Body

    def get_object(self, Bucket, Key):
        if Key not in self.objects:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
        return {"Body": io.BytesIO(self.objects[Key])}


@pytest.mark.anyio
async def test_issue_and_download_from_a_real_application(dbsession):
    status_ids = dict(
        (
            await dbsession.execute(
                select(
                    CIApplicationStatus.status,
                    CIApplicationStatus.ci_application_status_id,
                )
            )
        ).all()
    )
    approved_id = await dbsession.scalar(
        select(FuelCodeStatus.fuel_code_status_id).where(
            FuelCodeStatus.status == FuelCodeStatusEnum.Approved
        )
    )
    prefix_id = await dbsession.scalar(
        select(FuelCodePrefix.fuel_code_prefix_id).where(
            FuelCodePrefix.prefix == "BCLCF"
        )
    )
    director = await dbsession.scalar(select(UserProfile).limit(1))
    fuel_type = FuelType(
        fuel_type_id=981,
        fuel_type="Approval summary test fuel",
        units=QuantityUnitsEnum.Litres,
        unrecognized=False,
        fossil_derived=False,
    )
    dbsession.add(fuel_type)
    await dbsession.flush()
    fuel_code = FuelCode(
        prefix_id=prefix_id,
        fuel_status_id=approved_id,
        fuel_suffix="981.0",
        fuel_type_id=981,
        company="Example Fuels Ltd.",
        carbon_intensity=Decimal("21.60"),
        edrms="EDRMS-approval-summary",
        application_date=date(2026, 10, 1),
        effective_date=date(2026, 12, 1),
        expiration_date=date(2029, 11, 30),
        feedstock="Tallow",
        feedstock_location="Alberta",
        co_processed="No",
    )
    ci = CIApplication(
        status_id=status_ids["Recommended"],
        organization_id=1,
        facility_city="Anytown",
        facility_province_state="BC",
        facility_country="Canada",
        facility_nameplate_capacity=250000,
        facility_nameplate_capacity_unit=QuantityUnitsEnum.Litres,
    )
    dbsession.add_all([fuel_code, ci])
    await dbsession.flush()
    dbsession.add(
        CIApplicationFuelCodeAssociation(
            ci_application_id=ci.ci_application_id,
            fuel_code_id=fuel_code.fuel_code_id,
            display_order=1,
        )
    )
    await dbsession.flush()
    ci_application_id = ci.ci_application_id
    dbsession.expunge_all()

    # Approve the way record_decision does: load the application (its status
    # and approver relationships load as Recommended / None), set the ids,
    # flush, and issue the summary in the same session.
    loaded = await CIApplicationRepository(dbsession).get_by_id(ci_application_id)
    assert loaded.approval_user is None
    loaded.status_id = status_ids["Completed"]
    loaded.approval_user_id = director.user_profile_id
    loaded.approval_date = APPROVED_AT
    await dbsession.flush()

    service = DocumentGenerationService(
        repo=GeneratedDocumentRepository(dbsession), s3_client=_FakeS3()
    )
    generated = await service.generate(APPROVAL_SUMMARY, ci_application_id)

    director_name = " ".join(
        part for part in (director.first_name, director.last_name) if part
    )
    assert generated.context["application"]["status"] == "Completed"
    assert generated.context["approval"]["director"] == director_name
    assert f"Approved by {director_name} on November 27, 2026" in (
        generated.content_html
    )

    assert generated.parent_type == "ci_application"
    assert generated.parent_id == ci_application_id
    assert "<td>BCLCF981.0</td>" in generated.content_html
    assert "Approval summary test fuel" in generated.content_html
    assert "250,000 L" in generated.content_html
    assert generated.context["fuel_codes"][0]["carbon_intensity"] == "21.60"

    rendered = await service.get_file(generated, OutputFormat.PDF)
    assert rendered.content.startswith(b"%PDF-1.7")
    assert rendered.filename == f"LCFS-CI-Approval-Summary-{ci_application_id}.pdf"
