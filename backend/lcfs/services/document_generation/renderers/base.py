from typing import Any, Mapping, Protocol

from lcfs.services.document_generation.definitions import OutputFormat, RenderRequest


class FileRenderer(Protocol):
    """
    Turns a frozen generated document into a file in one output format.

    Renderers get the frozen HTML fragment and the frozen merge data, so an
    HTML engine (WeasyPrint) and a non-HTML one (a Word template, Typst) fit
    the same seam.
    """

    output_format: OutputFormat
    media_type: str
    extension: str

    async def render(self, request: RenderRequest) -> bytes: ...

    def engine_info(self, request: RenderRequest) -> Mapping[str, Any]:
        """Engine name, version and settings, recorded with the stored file."""
        ...
