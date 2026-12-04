import { render, screen } from '@testing-library/react'
import { vi } from 'vite-plus/test'
import OrgBalanceCard from '../OrgBalanceCard'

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

type CurrentUserQuery = {
  data?: { organization?: { name?: string } | null } | null
  isLoading?: boolean
  isError?: boolean
}
type BalanceQuery = {
  data?: { totalBalance?: number; reservedBalance?: number } | null
  isLoading?: boolean
  isError?: boolean
}
const mockUseCurrentUser = vi.hoisted(() => vi.fn<() => CurrentUserQuery>())
const mockUseCurrentOrgBalance = vi.hoisted(() => vi.fn<() => BalanceQuery>())
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: mockUseCurrentUser
}))
vi.mock('@/hooks/useOrganization', () => ({
  useCurrentOrgBalance: mockUseCurrentOrgBalance
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const translations: Record<string, string> = {
        'dashboard:orgBalance.loading': 'Loading balance...',
        'dashboard:orgBalance.unableToFetchBalanceDetails':
          'Unable to fetch balance details',
        'dashboard:orgBalance.org': 'Organization',
        'dashboard:orgBalance.hasABalanceOf': 'has a balance of',
        'dashboard:orgBalance.complianceUnits': 'Compliance Units',
        'dashboard:orgBalance.inReserve': 'in reserve',
        'dashboard:orgBalance.inReserveTooltip':
          'Credits held in reserve for compliance'
      }
      return translations[key] || key
    }
  })
}))

vi.mock('@/components/BCTypography', () => ({
  default: ({ children, ...domProps }: MockProps) => {
    delete domProps.variant
    delete domProps.component
    delete domProps.gutterBottom
    delete domProps.sx
    return (
      <div
        data-test="bc-typography"
        {...(domProps as React.ComponentProps<'div'>)}
      >
        {children}
      </div>
    )
  }
}))

vi.mock('@/components/Loading', () => ({
  default: ({ message }: MockProps) => <div data-test="loading">{message}</div>
}))

vi.mock('@mui/material/Box', () => ({
  default: ({ children, ...domProps }: MockProps) => {
    delete domProps.paddingTop
    delete domProps.paddingBottom
    delete domProps.flexDirection
    delete domProps.alignItems
    delete domProps.justifyContent
    return (
      <div data-test="box" {...(domProps as React.ComponentProps<'div'>)}>
        {children}
      </div>
    )
  }
}))

vi.mock('@mui/material/Tooltip', () => ({
  default: ({ children, title }: MockProps) => (
    <div data-test="tooltip" title={title}>
      {children}
    </div>
  )
}))

vi.mock('@mui/material/Fade', () => ({
  default: () => <div data-test="fade" />
}))

vi.mock('@mui/icons-material/Info', () => ({
  default: () => <div data-test="info-icon" />
}))

describe('OrgBalanceCard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('displays loading state when user is loading', () => {
    mockUseCurrentUser.mockReturnValue({
      data: null,
      isLoading: true,
      isError: false
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: null,
      isLoading: false,
      isError: false
    })

    render(<OrgBalanceCard />)

    expect(screen.getByText('Loading balance...')).toBeInTheDocument()
  })

  it('displays loading state when balance is loading', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { organization: { name: 'Test Org' } },
      isLoading: false,
      isError: false
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: null,
      isLoading: true,
      isError: false
    })

    render(<OrgBalanceCard />)

    expect(screen.getByText('Loading balance...')).toBeInTheDocument()
  })

  it('displays error message when user fetch fails', () => {
    mockUseCurrentUser.mockReturnValue({
      data: null,
      isLoading: false,
      isError: true
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: { totalBalance: 1000, reservedBalance: 100 },
      isLoading: false,
      isError: false
    })

    render(<OrgBalanceCard />)

    expect(
      screen.getByText('Unable to fetch balance details')
    ).toBeInTheDocument()
  })

  it('displays error message when balance fetch fails', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { organization: { name: 'Test Org' } },
      isLoading: false,
      isError: false
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: null,
      isLoading: false,
      isError: true
    })

    render(<OrgBalanceCard />)

    expect(
      screen.getByText('Unable to fetch balance details')
    ).toBeInTheDocument()
  })

  it('displays error message when balance data is missing', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { organization: { name: 'Test Org' } },
      isLoading: false,
      isError: false
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: null,
      isLoading: false,
      isError: false
    })

    render(<OrgBalanceCard />)

    expect(
      screen.getByText('Unable to fetch balance details')
    ).toBeInTheDocument()
  })

  it('displays organization balance with organization name', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { organization: { name: 'Test Organization' } },
      isLoading: false,
      isError: false
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: { totalBalance: 1500, reservedBalance: 200 },
      isLoading: false,
      isError: false
    })

    render(<OrgBalanceCard />)

    expect(screen.getByText('Test Organization')).toBeInTheDocument()
    expect(screen.getByText('has a balance of')).toBeInTheDocument()
    expect(screen.getByText('1,500')).toBeInTheDocument()
    expect(screen.getByText('Compliance Units')).toBeInTheDocument()
    expect(screen.getByText('(200 in reserve)')).toBeInTheDocument()
  })

  it('displays fallback organization name when organization name is missing', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { organization: null },
      isLoading: false,
      isError: false
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: { totalBalance: 500, reservedBalance: 50 },
      isLoading: false,
      isError: false
    })

    render(<OrgBalanceCard />)

    expect(screen.getByText('Organization')).toBeInTheDocument()
    expect(screen.getByText('500')).toBeInTheDocument()
    expect(screen.getByText('(50 in reserve)')).toBeInTheDocument()
  })

  it('converts negative reserved balance to positive using Math.abs', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { organization: { name: 'Test Org' } },
      isLoading: false,
      isError: false
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: { totalBalance: 1000, reservedBalance: -150 },
      isLoading: false,
      isError: false
    })

    render(<OrgBalanceCard />)

    expect(screen.getByText('(150 in reserve)')).toBeInTheDocument()
  })

  it('formats large numbers with locale string', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { organization: { name: 'Test Org' } },
      isLoading: false,
      isError: false
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: { totalBalance: 1234567, reservedBalance: 12345 },
      isLoading: false,
      isError: false
    })

    render(<OrgBalanceCard />)

    expect(screen.getByText('1,234,567')).toBeInTheDocument()
    expect(screen.getByText('(12,345 in reserve)')).toBeInTheDocument()
  })

  it('renders tooltip with correct title', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { organization: { name: 'Test Org' } },
      isLoading: false,
      isError: false
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: { totalBalance: 1000, reservedBalance: 100 },
      isLoading: false,
      isError: false
    })

    render(<OrgBalanceCard />)

    expect(
      screen.getByTitle('Credits held in reserve for compliance')
    ).toBeInTheDocument()
  })

  it('renders info icon', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { organization: { name: 'Test Org' } },
      isLoading: false,
      isError: false
    })
    mockUseCurrentOrgBalance.mockReturnValue({
      data: { totalBalance: 1000, reservedBalance: 100 },
      isLoading: false,
      isError: false
    })

    render(<OrgBalanceCard />)

    expect(screen.getByTestId('info-icon')).toBeInTheDocument()
  })
})
