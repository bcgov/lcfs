/**
 * Accessibility checks for the DA/EOC submission review screens (#5756):
 * the proponent's EOC page (ProponentEOC, which renders EOCSubmissionPage),
 * its submission history (EOCSubmissionHistory) with the IDIR review steps,
 * and the IDIR review actions with their required-reason dialog.
 *
 * As in accessibility.test.tsx, colour contrast is off because jsdom does
 * not paint, and these are a floor, not a substitute for a keyboard and
 * screen reader pass.
 */
import { fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'
import axe from 'axe-core'

import { ProponentEOC } from '../components/ProponentEOC'
import { EOCSubmissionHistory } from '../components/EOCSubmissionHistory'
import { SubmissionReviewActions } from '../components/SubmissionReviewActions'
import type { EOCSubmission } from '../components/eocTypes'
import { test } from '@/tests/utils/fixtures'

const api = { get: vi.fn(), put: vi.fn(), post: vi.fn() }
vi.mock('@/services/useApiService', () => ({ useApiService: () => api }))
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({ hasRoles: () => true })
}))
vi.mock('react-router-dom', async (original) => ({
  ...(await original<typeof import('react-router-dom')>()),
  useParams: () => ({ initiativeAgreementId: '2' }),
  useBlocker: () => ({ state: 'unblocked' })
}))
vi.mock('../components/DocumentTree', () => ({
  default: () => <div data-test="document-tree" />,
  DocumentTree: () => <div data-test="document-tree" />
}))
vi.mock('@/components/Comments', () => ({ default: () => null }))
vi.mock('@/components/Documents/DocumentUploadDialog', () => ({
  default: () => null
}))

const RULES = {
  'color-contrast': { enabled: false },
  region: { enabled: false },
  'page-has-heading-one': { enabled: false }
}

const violations = async (container: Element) => {
  const results = await axe.run(container, { rules: RULES })
  return results.violations.flatMap((violation) =>
    violation.nodes.map(
      (node) => `${violation.id} [${node.html?.slice(0, 70)}]`
    )
  )
}

const response = {
  summaryOfWorkCompleted: '<p>Work completed</p>',
  howEvidenceMeetsAgreementRequirements: '<p>How it meets</p>',
  exceptionsLimitationsAndContext: '<p>None</p>'
}

const submission: EOCSubmission = {
  id: 7,
  status: 'Recommended by analyst',
  submittedAt: '2026-12-01T18:00:00Z',
  requirements: [
    { id: '11', requirementNumber: 1, title: 'Commissioning', description: '' }
  ],
  evidenceResponses: { '11': response },
  documents: [],
  reviewEvents: [
    {
      id: 1,
      action: 'recommend',
      fromStatus: 'Submitted',
      toStatus: 'Recommended by analyst',
      recommendation: true,
      recommendedCredits: 400,
      actor: 'Ana Lyst',
      createdAt: '2026-12-02T18:00:00Z'
    },
    {
      id: 2,
      action: 'return_to_analyst',
      fromStatus: 'Recommended by analyst',
      toStatus: 'Submitted',
      comment: 'Check EOC 1',
      actor: 'Man Ager',
      createdAt: '2026-12-03T18:00:00Z'
    }
  ]
}

const eocPage = (overrides: Record<string, unknown>) => ({
  designatedActionId: 3,
  initiativeAgreementId: 2,
  iaCode: 'IA-2',
  actionNumber: 1,
  name: 'Install equipment',
  organizationName: 'Example company',
  daStatus: 'Not started',
  status: 'Draft',
  canEdit: true,
  content: {},
  requirements: [
    { id: '11', requirementNumber: 1, title: 'Commissioning', description: '' }
  ],
  evidenceResponses: { '11': response },
  submissions: [],
  ...overrides
})

beforeEach(() => {
  Range.prototype.getBoundingClientRect ??= () => new DOMRect(0, 0, 0, 0)
  Range.prototype.getClientRects ??= () => {
    const rects: DOMRect[] = []
    return {
      length: rects.length,
      item: (index: number) => rects[index] ?? null,
      [Symbol.iterator]: () => rects[Symbol.iterator]()
    }
  }
  vi.clearAllMocks()
})

describe('DA/EOC submission review accessibility', () => {
  test('the proponent draft EOC page has no violations', async ({
    render,
    app
  }) => {
    api.get.mockResolvedValue({ data: eocPage({}) })
    const { container } = render(<ProponentEOC designatedActionId="3" />, app)
    await screen.findByText('Example company')
    expect(await violations(container)).toEqual([])
  })

  test('the proponent submitted EOC page and its history have no violations', async ({
    render,
    app
  }) => {
    // BCeID reads the masked status and never gets review steps.
    api.get.mockResolvedValue({
      data: eocPage({
        status: 'Submitted',
        daStatus: 'Submitted',
        canEdit: false,
        submittedAt: '2026-12-01T18:00:00Z',
        submissions: [{ ...submission, status: 'Submitted', reviewEvents: [] }]
      })
    })
    const { container } = render(<ProponentEOC designatedActionId="3" />, app)
    await screen.findByTestId('eoc-submission-history')
    expect(screen.queryByTestId('submission-review-events')).toBeNull()
    expect(await violations(container)).toEqual([])
  })

  test('the submission history with review steps has no violations', async ({
    render,
    app
  }) => {
    const { container } = render(
      <EOCSubmissionHistory
        submissions={[submission]}
        onDownload={async () => undefined}
        designatedActionId={3}
      />,
      app
    )
    const events = await screen.findAllByTestId('submission-review-event')
    expect(events).toHaveLength(2)
    expect(events[1]).toHaveTextContent('Check EOC 1')
    expect(events[1]).toHaveTextContent('Man Ager')
    expect(await violations(container)).toEqual([])
  })

  test('the review actions and the reason dialog have no violations', async ({
    render,
    app
  }) => {
    const { container } = render(
      <SubmissionReviewActions
        designatedActionId={3}
        submissionActions={['recommend_to_director', 'return_to_analyst']}
      />,
      app
    )
    expect(await violations(container)).toEqual([])

    fireEvent.click(
      await screen.findByRole('button', { name: /Return to analyst/ })
    )
    const dialog = await screen.findByRole('dialog')
    fireEvent.click(
      // The dialog's own confirm button carries the step's name too.
      dialog.querySelector('[data-test="submission-review-confirm"]')!
    )
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent(
        'Enter a reason before you continue.'
      )
    )
    expect(await violations(document.body)).toEqual([])
  })
})
