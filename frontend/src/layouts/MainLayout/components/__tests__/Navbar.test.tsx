import { screen } from '@testing-library/react'
import { Navbar } from '../Navbar'
import { vi, describe, expect, type Mock } from 'vite-plus/test'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import useMediaQuery from '@mui/material/useMediaQuery'
import useTheme from '@mui/material/styles/useTheme'
import { test } from '@/tests/utils/fixtures'
import { roles } from '@/constants/roles'
import { CONFIG } from '@/constants/config'
import { ROUTES } from '@/routes/routes'
import type { ReactNode } from 'react'

vi.mock('@/hooks/useCurrentUser')
vi.mock('@/components/BCNavbar', () => ({
  default: ({
    routes,
    title,
    menuRightPart
  }: {
    routes: Array<{ name: string; route: string; hide?: boolean }>
    title: string
    menuRightPart: ReactNode
  }) => (
    <nav data-testid="bc-navbar" data-test="bc-navbar">
      <div>{title}</div>
      {routes
        .filter((route) => !route.hide)
        .map((route) => (
          <a key={route.name} className="NavLink" href={route.route}>
            {route.name}
          </a>
        ))}
      {menuRightPart}
    </nav>
  )
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key
  })
}))
vi.mock('@mui/material/styles/useTheme', async (importOriginal) => {
  const actual =
    await importOriginal<typeof import('@mui/material/styles/useTheme')>()
  return {
    ...actual,
    default: vi.fn()
  }
})

vi.mock('@mui/material/useMediaQuery', async (importOriginal) => {
  const actual =
    await importOriginal<typeof import('@mui/material/useMediaQuery')>()
  return {
    ...actual,
    default: vi.fn()
  }
})

vi.mock('@react-keycloak/web', () => ({
  useKeycloak: vi.fn().mockReturnValue({
    keycloak: { authenticated: true }
  })
}))

vi.mock('@/contexts/AuthorizationContext', () => ({
  useAuthorization: () => ({
    setForbidden: vi.fn()
  })
}))

const mockedUseCurrentUser = useCurrentUser as unknown as Mock
const mockedUseMediaQuery = useMediaQuery as unknown as Mock
const mockedUseTheme = useTheme as unknown as Mock

describe('Navbar', () => {
  const initialCiApplicationsFlag = CONFIG.feature_flags.ciApplications
  const mockUser: {
    isGovernmentUser: boolean
    roles: Array<{ name: string }>
  } = {
    isGovernmentUser: true,
    roles: [
      {
        name: roles.analyst
      },
      {
        name: roles.administrator
      }
    ]
  }

  test.beforeEach(() => {
    CONFIG.feature_flags.ciApplications = true
    mockUser.isGovernmentUser = true
    mockUser.roles = [{ name: roles.analyst }, { name: roles.administrator }]
    mockedUseCurrentUser.mockReturnValue({
      data: mockUser,
      hasRoles: (role: string) =>
        mockUser.roles.some((userRole) => userRole.name === role),
      hasAnyRole: (...roleNames: string[]) => {
        return roleNames.some((roleName) =>
          mockUser.roles.some((role) => role.name === roleName)
        )
      }
    })
    mockedUseMediaQuery.mockReturnValue(false) // Set to false for desktop tests
    mockedUseTheme.mockReturnValue({
      breakpoints: {
        down: () => {}
      }
    })
  })

  test.afterEach(() => {
    CONFIG.feature_flags.ciApplications = initialCiApplicationsFlag
  })

  describe('Fuel code default destination', () => {
    const mockNavUser = (roleNames: string[], isGovernmentUser: boolean) => {
      const userRoles = roleNames.map((name) => ({ name }))
      mockedUseCurrentUser.mockReturnValue({
        data: { isGovernmentUser, roles: userRoles },
        hasRoles: (role: string) => userRoles.some((r) => r.name === role),
        hasAnyRole: (...roleNames: string[]) =>
          roleNames.some((name) => userRoles.some((r) => r.name === name))
      })
    }

    const fuelCodesLink = () =>
      screen.getByText('FuelCodes').closest('.NavLink')

    test('opens CI applications for IDIR users with an eligible role', ({
      render,
      query,
      theme,
      router
    }) => {
      mockNavUser([roles.government, roles.analyst], true)
      render(<Navbar />, [query, theme, router])

      expect(fuelCodesLink()).toHaveAttribute(
        'href',
        ROUTES.CI_APPLICATIONS.LIST
      )
    })

    test('opens CI applications for general IDIR users', ({
      render,
      query,
      theme,
      router
    }) => {
      mockNavUser([roles.analyst], true)
      render(<Navbar />, [query, theme, router])

      expect(fuelCodesLink()).toHaveAttribute(
        'href',
        ROUTES.CI_APPLICATIONS.LIST
      )
    })

    test('opens CI applications for BCeID CI applicants', ({
      render,
      query,
      theme,
      router
    }) => {
      mockNavUser([roles.ci_applicant], false)
      render(<Navbar />, [query, theme, router])

      expect(fuelCodesLink()).toHaveAttribute(
        'href',
        ROUTES.CI_APPLICATIONS.LIST
      )
    })

    test('hides Fuel codes for BCeID users without fuel code access', ({
      render,
      query,
      theme,
      router
    }) => {
      mockNavUser([roles.signing_authority], false)
      render(<Navbar />, [query, theme, router])

      expect(screen.queryByText('FuelCodes')).not.toBeInTheDocument()
    })

    test('opens Current for eligible IDIR users when CI applications are disabled', ({
      render,
      query,
      theme,
      router
    }) => {
      CONFIG.feature_flags.ciApplications = false
      mockNavUser([roles.government, roles.analyst], true)
      render(<Navbar />, [query, theme, router])

      expect(fuelCodesLink()).toHaveAttribute(
        'href',
        `${ROUTES.FUEL_CODES.LIST}?type=current`
      )
    })

    test('hides Fuel Codes from IA-only IDIR users', ({
      render,
      query,
      theme,
      router
    }) => {
      mockNavUser([roles.government, roles.ia_analyst], true)
      render(<Navbar />, [query, theme, router])

      expect(screen.queryByText('FuelCodes')).not.toBeInTheDocument()
    })

    test('opens Current bulletins for eligible BCeID users when CI applications are disabled', ({
      render,
      query,
      theme,
      router
    }) => {
      CONFIG.feature_flags.ciApplications = false
      mockNavUser([roles.ci_applicant], false)
      render(<Navbar />, [query, theme, router])

      expect(fuelCodesLink()).toHaveAttribute(
        'href',
        ROUTES.FUEL_CODES.BULLETINS
      )
    })
  })

  test('renders correctly with the expected title', ({
    render,
    query,
    theme,
    router
  }) => {
    render(<Navbar />, [query, theme, router])
    expect(screen.getByTestId('bc-navbar')).toBeInTheDocument()
  })

  test('displays the correct navigation menu items for government users', ({
    render,
    query,
    theme,
    router
  }) => {
    render(<Navbar />, [query, theme, router])

    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Organizations')).toBeInTheDocument()
    expect(screen.getByText('Transactions')).toBeInTheDocument()
    expect(screen.getByText('ComplianceReporting')).toBeInTheDocument()
    expect(screen.getByText('FuelCodes')).toBeInTheDocument() // Analyst role allows this
    expect(screen.getByText('Administration')).toBeInTheDocument() // Admin role allows this
  })

  test('limits base BCeID users to Dashboard and Organization', ({
    render,
    query,
    theme,
    router
  }) => {
    mockUser.isGovernmentUser = false
    mockUser.roles = [{ name: roles.supplier }]
    render(<Navbar />, [query, theme, router])

    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.queryByText('Organizations')).not.toBeInTheDocument()
    expect(screen.queryByText('Transactions')).not.toBeInTheDocument()
    expect(screen.queryByText('ComplianceReporting')).not.toBeInTheDocument()
    expect(screen.queryByText('FuelCodes')).not.toBeInTheDocument()
    expect(screen.getByText('Organization')).toBeInTheDocument()
  })

  test('shows Administration to BCeID users with Manage Users', ({
    render,
    query,
    theme,
    router
  }) => {
    mockUser.isGovernmentUser = false
    mockUser.roles = [{ name: roles.supplier }, { name: roles.manage_users }]
    render(<Navbar />, [query, theme, router])
    expect(screen.getByText('Administration')).toBeInTheDocument()
    expect(screen.queryByText('Transactions')).not.toBeInTheDocument()
  })

  test('shows Transactions to Signing Authority users', ({
    render,
    query,
    theme,
    router
  }) => {
    mockUser.isGovernmentUser = false
    mockUser.roles = [
      { name: roles.supplier },
      { name: roles.signing_authority }
    ]
    render(<Navbar />, [query, theme, router])

    expect(screen.getByText('Transactions')).toBeInTheDocument()
  })

  test('displays compliance reporting for non-government users with compliance reporting role', ({
    render,
    query,
    theme,
    router
  }) => {
    mockUser.isGovernmentUser = false
    mockUser.roles = [
      {
        name: roles.supplier
      },
      {
        name: roles.compliance_reporting
      }
    ]

    render(<Navbar />, [query, theme, router])

    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.queryByText('Organizations')).not.toBeInTheDocument() // Should not be present
    expect(screen.getByText('Transactions')).toBeInTheDocument()
    expect(screen.getByText('ComplianceReporting')).toBeInTheDocument()
    expect(screen.getByText('Organization')).toBeInTheDocument()
  })

  test('renders logout component', ({ render, query, theme, router }) => {
    render(<Navbar />, [query, theme, router])
    expect(screen.getByText('logout')).toBeInTheDocument() // Assuming Logout component has this text
  })

  describe('Initiative agreements tab visibility', () => {
    const mockNavUser = (roleNames: string[], isGovernmentUser: boolean) => {
      const userRoles = roleNames.map((name) => ({ name }))
      mockedUseCurrentUser.mockReturnValue({
        data: { isGovernmentUser, roles: userRoles },
        hasRoles: (role: string) => userRoles.some((r) => r.name === role),
        hasAnyRole: (...roleNames: string[]) =>
          roleNames.some((name) => userRoles.some((r) => r.name === name))
      })
    }

    test.for<[string, string, boolean]>([
      ['Director', roles.director, true],
      ['IA Analyst', roles.ia_analyst, true],
      ['IA Manager', roles.ia_manager, true],
      ['IA Proponent (BCeID)', roles.ia_proponent, false],
      ['IA Signer (BCeID)', roles.ia_signer, false]
    ])(
      'shows tab for %s',
      ([, role, isGovernmentUser], { render, query, theme, router }) => {
        mockNavUser([role], isGovernmentUser)
        render(<Navbar />, [query, theme, router])
        expect(screen.getByText('InitiativeAgreements')).toBeInTheDocument()
      }
    )

    test.for<[string, string, boolean]>([
      ['Analyst (IDIR)', roles.analyst, true],
      ['Compliance Reporting (BCeID)', roles.compliance_reporting, false]
    ])(
      'hides tab for %s',
      ([, role, isGovernmentUser], { render, query, theme, router }) => {
        mockNavUser([role], isGovernmentUser)
        render(<Navbar />, [query, theme, router])
        expect(
          screen.queryByText('InitiativeAgreements')
        ).not.toBeInTheDocument()
      }
    )
  })

  describe('LCJFIP tab visibility', () => {
    const initialFlag = CONFIG.feature_flags.lcjfip

    const mockNavUser = (roleNames: string[], isGovernmentUser: boolean) => {
      const userRoles = roleNames.map((name) => ({ name }))
      mockedUseCurrentUser.mockReturnValue({
        data: { isGovernmentUser, roles: userRoles },
        hasRoles: (role: string) => userRoles.some((r) => r.name === role),
        hasAnyRole: (...roleNames: string[]) =>
          roleNames.some((name) => userRoles.some((r) => r.name === name))
      })
    }

    // Tab labels in menu order.
    const navLabels = () =>
      Array.from(document.querySelectorAll('.NavLink')).map(
        (link) => link.textContent
      )

    test.beforeEach(() => {
      CONFIG.feature_flags.lcjfip = true
    })

    test.afterEach(() => {
      CONFIG.feature_flags.lcjfip = initialFlag
    })

    test.for<[string, string[], boolean]>([
      ['Director', [roles.government, roles.director], true],
      ['IA Analyst', [roles.government, roles.ia_analyst], true],
      ['IA Manager', [roles.government, roles.ia_manager], true],
      [
        'LCJFIP Applicant (BCeID)',
        [roles.supplier, roles.lcjfip_applicant],
        false
      ],
      [
        'LCJFIP Administrator (BCeID)',
        [roles.supplier, roles.lcjfip_applicant, roles.lcjfip_administrator],
        false
      ]
    ])(
      'shows tab for %s',
      ([, userRoles, isGovernmentUser], { render, query, theme, router }) => {
        mockNavUser(userRoles, isGovernmentUser)
        render(<Navbar />, [query, theme, router])
        expect(screen.getByText('LCJFIP')).toBeInTheDocument()
      }
    )

    test.for<[string, string[], boolean]>([
      ['Analyst (IDIR)', [roles.government, roles.analyst], true],
      [
        'Compliance Manager (IDIR)',
        [roles.government, roles.compliance_manager],
        true
      ],
      ['Administrator (IDIR)', [roles.government, roles.administrator], true],
      ['IA Proponent (BCeID)', [roles.supplier, roles.ia_proponent], false],
      [
        'Compliance Reporting (BCeID)',
        [roles.supplier, roles.compliance_reporting],
        false
      ]
    ])(
      'hides tab for %s',
      ([, userRoles, isGovernmentUser], { render, query, theme, router }) => {
        mockNavUser(userRoles, isGovernmentUser)
        render(<Navbar />, [query, theme, router])
        expect(screen.queryByText('LCJFIP')).not.toBeInTheDocument()
      }
    )

    test.for<[string, string[], boolean, string]>([
      [
        'IDIR',
        [roles.government, roles.director, roles.administrator],
        true,
        'Administration'
      ],
      [
        'BCeID',
        [roles.supplier, roles.ia_proponent, roles.lcjfip_applicant],
        false,
        'Organization'
      ]
    ])(
      'places the tab right of Initiative agreements on the %s side',
      (
        [, userRoles, isGovernmentUser, nextTab],
        { render, query, theme, router }
      ) => {
        mockNavUser(userRoles, isGovernmentUser)
        render(<Navbar />, [query, theme, router])
        const labels = navLabels()
        const index = labels.indexOf('LCJFIP')
        expect(labels[index - 1]).toBe('InitiativeAgreements')
        expect(labels[index + 1]).toBe(nextTab)
      }
    )

    test('hides the tab when the LCJFIP flag is off', ({
      render,
      query,
      theme,
      router
    }) => {
      CONFIG.feature_flags.lcjfip = false
      mockNavUser([roles.government, roles.director], true)
      render(<Navbar />, [query, theme, router])
      expect(screen.queryByText('LCJFIP')).not.toBeInTheDocument()
    })
  })
})
