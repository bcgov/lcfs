import { FEATURE_FLAGS, type FeatureFlagValue } from '@/constants/config'

/**
 * The areas the admin page groups flags under, in display order. Every
 * admin-managed flag belongs to exactly one; a test checks it, so a new flag
 * cannot be left off the page.
 */
export const FEATURE_FLAG_GROUPS: ReadonlyArray<{
  key: string
  flags: readonly FeatureFlagValue[]
}> = [
  {
    key: 'complianceReporting',
    flags: [
      FEATURE_FLAGS.SUPPLEMENTAL_REPORTING,
      FEATURE_FLAGS.LEGACY_SUPPLEMENTAL_LOCK,
      FEATURE_FLAGS.GOVERNMENT_ADJUSTMENT,
      FEATURE_FLAGS.DETERMINISTIC_REPORT_SUMMARY,
      FEATURE_FLAGS.REPORTING_2025_ENABLED,
      FEATURE_FLAGS.ALLOCATION_AGREEMENT_IMPORT_EXPORT
    ]
  },
  {
    key: 'chargingAndFse',
    flags: [
      FEATURE_FLAGS.MANAGE_CHARGING_SITES,
      FEATURE_FLAGS.MANAGE_FSE,
      FEATURE_FLAGS.FSE_IMPORT_EXPORT
    ]
  },
  {
    key: 'programs',
    flags: [
      FEATURE_FLAGS.CI_APPLICATIONS,
      FEATURE_FLAGS.INITIATIVE_AGREEMENTS,
      FEATURE_FLAGS.LCJFIP
    ]
  },
  {
    key: 'creditMarket',
    flags: [
      FEATURE_FLAGS.PUBLIC_MARKET_DATA,
      FEATURE_FLAGS.CREDIT_MARKET_LOGIN_PAGE
    ]
  },
  {
    key: 'administration',
    flags: [
      FEATURE_FLAGS.OBFUSCATED_LINKS,
      FEATURE_FLAGS.INTERNAL_COMMENT_SEARCH
    ]
  }
]
