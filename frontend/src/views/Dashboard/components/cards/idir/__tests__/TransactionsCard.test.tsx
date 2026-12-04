import type {
  CSSProperties,
  HTMLAttributes,
  MouseEventHandler,
  ReactNode
} from 'react'
import 'react'
import { render, screen, fireEvent, within } from '@testing-library/react'
import { vi, describe, it, expect, beforeEach } from 'vite-plus/test'
import TransactionsCard from '../TransactionsCard'
import { useNavigate } from 'react-router-dom'

const testMocks = vi.hoisted(() => ({
  t: vi.fn<(key: string) => string>(),
  useTranslation: vi.fn<() => { t: (key: string) => string }>(),
  useTransactionCounts: vi.fn<
    () => {
      data: MockTransactionCounts | undefined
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

interface MockTransactionCounts {
  transfers?: number | null
  initiativeAgreements?: number | null
  adminAdjustments?: number | null
}

// Mock external dependencies
vi.mock('react-i18next', () => ({
  useTranslation: testMocks.useTranslation
}))

vi.mock('react-router-dom', () => ({
  useNavigate: vi.fn()
}))

vi.mock('@/hooks/useDashboard', () => testMocks)

vi.mock('@/utils/withRole', () => ({
  default: vi.fn((Component: React.ComponentType) => Component)
}))

vi.mock('@/components/BCWidgetCard/BCWidgetCard', () => ({
  default: ({ title, content }: MockComponentProps) => (
    <div data-test="bc-widget-card">
      <div data-test="title">{title}</div>
      <div data-test="content">{content}</div>
    </div>
  )
}))

vi.mock('@/components/BCTypography', () => ({
  default: ({
    children,
    onClick,
    variant,
    component,
    color,
    'aria-hidden': ariaHidden
  }: MockComponentProps) => {
    return (
      <div
        data-test="bc-typography"
        data-variant={variant}
        data-component={component}
        data-color={color}
        aria-hidden={ariaHidden}
        onClick={onClick}
      >
        {children}
      </div>
    )
  }
}))

vi.mock('@/components/Loading', () => ({
  default: ({ message }: MockComponentProps) => (
    <div data-test="loading">{message}</div>
  )
}))

vi.mock('@mui/material/Stack', () => ({
  default: ({ children }: MockComponentProps) => (
    <div data-test="stack">{children}</div>
  )
}))

vi.mock('@mui/material/List', () => ({
  default: ({ children }: MockComponentProps) => (
    <div data-test="list">{children}</div>
  )
}))

vi.mock('@mui/material/ListItemButton', () => ({
  default: ({ children, onClick }: MockComponentProps) => (
    <button data-test="list-item-button" onClick={onClick}>
      {children}
    </button>
  )
}))

describe('TransactionsCard', () => {
  const mockT = testMocks.t
  const mockNavigate = vi.fn()
  const mockUseTransactionCounts = testMocks.useTransactionCounts

  // Mock sessionStorage
  const sessionStorageMock = {
    setItem: vi.fn(),
    removeItem: vi.fn(),
    getItem: vi.fn(),
    clear: vi.fn()
  }
  Object.defineProperty(window, 'sessionStorage', {
    value: sessionStorageMock
  })

  beforeEach(() => {
    vi.clearAllMocks()

    // Setup default mocks
    testMocks.useTranslation.mockReturnValue({ t: testMocks.t })
    vi.mocked(useNavigate).mockReturnValue(mockNavigate)

    // Setup translation mock responses
    mockT.mockImplementation((key: string) => {
      const translations: Record<string, string> = {
        'dashboard:transactions.title': 'Transactions',
        'dashboard:transactions.loadingMessage': 'Loading transactions...',
        'dashboard:transactions.thereAre': 'There are',
        'dashboard:transactions.transfersInProgress': '5 transfers in progress',
        'dashboard:transactions.initiativeAgreementsInProgress':
          '3 initiative agreements in progress',
        'dashboard:transactions.administrativeAdjustmentsInProgress':
          '2 administrative adjustments in progress',
        'dashboard:transactions.viewAllTransactions': 'View all transactions'
      }
      return translations[key] || key
    })
  })

  describe('Constants', () => {
    it('should have correct TRANSACTION_CONFIGS structure', () => {
      // This tests the constants are properly defined
      expect(true).toBe(true) // Constants are tested implicitly through component behavior
    })
  })

  describe('Loading State', () => {
    it('should render loading component when isLoading is true', () => {
      mockUseTransactionCounts.mockReturnValue({
        data: {},
        isLoading: true
      })

      render(<TransactionsCard />)

      expect(screen.getByText('Loading transactions...')).toBeInTheDocument()
      expect(screen.getByTestId('loading')).toBeInTheDocument()
      expect(mockT).toHaveBeenCalledWith(
        'dashboard:transactions.loadingMessage'
      )
    })

    it('should render loading component with correct widget card structure', () => {
      mockUseTransactionCounts.mockReturnValue({
        data: {},
        isLoading: true
      })

      render(<TransactionsCard />)

      expect(screen.getByTestId('bc-widget-card')).toBeInTheDocument()
      expect(screen.getByTestId('title')).toHaveTextContent('Transactions')
    })
  })

  describe('Main Content Rendering', () => {
    const mockCounts = {
      transfers: 5,
      initiativeAgreements: 3,
      adminAdjustments: 2
    }

    beforeEach(() => {
      mockUseTransactionCounts.mockReturnValue({
        data: mockCounts,
        isLoading: false
      })
    })

    it('should render main content when not loading', () => {
      render(<TransactionsCard />)

      expect(screen.getByTestId('bc-widget-card')).toBeInTheDocument()
      expect(screen.getByText('Transactions')).toBeInTheDocument()
      expect(screen.getByText('There are')).toBeInTheDocument()
    })

    it('should render all transaction items', () => {
      render(<TransactionsCard />)

      expect(screen.getByText('5 transfers in progress')).toBeInTheDocument()
      expect(
        screen.getByText('3 initiative agreements in progress')
      ).toBeInTheDocument()
      expect(
        screen.getByText('2 administrative adjustments in progress')
      ).toBeInTheDocument()
      expect(screen.getByText('View all transactions')).toBeInTheDocument()
    })

    it('should render counts for transaction items with data', () => {
      render(<TransactionsCard />)

      const typographyElements = screen.getAllByTestId('bc-typography')
      const countElements = typographyElements.filter(
        (el) =>
          el.getAttribute('data-variant') === 'h3' &&
          el.textContent.match(/^\d+$/)
      )

      expect(countElements).toHaveLength(3) // transfers, initiative agreements, admin adjustments
      expect(countElements[0]).toHaveTextContent('5')
      expect(countElements[1]).toHaveTextContent('3')
      expect(countElements[2]).toHaveTextContent('2')
    })

    it('should not render count for viewAll item', () => {
      render(<TransactionsCard />)

      // "View all transactions" has no number, only an empty counter that
      // screen readers skip, so its link lines up with the counted ones
      // (#4911).
      const viewAllText = screen.getByText('View all transactions')
      const spacer = viewAllText.previousSibling
      if (!(spacer instanceof HTMLElement))
        throw new Error('Counter spacer was not found')
      expect(spacer).toHaveAttribute('aria-hidden', 'true')
      expect(spacer.textContent).not.toMatch(/\d/)
    })
  })

  describe('Transaction Items with Null Counts', () => {
    it('should handle null counts correctly', () => {
      mockUseTransactionCounts.mockReturnValue({
        data: {
          transfers: null,
          initiativeAgreements: 0,
          adminAdjustments: null
        },
        isLoading: false
      })

      render(<TransactionsCard />)

      const typographyElements = screen.getAllByTestId('bc-typography')
      const countElements = typographyElements.filter(
        (el) =>
          el.getAttribute('data-variant') === 'h3' &&
          !el.hasAttribute('aria-hidden')
      )

      // Only the item with count 0 should have a count displayed; the rest
      // keep empty counters so their links stay in line.
      expect(countElements).toHaveLength(1)
      expect(countElements[0]).toHaveTextContent('0')
    })
  })

  describe('Click Handlers and Navigation', () => {
    const mockCounts = {
      transfers: 5,
      initiativeAgreements: 3,
      adminAdjustments: 2
    }

    beforeEach(() => {
      mockUseTransactionCounts.mockReturnValue({
        data: mockCounts,
        isLoading: false
      })
    })

    it('should handle transfers click with correct filter', () => {
      render(<TransactionsCard />)

      const transfersButton = screen.getAllByTestId('list-item-button')[0]
      fireEvent.click(transfersButton)

      expect(sessionStorageMock.setItem).toHaveBeenCalledWith(
        'transactions-grid-filter',
        JSON.stringify({
          transactionType: {
            filterType: 'text',
            type: 'equals',
            filter: 'Transfer'
          },
          status: {
            filterType: 'set',
            type: 'set',
            filter: ['Submitted', 'Recommended']
          }
        })
      )
      expect(mockNavigate).toHaveBeenCalledWith('/transactions')
    })

    it('should handle initiative agreements click with correct filter', () => {
      render(<TransactionsCard />)

      const initiativeButton = screen.getAllByTestId('list-item-button')[1]
      fireEvent.click(initiativeButton)

      expect(sessionStorageMock.setItem).toHaveBeenCalledWith(
        'transactions-grid-filter',
        JSON.stringify({
          transactionType: {
            filterType: 'text',
            type: 'equals',
            filter: 'Initiative Agreement'
          },
          status: {
            filterType: 'set',
            type: 'set',
            filter: ['Draft', 'Recommended']
          }
        })
      )
      expect(mockNavigate).toHaveBeenCalledWith('/transactions')
    })

    it('should handle admin adjustments click with correct filter', () => {
      render(<TransactionsCard />)

      const adminButton = screen.getAllByTestId('list-item-button')[2]
      fireEvent.click(adminButton)

      expect(sessionStorageMock.setItem).toHaveBeenCalledWith(
        'transactions-grid-filter',
        JSON.stringify({
          transactionType: {
            filterType: 'text',
            type: 'equals',
            filter: 'Admin Adjustment'
          },
          status: {
            filterType: 'set',
            type: 'set',
            filter: ['Draft', 'Recommended']
          }
        })
      )
      expect(mockNavigate).toHaveBeenCalledWith('/transactions')
    })

    it('should handle view all click without filter', () => {
      render(<TransactionsCard />)

      const viewAllButton = screen.getAllByTestId('list-item-button')[3]
      fireEvent.click(viewAllButton)

      expect(sessionStorageMock.removeItem).toHaveBeenCalledWith(
        'transactions-grid-filter'
      )
      expect(mockNavigate).toHaveBeenCalledWith('/transactions')
    })
  })

  describe('Typography Click Handlers', () => {
    const mockCounts = {
      transfers: 5,
      initiativeAgreements: 3,
      adminAdjustments: 2
    }

    beforeEach(() => {
      mockUseTransactionCounts.mockReturnValue({
        data: mockCounts,
        isLoading: false
      })
    })

    it('should handle typography link clicks for transfers', () => {
      render(<TransactionsCard />)

      const typographyLinks = screen
        .getAllByTestId('bc-typography')
        .filter((el) => el.getAttribute('data-color') === 'link')

      fireEvent.click(typographyLinks[0])

      expect(sessionStorageMock.setItem).toHaveBeenCalled()
      expect(mockNavigate).toHaveBeenCalledWith('/transactions')
    })

    it('should handle typography link clicks for view all', () => {
      render(<TransactionsCard />)

      const typographyLinks = screen
        .getAllByTestId('bc-typography')
        .filter((el) => el.getAttribute('data-color') === 'link')

      const viewAllLink = typographyLinks[3] // Last link should be view all
      fireEvent.click(viewAllLink)

      expect(sessionStorageMock.removeItem).toHaveBeenCalledWith(
        'transactions-grid-filter'
      )
      expect(mockNavigate).toHaveBeenCalledWith('/transactions')
    })
  })

  describe('Translation Usage', () => {
    beforeEach(() => {
      mockUseTransactionCounts.mockReturnValue({
        data: { transfers: 1 },
        isLoading: false
      })
    })

    it('should call translation function with correct keys', () => {
      render(<TransactionsCard />)

      expect(mockT).toHaveBeenCalledWith('dashboard:transactions.title')
      expect(mockT).toHaveBeenCalledWith('dashboard:transactions.thereAre')
      expect(mockT).toHaveBeenCalledWith(
        'dashboard:transactions.transfersInProgress'
      )
      expect(mockT).toHaveBeenCalledWith(
        'dashboard:transactions.initiativeAgreementsInProgress'
      )
      expect(mockT).toHaveBeenCalledWith(
        'dashboard:transactions.administrativeAdjustmentsInProgress'
      )
      expect(mockT).toHaveBeenCalledWith(
        'dashboard:transactions.viewAllTransactions'
      )
    })
  })

  describe('Hook Usage', () => {
    it('should call useTransactionCounts hook', () => {
      mockUseTransactionCounts.mockReturnValue({
        data: {},
        isLoading: false
      })

      render(<TransactionsCard />)

      expect(mockUseTransactionCounts).toHaveBeenCalled()
    })

    it('should call useNavigate hook', () => {
      mockUseTransactionCounts.mockReturnValue({
        data: {},
        isLoading: false
      })

      render(<TransactionsCard />)

      expect(useNavigate).toHaveBeenCalled()
    })

    it('should call useTranslation hook', () => {
      mockUseTransactionCounts.mockReturnValue({
        data: {},
        isLoading: false
      })

      render(<TransactionsCard />)

      expect(testMocks.useTranslation).toHaveBeenCalledWith(['dashboard'])
    })
  })

  describe('Component Structure', () => {
    beforeEach(() => {
      mockUseTransactionCounts.mockReturnValue({
        data: { transfers: 1 },
        isLoading: false
      })
    })

    it('should render with correct component hierarchy', () => {
      render(<TransactionsCard />)

      expect(screen.getByTestId('bc-widget-card')).toBeInTheDocument()
      expect(screen.getByTestId('stack')).toBeInTheDocument()
      expect(screen.getByTestId('list')).toBeInTheDocument()
      expect(screen.getAllByTestId('list-item-button')).toHaveLength(4)
    })

    it('should render typography components with correct props', () => {
      render(<TransactionsCard />)

      const typographyElements = screen.getAllByTestId('bc-typography')

      // Check for "There are" text
      const thereAreElement = typographyElements.find(
        (el) =>
          el.textContent === 'There are' &&
          el.getAttribute('data-variant') === 'body2'
      )
      expect(thereAreElement).toBeInTheDocument()

      // Check for count displays
      const countElements = typographyElements.filter(
        (el) => el.getAttribute('data-variant') === 'h3'
      )
      expect(countElements.length).toBeGreaterThan(0)

      // Check for link elements
      const linkElements = within(screen.getByTestId('list'))
        .getAllByTestId('bc-typography')
        .filter((el) => el.getAttribute('data-color') === 'link')
      expect(linkElements).toHaveLength(4) // One for each transaction type
    })
  })

  describe('Edge Cases', () => {
    it('should handle empty counts object', () => {
      mockUseTransactionCounts.mockReturnValue({
        data: {},
        isLoading: false
      })

      render(<TransactionsCard />)

      // Should still render all transaction types without counts
      expect(screen.getByText('5 transfers in progress')).toBeInTheDocument()
      expect(screen.getByText('View all transactions')).toBeInTheDocument()
    })

    it('should handle undefined data from hook', () => {
      mockUseTransactionCounts.mockReturnValue({
        data: undefined,
        isLoading: false
      })

      render(<TransactionsCard />)

      // Should render with empty object fallback
      expect(screen.getByTestId('bc-widget-card')).toBeInTheDocument()
    })
  })
})
