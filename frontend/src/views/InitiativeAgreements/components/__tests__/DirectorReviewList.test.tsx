import { screen, within } from '@testing-library/react'
import axe from 'axe-core'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'

import { test } from '@/tests/utils/fixtures'
import { DirectorReviewList } from '../DirectorReviewList'

const mockActions = vi.fn()
vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useDesignatedActions: (...args: unknown[]) => mockActions(...args)
}))

const rows = [
  {
    designatedActionId: 9,
    actionNumber: 1,
    name: 'Commission station',
    creditAllocation: 1850,
    recommendedCredits: 1400,
    submissionRecommended: true,
    assignedAnalyst: { fullName: 'Ana Lyst' }
  },
  {
    designatedActionId: 12,
    actionNumber: 2,
    name: 'Install pumps',
    creditAllocation: 500,
    recommendedCredits: 300,
    submissionRecommended: false,
    assignedAnalyst: null
  }
]

beforeEach(() => vi.clearAllMocks())

describe('DirectorReviewList (#5017)', () => {
  test('lists what awaits the Director, linked to each action', async ({
    render,
    app
  }) => {
    mockActions.mockReturnValue({ data: { designatedActions: rows } })
    const { container } = render(
      <DirectorReviewList initiativeAgreementId="5" />,
      app
    )
    expect(mockActions).toHaveBeenCalledWith(
      '5',
      expect.objectContaining({
        filters: [
          {
            field: 'currentStatus',
            filterType: 'text',
            type: 'equals',
            filter: 'Recommended by manager'
          }
        ]
      })
    )
    const [, first, second] = screen.getAllByRole('row')
    expect(
      within(first).getByRole('link', { name: '1. Commission station' })
    ).toHaveAttribute('href', '/initiative-agreements/5/designated-actions/9')
    expect(first).toHaveTextContent('1,400')
    expect(first).toHaveTextContent('1,850')
    expect(first).toHaveTextContent('Ana Lyst')
    // An amount beside a "not recommended" would read as a recommendation.
    expect(second).toHaveTextContent('Not recommended')
    expect(second).not.toHaveTextContent('300')

    // As in accessibility.test.tsx: jsdom does not paint, and the component
    // is not a whole page.
    const { violations } = await axe.run(container, {
      rules: {
        'color-contrast': { enabled: false },
        region: { enabled: false },
        'page-has-heading-one': { enabled: false },
        'heading-order': { enabled: false }
      }
    })
    expect(violations.map((violation) => violation.id)).toEqual([])
  })

  test('shows nothing when nothing is waiting, and says when loading fails', ({
    render,
    app
  }) => {
    mockActions.mockReturnValue({ data: { designatedActions: [] } })
    render(<DirectorReviewList initiativeAgreementId="5" />, app)
    expect(screen.queryByTestId('director-review-list')).toBeNull()
    mockActions.mockReturnValue({ isError: true })
    render(<DirectorReviewList initiativeAgreementId="5" />, app)
    expect(screen.getByTestId('director-review-error')).toBeInTheDocument()
  })
})
