// Quill Next's semantic HTML export encodes ordinary spaces as &nbsp;.
export const normalizeQuillHtml = (html: string): string =>
  html.replace(/&nbsp;|\u00a0/g, ' ')
