import { useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import Box from '@mui/material/Box'
import Link from '@mui/material/Link'
import AddIcon from '@mui/icons-material/Add'

import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import Loading from '@/components/Loading'
import { Role } from '@/components/Role'
import { packageEditorRoles } from './packageEditors'
import {
  useCreateEvidenceRequirement,
  useDeleteEvidenceRequirement,
  useEvidenceRequirements,
  useUpdateEvidenceRequirement
} from '@/hooks/useInitiativeAgreements'
import { evidencePlainText } from './evidenceRichText'
import { EvidenceRequirementCard } from './EvidenceRequirementCard'
import type { EvidenceRequirement } from './EvidenceRequirementCard'
import { OUTCOME_INFORMATION_REQUESTED } from './evidenceConstants'
import { AddEvidenceRequirementModal } from './AddEvidenceRequirementModal'

interface EvidenceOfCompletionProps {
  designatedActionId: number | string
  canEdit?: boolean
  canEditWording?: boolean
  inChangeOrder?: boolean
  renderRequestAction?:
    | ((
        requirement: EvidenceRequirement,
        allRequestsComplete: boolean,
        waitForAllRequirementSaves: () => Promise<void>
      ) => ReactNode)
    | null
  missingInformationReadOnly?: boolean
  perEocRequests?: boolean
  lockedMissingInformationIds?: number[]
}

export const EvidenceOfCompletion = ({
  designatedActionId,
  canEdit = true,
  // The requirements themselves (adding, rewording, removing) are part of
  // the agreement's package (#5554): whether this caller may change them
  // now. Read-only once the package is; in a change order draft the
  // Director may change them too (#5555). The review that canEdit governs
  // carries on either way.
  canEditWording = canEdit,
  inChangeOrder = false,
  renderRequestAction = null,
  missingInformationReadOnly = false,
  // Per-EOC requests (#5545): the cards ask one EOC at a time, so the
  // "complete every request" hint does not apply, and an EOC whose request
  // is open keeps the Missing information that was sent.
  perEocRequests = false,
  lockedMissingInformationIds = []
}: EvidenceOfCompletionProps) => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const [expandedIds, setExpandedIds] = useState<number[]>([])
  const [adding, setAdding] = useState(false)
  const pendingSaves = useRef(new Map<number, Set<Promise<unknown>>>())
  const failedSaves = useRef(new Map<number, Map<string, unknown>>())

  const { data, isLoading } = useEvidenceRequirements(designatedActionId)
  const requirements = (data as EvidenceRequirement[] | undefined) ?? []
  const { mutate: createRequirement, isPending: isCreating } =
    useCreateEvidenceRequirement(designatedActionId)
  const { mutateAsync: updateRequirement } =
    useUpdateEvidenceRequirement(designatedActionId)
  const { mutate: removeRequirement } =
    useDeleteEvidenceRequirement(designatedActionId)
  const requestedRequirements = requirements.filter(
    (requirement) => requirement.reviewOutcome === OUTCOME_INFORMATION_REQUESTED
  )
  const allRequestsComplete =
    requestedRequirements.length > 0 &&
    requestedRequirements.every((requirement) =>
      evidencePlainText(requirement.missingInformation)
    )

  const setRequirementExpanded = (id: number, expanded: boolean) => {
    setExpandedIds((previous) =>
      expanded
        ? previous.includes(id)
          ? previous
          : [...previous, id]
        : previous.filter((expandedId) => expandedId !== id)
    )
  }

  const waitForRequirementSave = async (id: number) => {
    while (true) {
      const pending = pendingSaves.current.get(id)
      if (!pending?.size) break
      await Promise.allSettled([...pending])
    }
    const saveError = failedSaves.current.get(id)?.values().next().value
    if (saveError) throw saveError
  }

  const waitForAllRequirementSaves = async () => {
    const results = await Promise.allSettled(
      requirements.map((requirement) =>
        waitForRequirementSave(requirement.evidenceRequirementId)
      )
    )
    const failedSave = results.find((result) => result.status === 'rejected')
    if (failedSave) throw failedSave.reason
  }

  return (
    <Box sx={{ mt: 3 }} data-test="evidence-of-completion-section">
      <Box
        data-test="eoc-header"
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 2,
          minHeight: 48,
          mb: 2
        }}
      >
        <BCTypography variant="h6" color="primary" component="div">
          {t('initiativeAgreement:evidence.sectionTitle')}
          <Link
            component="button"
            type="button"
            variant="body2"
            data-test="eoc-expand-all"
            onClick={() =>
              setExpandedIds(
                requirements.map(
                  (requirement) => requirement.evidenceRequirementId
                )
              )
            }
            sx={{ ml: 2, mr: 1, textDecoration: 'underline' }}
          >
            {t('report:expandAll')}
          </Link>
          |
          <Link
            component="button"
            type="button"
            variant="body2"
            data-test="eoc-collapse-all"
            onClick={() => setExpandedIds([])}
            sx={{ ml: 1, textDecoration: 'underline' }}
          >
            {t('report:collapseAll')}
          </Link>
        </BCTypography>
        {canEditWording && (
          <Role roles={packageEditorRoles(inChangeOrder)}>
            <BCButton
              type="button"
              variant="outlined"
              color="primary"
              size="small"
              startIcon={<AddIcon sx={{ width: '1rem', height: '1rem' }} />}
              data-test="eoc-add-button"
              onClick={() => setAdding(true)}
            >
              {t('initiativeAgreement:evidence.addEoc')}
            </BCButton>
          </Role>
        )}
      </Box>

      {isLoading ? (
        <Loading message={t('initiativeAgreement:evidence.loading')} />
      ) : (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
          {requirements.map((requirement) => (
            <EvidenceRequirementCard
              designatedActionId={designatedActionId}
              key={requirement.evidenceRequirementId}
              requirement={requirement}
              expanded={expandedIds.includes(requirement.evidenceRequirementId)}
              setExpanded={(expanded) =>
                setRequirementExpanded(
                  requirement.evidenceRequirementId,
                  expanded
                )
              }
              canEdit={canEdit}
              canEditWording={canEditWording}
              missingInformationReadOnly={
                missingInformationReadOnly ||
                lockedMissingInformationIds.includes(
                  requirement.evidenceRequirementId
                )
              }
              actions={renderRequestAction?.(
                requirement,
                allRequestsComplete,
                waitForAllRequirementSaves
              )}
              allRequestsComplete={perEocRequests || allRequestsComplete}
              onSave={(payload, callbacks) => {
                const id = requirement.evidenceRequirementId
                const pending = pendingSaves.current.get(id) ?? new Set()
                const failures = failedSaves.current.get(id) ?? new Map()
                pendingSaves.current.set(id, pending)
                failedSaves.current.set(id, failures)
                const fields = Object.keys(payload).map((field) =>
                  field === 'clearReviewOutcome' ? 'reviewOutcome' : field
                )
                const save = updateRequirement({
                  evidenceRequirementId: id,
                  ...payload
                }).then(
                  (result) => {
                    fields.forEach((field) => failures.delete(field))
                    callbacks.onSuccess(result)
                    return result
                  },
                  (err) => {
                    fields.forEach((field) => failures.set(field, err))
                    callbacks.onError(err)
                    throw err
                  }
                )
                pending.add(save)
                const clearPending = () => {
                  pending.delete(save)
                  if (!pending.size) pendingSaves.current.delete(id)
                }
                save.then(clearPending, clearPending)
              }}
              onRemove={() =>
                removeRequirement(requirement.evidenceRequirementId)
              }
            />
          ))}

          {!requirements.length && (
            <BCTypography variant="body4" color="text.secondary">
              {t('initiativeAgreement:evidence.empty')}
            </BCTypography>
          )}
        </Box>
      )}

      <AddEvidenceRequirementModal
        designatedActionId={designatedActionId}
        open={adding}
        isPending={isCreating}
        onClose={() => setAdding(false)}
        onCreate={createRequirement}
      />
    </Box>
  )
}

export default EvidenceOfCompletion
