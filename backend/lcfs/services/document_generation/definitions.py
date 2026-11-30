"""What a generated document type is: its data, its template, its outputs."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Awaitable, Callable, Mapping, Optional

from sqlalchemy.ext.asyncio import AsyncSession


class OutputFormat(str, Enum):
    """File formats a generated document can be downloaded as."""

    PDF = "pdf"


# Collects the merge data for one parent record. The result is stored with the
# generated document, so it must be JSON-serializable after
# pydantic_core.to_jsonable_python (dates, Decimals and enums are fine).
ContextBuilder = Callable[[AsyncSession, int], Awaitable[Mapping[str, Any]]]


@dataclass(frozen=True)
class DocumentTypeDefinition:
    """
    One kind of generated document, for example a CI application's approval
    summary. Domains register these; the generation service does the rest.

    ``template`` renders the body fragment that is shown in the portal and
    frozen at generation time. ``layout`` wraps that fragment with the
    letterhead and page furniture for file outputs such as PDF.
    """

    key: str
    parent_type: str
    title: str
    template: str
    build_context: ContextBuilder
    # Download filename without extension, from the frozen context.
    filename_stem: Callable[[Mapping[str, Any]], str]
    layout: str = "layouts/letter.html.j2"
    formats: frozenset[OutputFormat] = field(
        default_factory=lambda: frozenset({OutputFormat.PDF})
    )
    # WeasyPrint variant. PDF/A-2a is archival and tagged (accessible structure).
    pdf_variant: Optional[str] = "pdf/a-2a"


@dataclass(frozen=True)
class RenderRequest:
    """Everything a file renderer may use; all of it is frozen with the record."""

    definition: DocumentTypeDefinition
    content_html: str
    context: Mapping[str, Any]
    reference: str
    issued_at: datetime


@dataclass(frozen=True)
class RenderedFile:
    content: bytes
    media_type: str
    filename: str
