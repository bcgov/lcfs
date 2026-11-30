"""
Generates, keeps and serves system-generated documents.

1. ``generate`` freezes a document: it builds the merge data, renders the body
   fragment and stores both with the template version. Call it inside the
   transaction of the action that issues the document (e.g. the Director's
   approval), so the action and its record commit together. It is cheap: no
   file is rendered here.
2. The portal shows ``GeneratedDocument.content_html``.
3. ``get_file`` renders a file output (PDF) from the frozen snapshot the first
   time it is asked for, stores it, and serves the stored bytes from then on.
   Renders are not byte-reproducible (they carry timestamps), so the stored
   file is the record and its SHA-256 is checked on every read.

Access control stays with the domain routes that expose a document.
"""

import hashlib
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Mapping, Optional

import structlog
from botocore.exceptions import ClientError
from fastapi import Depends
from pydantic_core import to_jsonable_python
from starlette.concurrency import run_in_threadpool

from lcfs.db.models.document import (
    Document,
    GeneratedDocument,
    GeneratedDocumentFile,
    GeneratedDocumentStatusEnum,
)
from lcfs.db.models.document.Document import DocumentScanStatusEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.services.document_generation.definitions import (
    DocumentTypeDefinition,
    OutputFormat,
    RenderedFile,
    RenderRequest,
)
from lcfs.services.document_generation.exceptions import (
    StoredDocumentIntegrityError,
    UnsupportedOutputFormatError,
)
from lcfs.services.document_generation.registry import (
    DocumentTypeRegistry,
    document_types,
)
from lcfs.services.document_generation.renderers import (
    FileRenderer,
    WeasyPrintPdfRenderer,
)
from lcfs.services.document_generation.repo import GeneratedDocumentRepository
from lcfs.services.document_generation.templates import FileTemplateStore
from lcfs.services.s3.dependency import get_s3_client
from lcfs.settings import settings

logger = structlog.get_logger(__name__)

_default_templates: Optional[FileTemplateStore] = None


def default_template_store() -> FileTemplateStore:
    """One shared store, so Jinja's compiled-template cache is reused."""
    global _default_templates
    if _default_templates is None:
        _default_templates = FileTemplateStore()
    return _default_templates


def safe_filename_stem(value: str, max_length: int = 120) -> str:
    """ASCII letters, digits, '-' and '_' only: safe in a Content-Disposition header."""
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", value).strip("_")
    return stem[:max_length] or "document"


class DocumentGenerationService:
    def __init__(
        self,
        repo: GeneratedDocumentRepository = Depends(),
        s3_client=Depends(get_s3_client),
    ) -> None:
        self.repo = repo
        self.s3_client = s3_client
        self.registry: DocumentTypeRegistry = document_types
        self.templates: FileTemplateStore = default_template_store()
        self.renderers: dict[OutputFormat, FileRenderer] = {
            OutputFormat.PDF: WeasyPrintPdfRenderer(self.templates),
        }

    # --- Generation ---------------------------------------------------------

    async def build_context(
        self, definition: DocumentTypeDefinition, parent_id: int
    ) -> dict[str, Any]:
        """
        The merge data in its stored (JSON) form. Templates always render from
        this form, so re-rendering from the stored context gives the same body.
        """
        if definition.build_context is None:
            raise ValueError(
                f"{definition.key} is a live export with no context builder; "
                "use render_now with a context."
            )
        raw = await definition.build_context(self.repo.db, parent_id)
        return to_jsonable_python(dict(raw))

    async def render_now(
        self,
        document_type: str,
        context: Mapping[str, Any],
        output_format: OutputFormat = OutputFormat.PDF,
    ) -> RenderedFile:
        """
        A live export: render a file from context the caller built from current
        data. Nothing is stored and the file carries no document number, so it
        is a convenience copy, not an issued record.
        """
        definition = self.registry.get(document_type)
        renderer = self._renderer(definition, output_format)
        context = to_jsonable_python(dict(context))
        request = RenderRequest(
            definition=definition,
            content_html=self.templates.render(definition.template, context),
            context=context,
            reference=None,
            issued_at=datetime.now(timezone.utc),
        )
        return RenderedFile(
            content=await renderer.render(request),
            media_type=renderer.media_type,
            filename=self._filename(definition, context, renderer),
        )

    def _renderer(
        self, definition: DocumentTypeDefinition, output_format: OutputFormat
    ) -> FileRenderer:
        if (
            output_format not in definition.formats
            or output_format not in self.renderers
        ):
            raise UnsupportedOutputFormatError(
                f"{definition.key} has no {output_format.value} output."
            )
        return self.renderers[output_format]

    @staticmethod
    def _filename(
        definition: DocumentTypeDefinition,
        context: Mapping[str, Any],
        renderer: FileRenderer,
    ) -> str:
        return (
            f"{safe_filename_stem(definition.filename_stem(context))}"
            f".{renderer.extension}"
        )

    async def preview(self, document_type: str, parent_id: int) -> str:
        """The body fragment as it would be issued now. Nothing is stored."""
        definition = self.registry.get(document_type)
        context = await self.build_context(definition, parent_id)
        return self.templates.render(definition.template, context)

    async def generate(
        self,
        document_type: str,
        parent_id: int,
        user: Optional[UserProfile] = None,
    ) -> GeneratedDocument:
        """Freeze a new version of the document; the previous one is superseded."""
        definition = self.registry.get(document_type)
        context = await self.build_context(definition, parent_id)
        content_html = self.templates.render(definition.template, context)

        current = await self.repo.get_current(
            definition.key, definition.parent_type, parent_id, for_update=True
        )
        version = (
            await self.repo.latest_version(
                definition.key, definition.parent_type, parent_id
            )
            + 1
        )
        if current is not None:
            current.status = GeneratedDocumentStatusEnum.superseded
            # Before the insert: one current version per parent is enforced.
            await self.repo.flush()

        generated = GeneratedDocument(
            document_type=definition.key,
            parent_type=definition.parent_type,
            parent_id=parent_id,
            version=version,
            status=GeneratedDocumentStatusEnum.current,
            template_key=definition.template,
            template_version=self.templates.version(definition.template),
            content_html=content_html,
            context=context,
            generated_by_user_id=getattr(user, "user_profile_id", None),
        )
        generated = await self.repo.add(generated)
        logger.info(
            "Generated document issued",
            document_type=definition.key,
            parent_type=definition.parent_type,
            parent_id=parent_id,
            generated_document_id=generated.generated_document_id,
            version=version,
        )
        return generated

    async def get_current(
        self, document_type: str, parent_id: int
    ) -> Optional[GeneratedDocument]:
        definition = self.registry.get(document_type)
        return await self.repo.get_current(
            definition.key, definition.parent_type, parent_id
        )

    # --- File outputs -------------------------------------------------------

    async def get_file(
        self, generated: GeneratedDocument, output_format: OutputFormat
    ) -> RenderedFile:
        definition = self.registry.get(generated.document_type)
        renderer = self._renderer(definition, output_format)
        filename = self._filename(definition, generated.context, renderer)

        stored = await self.repo.get_file(
            generated.generated_document_id, output_format.value
        )
        if stored is None:
            # Serialize the first render, then check again: a concurrent
            # request may have stored the file while this one waited.
            await self.repo.get_by_id(generated.generated_document_id, for_update=True)
            stored = await self.repo.get_file(
                generated.generated_document_id, output_format.value
            )
        if stored is None:
            content = await self._render_and_store(
                generated, definition, renderer, output_format, filename
            )
        else:
            content = await self._read_stored(stored)
        return RenderedFile(
            content=content, media_type=renderer.media_type, filename=filename
        )

    async def _render_and_store(
        self,
        generated: GeneratedDocument,
        definition: DocumentTypeDefinition,
        renderer: FileRenderer,
        output_format: OutputFormat,
        filename: str,
    ) -> bytes:
        request = RenderRequest(
            definition=definition,
            content_html=generated.content_html,
            context=generated.context,
            reference=generated.reference,
            issued_at=generated.create_date,
        )
        content = await renderer.render(request)
        file_key = (
            f"{settings.s3_docs_path}/generated/{generated.parent_type}/"
            f"{generated.parent_id}/{uuid.uuid4()}.{renderer.extension}"
        )
        # boto3 blocks, so keep it off the event loop
        await run_in_threadpool(
            self.s3_client.put_object,
            Bucket=settings.s3_bucket,
            Key=file_key,
            Body=content,
            ContentType=renderer.media_type,
        )
        document = Document(
            file_key=file_key,
            file_name=filename,
            file_size=len(content),
            mime_type=renderer.media_type,
            # Rendered by the system from its own templates, not uploaded.
            scan_status=DocumentScanStatusEnum.clean,
        )
        await self.repo.add_file(
            document,
            GeneratedDocumentFile(
                generated_document_id=generated.generated_document_id,
                output_format=output_format.value,
                sha256=hashlib.sha256(content).hexdigest(),
                renderer_info=dict(renderer.engine_info(request)),
            ),
        )
        logger.info(
            "Generated document file stored",
            generated_document_id=generated.generated_document_id,
            output_format=output_format.value,
            file_size=len(content),
        )
        return content

    async def _read_stored(self, stored: GeneratedDocumentFile) -> bytes:
        document = await self.repo.get_document(stored.document_id)
        try:
            if document is None:
                raise KeyError(stored.document_id)
            response = await run_in_threadpool(
                self.s3_client.get_object,
                Bucket=settings.s3_bucket,
                Key=document.file_key,
            )
        except (KeyError, ClientError) as exc:
            if isinstance(exc, ClientError) and exc.response.get("Error", {}).get(
                "Code"
            ) not in ("NoSuchKey", "404"):
                raise
            logger.error(
                "Stored generated document is missing",
                generated_document_file_id=stored.generated_document_file_id,
                document_id=stored.document_id,
            )
            raise StoredDocumentIntegrityError(
                "The stored file for this document is missing."
            ) from exc
        content = await run_in_threadpool(response["Body"].read)
        if hashlib.sha256(content).hexdigest() != stored.sha256:
            logger.error(
                "Stored generated document does not match its checksum",
                generated_document_file_id=stored.generated_document_file_id,
                document_id=stored.document_id,
            )
            raise StoredDocumentIntegrityError(
                "The stored file does not match the file that was issued."
            )
        return content


def file_response_headers(rendered: RenderedFile) -> Mapping[str, str]:
    return {"Content-Disposition": f'attachment; filename="{rendered.filename}"'}
