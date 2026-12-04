import { roles } from '@/constants/roles'
import { ROUTES } from './routes'

export type RouteAccessUser = {
  roles?: Array<{ name?: string | null }>
}

const idirGeneralRoles = [
  roles.director,
  roles.analyst,
  roles.compliance_manager,
  roles.administrator,
  roles.system_admin
]

const bceidTransactionRoles = [
  roles.compliance_reporting,
  roles.ia_proponent,
  roles.ia_signer,
  roles.transfers
]

const bceidFuelCodeRoles = [
  roles.compliance_reporting,
  roles.ci_applicant,
  roles.ia_proponent,
  roles.ia_signer,
  roles.lcjfip_applicant,
  roles.lcjfip_administrator
]

const hasAnyRole = (user: RouteAccessUser, allowed: string[]) =>
  user.roles?.some((role) => role.name && allowed.includes(role.name)) ?? false

const isPathWithin = (pathname: string, route: string) =>
  pathname === route || pathname.startsWith(`${route}/`)

/** Returns whether an authenticated user may open a private application route. */
export const canAccessApplicationRoute = (
  pathname: string,
  user: RouteAccessUser
) => {
  const isBceid = hasAnyRole(user, [roles.supplier])
  const isIdirGeneral = hasAnyRole(user, idirGeneralRoles)
  const isIaRole = hasAnyRole(user, [roles.ia_analyst, roles.ia_manager])
  const isDirector = hasAnyRole(user, [roles.director])

  if (pathname === ROUTES.DASHBOARD) return isBceid || isIdirGeneral

  if (isPathWithin(pathname, ROUTES.ADMIN.MAIN)) {
    if (pathname === ROUTES.ADMIN.MAIN && isBceid) {
      return hasAnyRole(user, [roles.manage_users])
    }
    return hasAnyRole(user, [roles.administrator, roles.system_admin])
  }

  if (pathname === ROUTES.ORGANIZATION.ADD_USER) {
    return hasAnyRole(user, [roles.manage_users])
  }
  if (isPathWithin(pathname, ROUTES.ORGANIZATION.USERS)) {
    if (pathname.endsWith('/edit')) {
      return hasAnyRole(user, [roles.manage_users])
    }
    return isBceid
  }
  if (
    /^\/organizations\/[^/]+\/(add-user|users\/[^/]+\/edit)$/.test(pathname)
  ) {
    return hasAnyRole(user, [roles.manage_users])
  }
  if (isPathWithin(pathname, ROUTES.ORGANIZATION.ORG)) return isBceid
  if (isPathWithin(pathname, ROUTES.ORGANIZATIONS.LIST)) return isIdirGeneral

  if (
    pathname.startsWith('/admin-adjustment') ||
    pathname.startsWith('/org-admin-adjustment')
  ) {
    return isIdirGeneral
  }

  if (
    pathname.startsWith(ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET) ||
    pathname.startsWith(ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET_AUDIT_LOG)
  ) {
    return isIdirGeneral
  }

  if (
    pathname === ROUTES.TRANSACTIONS.ADD ||
    pathname.startsWith('/transactions/edit/')
  ) {
    return hasAnyRole(user, [roles.analyst])
  }

  if (
    pathname.startsWith('/initiative-agreement/') ||
    pathname.startsWith('/org-initiative-agreement/')
  ) {
    return (
      isDirector ||
      isIaRole ||
      hasAnyRole(user, [roles.ia_proponent, roles.ia_signer])
    )
  }

  if (
    pathname === ROUTES.TRANSFERS.ADD ||
    pathname.startsWith('/transfers/edit/')
  ) {
    return hasAnyRole(user, [roles.transfers])
  }

  if (
    pathname === ROUTES.TRANSFERS.LIST ||
    /^\/transfers\/[^/]+$/.test(pathname)
  ) {
    return isIdirGeneral || hasAnyRole(user, bceidTransactionRoles)
  }

  if (
    isPathWithin(pathname, ROUTES.TRANSACTIONS.LIST) ||
    /^\/transactions\/[^/]+$/.test(pathname)
  ) {
    return isIdirGeneral || hasAnyRole(user, bceidTransactionRoles)
  }

  if (isPathWithin(pathname, ROUTES.REPORTS.LIST)) {
    return isIdirGeneral || hasAnyRole(user, [roles.compliance_reporting])
  }

  if (isPathWithin(pathname, ROUTES.FUEL_CODES.MY_LIST)) {
    return hasAnyRole(user, [roles.ci_applicant])
  }
  if (isPathWithin(pathname, ROUTES.FUEL_CODES.BULLETINS)) {
    return isIdirGeneral || hasAnyRole(user, bceidFuelCodeRoles)
  }
  // /fuel-codes is the internal fuel-code management grid. BCeID users' Fuel
  // Codes tab opens public bulletins instead; CI applicants get their own list.
  if (isPathWithin(pathname, ROUTES.FUEL_CODES.LIST)) return isIdirGeneral

  if (isPathWithin(pathname, ROUTES.CI_APPLICATIONS.LIST)) {
    return isIdirGeneral || hasAnyRole(user, [roles.ci_applicant])
  }

  if (isPathWithin(pathname, ROUTES.INITIATIVE_AGREEMENTS.LIST)) {
    return (
      isDirector ||
      isIaRole ||
      hasAnyRole(user, [roles.ia_proponent, roles.ia_signer])
    )
  }

  if (isPathWithin(pathname, ROUTES.LCJFIP.MAIN)) {
    return (
      isDirector ||
      isIaRole ||
      hasAnyRole(user, [roles.lcjfip_applicant, roles.lcjfip_administrator])
    )
  }

  if (
    isPathWithin(pathname, ROUTES.NOTIFICATIONS.LIST) ||
    isPathWithin(pathname, ROUTES.FORMS.VIEW_AUTHENTICATED) ||
    isPathWithin(pathname, ROUTES.RELEASE_NOTES)
  ) {
    return true
  }
  if (isPathWithin(pathname, ROUTES.CREDIT_MARKET)) {
    return isIdirGeneral
  }

  return false
}
