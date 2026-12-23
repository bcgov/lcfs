class DocumentGenerationError(Exception):
    """Base error for the document generation module."""


class UnknownDocumentTypeError(DocumentGenerationError):
    pass


class UnsupportedOutputFormatError(DocumentGenerationError):
    pass


class DocumentRenderTimeoutError(DocumentGenerationError):
    pass


class StoredDocumentIntegrityError(DocumentGenerationError):
    """The stored file no longer matches the checksum recorded when it was issued."""
