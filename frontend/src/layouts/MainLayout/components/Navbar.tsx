import BCNavbar from '@/components/BCNavbar'
import { FEATURE_FLAGS, isFeatureEnabled } from '@/constants/config'
import {
  bceidComplianceReportRoles,
  lcjfipBceidRoles,
  lcjfipIdirRoles,
  roles
} from '@/constants/roles'
import { ROUTES } from '@/routes/routes'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { HeaderComponent } from './HeaderComponent'
import { UserProfileActions } from './UserProfileActions'
import { GlobalSearch } from '@/components/GlobalSearch/GlobalSearch'
import useMediaQuery from '@mui/material/useMediaQuery'
import useTheme from '@mui/material/styles/useTheme'

import type { NavbarRoute } from '@/components/BCNavbar/types'

type NavItem = NavbarRoute

export const Navbar = () => {
  const { t } = useTranslation()
  const { data: currentUser, hasAnyRole } = useCurrentUser()
  const theme = useTheme()
  const isMobileView = useMediaQuery(theme.breakpoints.down('xl'))

  // Nav Links
  const navMenuItems = useMemo<NavItem[]>(() => {
    const isAdmin = hasAnyRole(roles.administrator, roles.system_admin)
    const isIdirGeneral = hasAnyRole(
      roles.director,
      roles.analyst,
      roles.compliance_manager,
      roles.administrator,
      roles.system_admin
    )
    const canSeeTransactions =
      isIdirGeneral ||
      hasAnyRole(
        roles.compliance_reporting,
        roles.ia_proponent,
        roles.ia_signer,
        roles.transfers,
        roles.signing_authority
      )
    const canSeeComplianceReports =
      isIdirGeneral || hasAnyRole(...bceidComplianceReportRoles)
    const canSeeFuelCodes =
      isIdirGeneral ||
      hasAnyRole(
        roles.compliance_reporting,
        roles.ci_applicant,
        roles.ia_proponent,
        roles.ia_signer,
        roles.lcjfip_applicant,
        roles.lcjfip_administrator
      )
    const canAccessCiApplications =
      isFeatureEnabled(FEATURE_FLAGS.CI_APPLICATIONS) &&
      (isIdirGeneral || hasAnyRole(roles.ci_applicant))
    const fuelCodesDefaultRoute = canAccessCiApplications
      ? ROUTES.CI_APPLICATIONS.LIST
      : currentUser?.isGovernmentUser
        ? `${ROUTES.FUEL_CODES.LIST}?type=current`
        : ROUTES.FUEL_CODES.BULLETINS
    const initiativeAgreementsEnabled = isFeatureEnabled(
      FEATURE_FLAGS.INITIATIVE_AGREEMENTS
    )
    const canSeeInitiativeAgreementsIdir =
      initiativeAgreementsEnabled &&
      hasAnyRole(roles.ia_analyst, roles.ia_manager, roles.director)
    const canSeeInitiativeAgreementsBceid =
      initiativeAgreementsEnabled &&
      hasAnyRole(roles.ia_proponent, roles.ia_signer)
    const lcjfipEnabled = isFeatureEnabled(FEATURE_FLAGS.LCJFIP)
    const canSeeLcjfipIdir = lcjfipEnabled && hasAnyRole(...lcjfipIdirRoles)
    const canSeeLcjfipBceid = lcjfipEnabled && hasAnyRole(...lcjfipBceidRoles)
    const idirRoutes: NavItem[] = [
      { name: t('Dashboard'), route: ROUTES.DASHBOARD },
      { name: t('Organizations'), route: ROUTES.ORGANIZATIONS.LIST },
      {
        name: t('Transactions'),
        route: ROUTES.TRANSACTIONS.LIST,
        hide: !canSeeTransactions
      },
      { name: t('ComplianceReporting'), route: ROUTES.REPORTS.LIST },
      {
        name: t('FuelCodes'),
        route: fuelCodesDefaultRoute,
        // Keep "Fuel codes" highlighted across the tabbed surface
        // (CI applications, My fuel codes, Current, Archived).
        activePaths: [
          ROUTES.FUEL_CODES.LIST,
          ROUTES.FUEL_CODES.BULLETINS,
          ROUTES.CI_APPLICATIONS.LIST
        ]
      },
      {
        name: t('InitiativeAgreements'),
        route: ROUTES.INITIATIVE_AGREEMENTS.LIST,
        hide: !canSeeInitiativeAgreementsIdir
      },
      {
        name: t('LCJFIP'),
        route: ROUTES.LCJFIP.MAIN,
        hide: !canSeeLcjfipIdir
      },
      { name: t('Administration'), route: ROUTES.ADMIN.MAIN, hide: !isAdmin }
    ]
    const bceidRoutes: NavItem[] = [
      { name: t('Dashboard'), route: ROUTES.DASHBOARD },
      {
        name: t('Transactions'),
        route: ROUTES.TRANSACTIONS.LIST,
        hide: !canSeeTransactions
      },
      {
        name: t('ComplianceReporting'),
        route: ROUTES.REPORTS.LIST,
        hide: !canSeeComplianceReports
      },
      {
        name: t('FuelCodes'),
        route: fuelCodesDefaultRoute,
        hide: !canSeeFuelCodes,
        // Keep "Fuel codes" highlighted across the tabbed surface
        // (CI applications, My fuel codes, Current, Archived).
        activePaths: [
          ROUTES.FUEL_CODES.BULLETINS,
          ROUTES.FUEL_CODES.LIST,
          ROUTES.CI_APPLICATIONS.LIST
        ]
      },
      {
        name: t('InitiativeAgreements'),
        route: ROUTES.INITIATIVE_AGREEMENTS.LIST,
        hide: !canSeeInitiativeAgreementsBceid
      },
      {
        name: t('LCJFIP'),
        route: ROUTES.LCJFIP.MAIN,
        hide: !canSeeLcjfipBceid
      },
      { name: t('Organization'), route: ROUTES.ORGANIZATION.ORG },
      {
        name: t('Administration'),
        route: ROUTES.ADMIN.MAIN,
        hide: !hasAnyRole(roles.manage_users)
      }
    ]
    const mobileRoutes: NavItem[] = [
      { name: t('Notifications'), route: ROUTES.NOTIFICATIONS.LIST },
      { name: t('logout'), route: ROUTES.AUTH.LOG_OUT }
    ]

    const activeRoutes: NavItem[] = currentUser?.isGovernmentUser
      ? idirRoutes.filter((item) => {
          if (item.name === t('FuelCodes')) return canSeeFuelCodes
          if (
            [
              t('Dashboard'),
              t('Organizations'),
              t('Transactions'),
              t('ComplianceReporting')
            ].includes(item.name)
          ) {
            return isIdirGeneral
          }
          return true
        })
      : bceidRoutes

    if (isMobileView) {
      activeRoutes.push(...mobileRoutes)
    }
    return activeRoutes
  }, [currentUser, t, isMobileView, hasAnyRole])

  return (
    <BCNavbar
      title={t('title')}
      routes={navMenuItems}
      beta={false}
      data-test="main-layout-navbar"
      headerRightPart={<HeaderComponent key="headerRight" />}
      headerUtilityPart={<GlobalSearch key="headerSearch" />}
      menuRightPart={<UserProfileActions key="menuRight" />}
    />
  )
}
