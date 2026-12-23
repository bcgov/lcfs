import { INITIATIVE_AGREEMENT_LIFECYCLE_STATUSES } from '@/constants/statuses'

// Review runs on the DA/EOC submission's status once evidence has been
// submitted (#5755); before that, the designated action's own status, which
// follows its package (#5758), is the one to show. The grids and the DA page read both through here, so
// the two can never disagree.
interface ReviewStatusRow {
  currentStatus?: {
    status?: string | null
    displayOrder?: number | null
  } | null
  submissionStatus?: string | null
  submissionSubStatus?: string | null
}

export const SUBMISSION_STATUS_SUBMITTED = 'Submitted'

export const reviewStatus = (row?: ReviewStatusRow | null): string =>
  row?.submissionStatus || row?.currentStatus?.status || ''

// The status and, for IDIR only (the API never sends it to BCeID), the
// internal sub-status, as one cell value.
export const reviewStatusLabel = (row?: ReviewStatusRow | null): string => {
  const status = reviewStatus(row)
  return row?.submissionSubStatus
    ? `${status} - ${row.submissionSubStatus}`
    : status
}

// Whether the analyst's review (assessments, recommended credits) is still
// open: no submission yet, or a submission still Submitted.
export const reviewOpen = (row?: ReviewStatusRow | null): boolean =>
  !row?.submissionStatus || row.submissionStatus === SUBMISSION_STATUS_SUBMITTED

// How far review has got: 20 received, 30 under way, 50 decided on,
// 70 approved. Only a submission makes progress. The exception is an action
// approved before review moved to submissions, which keeps that outcome.
export const reviewProgress = (row?: ReviewStatusRow | null): number => {
  if (!row?.submissionStatus) {
    return row?.currentStatus?.status === 'Approved' ? 70 : 0
  }
  if (row.submissionStatus === 'Approved') return 70
  if (row.submissionStatus !== SUBMISSION_STATUS_SUBMITTED) return 50
  const subStatus = row.submissionSubStatus
  return subStatus && subStatus !== 'Assigned' ? 30 : 20
}

// Whether the agreement is Completed or Canceled, and so read-only for every
// role, comments included (#5758).
export const isPackageClosed = (lifecycleStatus?: string | null): boolean =>
  lifecycleStatus === INITIATIVE_AGREEMENT_LIFECYCLE_STATUSES.COMPLETED ||
  lifecycleStatus === INITIATIVE_AGREEMENT_LIFECYCLE_STATUSES.CANCELED

/** Hides content visually while keeping it for screen readers. */
export const visuallyHidden = {
  border: 0,
  clip: 'rect(0 0 0 0)',
  height: '1px',
  margin: '-1px',
  overflow: 'hidden',
  padding: 0,
  position: 'absolute',
  whiteSpace: 'nowrap',
  width: '1px'
} as const
