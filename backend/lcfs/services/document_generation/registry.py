"""Registered document types, keyed by ``DocumentTypeDefinition.key``."""

from typing import Iterator

from lcfs.services.document_generation.definitions import DocumentTypeDefinition
from lcfs.services.document_generation.exceptions import UnknownDocumentTypeError


class DocumentTypeRegistry:
    def __init__(self) -> None:
        self._types: dict[str, DocumentTypeDefinition] = {}

    def register(self, definition: DocumentTypeDefinition) -> DocumentTypeDefinition:
        existing = self._types.get(definition.key)
        if existing is not None and existing is not definition:
            raise ValueError(f"Document type '{definition.key}' is already registered.")
        self._types[definition.key] = definition
        return definition

    def get(self, key: str) -> DocumentTypeDefinition:
        try:
            return self._types[key]
        except KeyError:
            raise UnknownDocumentTypeError(f"Unknown document type '{key}'.") from None

    def __contains__(self, key: object) -> bool:
        return key in self._types

    def __iter__(self) -> Iterator[DocumentTypeDefinition]:
        return iter(self._types.values())


# Domains register their document types here at import time.
document_types = DocumentTypeRegistry()
