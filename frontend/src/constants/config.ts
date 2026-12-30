export interface FeatureFlagsConfig {
  supplementalReporting?: boolean
  fseImportExport?: boolean
  allocationAgreementImportExport?: boolean
  governmentAdjustment?: boolean
  roleSwitcher?: boolean
  obfuscatedLinks?: boolean
  reporting2025Enabled?: boolean
  manageChargingSites?: boolean
  manageFse?: boolean
  legacySupplementalLock?: boolean
  ciApplications?: boolean
  internalCommentSearch?: boolean
  deterministicReportSummary?: boolean
  creditMarketLoginPage?: boolean
  publicMarketData?: boolean
  initiativeAgreements?: boolean
  lcjfip?: boolean
  macroEnabledUploads?: boolean
}

export interface KeycloakConfig {
  REALM?: string
  CLIENT_ID?: string
  AUTH_URL?: string
  POST_LOGOUT_URL?: string
  SM_LOGOUT_URL?: string
  LOCAL_AUTH?: boolean
}

export interface LcfsWindowConfig {
  api_base?: string
  analyst_review_assistant_name?: string
  tfrs_base: string
  environment: string
  keycloak: KeycloakConfig
  feature_flags: FeatureFlagsConfig
}

declare global {
  interface Window {
    lcfs_config: LcfsWindowConfig
  }
}

const rawEnvironment = window.lcfs_config.environment ?? ''
const normalizedEnvironment =
  typeof rawEnvironment === 'string' ? rawEnvironment.toLowerCase() : ''
const isProductionEnvironment = ['production', 'prod'].includes(
  normalizedEnvironment
)

export function getApiBaseUrl(): string {
  const hostnameParts = window.location.hostname.split('.')
  const viteEnv = (
    import.meta as ImportMeta & {
      env?: Record<string, string | undefined>
    }
  ).env

  let baseUrl
  if (window.location.hostname === 'localhost') {
    baseUrl = `${window.location.protocol}//localhost:8000/api`
  } else {
    const subDomain = hostnameParts[0]
    const envPart = subDomain.split('-')[1]

    if (envPart === 'dev' || envPart === 'test') {
      baseUrl = `${
        window.location.protocol
      }//lcfs-backend-${envPart}.${hostnameParts.slice(1).join('.')}/api`
    } else {
      baseUrl = `${window.location.protocol}//lcfs-backend.${hostnameParts
        .slice(1)
        .join('.')}/api`
    }
  }

  const localDevApiBase =
    window.location.hostname === 'localhost'
      ? viteEnv?.VITE_API_BASE_URL
      : undefined

  return localDevApiBase ?? window.lcfs_config.api_base ?? baseUrl
}

export const FEATURE_FLAGS = {
  SUPPLEMENTAL_REPORTING: 'supplementalReporting',
  FSE_IMPORT_EXPORT: 'fseImportExport',
  ALLOCATION_AGREEMENT_IMPORT_EXPORT: 'allocationAgreementImportExport',
  GOVERNMENT_ADJUSTMENT: 'governmentAdjustment',
  ROLE_SWITCHER: 'roleSwitcher',
  OBFUSCATED_LINKS: 'obfuscatedLinks',
  REPORTING_2025_ENABLED: 'reporting2025Enabled',
  MANAGE_CHARGING_SITES: 'manageChargingSites',
  MANAGE_FSE: 'manageFse',
  LEGACY_SUPPLEMENTAL_LOCK: 'legacySupplementalLock',
  CI_APPLICATIONS: 'ciApplications',
  INTERNAL_COMMENT_SEARCH: 'internalCommentSearch',
  DETERMINISTIC_REPORT_SUMMARY: 'deterministicReportSummary',
  CREDIT_MARKET_LOGIN_PAGE: 'creditMarketLoginPage',
  PUBLIC_MARKET_DATA: 'publicMarketData',
  INITIATIVE_AGREEMENTS: 'initiativeAgreements',
  LCJFIP: 'lcjfip',
  MACRO_ENABLED_UPLOADS: 'macroEnabledUploads'
} as const

export type FeatureFlagValue =
  (typeof FEATURE_FLAGS)[keyof typeof FEATURE_FLAGS]

export const isFeatureEnabled = (featureFlag: FeatureFlagValue): boolean => {
  return CONFIG.feature_flags[featureFlag]
}

export interface AppConfig {
  API_BASE: string
  ANALYST_REVIEW_ASSISTANT_NAME: string
  TFRS_BASE: string
  ENVIRONMENT: string
  KEYCLOAK: Required<KeycloakConfig>
  feature_flags: Record<FeatureFlagValue, boolean>
}

const getAnalystReviewAssistantName = (): string => {
  const viteEnv = (
    import.meta as ImportMeta & {
      env?: Record<string, string | undefined>
    }
  ).env
  const assistantName =
    window.lcfs_config.analyst_review_assistant_name ??
    viteEnv?.VITE_ANALYST_REVIEW_ASSISTANT_NAME

  return assistantName?.trim() || 'Fuelbert'
}

export const getKeycloakConfig = (
  config: KeycloakConfig,
  environment?: {
    hostname?: string
    origin?: string
    viteEnv?: Record<string, string | undefined>
  }
): Required<KeycloakConfig> => {
  const viteEnv =
    environment?.viteEnv ??
    (
      import.meta as ImportMeta & {
        env?: Record<string, string | undefined>
      }
    ).env
  const hostname = environment?.hostname ?? window.location.hostname
  const origin = environment?.origin ?? window.location.origin
  const localAuth =
    hostname === 'localhost' && viteEnv?.VITE_LOCAL_KEYCLOAK === 'true'

  return {
    REALM: localAuth
      ? (viteEnv?.VITE_KEYCLOAK_REALM ?? 'lcfs-local')
      : (config.REALM ?? 'standard'),
    CLIENT_ID: localAuth
      ? (viteEnv?.VITE_KEYCLOAK_CLIENT_ID ?? 'low-carbon-fuel-standard-5147')
      : (config.CLIENT_ID ?? 'low-carbon-fuel-standard-5147'),
    AUTH_URL: localAuth
      ? (viteEnv?.VITE_KEYCLOAK_AUTH_URL ?? 'http://localhost:8180')
      : (config.AUTH_URL ?? 'https://dev.loginproxy.gov.bc.ca/auth'),
    POST_LOGOUT_URL: localAuth
      ? `${origin}/`
      : (config.POST_LOGOUT_URL ?? 'http://localhost:3000/'),
    SM_LOGOUT_URL: localAuth
      ? ''
      : (config.SM_LOGOUT_URL ??
        'https://logontest7.gov.bc.ca/clp-cgi/logoff.cgi?retnow=1&returl='),
    LOCAL_AUTH: localAuth
  }
}

export const CONFIG: AppConfig = {
  API_BASE: getApiBaseUrl(),
  ANALYST_REVIEW_ASSISTANT_NAME: getAnalystReviewAssistantName(),
  TFRS_BASE: window.lcfs_config.tfrs_base,
  ENVIRONMENT: window.lcfs_config.environment,
  KEYCLOAK: getKeycloakConfig(window.lcfs_config.keycloak),
  feature_flags: {
    supplementalReporting:
      window.lcfs_config.feature_flags.supplementalReporting ?? false,
    fseImportExport: window.lcfs_config.feature_flags.fseImportExport ?? false,
    allocationAgreementImportExport:
      window.lcfs_config.feature_flags.allocationAgreementImportExport ?? false,
    governmentAdjustment:
      window.lcfs_config.feature_flags.governmentAdjustment ?? false,
    roleSwitcher: window.lcfs_config.feature_flags.roleSwitcher ?? false,
    obfuscatedLinks: window.lcfs_config.feature_flags.obfuscatedLinks ?? false,
    reporting2025Enabled:
      window.lcfs_config.feature_flags.reporting2025Enabled ?? false,
    manageChargingSites:
      window.lcfs_config.feature_flags.manageChargingSites ??
      !isProductionEnvironment,
    manageFse:
      window.lcfs_config.feature_flags.manageFse ?? !isProductionEnvironment,
    legacySupplementalLock:
      window.lcfs_config.feature_flags.legacySupplementalLock ?? false,
    // CI applications is in active development — default ON for dev/test,
    // OFF in prod until the feature is signed off and the tenant repo flag
    // flips it on for production.
    ciApplications:
      window.lcfs_config.feature_flags.ciApplications ??
      !isProductionEnvironment,
    internalCommentSearch:
      window.lcfs_config.feature_flags.internalCommentSearch ?? false,
    // The Initiative Agreements module is in active development — default ON
    // for dev/test, OFF in prod until the tenant repo flag flips it on.
    initiativeAgreements:
      window.lcfs_config.feature_flags.initiativeAgreements ??
      !isProductionEnvironment,
    // The LCJFIP program area is a placeholder until later cards add its
    // content — default ON for dev/test, OFF in prod until the tenant repo
    // flag flips it on.
    lcjfip: window.lcfs_config.feature_flags.lcjfip ?? !isProductionEnvironment,
    deterministicReportSummary:
      window.lcfs_config.feature_flags.deterministicReportSummary ??
      !isProductionEnvironment,
    creditMarketLoginPage:
      window.lcfs_config.feature_flags.creditMarketLoginPage ?? false,
    publicMarketData:
      window.lcfs_config.feature_flags.publicMarketData ?? false,
    // .xlsm uploads on CI applications; must match the backend's
    // LCFS_FEATURE_MACRO_UPLOADS, so both default off
    macroEnabledUploads:
      window.lcfs_config.feature_flags.macroEnabledUploads ?? false
  }
}

// Feature flags from the deployment configuration, before any System Admin
// override is applied. The admin page shows these as each flag's default.
const DEPLOYMENT_FEATURE_FLAGS: Readonly<Record<FeatureFlagValue, boolean>> =
  Object.freeze({ ...CONFIG.feature_flags })

export const getDeploymentFeatureFlag = (flag: FeatureFlagValue): boolean =>
  DEPLOYMENT_FEATURE_FLAGS[flag]

// Flags a System Admin may override from the admin pages. Keep in step with
// ManagedFeatureFlag in backend/lcfs/web/api/feature_flag/schema.py.
const DEPLOYMENT_ONLY_FEATURE_FLAGS: readonly FeatureFlagValue[] = [
  // The backend would reject what these two show: macroEnabledUploads is
  // enforced through LCFS_FEATURE_MACRO_UPLOADS, and roleSwitcher saves a
  // user's own roles, which the backend refuses.
  FEATURE_FLAGS.MACRO_ENABLED_UPLOADS,
  FEATURE_FLAGS.ROLE_SWITCHER,
  // Nothing reads these yet, so switching them would change nothing.
  FEATURE_FLAGS.ALLOCATION_AGREEMENT_IMPORT_EXPORT,
  FEATURE_FLAGS.REPORTING_2025_ENABLED,
  FEATURE_FLAGS.INTERNAL_COMMENT_SEARCH
]

export const ADMIN_MANAGED_FEATURE_FLAGS: readonly FeatureFlagValue[] =
  Object.values(FEATURE_FLAGS).filter(
    (flag) => !DEPLOYMENT_ONLY_FEATURE_FLAGS.includes(flag)
  )

export interface FeatureFlagOverride {
  name: string
  enabled: boolean
}

const isManagedFeatureFlag = (name: string): name is FeatureFlagValue =>
  (ADMIN_MANAGED_FEATURE_FLAGS as readonly string[]).includes(name)

/**
 * The value each managed flag takes with these overrides on top of the
 * deployment configuration. A flag without an override keeps its deployment
 * value; unknown names and non-boolean values are ignored.
 */
export const resolveFeatureFlags = (
  overrides: readonly FeatureFlagOverride[]
): Partial<Record<FeatureFlagValue, boolean>> => {
  const resolved: Partial<Record<FeatureFlagValue, boolean>> = {}
  for (const flag of ADMIN_MANAGED_FEATURE_FLAGS) {
    resolved[flag] = DEPLOYMENT_FEATURE_FLAGS[flag]
  }
  for (const override of overrides) {
    if (
      isManagedFeatureFlag(override.name) &&
      typeof override.enabled === 'boolean'
    ) {
      resolved[override.name] = override.enabled
    }
  }
  return resolved
}

/** Applies System Admin overrides to the flags the running app reads. */
export const applyFeatureFlagOverrides = (
  overrides: readonly FeatureFlagOverride[]
): void => {
  Object.assign(CONFIG.feature_flags, resolveFeatureFlags(overrides))
}
