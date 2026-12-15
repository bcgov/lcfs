import { describe, it } from 'vite-plus/test'
import { RuleTester } from 'vite-plus/lint/plugins-dev'
import plugin from '../htmlTranslationPlugin.js'

RuleTester.describe = describe
RuleTester.it = it

const ruleTester = new RuleTester({
  languageOptions: { parserOptions: { lang: 'tsx' } }
})

const error = (line) => [{ messageId: 'useHtmlTranslator', line }]

ruleTester.run(
  'no-unescaped-html-translation',
  plugin.rules['no-unescaped-html-translation'],
  {
    valid: [
      // Static translation: nothing to escape
      `<div dangerouslySetInnerHTML={{ __html: t('staticKey') }} />`,
      `<div dangerouslySetInnerHTML={{ __html: i18n.t('report:staticKey') }} />`,
      // Options that are not interpolated
      `<div dangerouslySetInnerHTML={{ __html: t('key', { ns: 'report' }) }} />`,
      // Values go through the helper
      `const tHtml = createHtmlTranslator(t)
       const el = <div dangerouslySetInnerHTML={{ __html: tHtml('key', { name }) }} />`,
      // Sanitized HTML, not a translation
      `<div dangerouslySetInnerHTML={{ __html: sanitizeCommentHtml(body) }} />`,
      // Rendered as text: React escapes it
      `<p title={t('key', { name })}>{t('key', { name })}</p>`,
      // Variable holding a static translation
      `const label = t('staticKey')
       const el = <div dangerouslySetInnerHTML={{ __html: label }} />`
    ],
    invalid: [
      {
        code: `<div dangerouslySetInnerHTML={{ __html: t('key', { name }) }} />`,
        errors: error(1)
      },
      {
        code: `<div dangerouslySetInnerHTML={{ __html: i18n.t('key', { name: org.name }) }} />`,
        errors: error(1)
      },
      {
        // Options object that cannot be inspected
        code: `<div dangerouslySetInnerHTML={{ __html: t('key', values) }} />`,
        errors: error(1)
      },
      {
        // Escaping per call instead of through the helper
        code: `<div dangerouslySetInnerHTML={{
          __html: t('key', { name, interpolation: { escapeValue: true } })
        }} />`,
        errors: error(2)
      },
      {
        code: `const text = t('key', { name })
               const el = <div dangerouslySetInnerHTML={{ __html: text }} />`,
        errors: error(2)
      },
      {
        code: `let text = ''
               if (show) text = t('key', { name })
               const el = <div dangerouslySetInnerHTML={{ __html: text }} />`,
        errors: error(3)
      },
      {
        code: `<div dangerouslySetInnerHTML={{
          __html: isDirector ? t('staticKey') : t('key', { name })
        }} />`,
        errors: error(2)
      },
      {
        code: `<div dangerouslySetInnerHTML={{ __html: \`\${t('key', { ...values })}<br />\` }} />`,
        errors: error(1)
      },
      {
        code: `createElement('div', {
          dangerouslySetInnerHTML: { __html: t('key', { name }) }
        })`,
        errors: error(2)
      }
    ]
  }
)
