import 'react'
import { fireEvent, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { describe, expect, vi, beforeEach } from 'vite-plus/test'

import { DesignatedActionHistoryPanel } from '../DesignatedActionHistoryPanel'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    // Render the key plus its interpolations so assertions can see values.
    t: (key: string, vars?: Record<string, unknown>) =>
      vars ? `${key} ${JSON.stringify(vars)}` : key
  })
}))

vi.mock('@/utils/formatters', () => ({
  timezoneFormatter: ({ value }: { value?: unknown }) =>
    value ? '2026-08-26 10:14' : ''
}))

const mockHistory = vi.fn()
vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useDesignatedActionHistory: () => mockHistory()
}))

const entry = (overrides = {}) => ({
  designatedActionHistoryId: 1,
  event: 'STATUS_CHANGE',
  displayName: 'Alex Zorkin',
  createDate: '2026-08-26T10:14:00Z',
  status: { designatedActionStatusId: 7, status: 'Approved' },
  snapshot: null,
  ...overrides
})

describe('DesignatedActionHistoryPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockHistory.mockReturnValue({ data: [entry()], isLoading: false })
  })

  test('shows who did what and when', ({ render, app }) => {
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    const row = screen.getByTestId('history-entry-1')
    expect(row).toHaveTextContent('Alex Zorkin')
    expect(row).toHaveTextContent('3:14 AM PT')
    expect(row).toHaveTextContent('history.events.statusChange')
    expect(row).toHaveTextContent('Approved')
  })

  test('shows the requested EOC alongside its activity title', ({
    render,
    app
  }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 3,
          event: 'INFORMATION_REQUESTED',
          status: null,
          snapshot: {
            requested_eocs: [
              { requirement_number: 4 },
              { requirement_number: null }
            ],
            comment: 'Send the signed permit.'
          }
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    expect(screen.getByTestId('history-entry-title-3')).toHaveTextContent(
      'history.events.informationRequested · initiativeAgreement:history.eocNumber'
    )
    expect(screen.getByTestId('history-comment')).toHaveTextContent(
      'Send the signed permit.'
    )
    expect(screen.getByTestId('history-entry-3')).not.toHaveTextContent(
      'EOC null'
    )
    expect(screen.getByTestId('history-entry-3')).toHaveTextContent(
      '"number":4'
    )
  })

  test('uses Pacific time for winter timestamps', ({ render, app }) => {
    const timestamp = '2026-12-01T12:00:00Z'
    const expectedTime = new Intl.DateTimeFormat('en-US', {
      hour: 'numeric',
      minute: '2-digit',
      timeZone: 'America/Vancouver',
      timeZoneName: 'shortGeneric'
    }).format(new Date(timestamp))
    const dateTimeFormat = vi.spyOn(Intl, 'DateTimeFormat')
    mockHistory.mockReturnValue({
      data: [entry({ createDate: timestamp })],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)
    expect(screen.getByTestId('history-entry-1')).toHaveTextContent(
      expectedTime
    )
    expect(dateTimeFormat).toHaveBeenCalledWith(
      'en-US',
      expect.objectContaining({
        timeZone: 'America/Vancouver',
        timeZoneName: 'shortGeneric'
      })
    )
    dateTimeFormat.mockRestore()
  })

  test('uses a text label inside the accordion heading without a nested heading', ({
    render,
    app
  }) => {
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)
    const toggle = screen.getByTestId('history-toggle')
    expect(toggle).toHaveAccessibleName(
      'initiativeAgreement:history.sectionTitle'
    )
    expect(toggle.querySelector('h1, h2, h3, h4, h5, h6')).toBeNull()
  })

  test('keeps the history list in a fixed-height scrollable area', ({
    render,
    app
  }) => {
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    expect(screen.getByTestId('history-scroll-container')).toHaveStyle({
      height: '400px',
      overflowY: 'auto'
    })
  })

  test('names the analyst on an assignment rather than showing an id', ({
    render,
    app
  }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 2,
          event: 'ANALYST_REASSIGNED',
          actorUsername: 'idir\\actor',
          status: null,
          snapshot: {
            from_analyst_id: 5,
            to_analyst_id: 7,
            from_analyst: 'Harriet Fong',
            to_analyst: 'Jo Willems',
            from_analyst_username: 'harriet',
            to_analyst_username: 'jo'
          }
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    const row = screen.getByTestId('history-entry-2')
    expect(row).toHaveTextContent('Harriet Fong')
    expect(row).toHaveTextContent('Jo Willems')
    expect(row).toHaveTextContent('idir\\actor')
    expect(row).toHaveTextContent('Harriet Fong (harriet)')
    expect(row).toHaveTextContent('Jo Willems (jo)')
    expect(row).not.toHaveTextContent('from_analyst_id')
  })

  test('shows the reason given with a request for information', ({
    render,
    app
  }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 3,
          event: 'INFORMATION_REQUESTED',
          status: null,
          snapshot: { comment: 'Send the signed permit for stage two.' }
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    expect(screen.getByTestId('history-comment')).toHaveTextContent(
      'Send the signed permit for stage two.'
    )
  })

  test('shows the recommended amount', ({ render, app }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 4,
          event: 'CREDITS_RECOMMENDED',
          status: null,
          snapshot: { recommended_credits: 1200 }
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    expect(screen.getByTestId('history-entry-4')).toHaveTextContent('1,200')
  })

  test('renders rich-text Evaluation changes as visible text', ({
    render,
    app
  }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 41,
          event: 'DETAILS_EDITED',
          status: null,
          snapshot: {
            changed: {
              evaluation: {
                from: '<p><strong>Permit missing</strong></p>',
                to: '<p>Permit <em>verified</em>.</p>'
              }
            }
          }
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    expect(screen.getByTestId('history-entry-summary-41')).toHaveTextContent(
      'Permit missing'
    )
    expect(screen.getByTestId('history-entry-summary-41')).toHaveTextContent(
      'Permit verified.'
    )
    expect(
      screen.getByTestId('history-entry-summary-41')
    ).not.toHaveTextContent('<p>')
  })

  test('shows a recommendation of nought rather than treating it as absent', ({
    render,
    app
  }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 5,
          event: 'CREDITS_RECOMMENDED',
          status: null,
          snapshot: { recommended_credits: 0 }
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    expect(screen.getByTestId('history-entry-5')).toHaveTextContent(
      'history.recommendedCredits'
    )
  })

  test('keeps the captured evidence behind a toggle', ({ render, app }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 6,
          event: 'INFORMATION_REQUESTED',
          status: null,
          snapshot: {
            comment: 'One outstanding.',
            evidence_requirements: [
              {
                evidence_requirement_id: 1,
                description: 'List of major permits',
                review_outcome: 'Satisfactory',
                analyst_review: 'Permits verified.'
              },
              {
                evidence_requirement_id: 2,
                description: 'Risk register',
                review_outcome: 'Information requested',
                analyst_review: null
              }
            ]
          }
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    // Summary counts are visible without expanding.
    const summary = screen.getByTestId('history-entry-summary-6')
    expect(summary).toHaveTextContent('"satisfactory":1')
    expect(summary).toHaveTextContent('"outstanding":1')
    const toggle = screen.getByTestId('history-entry-toggle-6')
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    expect(screen.queryByTestId('history-evidence-detail')).not.toBeVisible()

    fireEvent.click(toggle)

    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    const detail = screen.getByTestId('history-evidence-detail')
    expect(detail).toHaveTextContent('List of major permits')
    expect(detail).toHaveTextContent('Permits verified.')
    expect(detail).toHaveTextContent('Risk register')
  })

  test('renders an entry whose event it does not recognise', ({
    render,
    app
  }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 7,
          event: 'SOMETHING_NEW',
          status: null
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    expect(screen.getByTestId('history-entry-7')).toHaveTextContent(
      'history.events.unknown'
    )
  })

  test('groups transactions by Pacific date and preserves newest-first order', ({
    render,
    app
  }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 20,
          createDate: '2026-08-27T07:30:00Z'
        }),
        entry({
          designatedActionHistoryId: 19,
          createDate: '2026-08-27T06:30:00Z'
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    expect(
      screen.getByTestId('history-group-count-2026-08-27')
    ).toHaveTextContent('1')
    expect(
      screen.getByTestId('history-group-count-2026-08-26')
    ).toHaveTextContent('1')
    const groups = screen
      .getAllByTestId(/^history-group-\d{4}-\d{2}-\d{2}$/)
      .map((node) => node.getAttribute('data-test'))
    expect(groups).toEqual([
      'history-group-2026-08-27',
      'history-group-2026-08-26'
    ])
    expect(screen.getByTestId('history-transaction-count')).toHaveTextContent(
      'initiativeAgreement:history.transactionCount {"count":2}'
    )
  })

  test('expand all and collapse all control each date group', ({
    render,
    app
  }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({ designatedActionHistoryId: 10 }),
        entry({
          designatedActionHistoryId: 9,
          createDate: '2026-08-25T10:14:00Z'
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)
    const dateToggle = screen.getByTestId('history-group-toggle-2026-08-26')
    fireEvent.click(dateToggle)
    expect(dateToggle).toHaveAttribute('aria-expanded', 'false')

    fireEvent.click(screen.getByTestId('history-expand-all'))
    expect(dateToggle).toHaveAttribute('aria-expanded', 'true')
    fireEvent.click(screen.getByTestId('history-collapse-all'))
    expect(dateToggle).toHaveAttribute('aria-expanded', 'false')
    expect(
      screen.getByTestId('history-group-toggle-2026-08-25')
    ).toHaveAttribute('aria-expanded', 'false')
  })

  test('supports keyboard expansion of the Activity accordion and date groups', async ({
    render,
    app
  }) => {
    const user = userEvent.setup()
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)
    const panel = screen.getByTestId('history-toggle')
    const content = document.getElementById(
      panel.getAttribute('aria-controls') ?? ''
    )
    expect(content).toContainElement(
      screen.getByTestId('history-group-2026-08-26')
    )
    panel.focus()
    await user.keyboard('{Enter}')
    expect(panel).toHaveAttribute('aria-expanded', 'false')
    await user.keyboard(' ')
    expect(panel).toHaveAttribute('aria-expanded', 'true')
    const group = screen.getByTestId('history-group-toggle-2026-08-26')
    group.focus()
    await user.keyboard('{Enter}')
    expect(group).toHaveAttribute('aria-expanded', 'false')
  })

  test('activity switch hides and restores the timeline', ({ render, app }) => {
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)
    const activitySwitch = screen.getByRole('checkbox', {
      name: 'initiativeAgreement:history.activity'
    })
    expect(activitySwitch).toBeChecked()
    fireEvent.click(activitySwitch)
    expect(screen.getByTestId('history-activity-state')).toHaveTextContent(
      'initiativeAgreement:history.off'
    )
    expect(screen.queryByTestId('history-entry-1')).toBeNull()
    expect(screen.queryByTestId('history-scroll-container')).toBeNull()
    expect(
      screen.getByText('initiativeAgreement:history.activityHidden')
    ).toBeInTheDocument()
    expect(
      screen.getByText('initiativeAgreement:history.noTransactionsShown')
    ).toBeInTheDocument()
    expect(screen.getByTestId('history-transaction-count')).toHaveTextContent(
      '"count":0'
    )
    expect(screen.getByTestId('history-expand-all')).toBeInTheDocument()
    expect(screen.getByTestId('history-collapse-all')).toBeInTheDocument()

    fireEvent.click(activitySwitch)
    expect(screen.getByTestId('history-entry-1')).toBeInTheDocument()
    expect(
      screen.queryByText('initiativeAgreement:history.activityHidden')
    ).toBeNull()
    expect(screen.getByTestId('history-transaction-count')).toHaveTextContent(
      '"count":1'
    )
  })

  test('lists each requirement by number and title, falling back to the description', ({
    render,
    app
  }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 30,
          event: 'EVIDENCE_REVIEWED',
          status: null,
          snapshot: {
            evidence_requirements: [
              {
                evidence_requirement_id: 1,
                requirement_number: 1,
                title: 'Permits',
                description: 'List of major permits',
                review_outcome: 'Satisfactory',
                analyst_review: 'All in hand.'
              },
              {
                evidence_requirement_id: 2,
                requirement_number: 2,
                title: null,
                description: 'Risk register',
                review_outcome: null,
                analyst_review: null
              }
            ]
          }
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)
    fireEvent.click(screen.getByTestId('history-entry-toggle-30'))

    const detail = screen.getByTestId('history-evidence-detail')
    expect(detail).toHaveTextContent('1. Permits')
    expect(detail).toHaveTextContent('All in hand.')
    // No title yet: the description stands in, as on the live card.
    expect(detail).toHaveTextContent('2. Risk register')
    expect(detail).toHaveTextContent('history.notReviewed')
  })

  test('names the evidence item an edit belongs to', ({ render, app }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 40,
          event: 'DETAILS_EDITED',
          status: null,
          snapshot: {
            changed: {
              title: { from: 'Permits', to: 'Permits and approvals' }
            },
            evidence_requirement_id: 1,
            requirement_number: 1,
            requirement_title: 'Permits and approvals'
          }
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    // The collapsed line says which item; the detail says what changed.
    expect(screen.getByTestId('history-entry-summary-40')).toHaveTextContent(
      'history.requirementChanged'
    )
    fireEvent.click(screen.getByTestId('history-entry-toggle-40'))
    expect(screen.getByTestId('history-entry-40')).toHaveTextContent(
      'Permits and approvals'
    )
  })

  test('shows an empty state before anything has happened', ({
    render,
    app
  }) => {
    mockHistory.mockReturnValue({ data: [], isLoading: false })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    expect(
      screen.getByText('initiativeAgreement:history.empty')
    ).toBeInTheDocument()
    expect(screen.queryByTestId('history-entry-1')).not.toBeInTheDocument()
  })

  test('collapses the panel', ({ render, app }) => {
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    const toggle = screen.getByTestId('history-toggle')
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    fireEvent.click(toggle)
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
  })
})

describe('DesignatedActionHistoryPanel change orders (#5555)', () => {
  test('describes what an accepted change order did', ({ render, app }) => {
    mockHistory.mockReturnValue({
      data: [
        entry({
          designatedActionHistoryId: 51,
          event: 'CHANGE_ORDER',
          status: null,
          snapshot: {
            change_order_number: 2,
            accepted_date: '2025-12-01',
            action: 'UPDATE',
            changed: { credit_allocation: { from: 1000, to: 1500 } },
            requirements: [
              {
                evidence_requirement_id: 4,
                requirement_number: 1,
                title: 'Permit',
                action: 'DELETE'
              }
            ]
          }
        })
      ],
      isLoading: false
    })
    render(<DesignatedActionHistoryPanel designatedActionId="1" />, app)

    expect(screen.getByTestId('history-entry-summary-51')).toHaveTextContent(
      'history.changeOrderAccepted {"number":2,"date":"2025-12-01"}'
    )
    fireEvent.click(screen.getByTestId('history-entry-toggle-51'))
    const detail = screen.getByTestId('history-entry-51')
    expect(detail).toHaveTextContent('"from":1000,"to":1500')
    expect(detail).toHaveTextContent('history.changeOrderRequirement')
    expect(detail).toHaveTextContent('"title":"Permit"')
  })
})
