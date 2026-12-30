import { INITIATIVE_AGREEMENT_LIFECYCLE_STATUSES } from '@/constants/statuses'

// Review runs on the DA/EOC submission's status once evidence has been
// submitted (#5755); before that, the designated action's own status is
// the one to show. The grids and the DA page read both through here, so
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

// An action takes Cancelled only from its package (#5758). A submission still
// undecided then can no longer be acted on, so the action's own status shows
// instead. Approved and Rejected stay. The list endpoint's filter, sort and
// Director count apply the same rule.
const DECIDED_STATUSES = ['Approved', 'Rejected']

const shownSubmissionStatus = (row?: ReviewStatusRow | null): string | null => {
  const status = row?.submissionStatus || null
  return row?.currentStatus?.status === 'Cancelled' &&
    !DECIDED_STATUSES.includes(status ?? '')
    ? null
    : status
}

export const reviewStatus = (row?: ReviewStatusRow | null): string =>
  shownSubmissionStatus(row) || row?.currentStatus?.status || ''

// The internal sub-status, while the submission's status is the one shown.
export const reviewSubStatus = (row?: ReviewStatusRow | null): string | null =>
  (shownSubmissionStatus(row) && row?.submissionSubStatus) || null

// The status and, for IDIR only (the API never sends it to BCeID), the
// internal sub-status, as one cell value.
export const reviewStatusLabel = (row?: ReviewStatusRow | null): string => {
  const status = reviewStatus(row)
  const subStatus = reviewSubStatus(row)
  return subStatus ? `${status} - ${subStatus}` : status
}

// Whether the analyst's review (assessments, recommended credits) is still
// open: no submission yet, or a submission still Submitted, and the package
// not canceled.
export const reviewOpen = (row?: ReviewStatusRow | null): boolean =>
  row?.currentStatus?.status !== 'Cancelled' &&
  (!row?.submissionStatus ||
    row.submissionStatus === SUBMISSION_STATUS_SUBMITTED)

// How far review has got, on the scale of the status lookup's
// display_order: 20 received, 30 under way, 50 recommended, 70 approved.
// Once something is submitted, only the submission counts. Before that, a
// status the action takes from its package (#5758) is no review progress.
const PACKAGE_STATUSES = ['Underway', 'Completed', 'Cancelled']

export const reviewProgress = (row?: ReviewStatusRow | null): number => {
  if (!row?.submissionStatus) {
    return PACKAGE_STATUSES.includes(row?.currentStatus?.status ?? '')
      ? 0
      : (row?.currentStatus?.displayOrder ?? 0)
  }
  // Canceled before a decision: Cancelled is no progress here either.
  if (!shownSubmissionStatus(row)) return 0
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
