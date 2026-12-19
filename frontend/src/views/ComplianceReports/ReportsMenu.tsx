import BCBox from '@/components/BCBox'
import { FEATURE_FLAGS, isFeatureEnabled } from '@/constants/config'
import { ROUTES } from '@/routes/routes'
import breakpoints from '@/themes/base/breakpoints'
import AppBar from '@mui/material/AppBar'
import Tab from '@mui/material/Tab'
import Tabs from '@mui/material/Tabs'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import { Role } from '@/components/Role'
import { idirGeneralRoles, roles } from '@/constants/roles'
import { ComplianceReports } from './ComplianceReports'
import { FloatingAlert } from '@/components/BCAlert'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import type { SyntheticEvent } from 'react'
import type { TabsProps } from '@mui/material/Tabs'

interface ReportTab {
  key: string
  label: string
  path: string
}

function a11yProps(index: number) {
  return {
    id: `full-width-tab-${index}`,
    'aria-controls': `full-width-admin-tabs-${index}`
  }
}

function getActiveTabIndex(pathname: string, tabs: ReportTab[]) {
  const exactIndex = tabs.findIndex(
    (tab) => pathname === tab.path || pathname === `${tab.path}/`
  )
  if (exactIndex !== -1) {
    return exactIndex
  }

  const prefixIndex = tabs
    .map((tab, index) => ({ tab, index }))
    .filter(
      ({ tab }) => pathname === tab.path || pathname.startsWith(`${tab.path}/`)
    )
    .sort((a, b) => b.tab.path.length - a.tab.path.length)[0]?.index

  return prefixIndex === undefined ? 0 : prefixIndex
}

export function ReportsMenu() {
  const { t } = useTranslation(['report'])
  const alertRef = useRef(null)
  const [tabsOrientation, setTabsOrientation] =
    useState<TabsProps['orientation']>('horizontal')
  const navigate = useNavigate()
  const location = useLocation()
  const { hasAnyRole, hasRoles } = useCurrentUser()
  const isIDIR = hasAnyRole(...idirGeneralRoles)
  const hasComplianceReporting = hasRoles(roles.compliance_reporting)
  const canAccessChargingSitesTab =
    isIDIR ||
    (hasComplianceReporting &&
      isFeatureEnabled(FEATURE_FLAGS.MANAGE_CHARGING_SITES))
  const canAccessFseTab =
    isIDIR ||
    (hasComplianceReporting && isFeatureEnabled(FEATURE_FLAGS.MANAGE_FSE))
  const isSystemAdmin = hasRoles(roles.system_admin)

  const tabs = useMemo(() => {
    const baseTabs: ReportTab[] = [
      {
        key: 'complianceReports',
        label: t('tabs.complianceReporting'),
        path: ROUTES.REPORTS.LIST
      }
    ]

    if (isIDIR) {
      baseTabs.push({
        key: 'organizationsMissingReports',
        label: t('tabs.organizationsMissingReports'),
        path: ROUTES.REPORTS.ORGANIZATIONS_MISSING_REPORTS
      })
      baseTabs.push({
        key: 'allocationAgreements',
        label: t('tabs.allocationAgreements'),
        path: ROUTES.REPORTS.ALLOCATION_AGREEMENTS_INDEX
      })
    }

    if (canAccessChargingSitesTab) {
      baseTabs.push({
        key: 'chargingSites',
        label: isIDIR ? t('tabs.chargingSites') : t('tabs.manageChargingSites'),
        path: ROUTES.REPORTS.CHARGING_SITE.INDEX
      })
    }

    if (canAccessFseTab) {
      baseTabs.push({
        key: 'manageFSE',
        label: isIDIR ? t('tabs.fseIndex') : t('tabs.manageFSE'),
        path: ROUTES.REPORTS.MANAGE_FSE
      })
      baseTabs.push({
        key: 'fseMap',
        label: t('tabs.fseMap'),
        path: ROUTES.REPORTS.FSE_MAP
      })
    }

    if (isSystemAdmin) {
      baseTabs.push({
        key: 'reportOpenings',
        label: t('tabs.reportOpenings'),
        path: ROUTES.REPORTS.REPORT_OPENINGS
      })
    }

    return baseTabs
  }, [canAccessChargingSitesTab, canAccessFseTab, isSystemAdmin, isIDIR, t])

  const tabIndex = useMemo(
    () => getActiveTabIndex(location.pathname, tabs),
    [location.pathname, tabs]
  )

  useEffect(() => {
    function handleTabsOrientation() {
      return window.innerWidth < breakpoints.values.lg
        ? setTabsOrientation('vertical')
        : setTabsOrientation('horizontal')
    }
    window.addEventListener('resize', handleTabsOrientation)
    handleTabsOrientation()
    return () => window.removeEventListener('resize', handleTabsOrientation)
  }, [])

  const handleSetTabValue = (_event: SyntheticEvent, newValue: number) => {
    const tab = tabs[newValue]
    if (tab) navigate(tab.path)
  }

  // Determine what content to render based on current route
  const renderContent = () => {
    if (
      location.pathname.startsWith(ROUTES.REPORTS.ALLOCATION_AGREEMENTS_INDEX)
    ) {
      return (
        <Role roles={idirGeneralRoles}>
          <Outlet />
        </Role>
      )
    }

    if (
      location.pathname.startsWith(ROUTES.REPORTS.ORGANIZATIONS_MISSING_REPORTS)
    ) {
      return (
        <Role roles={idirGeneralRoles}>
          <Outlet />
        </Role>
      )
    }

    if (location.pathname.includes('/charging-sites')) {
      return (
        <Role roles={[...idirGeneralRoles, roles.compliance_reporting]}>
          <Outlet context={{ alertRef }} />
        </Role>
      )
    }

    if (location.pathname.includes('/fse')) {
      return (
        <Role roles={[...idirGeneralRoles, roles.compliance_reporting]}>
          <Outlet context={{ alertRef }} />
        </Role>
      )
    }

    if (location.pathname.includes('/report-openings')) {
      return (
        <Role roles={[roles.system_admin]}>
          <Outlet />
        </Role>
      )
    }

    // Default to compliance reports
    return <ComplianceReports />
  }

  return (
    <BCBox sx={{ bgcolor: 'background.paper' }}>
      {tabs.length > 1 && (
        <AppBar position="static" sx={{ boxShadow: 'none', border: 'none' }}>
          <Tabs
            sx={{
              background: 'rgb(0, 0, 0, 0.08)',
              width: 'fit-content',
              maxWidth: '100%',
              '& .MuiTabs-flexContainer': { flexWrap: 'nowrap' }
            }}
            orientation={tabsOrientation}
            variant="scrollable"
            scrollButtons="auto"
            value={tabIndex}
            aria-label="Tabs for selection of administration options"
            onChange={handleSetTabValue}
          >
            {tabs.map((tab, index) => (
              <Tab
                key={tab.key}
                label={tab.label}
                sx={{ flex: '0 0 auto', whiteSpace: 'nowrap', px: 2 }}
                {...a11yProps(index)}
              />
            ))}
          </Tabs>
        </AppBar>
      )}
      <FloatingAlert ref={alertRef} data-test="alert-box" />
      <BCBox
        id={`full-width-admin-tabs-${tabIndex}`}
        role="tabpanel"
        aria-labelledby={`full-width-tab-${tabIndex}`}
        sx={{ pt: 3 }}
      >
        {renderContent()}
      </BCBox>
    </BCBox>
  )
}
