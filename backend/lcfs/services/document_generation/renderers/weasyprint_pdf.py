"""
PDF output through WeasyPrint.

The frozen body fragment is wrapped in the document type's layout
(letterhead, running header and footer, page numbers) and rendered with
CSS Paged Media. Rendering is CPU-bound and synchronous, so it runs in a
worker thread, behind a per-process concurrency cap and a deadline.
"""

import asyncio
import weakref
from typing import Any, Mapping, Optional

from markupsafe import Markup

from lcfs.services.document_generation.assets import (
    assets_version,
    font_face_css,
    print_css,
)
from lcfs.services.document_generation.definitions import OutputFormat, RenderRequest
from lcfs.services.document_generation.exceptions import DocumentRenderTimeoutError
from lcfs.services.document_generation.templates import FileTemplateStore
from lcfs.settings import settings

# Render slots per event loop (a semaphore is bound to the loop it first waits
# on) and per limit. Every renderer configured with the same limit shares one
# semaphore; in production that is settings.pdf_render_concurrency.
_render_slots: (
    "weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, dict[int, asyncio.Semaphore]]"
) = weakref.WeakKeyDictionary()


def _slots(limit: int) -> asyncio.Semaphore:
    by_limit = _render_slots.setdefault(asyncio.get_running_loop(), {})
    slots = by_limit.get(limit)
    if slots is None:
        slots = by_limit[limit] = asyncio.Semaphore(limit)
    return slots


def data_only_url_fetcher():
    """
    A URL fetcher that resolves nothing but inline data: URLs.

    WeasyPrint's default fetcher follows file:, http: and ftp: URLs, so any
    text that reached the HTML as markup could read local files or call
    internal services. Fonts are inlined, so nothing else is needed.
    """
    from weasyprint import URLFetcher  # heavy import, deferred

    return URLFetcher(allowed_protocols=["data"])


class WeasyPrintPdfRenderer:
    output_format = OutputFormat.PDF
    media_type = "application/pdf"
    extension = "pdf"

    def __init__(
        self,
        layouts: Optional[FileTemplateStore] = None,
        timeout_seconds: Optional[float] = None,
        max_concurrency: Optional[int] = None,
    ) -> None:
        self.layouts = layouts or FileTemplateStore()
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else settings.pdf_render_timeout_seconds
        )
        self.max_concurrency = max_concurrency or settings.pdf_render_concurrency

    def page_html(self, request: RenderRequest) -> str:
        """The full HTML page that goes to WeasyPrint."""
        return self.layouts.render(
            request.definition.layout,
            {
                "title": request.definition.document_title(request.context),
                "reference": request.reference,
                "issued_at": request.issued_at,
                "context": request.context,
                # Trusted: our own autoescaped render output and bundled CSS.
                "body": Markup(request.content_html),
                "styles": Markup(font_face_css() + "\n" + print_css()),
            },
        )

    def render_sync(
        self, page_html: str, variant: Optional[str], identifier: bytes
    ) -> bytes:
        from weasyprint import HTML  # heavy import, deferred

        return HTML(string=page_html, url_fetcher=data_only_url_fetcher()).write_pdf(
            pdf_variant=variant, pdf_identifier=identifier
        )

    async def render(self, request: RenderRequest) -> bytes:
        page_html = self.page_html(request)
        variant = request.definition.pdf_variant
        identifier = (
            request.reference
            or f"{request.definition.key}@{request.issued_at.isoformat()}"
        ).encode()
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.timeout_seconds
        slots = _slots(self.max_concurrency)

        try:
            await asyncio.wait_for(slots.acquire(), timeout=self.timeout_seconds)
        except asyncio.TimeoutError:
            raise DocumentRenderTimeoutError(
                "No PDF render slot became free in time."
            ) from None

        task = asyncio.ensure_future(
            asyncio.to_thread(self.render_sync, page_html, variant, identifier)
        )

        def _finished(done: asyncio.Future) -> None:
            # The worker thread can't be cancelled, so the slot is held until
            # it really finishes, even after the caller has timed out.
            slots.release()
            if not done.cancelled():
                done.exception()  # mark retrieved; a timed-out failure is moot

        task.add_done_callback(_finished)
        try:
            return await asyncio.wait_for(
                asyncio.shield(task), timeout=max(deadline - loop.time(), 0)
            )
        except asyncio.TimeoutError:
            raise DocumentRenderTimeoutError("PDF generation timed out.") from None

    def engine_info(self, request: RenderRequest) -> Mapping[str, Any]:
        import weasyprint

        return {
            "engine": "weasyprint",
            "version": weasyprint.__version__,
            "pdf_variant": request.definition.pdf_variant,
            "layout": request.definition.layout,
            "layout_version": self.layouts.version(request.definition.layout),
            "assets_version": assets_version(),
        }
