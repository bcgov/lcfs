import 'react'
import { describe, expect, vi, beforeEach } from 'vite-plus/test'
import { screen } from '@testing-library/react'
import { ReportsMenu } from '../ReportsMenu'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const mockLocation: { pathname: string } = { pathname: '/compliance-reporting' }
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useLocation: () => mockLocation,
    useNavigate: () => vi.fn(),
    Outlet: () => <div data-test="outlet" />
  }
})

let mockUserRoles: string[] = []
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    data: { roles: mockUserRoles.map((name) => ({ name })) },
    hasRoles: (...needed: string[]) =>
      needed.every((r) => mockUserRoles.includes(r)),
    hasAnyRole: (...needed: string[]) =>
      needed.some((r) => mockUserRoles.includes(r))
  })
}))

let mockFeatureFlags: Record<string, boolean> = {}
vi.mock('@/constants/config', async () => {
  const actual = await vi.importActual('@/constants/config')
  return {
    ...actual,
    isFeatureEnabled: (flag: string) => !!mockFeatureFlags[flag]
  }
})

vi.mock('../ComplianceReports', () => ({
  ComplianceReports: () => <div data-test="compliance-reports" />
}))

describe('ReportsMenu - FSE / charging-sites tab visibility', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockLocation.pathname = '/compliance-reporting'
    mockUserRoles = []
    mockFeatureFlags = {
      manageFse: true,
      manageChargingSites: true
    }
  })

  test('hides FSE and charging-sites tabs for BCeID signing-authority-only user', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Signing Authority']
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(screen.queryByText('tabs.manageFSE')).not.toBeInTheDocument()
    expect(screen.queryByText('tabs.fseMap')).not.toBeInTheDocument()
    expect(
      screen.queryByText('tabs.manageChargingSites')
    ).not.toBeInTheDocument()
  })

  test('shows FSE and charging-sites tabs for BCeID compliance-reporting user when feature flags enabled', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Compliance Reporting']
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(screen.getByText('tabs.manageFSE')).toBeInTheDocument()
    expect(screen.getByText('tabs.fseMap')).toBeInTheDocument()
    expect(screen.getByText('tabs.manageChargingSites')).toBeInTheDocument()
  })

  test('hides FSE tabs for compliance-reporting user when feature flag is disabled', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Compliance Reporting']
    mockFeatureFlags = { manageFse: false, manageChargingSites: false }
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(screen.queryByText('tabs.manageFSE')).not.toBeInTheDocument()
    expect(screen.queryByText('tabs.fseMap')).not.toBeInTheDocument()
    expect(
      screen.queryByText('tabs.manageChargingSites')
    ).not.toBeInTheDocument()
  })

  test('shows FSE tabs for IDIR user regardless of feature flag', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Government', 'Analyst']
    mockFeatureFlags = { manageFse: false, manageChargingSites: false }
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(screen.getByText('tabs.fseIndex')).toBeInTheDocument()
    expect(screen.getByText('tabs.fseMap')).toBeInTheDocument()
    expect(screen.getByText('tabs.chargingSites')).toBeInTheDocument()
  })

  test('shows the IDIR-only reporting tabs before charging sites', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Government', 'Analyst']
    render(<ReportsMenu />, [query, theme, localization, router])

    const tabLabels = screen.getAllByRole('tab').map((tab) => tab.textContent)
    expect(tabLabels.slice(0, 4)).toEqual([
      'tabs.complianceReporting',
      'tabs.organizationsMissingReports',
      'tabs.allocationAgreements',
      'tabs.chargingSites'
    ])
    for (const tab of screen.getAllByRole('tab')) {
      expect(tab).not.toHaveClass('MuiTab-wrapped')
      expect(getComputedStyle(tab).whiteSpace).toBe('nowrap')
    }
  })

  test('blocks direct navigation to missing reports for BCeID users', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Compliance Reporting']
    mockLocation.pathname =
      '/compliance-reporting/organizations-missing-reports'
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(
      screen.queryByText('tabs.organizationsMissingReports')
    ).not.toBeInTheDocument()
    expect(screen.queryByTestId('outlet')).not.toBeInTheDocument()
  })

  test('renders missing reports content for an authorized IDIR user', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Government', 'Analyst']
    mockLocation.pathname =
      '/compliance-reporting/organizations-missing-reports'
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(screen.getByTestId('outlet')).toBeInTheDocument()
    expect(
      screen.getByRole('tab', { name: 'tabs.organizationsMissingReports' })
    ).toHaveAttribute('aria-selected', 'true')
  })

  test('hides the allocation agreements tab from BCeID users', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Compliance Reporting', 'Signing Authority']
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(
      screen.queryByText('tabs.allocationAgreements')
    ).not.toBeInTheDocument()
  })

  test('renders allocation agreements content for IDIR users on its route', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Government', 'Analyst']
    mockLocation.pathname = '/compliance-reporting/allocation-agreements'
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(screen.getByTestId('outlet')).toBeInTheDocument()
    expect(
      screen.getByRole('tab', { name: 'tabs.allocationAgreements' })
    ).toHaveAttribute('aria-selected', 'true')
  })

  test('blocks direct navigation to allocation agreements for BCeID users', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Compliance Reporting']
    mockLocation.pathname = '/compliance-reporting/allocation-agreements'
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(screen.queryByTestId('outlet')).not.toBeInTheDocument()
  })

  test('blocks direct navigation to FSE content for signing-authority-only user', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Signing Authority']
    mockLocation.pathname = '/compliance-reporting/fse'
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(screen.queryByTestId('outlet')).not.toBeInTheDocument()
  })

  test('blocks direct navigation to charging-sites for signing-authority-only user', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Signing Authority']
    mockLocation.pathname = '/compliance-reporting/charging-sites'
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(screen.queryByTestId('outlet')).not.toBeInTheDocument()
  })

  test('allows direct navigation to FSE content for compliance-reporting user', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Compliance Reporting']
    mockLocation.pathname = '/compliance-reporting/fse'
    render(<ReportsMenu />, [query, theme, localization, router])

    expect(screen.getByTestId('outlet')).toBeInTheDocument()
  })

  test('links the selected tab to a tabpanel for the compliance reports route', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Government', 'Analyst']
    mockLocation.pathname = '/compliance-reporting'
    render(<ReportsMenu />, [query, theme, localization, router])

    const selectedTab = screen.getByRole('tab', {
      name: 'tabs.complianceReporting'
    })
    const panel = screen.getByRole('tabpanel')

    expect(selectedTab).toHaveAttribute('aria-selected', 'true')
    expect(selectedTab).toHaveAttribute('aria-controls', panel.id)
    expect(panel).toHaveAttribute('aria-labelledby', selectedTab.id)
  })

  test('keeps the parent tab selected and announced on nested fse routes', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockUserRoles = ['Government', 'Analyst']
    mockLocation.pathname = '/compliance-reporting/fse/123'
    render(<ReportsMenu />, [query, theme, localization, router])

    const selectedTab = screen.getByRole('tab', {
      name: 'tabs.fseIndex'
    })
    const panel = screen.getByRole('tabpanel')

    expect(selectedTab).toHaveAttribute('aria-selected', 'true')
    expect(selectedTab).toHaveAttribute('aria-controls', panel.id)
    expect(panel).toHaveAttribute('aria-labelledby', selectedTab.id)
  })
})
