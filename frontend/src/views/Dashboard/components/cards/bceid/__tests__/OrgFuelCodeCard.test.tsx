import 'react'
import { screen, fireEvent } from '@testing-library/react'
import { vi, describe, expect, beforeEach, afterAll } from 'vite-plus/test'
import OrgFuelCodeCard from '../OrgFuelCodeCard'
import { test } from '@/tests/utils/fixtures'
import { useNavigate } from 'react-router-dom'
import { ROUTES } from '@/routes/routes'
import { CONFIG } from '@/constants/config'

// Mock dependencies
type MockProps = {
  children?: React.ReactNode
  title?: string
  content?: React.ReactNode
  message?: React.ReactNode
  onClick?: React.MouseEventHandler<HTMLButtonElement>
  style?: React.CSSProperties
  sx?: object
  icon?: { iconName?: string }
  color?: string
  gutterBottom?: boolean
  component?: string
  'aria-hidden'?: boolean
  [key: string]: unknown
}
type MockButtonProps = {
  children?: React.ReactNode
  onClick?: React.MouseEventHandler<HTMLButtonElement>
}

type FuelCodeCounts = { draft?: number; submitted?: number }
type QueryResult<T> = { data?: T | null; isLoading?: boolean }
const mockUseOrgFuelCodeCounts = vi.hoisted(() =>
  vi.fn<() => QueryResult<FuelCodeCounts>>()
)

vi.mock('@/hooks/useDashboard', () => ({
  useOrgFuelCodeCounts: mockUseOrgFuelCodeCounts
}))
vi.mock('react-router-dom', () => ({
  ...vi.importActual('react-router-dom'),
  useNavigate: vi.fn()
}))
vi.mock('@/utils/withRole', () => ({
  __esModule: true,
  default: (Component: React.ComponentType) => Component
}))

// Mock components
vi.mock('@/components/BCWidgetCard/BCWidgetCard', () => ({
  __esModule: true,
  default: ({ title, content, ...props }: MockProps) => (
    <div data-test="bc-widget-card" {...(props as React.ComponentProps<'div'>)}>
      <div data-test="widget-title">{title}</div>
      <div data-test="widget-content">{content}</div>
    </div>
  )
}))

vi.mock('@/components/BCTypography', () => ({
  __esModule: true,
  default: ({ children, ...props }: MockProps) => (
    <div data-test="bc-typography" {...(props as React.ComponentProps<'div'>)}>
      {children}
    </div>
  )
}))

vi.mock('@/components/Loading', () => ({
  __esModule: true,
  default: ({ message }: MockProps) => <div data-test="loading">{message}</div>
}))

vi.mock('@mui/material/Stack', () => ({
  default: ({ children, ...props }: MockProps) => (
    <div data-test="stack" {...(props as React.ComponentProps<'div'>)}>
      {children}
    </div>
  )
}))

vi.mock('@mui/material/List', () => ({
  default: ({ children, ...props }: MockProps) => (
    <div data-test="list" {...(props as React.ComponentProps<'div'>)}>
      {children}
    </div>
  )
}))

vi.mock('@mui/material/ListItemButton', () => ({
  default: ({ children, onClick }: MockButtonProps) => (
    <button data-test="list-item-button" onClick={onClick}>
      {children}
    </button>
  )
}))

describe('OrgFuelCodeCard Component', () => {
  const mockNavigate = vi.fn()
  const originalCiApplicationsFlag = CONFIG.feature_flags.ciApplications

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useNavigate).mockReturnValue(mockNavigate)
    // The card is gated behind the CI applications feature flag; enable it so
    // the content tests below exercise the rendered card. The gating itself is
    // covered by the "Feature flag gating" block.
    CONFIG.feature_flags.ciApplications = true
  })

  afterAll(() => {
    CONFIG.feature_flags.ciApplications = originalCiApplicationsFlag
  })

  describe('Feature flag gating', () => {
    test('renders nothing when the CI applications feature flag is off', ({
      render,
      query,
      i18n
    }) => {
      CONFIG.feature_flags.ciApplications = false
      mockUseOrgFuelCodeCounts.mockReturnValue({
        data: { draft: 1, submitted: 0 },
        isLoading: false
      })

      render(<OrgFuelCodeCard />, [query, i18n])

      expect(screen.queryByText('Fuel codes')).not.toBeInTheDocument()
    })
  })

  describe('Loading state', () => {
    test('renders loading message and title while loading', ({
      render,
      query,
      i18n
    }) => {
      mockUseOrgFuelCodeCounts.mockReturnValue({
        data: null,
        isLoading: true
      })

      render(<OrgFuelCodeCard />, [query, i18n])

      expect(screen.getByTestId('loading')).toBeInTheDocument()
      expect(screen.getByText(/Loading fuel codes card/)).toBeInTheDocument()
      expect(screen.getByText('Fuel codes')).toBeInTheDocument()
    })
  })

  describe('With applications', () => {
    test('shows both counts and the "There are:" header', ({
      render,
      query,
      i18n
    }) => {
      mockUseOrgFuelCodeCounts.mockReturnValue({
        data: { draft: 2, submitted: 3 },
        isLoading: false
      })

      render(<OrgFuelCodeCard />, [query, i18n])

      expect(screen.getByText(/There are:/)).toBeInTheDocument()
      expect(screen.getByText('2')).toBeInTheDocument()
      expect(screen.getByText('3')).toBeInTheDocument()
      expect(
        screen.getByText(/Carbon intensity application\(s\) in draft/)
      ).toBeInTheDocument()
      expect(
        screen.getByText(
          /Carbon intensity application\(s\) submitted for government review/
        )
      ).toBeInTheDocument()
    })

    test('hides the draft link when draft is 0 but shows submitted', ({
      render,
      query,
      i18n
    }) => {
      mockUseOrgFuelCodeCounts.mockReturnValue({
        data: { draft: 0, submitted: 1 },
        isLoading: false
      })

      render(<OrgFuelCodeCard />, [query, i18n])

      expect(
        screen.queryByText(/Carbon intensity application\(s\) in draft/)
      ).not.toBeInTheDocument()
      expect(
        screen.getByText(
          /Carbon intensity application\(s\) submitted for government review/
        )
      ).toBeInTheDocument()
    })

    test('navigates to the CI applications list from the draft count link', ({
      render,
      query,
      i18n
    }) => {
      mockUseOrgFuelCodeCounts.mockReturnValue({
        data: { draft: 2, submitted: 0 },
        isLoading: false
      })

      render(<OrgFuelCodeCard />, [query, i18n])

      fireEvent.click(
        screen.getByText(/Carbon intensity application\(s\) in draft/)
      )
      expect(mockNavigate).toHaveBeenCalledWith(ROUTES.CI_APPLICATIONS.LIST)
    })
  })

  describe('Empty state', () => {
    test.for([{ draft: 0, submitted: 0 }, undefined, null, {}])(
      'shows the no-applications message when there is nothing in progress (%o)',
      (data, { render, query, i18n }) => {
        mockUseOrgFuelCodeCounts.mockReturnValue({
          data,
          isLoading: false
        })

        render(<OrgFuelCodeCard />, [query, i18n])

        expect(
          screen.getByText(
            /There are no carbon intensity applications in progress./
          )
        ).toBeInTheDocument()
        expect(screen.queryByText(/There are:/)).not.toBeInTheDocument()
      }
    )
  })

  describe('Action links (always present)', () => {
    beforeEach(() => {
      mockUseOrgFuelCodeCounts.mockReturnValue({
        data: { draft: 0, submitted: 0 },
        isLoading: false
      })
    })

    test('navigates to the CI applications list via "View all"', ({
      render,
      query,
      i18n
    }) => {
      render(<OrgFuelCodeCard />, [query, i18n])
      fireEvent.click(
        screen.getByText(/View all carbon intensity applications/)
      )
      expect(mockNavigate).toHaveBeenCalledWith(ROUTES.CI_APPLICATIONS.LIST)
    })

    test('navigates to the add page via "Start a new application"', ({
      render,
      query,
      i18n
    }) => {
      render(<OrgFuelCodeCard />, [query, i18n])
      fireEvent.click(screen.getByText(/Start a new application/))
      expect(mockNavigate).toHaveBeenCalledWith(ROUTES.CI_APPLICATIONS.ADD)
    })
  })

  describe('Hooks and card props', () => {
    test('calls the counts hook and renders the widget title', ({
      render,
      query,
      i18n
    }) => {
      mockUseOrgFuelCodeCounts.mockReturnValue({
        data: { draft: 1, submitted: 0 },
        isLoading: false
      })

      render(<OrgFuelCodeCard />, [query, i18n])

      expect(mockUseOrgFuelCodeCounts).toHaveBeenCalled()
      expect(useNavigate).toHaveBeenCalled()
      expect(screen.getByTestId('widget-title')).toHaveTextContent('Fuel codes')
    })
  })
})
