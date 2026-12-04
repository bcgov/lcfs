import type {
  CSSProperties,
  HTMLAttributes,
  MouseEventHandler,
  ReactNode
} from 'react'
import 'react'
import { screen, fireEvent } from '@testing-library/react'
import { vi, describe, expect, beforeEach } from 'vite-plus/test'
import { InitiativeAgreementsCard } from '../InitiativeAgreementsCard'
import { isFeatureEnabled } from '@/constants/config'
import { useNavigate } from 'react-router-dom'
import { ROUTES } from '@/routes/routes'
import { FILTER_KEYS } from '@/constants/common'
import { test } from '@/tests/utils/fixtures'

const dashboardMocks = vi.hoisted(() => ({
  useInitiativeAgreementCounts: vi.fn<
    () => {
      data: { underway?: number; draft?: number } | null | undefined
      isLoading: boolean
    }
  >()
}))

type MockComponentProps = Omit<
  HTMLAttributes<HTMLDivElement>,
  'title' | 'color'
> & {
  title?: ReactNode
  content?: ReactNode
  children?: ReactNode
  component?: string
  color?: string
  icon?: string
  variant?: string
  sx?: CSSProperties
  alignItems?: string
  message?: ReactNode
  onClick?: MouseEventHandler<HTMLButtonElement>
  style?: CSSProperties
  'aria-hidden'?: boolean | 'true' | 'false'
}

vi.mock('@/hooks/useDashboard', () => dashboardMocks)
vi.mock('react-router-dom', () => ({
  ...vi.importActual('react-router-dom'),
  useNavigate: vi.fn()
}))
vi.mock('@/constants/config', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/constants/config')>()
  return { ...actual, isFeatureEnabled: vi.fn() }
})

vi.mock('@/components/BCWidgetCard/BCWidgetCard', () => ({
  __esModule: true,
  default: ({ title, content }: MockComponentProps) => (
    <div data-test="bc-widget-card">
      <div data-test="widget-title">{title}</div>
      <div data-test="widget-content">{content}</div>
    </div>
  )
}))

vi.mock('@/components/Loading', () => ({
  __esModule: true,
  default: ({ message }: MockComponentProps) => (
    <div data-test="loading">{message}</div>
  )
}))

describe('InitiativeAgreementsCard Component', () => {
  const mockNavigate = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useNavigate).mockReturnValue(mockNavigate)
    vi.mocked(isFeatureEnabled).mockReturnValue(true)

    Object.defineProperty(window, 'sessionStorage', {
      value: {
        setItem: vi.fn(),
        getItem: vi.fn(),
        removeItem: vi.fn(),
        clear: vi.fn()
      },
      writable: true
    })
  })

  test('renders the loading state', ({ render, app }) => {
    dashboardMocks.useInitiativeAgreementCounts.mockReturnValue({
      data: null,
      isLoading: true
    })

    render(<InitiativeAgreementsCard />, app)
    expect(screen.getByTestId('loading')).toBeInTheDocument()
  })

  test('renders the lifecycle counts', ({ render, app }) => {
    dashboardMocks.useInitiativeAgreementCounts.mockReturnValue({
      data: { underway: 5 },
      isLoading: false
    })

    render(<InitiativeAgreementsCard />, app)

    expect(screen.getByTestId('widget-title')).toHaveTextContent(
      'Initiative agreements'
    )
    expect(screen.getByText('5')).toBeInTheDocument()
    expect(
      screen.getByText('View all initiative agreement(s)')
    ).toBeInTheDocument()
  })

  test('has no draft counter, since IDIR users do not see drafts', ({
    render,
    app
  }) => {
    dashboardMocks.useInitiativeAgreementCounts.mockReturnValue({
      data: { underway: 5 },
      isLoading: false
    })

    render(<InitiativeAgreementsCard />, app)

    expect(screen.queryByText(/draft/i)).not.toBeInTheDocument()
  })

  test('navigates to the grid pre-filtered to Underway', ({ render, app }) => {
    dashboardMocks.useInitiativeAgreementCounts.mockReturnValue({
      data: { underway: 5 },
      isLoading: false
    })

    render(<InitiativeAgreementsCard />, app)
    fireEvent.click(screen.getByText('Initiative agreement(s) underway'))

    expect(window.sessionStorage.setItem).toHaveBeenCalledWith(
      FILTER_KEYS.INITIATIVE_AGREEMENTS_GRID,
      JSON.stringify({
        'lifecycleStatus.status': {
          filterType: 'text',
          type: 'equals',
          filter: 'Underway'
        }
      })
    )
    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.INITIATIVE_AGREEMENTS.LIST)
  })

  test('clears the stored filter for the view-all link', ({ render, app }) => {
    dashboardMocks.useInitiativeAgreementCounts.mockReturnValue({
      data: { underway: 5 },
      isLoading: false
    })

    render(<InitiativeAgreementsCard />, app)
    fireEvent.click(screen.getByText('View all initiative agreement(s)'))

    expect(window.sessionStorage.removeItem).toHaveBeenCalledWith(
      FILTER_KEYS.INITIATIVE_AGREEMENTS_GRID
    )
    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.INITIATIVE_AGREEMENTS.LIST)
  })

  test('renders nothing when the module flag is off', ({ render, app }) => {
    vi.mocked(isFeatureEnabled).mockReturnValue(false)
    dashboardMocks.useInitiativeAgreementCounts.mockReturnValue({
      data: null,
      isLoading: false
    })

    const { container } = render(<InitiativeAgreementsCard />, app)
    expect(container).toBeEmptyDOMElement()
  })
})
