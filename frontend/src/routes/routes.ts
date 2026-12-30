/**
 * This file contains all the routes used in the application.
 */

export const ROUTES = {
  DASHBOARD: '/',
  API_DOCS: '/docs',
  PUBLIC_DASHBOARD: '/public',
  CREDIT_CALCULATOR: '/credit-calculator',
  CALCULATION_DATA: '/calculation-data',
  APPROVED_CARBON_INTENSITIES: '/approved-carbon-intensities',
  FILE_SUBMISSION: '/file-submissions',
  CREDIT_MARKET: '/credit-market',
  PUBLIC_MARKET_DATA: '/market-data',

  AUTH: {
    LOGIN: '/login',
    UNAUTHORIZED: '/unauthorized',
    LOG_OUT: '/log-out'
  },

  TRANSACTIONS: {
    LIST: '/transactions',
    CREDIT_TRADING_MARKET: '/transactions/credit-trading-market',
    CREDIT_TRADING_MARKET_AUDIT_LOG:
      '/transactions/credit-trading-market-audit-log',
    LIST_HIGHLIGHTED: '/transactions/?hid=:hid',
    ADD: '/transactions/add',
    EDIT: '/transactions/edit/:transactionId',
    VIEW: '/transactions/:transactionId',
    ADMIN_ADJUSTMENT: {
      VIEW: '/admin-adjustment/:transactionId',
      ORG_VIEW: '/org-admin-adjustment/:transactionId',
      EDIT: '/admin-adjustment/edit/:transactionId'
    },
    INITIATIVE_AGREEMENT: {
      VIEW: '/initiative-agreement/:transactionId',
      ORG_VIEW: '/org-initiative-agreement/:transactionId',
      EDIT: '/initiative-agreement/edit/:transactionId'
    }
  },

  TRANSFERS: {
    LIST: '/transfers',
    ADD: '/transfers/add',
    EDIT: '/transfers/edit/:transferId',
    VIEW: '/transfers/:transferId'
  },

  ORGANIZATION: {
    ORG: '/organization',
    USERS: '/organization/users',
    ADD_USER: '/organization/add-user',
    VIEW_USER: '/organization/users/:userID',
    EDIT_USER: '/organization/users/:userID/edit',
    CREDIT_LEDGER: '/organization/credit-ledger',
    COMMENT_LOG: '/organization/comment-log'
  },

  ORGANIZATIONS: {
    LIST: '/organizations',
    ADD: '/organizations/add-org',
    VIEW: '/organizations/:orgID',
    EDIT: '/organizations/:orgID/edit-org',
    ADD_USER: '/organizations/:orgID/add-user',
    VIEW_USER: '/organizations/:orgID/users/:userID',
    EDIT_USER: '/organizations/:orgID/users/:userID/edit',
    USERS: '/organizations/:orgID/users',
    CREDIT_LEDGER: '/organizations/:orgID/credit-ledger',
    PENALTY_LOG: '/organizations/:orgID/penalty-log',
    PENALTY_LOG_MANAGE: '/organizations/:orgID/penalty-log/manage',
    SUPPLY_HISTORY: '/organizations/:orgID/supply-history',
    ALLOCATION_AGREEMENTS: '/organizations/:orgID/allocation-agreements',
    COMPLIANCE_TRACKING: '/organizations/:orgID/compliance-tracking',
    COMMENT_LOG: '/organizations/:orgID/comment-log'
  },

  REPORTS: {
    LIST: '/compliance-reporting',
    ORGANIZATIONS_MISSING_REPORTS:
      '/compliance-reporting/organizations-missing-reports',
    VIEW: '/compliance-reporting/:compliancePeriod/:complianceReportId',
    COMPARE: '/compare-reporting',
    REPORT_OPENINGS: '/compliance-reporting/report-openings',
    ALLOCATION_AGREEMENTS_INDEX: '/compliance-reporting/allocation-agreements',
    CHARGING_SITE: {
      INDEX: '/compliance-reporting/charging-sites',
      VIEW: '/compliance-reporting/charging-sites/:siteId',
      EDIT: '/compliance-reporting/charging-sites/:siteId/edit',
      ADD: '/compliance-reporting/charging-sites/add'
    },
    MANAGE_FSE: '/compliance-reporting/fse',
    FSE_MAP: '/compliance-reporting/fse-map',
    ADD_FSE: '/compliance-reporting/fse/add',
    EDIT_FSE: '/compliance-reporting/fse/:fseId/edit',
    ADD: {
      SUPPLY_OF_FUEL:
        '/compliance-reporting/:compliancePeriod/:complianceReportId/supply-of-fuel',
      FINAL_SUPPLY_EQUIPMENTS:
        '/compliance-reporting/:compliancePeriod/:complianceReportId/final-supply-equipments',
      FSE_REPORTING:
        '/compliance-reporting/:compliancePeriod/:complianceReportId/fse-reporting',
      ALLOCATION_AGREEMENTS:
        '/compliance-reporting/:compliancePeriod/:complianceReportId/allocation-agreements',
      NOTIONAL_TRANSFERS:
        '/compliance-reporting/:compliancePeriod/:complianceReportId/notional-transfers',
      OTHER_USE_FUELS:
        '/compliance-reporting/:compliancePeriod/:complianceReportId/fuels-other-use',
      FUEL_EXPORTS:
        '/compliance-reporting/:compliancePeriod/:complianceReportId/fuel-exports'
    }
  },

  NOTIFICATIONS: {
    LIST: '/notifications',
    SETTINGS: '/notifications/configure'
  },

  ADMIN: {
    MAIN: '/admin',
    USERS: {
      LIST: '/admin/users',
      ADD: '/admin/users/add-user',
      VIEW: '/admin/users/:userID',
      EDIT: '/admin/users/:userID/edit-user'
    },
    SEEDED_USER_ASSOCIATION: '/admin/seeded-user-association',
    USER_ACTIVITY: '/admin/user-activity',
    USER_LOGIN_HISTORY: '/admin/user-login-history',
    AUDIT_LOG: {
      LIST: '/admin/audit-log',
      VIEW: '/admin/audit-log/:auditLogId'
    },
    LOGIN_SCREEN_BACKGROUND: '/admin/login-screen-background',
    RELEASE_NOTES: '/admin/release-notes',
    FEATURE_FLAGS: '/admin/feature-flags'
  },

  FUEL_CODES: {
    LIST: '/fuel-codes',
    ADD: '/fuel-codes/add-fuel-code',
    VIEW: '/fuel-codes/:fuelCodeID/view',
    EDIT: '/fuel-codes/:fuelCodeID',
    EXPORT: '/fuel-codes/export',
    BULLETINS: '/fuel-codes-bulletins',
    MY_LIST: '/fuel-codes/my-fuel-codes'
  },

  CI_APPLICATIONS: {
    LIST: '/ci-applications',
    ADD: '/ci-applications/add',
    EDIT: '/ci-applications/:ciApplicationId'
  },

  CHARGING_SITES: {
    EQUIPMENT_PROCESSING: '/charging-sites/:siteId/equipment-processing'
  },

  INITIATIVE_AGREEMENTS: {
    LIST: '/initiative-agreements',
    // Static, so the router ranks it above the :initiativeAgreementId
    // pattern beneath it.
    ACTIONS_LIST: '/initiative-agreements/designated-actions',
    NEW: '/initiative-agreements/new',
    VIEW: '/initiative-agreements/:initiativeAgreementId',
    ACTION_VIEW:
      '/initiative-agreements/:initiativeAgreementId/designated-actions/:designatedActionId'
  },

  // Low carbon jet fuel incentive program. Nested under /jet-fuel so the
  // breadcrumb reads Home > Jet fuel > LCJFIP, as in the wireframe (#5488).
  LCJFIP: {
    MAIN: '/jet-fuel/lcjfip',
    // The application form (#5532). The breadcrumb skips the structural
    // segments: Home > Jet fuel > LCJFIP application.
    NEW_APPLICATION: '/jet-fuel/lcjfip/applications/new',
    APPLICATION: '/jet-fuel/lcjfip/applications/:applicationId'
  },

  FORMS: {
    VIEW: '/forms/:formSlug/:linkKey',
    VIEW_AUTHENTICATED: '/forms/:formSlug'
  },

  RELEASE_NOTES: '/release-notes'
} as const

export type RoutesType = typeof ROUTES

/**
 * Generates a path by replacing :key placeholders with param values.
 *
 * @param route - The base route with placeholders.
 * @param params - Key-value pairs for replacements.
 * @returns Modified route.
 */
export function buildPath(
  route: string,
  params: Record<string, string | number> = {}
): string {
  return Object.entries(params).reduce((result, [key, value]) => {
    return result.replace(`:${key}`, String(value))
  }, route)
}

export default ROUTES
