import { canAccessApplicationRoute } from '@/routes/routeAccess'
import type { RouteAccessUser } from '@/routes/routeAccess'
import type { OrganizationCommentRecord } from '@/hooks/useOrganizationComments'
import { FEATURE_FLAGS, isFeatureEnabled } from '@/constants/config'

interface EntityTypeConfig {
  label: string
  path: (
    id: number,
    year: number | null,
    recordKind?: string | null
  ) => string | string[]
}

const ENTITY_TYPE_CONFIG: Record<string, EntityTypeConfig> = {
  penaltyLog: {
    label: 'Penalty log',
    path: (id: number) => `/organizations/${id}/penalty-log`
  },
  Transfer: {
    label: 'Transfer',
    path: (id: number) => `/transfers/${id}`
  },
  initiativeAgreement: {
    label: 'IA',
    path: (id: number, _year: number | null, recordKind?: string | null) =>
      recordKind === 'legacy_award'
        ? [`/initiative-agreement/${id}`, `/org-initiative-agreement/${id}`]
        : `/initiative-agreements/${id}`
  },
  administrativeAdjustment: {
    label: 'Admin Adj',
    path: (id: number) => [
      `/admin-adjustment/${id}`,
      `/org-admin-adjustment/${id}`
    ]
  },
  complianceReport: {
    label: 'CR',
    path: (id: number, year: number | null) =>
      `/compliance-reporting/${year}/${id}`
  },
  Assessment: {
    label: 'Assessment',
    path: (id: number, year: number | null) =>
      `/compliance-reporting/${year}/${id}`
  },
  ciApplication: {
    label: 'CI App',
    path: (id: number) => `/ci-applications/${id}`
  }
}

export const getEntityLink = (
  comment: OrganizationCommentRecord,
  user: RouteAccessUser
): { label: string; to: string } | null => {
  if (
    comment.entityType === 'ciApplication' &&
    !isFeatureEnabled(FEATURE_FLAGS.CI_APPLICATIONS)
  ) {
    return null
  }
  if (
    comment.entityType === 'initiativeAgreement' &&
    comment.entityRecordKind !== 'legacy_award' &&
    !isFeatureEnabled(FEATURE_FLAGS.INITIATIVE_AGREEMENTS)
  ) {
    return null
  }
  const cfg = comment.entityType
    ? ENTITY_TYPE_CONFIG[comment.entityType]
    : undefined
  if (!cfg || !comment.entityId) return null
  const paths = cfg.path(
    comment.entityId,
    comment.complianceYear,
    comment.entityRecordKind
  )
  const candidates = Array.isArray(paths) ? paths : [paths]
  const to = candidates.find((path) => canAccessApplicationRoute(path, user))
  return to ? { label: `${cfg.label} #${comment.entityId}`, to } : null
}
