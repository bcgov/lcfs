import 'react'
import { beforeAll, describe, expect, vi } from 'vite-plus/test'
import { createInstance } from 'i18next'
import { screen } from '@testing-library/react'
import { initiativeAgreementColDefs } from '../_schema'
import { test } from '@/tests/utils/fixtures'

vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useInitiativeAgreementStatuses: () => ({ data: [], isLoading: false })
}))

const i18n = createInstance()
const t = i18n.getFixedT('en')

beforeAll(async () => {
  await i18n.init({
    lng: 'en',
    resources: { en: { translation: {} } },
    keySeparator: false,
    nsSeparator: false
  })
})

const lastCommentColumn = () => {
  const column = initiativeAgreementColDefs(t).find(
    (col) => col.field === 'lastComment'
  )
  if (!column) throw new Error('Expected last comment column')
  return column
}

describe('last comment column', () => {
  test('renders the commenter initials and the comment as a tooltip', ({
    render,
    app
  }) => {
    const Renderer = lastCommentColumn().cellRenderer
    if (!Renderer || typeof Renderer === 'string') {
      throw new Error('Expected last comment renderer component')
    }
    render(
      <Renderer
        data={{
          lastComment: { fullName: 'Kenneth Chan', comment: 'plain words' }
        }}
      />,
      app
    )
    expect(screen.getByText('KC')).toBeInTheDocument()
  })

  test('renders nothing when the agreement has no visible comment', ({
    render,
    app
  }) => {
    const Renderer = lastCommentColumn().cellRenderer
    if (!Renderer || typeof Renderer === 'string') {
      throw new Error('Expected last comment renderer component')
    }
    const { container } = render(<Renderer data={{ lastComment: null }} />, app)
    expect(container.textContent).toBe('')
  })

  test('is not sortable or filterable', () => {
    const col = lastCommentColumn()
    expect(col.sortable).toBe(false)
    expect(col.filter).toBe(false)
  })
})
