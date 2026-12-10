import i18next from 'i18next'
import { beforeAll, describe, expect, it } from 'vite-plus/test'
import { createHtmlTranslator } from '../translateHtml'

const IMAGE_MARKUP = '<img src=x onerror=alert(1)>'

// Same interpolation setting as src/i18n.ts: escaping is off globally.
const i18n = i18next.createInstance()

beforeAll(async () => {
  await i18n.init({
    lng: 'en',
    defaultNS: 'common',
    interpolation: { escapeValue: false },
    resources: {
      en: {
        common: {
          updatedBy: 'Updated by <strong>{{name}}</strong>.',
          plain: 'Hello {{name}}',
          staticMarkup: 'Read the <i>Low Carbon Fuels Act</i>.'
        }
      }
    }
  })
})

const renderHtml = (html: string) => {
  const container = document.createElement('div')
  container.innerHTML = html
  return container
}

describe('createHtmlTranslator', () => {
  it('escapes markup in interpolated values', () => {
    const tHtml = createHtmlTranslator(i18n.t)

    const html = tHtml('updatedBy', { name: IMAGE_MARKUP })

    expect(html).toBe(
      'Updated by <strong>&lt;img src=x onerror=alert(1)&gt;</strong>.'
    )
    const container = renderHtml(html)
    expect(container.querySelector('img')).toBeNull()
    expect(container.querySelector('strong')?.textContent).toBe(IMAGE_MARKUP)
  })

  it('escapes ampersands so they render unchanged', () => {
    const tHtml = createHtmlTranslator(i18n.t)

    const html = tHtml('updatedBy', { name: 'A & B' })

    expect(html).toBe('Updated by <strong>A &amp; B</strong>.')
    expect(renderHtml(html).textContent).toBe('Updated by A & B.')
  })

  it('keeps markup written in the translation string', () => {
    const tHtml = createHtmlTranslator(i18n.t)

    const container = renderHtml(tHtml('staticMarkup'))

    expect(container.querySelector('i')?.textContent).toBe(
      'Low Carbon Fuels Act'
    )
  })

  it('escapes values passed through the replace option', () => {
    const tHtml = createHtmlTranslator(i18n.t)

    expect(tHtml('plain', { replace: { name: IMAGE_MARKUP } })).toBe(
      'Hello &lt;img src=x onerror=alert(1)&gt;'
    )
  })

  it('cannot be switched off by a caller', () => {
    const tHtml = createHtmlTranslator(i18n.t)

    expect(
      tHtml('plain', {
        name: IMAGE_MARKUP,
        interpolation: { escapeValue: false }
      })
    ).toBe('Hello &lt;img src=x onerror=alert(1)&gt;')
  })

  it('leaves plain t() unescaped for text rendering', () => {
    // React escapes text nodes, so the global setting stays off and plain
    // t() output must not be pre-escaped.
    expect(i18n.t('plain', { name: 'A & B' })).toBe('Hello A & B')
  })
})
