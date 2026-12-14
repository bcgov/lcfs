import DOMPurify from 'dompurify'

/**
 * Sanitize a generated document's body HTML (e.g. a CI approval summary)
 * before showing it in the portal.
 *
 * The body is server-rendered from an autoescaped template, so this is
 * defense in depth: ordinary document markup (sections, headings, definition
 * lists, tables, classes) stays; scripts, frames, forms, inline styles and
 * event handlers go.
 */
export const sanitizeDocumentHtml = (html: string | null | undefined): string =>
  DOMPurify.sanitize(html ?? '', {
    USE_PROFILES: { html: true },
    FORBID_TAGS: ['style', 'script', 'iframe', 'object', 'embed', 'form'],
    FORBID_ATTR: ['style']
  })
