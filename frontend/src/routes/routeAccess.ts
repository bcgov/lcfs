import { matchPath } from 'react-router-dom'
import {
  bceidTransactionRoles,
  idirGeneralRoles,
  roles
} from '@/constants/roles'
import { FEATURE_FLAGS, isFeatureEnabled } from '@/constants/config'
import { ORGANIZATION_STATUSES } from '@/constants/statuses'
import { ROUTES } from './routes'

export type RouteAccessUser = {
  roles?: Array<{ name?: string | null }>
  organization?: { orgStatus?: { status?: string | null } | null } | null
  userProfileId?: number | string | null
}

export type RouteAccessFeatureFlags = {
  manageChargingSites?: boolean
  manageFse?: boolean
  publicMarketData?: boolean
}

const iaStaffRoles = [roles.ia_analyst, roles.ia_manager]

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
  rawPathname: string,
  user: RouteAccessUser,
  featureFlags: RouteAccessFeatureFlags = {}
) => {
  // Match React Router's treatment of case and trailing slashes.
  const pathname = rawPathname.toLowerCase().replace(/\/+$/, '') || '/'
  const isBceid = hasAnyRole(user, [roles.supplier])
  const isIdirGeneral = hasAnyRole(user, idirGeneralRoles)
  const isIaRole = hasAnyRole(user, iaStaffRoles)
  const isDirector = hasAnyRole(user, [roles.director])
  const isSigningAuthority = hasAnyRole(user, [roles.signing_authority])
  const isBceidTransactionReader = hasAnyRole(user, bceidTransactionRoles)
  const canReadTransactions = isIdirGeneral || isBceidTransactionReader
  const canReadTransferHistory = canReadTransactions || isSigningAuthority
  const canManageChargingSites =
    isIdirGeneral ||
    (hasAnyRole(user, [roles.compliance_reporting]) &&
      (featureFlags.manageChargingSites ??
        isFeatureEnabled(FEATURE_FLAGS.MANAGE_CHARGING_SITES)))
  const canManageFse =
    isIdirGeneral ||
    (hasAnyRole(user, [roles.compliance_reporting]) &&
      (featureFlags.manageFse ?? isFeatureEnabled(FEATURE_FLAGS.MANAGE_FSE)))
  const canReadCreditMarket =
    isIdirGeneral ||
    (isBceid &&
      user.organization?.orgStatus?.status ===
        ORGANIZATION_STATUSES.REGISTERED &&
      (isBceidTransactionReader || isSigningAuthority))

  if (pathname === ROUTES.DASHBOARD) return isBceid || isIdirGeneral

  if (isPathWithin(pathname, ROUTES.ADMIN.MAIN)) {
    const selfProfile = pathname.match(/^\/admin\/users\/(\d+)$/)
    if (
      selfProfile &&
      hasAnyRole(user, [roles.government]) &&
      String(user.userProfileId ?? '') === selfProfile[1]
    ) {
      return true
    }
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
    return hasAnyRole(user, [roles.administrator])
  }
  if (isPathWithin(pathname, ROUTES.ORGANIZATION.ORG)) return isBceid
  if (isPathWithin(pathname, ROUTES.ORGANIZATIONS.LIST)) return isIdirGeneral

  const adjustmentRoutes = ROUTES.TRANSACTIONS.ADMIN_ADJUSTMENT
  if (matchPath(adjustmentRoutes.ORG_VIEW, pathname)) {
    return canReadTransactions
  }
  if (
    matchPath(adjustmentRoutes.VIEW, pathname) ||
    matchPath(adjustmentRoutes.EDIT, pathname)
  ) {
    return isIdirGeneral
  }

  if (pathname === ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET_AUDIT_LOG) {
    return isIdirGeneral
  }
  if (pathname === ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET) {
    return canReadCreditMarket
  }

  if (
    pathname === ROUTES.TRANSACTIONS.ADD ||
    pathname.startsWith('/transactions/edit/')
  ) {
    return hasAnyRole(user, [roles.analyst])
  }

  const legacyAwardRoutes = ROUTES.TRANSACTIONS.INITIATIVE_AGREEMENT
  if (matchPath(legacyAwardRoutes.EDIT, pathname)) {
    return isIaRole || isDirector || hasAnyRole(user, [roles.analyst])
  }
  if (matchPath(legacyAwardRoutes.VIEW, pathname)) {
    return isIdirGeneral || isIaRole
  }
  if (matchPath(legacyAwardRoutes.ORG_VIEW, pathname)) {
    return canReadTransactions || isIaRole
  }

  if (
    pathname === ROUTES.TRANSFERS.ADD ||
    pathname.startsWith('/transfers/edit/')
  ) {
    return hasAnyRole(user, [roles.transfers])
  }

  if (pathname === ROUTES.TRANSFERS.LIST) {
    return canReadTransferHistory
  }
  if (/^\/transfers\/[^/]+$/.test(pathname)) {
    return canReadTransactions || hasAnyRole(user, [roles.signing_authority])
  }

  if (pathname === ROUTES.TRANSACTIONS.LIST) {
    return canReadTransferHistory
  }
  if (
    isPathWithin(pathname, ROUTES.TRANSACTIONS.LIST) ||
    /^\/transactions\/[^/]+$/.test(pathname)
  ) {
    return canReadTransactions
  }

  if (matchPath(ROUTES.CHARGING_SITES.EQUIPMENT_PROCESSING, pathname)) {
    return isIdirGeneral
  }
  if (pathname === ROUTES.REPORTS.REPORT_OPENINGS) {
    return hasAnyRole(user, [roles.system_admin])
  }
  if (isPathWithin(pathname, ROUTES.REPORTS.CHARGING_SITE.INDEX)) {
    return canManageChargingSites
  }
  if (
    isPathWithin(pathname, ROUTES.REPORTS.MANAGE_FSE) ||
    pathname === ROUTES.REPORTS.FSE_MAP
  ) {
    return canManageFse
  }
  const reportViewMatch = matchPath(ROUTES.REPORTS.VIEW, pathname)
  const isConcreteReportView =
    reportViewMatch !== null &&
    /^\d{4}$/.test(reportViewMatch.params.compliancePeriod ?? '') &&
    /^\d+$/.test(reportViewMatch.params.complianceReportId ?? '')
  const signingAuthorityScheduleRoutes = Object.values(
    ROUTES.REPORTS.ADD
  ).filter((route) => route !== ROUTES.REPORTS.ADD.FSE_REPORTING)
  if (
    hasAnyRole(user, [roles.signing_authority]) &&
    (pathname === ROUTES.REPORTS.LIST ||
      isConcreteReportView ||
      signingAuthorityScheduleRoutes.some(
        (route) => matchPath(route, pathname) !== null
      ))
  ) {
    return true
  }
  if (isPathWithin(pathname, ROUTES.REPORTS.ALLOCATION_AGREEMENTS_INDEX)) {
    return isIdirGeneral
  }
  if (pathname === ROUTES.REPORTS.ORGANIZATIONS_MISSING_REPORTS) {
    return isIdirGeneral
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
  if (matchPath(ROUTES.FUEL_CODES.VIEW, pathname)) {
    return isIdirGeneral || hasAnyRole(user, [roles.ci_applicant])
  }
  // /fuel-codes is the internal fuel-code management grid. BCeID users' Fuel
  // Codes tab opens public bulletins instead; CI applicants get their own list.
  if (isPathWithin(pathname, ROUTES.FUEL_CODES.LIST)) return isIdirGeneral

  const ciApplicationEditMatch = matchPath(
    ROUTES.CI_APPLICATIONS.EDIT,
    pathname
  )
  if (
    ciApplicationEditMatch &&
    /^\d+$/.test(ciApplicationEditMatch.params.ciApplicationId ?? '') &&
    isSigningAuthority
  ) {
    return true
  }
  if (isPathWithin(pathname, ROUTES.CI_APPLICATIONS.LIST)) {
    return isIdirGeneral || hasAnyRole(user, [roles.ci_applicant])
  }

  if (pathname === ROUTES.INITIATIVE_AGREEMENTS.ACTIONS_LIST) {
    return isIaRole || isDirector
  }
  if (pathname === ROUTES.INITIATIVE_AGREEMENTS.NEW) {
    return isIaRole || isDirector
  }
  if (
    matchPath(ROUTES.INITIATIVE_AGREEMENTS.VIEW, pathname) ||
    matchPath(ROUTES.INITIATIVE_AGREEMENTS.ACTION_VIEW, pathname)
  ) {
    return (
      isIaRole ||
      isDirector ||
      hasAnyRole(user, [roles.ia_proponent, roles.ia_signer])
    )
  }
  if (pathname === ROUTES.INITIATIVE_AGREEMENTS.LIST) {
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
    matchPath(ROUTES.FORMS.VIEW_AUTHENTICATED, pathname) ||
    isPathWithin(pathname, ROUTES.RELEASE_NOTES)
  ) {
    return true
  }
  if (pathname === ROUTES.PUBLIC_MARKET_DATA) {
    return (
      (featureFlags.publicMarketData ??
        isFeatureEnabled(FEATURE_FLAGS.PUBLIC_MARKET_DATA)) ||
      hasAnyRole(user, [roles.administrator])
    )
  }
  if (isPathWithin(pathname, ROUTES.CREDIT_MARKET)) {
    return isIdirGeneral
  }

  return false
}

export const getApplicationLandingRoute = (
  user: RouteAccessUser,
  enabled: { initiativeAgreements: boolean; lcjfip: boolean }
) => {
  if (canAccessApplicationRoute(ROUTES.DASHBOARD, user)) {
    return ROUTES.DASHBOARD
  }
  if (hasAnyRole(user, iaStaffRoles)) {
    if (enabled.initiativeAgreements) return ROUTES.INITIATIVE_AGREEMENTS.LIST
    if (enabled.lcjfip) return ROUTES.LCJFIP.MAIN
  }
  return ROUTES.AUTH.UNAUTHORIZED
}
