import type { TOptions } from 'i18next'

/**
 * Any i18next `t` function: the one returned by `useTranslation()`, a
 * `TFunction` prop, or `i18n.t` (i18next binds it to its instance).
 */
type Translate = (key: string | string[], options?: TOptions) => unknown

/** A `t` whose interpolated values are always HTML-escaped. */
export type HtmlTranslate = (
  key: string | string[],
  options?: TOptions
) => string

/**
 * Wrap `t` for translations that are rendered as HTML
 * (`dangerouslySetInnerHTML`).
 *
 * Escaping is off globally in `i18n.ts` because React already escapes text
 * nodes. HTML sinks skip React's escaping, so this turns escaping back on
 * for the interpolated values only: markup written in the translation string
 * itself is kept, while every value passed in (names, dates, organization
 * data) is HTML-escaped. Callers cannot switch it off per call.
 *
 * @example
 * const { t } = useTranslation(['report'])
 * const tHtml = createHtmlTranslator(t)
 * <span dangerouslySetInnerHTML={{ __html: tHtml('report:key', { name }) }} />
 */
export const createHtmlTranslator =
  (t: Translate): HtmlTranslate =>
  (key, options) =>
    String(
      t(key, {
        ...options,
        interpolation: { ...options?.interpolation, escapeValue: true }
      })
    )
