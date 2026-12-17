import { render, screen, fireEvent } from '@testing-library/react'
import { vi } from 'vite-plus/test'
import OrgTransactionsCard from '../OrgTransactionsCard'

// Mock all hooks
type MockProps = {
  children?: React.ReactNode
  title?: string
  content?: React.ReactNode
  message?: React.ReactNode
  onClick?: React.MouseEventHandler<HTMLDivElement>
  style?: React.CSSProperties
  sx?: object
  icon?: { iconName?: string }
  color?: string
  gutterBottom?: boolean
  component?: string
  'aria-hidden'?: boolean
  [key: string]: unknown
}

type OrganizationQuery = {
  data?: { name?: string } | null
  isLoading?: boolean
}
type TransactionCounts = { transfers?: number }
type QueryResult<T> = { data?: T | null; isLoading?: boolean }
const mockUseOrganization = vi.hoisted(() => vi.fn<() => OrganizationQuery>())
const mockUseOrgTransactionCounts = vi.hoisted(() =>
  vi.fn<() => QueryResult<TransactionCounts>>()
)
vi.mock('@/hooks/useOrganization', () => ({
  useOrganization: mockUseOrganization
}))
vi.mock('@/hooks/useDashboard', () => ({
  useOrgTransactionCounts: mockUseOrgTransactionCounts
}))

const mockUseCurrentUser = vi.hoisted(() => vi.fn())
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: mockUseCurrentUser
}))

// Mock react-i18next
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, options?: { name?: string }) => {
      const translations: Record<string, string> = {
        'dashboard:orgTransactions.title': 'Organization Transactions',
        'dashboard:orgTransactions.loadingMessage': 'Loading transactions...',
        'dashboard:orgTransactions.orgHas': `${options?.name || 'Organization'} has`,
        'dashboard:orgTransactions.transfersInProgress':
          'transfers in progress',
        'dashboard:orgTransactions.organizationsRegistered':
          'Credit trading market',
        'dashboard:orgTransactions.startNewTransfer': 'Start new transfer'
      }
      return translations[key] || key
    }
  })
}))

// Mock react-router-dom
const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => ({
  ...(await vi.importActual('react-router-dom')),
  useNavigate: () => mockNavigate
}))

// Mock Material-UI components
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
  default: ({ children, onClick, ...props }: MockProps) => (
    <div
      data-test="list-item-button"
      onClick={onClick}
      {...(props as React.ComponentProps<'div'>)}
    >
      {children}
    </div>
  )
}))

// Mock custom components
vi.mock('@/components/BCWidgetCard/BCWidgetCard', () => ({
  default: ({ title, content, ...props }: MockProps) => (
    <div data-test="bc-widget-card" {...(props as React.ComponentProps<'div'>)}>
      <div data-test="widget-title">{title}</div>
      <div data-test="widget-content">{content}</div>
    </div>
  )
}))

vi.mock('@/components/BCTypography', () => ({
  default: ({ children, onClick, title, ...props }: MockProps) => (
    <div
      data-test="bc-typography"
      onClick={onClick}
      title={title}
      {...(props as React.ComponentProps<'div'>)}
    >
      {children}
    </div>
  )
}))

vi.mock('@/components/Loading', () => ({
  default: ({ message }: MockProps) => <div data-test="loading">{message}</div>
}))

// Mock FontAwesome
// Mock withRole HOC
vi.mock('@/utils/withRole', () => ({
  default: (Component: React.ComponentType) => Component
}))

// Mock constants
vi.mock('@/constants/common', () => ({
  FILTER_KEYS: {
    TRANSACTIONS_GRID: 'transactions_grid'
  }
}))

vi.mock('@/constants/statuses', () => ({
  ORGANIZATION_STATUSES: {
    REGISTERED: 'Registered'
  },
  TRANSFER_STATUSES: {
    SENT: 'sent',
    SUBMITTED: 'submitted',
    RECOMMENDED: 'recommended'
  },
  TRANSACTION_TYPES: {
    TRANSFER: 'transfer'
  }
}))

// Mock global objects
const mockSetItem = vi.fn()
Object.defineProperty(window, 'sessionStorage', {
  value: {
    setItem: mockSetItem
  },
  writable: true
})

describe('OrgTransactionsCard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockNavigate.mockClear()
    mockUseCurrentUser.mockReturnValue({
      data: {
        roles: [{ name: 'Supplier' }, { name: 'Transfer' }],
        organization: { orgStatus: { status: 'Registered' } }
      }
    })
    mockSetItem.mockClear()
  })

  describe('CountDisplay component', () => {
    it('shows count when count is provided', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 5 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getByText('5')).toBeInTheDocument()
    })

    it('shows 0 when count is 0', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 0 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getAllByText('0')).toHaveLength(1)
    })

    it('shows 0 when count is null', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getAllByText('0')).toHaveLength(1)
    })
  })

  describe('Loading state', () => {
    it('displays loading state when data is loading', () => {
      mockUseOrganization.mockReturnValue({
        data: null
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: null,
        isLoading: true
      })

      render(<OrgTransactionsCard />)

      expect(screen.getByText('Loading transactions...')).toBeInTheDocument()
    })
  })

  describe('Loaded state', () => {
    it('displays organization name and transactions', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Organization' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 3 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getByText('Test Organization has')).toBeInTheDocument()
      expect(screen.getByText('transfers in progress')).toBeInTheDocument()
      expect(screen.getByText('3')).toBeInTheDocument()
    })

    it('displays card title', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 1 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getByText('Organization Transactions')).toBeInTheDocument()
    })
  })

  describe('handleNavigation function', () => {
    it('sets sessionStorage and navigates when handleNavigation is called', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 2 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      const transfersButton = screen.getAllByTestId('list-item-button')[0]
      fireEvent.click(transfersButton)

      expect(window.sessionStorage.setItem).toHaveBeenCalledWith(
        'transactions_grid',
        JSON.stringify({
          status: {
            filterType: 'set',
            type: 'set',
            filter: ['sent', 'submitted', 'recommended']
          },
          transactionType: {
            filterType: 'text',
            type: 'equals',
            filter: 'transfer'
          }
        })
      )
      expect(mockNavigate).toHaveBeenCalledWith('/transactions')
    })
  })

  describe('credit trading market link', () => {
    it('navigates to credit trading market tab within the app', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 1 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      const creditMarketButton = screen.getAllByTestId('list-item-button')[1]
      fireEvent.click(creditMarketButton)

      expect(mockNavigate).toHaveBeenCalledWith(
        '/transactions/credit-trading-market'
      )
    })
  })

  describe('credit trading market access', () => {
    const setup = () => {
      mockUseOrganization.mockReturnValue({ data: { name: 'Test Org' } })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 1 },
        isLoading: false
      })
      render(<OrgTransactionsCard />)
    }

    it('hides the link for an unregistered Transfer user but keeps transfers actions', () => {
      mockUseCurrentUser.mockReturnValue({
        data: {
          roles: [{ name: 'Supplier' }, { name: 'Transfer' }],
          organization: { orgStatus: { status: 'Unregistered' } }
        }
      })
      setup()

      expect(
        screen.queryByText('Credit trading market')
      ).not.toBeInTheDocument()
      expect(screen.getByText('transfers in progress')).toBeInTheDocument()
      expect(screen.getByText('Start new transfer')).toBeInTheDocument()
    })

    it('shows the link for an eligible registered user', () => {
      mockUseCurrentUser.mockReturnValue({
        data: {
          roles: [{ name: 'Supplier' }, { name: 'Transfer' }],
          organization: { orgStatus: { status: 'Registered' } }
        }
      })
      setup()

      expect(screen.getByText('Credit trading market')).toBeInTheDocument()
    })
  })

  describe('Link interactions', () => {
    it('handles transfers in progress link click', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 4 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      const transfersLink = screen.getAllByTestId('list-item-button')[0]
      fireEvent.click(transfersLink)

      expect(mockNavigate).toHaveBeenCalledWith('/transactions')
    })

    it('displays credit trading market link text', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 1 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getByText('Credit trading market')).toBeInTheDocument()
    })

    it('handles start new transfer link click', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 1 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      const newTransferButton = screen.getAllByTestId('list-item-button')[2]
      fireEvent.click(newTransferButton)

      expect(mockNavigate).toHaveBeenCalledWith('/transfers/add')
    })
  })

  describe('renderLinkWithCount function', () => {
    it('renders count and link text', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 7 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getByText('7')).toBeInTheDocument()
      expect(screen.getByText('transfers in progress')).toBeInTheDocument()
      expect(screen.getByText('Credit trading market')).toBeInTheDocument()
      expect(screen.getByText('Start new transfer')).toBeInTheDocument()
    })
  })

  describe('Edge cases', () => {
    it('handles null organization data', () => {
      mockUseOrganization.mockReturnValue({
        data: null
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 2 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getByText('Organization has')).toBeInTheDocument()
    })

    it('handles undefined transfers count', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: undefined },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getAllByText('0')).toHaveLength(1)
    })

    it('handles empty counts data', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: {},
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getAllByText('0')).toHaveLength(1)
    })
  })

  describe('withRole HOC integration', () => {
    it('renders component with role restrictions applied', () => {
      mockUseOrganization.mockReturnValue({
        data: { name: 'Test Org' }
      })
      mockUseOrgTransactionCounts.mockReturnValue({
        data: { transfers: 1 },
        isLoading: false
      })

      render(<OrgTransactionsCard />)

      expect(screen.getByTestId('bc-widget-card')).toBeInTheDocument()
    })
  })
})
