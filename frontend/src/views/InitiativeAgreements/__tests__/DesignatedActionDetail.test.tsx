import 'react'
import type { DesignatedActionProfile } from '@/hooks/useInitiativeAgreements'
import { cleanup, fireEvent, screen } from '@testing-library/react'
import { describe, expect, vi, beforeEach } from 'vite-plus/test'
import type { ComponentProps } from 'react'
import { roles, type RoleName } from '@/constants/roles'
import DocumentUploadDialog from '@/components/Documents/DocumentUploadDialog'
import { DocumentTree } from '../components/DocumentTree'
import { EvidenceOfCompletion } from '../components/EvidenceOfCompletion'
import type { EditDesignatedAction } from '../components/EditDesignatedAction'
import { DesignatedActionDetail } from '../DesignatedActionDetail'
import { useInitiativeAgreementPageStore } from '@/stores/useInitiativeAgreementPageStore'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', async () => {
  const { createInstance } = await import('i18next')
  const { default: initiativeAgreement } =
    await import('@/assets/locales/en/initiativeAgreement.json')
  const i18n = createInstance()
  await i18n.init({
    lng: 'en',
    resources: { en: { initiativeAgreement } },
    interpolation: { escapeValue: false }
  })
  return {
    useTranslation: () => ({
      t: (key: string, options?: import('i18next').TOptions) =>
        key === 'initiativeAgreement:actionDetail.upTo'
          ? i18n.t(key, options ?? {})
          : key
    })
  }
})

vi.mock('@react-keycloak/web', () => ({
  useKeycloak: () => ({
    keycloak: { token: 'mock-token', authenticated: true, initialized: true }
  })
}))

let mockRoles: Array<{ name: RoleName }> = [{ name: roles.ia_analyst }]
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    data: { roles: mockRoles },
    hasRoles: (...names: RoleName[]) =>
      names.some((n) => mockRoles.some((r) => r.name === n)),
    hasAnyRole: (...names: RoleName[]) =>
      names.some((n) => mockRoles.some((r) => r.name === n))
  })
}))

const mockNavigate = vi.fn()
vi.mock(
  'react-router-dom',
  async (importOriginal: () => Promise<typeof import('react-router-dom')>) => {
    const actual = await importOriginal()
    return {
      ...actual,
      useNavigate: () => mockNavigate,
      useParams: () => ({ initiativeAgreementId: '5', designatedActionId: '9' })
    }
  }
)

const mockProfile = vi.fn()
const mockEoc = vi.fn<() => { data?: unknown }>(() => ({ data: undefined }))
let mockRequirementChangeOrderState: string | null = null
const mockMarkUnderReview = vi.fn()
vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useDesignatedActionEoc: () => mockEoc(),
  useRequestEocInformation: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useDesignatedActionProfile: () => mockProfile(),
  useSetRecommendedCredits: () => ({ mutate: vi.fn() }),
  useSubmissionReview: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useMarkDesignatedActionUnderReview: () => ({
    mutate: mockMarkUnderReview
  }),
  useRecordVersions: () => ({ data: [], isLoading: false }),
  useRemoveDesignatedAction: () => ({ mutate: vi.fn(), isPending: false }),
  useEvidenceRequirements: () => ({
    data: [
      {
        evidenceRequirementId: 1,
        reviewOutcome: 'Satisfactory',
        missingInformation: null
      }
    ]
  })
}))

const mockDocuments = vi.fn()
vi.mock('@/hooks/useDocuments', () => ({
  useDocuments: () => mockDocuments(),
  useDownloadDocument: () => vi.fn()
}))

vi.mock('@/components/Documents/DocumentUploadDialog', () => ({
  default: ({ open }: ComponentProps<typeof DocumentUploadDialog>) =>
    open ? <div data-test="upload-dialog" /> : null
}))

vi.mock('../components/ProponentEOC', () => ({
  ProponentEOC: () => <div data-test="portal-eoc" />
}))

vi.mock('../components/DocumentTree', () => ({
  // The tree owns the section's card and header, so the page's own
  // controls reach the screen through it.
  DocumentTree: ({
    title,
    headerAction,
    allowSubfolders,
    readOnly
  }: ComponentProps<typeof DocumentTree>) => (
    <div
      data-test="document-tree"
      data-allow-subfolders={allowSubfolders ? 'true' : 'false'}
      data-read-only={String(!!readOnly)}
    >
      <span>{title}</span>
      {headerAction}
    </div>
  )
}))

vi.mock('../components/EvidenceOfCompletion', () => ({
  OUTCOME_INFORMATION_REQUESTED: 'Information requested',
  // The section renders a request action beside each requested EOC.
  EvidenceOfCompletion: ({
    canEdit,
    canEditWording,
    missingInformationReadOnly,
    renderRequestAction,
    perEocRequests,
    lockedMissingInformationIds
  }: ComponentProps<typeof EvidenceOfCompletion>) => (
    <div
      data-test="evidence-of-completion"
      data-can-edit={String(canEdit)}
      data-can-edit-wording={String(canEditWording)}
      data-missing-information-read-only={String(missingInformationReadOnly)}
      data-per-eoc-requests={String(perEocRequests)}
      data-locked-missing-information={JSON.stringify(
        lockedMissingInformationIds
      )}
    >
      {renderRequestAction?.(
        {
          evidenceRequirementId: 1,
          requirementNumber: 1,
          title: 'Evidence',
          description: '',
          reviewOutcome: 'Information requested',
          missingInformation: 'The signed stage two permit.',
          reviewNotes: null,
          analystReview: null,
          changeOrderState: mockRequirementChangeOrderState
        },
        true,
        async () => {}
      )}
    </div>
  )
}))

vi.mock('../components/DesignatedActionHistoryPanel', () => ({
  DesignatedActionHistoryPanel: () => (
    <div data-test="designated-action-history" />
  )
}))

vi.mock('../components/EditDesignatedAction', () => ({
  EditDesignatedAction: ({
    canEditPackage
  }: ComponentProps<typeof EditDesignatedAction>) =>
    canEditPackage ? <div data-test="edit-designated-action" /> : null
}))

type WorkflowMockProps = { placement?: string; [key: string]: unknown }
const workflowProps = vi.fn<(props: WorkflowMockProps) => void>()
vi.mock('../components/DesignatedActionWorkflow', () => ({
  ACTION_REQUEST_INFORMATION: 'request_information',
  PLACEMENT_EVIDENCE: 'evidence',
  PLACEMENT_DECISION: 'decision',
  DesignatedActionWorkflow: (props: WorkflowMockProps) => {
    workflowProps(props)
    return <div data-test={`designated-action-workflow-${props.placement}`} />
  }
}))

vi.mock('@/components/Comments', () => ({
  default: ({ readOnly }: { readOnly?: boolean }) => (
    <div data-test="comments-component" data-read-only={String(readOnly)} />
  )
}))

const action = {
  designatedActionId: 9,
  actionNumber: 1,
  name: 'Environmental, Regulatory & Permitting',
  creditAllocation: 1850,
  recommendedCredits: null,
  specifiedDate: '2026-07-06',
  currentStatus: { status: 'Underway', displayOrder: 30 },
  initiativeAgreementId: 5,
  iaCode: 'IA-26ORG1',
  siblingActionIds: [9, 12, 15],
  missingInformation: 'The signed stage two permit.',
  availableActions: ['accept_evidence', 'recommend_to_manager'],
  // The agreement's package is still open to edits (#5554), and the
  // caller's role may edit it at this stage (#5552): a change order draft,
  // which keeps the package Underway, so the review is open too (#5753).
  packageEditable: true,
  agreementLifecycleStatus: 'Change order draft',
  canEditPackage: true,
  daActivityOpen: true
}

describe('DesignatedActionDetail', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockRoles = [{ name: roles.ia_analyst }]
    mockProfile.mockReturnValue({
      data: action,
      isLoading: false,
      isError: false,
      error: null
    })
    mockDocuments.mockReturnValue({ data: [], refetch: vi.fn() })
    mockEoc.mockReturnValue({ data: undefined })
    mockRequirementChangeOrderState = null
  })

  test('renders the card with name, status, credits and dates', ({
    render,
    app
  }) => {
    render(<DesignatedActionDetail />, app)

    expect(
      screen.getByTestId('designated-action-detail-title')
    ).toHaveTextContent('IA-26ORG1')
    expect(
      screen.getByText('1. Environmental, Regulatory & Permitting')
    ).toBeInTheDocument()
    expect(screen.getByTestId('action-status-chip')).toHaveTextContent(
      'Underway'
    )
    expect(screen.getByText('Up to 1,850')).toBeInTheDocument()
    expect(screen.getByText('DA1-IA5')).toBeInTheDocument()
  })

  test('records an opening once when the profile refreshes', ({
    render,
    app
  }) => {
    const { rerender } = render(<DesignatedActionDetail />, app)
    expect(mockMarkUnderReview).toHaveBeenCalledTimes(1)

    mockProfile.mockReturnValue({
      data: { ...action, recommendedCredits: 1200 },
      isLoading: false,
      isError: false,
      error: null
    })
    rerender(<DesignatedActionDetail />)

    expect(mockMarkUnderReview).toHaveBeenCalledTimes(1)
  })

  for (const creditAllocation of [null, undefined, 0]) {
    test(`renders zero allocated credits for ${creditAllocation}`, ({
      render,
      app
    }) => {
      mockProfile.mockReturnValue({
        data: { ...action, creditAllocation },
        isLoading: false,
        isError: false
      })
      render(<DesignatedActionDetail />, app)
      expect(screen.getByText('Up to 0')).toBeInTheDocument()
    })
  }

  test('completes stepper milestones up to the current status', ({
    render,
    app
  }) => {
    mockProfile.mockReturnValue({
      data: {
        ...action,
        submissionStatus: 'Submitted',
        submissionSubStatus: 'Under Review'
      },
      isLoading: false,
      isError: false,
      error: null
    })
    render(<DesignatedActionDetail />, app)

    const stepper = screen.getByTestId('designated-action-stepper')
    // Under review completes the first two milestones.
    expect(stepper.querySelectorAll('.Mui-completed').length).toBeGreaterThan(1)
    expect(
      screen.getByText('initiativeAgreement:actionDetail.steps.approved')
    ).toBeInTheDocument()
  })

  test('an Underway package alone completes no review milestone (#5758)', ({
    render,
    app
  }) => {
    render(<DesignatedActionDetail />, app)
    expect(
      screen
        .getByTestId('designated-action-stepper')
        .querySelectorAll('.Mui-completed')
    ).toHaveLength(0)
  })

  for (const [submissionStatus, submissionSubStatus, shown, milestones] of [
    ['Submitted', 'Under Review', 'Cancelled', 0],
    ['Recommended by manager', null, 'Cancelled', 0],
    ['Approved', null, 'Approved', 3]
  ] as const) {
    test(`a canceled package shows ${submissionStatus} as ${shown} (#5758)`, ({
      render,
      app
    }) => {
      mockProfile.mockReturnValue({
        data: {
          ...action,
          currentStatus: { status: 'Cancelled', displayOrder: 100 },
          submissionStatus,
          submissionSubStatus,
          agreementLifecycleStatus: 'Canceled',
          packageEditable: false,
          canEditPackage: false,
          daActivityOpen: false,
          availableActions: []
        },
        isLoading: false,
        isError: false,
        error: null
      })
      render(<DesignatedActionDetail />, app)

      expect(screen.getByTestId('action-status-chip')).toHaveTextContent(shown)
      expect(
        screen.queryByTestId('action-sub-status-chip')
      ).not.toBeInTheDocument()
      expect(
        screen
          .getByTestId('designated-action-stepper')
          .querySelectorAll('.MuiStepLabel-label.Mui-completed')
      ).toHaveLength(milestones)
    })
  }

  test('navigates between sibling actions and disables the edges', ({
    render,
    app
  }) => {
    render(<DesignatedActionDetail />, app)

    const previous = screen.getByTestId('previous-action-button')
    const next = screen.getByTestId('next-action-button')
    expect(previous).toBeDisabled()
    expect(next).not.toBeDisabled()

    fireEvent.click(next)
    expect(mockNavigate).toHaveBeenCalledWith(
      '/initiative-agreements/5/designated-actions/12'
    )
  })

  test('publishes the action identifier and its agreement to the breadcrumb store', ({
    render,
    app
  }) => {
    render(<DesignatedActionDetail />, app)
    const store = useInitiativeAgreementPageStore.getState()
    expect(store.agreementCrumb).toBe('DA1-IA5')
    // The agreement segment before the action gets the agreement's code,
    // so the trail reads module > agreement > action.
    expect(store.parentCrumb).toBe('IA-26ORG1')
  })

  test('offers document upload to IDIR IA roles only', ({ render, app }) => {
    render(<DesignatedActionDetail />, app)
    expect(screen.getByTestId('upload-documents-button')).toBeInTheDocument()
  })

  test('renders the folder tree in the documents section', ({
    render,
    app
  }) => {
    render(<DesignatedActionDetail />, app)
    expect(screen.getByTestId('document-tree')).toBeInTheDocument()
  })

  test('turns subfolders on, per the business area (2026-09-01)', ({
    render,
    app
  }) => {
    render(<DesignatedActionDetail />, app)
    // The tree defaults nesting off; this page is where the product
    // decision to allow it lives.
    expect(screen.getByTestId('document-tree')).toHaveAttribute(
      'data-allow-subfolders',
      'true'
    )
  })

  test('renders the evidence of completion section', ({ render, app }) => {
    render(<DesignatedActionDetail />, app)
    expect(screen.getByTestId('evidence-of-completion')).toBeInTheDocument()
  })

  test('shows the issued amount as read-only after approval', ({
    render,
    app
  }) => {
    mockProfile.mockReturnValue({
      data: {
        ...action,
        currentStatus: { status: 'Approved' },
        transactionId: 42,
        recommendedCredits: 1200,
        availableActions: []
      },
      isLoading: false,
      isError: false
    })
    render(<DesignatedActionDetail />, app)

    expect(
      screen.queryByTestId('recommended-credits-input')
    ).not.toBeInTheDocument()
    expect(screen.getByText('1,200')).toBeInTheDocument()
  })

  test('passes the available actions and evidence state to the workflow', ({
    render,
    app
  }) => {
    render(<DesignatedActionDetail />, app)

    const evidenceWorkflows = screen.getAllByTestId(
      'designated-action-workflow-evidence'
    )
    expect(evidenceWorkflows).toHaveLength(1)
    for (const evidence of evidenceWorkflows) {
      expect(screen.getByTestId('evidence-of-completion')).toContainElement(
        evidence
      )
    }
    const decision = screen.getByTestId('designated-action-workflow-decision')
    expect(screen.getByTestId('evidence-of-completion')).not.toContainElement(
      decision
    )
    for (const placement of ['decision']) {
      expect(workflowProps).toHaveBeenCalledWith(
        expect.objectContaining({
          placement,
          availableActions: ['accept_evidence', 'recommend_to_manager'],
          allEvidenceSatisfactory: true,
          // The amount is edited in the header now (#5079); the workflow
          // only carries the saved value into the recommend action.
          recommendedCredits: null
        })
      )
    }
    expect(workflowProps).not.toHaveBeenCalledWith(
      expect.objectContaining({ onlyAction: 'accept_evidence' })
    )
  })

  test('puts the evidence review and the recommendation inside the action card (#5118)', ({
    render,
    app
  }) => {
    render(<DesignatedActionDetail />, app)

    // Box within a box: the evidence section is its own box inside the
    // card, and the recommendation sits beneath it, still in the card.
    const card = screen.getByTestId('designated-action-card')
    expect(card).toContainElement(screen.getByTestId('evidence-of-completion'))
    expect(card).toContainElement(
      screen.getByTestId('designated-action-workflow-decision')
    )
    // The activity trail and comments stay outside it.
    expect(card).not.toContainElement(
      screen.getByTestId('designated-action-history')
    )
  })

  test('passes the EOC request action beside that EOC', ({ render, app }) => {
    render(<DesignatedActionDetail />, app)

    expect(workflowProps).toHaveBeenCalledWith(
      expect.objectContaining({
        placement: 'evidence',
        onlyAction: 'request_information',
        canRequestInformation: true,
        missingInformation: 'The signed stage two permit.'
      })
    )
  })

  test('asks about one EOC while the DA/EOC submission is Submitted (#5545)', ({
    render,
    app
  }) => {
    mockEoc.mockReturnValue({
      data: { informationRequestAvailable: true, informationRequests: [] }
    })
    render(<DesignatedActionDetail />, app)

    expect(
      screen.getByTestId('eoc-information-request-button-1')
    ).toBeInTheDocument()
    // The whole-action request is not offered beside the EOC.
    expect(workflowProps).not.toHaveBeenCalledWith(
      expect.objectContaining({ onlyAction: 'request_information' })
    )
    expect(screen.getByTestId('evidence-of-completion')).toHaveAttribute(
      'data-per-eoc-requests',
      'true'
    )
  })

  for (const state of ['added', 'removed']) {
    test(`offers no per-EOC request on an EOC a change order has ${state} (#5555)`, ({
      render,
      app
    }) => {
      mockRequirementChangeOrderState = state
      mockEoc.mockReturnValue({
        data: { informationRequestAvailable: true, informationRequests: [] }
      })
      render(<DesignatedActionDetail />, app)

      expect(
        screen.queryByTestId('eoc-information-request-button-1')
      ).not.toBeInTheDocument()
    })
  }

  test('keeps the sent Missing information while that request is open', ({
    render,
    app
  }) => {
    mockEoc.mockReturnValue({
      data: {
        informationRequestAvailable: true,
        informationRequests: [
          {
            id: 41,
            evidenceRequirementId: 1,
            status: 'Requested',
            requestedAt: '2026-11-20T18:00:00Z'
          },
          { id: 40, evidenceRequirementId: 2, status: 'Submitted' }
        ]
      }
    })
    render(<DesignatedActionDetail />, app)

    expect(screen.getByTestId('eoc-information-open-1')).toBeInTheDocument()
    expect(screen.getByTestId('evidence-of-completion')).toHaveAttribute(
      'data-locked-missing-information',
      '[1]'
    )
  })

  test('shows directors the missing information without letting them edit it', ({
    render,
    app
  }) => {
    mockRoles = [{ name: roles.director }]
    render(<DesignatedActionDetail />, app)

    expect(screen.getByTestId('evidence-of-completion')).toHaveAttribute(
      'data-missing-information-read-only',
      'true'
    )
  })

  test('lets the caller edit the evidence only where the API allows it', ({
    render,
    app
  }) => {
    const show = (canEditPackage: boolean) =>
      mockProfile.mockReturnValue({
        data: { ...action, canEditPackage },
        isLoading: false,
        isError: false,
        error: null
      })

    render(<DesignatedActionDetail />, app)
    const analystEoc = screen.getByTestId('evidence-of-completion')
    expect(analystEoc).toHaveAttribute('data-can-edit-wording', 'true')
    expect(analystEoc).toHaveAttribute('data-can-edit', 'true')
    expect(screen.getByTestId('edit-designated-action')).toBeInTheDocument()
    cleanup()

    mockRoles = [{ name: roles.director }]
    show(false)
    render(<DesignatedActionDetail />, app)
    expect(screen.getByTestId('evidence-of-completion')).toHaveAttribute(
      'data-can-edit-wording',
      'false'
    )
    expect(
      screen.queryByTestId('edit-designated-action')
    ).not.toBeInTheDocument()
    cleanup()

    // A Director in a Draft (#5552) edits the requirements' wording; the
    // assessment stays with analysts and managers.
    show(true)
    render(<DesignatedActionDetail />, app)
    const eoc = screen.getByTestId('evidence-of-completion')
    expect(eoc).toHaveAttribute('data-can-edit-wording', 'true')
    expect(eoc).toHaveAttribute('data-can-edit', 'false')
    expect(screen.getByTestId('edit-designated-action')).toBeInTheDocument()
  })

  test('offers the edit control on the action card', ({ render, app }) => {
    render(<DesignatedActionDetail />, app)
    expect(screen.getByTestId('edit-designated-action')).toBeInTheDocument()
  })

  test('places the edit control in the blue card header (#5169)', ({
    render,
    app
  }) => {
    render(<DesignatedActionDetail />, app)
    const header = screen.getByRole('heading', {
      name: 'initiativeAgreement:actionDetail.cardHeader'
    }).parentElement
    expect(header).toContainElement(
      screen.getByTestId('edit-designated-action')
    )
    expect(
      screen.getByTestId('previous-action-button').parentElement
    ).not.toContainElement(screen.getByTestId('edit-designated-action'))
  })

  test('renders the audit trail panel', ({ render, app }) => {
    render(<DesignatedActionDetail />, app)
    expect(screen.getByTestId('designated-action-history')).toBeInTheDocument()
  })

  test('renders the comments thread', ({ render, app }) => {
    render(<DesignatedActionDetail />, app)
    expect(screen.getByTestId('comments-component')).toBeInTheDocument()
  })

  test('surfaces a load failure', ({ render, app }) => {
    mockProfile.mockReturnValue({
      data: undefined,
      isLoading: false,
      isError: true,
      error: { message: 'boom' }
    })
    render(<DesignatedActionDetail />, app)
    expect(screen.getByTestId('alert-box')).toHaveTextContent('boom')
  })

  describe("once the agreement's package is read-only (#5554)", () => {
    beforeEach(() => {
      mockProfile.mockReturnValue({
        data: {
          ...action,
          packageEditable: false,
          agreementLifecycleStatus: 'Underway'
        },
        isLoading: false,
        isError: false,
        error: null
      })
    })

    test('says why', ({ render, app }) => {
      render(<DesignatedActionDetail />, app)
      expect(screen.getByTestId('package-lock-notice')).toHaveTextContent(
        'initiativeAgreement:detail.packageLockedTitle'
      )
    })

    test('offers no edit or upload control', ({ render, app }) => {
      render(<DesignatedActionDetail />, app)
      expect(
        screen.queryByTestId('edit-designated-action')
      ).not.toBeInTheDocument()
      expect(
        screen.queryByTestId('upload-documents-button')
      ).not.toBeInTheDocument()
      expect(screen.getByTestId('document-tree')).toHaveAttribute(
        'data-read-only',
        'true'
      )
    })

    test('locks the evidence requirements but keeps the review open', ({
      render,
      app
    }) => {
      render(<DesignatedActionDetail />, app)
      const eoc = screen.getByTestId('evidence-of-completion')
      expect(eoc).toHaveAttribute('data-can-edit-wording', 'false')
      expect(eoc).toHaveAttribute('data-can-edit', 'true')
      // The recommendation and the workflow carry on.
      expect(
        screen.getByTestId('recommended-credits-input')
      ).toBeInTheDocument()
      expect(
        screen.getByTestId('designated-action-workflow-decision')
      ).toBeInTheDocument()
      expect(screen.getByTestId('comments-component')).toBeInTheDocument()
    })
  })

  describe.each(['Draft', 'Completed', 'Canceled'])(
    'while the package is %s (#5753)',
    (lifecycle) => {
      beforeEach(() => {
        mockProfile.mockReturnValue({
          data: {
            ...action,
            packageEditable: lifecycle === 'Draft',
            agreementLifecycleStatus: lifecycle,
            daActivityOpen: false,
            availableActions: []
          },
          isLoading: false,
          isError: false,
          error: null
        })
      })

      test('offers no review, credits or opening', ({ render, app }) => {
        render(<DesignatedActionDetail />, app)
        const eoc = screen.getByTestId('evidence-of-completion')
        expect(eoc).toHaveAttribute('data-can-edit', 'false')
        expect(
          screen.queryByTestId('recommended-credits-input')
        ).not.toBeInTheDocument()
        expect(mockMarkUnderReview).not.toHaveBeenCalled()
        // Comments close only with the package (#5758).
        expect(screen.getByTestId('comments-component')).toHaveAttribute(
          'data-read-only',
          String(lifecycle !== 'Draft')
        )
      })
    }
  )

  test('shows no notice while the package is editable', ({ render, app }) => {
    render(<DesignatedActionDetail />, app)
    expect(screen.queryByTestId('package-lock-notice')).not.toBeInTheDocument()
    expect(screen.getByTestId('evidence-of-completion')).toHaveAttribute(
      'data-can-edit-wording',
      'true'
    )
  })
})

describe('DesignatedActionDetail in a change order (#5555)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockDocuments.mockReturnValue({ data: [], refetch: vi.fn() })
  })

  const show = (profile: DesignatedActionProfile) =>
    mockProfile.mockReturnValue({
      data: profile,
      isLoading: false,
      isError: false,
      error: null
    })

  test('warns that edits wait for the Director and offers removal', ({
    render,
    app
  }) => {
    mockRoles = [{ name: roles.ia_analyst }]
    show({ ...action, changeOrderNumber: 2, changeOrderState: 'edited' })
    render(<DesignatedActionDetail />, app)

    expect(screen.getByTestId('action-change-order-banner')).toBeInTheDocument()
    expect(screen.getByTestId('remove-designated-action')).toBeInTheDocument()
    expect(screen.getByTestId('change-order-state')).toHaveAttribute(
      'data-state',
      'edited'
    )
  })

  test('offers no removal outside a change order', ({ render, app }) => {
    mockRoles = [{ name: roles.ia_analyst }]
    show(action)
    render(<DesignatedActionDetail />, app)

    expect(screen.queryByTestId('action-change-order-banner')).toBeNull()
    expect(screen.queryByTestId('remove-designated-action')).toBeNull()
  })

  test('lets the Director edit the evidence wording, not the review', ({
    render,
    app
  }) => {
    mockRoles = [{ name: roles.director }]
    show({ ...action, changeOrderNumber: 2 })
    render(<DesignatedActionDetail />, app)

    const section = screen.getByTestId('evidence-of-completion')
    expect(section).toHaveAttribute('data-can-edit', 'false')
    expect(section).toHaveAttribute('data-can-edit-wording', 'true')
    expect(screen.getByTestId('edit-designated-action')).toBeInTheDocument()
  })

  test('does not offer to remove an action already being removed', ({
    render,
    app
  }) => {
    mockRoles = [{ name: roles.ia_analyst }]
    show({ ...action, changeOrderNumber: 2, changeOrderState: 'removed' })
    render(<DesignatedActionDetail />, app)

    expect(screen.queryByTestId('remove-designated-action')).toBeNull()
  })
})
