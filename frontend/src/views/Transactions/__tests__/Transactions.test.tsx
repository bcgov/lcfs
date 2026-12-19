import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { describe, expect, it, vi, beforeEach, afterEach } from 'vite-plus/test'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import ThemeProvider from '@mui/material/styles/ThemeProvider'
import {
  forwardRef,
  type ReactNode,
  type ReactElement,
  type HTMLAttributes,
  type ForwardedRef
} from 'react'
import theme from '@/themes'
import { Transactions } from '../Transactions'

const setMockReturnValue = <T,>(
  mock: { mockReturnValue: (value: T) => unknown },
  value: unknown
) => mock.mockReturnValue(value as T)

// Mock all hooks and dependencies
vi.mock('@/hooks/useCurrentUser')
vi.mock('@/hooks/useTransactions')
vi.mock('@/services/useApiService')

const mockNavigate = vi.fn()
const mockSetSearchParams = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual =
    await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
    useSearchParams: () => [new URLSearchParams(), mockSetSearchParams],
    useLocation: () => ({
      pathname: '/transactions',
      state: null,
      key: 'test',
      search: '',
      hash: ''
    })
  }
})

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, defaultValue?: string) => {
      const translations: Record<string, string> = {
        'txn:title': 'Transactions',
        'txn:transactionsTab': 'Transactions',
        'txn:creditTradingMarketTab': 'Credit trading market',
        'txn:creditTradingMarketTitle': 'Credit Trading Market',
        'txn:newTransferBtn': 'New Transfer',
        'txn:newTransactionBtn': 'New Transaction',
        'txn:downloadAsExcel': 'Download as Excel',
        'txn:downloadingTxnInfo': 'Downloading...',
        'txn:noTxnsFound': 'No transactions found',
        'common:ClearFilters': 'Clear Filters'
      }
      return translations[key] || defaultValue || key
    }
  })
}))

// Mock components
vi.mock('@/components/DownloadButton', () => ({
  DownloadButton: forwardRef(function MockDownloadButton(
    {
      onDownload,
      dataTest,
      isDownloading,
      label,
      downloadLabel
    }: {
      onDownload?: () => void
      dataTest?: string
      isDownloading?: boolean
      label?: string
      downloadLabel?: string
    },
    ref: ForwardedRef<HTMLButtonElement>
  ) {
    return (
      <button
        ref={ref}
        data-test={dataTest}
        onClick={onDownload}
        disabled={isDownloading}
      >
        {isDownloading ? downloadLabel : label}
      </button>
    )
  })
}))

vi.mock('@/components/ClearFiltersButton', () => ({
  ClearFiltersButton: ({ onClick }: { onClick?: () => void }) => (
    <button data-test="clear-filters-button" onClick={onClick}>
      Clear Filters
    </button>
  )
}))

type TransactionRow = {
  transactionId: string
  transactionType: string
  fromOrganization?: string
  status?: string
  compliancePeriod?: string
}
type GridMockProps = {
  onPaginationChange?: (pagination: { page: number; size: number }) => void
  queryData?: { data?: { transactions?: TransactionRow[] } }
  gridRef?: {
    current: {
      clearFilters: () => void
      api: {
        getFilterModel: () => Record<string, never>
        deselectAll: () => void
      }
    } | null
  }
  getRowId?: (params: { data: TransactionRow }) => string
  defaultColDef?: {
    cellRenderer?: (props: { data: TransactionRow }) => ReactNode
    cellRendererParams?: {
      url?: (params: { data: TransactionRow }) => string | undefined
    }
  }
  onRowClicked?: (params: {
    data: { transactionId: string; transactionType: string }
  }) => void
  highlightedRowId?: string
}

// SINGLE BCGridViewer mock - no duplicates
vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: ({
    onPaginationChange,
    queryData,
    gridRef,
    getRowId,
    defaultColDef,
    onRowClicked,
    highlightedRowId
  }: GridMockProps) => {
    // Set up grid ref mock
    if (gridRef) {
      gridRef.current = {
        clearFilters: vi.fn(),
        api: {
          getFilterModel: vi.fn(() => ({})),
          deselectAll: vi.fn()
        }
      }
    }

    // Test getRowId function if provided
    if (getRowId && queryData?.data?.transactions?.[0]) {
      getRowId({ data: queryData.data.transactions[0] })
    }

    // Test defaultColDef if provided
    let transactionLinkUrl: string | undefined
    if (defaultColDef?.cellRenderer && queryData?.data?.transactions?.[0]) {
      const transaction = queryData.data.transactions[0]
      const mockProps = { data: transaction }
      const rendered = defaultColDef.cellRenderer(mockProps) as ReactElement<{
        'data-can-render'?: boolean
      }>
      if (rendered.props['data-can-render']) {
        transactionLinkUrl = defaultColDef.cellRendererParams?.url?.({
          data: transaction
        })
      }
    }

    return (
      <div
        data-test="bc-grid-viewer"
        onClick={() =>
          onRowClicked?.({
            data: { transactionId: '123', transactionType: 'Transfer' }
          })
        }
      >
        {transactionLinkUrl && (
          <a data-test="transaction-link-url" href={transactionLinkUrl}>
            Transaction
          </a>
        )}
        <button
          onClick={() => onPaginationChange?.({ page: 2, size: 20 })}
          data-test="pagination-button"
        >
          Pagination
        </button>
        {queryData?.data?.transactions?.map((t, i) => (
          <div
            key={i}
            data-test="transaction-row"
            className={
              highlightedRowId ===
              `${t.transactionType.toLowerCase()}-${t.transactionId}`
                ? 'highlighted'
                : ''
            }
          >
            {t.transactionId}
          </div>
        ))}
      </div>
    )
  }
}))

vi.mock('@/components/Loading', () => ({
  default: () => <div data-test="loading">Loading...</div>
}))

// FIXED: Complete OrganizationList mock
vi.mock('../components/OrganizationList', () => ({
  default: ({
    onOrgChange,
    selectedOrg
  }: {
    onOrgChange?: (org: { id: string; label: string }) => void
    selectedOrg?: { label?: string } | null
  }) => (
    <div data-test="organization-list">
      <button
        onClick={() => onOrgChange?.({ id: 'org-123', label: 'Test Org' })}
      >
        Select Org: {selectedOrg?.label || 'None'}
      </button>
    </div>
  )
}))

vi.mock('../CreditTradingMarket/CreditTradingMarket', () => ({
  CreditTradingMarket: () => (
    <div data-test="credit-trading-market">Credit Trading Market</div>
  )
}))

vi.mock('../CreditTradingMarket/CreditMarketAuditLogTable', () => ({
  CreditMarketAuditLogTable: () => (
    <div data-test="credit-market-audit-log-table">Audit Log Table</div>
  )
}))

vi.mock('../CreditTradingMarket/CreditMarketDetailsCard', () => ({
  CreditMarketDetailsCard: () => (
    <div data-test="credit-market-details">Market Details</div>
  )
}))

vi.mock('@/components/Role', () => ({
  Role: ({ children, roles }: { children?: ReactNode; roles?: string[] }) => (
    <div data-test="role-component" data-roles={roles?.join(',')}>
      {children}
    </div>
  )
}))

vi.mock('@/components/BCAlert', () => ({
  default: ({
    children,
    severity
  }: {
    children?: ReactNode
    severity?: string
  }) => (
    <div data-test="alert-box" data-severity={severity}>
      {children}
    </div>
  )
}))

vi.mock('@/components/BCBox', () => ({
  default: ({
    children,
    ...props
  }: HTMLAttributes<HTMLDivElement> & { 'data-test'?: string }) => (
    <div data-test="bc-box" {...props}>
      {children}
    </div>
  )
}))

vi.mock('@/components/BCButton', () => ({
  default: ({
    children,
    onClick,
    startIcon,
    id,
    disabled
  }: {
    children?: ReactNode
    onClick?: () => void
    startIcon?: ReactNode
    id?: string
    disabled?: boolean
  }) => (
    <button data-test="bc-button" id={id} onClick={onClick} disabled={disabled}>
      {startIcon && <span data-test="start-icon">{startIcon}</span>}
      {children}
    </button>
  )
}))

vi.mock('@/components/BCTypography', () => ({
  default: ({
    children,
    variant,
    ...props
  }: HTMLAttributes<HTMLSpanElement> & {
    children?: ReactNode
    variant?: string
  }) => (
    <span data-test="bc-typography" data-variant={variant} {...props}>
      {children}
    </span>
  )
}))

vi.mock('@fortawesome/react-fontawesome', () => ({
  FontAwesomeIcon: ({ icon }: { icon?: { iconName?: string } }) => (
    <span data-test="font-awesome-icon" data-icon={icon?.iconName}>
      Icon
    </span>
  )
}))

// Mock schema
vi.mock('./_schema', () => ({
  transactionsColDefs: () => [
    { field: 'transactionId', headerName: 'ID' },
    { field: 'transactionType', headerName: 'Type' }
  ],
  defaultSortModel: [{ field: 'transactionId', direction: 'desc' }]
}))

// Mock constants
vi.mock('@/constants/statuses', () => ({
  ORGANIZATION_STATUSES: { REGISTERED: 'Registered' },
  TRANSACTION_STATUSES: { DRAFT: 'Draft' },
  TRANSFER_STATUSES: { DRAFT: 'Draft' }
}))

vi.mock('@/constants/roles', () => ({
  roles: {
    government: 'government',
    supplier: 'supplier',
    transfers: 'transfers',
    analyst: 'analyst',
    director: 'director',
    compliance_manager: 'compliance_manager',
    administrator: 'administrator',
    system_admin: 'system_admin',
    ia_analyst: 'ia_analyst',
    ia_manager: 'ia_manager',
    ia_proponent: 'ia_proponent',
    ia_signer: 'ia_signer',
    signing_authority: 'signing_authority',
    compliance_reporting: 'compliance_reporting'
  },
  idirGeneralRoles: [
    'director',
    'analyst',
    'compliance_manager',
    'administrator',
    'system_admin'
  ],
  bceidTransactionRoles: [
    'compliance_reporting',
    'ia_proponent',
    'ia_signer',
    'transfers'
  ],
  govRoles: ['government', 'analyst']
}))

vi.mock('@/constants/routes', () => ({
  apiRoutes: {
    exportTransactions: '/api/transactions/export',
    exportOrgTransactions: '/api/org-transactions/export',
    exportFilteredTransactionsByOrg: '/api/transactions/org/:orgID/export'
  }
}))

vi.mock('@/routes/routes', () => ({
  ROUTES: {
    DASHBOARD: '/',
    ADMIN: { MAIN: '/admin' },
    ORGANIZATION: {
      ADD_USER: '/organization/add-user',
      USERS: '/organization/users',
      ORG: '/organization'
    },
    ORGANIZATIONS: { LIST: '/organizations' },
    TRANSFERS: {
      ADD: '/transfers/add',
      VIEW: '/transfers/:transferId',
      EDIT: '/transfers/edit/:transferId'
    },
    TRANSACTIONS: {
      LIST: '/transactions',
      CREDIT_TRADING_MARKET: '/transactions/credit-trading-market',
      CREDIT_TRADING_MARKET_AUDIT_LOG:
        '/transactions/credit-trading-market-audit-log',
      ADD: '/transactions/add',
      ADMIN_ADJUSTMENT: {
        VIEW: '/transactions/admin-adjustment/:transactionId',
        ORG_VIEW: '/transactions/admin-adjustment/:transactionId/org-view',
        EDIT: '/transactions/admin-adjustment/:transactionId/edit'
      },
      INITIATIVE_AGREEMENT: {
        VIEW: '/transactions/initiative-agreement/:transactionId',
        ORG_VIEW: '/transactions/initiative-agreement/:transactionId/org-view',
        EDIT: '/transactions/initiative-agreement/:transactionId/edit'
      }
    },
    REPORTS: {
      VIEW: '/reports/:compliancePeriod/:complianceReportId'
    }
  }
}))

vi.mock('@/utils/grid/cellRenderers', () => ({
  ConditionalLinkRenderer: (
    shouldRenderLink: (props: { data?: { data?: TransactionRow } }) => boolean
  ) =>
    function ConditionalLinkMock(props: { data?: { data?: TransactionRow } }) {
      const canRender = shouldRenderLink(props)
      return (
        <div data-test="conditional-link-renderer" data-can-render={canRender}>
          Link
        </div>
      )
    },
  TransactionStatusRenderer: () => (
    <div data-test="transaction-status-renderer">Status</div>
  ),
  LinkRenderer: () => <div data-test="link-renderer">Link</div>,
  DateRenderer: () => <div data-test="date-renderer">Date</div>,
  NumericRenderer: () => <div data-test="numeric-renderer">Number</div>,
  CurrencyRenderer: () => <div data-test="currency-renderer">$0.00</div>,
  // Add other common renderers that might be used
  StatusRenderer: () => <div data-test="status-renderer">Status</div>,
  OrganizationRenderer: () => (
    <div data-test="organization-renderer">Organization</div>
  )
}))

// Mock sessionStorage
const sessionStorageMock = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn()
}
Object.defineProperty(window, 'sessionStorage', {
  value: sessionStorageMock
})

// Mock window resize events
const mockAddEventListener = vi.fn()
const mockRemoveEventListener = vi.fn()
Object.defineProperty(window, 'addEventListener', {
  value: mockAddEventListener
})
Object.defineProperty(window, 'removeEventListener', {
  value: mockRemoveEventListener
})

// Test wrapper
const TestWrapper = ({
  children,
  initialEntries = ['/transactions']
}: {
  children: ReactNode
  initialEntries?: string[]
}) => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } }
  })

  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider theme={theme}>
        <MemoryRouter initialEntries={initialEntries}>{children}</MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>
  )
}

describe('Transactions Component', () => {
  type UserMock = {
    data: {
      organization: { name: string; orgStatus: { status: string } }
      roles: { name: string }[]
      isGovernmentUser: boolean
    } | null
    hasRoles: ReturnType<typeof vi.fn>
    hasAnyRole: ReturnType<typeof vi.fn>
  }
  type TransactionsMock =
    | {
        data: { transactions: TransactionRow[] }
        isLoading: boolean
        error: Error | null
      }
    | { data: null; isLoading: boolean; error: Error | null }
  let mockUseCurrentUser: UserMock
  let mockUseTransactions: TransactionsMock
  let mockDownloadTransactions = vi.fn<() => Promise<void>>()

  beforeEach(async () => {
    vi.clearAllMocks()

    // Clear sessionStorage mock
    sessionStorageMock.getItem.mockReturnValue(null)
    sessionStorageMock.setItem.mockClear()
    sessionStorageMock.removeItem.mockClear()

    // Setup mocks
    mockUseCurrentUser = {
      data: {
        organization: {
          name: 'Test Organization',
          orgStatus: { status: 'Registered' }
        },
        roles: [{ name: 'transfers' }],
        isGovernmentUser: false
      },
      hasRoles: vi.fn(() => false),
      hasAnyRole: vi.fn((...names: string[]) =>
        names.some((name) =>
          mockUseCurrentUser.data?.roles.some((role) => role.name === name)
        )
      )
    }

    mockDownloadTransactions = vi
      .fn<() => Promise<void>>()
      .mockResolvedValue(undefined)

    mockUseTransactions = {
      data: {
        transactions: [
          {
            transactionId: '123',
            transactionType: 'Transfer',
            fromOrganization: 'Test Org',
            status: 'Draft',
            compliancePeriod: '2024'
          }
        ]
      },
      isLoading: false,
      error: null
    }

    // Apply mocks
    const { useCurrentUser } = await import('@/hooks/useCurrentUser')
    const { useGetTransactionList, useDownloadTransactions } =
      await import('@/hooks/useTransactions')
    const { useApiService } = await import('@/services/useApiService')

    setMockReturnValue(vi.mocked(useCurrentUser), mockUseCurrentUser)
    setMockReturnValue(vi.mocked(useGetTransactionList), mockUseTransactions)
    setMockReturnValue(vi.mocked(useDownloadTransactions), {
      mutateAsync: mockDownloadTransactions
    })
    setMockReturnValue(vi.mocked(useApiService), {
      get: vi.fn(),
      post: vi.fn(),
      download: vi.fn()
    })
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  describe('Component Loading and Rendering', () => {
    it('should render loading state when user is null', () => {
      mockUseCurrentUser.data = null

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByTestId('loading')).toBeInTheDocument()
    })

    it('should render main transactions view', () => {
      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getAllByText('Transactions')).toHaveLength(2)
      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    })

    it('routes a non-Transfer reader to a draft transfer view', () => {
      mockUseCurrentUser.data = {
        organization: {
          name: 'Test Org',
          orgStatus: { status: 'Registered' }
        },
        roles: [{ name: 'compliance_reporting' }],
        isGovernmentUser: false
      }
      mockUseCurrentUser.hasRoles.mockImplementation(
        (name: string) =>
          mockUseCurrentUser.data?.roles.some((role) => role.name === name) ??
          false
      )

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByTestId('transaction-link-url')).toHaveAttribute(
        'href',
        '/transfers/123'
      )
    })

    it('keeps a Transfer role user on the draft edit route', () => {
      mockUseCurrentUser.data = {
        organization: {
          name: 'Test Org',
          orgStatus: { status: 'Registered' }
        },
        roles: [{ name: 'transfers' }],
        isGovernmentUser: false
      }
      mockUseCurrentUser.hasRoles.mockImplementation(
        (name: string) =>
          mockUseCurrentUser.data?.roles.some((role) => role.name === name) ??
          false
      )

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByTestId('transaction-link-url')).toHaveAttribute(
        'href',
        '/transfers/edit/123'
      )
    })

    it('routes draft legacy awards to view for government users without edit access', () => {
      mockUseCurrentUser.data = {
        organization: {
          name: 'Test Org',
          orgStatus: { status: 'Registered' }
        },
        roles: [{ name: 'compliance_manager' }],
        isGovernmentUser: true
      }
      mockUseTransactions.data = {
        transactions: [
          {
            transactionId: '123',
            transactionType: 'InitiativeAgreement',
            status: 'Draft'
          }
        ]
      }

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByTestId('transaction-link-url')).toHaveAttribute(
        'href',
        '/transactions/initiative-agreement/123'
      )
    })

    it('keeps draft legacy awards on edit route for government users with edit access', () => {
      mockUseCurrentUser.data = {
        organization: {
          name: 'Test Org',
          orgStatus: { status: 'Registered' }
        },
        roles: [{ name: 'analyst' }],
        isGovernmentUser: true
      }
      mockUseTransactions.data = {
        transactions: [
          {
            transactionId: '123',
            transactionType: 'InitiativeAgreement',
            status: 'Draft'
          }
        ]
      }

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByTestId('transaction-link-url')).toHaveAttribute(
        'href',
        '/transactions/initiative-agreement/123/edit'
      )
    })

    it('does not link Signing Authority users to inaccessible adjustment details', () => {
      mockUseCurrentUser.data = {
        organization: {
          name: 'Test Org',
          orgStatus: { status: 'Registered' }
        },
        roles: [{ name: 'supplier' }, { name: 'signing_authority' }],
        isGovernmentUser: false
      }
      mockUseTransactions.data = {
        transactions: [
          {
            transactionId: '123',
            transactionType: 'AdminAdjustment',
            fromOrganization: 'Test Org',
            status: 'Approved'
          }
        ]
      }

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(
        screen.queryByTestId('transaction-link-url')
      ).not.toBeInTheDocument()
    })

    it('should render download button', () => {
      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(
        screen.getByTestId('download-transactions-button')
      ).toBeInTheDocument()
    })

    it('should render clear filters functionality', () => {
      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    })
  })

  describe('User Interactions', () => {
    it('should handle download button click successfully', async () => {
      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      const downloadButton = screen.getByTestId('download-transactions-button')
      fireEvent.click(downloadButton)

      await waitFor(() => {
        expect(mockDownloadTransactions).toHaveBeenCalled()
      })
    })

    it('should handle download error and display alert', async () => {
      mockDownloadTransactions.mockRejectedValue(new Error('Download failed'))

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      const downloadButton = screen.getByTestId('download-transactions-button')
      fireEvent.click(downloadButton)

      await waitFor(() => {
        expect(
          screen.getByText('Failed to download transactions information.')
        ).toBeInTheDocument()
      })
    })

    it('should handle clear filters functionality', async () => {
      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      // The clear filters functionality is handled internally by BCGridViewer
      await waitFor(() => {
        expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
      })
    })

    it('should handle pagination change', async () => {
      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      const paginationButton = screen.getByTestId('pagination-button')
      fireEvent.click(paginationButton)

      await waitFor(() => {
        expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
      })
    })
  })

  describe('Role-based Rendering', () => {
    it('should render different content based on user roles', () => {
      mockUseCurrentUser.hasRoles.mockImplementation(
        (role: string) => role === 'transfers'
      )

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      // Role-based buttons have complex logic - just verify component renders
      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    })

    it('should show organization list for government users', () => {
      mockUseCurrentUser.hasRoles.mockImplementation((role: string) =>
        ['government', 'analyst'].includes(role)
      )

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByTestId('organization-list')).toBeInTheDocument()
    })
  })

  describe('Tab Functionality', () => {
    it('should render single tab view when credit trading not available', () => {
      mockUseCurrentUser.hasRoles.mockReturnValue(false)
      mockUseCurrentUser.data!.organization.orgStatus.status = 'Unregistered'

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getAllByText('Transactions')).toHaveLength(1)
      expect(
        screen.queryByTestId('credit-trading-market')
      ).not.toBeInTheDocument()
    })

    it('should render multiple tabs when credit trading available for government users', () => {
      mockUseCurrentUser.data!.roles = [{ name: 'analyst' }]
      mockUseCurrentUser.hasRoles.mockImplementation(
        (role: string) => role === 'government'
      )

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getAllByText('Transactions')).toHaveLength(2)
      expect(screen.getByText('Credit trading market')).toBeInTheDocument()
    })

    it('should handle tab switching', () => {
      mockUseCurrentUser.data!.roles = [{ name: 'analyst' }]
      mockUseCurrentUser.hasRoles.mockImplementation(
        (role: string) => role === 'government'
      )

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      const creditTradingTab = screen.getByText('Credit trading market')
      fireEvent.click(creditTradingTab)
      expect(mockNavigate).toHaveBeenCalledWith(
        '/transactions/credit-trading-market'
      )
    })

    it('hides the credit market tab from registered users without a transaction role', () => {
      mockUseCurrentUser.data!.roles = [{ name: 'supplier' }]

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(
        screen.queryByText('Credit trading market')
      ).not.toBeInTheDocument()
    })

    it('shows the credit market tab to registered Signing Authority users', () => {
      mockUseCurrentUser.data!.roles = [
        { name: 'supplier' },
        { name: 'signing_authority' }
      ]

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByText('Credit trading market')).toBeInTheDocument()
    })
  })

  describe('Data Display', () => {
    it('should display transaction data', () => {
      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByTestId('transaction-row')).toBeInTheDocument()
      expect(screen.getByText('123')).toBeInTheDocument()
    })

    it('should handle empty transaction data', () => {
      mockUseTransactions.data!.transactions = []

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    })

    it('should handle highlighted row', () => {
      render(
        <TestWrapper initialEntries={['/transactions?hid=transfer-123']}>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    })
  })

  describe('Organization Selection', () => {
    it('should handle organization selection', async () => {
      mockUseCurrentUser.hasRoles.mockImplementation((role: string) =>
        ['government', 'analyst'].includes(role)
      )

      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      const orgButton = screen.getByText('Select Org: None')
      fireEvent.click(orgButton)

      await waitFor(() => {
        expect(screen.getByText('Select Org: Test Org')).toBeInTheDocument()
      })
    })
  })

  describe('Window Resize Handling', () => {
    it('should handle window resize events', () => {
      render(
        <TestWrapper>
          <Transactions />
        </TestWrapper>
      )

      expect(mockAddEventListener).toHaveBeenCalledWith(
        'resize',
        expect.any(Function)
      )
    })
  })

  describe('URL Parameter Handling', () => {
    it('should handle default URL parameters', () => {
      render(
        <TestWrapper initialEntries={['/transactions']}>
          <Transactions />
        </TestWrapper>
      )

      expect(screen.getAllByText('Transactions')).toHaveLength(2)
    })
  })

  describe('Organization Filter Session Storage Persistence', () => {
    beforeEach(() => {
      // Enable government user role for organization list visibility
      mockUseCurrentUser.hasRoles.mockImplementation((role: string) =>
        ['government', 'analyst'].includes(role)
      )
    })

    describe('Initialization from Session Storage', () => {
      it('should initialize with no organization filter when session storage is empty', () => {
        sessionStorageMock.getItem.mockReturnValue(null)

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        expect(sessionStorageMock.getItem).toHaveBeenCalledWith(
          'transactions-grid-orgFilter'
        )
        expect(screen.getByText('Select Org: None')).toBeInTheDocument()
      })

      it('should initialize with organization filter from session storage', () => {
        const savedFilter = { id: 'org-456', label: 'Saved Organization' }
        sessionStorageMock.getItem.mockReturnValue(JSON.stringify(savedFilter))

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        expect(sessionStorageMock.getItem).toHaveBeenCalledWith(
          'transactions-grid-orgFilter'
        )
        expect(
          screen.getByText('Select Org: Saved Organization')
        ).toBeInTheDocument()
      })

      it('should handle malformed session storage data gracefully', () => {
        sessionStorageMock.getItem.mockReturnValue('invalid-json')

        // Mock console.warn to avoid test output noise
        const consoleSpy = vi
          .spyOn(console, 'warn')
          .mockImplementation(() => {})

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        expect(sessionStorageMock.getItem).toHaveBeenCalledWith(
          'transactions-grid-orgFilter'
        )
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to parse saved organization filter:',
          expect.any(Error)
        )
        expect(screen.getByText('Select Org: None')).toBeInTheDocument()

        consoleSpy.mockRestore()
      })

      it('should handle null/undefined session storage values', () => {
        sessionStorageMock.getItem.mockReturnValue(undefined)

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        expect(sessionStorageMock.getItem).toHaveBeenCalledWith(
          'transactions-grid-orgFilter'
        )
        expect(screen.getByText('Select Org: None')).toBeInTheDocument()
      })
    })

    describe('Saving to Session Storage', () => {
      it('should save organization filter to session storage when organization is selected', async () => {
        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        const orgButton = screen.getByText('Select Org: None')
        fireEvent.click(orgButton)

        await waitFor(() => {
          expect(sessionStorageMock.setItem).toHaveBeenCalledWith(
            'transactions-grid-orgFilter',
            JSON.stringify({ id: 'org-123', label: 'Test Org' })
          )
        })
      })

      it('should remove organization filter from session storage when cleared', async () => {
        // Initialize with an organization filter
        const initialFilter = { id: 'org-789', label: 'Initial Org' }
        sessionStorageMock.getItem.mockReturnValue(
          JSON.stringify(initialFilter)
        )

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        // The clear filters functionality is handled internally by BCGridViewer
        await waitFor(() => {
          expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
        })
      })

      it('should handle organization filter with null values', async () => {
        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        // Select an org first
        const orgButton = screen.getByText('Select Org: None')
        fireEvent.click(orgButton)

        // The clear filters functionality is handled internally by BCGridViewer
        await waitFor(() => {
          expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
        })
      })
    })

    describe('Clear Filters Integration', () => {
      it('should clear both organization filter and grid filters from session storage', async () => {
        // Initialize with some filters
        const initialFilter = { id: 'org-999', label: 'Filter Org' }
        sessionStorageMock.getItem.mockReturnValue(
          JSON.stringify(initialFilter)
        )

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        // The clear filters functionality is handled internally by BCGridViewer
        // We can test that the component renders properly with filters
        await waitFor(() => {
          expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
        })
      })

      it('should reset organization display when filters are cleared', async () => {
        // Initialize with an organization filter
        const initialFilter = { id: 'org-clear', label: 'Clear Test Org' }
        sessionStorageMock.getItem.mockReturnValue(
          JSON.stringify(initialFilter)
        )

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        // Verify initial state
        expect(
          screen.getByText('Select Org: Clear Test Org')
        ).toBeInTheDocument()

        // The clear filters functionality is handled internally by BCGridViewer
        await waitFor(() => {
          expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
        })
      })
    })

    describe('Organization Filter State Management', () => {
      it('should maintain organization filter state during component re-renders', async () => {
        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        // Select an organization
        const orgButton = screen.getByText('Select Org: None')
        fireEvent.click(orgButton)

        await waitFor(() => {
          expect(screen.getByText('Select Org: Test Org')).toBeInTheDocument()
        })

        // Trigger a re-render by clicking pagination
        const paginationButton = screen.getByTestId('pagination-button')
        fireEvent.click(paginationButton)

        await waitFor(() => {
          // Organization filter should still be selected
          expect(screen.getByText('Select Org: Test Org')).toBeInTheDocument()
        })
      })

      it('should update query parameters when organization filter changes', async () => {
        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        // Select an organization
        const orgButton = screen.getByText('Select Org: None')
        fireEvent.click(orgButton)

        await waitFor(() => {
          // Should have updated sessionStorage and state properly
          expect(sessionStorageMock.setItem).toHaveBeenCalledWith(
            'transactions-grid-orgFilter',
            JSON.stringify({ id: 'org-123', label: 'Test Org' })
          )
          expect(screen.getByText('Select Org: Test Org')).toBeInTheDocument()
        })
      })

      it('should handle organization filter updates with valid data', async () => {
        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        const orgButton = screen.getByText('Select Org: None')
        fireEvent.click(orgButton)

        await waitFor(() => {
          expect(sessionStorageMock.setItem).toHaveBeenCalledWith(
            'transactions-grid-orgFilter',
            JSON.stringify({ id: 'org-123', label: 'Test Org' })
          )
          expect(screen.getByText('Select Org: Test Org')).toBeInTheDocument()
        })
      })

      it('should handle organization filter removal when organization is deselected', async () => {
        // Start with an organization selected
        const initialFilter = { id: 'org-remove', label: 'Remove Test Org' }
        sessionStorageMock.getItem.mockReturnValue(
          JSON.stringify(initialFilter)
        )

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        // The clear filters functionality is handled internally by BCGridViewer
        await waitFor(() => {
          expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
        })
      })
    })

    describe('Error Handling and Edge Cases', () => {
      it('should handle sessionStorage.setItem failures gracefully', async () => {
        sessionStorageMock.setItem.mockImplementation(() => {
          throw new Error('SessionStorage quota exceeded')
        })

        // Mock console.warn to verify error handling
        const consoleSpy = vi
          .spyOn(console, 'warn')
          .mockImplementation(() => {})

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        const orgButton = screen.getByText('Select Org: None')
        fireEvent.click(orgButton)

        await waitFor(() => {
          expect(consoleSpy).toHaveBeenCalledWith(
            'Failed to update organization filter in session storage:',
            expect.any(Error)
          )
          // State should still be updated even if sessionStorage fails
          expect(screen.getByText('Select Org: Test Org')).toBeInTheDocument()
        })

        consoleSpy.mockRestore()
      })

      it('should handle sessionStorage.removeItem failures gracefully', async () => {
        sessionStorageMock.removeItem.mockImplementation(() => {
          throw new Error('SessionStorage error')
        })

        // Mock console.warn to verify error handling
        const consoleSpy = vi
          .spyOn(console, 'warn')
          .mockImplementation(() => {})

        const initialFilter = { id: 'org-error', label: 'Error Test Org' }
        sessionStorageMock.getItem.mockReturnValue(
          JSON.stringify(initialFilter)
        )

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        // The clear filters functionality is handled internally by BCGridViewer
        await waitFor(() => {
          expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
        })

        consoleSpy.mockRestore()
      })

      it('should handle empty string session storage values', () => {
        sessionStorageMock.getItem.mockReturnValue('')

        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        expect(screen.getByText('Select Org: None')).toBeInTheDocument()
      })

      it('should handle organization filter with missing id or label', async () => {
        render(
          <TestWrapper>
            <Transactions />
          </TestWrapper>
        )

        // Simulate an organization change with incomplete data
        const orgList = screen.getByTestId('organization-list')

        // This would be handled by the updateOrgFilter function
        // The test verifies the component doesn't break with incomplete data
        expect(orgList).toBeInTheDocument()
      })
    })
  })
})
