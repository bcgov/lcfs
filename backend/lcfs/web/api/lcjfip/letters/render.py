"""
Render LCJFIP letters to HTML and PDF (#5284, #5285, #5286).

Templates run in a sandbox with autoescaping and StrictUndefined: merge data
is escaped wherever it lands, and a template that names a value the merge
data does not have fails instead of printing a blank. PDFs go through the
WeasyPrint renderer the forms export already uses, whose URL fetcher reaches
nothing but inline data: URLs.
"""

import asyncio
import os

from fastapi import HTTPException, status
from jinja2 import FileSystemLoader, StrictUndefined, select_autoescape
from jinja2.sandbox import SandboxedEnvironment

from lcfs.settings import settings
from lcfs.web.api.forms.export import _render_pdf
from lcfs.web.api.lcjfip.letters.content import DEFINITIONS, LetterDefinition

_TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")

_ENV = SandboxedEnvironment(
    loader=FileSystemLoader(_TEMPLATE_DIR),
    autoescape=select_autoescape(
        enabled_extensions=("html", "j2"), default_for_string=True
    ),
    undefined=StrictUndefined,
    trim_blocks=True,
    lstrip_blocks=True,
)


def render_html(definition: LetterDefinition, data: dict) -> str:
    return _ENV.get_template(definition.template).render(data=data)


async def render_pdf(definition: LetterDefinition, data: dict) -> bytes:
    html = render_html(definition, data)
    # WeasyPrint is CPU-bound and synchronous: run it off the event loop and
    # bound how long a request waits for it.
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_render_pdf, html),
            timeout=settings.pdf_render_timeout_seconds,
        )
    except asyncio.TimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="PDF generation timed out.",
        ) from exc


__all__ = ["DEFINITIONS", "render_html", "render_pdf"]
