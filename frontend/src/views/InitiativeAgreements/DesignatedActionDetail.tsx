import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { useParams } from 'react-router-dom'
import type { ReactNode } from 'react'
import Divider from '@mui/material/Divider'
import Stack from '@mui/material/Stack'
import Step from '@mui/material/Step'
import StepLabel from '@mui/material/StepLabel'
import Stepper from '@mui/material/Stepper'
import TextField from '@mui/material/TextField'

import BCAlert from '@/components/BCAlert'
import BCBox from '@/components/BCBox'
import InitiativeAgreementTabs from './components/InitiativeAgreementTabs'
import BCTypography from '@/components/BCTypography'
import BCWidgetCard from '@/components/BCWidgetCard/BCWidgetCard'
import Comments from '@/components/Comments'
import DocumentUploadDialog from '@/components/Documents/DocumentUploadDialog'
import Loading from '@/components/Loading'
import { Role } from '@/components/Role'
import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'
import { dateFormatter } from '@/utils/formatters'
import withRole from '@/utils/withRole'

import {
  useDesignatedActionEoc,
  useDesignatedActionProfile,
  useEvidenceRequirements,
  useMarkDesignatedActionUnderReview,
  useSetRecommendedCredits
} from '@/hooks/useInitiativeAgreements'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useInitiativeAgreementPageStore } from '@/stores/useInitiativeAgreementPageStore'
import { DocumentTree } from './components/DocumentTree'
import { EvidenceOfCompletion } from './components/EvidenceOfCompletion'
import { OUTCOME_INFORMATION_REQUESTED } from './components/evidenceConstants'
import {
  DesignatedActionWorkflow,
  ACTION_REQUEST_INFORMATION,
  PLACEMENT_DECISION,
  PLACEMENT_EVIDENCE
} from './components/DesignatedActionWorkflow'
import { EditDesignatedAction } from './components/EditDesignatedAction'
import { EOCInformationRequestAction } from './components/EOCInformationRequestAction'
import { ProponentEOC } from './components/ProponentEOC'
import DesignatedActionNavigation from './components/DesignatedActionNavigation'
import { DesignatedActionHistoryPanel } from './components/DesignatedActionHistoryPanel'
import { PackageLockNotice } from './components/PackageLockNotice'
import { ChangeOrderStateChip } from './components/ChangeOrderStateChip'
import { SubmissionReviewActions } from './components/SubmissionReviewActions'
import {
  isPackageClosed,
  reviewOpen,
  reviewProgress,
  reviewStatus,
  reviewSubStatus,
  visuallyHidden
} from './submissionStatus'
import { RemoveDesignatedAction } from './components/RemoveDesignatedAction'
import { VersionHistoryButton } from './components/RecordVersions'
import type { EvidenceRequirement } from './components/EvidenceRequirementCard'

// The shared document machinery keys on this string for designated actions.
const PARENT_TYPE = 'designatedAction'

// The wireframe's workflow milestones, on the scale of reviewProgress:
// progress at or past the threshold completes the step.
const WORKFLOW_STEPS = [
  {
    labelKey: 'initiativeAgreement:actionDetail.steps.submissionReceived',
    threshold: 20
  },
  {
    labelKey: 'initiativeAgreement:actionDetail.steps.underway',
    threshold: 30
  },
  {
    labelKey: 'initiativeAgreement:actionDetail.steps.approved',
    threshold: 70
  }
]

const LabelValue = ({ label, value }: { label: string; value?: ReactNode }) => (
  <BCTypography variant="body4" component="p">
    <strong>{label}</strong> {value ?? '—'}
  </BCTypography>
)

const DesignatedActionDetailIDIR = () => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const { initiativeAgreementId = '', designatedActionId = '' } = useParams()
  const [uploadOpen, setUploadOpen] = useState(false)

  const {
    data: action,
    isLoading,
    isError,
    error
  } = useDesignatedActionProfile(designatedActionId)

  const { hasRoles } = useCurrentUser()
  const { mutate: markUnderReview } =
    useMarkDesignatedActionUnderReview(designatedActionId)
  const underReviewMarkedFor = useRef<string | null>(null)
  useEffect(() => {
    if (
      !action ||
      isLoading ||
      action.daActivityOpen !== true ||
      String(action.designatedActionId) !== String(designatedActionId) ||
      underReviewMarkedFor.current === designatedActionId
    ) {
      return
    }
    underReviewMarkedFor.current = designatedActionId
    markUnderReview()
  }, [designatedActionId, action, isLoading, markUnderReview])
  const canRecommend =
    hasRoles?.(roles.ia_analyst) || hasRoles?.(roles.ia_manager)
  // Review, credits and assignment run only while the package is
  // Underway (#5753).
  const daActivityOpen = action?.daActivityOpen === true
  // Once the submission is recommended, or Approved or Rejected, the
  // analyst's review is closed for every role (#5755).
  const analystReviewOpen = daActivityOpen && reviewOpen(action)
  const canEditCredits =
    canRecommend &&
    analystReviewOpen &&
    reviewStatus(action) !== 'Approved' &&
    action?.transactionId == null

  const { data: requirements = [] } =
    useEvidenceRequirements(designatedActionId)
  // The proponent's DA/EOC submission, shared with the read-only view below:
  // it says whether an EOC can be asked about on its own (#5545).
  const { data: eoc } = useDesignatedActionEoc(designatedActionId)
  const eocRequests = eoc?.informationRequests ?? []
  const openRequestIds = eocRequests
    .filter((request) => request.status === 'Requested')
    .map((request) => request.evidenceRequirementId)
  const perEocRequests = Boolean(
    eoc?.informationRequestAvailable || openRequestIds.length
  )

  // The recommended amount is edited here, beside the allocation it is
  // measured against, rather than at the foot of the page (#5079).
  const { mutate: saveCredits } = useSetRecommendedCredits(designatedActionId)
  const [credits, setCredits] = useState('')
  useEffect(() => {
    setCredits(
      action?.recommendedCredits === null ||
        action?.recommendedCredits === undefined
        ? ''
        : String(action.recommendedCredits)
    )
  }, [action?.recommendedCredits])
  const commitCredits = () => {
    const next = credits === '' ? null : Number(credits)
    // A number input sanitises garbage to '', but if a non-number ever
    // arrives it must not be saved as null and read as "cleared".
    if (next !== null && !Number.isInteger(next)) {
      setCredits(
        action?.recommendedCredits == null
          ? ''
          : String(action.recommendedCredits)
      )
      return
    }
    if (next !== (action?.recommendedCredits ?? null)) {
      saveCredits(next)
    }
  }
  const allEvidenceSatisfactory =
    requirements.length > 0 &&
    requirements.every((r) => r.reviewOutcome === 'Satisfactory')

  const queryClient = useQueryClient()
  const refreshAction = () => {
    queryClient.invalidateQueries({ queryKey: ['designated-actions'] })
    queryClient.invalidateQueries({ queryKey: ['evidence-requirements'] })
  }
  const refreshTree = () =>
    queryClient.invalidateQueries({
      queryKey: ['document-tree', PARENT_TYPE, String(designatedActionId)]
    })

  // The breadcrumb reads the hierarchy the URL encodes — the agreement,
  // then the action — so it needs a label for each numeric segment.
  const setAgreementCrumb = useInitiativeAgreementPageStore(
    (state) => state.setAgreementCrumb
  )
  const setParentCrumb = useInitiativeAgreementPageStore(
    (state) => state.setParentCrumb
  )
  useEffect(() => {
    setAgreementCrumb(
      action
        ? `DA${action.actionNumber}-IA${action.initiativeAgreementId}`
        : null
    )
    setParentCrumb(action?.iaCode ?? null)
    return () => {
      setAgreementCrumb(null)
      setParentCrumb(null)
    }
  }, [action, setAgreementCrumb, setParentCrumb])

  if (isLoading) {
    return <Loading message={t('initiativeAgreement:loadingText')} />
  }

  if (isError || !action) {
    return (
      <BCBox>
        <BCAlert data-test="alert-box" severity="error">
          {error?.message || t('initiativeAgreement:actionDetail.loadFailMsg')}
        </BCAlert>
      </BCBox>
    )
  }

  // Once the agreement is Underway its package is read-only (#5554): the
  // action's details, its evidence requirements and its documents. The
  // review on this page carries on.
  const packageEditable = action.packageEditable === true
  const creditAllocation = action.creditAllocation ?? 0
  const formattedCreditAllocation = creditAllocation.toLocaleString('en-CA')
  const creditAllocationLabel = t('initiativeAgreement:actionDetail.upTo', {
    count: creditAllocation
  }).replace(String(creditAllocation), formattedCreditAllocation)
  // The open change order's number while the agreement is in a change
  // order draft (#5555); edits made here wait for the Director's acceptance.
  const inChangeOrder = action.changeOrderNumber != null
  // Edits to the package are offered when it is open and the API says the
  // caller's role may make them (#5552): analysts and managers, and the
  // Director in a Draft or a change order draft.
  const canEditPackage = packageEditable && action.canEditPackage === true
  const progress = reviewProgress(action)
  const actionLabel = `DA${action.actionNumber}-IA${action.initiativeAgreementId}`
  const renderRequestAction = (
    requirement: EvidenceRequirement,
    allRequestsComplete: boolean,
    beforeRequest: () => Promise<void>
  ) => {
    if (requirement.reviewOutcome !== OUTCOME_INFORMATION_REQUESTED) {
      return null
    }
    // While the DA/EOC submission is Submitted, information is requested
    // for this EOC alone and the submission stays Submitted (#5545). The
    // whole-action request remains for actions without a portal submission.
    if (perEocRequests) {
      // An EOC an open change order adds is not the proponent's yet, and
      // one it removes (or whose action it removes) is going away (#5555):
      // neither is asked about. The API refuses both too.
      if (
        ['added', 'removed'].includes(requirement.changeOrderState ?? '') ||
        action?.changeOrderState === 'removed'
      ) {
        return null
      }
      return (
        <EOCInformationRequestAction
          key={`eoc-information-${requirement.evidenceRequirementId}`}
          designatedActionId={designatedActionId}
          requirement={requirement}
          eoc={eoc}
          canRequest={canRecommend}
          beforeRequest={beforeRequest}
        />
      )
    }
    return (
      <DesignatedActionWorkflow
        key={`request-information-${requirement.evidenceRequirementId}`}
        designatedActionId={designatedActionId}
        availableActions={action.availableActions}
        onlyAction={ACTION_REQUEST_INFORMATION}
        canRequestInformation={allRequestsComplete}
        missingInformation={requirement.missingInformation ?? ''}
        beforeAction={beforeRequest}
        placement={PLACEMENT_EVIDENCE}
        onChanged={refreshAction}
      />
    )
  }

  return (
    <BCBox>
      <InitiativeAgreementTabs />
      <BCTypography
        variant="h5"
        color="primary"
        data-test="designated-action-detail-title"
      >
        {t('initiativeAgreement:actionDetail.title')}
        {action.iaCode ? ` - ${action.iaCode}` : ''}
      </BCTypography>
      <Divider sx={{ mt: 2, mb: 3 }} />

      {!packageEditable && (
        <PackageLockNotice status={action.agreementLifecycleStatus} />
      )}
      {inChangeOrder && (
        <BCAlert
          severity="warning"
          dismissible={false}
          noFade
          data-test="action-change-order-banner"
          sx={{ mb: 3 }}
        >
          {t('initiativeAgreement:changeOrder.actionBanner', {
            number: action.changeOrderNumber
          })}
        </BCAlert>
      )}

      {/* Centred on the page, per the design review (#5118). */}
      <Stepper
        alternativeLabel
        sx={{ mb: 3, maxWidth: 640, mx: 'auto' }}
        data-test="designated-action-stepper"
      >
        {WORKFLOW_STEPS.map((step) => (
          <Step key={step.labelKey} completed={progress >= step.threshold}>
            <StepLabel>{t(step.labelKey)}</StepLabel>
          </Step>
        ))}
      </Stepper>

      <BCWidgetCard
        title={t('initiativeAgreement:actionDetail.cardHeader')}
        color="nav"
        data-test="designated-action-card"
        headerAction={
          packageEditable && (
            <BCBox sx={{ display: 'flex', gap: 1 }}>
              <RemoveDesignatedAction action={action} />
              <EditDesignatedAction
                action={action}
                onChanged={refreshAction}
                canEditPackage={canEditPackage}
              />
            </BCBox>
          )
        }
        content={
          <BCBox p={1}>
            <BCBox
              sx={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                gap: 2,
                mb: 2
              }}
            >
              <BCBox sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                <BCTypography variant="h6" color="primary">
                  {action.actionNumber}. {action.name}
                </BCTypography>
                {reviewStatus(action) && (
                  <BCBox
                    component="span"
                    data-test="action-status-chip"
                    sx={{
                      px: 1.5,
                      py: 0.25,
                      borderRadius: 4,
                      // success.contrastText is computed against
                      // success.main, so pairing it with the lighter shade
                      // gives 3.27:1 and fails AA.
                      bgcolor: 'success.main',
                      color: 'success.contrastText',
                      fontSize: '0.8rem'
                    }}
                  >
                    <BCBox component="span" sx={visuallyHidden}>
                      {t(
                        'initiativeAgreement:submissionReview.statusLabel'
                      )}{' '}
                    </BCBox>
                    {reviewStatus(action)}
                  </BCBox>
                )}
                {reviewSubStatus(action) && (
                  <BCBox
                    component="span"
                    data-test="action-sub-status-chip"
                    sx={{
                      px: 1.5,
                      py: 0.25,
                      borderRadius: 4,
                      border: 1,
                      borderColor: 'primary.main',
                      color: 'primary.main',
                      fontSize: '0.8rem'
                    }}
                  >
                    {t('initiativeAgreement:submissionReview.subStatus', {
                      subStatus: reviewSubStatus(action)
                    })}
                  </BCBox>
                )}
                <ChangeOrderStateChip state={action.changeOrderState} />
                <VersionHistoryButton
                  recordType="designated-action"
                  recordId={action.designatedActionId}
                />
              </BCBox>
              <DesignatedActionNavigation
                siblingActionIds={action.siblingActionIds}
                designatedActionId={designatedActionId}
                initiativeAgreementId={initiativeAgreementId}
                actionNumber={action.actionNumber}
                actionLabel={actionLabel}
              />
            </BCBox>

            <Stack spacing={0.5}>
              <LabelValue
                label={t('initiativeAgreement:actionDetail.creditsToBeIssued')}
                value={creditAllocationLabel}
              />
              {canEditCredits ? (
                <BCBox
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 1,
                    flexWrap: 'wrap'
                  }}
                >
                  <label htmlFor="recommended-credits-input">
                    <BCTypography
                      variant="body4"
                      component="span"
                      sx={{ fontWeight: 700 }}
                    >
                      {t('initiativeAgreement:actionDetail.recommendedCredits')}
                    </BCTypography>
                  </label>
                  <TextField
                    id="recommended-credits-input"
                    size="small"
                    type="number"
                    value={credits}
                    inputProps={{
                      min: 0,
                      max: action.creditAllocation ?? undefined,
                      'data-test': 'recommended-credits-input'
                    }}
                    sx={{ width: 160 }}
                    onChange={(event) => setCredits(event.target.value)}
                    onBlur={commitCredits}
                  />
                </BCBox>
              ) : (
                <LabelValue
                  label={t(
                    'initiativeAgreement:actionDetail.recommendedCredits'
                  )}
                  value={
                    action.recommendedCredits != null
                      ? action.recommendedCredits.toLocaleString('en-CA')
                      : null
                  }
                />
              )}
              <LabelValue
                label={t('initiativeAgreement:actionDetail.completionDate')}
                value={
                  action.specifiedDate
                    ? dateFormatter({ value: action.specifiedDate })
                    : null
                }
              />
              {action.completedDate && (
                <LabelValue
                  label={t('initiativeAgreement:actionDetail.completedDate')}
                  value={dateFormatter({ value: action.completedDate })}
                />
              )}
              {action.determination && (
                <LabelValue
                  label={t('initiativeAgreement:actionDetail.determination')}
                  value={action.determination}
                />
              )}
            </Stack>

            {/* The tree draws its own card, title and actions — wrapping
                it in a second bordered box with a second heading only
                made one section look like two. */}
            <BCBox
              sx={{ mt: 3 }}
              data-test="designated-action-documents-section"
            >
              <DocumentTree
                parentType={PARENT_TYPE}
                parentID={designatedActionId}
                enablePreview
                // Subfolders turned on at the business area's request
                // (2026-09-01), superseding the earlier one-level cap.
                allowSubfolders
                readOnly={!packageEditable}
                title={t('initiativeAgreement:actionDetail.documents')}
                headerAction={
                  // Upload stays IDIR-side, like the API.
                  packageEditable && (
                    <Role
                      roles={[
                        roles.ia_analyst,
                        roles.ia_manager,
                        roles.director
                      ]}
                    >
                      <BCTypography
                        component="button"
                        variant="body4"
                        color="link"
                        data-test="upload-documents-button"
                        onClick={() => setUploadOpen(true)}
                        sx={{
                          background: 'none',
                          border: 'none',
                          cursor: 'pointer',
                          textDecoration: 'underline'
                        }}
                      >
                        {t('initiativeAgreement:actionDetail.manageDocuments')}
                      </BCTypography>
                    </Role>
                  )
                }
              />
            </BCBox>
            <hr style={{ margin: '2rem 0' }} />
            <Role roles={[roles.ia_analyst, roles.ia_manager, roles.director]}>
              <EvidenceOfCompletion
                designatedActionId={designatedActionId}
                // The review is the analysts' and managers' (the API
                // refuses directors); the requirements themselves follow
                // the package (#5552, #5554).
                canEdit={canRecommend && analystReviewOpen}
                canEditWording={canEditPackage}
                missingInformationReadOnly={!canRecommend || !analystReviewOpen}
                renderRequestAction={renderRequestAction}
                perEocRequests={perEocRequests}
                lockedMissingInformationIds={openRequestIds}
              />
              <DesignatedActionWorkflow
                designatedActionId={designatedActionId}
                availableActions={action.availableActions}
                recommendedCredits={action.recommendedCredits}
                allEvidenceSatisfactory={allEvidenceSatisfactory}
                hasRequirements={requirements.length > 0}
                placement={PLACEMENT_DECISION}
                onChanged={refreshAction}
              />
              <SubmissionReviewActions
                designatedActionId={designatedActionId}
                submissionActions={action.submissionActions}
                recommended={action.submissionRecommended}
                organizationName={eoc?.organizationName}
                recommendedCredits={action.recommendedCredits}
                allEvidenceSatisfactory={allEvidenceSatisfactory}
                hasOpenInformationRequest={openRequestIds.length > 0}
                onChanged={refreshAction}
              />
            </Role>
          </BCBox>
        }
      />

      {packageEditable && (
        <DocumentUploadDialog
          open={uploadOpen}
          close={() => {
            setUploadOpen(false)
            refreshTree()
          }}
          parentType={PARENT_TYPE}
          parentID={designatedActionId}
          showDeletedItems={false}
        />
      )}

      <ProponentEOC
        key={designatedActionId}
        designatedActionId={designatedActionId}
        readOnly
      />

      {/* The audit trail behind every workflow step (#4898). */}
      <Role roles={[roles.ia_analyst, roles.ia_manager, roles.director]}>
        <DesignatedActionHistoryPanel designatedActionId={designatedActionId} />
      </Role>

      {/* Standard dual-mode thread (#4900); the page is IDIR-only until
          the BCeID story, matching the API. */}
      <BCBox mt={3} data-test="designated-action-comments-section">
        <Comments
          entityType="designatedAction"
          entityId={Number(designatedActionId)}
          commentMode="dual"
          readOnly={isPackageClosed(action.agreementLifecycleStatus)}
        />
      </BCBox>
    </BCBox>
  )
}

const DesignatedActionDetailBase = () => {
  const { hasRoles } = useCurrentUser()
  const { designatedActionId } = useParams()
  if (hasRoles?.(roles.ia_proponent) || hasRoles?.(roles.ia_signer)) {
    return (
      <ProponentEOC
        key={designatedActionId}
        designatedActionId={designatedActionId}
      />
    )
  }
  return <DesignatedActionDetailIDIR />
}

export const DesignatedActionDetail = withRole(
  DesignatedActionDetailBase,
  [
    roles.ia_analyst,
    roles.ia_manager,
    roles.director,
    roles.ia_proponent,
    roles.ia_signer
  ],
  ROUTES.DASHBOARD
)
DesignatedActionDetail.displayName = 'DesignatedActionDetail'
