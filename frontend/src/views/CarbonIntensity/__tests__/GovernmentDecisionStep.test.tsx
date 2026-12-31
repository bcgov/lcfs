import type { TestFixtures } from '@/tests/utils/fixtures'
import { test } from '@/tests/utils/fixtures'
import 'react'
import { afterEach, beforeEach, describe, expect, vi } from 'vite-plus/test'
import {
  act,
  cleanup,
  fireEvent,
  screen,
  waitFor,
  within
} from '@testing-library/react'

import { roles } from '@/constants/roles'
import type { ProviderValue } from '@/tests/utils/fixtures'

import { GovernmentDecisionStep } from '@/views/CarbonIntensity/components/GovernmentDecisionStep'
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const mockRecordDecision = vi.fn().mockResolvedValue(null)
const mockCompleteVerification1 = vi.fn().mockResolvedValue(null)
const mockCompleteVerification2 = vi.fn().mockResolvedValue(null)
const mockRecommendToDirector = vi.fn().mockResolvedValue(null)
const mockRequestPathwayChanges = vi.fn().mockResolvedValue(null)
const mockRequestDocumentation = vi.fn().mockResolvedValue(null)
const mockGenerateFuelCodes = vi.fn().mockResolvedValue(null)
const mockSaveRiskAssessmentDraft = vi.fn().mockResolvedValue(null)
let mockApprovalPreview: {
  data?: { contentHtml: string }
  isError: boolean
} = { data: undefined, isError: false }
const mockUseApprovalPreview = vi.fn(
  (..._args: unknown[]) => mockApprovalPreview
)

vi.mock('@/hooks/useCIApplication', () => ({
  useCIApprovalSummaryPreview: (...args: unknown[]) =>
    mockUseApprovalPreview(...args),
  useCompleteCIApplicationVerification1: vi.fn(() => ({
    mutateAsync: mockCompleteVerification1,
    isPending: false
  })),
  useCompleteCIApplicationVerification2: vi.fn(() => ({
    mutateAsync: mockCompleteVerification2,
    isPending: false
  })),
  useRecommendCIApplication: vi.fn(() => ({
    mutateAsync: mockRecommendToDirector,
    isPending: false
  })),
  useRequestCIApplicationPathwayChanges: vi.fn(() => ({
    mutateAsync: mockRequestPathwayChanges,
    isPending: false
  })),
  useRequestCIApplicationDocumentation: vi.fn(() => ({
    mutateAsync: mockRequestDocumentation,
    isPending: false
  })),
  useGenerateCIApplicationFuelCodes: vi.fn(() => ({
    mutateAsync: mockGenerateFuelCodes,
    isPending: false
  })),
  useRecordCIDecision: vi.fn(() => ({
    mutateAsync: mockRecordDecision,
    isPending: false
  })),
  useUpdateCIApplicationRiskAssessment: vi.fn(() => ({
    mutateAsync: mockSaveRiskAssessmentDraft,
    isPending: false
  }))
}))

const mockCommentsWidget = vi.fn()
vi.mock('@/components/Comments', () => ({
  default: (props: {
    entityType?: string
    entityId?: number | string
    commentMode?: string
  }) => {
    mockCommentsWidget(props)
    return (
      <div
        data-test="shared-comments-widget"
        data-entity-type={props.entityType}
        data-entity-id={String(props.entityId)}
        data-comment-mode={props.commentMode}
      />
    )
  }
}))

let mockUserRoles: { name: string }[] = [{ name: roles.ci_applicant }]
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    data: { roles: mockUserRoles },
    hasRoles: (...names: string[]) =>
      names.every((name) => mockUserRoles.some((r) => r.name === name)),
    hasAnyRole: (...names: string[]) =>
      names.some((name) => mockUserRoles.some((r) => r.name === name))
  })
}))

type TestCIApplication = {
  ciApplicationId: number
  status: { status: string }
  [key: string]: unknown
}
const baseCi: TestCIApplication = {
  ciApplicationId: 10,
  status: { status: 'Submitted' }
}
const returnedHistoryEntry = {
  event: 'verification_returned_to_first_verification',
  changedAt: '2026-08-20T18:45:00Z',
  changedBy: 'Morgan Verifier',
  returnReason: 'Verification 2 finding changed assumptions.'
}
const renderAnalystDecision = (
  render: TestFixtures['render'],
  providers: readonly ProviderValue[],
  ciApplication: TestCIApplication = baseCi
) => {
  mockUserRoles = [{ name: roles.analyst }]
  return render(
    <GovernmentDecisionStep ciApplication={ciApplication} isGovernment />,
    providers
  )
}

describe('GovernmentDecisionStep', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockUserRoles = [{ name: roles.ci_applicant }]
  })
  afterEach(() => {
    cleanup()
    vi.useRealTimers()
  })

  test('renders the shared Comments widget targeting this CI application', ({
    render,
    theme,
    router
  }: TestFixtures) => {
    render(<GovernmentDecisionStep ciApplication={baseCi} />, [theme, router])

    const widget = screen.getByTestId('shared-comments-widget')
    expect(widget).toBeInTheDocument()
    expect(widget).toHaveAttribute('data-entity-type', 'ciApplication')
    expect(widget).toHaveAttribute('data-entity-id', '10')
    expect(widget).toHaveAttribute('data-comment-mode', 'dual')
  })

  test('renders the empty-thread placeholder when there is no application id', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    render(<GovernmentDecisionStep ciApplication={{}} />, [
      query,
      theme,
      localization,
      router
    ])

    expect(
      screen.queryByTestId('shared-comments-widget')
    ).not.toBeInTheDocument()
    expect(
      screen.getByText('carbonIntensity:step5.noComments')
    ).toBeInTheDocument()
  })

  test('hides the decision panel for non-government users', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    render(<GovernmentDecisionStep ciApplication={baseCi} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(
      screen.queryByTestId('ci-step5-decision-panel')
    ).not.toBeInTheDocument()
  })

  test('shows the workflow panel for government users and completes verification 1', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep ciApplication={baseCi} isGovernment={true} />,
      [query, theme, localization, router]
    )
    expect(screen.getByTestId('ci-step5-decision-panel')).toBeInTheDocument()
    fireEvent.change(screen.getByTestId('ci-priority-score-input'), {
      target: { value: '120' }
    })
    fireEvent.click(screen.getByTestId('ci-verification-1-complete-btn'))
    await waitFor(() =>
      expect(mockCompleteVerification1).toHaveBeenCalledWith({
        preliminaryRiskAssessment: 'Low',
        priorityScore: 120
      })
    )
  })

  test('requires a valid priority score before completing verification 1', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep ciApplication={baseCi} isGovernment={true} />,
      [query, theme, localization, router]
    )

    fireEvent.click(screen.getByTestId('ci-verification-1-complete-btn'))

    expect(mockCompleteVerification1).not.toHaveBeenCalled()
    expect(
      screen.getAllByText('carbonIntensity:step5.priorityScoreInvalid').length
    ).toBeGreaterThan(0)
  })

  test('allows a blank priority score before a verification action is submitted', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep ciApplication={baseCi} isGovernment={true} />,
      [query, theme, localization, router]
    )

    fireEvent.blur(screen.getByTestId('ci-priority-score-input'))

    expect(
      screen.queryByText('carbonIntensity:step5.priorityScoreInvalid')
    ).not.toBeInTheDocument()
  })

  test('caps priority score at 999 and ignores decimal input', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep ciApplication={baseCi} isGovernment={true} />,
      [query, theme, localization, router]
    )
    const input = screen.getByTestId('ci-priority-score-input')

    fireEvent.change(input, { target: { value: '1000' } })
    expect(input).toHaveValue('999')

    fireEvent.change(input, { target: { value: '12.5' } })
    expect(input).toHaveValue('999')
  })

  test('rehydrates the editable Verification 2 values after refresh', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    renderAnalystDecision(render, [query, theme, localization, router], {
      ...baseCi,
      preliminaryRiskAssessment: 'Medium',
      priorityScore: 100,
      verification1Date: '2026-05-19T12:00:00Z',
      verification2RiskAssessment: 'High',
      verification2PriorityScore: 200
    })

    expect(screen.getByTestId('ci-priority-score-input')).toHaveValue('200')
    expect(screen.getByRole('radio', { name: 'High' })).toBeChecked()
  })

  test('auto-saves a changed assessment after the debounce', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    vi.useFakeTimers()
    renderAnalystDecision(render, [query, theme, localization, router])

    fireEvent.change(screen.getByTestId('ci-priority-score-input'), {
      target: { value: '200' }
    })
    await act(async () => vi.advanceTimersByTimeAsync(600))

    expect(mockSaveRiskAssessmentDraft).toHaveBeenCalledWith({
      preliminaryRiskAssessment: 'Low',
      priorityScore: 200
    })
  })

  test('flushes a changed assessment when navigating away before the debounce', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    const { unmount } = renderAnalystDecision(render, [
      query,
      theme,
      localization,
      router
    ])

    fireEvent.change(screen.getByTestId('ci-priority-score-input'), {
      target: { value: '200' }
    })
    unmount()

    expect(mockSaveRiskAssessmentDraft).toHaveBeenCalledWith({
      preliminaryRiskAssessment: 'Low',
      priorityScore: 200
    })
  })

  for (const [label, role] of [
    ['Analyst', roles.analyst],
    ['Manager', roles.compliance_manager],
    ['Director', roles.director]
  ]) {
    test(`shows Submitted action buttons to ${label} users`, ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: role }]
      render(
        <GovernmentDecisionStep ciApplication={baseCi} isGovernment={true} />,
        [query, theme, localization, router]
      )

      expect(
        screen.getByTestId('ci-verification-1-complete-btn')
      ).toBeInTheDocument()
      expect(
        screen.getByTestId('ci-request-documentation-btn')
      ).toBeInTheDocument()
      expect(
        screen.getByTestId('ci-request-pathway-changes-btn')
      ).toBeInTheDocument()
      expect(screen.getByTestId('ci-step5-withdraw-btn')).toBeInTheDocument()
      expect(screen.queryByTestId('ci-approve-btn')).not.toBeInTheDocument()
      expect(
        screen.queryByTestId('ci-return-to-analyst-btn')
      ).not.toBeInTheDocument()
    })
  }

  test('hides Recommend to director until generated fuel codes are complete', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'Low',
          verification1Date: '2026-05-19T12:00:00Z'
        }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.queryByTestId('ci-recommend-to-director-btn')
    ).not.toBeInTheDocument()
  })

  test('shows Recommend to director after required generated fuel code fields are complete', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'Low',
          verification1Date: '2026-05-19T12:00:00Z',
          generatedFuelCodes: [
            {
              id: 'generated-1',
              isValid: true
            }
          ]
        }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.getByTestId('ci-recommend-to-director-btn')
    ).toBeInTheDocument()
    expect(
      screen.getByText('carbonIntensity:step5.recommendToDirector')
    ).toBeInTheDocument()
  })

  for (const [label, role] of [
    ['Manager', roles.compliance_manager],
    ['Director', roles.director]
  ]) {
    test(`shows Recommend to director to ${label} users`, ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: role }]
      render(
        <GovernmentDecisionStep
          ciApplication={{
            ...baseCi,
            preliminaryRiskAssessment: 'Low',
            verification1Date: '2026-05-19T12:00:00Z',
            generatedFuelCodes: [
              {
                id: 'generated-1',
                isValid: true
              }
            ]
          }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(
        screen.getByTestId('ci-recommend-to-director-btn')
      ).toBeInTheDocument()
    })
  }

  test('shows Generate fuel codes after Verification 1 for low risk', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'Low',
          verification1Date: '2026-05-19T12:00:00Z'
        }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(screen.getByTestId('ci-generate-fuel-codes-btn')).toBeInTheDocument()
    expect(
      screen.getByText('carbonIntensity:step5.generateFuelCodes')
    ).toBeInTheDocument()
  })

  // #4741 — Medium risk keeps the Verification 2 workflow (and therefore the
  // Risk Assessment / Priority Score fields) after Verification 1 completes.
  test('keeps Verification 2 available after Verification 1 for moderate risk', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'Medium',
          verification1Date: '2026-05-19T12:00:00Z'
        }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.getByTestId('ci-verification-2-complete-btn')
    ).toBeInTheDocument()
    expect(
      screen.getByText('carbonIntensity:step5.verification2Complete')
    ).toBeInTheDocument()
  })

  test('keeps Risk Assessment and Priority Score visible for moderate risk after Verification 1', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'Medium',
          verification1Date: '2026-05-19T12:00:00Z'
        }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.getByText('carbonIntensity:step5.riskAssessment:')
    ).toBeInTheDocument()
    expect(screen.getByTestId('ci-priority-score-input')).toBeInTheDocument()
  })

  test('withholds Generate fuel codes for moderate risk until Verification 2 is complete', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    const { rerender } = render(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'Medium',
          verification1Date: '2026-05-19T12:00:00Z'
        }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.queryByTestId('ci-generate-fuel-codes-btn')
    ).not.toBeInTheDocument()

    rerender(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'Medium',
          verification1Date: '2026-05-19T12:00:00Z',
          verification2Date: '2026-05-20T12:00:00Z',
          verification2RiskAssessment: 'Medium'
        }}
        isGovernment={true}
      />
    )

    expect(screen.getByTestId('ci-generate-fuel-codes-btn')).toBeInTheDocument()
  })

  test('does not show Generate fuel codes before Verification 1 is complete', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'Medium'
        }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.queryByTestId('ci-generate-fuel-codes-btn')
    ).not.toBeInTheDocument()
  })

  test('shows Generate fuel codes when switched from high to moderate risk on Verification 2', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    const { rerender } = render(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'High',
          verification1Date: '2026-05-19T12:00:00Z'
        }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.queryByTestId('ci-generate-fuel-codes-btn')
    ).not.toBeInTheDocument()

    rerender(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'High',
          verification1Date: '2026-05-19T12:00:00Z',
          verification2Date: '2026-05-20T12:00:00Z',
          verification2RiskAssessment: 'Medium'
        }}
        isGovernment={true}
      />
    )

    expect(screen.getByTestId('ci-generate-fuel-codes-btn')).toBeInTheDocument()
  })

  test('waits for Verification 2 before showing Generate fuel codes for high risk', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    const { rerender } = render(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'High',
          verification1Date: '2026-05-19T12:00:00Z'
        }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.queryByTestId('ci-generate-fuel-codes-btn')
    ).not.toBeInTheDocument()

    rerender(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          preliminaryRiskAssessment: 'High',
          verification1Date: '2026-05-19T12:00:00Z',
          verification2Date: '2026-05-20T12:00:00Z',
          verification2RiskAssessment: 'High'
        }}
        isGovernment={true}
      />
    )

    expect(screen.getByTestId('ci-generate-fuel-codes-btn')).toBeInTheDocument()
  })

  test('shows director actions and Set as withdrawn on Recommended applications', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.director }]
    render(
      <GovernmentDecisionStep
        ciApplication={{ ...baseCi, status: { status: 'Recommended' } }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(screen.getByTestId('ci-approve-btn')).toBeInTheDocument()
    expect(screen.getByTestId('ci-return-to-analyst-btn')).toBeInTheDocument()
    expect(
      screen.queryByTestId('ci-request-documentation-btn')
    ).not.toBeInTheDocument()
    expect(
      screen.queryByTestId('ci-request-pathway-changes-btn')
    ).not.toBeInTheDocument()
    expect(screen.getByTestId('ci-step5-withdraw-btn')).toBeInTheDocument()
  })

  describe('approval summary preview', () => {
    afterEach(() => {
      mockApprovalPreview = { data: undefined, isError: false }
      mockUseApprovalPreview.mockClear()
    })

    test('only fetches once the Director opens it, then shows the sanitized summary', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      mockUserRoles = [{ name: roles.director }]
      mockApprovalPreview = {
        data: {
          contentHtml:
            '<section class="document-section"><h2>Approval</h2><p>Preview text</p><img src="x" onerror="alert(1)"></section>'
        },
        isError: false
      }
      render(
        <GovernmentDecisionStep
          ciApplication={{ ...baseCi, status: { status: 'Recommended' } }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(mockUseApprovalPreview).toHaveBeenLastCalledWith(
        baseCi.ciApplicationId,
        { enabled: false }
      )
      expect(
        screen.queryByTestId('ci-approval-summary-preview')
      ).not.toBeInTheDocument()

      fireEvent.click(screen.getByTestId('ci-approval-summary-preview-btn'))

      const content = await screen.findByTestId(
        'ci-approval-summary-preview-content'
      )
      expect(mockUseApprovalPreview).toHaveBeenLastCalledWith(
        baseCi.ciApplicationId,
        { enabled: true }
      )
      expect(within(content).getByText('Preview text')).toBeInTheDocument()
      expect(content.innerHTML).not.toContain('onerror')
      expect(
        screen.getByText('carbonIntensity:approvalSummary.previewTitle')
      ).toBeInTheDocument()
    })

    test('shows an error when the preview cannot be loaded', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      mockUserRoles = [{ name: roles.director }]
      mockApprovalPreview = { data: undefined, isError: true }
      render(
        <GovernmentDecisionStep
          ciApplication={{ ...baseCi, status: { status: 'Recommended' } }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      fireEvent.click(screen.getByTestId('ci-approval-summary-preview-btn'))

      expect(
        await screen.findByText('carbonIntensity:approvalSummary.previewError')
      ).toBeInTheDocument()
    })

    test('is not offered to analysts', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      mockUserRoles = [{ name: roles.analyst }]
      render(
        <GovernmentDecisionStep
          ciApplication={{ ...baseCi, status: { status: 'Recommended' } }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(
        screen.queryByTestId('ci-approval-summary-preview-btn')
      ).not.toBeInTheDocument()
    })
  })

  for (const [label, role] of [
    ['Analyst', roles.analyst],
    ['Manager', roles.compliance_manager]
  ]) {
    test(`hides director decision actions from ${label} users`, ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: role }]
      render(
        <GovernmentDecisionStep
          ciApplication={{ ...baseCi, status: { status: 'Recommended' } }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(screen.queryByTestId('ci-approve-btn')).not.toBeInTheDocument()
      expect(
        screen.queryByTestId('ci-return-to-analyst-btn')
      ).not.toBeInTheDocument()
    })
  }

  test('hides analyst verification and recommend controls after recommendation', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep
        ciApplication={{
          ...baseCi,
          status: { status: 'Recommended' },
          verification1Date: '2026-05-19T12:00:00Z',
          recommendationDate: '2026-05-20T12:00:00Z'
        }}
        isGovernment={true}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.queryByTestId('ci-verification-1-complete-btn')
    ).not.toBeInTheDocument()
    expect(
      screen.queryByTestId('ci-verification-2-complete-btn')
    ).not.toBeInTheDocument()
    expect(
      screen.queryByTestId('ci-recommend-to-director-btn')
    ).not.toBeInTheDocument()
  })

  test('records Withdrawn without an inline comment payload', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep ciApplication={baseCi} isGovernment={true} />,
      [query, theme, localization, router]
    )
    fireEvent.click(screen.getByTestId('ci-step5-withdraw-btn'))
    await waitFor(() =>
      expect(mockRecordDecision).toHaveBeenCalledWith({ status: 'Withdrawn' })
    )
  })

  test('shows only Reactivate application workflow action when Withdrawn', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep
        ciApplication={{ ...baseCi, status: { status: 'Withdrawn' } }}
        isGovernment={true}
        readOnly={true}
      />,
      [query, theme, localization, router]
    )

    expect(screen.getByTestId('ci-step5-reactivate-btn')).toBeInTheDocument()
    expect(
      screen.queryByTestId('ci-step5-withdraw-btn')
    ).not.toBeInTheDocument()
    expect(screen.queryByTestId('ci-approve-btn')).not.toBeInTheDocument()
    expect(
      screen.queryByTestId('ci-verification-1-complete-btn')
    ).not.toBeInTheDocument()

    fireEvent.click(screen.getByTestId('ci-step5-reactivate-btn'))
    await waitFor(() =>
      expect(mockRecordDecision).toHaveBeenCalledWith({ status: 'Submitted' })
    )
  })

  test('shows no Withdrawn or Reactivate action after approval', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.director }]
    render(
      <GovernmentDecisionStep
        ciApplication={{ ...baseCi, status: { status: 'Completed' } }}
        isGovernment={true}
        readOnly={true}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.queryByTestId('ci-step5-withdraw-btn')
    ).not.toBeInTheDocument()
    expect(
      screen.queryByTestId('ci-step5-reactivate-btn')
    ).not.toBeInTheDocument()
  })

  test('requests supplemental pathway changes without recording a Draft decision', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = [{ name: roles.analyst }]
    const onSupplierRequest = vi.fn()
    render(
      <GovernmentDecisionStep
        ciApplication={baseCi}
        isGovernment={true}
        onSupplierRequest={onSupplierRequest}
      />,
      [query, theme, localization, router]
    )
    fireEvent.click(screen.getByTestId('ci-request-pathway-changes-btn'))
    const modal = screen.getByTestId('modal')
    fireEvent.click(
      within(modal).getByText('carbonIntensity:step5.requestPathwayChanges')
    )

    await waitFor(() =>
      expect(mockRequestPathwayChanges).toHaveBeenCalledTimes(1)
    )
    expect(screen.getByTestId('ci-request-pathway-changes-btn')).toBeDisabled()
    expect(
      screen.getByTestId('ci-request-documentation-btn')
    ).not.toBeDisabled()
    expect(onSupplierRequest).toHaveBeenCalledWith('pathwayChanges')
    expect(mockRecordDecision).not.toHaveBeenCalled()
  })

  test('opens a confirmation on click without firing the pathway request or disabling the button (#4829)', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    const onSupplierRequest = vi.fn()
    render(
      <GovernmentDecisionStep
        ciApplication={baseCi}
        isGovernment={true}
        onSupplierRequest={onSupplierRequest}
      />,
      [query, theme, localization, router]
    )

    fireEvent.click(screen.getByTestId('ci-request-pathway-changes-btn'))

    expect(screen.getByTestId('modal')).toBeInTheDocument()
    expect(mockRequestPathwayChanges).not.toHaveBeenCalled()
    expect(onSupplierRequest).not.toHaveBeenCalled()
    expect(
      screen.getByTestId('ci-request-pathway-changes-btn')
    ).not.toBeDisabled()
  })

  test('leaves the pathway button enabled after cancelling the confirmation (#4829)', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    const onSupplierRequest = vi.fn()
    render(
      <GovernmentDecisionStep
        ciApplication={baseCi}
        isGovernment={true}
        onSupplierRequest={onSupplierRequest}
      />,
      [query, theme, localization, router]
    )

    fireEvent.click(screen.getByTestId('ci-request-pathway-changes-btn'))
    const modal = screen.getByTestId('modal')
    fireEvent.click(within(modal).getByText('common:cancelBtn'))

    expect(mockRequestPathwayChanges).not.toHaveBeenCalled()
    expect(onSupplierRequest).not.toHaveBeenCalled()
    expect(
      screen.getByTestId('ci-request-pathway-changes-btn')
    ).not.toBeDisabled()
  })

  test('keeps documentation and pathway request buttons active at the same time', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep ciApplication={baseCi} isGovernment={true} />,
      [query, theme, localization, router]
    )
    expect(
      screen.getByTestId('ci-request-documentation-btn')
    ).not.toBeDisabled()
    expect(
      screen.getByTestId('ci-request-pathway-changes-btn')
    ).not.toBeDisabled()
  })

  test('opens a confirmation on click without firing the request or disabling the button (#4651)', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep
        ciApplication={baseCi}
        isGovernment={true}
        onSupplierRequest={vi.fn()}
      />,
      [query, theme, localization, router]
    )

    fireEvent.click(screen.getByTestId('ci-request-documentation-btn'))

    expect(screen.getByTestId('modal')).toBeInTheDocument()
    expect(mockRequestDocumentation).not.toHaveBeenCalled()
    expect(
      screen.getByTestId('ci-request-documentation-btn')
    ).not.toBeDisabled()
  })

  test('leaves the button enabled after cancelling the confirmation (#4651)', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.analyst }]
    render(
      <GovernmentDecisionStep
        ciApplication={baseCi}
        isGovernment={true}
        onSupplierRequest={vi.fn()}
      />,
      [query, theme, localization, router]
    )

    fireEvent.click(screen.getByTestId('ci-request-documentation-btn'))
    const modal = screen.getByTestId('modal')
    fireEvent.click(within(modal).getByText('common:cancelBtn'))

    expect(mockRequestDocumentation).not.toHaveBeenCalled()
    expect(
      screen.getByTestId('ci-request-documentation-btn')
    ).not.toBeDisabled()
  })

  test('requests documentation and disables the button after confirming (#4644)', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = [{ name: roles.analyst }]
    const onSupplierRequest = vi.fn()
    const { rerender } = render(
      <GovernmentDecisionStep
        ciApplication={baseCi}
        isGovernment={true}
        onSupplierRequest={onSupplierRequest}
      />,
      [query, theme, localization, router]
    )

    fireEvent.click(screen.getByTestId('ci-request-documentation-btn'))
    const modal = screen.getByTestId('modal')
    fireEvent.click(
      within(modal).getByText('carbonIntensity:step5.requestDocumentation')
    )

    await waitFor(() =>
      expect(mockRequestDocumentation).toHaveBeenCalledTimes(1)
    )
    expect(onSupplierRequest).toHaveBeenCalledWith('documentation')
    expect(screen.getByTestId('ci-request-documentation-btn')).toBeDisabled()

    rerender(
      <GovernmentDecisionStep
        ciApplication={{ ...baseCi, documentUploadEnabled: true }}
        isGovernment={true}
        onSupplierRequest={onSupplierRequest}
      />
    )
    rerender(
      <GovernmentDecisionStep
        ciApplication={{ ...baseCi, documentUploadEnabled: false }}
        isGovernment={true}
        onSupplierRequest={onSupplierRequest}
      />
    )

    await waitFor(() =>
      expect(
        screen.getByTestId('ci-request-documentation-btn')
      ).not.toBeDisabled()
    )
  })

  test('persists the latest assessment before requesting documentation', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    let resolveSave: ((value: null) => void) | undefined
    mockSaveRiskAssessmentDraft.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolveSave = resolve
        })
    )
    renderAnalystDecision(render, [query, theme, localization, router])

    fireEvent.change(screen.getByTestId('ci-priority-score-input'), {
      target: { value: '200' }
    })
    fireEvent.click(screen.getByTestId('ci-request-documentation-btn'))
    fireEvent.click(
      within(screen.getByTestId('modal')).getByText(
        'carbonIntensity:step5.requestDocumentation'
      )
    )

    await waitFor(() =>
      expect(mockSaveRiskAssessmentDraft).toHaveBeenCalledWith({
        preliminaryRiskAssessment: 'Low',
        priorityScore: 200
      })
    )
    expect(mockRequestDocumentation).not.toHaveBeenCalled()

    await act(async () => resolveSave?.(null))

    await waitFor(() =>
      expect(mockRequestDocumentation).toHaveBeenCalledTimes(1)
    )
  })

  test('can render only the decision panel for the submitted application page layout', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.government }]
    render(
      <GovernmentDecisionStep
        ciApplication={baseCi}
        isGovernment={true}
        showComments={false}
        showTitle={false}
      />,
      [query, theme, localization, router]
    )

    expect(screen.getByTestId('ci-step5-decision-panel')).toBeInTheDocument()
    expect(screen.queryByTestId('ci-step5-comments')).not.toBeInTheDocument()
    expect(
      screen.queryByText('carbonIntensity:step5.title')
    ).not.toBeInTheDocument()
  })

  test('can render only the comments section for the submitted application accordion', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockUserRoles = [{ name: roles.government }]
    render(
      <GovernmentDecisionStep
        ciApplication={baseCi}
        isGovernment={true}
        showDecisionPanel={false}
        showCommentsTitle={false}
      />,
      [query, theme, localization, router]
    )

    expect(
      screen.queryByTestId('ci-step5-decision-panel')
    ).not.toBeInTheDocument()
    expect(screen.getByTestId('ci-step5-comments')).toBeInTheDocument()
    expect(
      screen.queryByText('carbonIntensity:step5.commentsToOrganizationHeader')
    ).not.toBeInTheDocument()
  })

  // #4797 — the risk assessment and priority score used to vanish from the
  // application once the last verification panel closed.
  describe('post-verification read-only summary', () => {
    const verifiedCi = {
      ...baseCi,
      preliminaryRiskAssessment: 'Medium',
      priorityScore: 42,
      verification1Date: '2026-05-19T12:00:00Z',
      verification2Date: '2026-05-20T12:00:00Z',
      verification2RiskAssessment: 'High',
      verification2PriorityScore: 77
    }

    test('shows the Verification 2 risk assessment and priority score as text', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.analyst }]
      render(
        <GovernmentDecisionStep
          ciApplication={verifiedCi}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      const summary = screen.getByTestId('ci-verification-summary')
      expect(within(summary).getByText('Verification 2')).toBeInTheDocument()
      expect(
        screen.getByTestId('ci-verification-summary-risk')
      ).toHaveTextContent('High')
      expect(
        screen.getByTestId('ci-verification-summary-priority-score')
      ).toHaveTextContent('77')
      expect(
        screen.queryByTestId('ci-priority-score-input')
      ).not.toBeInTheDocument()
    })

    test('keeps the values visible once fuel codes are generated', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.analyst }]
      render(
        <GovernmentDecisionStep
          ciApplication={{
            ...verifiedCi,
            generatedFuelCodes: [{ isValid: true }]
          }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(
        screen.getByTestId('ci-verification-summary-priority-score')
      ).toHaveTextContent('77')
    })

    test('keeps the values visible after recommendation and approval', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.director }]
      const { rerender } = render(
        <GovernmentDecisionStep
          ciApplication={{
            ...verifiedCi,
            status: { status: 'Recommended' },
            recommendationDate: '2026-05-21T12:00:00Z'
          }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(
        screen.getByTestId('ci-verification-summary-risk')
      ).toHaveTextContent('High')

      rerender(
        <GovernmentDecisionStep
          ciApplication={{
            ...verifiedCi,
            status: { status: 'Completed' },
            recommendationDate: '2026-05-21T12:00:00Z',
            approvalDate: '2026-05-22T12:00:00Z'
          }}
          isGovernment={true}
          readOnly={true}
        />
      )

      expect(
        screen.getByTestId('ci-verification-summary-risk')
      ).toHaveTextContent('High')
    })

    test('falls back to the Verification 1 values for low risk applications', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.analyst }]
      render(
        <GovernmentDecisionStep
          ciApplication={{
            ...baseCi,
            preliminaryRiskAssessment: 'Low',
            priorityScore: 12,
            verification1Date: '2026-05-19T12:00:00Z'
          }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      const summary = screen.getByTestId('ci-verification-summary')
      expect(within(summary).getByText('Verification 1')).toBeInTheDocument()
      expect(
        screen.getByTestId('ci-verification-summary-risk')
      ).toHaveTextContent('Low')
      expect(
        screen.getByTestId('ci-verification-summary-priority-score')
      ).toHaveTextContent('12')
    })

    test('labels a Medium risk assessment as Moderate', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.analyst }]
      render(
        <GovernmentDecisionStep
          ciApplication={{
            ...verifiedCi,
            verification2RiskAssessment: 'Medium'
          }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(
        screen.getByTestId('ci-verification-summary-risk')
      ).toHaveTextContent('Moderate')
    })

    test('is visible to read-only IDIR users', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.government }]
      render(
        <GovernmentDecisionStep
          ciApplication={verifiedCi}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(
        screen.getByTestId('ci-verification-summary-priority-score')
      ).toHaveTextContent('77')
    })

    test('is hidden from BCeID users', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.ci_applicant }]
      render(
        <GovernmentDecisionStep
          ciApplication={verifiedCi}
          isGovernment={false}
        />,
        [query, theme, localization, router]
      )

      expect(
        screen.queryByTestId('ci-verification-summary')
      ).not.toBeInTheDocument()
    })

    test('is hidden while a verification panel is still editable', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.analyst }]
      render(
        <GovernmentDecisionStep
          ciApplication={{
            ...baseCi,
            preliminaryRiskAssessment: 'Medium',
            priorityScore: 42,
            verification1Date: '2026-05-19T12:00:00Z'
          }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(
        screen.queryByTestId('ci-verification-summary')
      ).not.toBeInTheDocument()
      expect(screen.getByTestId('ci-priority-score-input')).toBeInTheDocument()
    })

    test('is hidden before any verification is complete', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.analyst }]
      render(
        <GovernmentDecisionStep ciApplication={baseCi} isGovernment={true} />,
        [query, theme, localization, router]
      )

      expect(
        screen.queryByTestId('ci-verification-summary')
      ).not.toBeInTheDocument()
    })

    test('renders the values as a description list for assistive technology', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.analyst }]
      render(
        <GovernmentDecisionStep
          ciApplication={verifiedCi}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      const value = screen.getByTestId('ci-verification-summary-priority-score')
      expect(value.tagName).toBe('DD')
      expect(value.closest('dl')).not.toBeNull()
    })
  })

  describe('return to first verification history', () => {
    test('shows the return reason below workflow buttons while first verification is pending', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.analyst }]
      render(
        <GovernmentDecisionStep
          ciApplication={{
            ...baseCi,
            verification2Date: '2026-08-19T18:45:00Z',
            returnHistory: [returnedHistoryEntry]
          }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(screen.getByTestId('ci-summary-return-history')).toBeVisible()
      expect(
        screen.getByTestId('ci-summary-return-history-row')
      ).toHaveAttribute('data-pending-return', 'true')
      expect(
        screen.getByText(/Verification 2 finding changed assumptions/)
      ).toBeVisible()
      expect(screen.getByText('Morgan Verifier')).toBeVisible()
      expect(
        screen
          .getByTestId('ci-return-to-first-verification-btn')
          .compareDocumentPosition(
            screen.getByTestId('ci-summary-return-history')
          ) & Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy()
    })

    test('stops highlighting the return reason after first verification runs again', ({
      render,
      query,
      theme,
      localization,
      router
    }: TestFixtures) => {
      mockUserRoles = [{ name: roles.analyst }]
      render(
        <GovernmentDecisionStep
          ciApplication={{
            ...baseCi,
            verification1Date: '2026-08-21T18:45:00Z',
            returnHistory: [returnedHistoryEntry]
          }}
          isGovernment={true}
        />,
        [query, theme, localization, router]
      )

      expect(
        screen.getByTestId('ci-summary-return-history-row')
      ).toHaveAttribute('data-pending-return', 'false')
    })
  })
})
