import 'react'
import { screen, fireEvent } from '@testing-library/react'
import { vi, describe, expect, beforeEach, afterEach } from 'vite-plus/test'
import OrgInitiativeAgreementsCard from '../OrgInitiativeAgreementsCard'
import { useNavigate } from 'react-router-dom'
import { ROUTES } from '@/routes/routes'
import { FILTER_KEYS } from '@/constants/common'
import { CONFIG } from '@/constants/config'
import { test } from '@/tests/utils/fixtures'

type AgreementCounts = { underway?: number; completed?: number }
type QueryResult<T> = { data?: T | null; isLoading?: boolean }
const mockUseOrgInitiativeAgreementCounts = vi.hoisted(() =>
  vi.fn<() => QueryResult<AgreementCounts>>()
)

vi.mock('@/hooks/useDashboard', () => ({
  useOrgInitiativeAgreementCounts: mockUseOrgInitiativeAgreementCounts
}))
vi.mock('react-router-dom', async () => ({
  ...(await vi.importActual('react-router-dom')),
  useNavigate: vi.fn()
}))
vi.mock('@/utils/withRole', () => ({
  __esModule: true,
  default: (Component: React.ComponentType) => Component
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

describe('OrgInitiativeAgreementsCard (BCeID, #4893)', () => {
  const navigate = vi.fn()
  let flagWas = false

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(useNavigate).mockReturnValue(navigate)
    flagWas = CONFIG.feature_flags?.initiativeAgreements ?? false
    CONFIG.feature_flags = {
      ...CONFIG.feature_flags,
      initiativeAgreements: true
    }
    sessionStorage.clear()
  })
  afterEach(() => {
    CONFIG.feature_flags = {
      ...CONFIG.feature_flags,
      initiativeAgreements: flagWas
    }
  })

  test("shows the organization's counts as links into the index", ({
    render,
    app
  }) => {
    mockUseOrgInitiativeAgreementCounts.mockReturnValue({
      data: { underway: 3, completed: 1 },
      isLoading: false
    })
    render(<OrgInitiativeAgreementsCard />, app)

    expect(screen.getByTestId('org-ia-underway')).toHaveTextContent('3')
    expect(screen.getByTestId('org-ia-completed')).toHaveTextContent('1')
    expect(screen.queryByTestId('org-ia-none')).not.toBeInTheDocument()
  })

  test('lands on the index already narrowed to the clicked status', ({
    render,
    app
  }) => {
    mockUseOrgInitiativeAgreementCounts.mockReturnValue({
      data: { underway: 3, completed: 0 },
      isLoading: false
    })
    render(<OrgInitiativeAgreementsCard />, app)

    fireEvent.click(screen.getByTestId('org-ia-underway'))

    expect(navigate).toHaveBeenCalledWith(ROUTES.INITIATIVE_AGREEMENTS.LIST)
    expect(
      JSON.parse(
        sessionStorage.getItem(FILTER_KEYS.INITIATIVE_AGREEMENTS_GRID) ?? ''
      )
    ).toEqual({
      'lifecycleStatus.status': {
        filterType: 'text',
        type: 'equals',
        filter: 'Underway'
      }
    })
  })

  test('View all clears any stored status filter', ({ render, app }) => {
    mockUseOrgInitiativeAgreementCounts.mockReturnValue({
      data: { underway: 1, completed: 0 },
      isLoading: false
    })
    sessionStorage.setItem(FILTER_KEYS.INITIATIVE_AGREEMENTS_GRID, '{}')
    render(<OrgInitiativeAgreementsCard />, app)

    fireEvent.click(screen.getByTestId('org-ia-view-all'))

    expect(
      sessionStorage.getItem(FILTER_KEYS.INITIATIVE_AGREEMENTS_GRID)
    ).toBeNull()
    expect(navigate).toHaveBeenCalledWith(ROUTES.INITIATIVE_AGREEMENTS.LIST)
  })

  test('says so when the organization has no agreements, and hides zero counts', ({
    render,
    app
  }) => {
    mockUseOrgInitiativeAgreementCounts.mockReturnValue({
      data: { underway: 0, completed: 0 },
      isLoading: false
    })
    render(<OrgInitiativeAgreementsCard />, app)

    expect(screen.getByTestId('org-ia-none')).toBeInTheDocument()
    expect(screen.queryByTestId('org-ia-underway')).not.toBeInTheDocument()
    expect(screen.getByTestId('org-ia-view-all')).toBeInTheDocument()
  })

  test('renders nothing when the module flag is off', ({ render, app }) => {
    CONFIG.feature_flags = {
      ...CONFIG.feature_flags,
      initiativeAgreements: false
    }
    mockUseOrgInitiativeAgreementCounts.mockReturnValue({
      data: { underway: 3, completed: 1 },
      isLoading: false
    })
    const { container } = render(<OrgInitiativeAgreementsCard />, app)

    expect(container).toBeEmptyDOMElement()
  })
})
