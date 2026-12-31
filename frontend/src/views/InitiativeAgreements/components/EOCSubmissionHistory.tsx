import { useState } from 'react'
import Accordion from '@mui/material/Accordion'
import AccordionDetails from '@mui/material/AccordionDetails'
import AccordionSummary from '@mui/material/AccordionSummary'
import Button from '@mui/material/Button'
import ExpandMoreIcon from '@mui/icons-material/ExpandMore'
import { useTranslation } from 'react-i18next'
import BCTypography from '@/components/BCTypography'
import BCBox from '@/components/BCBox'
import EOCRequirementSection from './EOCRequirementSection'
import EOCInformationRequestHistory from './EOCInformationRequestHistory'
import type { EocInformationRequest } from '@/hooks/useInitiativeAgreements'
import type {
  EOCInformationRequestsBySubmission,
  EOCRequirement,
  EOCSubmission,
  EOCSubmissionDownload,
  EOCSubmissionReviewEvent
} from './eocTypes'

/**
 * A submission's review steps, oldest first: who moved it, from and to
 * which status, when, and why (#5756). The API sends them to IDIR only.
 */
const SubmissionReviewEvents = ({
  events
}: {
  events: EOCSubmissionReviewEvent[]
}) => {
  const { t } = useTranslation(['initiativeAgreement'])
  if (!events.length) return null
  return (
    <BCBox component="section" mb={2} data-test="submission-review-events">
      <BCTypography variant="subtitle2" component="h3" mb={0.5}>
        {t('initiativeAgreement:submissionReview.historyTitle')}
      </BCTypography>
      <ol style={{ margin: 0, paddingLeft: 24 }}>
        {events.map((event) => (
          <li key={event.id} data-test="submission-review-event">
            <BCTypography variant="body4" component="p">
              <strong>
                {t('initiativeAgreement:submissionReview.historyEntry', {
                  fromStatus: event.fromStatus ?? '',
                  toStatus: event.toStatus ?? ''
                })}
              </strong>
              {event.recommendation === false &&
                ` (${t('initiativeAgreement:submissionReview.notRecommended')})`}{' '}
              {t('initiativeAgreement:submissionReview.historyBy', {
                actor:
                  event.actor ?? t('initiativeAgreement:submission.noValue'),
                date: event.createdAt
                  ? new Date(event.createdAt).toLocaleString()
                  : t('initiativeAgreement:submission.noValue')
              })}
            </BCTypography>
            {event.comment && (
              <BCTypography
                variant="body4"
                component="p"
                sx={{ whiteSpace: 'pre-wrap' }}
              >
                {event.comment}
              </BCTypography>
            )}
          </li>
        ))}
      </ol>
    </BCBox>
  )
}

interface EOCSubmissionHistoryProps {
  submissions?: EOCSubmission[]
  onDownload: EOCSubmissionDownload
  designatedActionId: number | string
  // Requests for additional information by submission ID (#5545).
  informationRequests?: EOCInformationRequestsBySubmission
}

const sectionKey = (submissionKey: string, requirementId: string) =>
  `${submissionKey}:${requirementId}`

const requirementKey = (requirement: EOCRequirement) =>
  String(requirement.id ?? requirement.evidenceRequirementId)

/**
 * The submission's EOCs as it froze them, then any EOC asked about later
 * that it does not hold: one a change order added and the Director
 * accepted after the submission. Its cycles have nowhere else to show.
 */
const sectionsFor = (
  requirements: EOCRequirement[],
  requests: EocInformationRequest[]
): EOCRequirement[] => {
  const shown = new Set(requirements.map(requirementKey))
  const added: EOCRequirement[] = []
  for (const request of requests) {
    const id = String(request.evidenceRequirementId)
    if (shown.has(id)) continue
    shown.add(id)
    added.push({
      id,
      requirementNumber: request.requirementNumber ?? null,
      title: request.requirementTitle ?? null,
      description: null
    })
  }
  return [...requirements, ...added]
}

export const EOCSubmissionHistory = ({
  submissions = [],
  onDownload,
  designatedActionId,
  informationRequests = {}
}: EOCSubmissionHistoryProps) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const [expanded, setExpanded] = useState(() =>
    submissions.length ? [String(submissions[0].id ?? 0)] : []
  )
  // Each EOC of each submission opens on its own; the first EOC of the
  // latest submission starts open.
  const [expandedSections, setExpandedSections] = useState<string[]>(() => {
    const first = submissions[0]
    const requirement = first?.requirements?.[0]
    if (!first || !requirement) return []
    return [
      sectionKey(
        String(first.id ?? 0),
        String(requirement.id ?? requirement.evidenceRequirementId)
      )
    ]
  })
  if (!submissions.length) return null

  const toggleSection = (key: string, open: boolean) =>
    setExpandedSections((previous) =>
      open
        ? previous.includes(key)
          ? previous
          : [...previous, key]
        : previous.filter((item) => item !== key)
    )

  return (
    <BCBox mt={3} data-test="eoc-submission-history">
      <BCTypography variant="h6" color="primary" component="h2" mb={1.5}>
        {t('initiativeAgreement:submission.history')}
      </BCTypography>
      {submissions.map((submission, submissionIndex) => {
        const submissionKey = String(submission.id ?? submissionIndex)
        const evidenceResponses = submission.evidenceResponses || {}
        const requests = informationRequests[String(submission.id)] || []
        const requirements = sectionsFor(
          submission.requirements || [],
          requests
        )
        const submittedLabel = t('initiativeAgreement:submission.submittedAt', {
          date: submission.submittedAt
            ? new Date(submission.submittedAt).toLocaleString()
            : t('initiativeAgreement:submission.noValue')
        })
        return (
          <Accordion
            key={submissionKey}
            expanded={expanded.includes(submissionKey)}
            onChange={(_, isExpanded) =>
              setExpanded((previous) =>
                isExpanded
                  ? [...previous, submissionKey]
                  : previous.filter((id) => id !== submissionKey)
              )
            }
          >
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              {submittedLabel}
            </AccordionSummary>
            <AccordionDetails>
              <SubmissionReviewEvents events={submission.reviewEvents ?? []} />
              {submission.documents?.map((document) => (
                <Button
                  key={document.documentId}
                  onClick={() => onDownload(submission.id, document)}
                  sx={{ mr: 1, mb: 1 }}
                >
                  {[...(document.folderPath || []), document.fileName].join(
                    ' / '
                  )}
                </Button>
              ))}
              <BCBox
                sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}
              >
                {requirements.map((requirement, index) => {
                  const id = requirementKey(requirement)
                  const key = sectionKey(submissionKey, id)
                  const eocRequests = requests.filter(
                    (request) => String(request.evidenceRequirementId) === id
                  )
                  const open = eocRequests.some(
                    (request) => request.status === 'Requested'
                  )
                  return (
                    <EOCRequirementSection
                      key={id}
                      requirement={{ ...requirement, id }}
                      idPrefix={`eoc-history-${submissionKey}`}
                      headingContext={submittedLabel}
                      index={index}
                      response={evidenceResponses[id] || {}}
                      readOnly
                      expanded={expandedSections.includes(key)}
                      setExpanded={(isOpen) => toggleSection(key, isOpen)}
                      statusLabel={
                        open
                          ? t(
                              'initiativeAgreement:informationRequest.requested'
                            )
                          : null
                      }
                    >
                      <EOCInformationRequestHistory
                        designatedActionId={designatedActionId}
                        requests={eocRequests}
                        requirementId={key}
                      />
                    </EOCRequirementSection>
                  )
                })}
              </BCBox>
            </AccordionDetails>
          </Accordion>
        )
      })}
    </BCBox>
  )
}

export default EOCSubmissionHistory
