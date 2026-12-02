import { describe, expect, test } from 'vite-plus/test'
import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'
import { canAccessApplicationRoute } from '../routeAccess'

const user = (...names: string[]) => ({
  roles: names.map((name) => ({ name }))
})

describe('application route access', () => {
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

    const reporting = user(roles.supplier, roles.compliance_reporting)
    expect(canAccessApplicationRoute(ROUTES.REPORTS.LIST, reporting)).toBe(true)
    expect(
      canAccessApplicationRoute(ROUTES.FUEL_CODES.BULLETINS, reporting)
    ).toBe(true)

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
    const administrator = user(roles.administrator)
    expect(
      canAccessApplicationRoute('/organizations/12/add-user', administrator)
    ).toBe(false)

    const analyst = user(roles.government, roles.analyst)
    expect(canAccessApplicationRoute(ROUTES.TRANSACTIONS.ADD, analyst)).toBe(
      true
    )
    expect(canAccessApplicationRoute(ROUTES.TRANSFERS.ADD, director)).toBe(
      false
    )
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
})
