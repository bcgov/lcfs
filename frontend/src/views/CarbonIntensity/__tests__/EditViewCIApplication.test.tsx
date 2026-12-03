import { test } from '@/tests/utils/fixtures'
import React from 'react'
import type { CIApplication } from '@/views/CarbonIntensity/ciApplication.types'
import {
  afterEach,
  beforeAll,
  beforeEach,
  describe,
  expect,
  vi
} from 'vite-plus/test'
import {
  act,
  cleanup,
  fireEvent,
  screen,
  waitFor
} from '@testing-library/react'

import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'

// Import AFTER mocks
import { EditViewCIApplication } from '@/views/CarbonIntensity/EditViewCIApplication'

// ---------------- Mocks ----------------

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

vi.mock('@react-keycloak/web', () => ({
  useKeycloak: () => ({
    keycloak: { authenticated: true, initialized: true, token: 'test' }
  })
}))

let mockUserRoles: Array<{ name: string }> = [{ name: roles.ci_applicant }]
let mockCurrentUser = {
  data: {
    roles: mockUserRoles,
    organization: {
      organizationId: 1,
      name: 'Fuel Producer Ltd.',
      operatingName: 'Fuel Producer',
      email: 'hello@example.com',
      phone: '+1 555 0100'
    }
  }
}
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    ...mockCurrentUser,
    hasRoles: vi.fn((...names: string[]) =>
      names.every((name) => mockUserRoles.some((role) => role.name === name))
    ),
    hasAnyRole: vi.fn((...names: string[]) =>
      names.some((name) => mockUserRoles.some((role) => role.name === name))
    )
  })
}))

const mockNavigate = vi.fn()
let mockParams = {}
vi.mock('react-router-dom', async () => {
  const actual =
    await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
    useParams: () => mockParams
  }
})

let mockGetCIApplication: {
  data: CIApplication | undefined
  isLoading: boolean
} = {
  data: undefined,
  isLoading: false
}
const mockCreate = vi.fn().mockResolvedValue({ ciApplicationId: 99 })
const mockUpdate = vi.fn().mockResolvedValue({ ciApplicationId: 99 })
const mockUpdateStep3 = vi.fn().mockResolvedValue({ ciApplicationId: 99 })
const mockUpdateStep4 = vi.fn().mockResolvedValue({ ciApplicationId: 99 })
const mockDelete = vi.fn().mockResolvedValue(undefined)
const mockOptions = {
  data: {
    statuses: [],
    unitsOfMeasure: ['L']
  },
  isLoading: false
}

vi.mock('@/hooks/useCIApplication', () => ({
  useGetCIApplication: vi.fn(() => mockGetCIApplication),
  useCIApplicationOptions: vi.fn(() => mockOptions),
  useCreateCIApplication: vi.fn(() => ({
    mutateAsync: mockCreate,
    isPending: false
  })),
  useUpdateCIApplicationStep1: vi.fn(() => ({
    mutateAsync: mockUpdate,
    isPending: false
  })),
  useUpdateCIApplicationStep2: vi.fn(() => ({
    mutateAsync: vi.fn().mockResolvedValue({ ciApplicationId: 99 }),
    isPending: false
  })),
  useUpdateCIApplicationStep3: vi.fn(() => ({
    mutateAsync: mockUpdateStep3,
    isPending: false
  })),
  useUpdateCIApplicationStep4: vi.fn(() => ({
    mutateAsync: mockUpdateStep4,
    isPending: false
  })),
  useSubmitCIApplication: vi.fn(() => ({
    mutateAsync: vi.fn().mockResolvedValue({ ciApplicationId: 99 }),
    isPending: false
  })),
  useGenerateCIApplicationFuelCodes: vi.fn(() => ({
    mutateAsync: vi.fn().mockResolvedValue({ ciApplicationId: 99 }),
    isPending: false
  })),
  useRecordCIDecision: vi.fn(() => ({
    mutateAsync: vi.fn().mockResolvedValue({ ciApplicationId: 99 }),
    isPending: false
  })),
  useGetCIComments: vi.fn(() => ({ data: [], isLoading: false })),
  useAddCIComment: vi.fn(() => ({
    mutateAsync: vi.fn().mockResolvedValue(null),
    isPending: false
  })),
  useDeleteCIApplication: vi.fn(() => ({
    mutateAsync: mockDelete,
    isPending: false
  }))
}))

vi.mock('@/views/CarbonIntensity/components/DocumentsModellingStep', () => ({
  DocumentsModellingStep: ({
    onSave,
    showSaveControls
  }: React.ComponentProps<
    typeof import('@/views/CarbonIntensity/components/DocumentsModellingStep').DocumentsModellingStep
  >) => (
    <div
      data-test="step3-stub"
      data-show-save-controls={String(!!showSaveControls)}
    >
      {showSaveControls && (
        <button
          data-test="step3-submit-trigger"
          onClick={() =>
            onSave!({ supportingDocumentOther: 'Additional information' })
          }
        >
          Submit additional documents
        </button>
      )}
    </div>
  ),
  DOC_CATEGORY_TECHNICAL_REPORT: 'technical_report',
  DOC_CATEGORY_GHGENIUS_MODEL: 'ghgenius_model',
  DOC_CATEGORY_SUPPORTING: 'supporting'
}))

let renderRealStep4 = false
vi.mock(
  '@/views/CarbonIntensity/components/SignAndSubmitStep',
  async (importOriginal) => {
    const { SignAndSubmitStep } =
      await importOriginal<
        typeof import('@/views/CarbonIntensity/components/SignAndSubmitStep')
      >()
    return {
      SignAndSubmitStep: (
        props: React.ComponentProps<typeof SignAndSubmitStep>
      ) => {
        if (renderRealStep4) return <SignAndSubmitStep {...props} />
        const { hasSigningAuthority, onAutoSave } = props
        return (
          <div
            data-test="step4-stub"
            data-has-signing-authority={String(hasSigningAuthority)}
          >
            {onAutoSave && (
              <button
                data-test="step4-auto-save-trigger"
                onClick={() =>
                  void Promise.resolve(
                    onAutoSave({
                      consultantConsent: true,
                      consultantName: 'Sam Anderson',
                      consultantCompany: 'Anderson Fuel Consultants',
                      consultantEmail: 'sam.anderson@afc.ar'
                    })
                  ).catch(() => undefined)
                }
              >
                save consultant
              </button>
            )}
          </div>
        )
      }
    }
  }
)

vi.mock('@/views/CarbonIntensity/components/GovernmentDecisionStep', () => ({
  GovernmentDecisionStep: () => <div data-test="step5-stub" />
}))

vi.mock('@/views/CarbonIntensity/components/ProposedFuelPathwaysStep', () => ({
  ProposedFuelPathwaysStep: ({ readOnly }: { readOnly?: boolean }) => (
    <div data-test="step2-stub" data-read-only={String(readOnly)} />
  )
}))

vi.mock('@/views/CarbonIntensity/components/ApplicationSummary', () => ({
  ApplicationSummary: ({
    canEditDocuments,
    onEditDocuments,
    canEditPathways
  }: {
    canEditDocuments?: boolean
    onEditDocuments?: () => void
    canEditPathways?: boolean
  }) => {
    const [editing, setEditing] = React.useState(false)
    return (
      <div data-test="summary-stub">
        {canEditDocuments && (
          <button
            data-test="summary-documents-edit-trigger"
            onClick={onEditDocuments}
          >
            edit documents
          </button>
        )}
        {canEditPathways && (
          <button
            data-test="summary-pathways-edit"
            onClick={() => setEditing(true)}
          >
            edit pathways
          </button>
        )}
        {editing && <div data-test="step2-stub" data-read-only="false" />}
      </div>
    )
  }
}))

// Stub the heavy step component so we can drive its props directly.
vi.mock(
  '@/views/CarbonIntensity/components/ApplicationInformationStep',
  () => ({
    ApplicationInformationStep: ({
      onSave,
      onDelete,
      organization,
      showEffectiveDateNotice
    }: React.ComponentProps<
      typeof import('@/views/CarbonIntensity/components/ApplicationInformationStep').ApplicationInformationStep
    >) => (
      <div
        data-test="step1-stub"
        data-show-effective-date-notice={String(!!showEffectiveDateNotice)}
      >
        <div data-test="org-name">{organization?.name || ''}</div>
        <button
          data-test="step1-save-trigger"
          onClick={() =>
            onSave!({
              facilityCity: 'San Martin',
              facilityProvinceState: 'Santa Fe',
              facilityCountry: 'Argentina',
              facilityNameplateCapacity: 1000,
              facilityNameplateCapacityUnit: 'L'
            })
          }
        >
          save
        </button>
        {onDelete && (
          <button data-test="step1-delete-trigger" onClick={onDelete}>
            delete
          </button>
        )}
      </div>
    )
  })
)

vi.mock('@/views/CarbonIntensity/components/StepStub', () => ({
  StepStub: ({ titleKey }: { titleKey: string }) => (
    <div data-test={`stub-${titleKey}`} />
  ),
  default: ({ titleKey }: { titleKey: string }) => (
    <div data-test={`stub-${titleKey}`} />
  )
}))

// ---------------- Tests ----------------

describe('EditViewCIApplication', () => {
  beforeAll(() => {
    // jsdom logs "Not implemented: window.scrollTo" / Element.scrollIntoView —
    // stub them so step-transition scrolling stays out of the test output.
    Object.defineProperty(window, 'scrollTo', {
      value: vi.fn(),
      writable: true
    })
    Element.prototype.scrollIntoView = vi.fn()
  })

  beforeEach(() => {
    vi.clearAllMocks()
    mockUserRoles = [{ name: roles.ci_applicant }]
    mockCurrentUser = {
      data: {
        roles: mockUserRoles,
        organization: {
          organizationId: 1,
          name: 'Fuel Producer Ltd.',
          operatingName: 'Fuel Producer',
          email: 'hello@example.com',
          phone: '+1 555 0100'
        }
      }
    }
    renderRealStep4 = false
    mockParams = {}
    mockGetCIApplication = { data: undefined, isLoading: false }
    // The wrapper uses BrowserRouter, so `?step=N` written by a prior test's
    // navigation lingers on the shared jsdom URL. Reset it so each test starts
    // without an explicit step param (mirrors opening a draft afresh).
    window.history.pushState({}, '', '/')
  })
  afterEach(cleanup)

  test('renders all five accordion steps in add mode', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<EditViewCIApplication />, [query, theme, localization, router])
    await waitFor(() => {
      expect(screen.getByTestId('ci-step-accordion-step1')).toBeInTheDocument()
      expect(screen.getByTestId('ci-step-accordion-step2')).toBeInTheDocument()
      expect(screen.getByTestId('ci-step-accordion-step3')).toBeInTheDocument()
      expect(screen.getByTestId('ci-step-accordion-step4')).toBeInTheDocument()
      expect(screen.getByTestId('ci-step-accordion-step5')).toBeInTheDocument()
    })
  })

  test('passes organization info from current user into Step 1 in add mode', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<EditViewCIApplication />, [query, theme, localization, router])
    await waitFor(() => {
      expect(screen.getByTestId('org-name').textContent).toBe(
        'Fuel Producer Ltd.'
      )
    })
  })

  test('shows status badge when editing an existing application', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Draft' }
      },
      isLoading: false
    }
    render(<EditViewCIApplication />, [query, theme, localization, router])
    await waitFor(() => {
      expect(screen.getByText(/Status: Draft/)).toBeInTheDocument()
    })
  })

  test('passes no Signing Authority access into Step 4 for CI Applicant only users', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockUserRoles = [{ name: roles.ci_applicant }]
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Draft' }
      },
      isLoading: false
    }

    render(<EditViewCIApplication />, [query, theme, localization, router])

    await waitFor(() => {
      expect(screen.getByTestId('step4-stub')).toHaveAttribute(
        'data-has-signing-authority',
        'false'
      )
    })
  })

  test('passes Signing Authority access into Step 4 when the user has the role', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockUserRoles = [
      { name: roles.ci_applicant },
      { name: roles.signing_authority }
    ]
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Draft' }
      },
      isLoading: false
    }

    render(<EditViewCIApplication />, [query, theme, localization, router])

    await waitFor(() => {
      expect(screen.getByTestId('step4-stub')).toHaveAttribute(
        'data-has-signing-authority',
        'true'
      )
    })
  })

  test('Step 4 auto-save propagates failures so the parent callback retries', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Draft' }
      },
      isLoading: false
    }
    mockUpdateStep4
      .mockRejectedValueOnce(new Error('save failed'))
      .mockResolvedValueOnce({ ciApplicationId: 99 })

    render(<EditViewCIApplication />, [query, theme, localization, router])

    const trigger = await screen.findByTestId('step4-auto-save-trigger')
    fireEvent.click(trigger)
    await waitFor(() => expect(mockUpdateStep4).toHaveBeenCalledTimes(1))

    fireEvent.click(trigger)
    await waitFor(() => expect(mockUpdateStep4).toHaveBeenCalledTimes(2))
  })

  test('preserves withdrawn consultant details and save order across an uncached application load', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    renderRealStep4 = true
    mockParams = { ciApplicationId: '10' }
    const applicationA = {
      ciApplicationId: 10,
      organization: { name: 'Acme Corp' },
      status: { status: 'Draft' }
    }
    mockGetCIApplication = { data: applicationA, isLoading: false }
    window.history.pushState({}, '', '/?step=4')

    let resolveFirstSave!: (value: CIApplication) => void
    mockUpdateStep4.mockReturnValueOnce(
      new Promise<CIApplication>((resolve) => {
        resolveFirstSave = resolve
      })
    )

    const { rerender } = render(<EditViewCIApplication />, [
      query,
      theme,
      localization,
      router
    ])

    const consent = 'ci-step4-consultant-consent'
    const name = 'ci-step4-consultant-name'
    const company = 'ci-step4-consultant-company'
    const email = 'ci-step4-consultant-email'
    fireEvent.click(await screen.findByTestId(consent))
    fireEvent.change(screen.getByTestId(name), {
      target: { value: 'Sam Anderson' }
    })
    fireEvent.blur(screen.getByTestId(name))
    await waitFor(() => expect(mockUpdateStep4).toHaveBeenCalledTimes(1))

    fireEvent.change(screen.getByTestId(company), {
      target: { value: 'Acme Consulting' }
    })
    fireEvent.change(screen.getByTestId(email), {
      target: { value: 'sam@example.com' }
    })
    fireEvent.click(screen.getByTestId(consent))
    expect(screen.queryByTestId(name)).toBeNull()

    mockParams = { ciApplicationId: '20' }
    mockGetCIApplication = { data: undefined, isLoading: true }
    rerender(<EditViewCIApplication />)
    expect(screen.queryByTestId(consent)).toBeNull()

    mockParams = { ciApplicationId: '10' }
    mockGetCIApplication = { data: applicationA, isLoading: false }
    rerender(<EditViewCIApplication />)
    expect(await screen.findByTestId(consent)).not.toBeChecked()
    await act(async () => {
      fireEvent.click(screen.getByTestId(consent))
    })
    expect(screen.getByTestId(name)).toHaveValue('Sam Anderson')
    expect(screen.getByTestId(company)).toHaveValue('Acme Consulting')
    expect(screen.getByTestId(email)).toHaveValue('sam@example.com')
    expect(mockUpdateStep4).toHaveBeenCalledTimes(1)

    await act(async () => resolveFirstSave(applicationA))
    expect(mockUpdateStep4.mock.calls).toEqual([
      [
        {
          consultantConsent: true,
          consultantName: 'Sam Anderson',
          consultantCompany: null,
          consultantEmail: null
        }
      ],
      [
        {
          consultantConsent: false,
          consultantName: null,
          consultantCompany: null,
          consultantEmail: null
        }
      ],
      [
        {
          consultantConsent: true,
          consultantName: 'Sam Anderson',
          consultantCompany: 'Acme Consulting',
          consultantEmail: 'sam@example.com'
        }
      ]
    ])
  })

  test('shows the effective date notice in Step 1 for BCeID applicants', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<EditViewCIApplication />, [query, theme, localization, router])

    expect(await screen.findByTestId('step1-stub')).toHaveAttribute(
      'data-show-effective-date-notice',
      'true'
    )
  })

  test('does not show the effective date notice to government users', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockUserRoles = [{ name: roles.government }, { name: roles.analyst }]
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Draft' }
      },
      isLoading: false
    }

    render(<EditViewCIApplication />, [query, theme, localization, router])

    expect(await screen.findByTestId('step1-stub')).toHaveAttribute(
      'data-show-effective-date-notice',
      'false'
    )
  })

  test('creates a new draft and navigates to the edit URL on Save (add mode)', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<EditViewCIApplication />, [query, theme, localization, router])

    fireEvent.click(await screen.findByTestId('step1-save-trigger'))

    await waitFor(() => expect(mockCreate).toHaveBeenCalled())
    expect(mockNavigate).toHaveBeenCalledWith(
      ROUTES.CI_APPLICATIONS.EDIT.replace(':ciApplicationId', '99'),
      { replace: true }
    )
  })

  test('updates Step 1 (no navigate) when editing an existing application', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Draft' }
      },
      isLoading: false
    }

    render(<EditViewCIApplication />, [query, theme, localization, router])
    fireEvent.click(await screen.findByTestId('step1-save-trigger'))

    await waitFor(() => expect(mockUpdate).toHaveBeenCalled())
    expect(mockCreate).not.toHaveBeenCalled()
    expect(mockNavigate).not.toHaveBeenCalled()
  })

  test('opens Step 2 and scrolls it into view after saving Step 1 (#4767)', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Draft' }
      },
      isLoading: false
    }

    render(<EditViewCIApplication />, [query, theme, localization, router])
    fireEvent.click(await screen.findByTestId('step1-save-trigger'))

    await waitFor(() => expect(mockUpdate).toHaveBeenCalled())
    await waitFor(() => {
      expect(screen.getByTestId('ci-step-accordion-step2')).toHaveClass(
        'Mui-expanded'
      )
    })
    expect(screen.getByTestId('ci-step-accordion-step1')).not.toHaveClass(
      'Mui-expanded'
    )
    await waitFor(() => {
      expect(Element.prototype.scrollIntoView).toHaveBeenCalledWith({
        behavior: 'smooth',
        block: 'start'
      })
    })
    expect(window.scrollTo).not.toHaveBeenCalled()
  })

  test('shows the loader while options are loading', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    // Re-apply the mock with isLoading: true
    const useCIApplicationModule = await import('@/hooks/useCIApplication')
    vi.mocked(useCIApplicationModule.useCIApplicationOptions, {
      partial: true
    }).mockReturnValueOnce({
      data: undefined,
      isLoading: true
    })
    const { container } = render(<EditViewCIApplication />, [
      query,
      theme,
      localization,
      router
    ])
    // Loading component is rendered — accordion should NOT be present
    await waitFor(() => {
      expect(
        container.querySelector('[data-test="ci-step-accordion-step1"]')
      ).toBeNull()
    })
  })

  test('opens delete confirmation modal when Delete is clicked', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Draft' }
      },
      isLoading: false
    }

    render(<EditViewCIApplication />, [query, theme, localization, router])
    fireEvent.click(await screen.findByTestId('step1-delete-trigger'))

    // BCModal renders dialog content from the modal data — confirmation copy
    // is the deleteConfirmText i18n key we pass in.
    await waitFor(() => {
      expect(
        screen.getByText('carbonIntensity:step1.deleteConfirmText')
      ).toBeInTheDocument()
    })
    // Confirming triggers the delete mutation and a navigate to the list page.
    const confirmBtn = screen.getByText('common:deleteBtn')
    fireEvent.click(confirmBtn)
    await waitFor(() => expect(mockDelete).toHaveBeenCalledWith('10'))
    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.CI_APPLICATIONS.LIST, {
      state: {
        message: 'carbonIntensity:step1.deleteSuccess',
        severity: 'success'
      }
    })
  })

  test('resumes a draft on the first incomplete step (Steps 1–2 saved -> Step 3)', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Draft' },
        // Step 1 required fields saved
        facilityCity: 'Vancouver',
        facilityProvinceState: 'BC',
        facilityCountry: 'Canada',
        facilityNameplateCapacity: 1000,
        facilityNameplateCapacityUnit: 'L',
        // Step 2 saved
        pathways: [{ pathwayId: 1 }],
        // Step 3 not yet complete (no documents)
        documents: []
      },
      isLoading: false
    }

    render(<EditViewCIApplication />, [query, theme, localization, router])

    await waitFor(() => {
      // Step 3 accordion is expanded; Steps 1 and 2 are collapsed.
      expect(screen.getByTestId('ci-step-accordion-step3')).toHaveClass(
        'Mui-expanded'
      )
    })
    expect(screen.getByTestId('ci-step-accordion-step1')).not.toHaveClass(
      'Mui-expanded'
    )
    expect(screen.getByTestId('ci-step-accordion-step2')).not.toHaveClass(
      'Mui-expanded'
    )
  })

  test('opens a brand-new draft (nothing saved) on Step 1', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Draft' },
        pathways: [],
        documents: []
      },
      isLoading: false
    }

    render(<EditViewCIApplication />, [query, theme, localization, router])

    await waitFor(() => {
      expect(screen.getByTestId('ci-step-accordion-step1')).toHaveClass(
        'Mui-expanded'
      )
    })
    expect(screen.getByTestId('ci-step-accordion-step3')).not.toHaveClass(
      'Mui-expanded'
    )
  })

  test('enables supplemental pathway editing for a requested Submitted application', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Acme Corp' },
        status: { status: 'Submitted' },
        pathwaySupplementalEditEnabled: true,
        pathwayChangesRequestedAt: '2026-06-10T10:00:00Z',
        pathways: []
      },
      isLoading: false
    }

    render(<EditViewCIApplication />, [query, theme, localization, router])

    fireEvent.click(await screen.findByTestId('summary-pathways-edit'))
    await waitFor(() => {
      expect(screen.getByTestId('step2-stub')).toHaveAttribute(
        'data-read-only',
        'false'
      )
    })
  })

  test('lets a supplier submit requested documents to lock uploads again', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockParams = { ciApplicationId: '10' }
    mockGetCIApplication = {
      data: {
        ciApplicationId: 10,
        organization: { name: 'Example Fuel Co' },
        status: { status: 'Submitted' },
        documentUploadEnabled: true
      },
      isLoading: false
    }

    render(<EditViewCIApplication />, [query, theme, localization, router])
    fireEvent.click(await screen.findByTestId('summary-documents-edit-trigger'))

    expect(screen.getByText('Status: Changes requested')).toBeInTheDocument()
    expect(screen.getByTestId('step3-stub')).toHaveAttribute(
      'data-show-save-controls',
      'true'
    )
    fireEvent.click(screen.getByTestId('step3-submit-trigger'))

    await waitFor(() =>
      expect(mockUpdateStep3).toHaveBeenCalledWith({
        supportingDocumentOther: 'Additional information'
      })
    )
  })
})
