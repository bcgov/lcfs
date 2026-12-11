import { useId, useState } from 'react'
import type { TFunction } from 'i18next'
import { useTranslation } from 'react-i18next'
import Box from '@mui/material/Box'
import Accordion from '@mui/material/Accordion'
import AccordionSummary from '@mui/material/AccordionSummary'
import AccordionDetails from '@mui/material/AccordionDetails'
import Collapse from '@mui/material/Collapse'
import IconButton from '@mui/material/IconButton'
import Switch from '@mui/material/Switch'
import Link from '@mui/material/Link'
import type { SxProps, Theme } from '@mui/material/styles'
import ExpandLessIcon from '@mui/icons-material/ExpandLess'
import ExpandMoreIcon from '@mui/icons-material/ExpandMore'

import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import Loading from '@/components/Loading'
import { useDesignatedActionHistory } from '@/hooks/useInitiativeAgreements'
import { evidencePlainText } from './evidenceRichText'
import { OUTCOME_SATISFACTORY } from './evidenceConstants'

// The audit trail behind a designated action (#4898, #5081). Every
// workflow step is recorded; this is where a reviewer reads back what
// happened and, for the rounds that captured it, what the evidence looked
// like at the time.
//
// Entries are grouped by their Pacific calendar date. The API returns the
// newest activity first, and that order is preserved within each day.

// Snapshot keys are stored as written — snake_case — while the rest of the
// response is camelCase. See DesignatedActionHistorySchema.
interface HistoryRequirement {
  evidence_requirement_id: number
  title?: string | null
  description?: string | null
  review_outcome?: string | null
  requirement_number?: number | null
  analyst_review?: string | null
}

interface ChangeOrderHistoryRequirement {
  evidence_requirement_id?: number
  requirement_number: number
  title?: string | null
  action: 'CREATE' | 'UPDATE' | 'DELETE'
  changed?: Record<string, HistoryChange>
}

interface HistoryChange {
  from?: string | number | boolean | null
  to?: string | number | boolean | null
}

// The evidence items an information request named.
interface RequestedEoc {
  evidence_requirement_id?: number
  requirement_number?: number | null
  title?: string | null
}

interface HistorySnapshot {
  to_analyst?: string | null
  to_analyst_username?: string | null
  from_analyst?: string | null
  from_analyst_username?: string | null
  recommended_credits?: number | string
  requested_eocs?: RequestedEoc[]
  requirement_number?: number
  requirement_title?: string
  changed?: Record<string, HistoryChange>
  evidence_requirements?: HistoryRequirement[]
  comment?: string | null
  change_order_number?: number
  accepted_date?: string
  action?: 'CREATE' | 'UPDATE' | 'DELETE' | null
  requirements?: ChangeOrderHistoryRequirement[]
}

interface HistoryEntryData {
  designatedActionHistoryId: number
  event: string
  displayName?: string | null
  actorUsername?: string | null
  createDate: string
  snapshot?: HistorySnapshot
  status?: { status?: string | null } | null
}

interface HistoryGroupData {
  key: string
  label: string
  entries: HistoryEntryData[]
}

const EVENT_LABELS: Record<string, string> = {
  STATUS_CHANGE: 'statusChange',
  ANALYST_ASSIGNED: 'analystAssigned',
  ANALYST_REASSIGNED: 'analystReassigned',
  ANALYST_UNASSIGNED: 'analystUnassigned',
  CREDITS_RECOMMENDED: 'creditsRecommended',
  INFORMATION_REQUESTED: 'informationRequested',
  EVIDENCE_REVIEWED: 'evidenceReviewed',
  DETAILS_EDITED: 'detailsEdited',
  CHANGE_ORDER: 'changeOrder',
  CREDITS_ISSUED: 'creditsIssued',
  SUBMITTED: 'submitted',
  UNDER_REVIEW: 'underReview',
  RECOMMENDED_TO_MANAGER: 'recommendedToManager',
  RECOMMENDED_TO_DIRECTOR: 'recommendedToDirector',
  RETURNED_TO_MANAGER: 'returnedToManager',
  RETURNED_TO_ANALYST: 'returnedToAnalyst',
  ADDITIONAL_INFORMATION_SUBMITTED: 'additionalInformationSubmitted',
  APPROVED: 'approved'
}

const PACIFIC_TIME_ZONE = 'America/Vancouver'

const dateParts = (value: string): Record<string, string> | null => {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null
  const parts = new Intl.DateTimeFormat('en-CA', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    timeZone: PACIFIC_TIME_ZONE
  }).formatToParts(date)
  return Object.fromEntries(parts.map(({ type, value: part }) => [type, part]))
}

const groupHistoryByDate = (
  entries: HistoryEntryData[],
  t: TFunction
): HistoryGroupData[] => {
  const groups = new Map<string, HistoryGroupData>()
  entries.forEach((entry) => {
    const parts = dateParts(entry.createDate)
    const key = parts ? `${parts.year}-${parts.month}-${parts.day}` : 'unknown'
    let group = groups.get(key)
    if (!group) {
      group = {
        key,
        label: parts
          ? new Intl.DateTimeFormat('en-US', {
              year: 'numeric',
              month: 'short',
              day: 'numeric',
              timeZone: PACIFIC_TIME_ZONE
            }).format(new Date(entry.createDate))
          : t('initiativeAgreement:history.unknownDate'),
        entries: []
      }
      groups.set(key, group)
    }
    group.entries.push(entry)
  })
  return [...groups.values()]
}

const formatHistoryTime = (value: string): string => {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('en-US', {
    hour: 'numeric',
    minute: '2-digit',
    timeZone: PACIFIC_TIME_ZONE,
    timeZoneName: 'shortGeneric'
  }).format(date)
}

// Requirements recorded before titles existed carry none; the
// description stands in, as it does on the live card.
const requirementHeading = (requirement: HistoryRequirement) =>
  requirement.title || evidencePlainText(requirement.description)

const evidenceCounts = (requirements: HistoryRequirement[]) => {
  const satisfactory = requirements.filter(
    (r) => r.review_outcome === OUTCOME_SATISFACTORY
  ).length
  return {
    count: requirements.length,
    satisfactory,
    outstanding: requirements.length - satisfactory
  }
}

const participant = (name?: string | null, username?: string | null) =>
  name && username ? `${name} (${username})` : name || username

// The lines an entry's detail is made of, in the order they read.
const detailLines = (entry: HistoryEntryData, t: TFunction) => {
  const snapshot = entry.snapshot || {}
  const lines: string[] = []
  const fromAnalyst = participant(
    snapshot.from_analyst,
    snapshot.from_analyst_username
  )
  const toAnalyst = participant(
    snapshot.to_analyst,
    snapshot.to_analyst_username
  )

  if (entry.event === 'ANALYST_ASSIGNED' && toAnalyst) {
    lines.push(t('initiativeAgreement:history.assignedTo', { name: toAnalyst }))
  }
  if (entry.event === 'ANALYST_REASSIGNED') {
    lines.push(
      t('initiativeAgreement:history.reassigned', {
        from: fromAnalyst || t('initiativeAgreement:history.nobody'),
        to: toAnalyst || t('initiativeAgreement:history.nobody')
      })
    )
  }
  if (entry.event === 'ANALYST_UNASSIGNED' && fromAnalyst) {
    lines.push(
      t('initiativeAgreement:history.unassignedFrom', {
        name: fromAnalyst
      })
    )
  }
  if (entry.event === 'CHANGE_ORDER' && snapshot.change_order_number) {
    // What an accepted change order did to the action (#5555).
    lines.push(
      t('initiativeAgreement:history.changeOrderAccepted', {
        number: snapshot.change_order_number,
        date: snapshot.accepted_date
      })
    )
    if (snapshot.action === 'CREATE') {
      lines.push(t('initiativeAgreement:history.changeOrderAdded'))
    }
    if (snapshot.action === 'DELETE') {
      lines.push(t('initiativeAgreement:history.changeOrderRemoved'))
    }
    for (const requirement of snapshot.requirements || []) {
      lines.push(
        t('initiativeAgreement:history.changeOrderRequirement', {
          number: requirement.requirement_number,
          title: evidencePlainText(requirement.title || ''),
          action: t(
            `initiativeAgreement:history.changeOrderActions.${requirement.action}`
          )
        })
      )
      for (const [field, change] of Object.entries(requirement.changed || {})) {
        lines.push(
          t('initiativeAgreement:history.changed', {
            field: t(`initiativeAgreement:history.fields.${field}`, {
              defaultValue: field
            }),
            from:
              change.from == null
                ? '—'
                : evidencePlainText(String(change.from)),
            to: change.to == null ? '—' : evidencePlainText(String(change.to))
          })
        )
      }
    }
  }
  if (snapshot.recommended_credits !== undefined) {
    const credits = Number(snapshot.recommended_credits)
    const translateCredits = t as TFunction &
      ((
        key: 'initiativeAgreement:history.recommendedCredits',
        options: { count: string }
      ) => string)
    lines.push(
      translateCredits('initiativeAgreement:history.recommendedCredits', {
        count: credits.toLocaleString('en-CA')
      })
    )
  }
  if (snapshot.changed) {
    // An edit to an evidence item names the item, so "title: A → B" has
    // something to belong to.
    if (snapshot.requirement_number !== undefined) {
      lines.push(
        t('initiativeAgreement:history.requirementChanged', {
          number: snapshot.requirement_number,
          title: snapshot.requirement_title || ''
        })
      )
    }
    // Show the correction itself: "1,000 to 1,850" is the useful part.
    for (const [field, change] of Object.entries(snapshot.changed)) {
      const richText = [
        'description',
        'analyst_review',
        'evaluation',
        'review_notes',
        'missing_information'
      ].includes(field)
      lines.push(
        t('initiativeAgreement:history.changed', {
          field: t(`initiativeAgreement:history.fields.${field}`, {
            defaultValue: field
          }),
          from: formatChangedValue(change.from, richText),
          to: formatChangedValue(change.to, richText)
        })
      )
    }
  }
  if (entry.status?.status && entry.event === 'STATUS_CHANGE') {
    lines.push(
      t('initiativeAgreement:history.movedTo', { status: entry.status.status })
    )
  }
  return lines
}

const formatChangedValue = (
  value: string | number | boolean | null | undefined,
  richText: boolean
): string | number => {
  if (value == null) return '—'
  if (typeof value === 'boolean') return String(value)
  if (!richText || typeof value === 'number') return value
  return evidencePlainText(value)
}

const EvidenceList = ({
  requirements
}: {
  requirements: HistoryRequirement[]
}) => {
  const { t } = useTranslation(['initiativeAgreement'])
  return (
    <Box
      data-test="history-evidence-detail"
      sx={{ mt: 1, display: 'flex', flexDirection: 'column', gap: 1.5 }}
    >
      {requirements.map((requirement) => (
        <Box
          key={requirement.evidence_requirement_id}
          sx={{
            borderLeft: 3,
            borderColor:
              requirement.review_outcome === OUTCOME_SATISFACTORY
                ? 'success.main'
                : 'warning.main',
            pl: 1.5
          }}
        >
          <BCTypography
            variant="body4"
            component="p"
            color="text.secondary"
            sx={{ m: 0 }}
          >
            {requirement.review_outcome ||
              t('initiativeAgreement:history.notReviewed')}
          </BCTypography>
          <BCTypography
            variant="body4"
            component="p"
            sx={{ fontWeight: 700, m: 0 }}
          >
            {requirement.requirement_number != null
              ? `${requirement.requirement_number}. `
              : ''}
            {requirementHeading(requirement)}
          </BCTypography>
          {requirement.analyst_review && (
            <BCTypography variant="body4" component="p" sx={{ m: 0 }}>
              {evidencePlainText(requirement.analyst_review)}
            </BCTypography>
          )}
        </Box>
      ))}
    </Box>
  )
}

// One thing that happened: its title, who and when, a one-line summary
// that reads without expanding, and the detail behind a chevron.
const HistoryEntry = ({ entry }: { entry: HistoryEntryData }) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const [open, setOpen] = useState(false)
  const snapshot = entry.snapshot || {}
  const requirements = Array.isArray(snapshot.evidence_requirements)
    ? snapshot.evidence_requirements
    : []
  const lines = detailLines(entry, t)

  const hasDetail =
    requirements.length > 0 || lines.length > 1 || Boolean(snapshot.comment)
  const id = entry.designatedActionHistoryId
  const detailId = `history-entry-detail-${id}`
  const requestedEocs = Array.isArray(snapshot.requested_eocs)
    ? snapshot.requested_eocs
        .map((eoc) => eoc.requirement_number)
        .filter((number): number is number => number != null)
    : []
  const title = [
    t(
      `initiativeAgreement:history.events.${
        EVENT_LABELS[entry.event] || 'unknown'
      }`
    ),
    ...requestedEocs.map((number) =>
      t('initiativeAgreement:history.eocNumber', { number })
    )
  ].join(' · ')
  const summary =
    requirements.length > 0
      ? t(
          'initiativeAgreement:history.evidenceSummary',
          evidenceCounts(requirements)
        )
      : entry.event === 'INFORMATION_REQUESTED'
        ? null
        : lines[0] || null

  return (
    <Box
      component="li"
      data-test={`history-entry-${id}`}
      sx={{ mb: 1, pl: 0.5 }}
    >
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          gap: 2,
          alignItems: 'flex-start'
        }}
      >
        <Box sx={{ minWidth: 0 }}>
          <BCTypography
            variant="body4"
            component="p"
            data-test={`history-entry-title-${id}`}
            sx={{ fontWeight: 700, m: 0 }}
          >
            {title}
          </BCTypography>
          <BCTypography
            variant="body4"
            component="p"
            color="text.secondary"
            sx={{ m: 0, mt: 0.5 }}
          >
            {[
              formatHistoryTime(entry.createDate),
              participant(entry.displayName, entry.actorUsername)
            ]
              .filter(Boolean)
              .join(' · ')}
          </BCTypography>
          {summary && (
            <BCTypography
              variant="body4"
              component="p"
              color="text.secondary"
              data-test={`history-entry-summary-${id}`}
              sx={{ m: 0, mt: 0.5 }}
            >
              {summary}
            </BCTypography>
          )}
        </Box>
        {hasDetail && (
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <IconButton
              size="small"
              data-test={`history-entry-toggle-${id}`}
              aria-label={t('initiativeAgreement:history.expandEntry')}
              aria-expanded={open}
              aria-controls={detailId}
              onClick={() => setOpen((wasOpen) => !wasOpen)}
            >
              {open ? (
                <ExpandLessIcon fontSize="small" />
              ) : (
                <ExpandMoreIcon fontSize="small" />
              )}
            </IconButton>
          </Box>
        )}
      </Box>

      {hasDetail && (
        <Collapse in={open}>
          <Box id={detailId} sx={{ mt: 1 }}>
            {(requirements.length ? lines : lines.slice(1)).map((line) => (
              <BCTypography key={line} variant="body4" component="p">
                {line}
              </BCTypography>
            ))}
            {snapshot.comment && (
              <BCTypography
                variant="body4"
                component="p"
                data-test="history-comment"
                sx={{ fontStyle: 'italic', mt: 0.5 }}
              >
                &ldquo;{evidencePlainText(snapshot.comment)}&rdquo;
              </BCTypography>
            )}
            {requirements.length > 0 && (
              <EvidenceList requirements={requirements} />
            )}
          </Box>
        </Collapse>
      )}
    </Box>
  )
}

const HistoryDateGroup = ({
  group,
  expanded,
  onToggle
}: {
  group: HistoryGroupData
  expanded: boolean
  onToggle: () => void
}) => {
  const bodyId = `history-group-body-${group.key}`

  return (
    <Box data-test={`history-group-${group.key}`} sx={{ mb: 1 }}>
      <Box
        component="button"
        type="button"
        data-test={`history-group-toggle-${group.key}`}
        aria-expanded={expanded}
        aria-controls={bodyId}
        onClick={onToggle}
        sx={{
          width: '100%',
          display: 'flex',
          alignItems: 'center',
          gap: 1,
          background: 'none',
          border: 'none',
          px: 0,
          py: 0.75,
          cursor: 'pointer',
          textAlign: 'left',
          font: 'inherit',
          // The border is stripped for the look, so the focus ring is
          // declared rather than inherited.
          '&:focus-visible': {
            outline: '2px solid',
            outlineColor: 'primary.main',
            outlineOffset: 2
          }
        }}
      >
        {expanded ? (
          <ExpandLessIcon fontSize="small" color="action" />
        ) : (
          <ExpandMoreIcon fontSize="small" color="action" />
        )}
        <BCTypography variant="body4" component="span" color="primary">
          {group.label}
        </BCTypography>
        <BCBox
          component="span"
          data-test={`history-group-count-${group.key}`}
          sx={{
            px: 1,
            py: 0.1,
            borderRadius: 4,
            bgcolor: 'action.selected',
            fontSize: '0.8rem'
          }}
        >
          {group.entries.length}
        </BCBox>
      </Box>
      <Collapse in={expanded}>
        <Box
          component="ul"
          id={bodyId}
          sx={{
            display: 'block',
            listStyleType: 'disc',
            mt: 0,
            pl: 4,
            mb: 1
          }}
        >
          {group.entries.map((entry) => (
            <HistoryEntry key={entry.designatedActionHistoryId} entry={entry} />
          ))}
        </Box>
      </Collapse>
    </Box>
  )
}

export const DesignatedActionHistoryPanel = ({
  designatedActionId
}: {
  designatedActionId: number | string
}) => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const [expanded, setExpanded] = useState(true)
  const [activityOn, setActivityOn] = useState(true)
  const [expandedDates, setExpandedDates] = useState<string[] | null>(null)
  const panelId = useId()
  const { data, isLoading } = useDesignatedActionHistory(designatedActionId)
  const entries = (data as HistoryEntryData[] | undefined) ?? []
  const groups = groupHistoryByDate(entries, t)
  const allDateKeys = groups.map((group) => group.key)

  return (
    <Accordion
      expanded={expanded}
      onChange={(_, open) => setExpanded(open)}
      data-test="designated-action-history"
      sx={{
        mt: 3,
        border: 1,
        borderColor: 'divider',
        boxShadow: 'none',
        '&:before': { display: 'none' }
      }}
    >
      <AccordionSummary
        expandIcon={<ExpandMoreIcon sx={{ width: 20, height: 20 }} />}
        data-test="history-toggle"
        aria-controls={`${panelId}-content`}
        id={`${panelId}-header`}
        sx={{
          px: 3
        }}
      >
        <BCTypography variant="h6" component="span" color="primary">
          {t('initiativeAgreement:history.sectionTitle')}
        </BCTypography>
      </AccordionSummary>

      <AccordionDetails id={`${panelId}-content`} sx={{ px: 3 }}>
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: 1,
            mb: 2
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <BCTypography variant="body4" sx={{ fontWeight: 700 }}>
              {t('initiativeAgreement:history.activity')}
            </BCTypography>
            <Switch
              checked={activityOn}
              onChange={(event) => setActivityOn(event.target.checked)}
              inputProps={{
                'aria-label': t('initiativeAgreement:history.activity')
              }}
              data-test="history-activity-switch"
            />
            <BCTypography variant="body4" data-test="history-activity-state">
              {t(
                activityOn
                  ? 'initiativeAgreement:history.on'
                  : 'initiativeAgreement:history.off'
              )}
            </BCTypography>
            <Link
              component="button"
              type="button"
              variant="body2"
              data-test="history-expand-all"
              onClick={() => setExpandedDates(allDateKeys)}
              sx={textActionSx}
            >
              {t('initiativeAgreement:history.expandAll')}
            </Link>
            <BCTypography
              component="span"
              variant="body4"
              color="text.secondary"
            >
              |
            </BCTypography>
            <Link
              component="button"
              type="button"
              variant="body2"
              data-test="history-collapse-all"
              onClick={() => setExpandedDates([])}
              sx={textActionSx}
            >
              {t('initiativeAgreement:history.collapseAll')}
            </Link>
          </Box>
          <BCTypography
            variant="body4"
            color="text.secondary"
            data-test="history-transaction-count"
          >
            {t('initiativeAgreement:history.transactionCount', {
              count: activityOn ? entries.length : 0
            })}
            &nbsp;&nbsp; {t('initiativeAgreement:history.orderAndTimeZone')}
          </BCTypography>
        </Box>

        {!activityOn ? (
          <Box sx={{ py: 2 }}>
            <BCTypography variant="body4" color="text.secondary">
              {t('initiativeAgreement:history.activityHidden')}
            </BCTypography>
            <BCTypography variant="body4" color="text.secondary" sx={{ mt: 3 }}>
              {t('initiativeAgreement:history.noTransactionsShown')}
            </BCTypography>
          </Box>
        ) : (
          <Box
            data-test="history-scroll-container"
            sx={{
              height: 400,
              overflowY: 'auto',
              overflowX: 'hidden',
              pr: 1
            }}
          >
            {isLoading ? (
              <Loading message={t('initiativeAgreement:history.loading')} />
            ) : entries.length === 0 ? (
              <BCTypography variant="body4" color="text.secondary">
                {t('initiativeAgreement:history.empty')}
              </BCTypography>
            ) : (
              groups.map((group) => {
                const open =
                  expandedDates === null || expandedDates.includes(group.key)
                return (
                  <HistoryDateGroup
                    key={group.key}
                    group={group}
                    expanded={open}
                    onToggle={() =>
                      setExpandedDates((previous) => {
                        const current =
                          previous === null ? allDateKeys : previous
                        return current.includes(group.key)
                          ? current.filter((key) => key !== group.key)
                          : [...current, group.key]
                      })
                    }
                  />
                )
              })
            )}
          </Box>
        )}
      </AccordionDetails>
    </Accordion>
  )
}

const textActionSx: SxProps<Theme> = {
  border: 0,
  background: 'none',
  color: 'primary.main',
  cursor: 'pointer',
  p: 0,
  textDecoration: 'underline',
  '&:focus-visible': {
    outline: '2px solid',
    outlineColor: 'primary.main',
    outlineOffset: 2
  }
}

export default DesignatedActionHistoryPanel
