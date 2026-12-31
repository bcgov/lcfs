"""The WeasyPrint renderer: layout, safety, PDF variant, deadline and slot cap."""

import asyncio
import re
import time
import zlib
from datetime import datetime, timezone

import pytest

from lcfs.services.document_generation import (
    DocumentRenderTimeoutError,
    DocumentTypeDefinition,
    RenderRequest,
)
from lcfs.services.document_generation.renderers.weasyprint_pdf import (
    WeasyPrintPdfRenderer,
    _slots,
    data_only_url_fetcher,
)

ISSUED_AT = datetime(2026, 11, 27, 22, 5, tzinfo=timezone.utc)


async def _no_context(db, parent_id):
    return {}


def _request(body="<p>Approved.</p>", variant="pdf/a-2a"):
    definition = DocumentTypeDefinition(
        key="test.summary",
        parent_type="test_parent",
        title="Sample Approval Summary",
        template="unused.html.j2",
        build_context=_no_context,
        filename_stem=lambda ctx: "Sample",
        pdf_variant=variant,
    )
    return RenderRequest(
        definition=definition,
        content_html=body,
        context={},
        reference="GD-000042",
        issued_at=ISSUED_AT,
    )


def test_page_html_wraps_the_frozen_body_in_the_letter_layout():
    html = WeasyPrintPdfRenderer().page_html(
        _request(body='<section class="callout"><p>Wording &amp; terms</p></section>')
    )
    assert '<html lang="en-CA">' in html
    assert "<title>Sample Approval Summary</title>" in html
    assert "GD-000042" in html
    # The body is inserted as-is: it was escaped when it was frozen.
    assert '<section class="callout"><p>Wording &amp; terms</p></section>' in html
    assert 'font-family: "BC Sans"' in html
    assert "data:font/woff2;base64," in html


def test_fetcher_only_resolves_data_urls():
    fetcher = data_only_url_fetcher()
    for url in ("file:///etc/hosts", "http://169.254.169.254/latest", "ftp://x/y"):
        with pytest.raises(ValueError, match="disallowed protocol"):
            fetcher.fetch(url)


def test_long_documents_paginate():
    from weasyprint import HTML

    rows = "".join(
        f"<tr><td>Row {i}</td><td class='numeric'>{i}.00</td></tr>" for i in range(80)
    )
    body = (
        '<table class="data-table"><thead><tr><th>Item</th><th>Value</th></tr>'
        f"</thead><tbody>{rows}</tbody></table>"
    )
    renderer = WeasyPrintPdfRenderer()
    document = HTML(
        string=renderer.page_html(_request(body)), url_fetcher=data_only_url_fetcher()
    ).render()
    assert len(document.pages) >= 2


def _inflated(pdf: bytes) -> bytes:
    """The PDF with its Flate-compressed streams expanded, for searching."""
    parts = [pdf]
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf, re.S):
        try:
            parts.append(zlib.decompress(match.group(1)))
        except zlib.error:
            pass
    return b"\n".join(parts)


@pytest.mark.anyio
async def test_render_produces_a_tagged_pdf_a_document():
    pdf = await WeasyPrintPdfRenderer().render(_request())
    assert pdf.startswith(b"%PDF-1.7")
    content = _inflated(pdf)
    # PDF/A-2a identification in the XMP metadata
    assert b'pdfaid:part="2" pdfaid:conformance="A"' in content
    # Tagged structure and document language, for screen readers
    assert b"/StructTreeRoot" in content
    assert b"/MarkInfo <</Marked true>>" in content
    assert b"/Lang (en-CA)" in content
    # The bundled BC Sans is embedded (subset), not a fallback font
    assert re.search(rb"/FontName /[A-Z]{6}\+BC-Sans\b", content)
    assert b"DejaVu" not in content


def test_engine_info_records_what_rendered_the_file():
    info = WeasyPrintPdfRenderer().engine_info(_request())
    assert info["engine"] == "weasyprint"
    assert info["pdf_variant"] == "pdf/a-2a"
    assert info["layout"] == "layouts/letter.html.j2"
    assert len(info["layout_version"]) == 64
    assert len(info["assets_version"]) == 64


@pytest.mark.anyio
async def test_render_slots_are_shared_per_limit():
    # A renderer with another limit must not inherit the first one's semaphore
    # (the whole test session can run on one event loop).
    assert _slots(2) is _slots(2)
    assert _slots(1) is not _slots(2)


@pytest.mark.anyio
async def test_render_times_out_and_holds_the_slot_until_the_worker_finishes():
    renderer = WeasyPrintPdfRenderer(timeout_seconds=0.05, max_concurrency=1)

    def slow_render(page_html, variant, identifier):
        time.sleep(0.3)
        return b"%PDF-late"

    renderer.render_sync = slow_render
    with pytest.raises(DocumentRenderTimeoutError):
        await renderer.render(_request())

    slots = _slots(1)
    # The worker thread is still running, so its slot is still taken...
    assert slots.locked()
    # ...and is handed back once it finishes.
    await asyncio.wait_for(slots.acquire(), timeout=2)
    slots.release()


@pytest.mark.anyio
async def test_render_waits_for_a_free_slot():
    renderer = WeasyPrintPdfRenderer(timeout_seconds=2, max_concurrency=1)
    running = 0
    peak = 0

    def counting_render(page_html, variant, identifier):
        nonlocal running, peak
        running += 1
        peak = max(peak, running)
        time.sleep(0.05)
        running -= 1
        return b"%PDF-ok"

    renderer.render_sync = counting_render
    results = await asyncio.gather(*(renderer.render(_request()) for _ in range(3)))
    assert results == [b"%PDF-ok"] * 3
    assert peak == 1
