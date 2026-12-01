import type {
  CSSProperties,
  HTMLAttributes,
  MouseEventHandler,
  ReactNode
} from 'react'
import { test } from '@/tests/utils/fixtures'
import 'react'
import { screen, fireEvent } from '@testing-library/react'
import { vi, describe, expect, beforeEach } from 'vite-plus/test'
import { CIApplicationCard } from '../CIApplicationCard'
import { useNavigate } from 'react-router-dom'
import { ROUTES } from '@/routes/routes'
import { FILTER_KEYS } from '@/constants/common'
import { CI_APPLICATION_STATUSES } from '@/constants/statuses'

const dashboardMocks = vi.hoisted(() => ({
  useCIApplicationCounts: vi.fn<
    () => {
      data: unknown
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

// Mock dependencies
vi.mock('@/hooks/useDashboard', () => dashboardMocks)
vi.mock('react-router-dom', () => ({
  ...vi.importActual('react-router-dom'),
  useNavigate: vi.fn()
}))

// Mock components
vi.mock('@/components/BCWidgetCard/BCWidgetCard', () => ({
  __esModule: true,
  default: ({ title, content }: MockComponentProps) => (
    <div data-testid="bc-widget-card">
      <div data-testid="widget-title">{title}</div>
      <div data-testid="widget-content">{content}</div>
    </div>
  )
}))

vi.mock('@/components/Loading', () => ({
  __esModule: true,
  default: ({ message }: MockComponentProps) => (
    <div data-testid="loading">{message}</div>
  )
}))

describe('CIApplicationCard Component', () => {
  const mockNavigate = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useNavigate).mockReturnValue(mockNavigate)

    // Mock sessionStorage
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

  test('renders loading state correctly', ({ render, query, theme, i18n }) => {
    dashboardMocks.useCIApplicationCounts.mockReturnValue({
      data: null,
      isLoading: true
    })

    render(<CIApplicationCard />, [query, theme, i18n])

    const loadingElement = screen.getByText(/Loading.*card/, { exact: false })
    expect(loadingElement).toBeInTheDocument()
  })

  test('renders with counts data', ({ render, query, theme, i18n }) => {
    dashboardMocks.useCIApplicationCounts.mockReturnValue({
      data: { inProgress: 17 },
      isLoading: false
    })

    render(<CIApplicationCard />, [query, theme, i18n])

    expect(screen.getByText('CI Applications')).toBeInTheDocument()
    expect(screen.getByText('17')).toBeInTheDocument()
    expect(screen.getByText(/There are/)).toBeInTheDocument()
    expect(
      screen.getByText(/CI Application\(s\) in progress/)
    ).toBeInTheDocument()
  })

  test('navigates to CI applications page on link click with correct filter', ({
    render,
    query,
    theme,
    i18n
  }) => {
    dashboardMocks.useCIApplicationCounts.mockReturnValue({
      data: { inProgress: 17 },
      isLoading: false
    })

    render(<CIApplicationCard />, [query, theme, i18n])

    // Find and click the link
    const link = screen.getByText(/CI Application\(s\) in progress/)
    fireEvent.click(link)

    // Check that sessionStorage was updated with the correct filter
    const expectedFilter = {
      status: {
        filterType: 'set',
        type: 'set',
        filter: [
          CI_APPLICATION_STATUSES.SUBMITTED,
          CI_APPLICATION_STATUSES.RECOMMENDED
        ]
      }
    }

    expect(window.sessionStorage.setItem).toHaveBeenCalledWith(
      FILTER_KEYS.CI_APPLICATIONS_GRID,
      JSON.stringify(expectedFilter)
    )
    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.CI_APPLICATIONS.LIST)
  })

  test('handles zero counts correctly', ({ render, query, theme, i18n }) => {
    dashboardMocks.useCIApplicationCounts.mockReturnValue({
      data: { inProgress: 0 },
      isLoading: false
    })

    render(<CIApplicationCard />, [query, theme, i18n])

    expect(screen.getByText('0')).toBeInTheDocument()
  })
})
