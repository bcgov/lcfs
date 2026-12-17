import { describe, expect, test } from 'vite-plus/test'
import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'
import {
  canAccessApplicationRoute,
  type RouteAccessFeatureFlags
} from '../routeAccess'

const user = (...names: string[]) => ({
  roles: names.map((name) => ({ name }))
})

type RouteAccessCase = [
  pathname: string,
  actor: ReturnType<typeof user>,
  flags: RouteAccessFeatureFlags,
  expected: boolean
]

describe('application route access', () => {
  test('does not grant Fuel Codes or CI Applications to IA-only IDIR users', () => {
    const iaOnlyIdir = user(roles.government, roles.ia_analyst)
    expect(canAccessApplicationRoute(ROUTES.FUEL_CODES.LIST, iaOnlyIdir)).toBe(
      false
    )
    expect(
      canAccessApplicationRoute(ROUTES.CI_APPLICATIONS.LIST, iaOnlyIdir)
    ).toBe(false)
  })

  test('limits base BCeID access to Dashboard and Organization', () => {
    const baseSupplier = user(roles.supplier)
    expect(canAccessApplicationRoute(ROUTES.DASHBOARD, baseSupplier)).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.ORGANIZATION.ORG, baseSupplier)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.TRANSACTIONS.LIST, baseSupplier)
    ).toBe(false)
    expect(
      canAccessApplicationRoute(ROUTES.FUEL_CODES.BULLETINS, baseSupplier)
    ).toBe(false)
    expect(
      canAccessApplicationRoute(ROUTES.ORGANIZATION.ADD_USER, baseSupplier)
    ).toBe(false)
    expect(
      canAccessApplicationRoute('/organization/add-user/', baseSupplier)
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        '/forms/fuel-supplier-declaration',
        baseSupplier
      )
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.CHARGING_SITES.EQUIPMENT_PROCESSING.replace(':siteId', '12'),
        baseSupplier
      )
    ).toBe(false)
  })

  test('combines only explicitly assigned BCeID feature roles', () => {
    const proponent = user(roles.supplier, roles.ia_proponent, roles.ia_signer)
    expect(canAccessApplicationRoute(ROUTES.TRANSACTIONS.LIST, proponent)).toBe(
      true
    )
    expect(canAccessApplicationRoute(ROUTES.FUEL_CODES.LIST, proponent)).toBe(
      false
    )
    expect(
      canAccessApplicationRoute(ROUTES.FUEL_CODES.BULLETINS, proponent)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.INITIATIVE_AGREEMENTS.LIST, proponent)
    ).toBe(true)
    expect(canAccessApplicationRoute(ROUTES.REPORTS.LIST, proponent)).toBe(
      false
    )
    expect(canAccessApplicationRoute(ROUTES.TRANSACTIONS.ADD, proponent)).toBe(
      false
    )
    expect(canAccessApplicationRoute('/transfers/42', proponent)).toBe(true)
    expect(canAccessApplicationRoute(ROUTES.TRANSFERS.ADD, proponent)).toBe(
      false
    )

    const creditTransfer = user(roles.supplier, roles.transfers)
    expect(
      canAccessApplicationRoute(ROUTES.TRANSFERS.ADD, creditTransfer)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.FUEL_CODES.BULLETINS, creditTransfer)
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        ROUTES.TRANSACTIONS.ADMIN_ADJUSTMENT.ORG_VIEW.replace(
          ':transactionId',
          '123'
        ),
        creditTransfer
      )
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.TRANSACTIONS.ADMIN_ADJUSTMENT.EDIT.replace(
          ':transactionId',
          '123'
        ),
        creditTransfer
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        ROUTES.TRANSACTIONS.INITIATIVE_AGREEMENT.ORG_VIEW.replace(
          ':transactionId',
          '123'
        ),
        creditTransfer
      )
    ).toBe(true)

    const ciApplicant = user(roles.supplier, roles.ci_applicant)
    expect(
      canAccessApplicationRoute(ROUTES.CI_APPLICATIONS.LIST, ciApplicant)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.CI_APPLICATIONS.ADD, ciApplicant)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.FUEL_CODES.BULLETINS, ciApplicant)
    ).toBe(true)

    const signingAuthority = user(roles.supplier, roles.signing_authority)
    expect(
      canAccessApplicationRoute(ROUTES.CI_APPLICATIONS.LIST, signingAuthority)
    ).toBe(false)
    expect(
      canAccessApplicationRoute(ROUTES.TRANSFERS.LIST, signingAuthority)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.TRANSACTIONS.LIST, signingAuthority)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET,
        signingAuthority
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        ROUTES.TRANSACTIONS.ADMIN_ADJUSTMENT.ORG_VIEW.replace(
          ':transactionId',
          '123'
        ),
        signingAuthority
      )
    ).toBe(false)
    expect(canAccessApplicationRoute('/transfers/42', signingAuthority)).toBe(
      true
    )
    const registeredSigningAuthority = {
      ...signingAuthority,
      organization: { orgStatus: { status: 'Registered' } }
    }
    expect(
      canAccessApplicationRoute(
        ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET,
        registeredSigningAuthority
      )
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET,
        signingAuthority
      )
    ).toBe(false)

    const reporting = user(roles.supplier, roles.compliance_reporting)
    expect(canAccessApplicationRoute(ROUTES.REPORTS.LIST, reporting)).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.FUEL_CODES.BULLETINS, reporting)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.CHARGING_SITES.EQUIPMENT_PROCESSING.replace(':siteId', '12'),
        reporting,
        { manageChargingSites: true }
      )
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.CHARGING_SITES.EQUIPMENT_PROCESSING.replace(':siteId', '12'),
        reporting,
        { manageChargingSites: false }
      )
    ).toBe(false)

    const combined = user(
      roles.supplier,
      roles.ia_proponent,
      roles.lcjfip_applicant,
      roles.lcjfip_administrator
    )
    expect(
      canAccessApplicationRoute(ROUTES.INITIATIVE_AGREEMENTS.LIST, combined)
    ).toBe(true)
    expect(canAccessApplicationRoute(ROUTES.LCJFIP.MAIN, combined)).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.FUEL_CODES.BULLETINS, combined)
    ).toBe(true)
    expect(canAccessApplicationRoute(ROUTES.REPORTS.LIST, combined)).toBe(false)
  })

  test('limits the credit market to registered transaction roles', () => {
    const registeredSupplier = {
      ...user(roles.supplier),
      organization: { orgStatus: { status: 'Registered' } }
    }
    expect(
      canAccessApplicationRoute(
        ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET,
        registeredSupplier
      )
    ).toBe(false)

    const registeredTransfer = {
      ...user(roles.supplier, roles.transfers),
      organization: { orgStatus: { status: 'Registered' } }
    }
    expect(
      canAccessApplicationRoute(
        ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET,
        registeredTransfer
      )
    ).toBe(true)

    const unregisteredTransfer = {
      ...user(roles.supplier, roles.transfers),
      organization: { orgStatus: { status: 'Unregistered' } }
    }
    expect(
      canAccessApplicationRoute(
        ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET,
        unregisteredTransfer
      )
    ).toBe(false)
  })

  test('limits Signing Authority to compliance report pages and schedules', () => {
    const signer = user(roles.supplier, roles.signing_authority)
    expect(canAccessApplicationRoute(ROUTES.REPORTS.LIST, signer)).toBe(true)
    expect(
      canAccessApplicationRoute('/compliance-reporting/2024/123', signer)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        '/compliance-reporting/2024/123/supply-of-fuel',
        signer
      )
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.REPORTS.ADD.FSE_REPORTING.replace(
          ':compliancePeriod',
          '2024'
        ).replace(':complianceReportId', '123'),
        signer
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        '/compliance-reporting/2024/123/fse-reporting',
        signer
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(ROUTES.REPORTS.CHARGING_SITE.INDEX, signer)
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        '/compliance-reporting/charging-sites/add',
        signer
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        '/compliance-reporting/charging-sites/123',
        signer
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute('/compliance-reporting/fse/add', signer)
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        ROUTES.REPORTS.ALLOCATION_AGREEMENTS_INDEX,
        signer
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(ROUTES.REPORTS.REPORT_OPENINGS, signer)
    ).toBe(false)
  })

  test('restricts report openings to System Admin', () => {
    expect(
      canAccessApplicationRoute(
        ROUTES.REPORTS.REPORT_OPENINGS,
        user(roles.system_admin)
      )
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.REPORTS.REPORT_OPENINGS,
        user(roles.analyst)
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        ROUTES.REPORTS.REPORT_OPENINGS,
        user(roles.supplier, roles.compliance_reporting)
      )
    ).toBe(false)
  })

  test('applies management feature flags to direct report routes', () => {
    const complianceReporter = user(roles.supplier, roles.compliance_reporting)
    expect(
      canAccessApplicationRoute(
        ROUTES.REPORTS.CHARGING_SITE.INDEX,
        complianceReporter,
        { manageChargingSites: false }
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        ROUTES.REPORTS.CHARGING_SITE.ADD,
        complianceReporter,
        { manageChargingSites: true }
      )
    ).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.REPORTS.MANAGE_FSE, complianceReporter, {
        manageFse: false
      })
    ).toBe(false)
    expect(
      canAccessApplicationRoute(ROUTES.REPORTS.FSE_MAP, complianceReporter, {
        manageFse: true
      })
    ).toBe(true)

    const iaAnalyst = user(roles.government, roles.ia_analyst)
    expect(
      canAccessApplicationRoute(ROUTES.REPORTS.MANAGE_FSE, iaAnalyst, {
        manageFse: false
      })
    ).toBe(false)
    const analyst = user(roles.government, roles.analyst)
    expect(
      canAccessApplicationRoute(ROUTES.REPORTS.MANAGE_FSE, analyst, {
        manageFse: false
      })
    ).toBe(true)
  })

  test('restricts the designated-actions index while retaining IA detail routes', () => {
    const proponent = user(roles.supplier, roles.ia_proponent)
    expect(
      canAccessApplicationRoute(
        ROUTES.INITIATIVE_AGREEMENTS.ACTIONS_LIST,
        proponent
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        ROUTES.INITIATIVE_AGREEMENTS.VIEW.replace(
          ':initiativeAgreementId',
          '123'
        ),
        proponent
      )
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.INITIATIVE_AGREEMENTS.ACTION_VIEW.replace(
          ':initiativeAgreementId',
          '123'
        ).replace(':designatedActionId', '456'),
        proponent
      )
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.INITIATIVE_AGREEMENTS.ACTIONS_LIST,
        user(roles.government, roles.ia_analyst)
      )
    ).toBe(true)
  })

  test('limits IDIR IA roles to IA and LCJFIP while preserving general roles', () => {
    const iaAnalyst = user(roles.government, roles.ia_analyst)
    expect(
      canAccessApplicationRoute(ROUTES.INITIATIVE_AGREEMENTS.LIST, iaAnalyst)
    ).toBe(true)
    expect(canAccessApplicationRoute(ROUTES.LCJFIP.MAIN, iaAnalyst)).toBe(true)
    expect(canAccessApplicationRoute(ROUTES.DASHBOARD, iaAnalyst)).toBe(false)
    expect(canAccessApplicationRoute(ROUTES.TRANSACTIONS.LIST, iaAnalyst)).toBe(
      false
    )

    const director = user(roles.government, roles.director)
    expect(canAccessApplicationRoute(ROUTES.DASHBOARD, director)).toBe(true)
    expect(canAccessApplicationRoute(ROUTES.TRANSACTIONS.LIST, director)).toBe(
      true
    )
    expect(
      canAccessApplicationRoute(ROUTES.INITIATIVE_AGREEMENTS.LIST, director)
    ).toBe(true)
    expect(canAccessApplicationRoute(ROUTES.TRANSACTIONS.ADD, director)).toBe(
      false
    )
    expect(
      canAccessApplicationRoute('/organizations/12/add-user', director)
    ).toBe(false)
    expect(
      canAccessApplicationRoute('/organizations/12/users/42/edit', director)
    ).toBe(false)
    const administrator = user(roles.administrator)
    expect(
      canAccessApplicationRoute('/organizations/12/add-user', administrator)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        '/organizations/12/users/42/edit',
        administrator
      )
    ).toBe(true)

    const analyst = user(roles.government, roles.analyst)
    expect(canAccessApplicationRoute(ROUTES.TRANSACTIONS.ADD, analyst)).toBe(
      true
    )
    expect(canAccessApplicationRoute(ROUTES.TRANSFERS.ADD, director)).toBe(
      false
    )
    expect(
      canAccessApplicationRoute(
        ROUTES.CHARGING_SITES.EQUIPMENT_PROCESSING.replace(':siteId', '12'),
        director
      )
    ).toBe(true)
  })

  test('does not grant Signing Authority access to adjustment or legacy award details', () => {
    const signingAuthority = user(roles.supplier, roles.signing_authority)
    const detailPaths = [
      ROUTES.TRANSACTIONS.ADMIN_ADJUSTMENT.ORG_VIEW.replace(
        ':transactionId',
        '123'
      ),
      ROUTES.TRANSACTIONS.INITIATIVE_AGREEMENT.ORG_VIEW.replace(
        ':transactionId',
        '123'
      )
    ]

    for (const path of detailPaths) {
      expect(canAccessApplicationRoute(path, signingAuthority)).toBe(false)
    }
  })

  test('allows Manage Users into Administration but blocks IDIR admin pages', () => {
    const manager = user(roles.supplier, roles.manage_users)
    expect(canAccessApplicationRoute(ROUTES.ADMIN.MAIN, manager)).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.ORGANIZATION.ADD_USER, manager)
    ).toBe(true)
    expect(canAccessApplicationRoute(ROUTES.ORGANIZATION.USERS, manager)).toBe(
      true
    )
    expect(canAccessApplicationRoute('/organization/users/42', manager)).toBe(
      true
    )
    expect(canAccessApplicationRoute(ROUTES.ADMIN.USERS.LIST, manager)).toBe(
      false
    )

    const baseSupplier = user(roles.supplier)
    expect(
      canAccessApplicationRoute(ROUTES.ORGANIZATION.USERS, baseSupplier)
    ).toBe(true)
    expect(
      canAccessApplicationRoute('/organization/users/42', baseSupplier)
    ).toBe(true)
    expect(
      canAccessApplicationRoute('/organization/users/42/edit', baseSupplier)
    ).toBe(false)
  })

  test('preserves Administrator and System Admin route access', () => {
    for (const role of [roles.administrator, roles.system_admin]) {
      const admin = user(role)
      expect(canAccessApplicationRoute(ROUTES.DASHBOARD, admin)).toBe(true)
      expect(canAccessApplicationRoute(ROUTES.ORGANIZATIONS.LIST, admin)).toBe(
        true
      )
      expect(canAccessApplicationRoute(ROUTES.TRANSACTIONS.LIST, admin)).toBe(
        true
      )
      expect(canAccessApplicationRoute(ROUTES.ADMIN.MAIN, admin)).toBe(true)
    }
  })

  test('keeps the allocation agreement index internal-only', () => {
    expect(
      canAccessApplicationRoute(
        ROUTES.REPORTS.ALLOCATION_AGREEMENTS_INDEX,
        user(roles.supplier, roles.compliance_reporting)
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        ROUTES.REPORTS.ALLOCATION_AGREEMENTS_INDEX,
        user(roles.analyst)
      )
    ).toBe(true)
  })

  test('scopes user search destinations to profiles the role can open', () => {
    expect(
      canAccessApplicationRoute(
        '/organizations/42/users/8',
        user(roles.analyst)
      )
    ).toBe(true)
    expect(
      canAccessApplicationRoute('/admin/users/8', user(roles.analyst))
    ).toBe(false)
    expect(
      canAccessApplicationRoute('/admin/users/8', user(roles.administrator))
    ).toBe(true)
  })

  test('keeps BCeID Manage Users on singular organization routes', () => {
    const manager = user(roles.supplier, roles.manage_users)
    const baseSupplier = user(roles.supplier)
    expect(
      canAccessApplicationRoute(
        ROUTES.ORGANIZATIONS.VIEW.replace(':orgID', '42'),
        manager
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        ROUTES.ORGANIZATIONS.VIEW.replace(':orgID', '42'),
        baseSupplier
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(ROUTES.ORGANIZATION.ADD_USER, manager)
    ).toBe(true)
    expect(
      canAccessApplicationRoute(
        ROUTES.ORGANIZATIONS.ADD_USER.replace(':orgID', '42'),
        manager
      )
    ).toBe(false)
    expect(
      canAccessApplicationRoute(
        ROUTES.ORGANIZATIONS.EDIT_USER.replace(':orgID', '42').replace(
          ':userID',
          '8'
        ),
        manager
      )
    ).toBe(false)
  })

  const marketData = ROUTES.PUBLIC_MARKET_DATA
  const missingReports = ROUTES.REPORTS.ORGANIZATIONS_MISSING_REPORTS
  const reporter = user(roles.supplier, roles.compliance_reporting)
  const analyst = user(roles.government, roles.analyst)
  const iaAnalyst = user(roles.government, roles.ia_analyst)
  const admin = user(roles.government, roles.administrator)
  const systemAdmin = user(roles.government, roles.system_admin)
  const applicant = user(roles.supplier, roles.ci_applicant)
  const fuelCodeView = '/fuel-codes/12/view'
  const routeMatrix: RouteAccessCase[] = [
    [marketData, reporter, { publicMarketData: true }, true],
    [marketData, user(roles.government), { publicMarketData: false }, false],
    [marketData, admin, { publicMarketData: false }, true],
    [marketData, systemAdmin, { publicMarketData: false }, false],
    [missingReports, analyst, {}, true],
    [missingReports, reporter, {}, false],
    [missingReports, iaAnalyst, {}, false],
    [fuelCodeView, applicant, {}, true],
    [fuelCodeView, reporter, {}, false],
    [fuelCodeView, analyst, {}, true],
    ['/fuel-codes/12', applicant, {}, false],
    [ROUTES.FUEL_CODES.ADD, applicant, {}, false],
    [ROUTES.FUEL_CODES.LIST, applicant, {}, false]
  ]

  test.each(routeMatrix)('%s', (pathname, actor, flags, expected) =>
    expect(canAccessApplicationRoute(pathname, actor, flags)).toBe(expected)
  )
})
