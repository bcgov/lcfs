import { render, screen, cleanup } from '@testing-library/react'
import { describe, it, vi, afterEach } from 'vite-plus/test'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import ThemeProvider from '@mui/material/styles/ThemeProvider'
import theme from '@/themes'
import { roles } from '@/constants/roles'
import { MemoryRouter } from 'react-router-dom'
import { I18nextProvider } from 'react-i18next'
import i18n from '@/i18n'

import { OrganizationDetailsCard } from '../OrganizationDetailsCard'
import * as CurrentUserHook from '@/hooks/useCurrentUser'
import { useOrganization } from '@/hooks/useOrganization'

vi.mock('@react-keycloak/web', () => ({
  useKeycloak: () => ({
    keycloak: { token: 'mock', authenticated: true, initialized: true }
  })
}))

vi.mock('react-router-dom', async (importOriginal) => {
  const actual = await importOriginal()
  return {
    ...actual,
    useParams: () => ({ orgID: '123' }),
    useLocation: () => ({ state: {} }),
    useNavigate: () => vi.fn() // required by BCWidgetCard
  }
})

const baseOrg = {
  organizationId: '123',
  name: 'Legal Inc',
  operatingName: 'Operating Inc',
  phone: '1234567890',
  email: 'test@test.com',
  contactName: 'Jane Contact',
  edrmsRecord: 'EDRMS-123',
  orgStatus: { status: 'Registered' },
  orgAddress: {},
  orgAttorneyAddress: {},
  hasEarlyIssuance: false
}

// The dashboard Company Overview thread (#4608) is exercised by its own test;
// stub it here so these card tests need no AuthorizationContext/ApiService.
vi.mock('../components/CompanyOverviewComments', () => ({
  CompanyOverviewComments: () => <div data-test="company-overview-section" />
}))

vi.mock('@/hooks/useOrganization', () => ({
  useUpdateOrganizationEarlyIssuance: () => ({ mutateAsync: vi.fn() }),
  useUpdateOrganizationRepresentativeAgreement: () => ({
    mutateAsync: vi.fn()
  }),
  useOrganization: vi.fn(() => ({ data: baseOrg, isLoading: false })),
  useOrganizationBalance: () => ({
    data: { totalBalance: 200, reservedBalance: 25 }
  }),
  useOrganizationLinkKeys: () => ({ data: [] }),
  useGenerateLinkKey: () => ({ mutate: vi.fn(), isLoading: false }),
  useRegenerateLinkKey: () => ({ mutate: vi.fn(), isLoading: false })
}))

const govUser = {
  roles: [{ name: roles.government }],
  organization: { organizationId: '123' }
}
const adminUser = {
  roles: [{ name: roles.administrator }],
  organization: { organizationId: '123' }
}

const nonGovUser = {
  roles: [{ name: 'bceid' }],
  organization: { organizationId: '123' }
}

const makeUserHook = (user) => ({
  data: user,
  isLoading: false,
  hasRoles: (role) => user.roles.some((r) => r.name === role)
})

vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: vi.fn(() => makeUserHook(govUser))
}))

const queryClient = new QueryClient()

const Wrapper = ({ children }) => (
  <QueryClientProvider client={queryClient}>
    <I18nextProvider i18n={i18n}>
      <MemoryRouter>{children}</MemoryRouter>
    </I18nextProvider>
  </QueryClientProvider>
)

describe('OrganizationDetailsCard', () => {
  afterEach(() => {
    cleanup()
    // vitest 4: restoreAllMocks only affects vi.spyOn spies, so use
    // resetAllMocks to return vi.fn(impl) module mocks to their defaults
    vi.resetAllMocks()
  })

  it('renders core org fields', () => {
    render(
      <Wrapper>
        <ThemeProvider theme={theme}>
          <OrganizationDetailsCard />
        </ThemeProvider>
      </Wrapper>
    )
    expect(screen.getByText('Legal Inc')).toBeInTheDocument()
    expect(screen.getByText('Operating Inc')).toBeInTheDocument()
    expect(screen.getByText('(123) 456-7890')).toBeInTheDocument()
    expect(screen.getByText('Jane Contact')).toBeInTheDocument()
    expect(screen.getByText('test@test.com')).toBeInTheDocument()
    expect(screen.getByText('EDRMS-123')).toBeInTheDocument()
  })

  it('renders edit button only for administrators', () => {
    CurrentUserHook.useCurrentUser.mockImplementation(() =>
      makeUserHook(adminUser)
    )
    render(
      <Wrapper>
        <ThemeProvider theme={theme}>
          <OrganizationDetailsCard />
        </ThemeProvider>
      </Wrapper>
    )
    expect(screen.getByRole('button', { name: /edit/i })).toBeInTheDocument()
  })

  it('hides edit button for non‑administrators', () => {
    render(
      <Wrapper>
        <ThemeProvider theme={theme}>
          <OrganizationDetailsCard />
        </ThemeProvider>
      </Wrapper>
    )
    expect(
      screen.queryByRole('button', { name: /edit/i })
    ).not.toBeInTheDocument()
  })

  it('shows early issuance for government user when it is false', () => {
    CurrentUserHook.useCurrentUser.mockImplementation(() =>
      makeUserHook(govUser)
    )
    useOrganization.mockReturnValue({
      data: { hasEarlyIssuance: false, orgStatus: {} }
    })
    render(
      <Wrapper>
        <ThemeProvider theme={theme}>
          <OrganizationDetailsCard />
        </ThemeProvider>
      </Wrapper>
    )
    expect(
      screen.getByText(/Early issuance reporting enabled for/)
    ).toBeInTheDocument()
    expect(screen.getByTestId('early-issuance-value')).toHaveTextContent('No')
  })

  it('shows early issuance for non-government user only when true', () => {
    CurrentUserHook.useCurrentUser.mockImplementation(() =>
      makeUserHook(nonGovUser)
    )
    useOrganization.mockReturnValue({
      data: { hasEarlyIssuance: true, orgStatus: {} }
    })
    render(
      <Wrapper>
        <ThemeProvider theme={theme}>
          <OrganizationDetailsCard />
        </ThemeProvider>
      </Wrapper>
    )
    expect(
      screen.getByText(/Early issuance reporting enabled for/)
    ).toBeInTheDocument()
    expect(screen.getByTestId('early-issuance-value')).toHaveTextContent('Yes')
  })

  it('shows early issuance as No for non-government user when false', () => {
    CurrentUserHook.useCurrentUser.mockImplementation(() =>
      makeUserHook(nonGovUser)
    )
    useOrganization.mockReturnValue({
      data: { hasEarlyIssuance: false, orgStatus: {} }
    })
    render(
      <Wrapper>
        <ThemeProvider theme={theme}>
          <OrganizationDetailsCard />
        </ThemeProvider>
      </Wrapper>
    )
    expect(
      screen.getByText(/Early issuance reporting enabled for/)
    ).toBeInTheDocument()
    expect(screen.getByTestId('early-issuance-value')).toHaveTextContent('No')
  })

  it('renders loading state', () => {
    useOrganization.mockReturnValue({
      data: null,
      isLoading: true
    })
    render(
      <Wrapper>
        <ThemeProvider theme={theme}>
          <OrganizationDetailsCard />
        </ThemeProvider>
      </Wrapper>
    )
    expect(screen.getByTestId('loading')).toBeInTheDocument()
  })

  it('renders records address when present', () => {
    useOrganization.mockReturnValue({
      data: { ...baseOrg, recordsAddress: '456 Records St' },
      isLoading: false
    })
    render(
      <Wrapper>
        <ThemeProvider theme={theme}>
          <OrganizationDetailsCard />
        </ThemeProvider>
      </Wrapper>
    )
    expect(screen.getByText('456 Records St')).toBeInTheDocument()
  })

  it('shows credit trading disabled', () => {
    useOrganization.mockReturnValue({
      data: {
        ...baseOrg,
        orgStatus: { status: 'Registered' },
        creditTradingEnabled: false
      },
      isLoading: false
    })
    render(
      <Wrapper>
        <ThemeProvider theme={theme}>
          <OrganizationDetailsCard />
        </ThemeProvider>
      </Wrapper>
    )
    const noElements = screen.getAllByText('No')
    expect(noElements.length).toBeGreaterThan(0)
  })
})
