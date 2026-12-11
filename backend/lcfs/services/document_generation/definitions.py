"""What a generated document type is: its data, its template, its outputs."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Awaitable, Callable, Mapping, Optional

from sqlalchemy.ext.asyncio import AsyncSession


class OutputFormat(str, Enum):
    """File formats a generated document can be downloaded as."""

    PDF = "pdf"


# Collects the merge data for one parent record, for issued documents. The
# result is stored with the generated document, so it must be JSON-serializable
# after pydantic_core.to_jsonable_python (dates, Decimals and enums are fine).
ContextBuilder = Callable[[AsyncSession, int], Awaitable[Mapping[str, Any]]]


@dataclass(frozen=True)
class DocumentTypeDefinition:
    """
    One kind of generated document. Domains register these; the generation
    service does the rest. A type is used in one of two ways:

    - Issued (e.g. a CI application's approval summary): ``generate`` freezes
      the body and data, and files are rendered from that record once.
      Needs ``build_context``.
    - Live export (e.g. a compliance report summary): the domain builds the
      context with its own services and ``render_now`` renders a file from
      current data. Nothing is stored.

    ``template`` renders the body fragment. ``layout`` wraps it with the
    letterhead and page furniture for file outputs such as PDF.
    """

    key: str
    parent_type: str
    title: str
    template: str
    # Download filename without extension, from the context.
    filename_stem: Callable[[Mapping[str, Any]], str]
    build_context: Optional[ContextBuilder] = None
    layout: str = "layouts/letter.html.j2"
    formats: frozenset[OutputFormat] = field(
        default_factory=lambda: frozenset({OutputFormat.PDF})
    )
    # WeasyPrint variant. PDF/A-2a is archival and tagged (accessible structure).
    pdf_variant: Optional[str] = "pdf/a-2a"
    # A title that depends on the data, e.g. "2025 Compliance Report".
    # Defaults to ``title``.
    title_for: Optional[Callable[[Mapping[str, Any]], str]] = None

    def document_title(self, context: Mapping[str, Any]) -> str:
        return self.title_for(context) if self.title_for else self.title


@dataclass(frozen=True)
class RenderRequest:
    """
    Everything a file renderer may use. For an issued document all of it is
    frozen with the record; a live export has no ``reference`` and
    ``issued_at`` is when it was rendered.
    """

    definition: DocumentTypeDefinition
    content_html: str
    context: Mapping[str, Any]
    reference: Optional[str]
    issued_at: datetime


@dataclass(frozen=True)
class RenderedFile:
    content: bytes
    media_type: str
    filename: str
