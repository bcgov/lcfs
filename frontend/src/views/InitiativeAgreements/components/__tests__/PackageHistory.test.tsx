import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'
import axe from 'axe-core'

import { test } from '@/tests/utils/fixtures'
import { PackageHistory } from '../PackageHistory'

const mockGet = vi.fn()
vi.mock('@/services/useApiService', () => ({
  useApiService: () => ({ get: mockGet })
}))

// Newest first, as the API returns them.
const HISTORY = [
  {
    initiativeAgreementLifecycleHistoryId: 5,
    fromStatus: 'Underway',
    toStatus: 'Canceled',
    displayName: 'Dee Director',
    createDate: '2026-12-05T18:00:00Z',
    changeOrderNumber: null,
    reason: 'The project ended.\nFunding was withdrawn.'
  },
  {
    initiativeAgreementLifecycleHistoryId: 4,
    fromStatus: 'Change order draft',
    toStatus: 'Underway',
    displayName: 'Dee Director',
    createDate: '2026-12-04T18:00:00Z',
    changeOrderNumber: 1,
    reason: null
  },
  {
    initiativeAgreementLifecycleHistoryId: 1,
    fromStatus: null,
    toStatus: 'Draft',
    displayName: null,
    createDate: '2026-12-01T18:00:00Z',
    changeOrderNumber: null,
    reason: null
  }
]
const at = (date: string) => new Date(date).toLocaleString()

const violations = async () => {
  const results = await axe.run(document.body, {
    rules: {
      // jsdom does not paint; the page supplies the landmarks and the h1.
      'color-contrast': { enabled: false },
      region: { enabled: false },
      'page-has-heading-one': { enabled: false }
    }
  })
  return results.violations.map((violation) => violation.id)
}

describe('PackageHistory (#5759)', () => {
  beforeEach(() => {
    mockGet.mockReset()
    mockGet.mockResolvedValue({ data: HISTORY })
  })

  test('lists each change newest first, with who, when, change order and reason', async ({
    render,
    app
  }) => {
    render(<PackageHistory initiativeAgreementId={5} />, app)

    const entries = await screen.findAllByTestId('package-history-entry')
    await waitFor(() =>
      expect(entries[0]).toHaveTextContent('Underway to Canceled')
    )
    expect(entries).toHaveLength(3)
    expect(entries[0]).toHaveTextContent(
      `by Dee Director on ${at('2026-12-05T18:00:00Z')}`
    )
    expect(entries[0]).toHaveTextContent(
      'The project ended. Funding was withdrawn.'
    )
    expect(entries[0]).not.toHaveTextContent('Change order 1')
    expect(entries[1]).toHaveTextContent(
      'Change order draft to Underway (Change order 1) by Dee Director'
    )
    // The first entry has nothing before it, and nobody recorded.
    expect(entries[2]).toHaveTextContent(/^Draft by the system on /)
    expect(mockGet).toHaveBeenCalledWith(
      '/initiative-agreements/agreements/5/lifecycle-history'
    )
  })

  test('shows nothing when no change is recorded', async ({ render, app }) => {
    mockGet.mockResolvedValue({ data: [] })
    render(<PackageHistory initiativeAgreementId={5} />, app)

    await waitFor(() => expect(mockGet).toHaveBeenCalled())
    expect(screen.queryByTestId('package-history')).not.toBeInTheDocument()
  })

  test('says so when the history cannot be loaded', async ({ render, app }) => {
    mockGet.mockRejectedValue(new Error('down'))
    render(<PackageHistory initiativeAgreementId={5} />, app)

    expect(
      await screen.findByTestId('package-history-error')
    ).toHaveTextContent('The status history could not be loaded.')
  })

  test('opens and closes from the keyboard and is announced as a list', async ({
    render,
    app
  }) => {
    const user = userEvent.setup()
    render(<PackageHistory initiativeAgreementId={5} />, app)

    const heading = await screen.findByRole('heading', {
      name: 'Status history',
      level: 2
    })
    expect(heading).toBeInTheDocument()
    const toggle = screen.getByRole('button', { name: /^Canceled, since / })
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    expect(
      within(screen.getByRole('list')).getAllByRole('listitem')
    ).toHaveLength(3)

    await user.tab()
    expect(toggle).toHaveFocus()
    await user.keyboard('{Enter}')
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    await user.keyboard(' ')
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
  })

  test('has no accessibility violations, loaded or failed', async ({
    render,
    app
  }) => {
    const { unmount } = render(
      <PackageHistory initiativeAgreementId={5} />,
      app
    )
    await screen.findAllByTestId('package-history-entry')
    expect(await violations()).toEqual([])
    unmount()

    mockGet.mockRejectedValue(new Error('down'))
    render(<PackageHistory initiativeAgreementId={6} />, app)
    await screen.findByTestId('package-history-error')
    expect(await violations()).toEqual([])
  })
})
