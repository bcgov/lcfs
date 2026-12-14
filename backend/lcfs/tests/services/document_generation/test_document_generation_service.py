"""DocumentGenerationService against the migrated test database."""

import io
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from botocore.exceptions import ClientError
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError

from lcfs.db.models.document import (
    Document,
    GeneratedDocument,
    GeneratedDocumentFile,
    GeneratedDocumentStatusEnum,
)
from lcfs.db.models.document.Document import DocumentScanStatusEnum
from lcfs.services.document_generation import (
    DocumentGenerationService,
    DocumentTypeDefinition,
    DocumentTypeRegistry,
    OutputFormat,
    RenderRequest,
    StoredDocumentIntegrityError,
    UnsupportedOutputFormatError,
)
from lcfs.services.document_generation.renderers import WeasyPrintPdfRenderer
from lcfs.services.document_generation.repo import GeneratedDocumentRepository
from lcfs.services.document_generation.templates import TEMPLATES_DIR, FileTemplateStore

PARENT_ID = 424242
BODY_TEMPLATE = """\
<section class="document-section">
  <h2>Application</h2>
  <dl class="facts">
    <dt>Applicant</dt><dd>{{ applicant }}</dd>
    <dt>Approved</dt><dd>{{ approved_on|date }}</dd>
  </dl>
  <p class="intensity">{{ carbon_intensity|number }}</p>
</section>
"""


class FakeS3:
    def __init__(self):
        self.objects: dict[str, bytes] = {}
        self.puts = 0

    def put_object(self, Bucket, Key, Body, ContentType):
        self.puts += 1
        self.objects[Key] = Body

    def get_object(self, Bucket, Key):
        if Key not in self.objects:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
        return {"Body": io.BytesIO(self.objects[Key])}


class FakePdfRenderer:
    output_format = OutputFormat.PDF
    media_type = "application/pdf"
    extension = "pdf"

    def __init__(self):
        self.calls = 0

    async def render(self, request):
        self.calls += 1
        return f"%PDF-fake {request.reference} {self.calls}".encode()

    def engine_info(self, request):
        return {"engine": "fake"}


@pytest.fixture
def templates(tmp_path):
    (tmp_path / "test").mkdir()
    (tmp_path / "test" / "summary.html.j2").write_text(BODY_TEMPLATE)
    return FileTemplateStore(tmp_path, TEMPLATES_DIR)


@pytest.fixture
def context_data():
    return {
        "applicant": "Example Fuels <Ltd>",
        "approved_on": date(2026, 11, 27),
        "carbon_intensity": Decimal("18.4249"),
    }


@pytest.fixture
def definition(context_data):
    async def build_context(db, parent_id):
        assert parent_id == PARENT_ID
        return context_data

    return DocumentTypeDefinition(
        key="test.summary",
        parent_type="test_parent",
        title="Test Summary",
        template="test/summary.html.j2",
        build_context=build_context,
        filename_stem=lambda ctx: f"Test Summary {ctx['applicant']}",
    )


@pytest.fixture
def s3():
    return FakeS3()


@pytest.fixture
def renderer():
    return FakePdfRenderer()


@pytest.fixture
def service(dbsession, templates, definition, s3, renderer):
    registry = DocumentTypeRegistry()
    registry.register(definition)
    svc = DocumentGenerationService(
        repo=GeneratedDocumentRepository(dbsession), s3_client=s3
    )
    svc.registry = registry
    svc.templates = templates
    svc.renderers = {OutputFormat.PDF: renderer}
    return svc


async def _rows(dbsession, model):
    return await dbsession.scalar(select(func.count()).select_from(model))


# --- generate / preview -------------------------------------------------------


@pytest.mark.anyio
async def test_generate_freezes_body_context_and_template_version(
    service, templates, dbsession
):
    generated = await service.generate("test.summary", PARENT_ID)

    assert generated.generated_document_id is not None
    assert generated.version == 1
    assert generated.status == GeneratedDocumentStatusEnum.current
    assert generated.document_type == "test.summary"
    assert generated.parent_type == "test_parent"
    assert generated.template_key == "test/summary.html.j2"
    assert generated.template_version == templates.version("test/summary.html.j2")
    assert generated.create_date is not None
    assert generated.reference == f"GD-{generated.generated_document_id:06d}"

    # Stored in its JSON form; the body was rendered from exactly that form.
    assert generated.context == {
        "applicant": "Example Fuels <Ltd>",
        "approved_on": "2026-11-27",
        "carbon_intensity": "18.4249",
    }
    assert "Example Fuels &lt;Ltd&gt;" in generated.content_html
    assert "November 27, 2026" in generated.content_html
    assert '<p class="intensity">18.42</p>' in generated.content_html
    assert templates.render("test/summary.html.j2", generated.context) == (
        generated.content_html
    )


@pytest.mark.anyio
async def test_generate_again_supersedes_the_previous_version(service, dbsession):
    first = await service.generate("test.summary", PARENT_ID)
    second = await service.generate("test.summary", PARENT_ID)

    await dbsession.refresh(first)
    assert first.status == GeneratedDocumentStatusEnum.superseded
    assert second.version == 2
    assert second.status == GeneratedDocumentStatusEnum.current
    current = await service.get_current("test.summary", PARENT_ID)
    assert current.generated_document_id == second.generated_document_id


@pytest.mark.anyio
async def test_preview_renders_without_storing(service, dbsession):
    before = await _rows(dbsession, GeneratedDocument)
    html = await service.preview("test.summary", PARENT_ID)
    assert "Example Fuels &lt;Ltd&gt;" in html
    assert await _rows(dbsession, GeneratedDocument) == before
    assert await service.get_current("test.summary", PARENT_ID) is None


# --- get_file -----------------------------------------------------------------


@pytest.mark.anyio
async def test_first_download_renders_and_stores_then_serves_the_stored_file(
    service, renderer, s3, dbsession
):
    generated = await service.generate("test.summary", PARENT_ID)

    first = await service.get_file(generated, OutputFormat.PDF)
    second = await service.get_file(generated, OutputFormat.PDF)

    assert renderer.calls == 1
    assert s3.puts == 1
    assert first.content == second.content
    assert first.media_type == "application/pdf"
    assert first.filename == "Test_Summary_Example_Fuels_Ltd.pdf"

    stored = await dbsession.scalar(
        select(GeneratedDocumentFile).where(
            GeneratedDocumentFile.generated_document_id
            == generated.generated_document_id
        )
    )
    assert stored.output_format == "pdf"
    assert stored.renderer_info == {"engine": "fake"}
    assert len(stored.sha256) == 64

    document = await dbsession.get(Document, stored.document_id)
    assert document.mime_type == "application/pdf"
    assert document.file_size == len(first.content)
    assert document.scan_status == DocumentScanStatusEnum.clean
    assert document.file_key.startswith("lcfs-docs/generated/test_parent/424242/")
    assert s3.objects[document.file_key] == first.content


@pytest.mark.anyio
async def test_tampered_stored_file_is_refused(service, s3):
    generated = await service.generate("test.summary", PARENT_ID)
    await service.get_file(generated, OutputFormat.PDF)
    (key,) = s3.objects
    s3.objects[key] = b"%PDF-something else"

    with pytest.raises(StoredDocumentIntegrityError, match="does not match"):
        await service.get_file(generated, OutputFormat.PDF)


@pytest.mark.anyio
async def test_missing_stored_file_is_reported(service, s3):
    generated = await service.generate("test.summary", PARENT_ID)
    await service.get_file(generated, OutputFormat.PDF)
    s3.objects.clear()

    with pytest.raises(StoredDocumentIntegrityError, match="missing"):
        await service.get_file(generated, OutputFormat.PDF)


@pytest.mark.anyio
async def test_format_the_type_does_not_offer_is_refused(service, definition):
    service.registry = DocumentTypeRegistry()
    service.registry.register(
        DocumentTypeDefinition(
            key=definition.key,
            parent_type=definition.parent_type,
            title=definition.title,
            template=definition.template,
            build_context=definition.build_context,
            filename_stem=definition.filename_stem,
            formats=frozenset(),
        )
    )
    generated = await service.generate("test.summary", PARENT_ID)
    with pytest.raises(UnsupportedOutputFormatError):
        await service.get_file(generated, OutputFormat.PDF)


@pytest.mark.anyio
async def test_end_to_end_with_weasyprint(service, templates, s3, dbsession):
    service.renderers = {OutputFormat.PDF: WeasyPrintPdfRenderer(templates)}
    generated = await service.generate("test.summary", PARENT_ID)

    rendered = await service.get_file(generated, OutputFormat.PDF)

    assert rendered.content.startswith(b"%PDF-1.7")
    stored = await dbsession.scalar(
        select(GeneratedDocumentFile).where(
            GeneratedDocumentFile.generated_document_id
            == generated.generated_document_id
        )
    )
    assert stored.renderer_info["engine"] == "weasyprint"
    assert stored.renderer_info["pdf_variant"] == "pdf/a-2a"


# --- Database guarantees --------------------------------------------------------


@pytest.mark.anyio
async def test_issued_content_cannot_be_edited(service, dbsession):
    generated = await service.generate("test.summary", PARENT_ID)
    generated.content_html = "<p>rewritten</p>"
    with pytest.raises(DBAPIError, match="issued record"):
        await dbsession.flush()


@pytest.mark.anyio
async def test_status_can_still_change(service, dbsession):
    generated = await service.generate("test.summary", PARENT_ID)
    generated.status = GeneratedDocumentStatusEnum.void
    await dbsession.flush()
    await dbsession.refresh(generated)
    assert generated.status == GeneratedDocumentStatusEnum.void


@pytest.mark.anyio
async def test_stored_files_are_write_once(service, dbsession):
    generated = await service.generate("test.summary", PARENT_ID)
    await service.get_file(generated, OutputFormat.PDF)
    stored = await dbsession.scalar(
        select(GeneratedDocumentFile).where(
            GeneratedDocumentFile.generated_document_id
            == generated.generated_document_id
        )
    )
    stored.sha256 = "0" * 64
    with pytest.raises(DBAPIError, match="cannot change"):
        await dbsession.flush()


@pytest.mark.anyio
async def test_only_one_current_version_per_parent(dbsession):
    def row(version):
        return GeneratedDocument(
            document_type="test.summary",
            parent_type="test_parent",
            parent_id=PARENT_ID,
            version=version,
            status=GeneratedDocumentStatusEnum.current,
            template_key="t",
            template_version="v",
            content_html="<p></p>",
            context={},
        )

    dbsession.add_all([row(1), row(2)])
    with pytest.raises(DBAPIError, match="uq_generated_document_current"):
        await dbsession.flush()


@pytest.mark.anyio
async def test_new_tables_are_audited(dbsession):
    result = await dbsession.execute(
        text(
            "SELECT c.relname FROM pg_trigger t "
            "JOIN pg_class c ON c.oid = t.tgrelid "
            "JOIN pg_proc p ON p.oid = t.tgfoid "
            "WHERE p.proname = 'audit_trigger_func' "
            "AND c.relname IN ('generated_document', 'generated_document_file')"
        )
    )
    assert set(result.scalars()) == {"generated_document", "generated_document_file"}


# --- Live exports -------------------------------------------------------------


class RecordingRenderer(FakePdfRenderer):
    def __init__(self):
        super().__init__()
        self.requests = []

    async def render(self, request):
        self.requests.append(request)
        return await super().render(request)


@pytest.fixture
def live_service(service, templates):
    registry = DocumentTypeRegistry()
    registry.register(
        DocumentTypeDefinition(
            key="test.live",
            parent_type="test_parent",
            title="Live Summary",
            template="test/summary.html.j2",
            filename_stem=lambda ctx: f"Live {ctx['applicant']}",
        )
    )
    service.registry = registry
    service.renderers = {OutputFormat.PDF: RecordingRenderer()}
    return service


@pytest.mark.anyio
async def test_render_now_renders_without_storing(
    live_service, s3, dbsession, context_data
):
    before = (
        await _rows(dbsession, GeneratedDocument),
        await _rows(dbsession, GeneratedDocumentFile),
    )

    rendered = await live_service.render_now("test.live", context_data)

    assert rendered.content.startswith(b"%PDF-fake")
    assert rendered.media_type == "application/pdf"
    assert rendered.filename == "Live_Example_Fuels_Ltd.pdf"
    (request,) = live_service.renderers[OutputFormat.PDF].requests
    assert request.reference is None  # not an issued record
    assert request.context["approved_on"] == "2026-11-27"  # JSON form
    assert "Example Fuels &lt;Ltd&gt;" in request.content_html
    assert s3.puts == 0
    assert (
        await _rows(dbsession, GeneratedDocument),
        await _rows(dbsession, GeneratedDocumentFile),
    ) == before


@pytest.mark.anyio
async def test_live_types_cannot_be_issued(live_service):
    with pytest.raises(ValueError, match="live export"):
        await live_service.generate("test.live", PARENT_ID)


def test_live_layout_says_generated_instead_of_a_document_number(
    templates, context_data
):
    renderer = WeasyPrintPdfRenderer(templates)
    definition = DocumentTypeDefinition(
        key="test.live",
        parent_type="test_parent",
        title="Live Summary",
        template="test/summary.html.j2",
        filename_stem=lambda ctx: "x",
    )
    page_html = renderer.page_html(
        RenderRequest(
            definition=definition,
            content_html="<p>Body</p>",
            context={},
            reference=None,
            issued_at=datetime(2026, 11, 30, 18, 0, tzinfo=timezone.utc),
        )
    )
    assert "Generated November 30, 2026" in page_html
    assert 'class="document-reference"' not in page_html
