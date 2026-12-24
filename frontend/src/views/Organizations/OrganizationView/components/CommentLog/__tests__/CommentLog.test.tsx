import { render, screen, fireEvent, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vite-plus/test'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter } from 'react-router-dom'
import ThemeProvider from '@mui/material/styles/ThemeProvider'
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider'
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFnsV3'
import 'react'
import { createInstance } from 'i18next'
import { I18nextProvider } from 'react-i18next'
import internalComment from '@/assets/locales/en/internalComment.json'

import theme from '@/themes'
import { roles } from '@/constants/roles'
import { CommentLog } from '../CommentLog'
import type {
  OrganizationCommentRecord,
  UseOrganizationCommentsResult
} from '@/hooks/useOrganizationComments'

// ----- Mocks ---------------------------------------------------------

const baseHookState = (): UseOrganizationCommentsResult => ({
  filters: {
    category: null,
    complianceYear: null,
    dateFrom: null,
    dateTo: null,
    visibility: null,
    search: '',
    sortBy: 'create_date',
    sortOrder: 'desc',
    page: 1,
    size: 25
  },
  setFilter: vi.fn(),
  setFilters: vi.fn(),
  clearFilters: vi.fn(),
  data: undefined,
  isLoading: false,
  isFetching: false,
  isError: false,
  error: null,
  refetch: vi.fn()
})

const mockHook = vi.fn<
  (orgId: number | string | undefined | null) => UseOrganizationCommentsResult
>(() => baseHookState())

vi.mock('@/hooks/useOrganizationComments', () => ({
  useOrganizationComments: (orgId: number | string | undefined | null) =>
    mockHook(orgId),
  useCommentCategories: () => ({ data: [] }),
  useEditOrganizationComment: () => ({ mutate: vi.fn(), isPending: false }),
  COMPANY_OVERVIEW_ENTITY_TYPE: 'Organization'
}))

type MockCurrentUser = {
  data: {
    organization: { organizationId: number }
    roles: Array<{ name: string }>
  }
  hasRoles: (...rs: string[]) => boolean
}

const mockUser = vi.fn<() => MockCurrentUser>(() => ({
  data: {
    organization: { organizationId: 123 },
    roles: [{ name: roles.government }, { name: roles.analyst }]
  },
  hasRoles: (...rs) => rs.includes(roles.government)
}))
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => mockUser()
}))

// The @mention lookup needs the API service; it's covered by its own tests.
vi.mock('@/hooks/useMentionableUsers', () => ({
  useMentionableUsers: () => ({ data: [], isFetching: false })
}))

// Stub the filter bar to a single visible category select to keep
// component tests focused on rendering / pagination / sanitization.
vi.mock('../CommentLogFilters', () => ({
  CommentLogFilters: () => <div data-test="filters" />
}))

// ----- Helpers -------------------------------------------------------

const i18n = createInstance()
i18n.init({
  lng: 'en',
  resources: { en: { internalComment } }
})

const renderCommentLog = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } }
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider theme={theme}>
        <LocalizationProvider dateAdapter={AdapterDateFns}>
          <MemoryRouter>
            <I18nextProvider i18n={i18n}>
              <CommentLog organizationId={123} />
            </I18nextProvider>
          </MemoryRouter>
        </LocalizationProvider>
      </ThemeProvider>
    </QueryClientProvider>
  )
}

const sampleComment = (
  overrides: Partial<OrganizationCommentRecord> = {}
): OrganizationCommentRecord =>
  Object.assign(
    {
      internalCommentId: 1,
      comment: '<p>Hello <strong>world</strong></p>',
      plainTextComment: 'Hello world',
      entityType: 'complianceReport',
      entityId: 10,
      category: 'Compliance notes',
      complianceYear: 2024,
      organizationId: 123,
      organizationName: 'LCFS Org 1',
      visibility: 'Internal',
      audienceScope: 'Analyst',
      createUser: 'analyst1',
      fullName: 'Guy Analyst',
      createDate: '2025-03-27T10:40:54Z',
      updateDate: '2025-03-27T10:40:54Z',
      updateUser: null,
      updateFullName: null,
      documents: [],
      canEdit: false
    } satisfies OrganizationCommentRecord,
    overrides
  )

// ----- Tests ---------------------------------------------------------

describe('CommentLog', () => {
  beforeEach(() => {
    mockHook.mockReset()
    mockHook.mockImplementation(() => baseHookState())
    mockUser.mockReset()
    mockUser.mockImplementation(() => ({
      data: {
        organization: { organizationId: 123 },
        roles: [{ name: roles.government }, { name: roles.analyst }]
      },
      hasRoles: (...rs) => rs.includes(roles.government)
    }))
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it.each(['', 'fuel'])(
    'shows each compliance period alongside its category for search %j',
    (search) => {
      const state = baseHookState()
      mockHook.mockReturnValue({
        ...state,
        filters: { ...state.filters, search },
        data: {
          comments: [2024, 2025, 2026].map((year) =>
            sampleComment({
              internalCommentId: year,
              entityId: year,
              complianceYear: year
            })
          ),
          pagination: { page: 1, size: 25, total: 3, totalPages: 1 }
        }
      })
      renderCommentLog()

      const rows = screen.getAllByTestId('comment-log-row')
      rows.forEach((row, index) => {
        const category = within(row).getByTestId('comment-category-chip')
        const period = within(row).getByTestId('comment-compliance-period-chip')
        expect(period).toHaveTextContent(String(2024 + index))
        expect(period).toHaveAttribute(
          'aria-label',
          `Compliance period: ${2024 + index}`
        )
        expect(category.nextElementSibling).toBe(period)
      })
    }
  )

  it.each([null, undefined])(
    'omits the compliance period pill when the year is %s',
    (complianceYear) => {
      mockHook.mockReturnValue({
        ...baseHookState(),
        data: {
          comments: [
            sampleComment({
              entityType: 'ciApplication',
              category: 'CI application notes',
              complianceYear: complianceYear ?? null
            })
          ],
          pagination: { page: 1, size: 25, total: 1, totalPages: 1 }
        }
      })
      renderCommentLog()

      const row = screen.getByTestId('comment-log-row')
      expect(
        within(row).queryByTestId('comment-compliance-period-chip')
      ).not.toBeInTheDocument()
      expect(
        within(row).getByTestId('comment-category-chip')
      ).toHaveTextContent('CI application notes')
      expect(row).not.toHaveTextContent('N/A')
    }
  )

  it('shows a loading skeleton while fetching', () => {
    mockHook.mockReturnValue({ ...baseHookState(), isLoading: true })
    renderCommentLog()
    expect(screen.getByTestId('comment-log-loading')).toBeInTheDocument()
  })

  it('renders empty state when there are no results', () => {
    mockHook.mockReturnValue({
      ...baseHookState(),
      data: {
        comments: [],
        pagination: { page: 1, size: 25, total: 0, totalPages: 0 }
      }
    })
    renderCommentLog()
    expect(screen.getByTestId('comment-log-empty')).toBeInTheDocument()
  })

  it('renders an error state with a Retry button that triggers refetch', () => {
    const refetch = vi.fn()
    mockHook.mockReturnValue({
      ...baseHookState(),
      isError: true,
      error: new Error('boom'),
      refetch
    })
    renderCommentLog()
    const err = screen.getByTestId('comment-log-error')
    expect(err).toBeInTheDocument()
    fireEvent.click(within(err).getByRole('button', { name: /retry/i }))
    expect(refetch).toHaveBeenCalledTimes(1)
  })

  it('renders rows with sanitized HTML (script tags stripped)', () => {
    mockHook.mockReturnValue({
      ...baseHookState(),
      data: {
        comments: [
          sampleComment({
            internalCommentId: 99,
            comment:
              '<p>Safe <strong>bold</strong></p><script>window.__pwned = true</script>'
          })
        ],
        pagination: { page: 1, size: 25, total: 1, totalPages: 1 }
      }
    })
    renderCommentLog()
    const row = screen.getByTestId('comment-log-item-99')
    const body = within(row).getByTestId('comment-body')
    expect(body.innerHTML).toContain('<strong>bold</strong>')
    expect(body.innerHTML).not.toContain('<script')
    expect((window as Window & { __pwned?: boolean }).__pwned).toBeUndefined()
  })

  it('renders consecutive comments from the same entity without reordering them', () => {
    mockHook.mockReturnValue({
      ...baseHookState(),
      data: {
        comments: [
          sampleComment({
            internalCommentId: 1,
            entityType: 'initiativeAgreement',
            entityId: 77,
            comment: '<p>First IA comment</p>'
          }),
          sampleComment({
            internalCommentId: 2,
            entityType: 'initiativeAgreement',
            entityId: 77,
            comment: '<p>Second IA comment</p>'
          }),
          sampleComment({
            internalCommentId: 3,
            entityType: 'Transfer',
            entityId: 88,
            comment: '<p>Transfer comment</p>'
          })
        ],
        pagination: { page: 1, size: 25, total: 3, totalPages: 1 }
      }
    })

    renderCommentLog()

    const rows = screen.getAllByTestId('comment-log-row')
    expect(rows).toHaveLength(3)
    expect(rows[0]).toHaveTextContent('First IA comment')
    expect(rows[1]).toHaveTextContent('Second IA comment')
    expect(rows[2]).toHaveTextContent('Transfer comment')
  })

  it('shows the Internal badge for government callers', () => {
    mockHook.mockReturnValue({
      ...baseHookState(),
      data: {
        comments: [sampleComment()],
        pagination: { page: 1, size: 25, total: 1, totalPages: 1 }
      }
    })
    renderCommentLog()
    expect(screen.getByTestId('comment-internal-badge')).toBeInTheDocument()
    const row = screen.getByTestId('comment-log-row')
    expect(row).not.toHaveTextContent('LCFS Org 1')
    expect(within(row).getByRole('link', { name: 'CR #10' })).toHaveAttribute(
      'href',
      '/compliance-reporting/2024/10'
    )
    expect(row.querySelector('time')?.parentElement).toHaveTextContent(
      /^Guy Analyst, .+ - CR #10$/
    )
    expect(within(row).getByTestId('comment-body')).toHaveTextContent(
      'Hello world'
    )
  })

  it('hides the Internal badge for BCeID callers', () => {
    mockUser.mockReturnValue({
      data: {
        organization: { organizationId: 123 },
        roles: [{ name: roles.supplier }, { name: roles.compliance_reporting }]
      },
      hasRoles: () => false
    })
    mockHook.mockReturnValue({
      ...baseHookState(),
      data: {
        comments: [sampleComment({ visibility: 'Internal' })],
        pagination: { page: 1, size: 25, total: 1, totalPages: 1 }
      }
    })
    renderCommentLog()
    expect(
      screen.queryByTestId('comment-internal-badge')
    ).not.toBeInTheDocument()
    const row = screen.getByTestId('comment-log-row')
    expect(row).not.toHaveTextContent('LCFS Org 1')
    expect(within(row).getByRole('link', { name: 'CR #10' })).toHaveAttribute(
      'href',
      '/compliance-reporting/2024/10'
    )
    expect(row.querySelector('time')?.parentElement).toHaveTextContent(
      /^Guy Analyst, .+ - CR #10$/
    )
    expect(within(row).getByTestId('comment-body')).toHaveTextContent(
      'Hello world'
    )
  })

  it('renders an edited indicator when update_date differs from create_date', () => {
    mockHook.mockReturnValue({
      ...baseHookState(),
      data: {
        comments: [
          sampleComment({
            createDate: '2025-03-27T10:40:54Z',
            updateDate: '2025-04-09T11:56:59Z'
          })
        ],
        pagination: { page: 1, size: 25, total: 1, totalPages: 1 }
      }
    })
    renderCommentLog()
    expect(screen.getByTestId('comment-edited-indicator')).toBeInTheDocument()
  })

  it('renders pagination when totalPages > 1 and changing page calls setFilters', () => {
    const setFilters = vi.fn()
    mockHook.mockReturnValue({
      ...baseHookState(),
      setFilters,
      data: {
        comments: [sampleComment()],
        pagination: { page: 1, size: 25, total: 50, totalPages: 2 }
      }
    })
    renderCommentLog()
    const pagination = screen.getByTestId('comment-log-pagination')
    fireEvent.click(
      within(pagination).getByRole('button', { name: 'Go to page 2' })
    )
    expect(setFilters).toHaveBeenCalledWith({ page: 2 })
  })
})
