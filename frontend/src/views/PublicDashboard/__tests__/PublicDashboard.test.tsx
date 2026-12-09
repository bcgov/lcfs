import { test } from '@/tests/utils/fixtures'
import { screen, fireEvent } from '@testing-library/react'
import { describe, expect, vi, beforeEach, afterEach } from 'vite-plus/test'
import { CONFIG } from '@/constants/config'
import { ROUTES } from '@/routes/routes'
import common from '@/assets/locales/en/common.json'
import { PublicDashboard } from '../PublicDashboard'

const loginMock = vi.fn()
const navigateMock = vi.fn()
const originalLocalAuth = CONFIG.KEYCLOAK.LOCAL_AUTH
const originalMarketDataFlag = CONFIG.feature_flags.publicMarketData

vi.mock('echarts-for-react', () => ({ default: () => null }))

const keycloakState: {
  initialized: boolean
  authenticated: boolean
} = { initialized: false, authenticated: false }

vi.mock('@react-keycloak/web', () => ({
  useKeycloak: () => ({
    keycloak: { login: loginMock, authenticated: keycloakState.authenticated },
    initialized: keycloakState.initialized
  })
}))

vi.mock('react-router-dom', async () => {
  const actual =
    await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return { ...actual, useNavigate: () => navigateMock }
})

const mockData = {
  interval: 'quarter',
  latestVwap: 395,
  totalVolumeTraded: 1420000,
  outstandingCredits: 6800000,
  participatingOrganizations: 180,
  totalCreditsIssued: 9200000,
  priceIndex: [
    { period: '2024-Q1', vwap: 360, low: 335, high: 388, volume: 500000 },
    { period: '2024-Q2', vwap: 395, low: 372, high: 420, volume: 620000 }
  ]
}

vi.mock('@/hooks/useCreditMarket', () => ({
  useCreditMarketPublicOverview: () => ({ data: mockData })
}))

vi.mock('@/hooks/useLoginBgImage', () => ({
  useActiveLoginBgImage: () => ({ data: undefined })
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) =>
      key === 'publicDashboard.hero.subtitle'
        ? common.publicDashboard.hero.subtitle
        : key
  })
}))

describe('PublicDashboard', () => {
  beforeEach(() => {
    CONFIG.KEYCLOAK.LOCAL_AUTH = false
    loginMock.mockReset()
    keycloakState.initialized = false
    keycloakState.authenticated = false
    navigateMock.mockReset()
    sessionStorage.clear()
  })

  afterEach(() => {
    CONFIG.KEYCLOAK.LOCAL_AUTH = originalLocalAuth
  })

  test('forwards a just-authenticated visitor into the app dashboard', ({
    render,
    theme,
    router
  }) => {
    keycloakState.initialized = true
    keycloakState.authenticated = true
    render(<PublicDashboard />, [theme, router])
    expect(navigateMock).toHaveBeenCalledWith(ROUTES.DASHBOARD, {
      replace: true
    })
  })

  test('forwards only once so it cannot loop with the auth guard', ({
    render,
    theme,
    router
  }) => {
    keycloakState.initialized = true
    keycloakState.authenticated = true
    // First mount forwards; a re-render (e.g. RequireAuth bounced the visitor
    // straight back, as happens for an authenticated user with no LCFS
    // account) must not forward again.
    const { unmount } = render(<PublicDashboard />, [theme, router])
    expect(navigateMock).toHaveBeenCalledTimes(1)
    unmount()
    render(<PublicDashboard />, [theme, router])
    expect(navigateMock).toHaveBeenCalledTimes(1)
  })

  test('does not forward an unauthenticated visitor', ({
    render,
    theme,
    router
  }) => {
    keycloakState.initialized = true
    keycloakState.authenticated = false
    render(<PublicDashboard />, [theme, router])
    expect(navigateMock).not.toHaveBeenCalled()
  })

  test('does not forward before keycloak has initialized', ({
    render,
    theme,
    router
  }) => {
    keycloakState.initialized = false
    keycloakState.authenticated = true
    render(<PublicDashboard />, [theme, router])
    expect(navigateMock).not.toHaveBeenCalled()
  })

  test('renders the hero description without the removed headings', ({
    render,
    theme,
    router
  }) => {
    render(<PublicDashboard />, [theme, router])
    expect(
      screen.getByText(
        "British Columbia's Low Carbon Fuel Standard (LCFS) promotes the use of renewable and low-carbon fuels. It also provides incentives to organizations that supply them."
      )
    ).toBeInTheDocument()
    expect(
      screen.queryByText('publicDashboard.hero.title')
    ).not.toBeInTheDocument()
    expect(
      screen.queryByText('publicDashboard.cardTitle')
    ).not.toBeInTheDocument()
  })

  test('shows all-time generated credits in the hero stats', ({
    render,
    theme,
    router
  }) => {
    render(<PublicDashboard />, [theme, router])
    expect(
      screen.getByTestId('hero-stat-totalGeneratedCredits')
    ).toHaveTextContent('publicDashboard.stats.totalGeneratedCredits')
    expect(
      screen.getByTestId('hero-stat-totalGeneratedCredits')
    ).toHaveTextContent('9.2M')
  })

  test('renders the public tool tiles', ({ render, theme, router }) => {
    render(<PublicDashboard />, [theme, router])
    expect(screen.getByTestId('tool-calculator')).toBeInTheDocument()
    expect(screen.getByTestId('tool-calculationData')).toBeInTheDocument()
    expect(
      screen.getByTestId('tool-approvedCarbonIntensities')
    ).toBeInTheDocument()
  })

  test('shows Credit market data as the first public tool when the flag is on', ({
    render,
    theme,
    router
  }) => {
    CONFIG.feature_flags.publicMarketData = true
    try {
      render(<PublicDashboard />, [theme, router])
      const link = screen.getByTestId('tool-creditMarketData')
      expect(link).toHaveAttribute('href', ROUTES.PUBLIC_MARKET_DATA)
      const tiles = screen.getAllByTestId(/^tool-/)
      expect(tiles[0]).toBe(link)
    } finally {
      CONFIG.feature_flags.publicMarketData = originalMarketDataFlag
    }
  })

  test('hides Credit market data when the flag is off', ({
    render,
    theme,
    router
  }) => {
    CONFIG.feature_flags.publicMarketData = false
    try {
      render(<PublicDashboard />, [theme, router])
      expect(
        screen.queryByTestId('tool-creditMarketData')
      ).not.toBeInTheDocument()
      expect(screen.getByTestId('tool-calculator')).toBeInTheDocument()
    } finally {
      CONFIG.feature_flags.publicMarketData = originalMarketDataFlag
    }
  })

  test('renders tool tiles as accessible links to their routes', ({
    render,
    theme,
    router
  }) => {
    render(<PublicDashboard />, [theme, router])
    expect(screen.getByTestId('tool-calculator')).toHaveAttribute(
      'href',
      '/credit-calculator'
    )
  })

  test('omits the marked introductory and supporting content', ({
    render,
    theme,
    router
  }) => {
    render(<PublicDashboard />, [theme, router])
    expect(
      screen.queryByText('publicDashboard.intro.programTitle')
    ).not.toBeInTheDocument()
    expect(
      screen.queryByText('publicDashboard.intro.siteTitle')
    ).not.toBeInTheDocument()
    expect(
      screen.queryByText('publicDashboard.toolsSubtitle')
    ).not.toBeInTheDocument()
    expect(screen.queryByTestId('tool-releaseNotes')).not.toBeInTheDocument()
    expect(
      screen.queryByText('publicDashboard.legislation.title')
    ).not.toBeInTheDocument()
    expect(screen.queryByTestId('legislation-link')).not.toBeInTheDocument()
  })

  test('does not render the redundant login CTA band near the footer', ({
    render,
    theme,
    router
  }) => {
    render(<PublicDashboard />, [theme, router])
    expect(screen.getAllByTestId('public-login-bceid')).toHaveLength(1)
    expect(screen.getAllByTestId('public-login-idir')).toHaveLength(1)
    expect(
      screen.queryByText(
        'Are you a fuel supplier or government analyst? Log in to file and review compliance reports.'
      )
    ).not.toBeInTheDocument()
  })

  test('triggers keycloak login from the login buttons', ({
    render,
    theme,
    router
  }) => {
    render(<PublicDashboard />, [theme, router])
    fireEvent.click(screen.getAllByTestId('public-login-bceid')[0])
    expect(loginMock).toHaveBeenCalledWith(
      expect.objectContaining({ idpHint: 'bceidbusiness' })
    )
  })

  test('uses local Keycloak without an identity-provider hint', ({
    render,
    theme,
    router
  }) => {
    CONFIG.KEYCLOAK.LOCAL_AUTH = true
    render(<PublicDashboard />, [theme, router])

    fireEvent.click(screen.getAllByTestId('public-login-local')[0])
    expect(screen.queryByTestId('public-login-bceid')).not.toBeInTheDocument()
    expect(screen.queryByTestId('public-login-idir')).not.toBeInTheDocument()
    expect(loginMock).toHaveBeenCalledWith({
      redirectUri: window.location.origin
    })
  })

  test('renders a "Trouble logging in?" link pointing to the CMS Lite support page', ({
    render,
    theme,
    router
  }) => {
    render(<PublicDashboard />, [theme, router])
    const link = screen.getByTestId('trouble-logging-in')
    expect(link).toBeInTheDocument()
    expect(link).toHaveAttribute(
      'href',
      expect.stringContaining('reporting-system')
    )
    expect(link).toHaveAttribute('target', '_blank')
    expect(link).toHaveAttribute('rel', 'noopener noreferrer')
    const css = [...document.querySelectorAll('style')]
      .map((node) => node.textContent ?? '')
      .join('\n')
    const rule = link.className
      .split(' ')
      .map((name) => {
        const start = css.indexOf(`.${name}:link`)
        return start === -1 ? '' : css.slice(start, start + 240)
      })
      .find(Boolean)
    expect(rule).toContain('text-decoration:underline!important')
  })
})
