"""
Render LCJFIP letters to HTML and PDF (#5284, #5285, #5286).

Letters use the repo's existing document template engine, the one the forms
export renders the fuel supplier declaration with (``lcfs.web.api.forms.export``):
its templates live in ``forms/templates/lcjfip/``, it autoescapes everything,
and its PDFs go through WeasyPrint with a URL fetcher that reaches nothing
but inline data: URLs, off the event loop and under the render timeout.

That engine uses Jinja's default Undefined, not StrictUndefined, so a name a
template gets wrong renders as nothing rather than failing. Two things stand
in for strict handling: the ``v()`` macro shows any undefined, None or blank
value as its marked [placeholder], and the tests render every letter with
StrictUndefined over the same templates.
"""

from lcfs.web.api.forms.export import render_pdf_bytes, render_template
from lcfs.web.api.lcjfip.letters.content import LetterDefinition


def render_html(definition: LetterDefinition, data: dict) -> str:
    return render_template(definition.template, data=data)


async def render_pdf(definition: LetterDefinition, data: dict) -> bytes:
    return await render_pdf_bytes(render_html(definition, data))
