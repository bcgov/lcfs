"""
System-generated documents (approval summaries, letters, ...).

A domain registers a ``DocumentTypeDefinition`` in ``document_types``, then
calls ``DocumentGenerationService.generate`` when the document is issued and
``get_file`` when a user downloads it. See service.py for the lifecycle.
"""

from lcfs.services.document_generation.definitions import (
    DocumentTypeDefinition,
    OutputFormat,
    RenderedFile,
    RenderRequest,
)
from lcfs.services.document_generation.exceptions import (
    DocumentGenerationError,
    DocumentRenderTimeoutError,
    StoredDocumentIntegrityError,
    UnknownDocumentTypeError,
    UnsupportedOutputFormatError,
)
from lcfs.services.document_generation.registry import (
    DocumentTypeRegistry,
    document_types,
)
from lcfs.services.document_generation.service import (
    DocumentGenerationService,
    file_response_headers,
)

__all__ = [
    "DocumentGenerationError",
    "DocumentGenerationService",
    "DocumentRenderTimeoutError",
    "DocumentTypeDefinition",
    "DocumentTypeRegistry",
    "OutputFormat",
    "RenderRequest",
    "RenderedFile",
    "StoredDocumentIntegrityError",
    "UnknownDocumentTypeError",
    "UnsupportedOutputFormatError",
    "document_types",
    "file_response_headers",
]
