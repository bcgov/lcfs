import { test } from '@/tests/utils/fixtures'
import { screen, fireEvent } from '@testing-library/react'
import { describe, expect, vi, beforeEach } from 'vite-plus/test'
import type { ProviderValue, TestRender } from '@/tests/utils/fixtures'

// Mock hooks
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

type OrganizationAddress = {
  streetAddress?: string
  city?: string
  provinceState?: string
  country?: string
  postalcodeZipcode?: string
}
type Organization = {
  name?: string
  phone?: string
  email?: string
  orgAddress?: OrganizationAddress | null
}
type OrganizationQuery = { data?: Organization | null; isLoading?: boolean }
const mockUseOrganization = vi.hoisted(() => vi.fn<() => OrganizationQuery>())
vi.mock('@/hooks/useOrganization', () => ({
  useOrganization: mockUseOrganization
}))

// withRole HOC — render the wrapped component regardless of roles so we can
// test OrgDetailsCard in isolation.
vi.mock('@/utils/withRole', () => ({
  __esModule: true,
  default: (Component: React.ComponentType) => Component
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const map: Record<string, string> = {
        'dashboard:orgDetails.orgDetailsLabel': 'Organization Details',
        'dashboard:orgDetails.orgDetailsLoadingMsg': 'Loading organization…',
        'dashboard:orgDetails.users': 'Users',
        'dashboard:orgDetails.createNewUsrLabel': 'Create New BCeID User',
        'dashboard:orgDetails.linkTooltip': 'Opens BCeID in a new tab'
      }
      return map[key] ?? key
    }
  })
}))

vi.mock('react-router-dom', async (importOriginal) => {
  const actual = await importOriginal<typeof import('react-router-dom')>()
  return {
    ...actual,
    useNavigate: () => vi.fn()
  }
})

vi.mock('@/components/BCWidgetCard/BCWidgetCard', () => ({
  __esModule: true,
  default: ({ title, content }: MockProps) => (
    <div data-test="widget-card">
      <h2 data-test="widget-title">{title}</h2>
      <div data-test="widget-content">{content}</div>
    </div>
  )
}))

vi.mock('@/components/Loading', () => ({
  __esModule: true,
  default: ({ message }: MockProps) => <div data-test="loading">{message}</div>
}))

vi.mock('@fortawesome/react-fontawesome', () => ({
  FontAwesomeIcon: () => <span data-test="external-icon" />
}))
vi.mock('@fortawesome/free-solid-svg-icons', () => ({ faShareFromSquare: {} }))

const mockOrgData = {
  name: 'Acme Fuels Ltd.',
  phone: '250-555-0100',
  email: 'info@acme.ca',
  orgAddress: {
    streetAddress: '100 Industrial Way',
    city: 'Victoria',
    provinceState: 'BC',
    country: 'Canada',
    postalcodeZipcode: 'V8W 1A1'
  }
}

describe('OrgDetailsCard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  const renderCard = async (
    render: TestRender,
    providers: readonly ProviderValue[]
  ) => {
    // Dynamic import to allow vi.mock to take effect
    const { default: OrgDetailsCard } =
      await import('@/views/Dashboard/components/cards/bceid/OrgDetailsCard')
    return render(<OrgDetailsCard />, providers)
  }

  test('renders a loading state while organization data is fetching', async ({
    render,
    theme,
    router
  }) => {
    mockUseOrganization.mockReturnValue({
      data: undefined,
      isLoading: true
    })
    await renderCard(render, [theme, router])
    expect(screen.getByTestId('loading')).toBeInTheDocument()
    expect(screen.getByText('Loading organization…')).toBeInTheDocument()
  })

  test('renders the widget card with the organisation details title', async ({
    render,
    theme,
    router
  }) => {
    mockUseOrganization.mockReturnValue({
      data: mockOrgData,
      isLoading: false
    })
    await renderCard(render, [theme, router])
    expect(screen.getByTestId('widget-title')).toHaveTextContent(
      'Organization Details'
    )
  })

  test('renders the organisation name', async ({ render, theme, router }) => {
    mockUseOrganization.mockReturnValue({
      data: mockOrgData,
      isLoading: false
    })
    await renderCard(render, [theme, router])
    expect(screen.getByText('Acme Fuels Ltd.')).toBeInTheDocument()
  })

  test('renders street address', async ({ render, theme, router }) => {
    mockUseOrganization.mockReturnValue({
      data: mockOrgData,
      isLoading: false
    })
    await renderCard(render, [theme, router])
    expect(screen.getByText('100 Industrial Way')).toBeInTheDocument()
  })

  test('renders city and province', async ({ render, theme, router }) => {
    mockUseOrganization.mockReturnValue({
      data: mockOrgData,
      isLoading: false
    })
    await renderCard(render, [theme, router])
    expect(screen.getByText(/Victoria.*BC/)).toBeInTheDocument()
  })

  test('renders phone and email', async ({ render, theme, router }) => {
    mockUseOrganization.mockReturnValue({
      data: mockOrgData,
      isLoading: false
    })
    await renderCard(render, [theme, router])
    expect(screen.getByText('250-555-0100')).toBeInTheDocument()
    expect(screen.getByText('info@acme.ca')).toBeInTheDocument()
  })

  test('renders organization details without a service address', async ({
    render,
    theme,
    router
  }) => {
    mockUseOrganization.mockReturnValue({
      data: { ...mockOrgData, orgAddress: null },
      isLoading: false
    })
    await renderCard(render, [theme, router])
    expect(screen.getByText('250-555-0100')).toBeInTheDocument()
    expect(screen.getByText('info@acme.ca')).toBeInTheDocument()
  })

  test('renders a "Users" navigation link', async ({
    render,
    theme,
    router
  }) => {
    mockUseOrganization.mockReturnValue({
      data: mockOrgData,
      isLoading: false
    })
    await renderCard(render, [theme, router])
    expect(screen.getByText('Users')).toBeInTheDocument()
  })

  test('renders the external BCeID link with icon', async ({
    render,
    theme,
    router
  }) => {
    mockUseOrganization.mockReturnValue({
      data: mockOrgData,
      isLoading: false
    })
    await renderCard(render, [theme, router])
    expect(screen.getByText('Create New BCeID User')).toBeInTheDocument()
    expect(screen.getByTestId('external-icon')).toBeInTheDocument()
  })

  test('opens bceid.ca in a new tab when the external link is clicked', async ({
    render,
    theme,
    router
  }) => {
    mockUseOrganization.mockReturnValue({
      data: mockOrgData,
      isLoading: false
    })
    const openSpy = vi.spyOn(window, 'open').mockImplementation(() => null)

    await renderCard(render, [theme, router])
    fireEvent.click(screen.getByText('Create New BCeID User'))

    expect(openSpy).toHaveBeenCalledWith(
      'https://www.bceid.ca/',
      '_blank',
      'noopener,noreferrer'
    )
    openSpy.mockRestore()
  })
})
