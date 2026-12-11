import { useCallback, useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import Box from '@mui/material/Box'
import CircularProgress from '@mui/material/CircularProgress'
import FormControlLabel from '@mui/material/FormControlLabel'
import FormHelperText from '@mui/material/FormHelperText'
import OutlinedInput from '@mui/material/OutlinedInput'
import Radio from '@mui/material/Radio'
import RadioGroup from '@mui/material/RadioGroup'
import Stack from '@mui/material/Stack'

import BCAlert from '@/components/BCAlert'
import BCButton from '@/components/BCButton'
import BCModal from '@/components/BCModal'
import BCTypography from '@/components/BCTypography'
import Comments from '@/components/Comments'
import { Role } from '@/components/Role'
import { CIApplicationReturnHistory } from './CIApplicationReturnHistory'
import { ApprovalSummaryContent } from './ApprovalSummarySection'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { roles } from '@/constants/roles'
import {
  useCIApprovalSummaryPreview,
  useCompleteCIApplicationVerification1,
  useCompleteCIApplicationVerification2,
  useGenerateCIApplicationFuelCodes,
  useRecommendCIApplication,
  useRequestCIApplicationPathwayChanges,
  useRequestCIApplicationDocumentation,
  useRecordCIDecision,
  useUpdateCIApplicationRiskAssessment
} from '@/hooks/useCIApplication'
import colors from '@/themes/base/colors'

interface DecisionApplication extends Record<string, unknown> {
  ciApplicationId?: number
  returnHistory?: { changedAt: string }[]
  verification1Date?: string
  verification2Date?: string
  recommendationDate?: string
  status?: { status?: string }
  preliminaryRiskAssessment?: string
  verification2RiskAssessment?: string
  verification2PriorityScore?: number | string
  priorityScore?: number | string
  pathways?: unknown[]
  generatedFuelCodes?: (Record<string, unknown> & { isValid?: boolean })[]
  documentUploadEnabled?: boolean
  pathwaySupplementalEditEnabled?: boolean
}
interface RequestError {
  message?: string
  response?: { data?: { detail?: string } }
}
type GovernmentDecisionStepProps = {
  ciApplication: DecisionApplication
  isGovernment?: boolean
  readOnly?: boolean
  onSupplierRequest?:
    | ((requestType: 'documentation' | 'pathwayChanges') => void)
    | null
  showDecisionPanel?: boolean
  showComments?: boolean
  showTitle?: boolean
  showCommentsTitle?: boolean
}

const normalizeRisk = (risk?: string | null) =>
  risk === 'Moderate' ? 'Medium' : risk

const isReturnToFirstVerificationPending = (
  ciApplication: DecisionApplication = {}
) => {
  const returnHistory = ciApplication.returnHistory
  if (!Array.isArray(returnHistory) || returnHistory.length === 0) return false
  if (!ciApplication.verification1Date) return true

  const verification1Time = new Date(ciApplication.verification1Date).getTime()
  if (Number.isNaN(verification1Time)) return true

  const latestReturnTime = returnHistory.reduce((latest, entry) => {
    const changedAt = new Date(entry.changedAt).getTime()
    return Number.isNaN(changedAt) ? latest : Math.max(latest, changedAt)
  }, 0)

  return latestReturnTime > 0 && verification1Time <= latestReturnTime
}

export const GovernmentDecisionStep = ({
  ciApplication,
  isGovernment = false,
  readOnly = false,
  onSupplierRequest = null,
  showDecisionPanel = true,
  showComments = true,
  showTitle = true,
  showCommentsTitle = false
}: GovernmentDecisionStepProps) => {
  const { t } = useTranslation(['common', 'carbonIntensity'])
  const ciApplicationId = ciApplication?.ciApplicationId
  const { hasAnyRole } = useCurrentUser()

  const { mutateAsync: recordDecision, isPending: isDeciding } =
    useRecordCIDecision(ciApplicationId)
  const { mutateAsync: completeVerification1, isPending: isVerifying1 } =
    useCompleteCIApplicationVerification1(ciApplicationId)
  const { mutateAsync: completeVerification2, isPending: isVerifying2 } =
    useCompleteCIApplicationVerification2(ciApplicationId)
  const { mutateAsync: recommendToDirector, isPending: isRecommending } =
    useRecommendCIApplication(ciApplicationId)
  const {
    mutateAsync: requestPathwayChanges,
    isPending: isRequestingPathwayChanges
  } = useRequestCIApplicationPathwayChanges(ciApplicationId)
  const {
    mutateAsync: requestDocumentation,
    isPending: isRequestingDocumentation
  } = useRequestCIApplicationDocumentation(ciApplicationId)
  const { mutateAsync: generateFuelCodes, isPending: isGeneratingFuelCodes } =
    useGenerateCIApplicationFuelCodes(ciApplicationId)
  const { mutateAsync: saveRiskAssessmentDraft } =
    useUpdateCIApplicationRiskAssessment(ciApplicationId)

  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [isApprovalPreviewOpen, setIsApprovalPreviewOpen] = useState(false)
  const approvalPreview = useCIApprovalSummaryPreview(ciApplicationId, {
    enabled: isApprovalPreviewOpen
  })
  const status = ciApplication?.status?.status
  const isDirector = hasAnyRole?.(roles.director)
  const isAnalyst = hasAnyRole?.(roles.analyst)
  const isComplianceManager = hasAnyRole?.(roles.compliance_manager)
  const hasWorkflowRole = isAnalyst || isComplianceManager || isDirector
  const isRecommended = status === 'Recommended'
  const isSubmitted = status === 'Submitted'
  const isWithdrawn = status === 'Withdrawn'
  const preliminaryRisk = normalizeRisk(
    ciApplication?.preliminaryRiskAssessment
  )
  const verification2Risk = normalizeRisk(
    ciApplication?.verification2RiskAssessment
  )
  const hasVerification2Draft =
    ciApplication?.verification2RiskAssessment != null ||
    ciApplication?.verification2PriorityScore != null
  const [riskAssessment, setRiskAssessment] = useState(
    verification2Risk || preliminaryRisk || 'Low'
  )
  const [priorityScore, setPriorityScore] = useState(
    hasVerification2Draft
      ? (ciApplication?.verification2PriorityScore ?? '')
      : (ciApplication?.priorityScore ?? '')
  )
  const [requestedPathwayChanges, setRequestedPathwayChanges] = useState(false)
  const [requestedDocumentation, setRequestedDocumentation] = useState(false)
  const previousDocumentUploadEnabled = useRef(
    Boolean(ciApplication?.documentUploadEnabled)
  )
  const [returnReason, setReturnReason] = useState('')
  const [returnReasonError, setReturnReasonError] = useState<string | null>(
    null
  )
  const [
    isRequestDocumentationConfirmOpen,
    setIsRequestDocumentationConfirmOpen
  ] = useState(false)
  const [
    isRequestPathwayChangesConfirmOpen,
    setIsRequestPathwayChangesConfirmOpen
  ] = useState(false)
  const [
    isReturnToFirstVerificationConfirmOpen,
    setIsReturnToFirstVerificationConfirmOpen
  ] = useState(false)
  const [priorityScoreTouched, setPriorityScoreTouched] = useState(false)
  const [
    priorityScoreVerificationAttempted,
    setPriorityScoreVerificationAttempted
  ] = useState(false)

  useEffect(() => {
    const documentUploadEnabled = Boolean(ciApplication?.documentUploadEnabled)
    if (previousDocumentUploadEnabled.current && !documentUploadEnabled) {
      setRequestedDocumentation(false)
    }
    previousDocumentUploadEnabled.current = documentUploadEnabled
  }, [ciApplication?.documentUploadEnabled])

  const priorityScoreNumber = Number(priorityScore)
  const isPriorityScoreValid =
    priorityScore !== '' &&
    Number.isInteger(priorityScoreNumber) &&
    priorityScoreNumber >= 1 &&
    priorityScoreNumber <= 999
  const priorityScoreError =
    ((priorityScoreTouched && priorityScore !== '') ||
      priorityScoreVerificationAttempted) &&
    !isPriorityScoreValid
      ? t('carbonIntensity:step5.priorityScoreInvalid')
      : null

  // The radio group stores 'Medium' but labels it "Moderate"; legacy rows may
  // already hold 'Moderate'. Keep the read-only text using the same wording.
  const riskDisplayLabel = (risk?: string | null) =>
    normalizeRisk(risk) === 'Medium' ? 'Moderate' : risk

  const isLowOrModerateRisk = (risk?: string | null) =>
    ['Low', 'Medium'].includes(normalizeRisk(risk) || '')

  const isLowModerateOrHighRisk = (risk?: string | null) =>
    ['Low', 'Medium', 'High'].includes(normalizeRisk(risk) || '')

  const generatedFuelCodeRequiredFields = [
    'prefixId',
    'fuelSuffix',
    'carbonIntensity',
    'edrms',
    'company',
    'applicationDate',
    'approvalDate',
    'effectiveDate',
    'expirationDate',
    'fuelTypeId',
    'feedstock',
    'feedstockLocation'
  ]

  const isGeneratedFuelCodeReady = (
    row: Record<string, unknown> & { isValid?: boolean }
  ) =>
    row?.isValid === true ||
    generatedFuelCodeRequiredFields.every((field) => {
      const value = row?.[field]
      return value !== undefined && value !== null && value !== ''
    })

  const recordDecisionFor = async (
    nextStatus: string,
    additionalData: Record<string, unknown> = {}
  ) => {
    setError(null)
    setSuccess(null)
    try {
      await recordDecision({ status: nextStatus, ...additionalData })
      setSuccess(t('carbonIntensity:step5.decisionSuccess'))
    } catch (caughtError) {
      const err = caughtError as RequestError
      setError(
        err?.response?.data?.detail ||
          err?.message ||
          'Failed to record decision.'
      )
    }
  }

  const recordWorkflowAction = async (
    action: () => Promise<unknown>,
    successMessage: string
  ) => {
    setError(null)
    setSuccess(null)
    try {
      await action()
      setSuccess(successMessage)
    } catch (caughtError) {
      const err = caughtError as RequestError
      setError(
        err?.response?.data?.detail ||
          err?.message ||
          'Failed to update workflow.'
      )
    }
  }

  // Medium and High risk applications both go through Verification 2; only Low
  // risk completes after Verification 1. Keeping Medium here also keeps the
  // Risk Assessment / Priority Score fields visible, since they render inside
  // the active verification panel (#4741).
  const requiresVerification2 = ['Medium', 'High'].includes(
    preliminaryRisk || ''
  )
  const fuelPathwayCount = ciApplication?.pathways?.length || 0
  const generatedFuelCodesCount = ciApplication?.generatedFuelCodes?.length || 0
  const generatedFuelCodesReady =
    generatedFuelCodesCount > 0 &&
    ciApplication?.generatedFuelCodes?.every(isGeneratedFuelCodeReady)
  const showVerification1Panel =
    hasWorkflowRole && isSubmitted && !ciApplication?.verification1Date
  const showVerification2Panel =
    hasWorkflowRole &&
    isSubmitted &&
    ciApplication?.verification1Date &&
    requiresVerification2 &&
    !ciApplication?.verification2Date
  const showRecommendPanel =
    hasWorkflowRole &&
    isSubmitted &&
    ciApplication?.verification1Date &&
    (!requiresVerification2 || ciApplication?.verification2Date) &&
    !ciApplication?.recommendationDate &&
    generatedFuelCodesReady
  const canGenerateAfterVerification1 =
    ciApplication?.verification1Date &&
    !requiresVerification2 &&
    isLowOrModerateRisk(preliminaryRisk)
  const canGenerateAfterVerification2 =
    ciApplication?.verification2Date &&
    isLowModerateOrHighRisk(verification2Risk || preliminaryRisk)
  const showGenerateFuelCodesButton =
    hasWorkflowRole &&
    isSubmitted &&
    (canGenerateAfterVerification1 || canGenerateAfterVerification2) &&
    !ciApplication?.recommendationDate &&
    generatedFuelCodesCount === 0
  const showDirectorDecisionPanel = isDirector && isRecommended
  const showReturnToFirstVerificationButton =
    hasWorkflowRole &&
    isSubmitted &&
    !!ciApplication?.verification2Date &&
    !ciApplication?.recommendationDate
  const activeVerificationLabel = showVerification2Panel
    ? 'Verification 2'
    : 'Verification 1'

  // Once the last verification is complete both editable panels disappear, and
  // with them the risk assessment / priority score the reviewer entered — the
  // values were only readable from the CI application index (#4797). Keep the
  // saved values on the application as read-only text for the rest of the
  // workflow, preferring the Verification 2 values when that step ran.
  const savedRiskAssessment =
    ciApplication?.verification2RiskAssessment ||
    ciApplication?.preliminaryRiskAssessment ||
    null
  const savedPriorityScore =
    ciApplication?.verification2PriorityScore ??
    ciApplication?.priorityScore ??
    null
  const completedVerificationLabel = ciApplication?.verification2Date
    ? 'Verification 2'
    : 'Verification 1'
  const showVerificationSummary =
    !showVerification1Panel &&
    !showVerification2Panel &&
    !!ciApplication?.verification1Date &&
    (savedRiskAssessment !== null || savedPriorityScore !== null)

  const canEditRiskAssessment =
    !readOnly && (showVerification1Panel || showVerification2Panel)
  const currentRiskAssessmentDraft = {
    preliminaryRiskAssessment: riskAssessment,
    priorityScore: isPriorityScoreValid ? priorityScoreNumber : null
  }
  const riskAssessmentAutosaveRef = useRef({
    draft: currentRiskAssessmentDraft,
    dirty: false,
    enabled: canEditRiskAssessment,
    save: saveRiskAssessmentDraft,
    pending: Promise.resolve()
  })
  Object.assign(riskAssessmentAutosaveRef.current, {
    draft: currentRiskAssessmentDraft,
    enabled: canEditRiskAssessment,
    save: saveRiskAssessmentDraft
  })

  const persistRiskAssessmentDraft = useCallback(async () => {
    const state = riskAssessmentAutosaveRef.current
    if (!state.enabled) return
    if (!state.dirty) return state.pending

    state.dirty = false
    const request = state.save(state.draft)
    state.pending = request
    try {
      await request
    } catch (caughtError) {
      const err = caughtError as RequestError
      if (state.pending === request) state.dirty = true
      const message =
        err?.response?.data?.detail ||
        err?.message ||
        'Failed to save risk assessment.'
      setError(message)
      throw new Error(message)
    }
  }, [])

  useEffect(() => {
    if (!canEditRiskAssessment || !riskAssessmentAutosaveRef.current.dirty)
      return
    const timeout = setTimeout(() => {
      persistRiskAssessmentDraft().catch(() => undefined)
    }, 600)
    return () => clearTimeout(timeout)
  }, [
    canEditRiskAssessment,
    priorityScore,
    persistRiskAssessmentDraft,
    riskAssessment
  ])

  useEffect(
    () => () => {
      const state = riskAssessmentAutosaveRef.current
      if (state.enabled && state.dirty) {
        state.save(state.draft).catch(() => undefined)
      }
    },
    []
  )

  const workflowButtonSx = {
    minHeight: 44,
    px: 2,
    fontSize: '1rem',
    textTransform: 'none'
  }

  const handleRequestDocumentation = () => {
    // Ask the analyst to confirm the request rather than opening the upload
    // utility or firing silently (#4651). Cancelling leaves the button enabled;
    // only confirming performs the action and disables it.
    setIsRequestDocumentationConfirmOpen(true)
  }

  const handleReturnToFirstVerification = () => {
    setReturnReasonError(null)
    setReturnReason('')
    setIsReturnToFirstVerificationConfirmOpen(true)
  }

  const confirmReturnToFirstVerification = () => {
    const trimmedReason = returnReason.trim()
    if (!trimmedReason) {
      setReturnReasonError(t('carbonIntensity:step5.returnReasonRequired'))
      return
    }

    setIsReturnToFirstVerificationConfirmOpen(false)
    setReturnReasonError(null)
    recordWorkflowAction(
      async () =>
        recordDecisionFor('Submitted', {
          returnToFirstVerification: true,
          reason: trimmedReason,
          comment: trimmedReason
        }),
      t('carbonIntensity:step5.workflowSuccess')
    )
  }

  const confirmRequestDocumentation = () => {
    // Enable additional-document uploads for the supplier on the submitted
    // application (#4644), mirroring the pathway-changes request. Persists
    // document_upload_enabled so the BCeID user gets an upload path.
    setIsRequestDocumentationConfirmOpen(false)
    setRequestedDocumentation(true)
    onSupplierRequest?.('documentation')
    recordWorkflowAction(async () => {
      await persistRiskAssessmentDraft()
      return requestDocumentation()
    }, t('carbonIntensity:step5.workflowSuccess'))
  }

  const handleRequestPathwayChanges = () => {
    // Ask the analyst to confirm before requesting pathway changes (#4829).
    // Cancelling leaves the button enabled; only confirming performs the
    // action and disables it.
    setIsRequestPathwayChangesConfirmOpen(true)
  }

  const confirmRequestPathwayChanges = () => {
    setIsRequestPathwayChangesConfirmOpen(false)
    setRequestedPathwayChanges(true)
    onSupplierRequest?.('pathwayChanges')
    recordWorkflowAction(async () => {
      await persistRiskAssessmentDraft()
      return requestPathwayChanges()
    }, t('carbonIntensity:step5.workflowSuccess'))
  }

  const requireValidPriorityScore = () => {
    setPriorityScoreTouched(true)
    setPriorityScoreVerificationAttempted(true)
    if (isPriorityScoreValid) return priorityScoreNumber
    setError(t('carbonIntensity:step5.priorityScoreInvalid'))
    setSuccess(null)
    return null
  }

  const handleCompleteVerification1 = () => {
    const validPriorityScore = requireValidPriorityScore()
    if (validPriorityScore === null) return

    recordWorkflowAction(async () => {
      await persistRiskAssessmentDraft()
      return completeVerification1({
        preliminaryRiskAssessment: riskAssessment,
        priorityScore: validPriorityScore
      })
    }, t('carbonIntensity:step5.workflowSuccess'))
  }

  const handleCompleteVerification2 = () => {
    const validPriorityScore = requireValidPriorityScore()
    if (validPriorityScore === null) return

    recordWorkflowAction(async () => {
      await persistRiskAssessmentDraft()
      return completeVerification2({
        preliminaryRiskAssessment: riskAssessment,
        priorityScore: validPriorityScore
      })
    }, t('carbonIntensity:step5.workflowSuccess'))
  }

  return (
    <Box>
      {showTitle && (
        <BCTypography variant="h6" sx={{ pb: 2, color: colors.primary.main }}>
          {t('carbonIntensity:step5.title')}
        </BCTypography>
      )}

      {error && (
        <BCAlert severity="error" sx={{ mb: 1 }}>
          {error}
        </BCAlert>
      )}
      {success && (
        <BCAlert severity="success" sx={{ mb: 1 }}>
          {success}
        </BCAlert>
      )}

      {showDecisionPanel && isGovernment && (
        <Role
          roles={[
            roles.government,
            roles.analyst,
            roles.compliance_manager,
            roles.director
          ]}
        >
          <Box
            sx={{
              bgcolor: 'background.grey',
              p: 2,
              mb: 3,
              borderRadius: 1
            }}
            data-test="ci-step5-decision-panel"
          >
            {(showVerification1Panel || showVerification2Panel) && (
              <>
                <BCTypography
                  variant="h6"
                  sx={{ fontWeight: 700, color: 'primary.main', mb: 2 }}
                >
                  {activeVerificationLabel}
                </BCTypography>
                <Stack
                  direction={{ xs: 'column', lg: 'row' }}
                  spacing={4}
                  alignItems={{ xs: 'flex-start', lg: 'center' }}
                  sx={{ mb: 2 }}
                >
                  <Stack direction="row" alignItems="center" spacing={1.5}>
                    <BCTypography variant="body2" sx={{ fontWeight: 700 }}>
                      {t('carbonIntensity:step5.riskAssessment')}:
                    </BCTypography>
                    <RadioGroup
                      row
                      value={riskAssessment}
                      onChange={(event) => {
                        riskAssessmentAutosaveRef.current.dirty = true
                        setRiskAssessment(event.target.value)
                      }}
                    >
                      <FormControlLabel
                        labelPlacement="start"
                        sx={{ mr: 3 }}
                        value="Low"
                        control={<Radio size="small" />}
                        label="Low"
                        disabled={readOnly}
                      />
                      <FormControlLabel
                        labelPlacement="start"
                        sx={{ mr: 3 }}
                        value="Medium"
                        control={<Radio size="small" />}
                        label="Moderate"
                        disabled={readOnly}
                      />
                      <FormControlLabel
                        labelPlacement="start"
                        sx={{ mr: 3 }}
                        value="High"
                        control={<Radio size="small" />}
                        label="High"
                        disabled={readOnly}
                      />
                    </RadioGroup>
                  </Stack>
                  <Stack spacing={0.5}>
                    <Stack direction="row" alignItems="center" spacing={1}>
                      <BCTypography variant="body2" sx={{ fontWeight: 700 }}>
                        {t('carbonIntensity:step5.priorityScore')}:
                      </BCTypography>
                      <OutlinedInput
                        type="text"
                        inputProps={{
                          'data-test': 'ci-priority-score-input',
                          inputMode: 'numeric',
                          pattern: '[0-9]*',
                          min: 1,
                          max: 999
                        }}
                        value={priorityScore}
                        error={!!priorityScoreError}
                        onBlur={() => {
                          setPriorityScoreTouched(true)
                          persistRiskAssessmentDraft().catch(() => undefined)
                        }}
                        onChange={(event) => {
                          const nextValue = event.target.value
                          if (!/^\d*$/.test(nextValue)) return
                          riskAssessmentAutosaveRef.current.dirty = true
                          if (nextValue === '') {
                            setPriorityScore('')
                            return
                          }
                          const numericValue = Number(nextValue)
                          setPriorityScore(
                            Math.min(numericValue, 999).toString()
                          )
                        }}
                        disabled={readOnly}
                        sx={{
                          width: 106,
                          height: 42,
                          border: 1,
                          borderColor: 'grey.400',
                          bgcolor: 'common.white',
                          color: 'primary.main',
                          fontWeight: 700,
                          fontSize: '1rem',
                          textAlign: 'center',
                          '& input': {
                            p: 0,
                            textAlign: 'center'
                          }
                        }}
                      />
                    </Stack>
                    {priorityScoreError && (
                      <FormHelperText error sx={{ m: 0 }}>
                        {priorityScoreError}
                      </FormHelperText>
                    )}
                  </Stack>
                  <Stack direction="row" alignItems="center" spacing={1}>
                    <BCTypography variant="body2" sx={{ fontWeight: 700 }}>
                      {t('carbonIntensity:step5.numberOfFuelPathways')}:
                    </BCTypography>
                    <BCTypography variant="body2">
                      {fuelPathwayCount}
                    </BCTypography>
                  </Stack>
                </Stack>
              </>
            )}

            {showVerificationSummary && (
              <Box sx={{ mb: 2 }} data-test="ci-verification-summary">
                <BCTypography
                  variant="h6"
                  sx={{ fontWeight: 700, color: 'primary.main', mb: 2 }}
                >
                  {completedVerificationLabel}
                </BCTypography>
                <Stack
                  component="dl"
                  direction={{ xs: 'column', lg: 'row' }}
                  spacing={{ xs: 1, lg: 4 }}
                  alignItems={{ xs: 'flex-start', lg: 'center' }}
                  sx={{ my: 0 }}
                >
                  <Stack direction="row" alignItems="center" spacing={1.5}>
                    <BCTypography
                      component="dt"
                      variant="body2"
                      sx={{ fontWeight: 700 }}
                    >
                      {t('carbonIntensity:step5.riskAssessment')}:
                    </BCTypography>
                    <BCTypography
                      component="dd"
                      variant="body2"
                      sx={{ m: 0 }}
                      data-test="ci-verification-summary-risk"
                    >
                      {riskDisplayLabel(savedRiskAssessment) ||
                        t('carbonIntensity:step5.notRecorded')}
                    </BCTypography>
                  </Stack>
                  <Stack direction="row" alignItems="center" spacing={1.5}>
                    <BCTypography
                      component="dt"
                      variant="body2"
                      sx={{ fontWeight: 700 }}
                    >
                      {t('carbonIntensity:step5.priorityScore')}:
                    </BCTypography>
                    <BCTypography
                      component="dd"
                      variant="body2"
                      sx={{ m: 0 }}
                      data-test="ci-verification-summary-priority-score"
                    >
                      {savedPriorityScore ??
                        t('carbonIntensity:step5.notRecorded')}
                    </BCTypography>
                  </Stack>
                </Stack>
              </Box>
            )}

            <Stack direction="row" spacing={1.5} flexWrap="wrap" useFlexGap>
              {showVerification1Panel && (
                <BCButton
                  type="button"
                  variant="contained"
                  color="primary"
                  sx={workflowButtonSx}
                  disabled={readOnly || isVerifying1}
                  onClick={handleCompleteVerification1}
                  data-test="ci-verification-1-complete-btn"
                >
                  {t('carbonIntensity:step5.verification1Complete')}
                </BCButton>
              )}
              {showVerification2Panel && (
                <BCButton
                  type="button"
                  variant="contained"
                  color="primary"
                  sx={workflowButtonSx}
                  disabled={readOnly || isVerifying2}
                  onClick={handleCompleteVerification2}
                  data-test="ci-verification-2-complete-btn"
                >
                  {t('carbonIntensity:step5.verification2Complete')}
                </BCButton>
              )}
              {showGenerateFuelCodesButton && (
                <BCButton
                  type="button"
                  variant="contained"
                  color="primary"
                  sx={workflowButtonSx}
                  disabled={readOnly || isGeneratingFuelCodes}
                  onClick={() =>
                    recordWorkflowAction(
                      () => generateFuelCodes(),
                      t('carbonIntensity:step5.workflowSuccess')
                    )
                  }
                  data-test="ci-generate-fuel-codes-btn"
                >
                  {t('carbonIntensity:step5.generateFuelCodes')}
                </BCButton>
              )}
              {showRecommendPanel && (
                <BCButton
                  type="button"
                  variant="contained"
                  color="primary"
                  sx={workflowButtonSx}
                  disabled={readOnly || isRecommending}
                  onClick={() =>
                    recordWorkflowAction(
                      () => recommendToDirector(),
                      t('carbonIntensity:step5.workflowSuccess')
                    )
                  }
                  data-test="ci-recommend-to-director-btn"
                >
                  {t('carbonIntensity:step5.recommendToDirector')}
                </BCButton>
              )}
              {showReturnToFirstVerificationButton && (
                <BCButton
                  type="button"
                  variant="outlined"
                  color="primary"
                  sx={workflowButtonSx}
                  disabled={readOnly || isDeciding}
                  onClick={handleReturnToFirstVerification}
                  data-test="ci-return-to-first-verification-btn"
                >
                  {t('carbonIntensity:step5.returnToFirstVerification')}
                </BCButton>
              )}
              {hasWorkflowRole && isSubmitted && (
                <>
                  <BCButton
                    type="button"
                    variant="outlined"
                    color="primary"
                    sx={workflowButtonSx}
                    disabled={
                      readOnly ||
                      requestedDocumentation ||
                      !!ciApplication?.documentUploadEnabled ||
                      isRequestingDocumentation
                    }
                    onClick={handleRequestDocumentation}
                    data-test="ci-request-documentation-btn"
                  >
                    {t('carbonIntensity:step5.requestDocumentation')}
                  </BCButton>
                  <BCButton
                    type="button"
                    variant="outlined"
                    color="primary"
                    sx={workflowButtonSx}
                    disabled={
                      readOnly ||
                      requestedPathwayChanges ||
                      !!ciApplication?.pathwaySupplementalEditEnabled ||
                      isRequestingPathwayChanges
                    }
                    onClick={handleRequestPathwayChanges}
                    data-test="ci-request-pathway-changes-btn"
                  >
                    {t('carbonIntensity:step5.requestPathwayChanges')}
                  </BCButton>
                </>
              )}
              {isGovernment && (isSubmitted || isRecommended) && (
                <BCButton
                  type="button"
                  variant="outlined"
                  color="error"
                  sx={workflowButtonSx}
                  disabled={readOnly || isDeciding}
                  onClick={() => recordDecisionFor('Withdrawn')}
                  data-test="ci-step5-withdraw-btn"
                >
                  {t('carbonIntensity:step5.withdrawBtn')}
                </BCButton>
              )}
              {isGovernment && isWithdrawn && (
                <BCButton
                  type="button"
                  variant="contained"
                  color="primary"
                  sx={workflowButtonSx}
                  disabled={isDeciding}
                  onClick={() => recordDecisionFor('Submitted')}
                  data-test="ci-step5-reactivate-btn"
                >
                  {t('carbonIntensity:step5.reactivateBtn')}
                </BCButton>
              )}
              {showDirectorDecisionPanel && (
                <>
                  <BCButton
                    type="button"
                    variant="outlined"
                    color="primary"
                    sx={workflowButtonSx}
                    disabled={isDeciding}
                    onClick={() => setIsApprovalPreviewOpen(true)}
                    data-test="ci-approval-summary-preview-btn"
                  >
                    {t('carbonIntensity:approvalSummary.previewBtn')}
                  </BCButton>
                  <BCButton
                    type="button"
                    variant="contained"
                    color="primary"
                    sx={workflowButtonSx}
                    disabled={readOnly || isDeciding}
                    onClick={() => recordDecisionFor('Completed')}
                    data-test="ci-approve-btn"
                  >
                    {t('carbonIntensity:step5.approveBtn')}
                  </BCButton>
                  <BCButton
                    type="button"
                    variant="outlined"
                    color="primary"
                    sx={workflowButtonSx}
                    disabled={readOnly || isDeciding}
                    onClick={() => recordDecisionFor('Submitted')}
                    data-test="ci-return-to-analyst-btn"
                  >
                    {t('carbonIntensity:step5.returnToAnalyst')}
                  </BCButton>
                </>
              )}
            </Stack>
            <CIApplicationReturnHistory
              returnHistory={ciApplication?.returnHistory}
              highlightPending={isReturnToFirstVerificationPending(
                ciApplication
              )}
            />
          </Box>
        </Role>
      )}

      {showComments && (
        <Box sx={{ mb: 2 }} data-test="ci-step5-comments">
          {showCommentsTitle && (
            <BCTypography
              variant="h6"
              sx={{ fontWeight: 700, color: 'primary.main', mb: 2 }}
            >
              {t('carbonIntensity:step5.commentsToOrganizationHeader')}
            </BCTypography>
          )}
          {ciApplicationId ? (
            <Comments
              entityType="ciApplication"
              entityId={ciApplicationId}
              commentMode="dual"
            />
          ) : (
            <BCTypography variant="body2" color="text.secondary">
              {t('carbonIntensity:step5.noComments')}
            </BCTypography>
          )}
        </Box>
      )}
      <BCModal
        open={isApprovalPreviewOpen}
        onClose={() => setIsApprovalPreviewOpen(false)}
        data={{
          title: t('carbonIntensity:approvalSummary.previewTitle'),
          secondaryButtonText: t('carbonIntensity:approvalSummary.closeBtn'),
          content: (
            <Stack spacing={2} data-test="ci-approval-summary-preview">
              <BCTypography variant="body2" color="text.secondary">
                {t('carbonIntensity:approvalSummary.previewIntro')}
              </BCTypography>
              {approvalPreview.isError ? (
                <BCAlert severity="error" noFade>
                  {t('carbonIntensity:approvalSummary.previewError')}
                </BCAlert>
              ) : approvalPreview.data ? (
                <ApprovalSummaryContent
                  html={approvalPreview.data.contentHtml}
                  dataTest="ci-approval-summary-preview-content"
                />
              ) : (
                <Box sx={{ display: 'flex', justifyContent: 'center', py: 3 }}>
                  <CircularProgress size={28} />
                </Box>
              )}
            </Stack>
          )
        }}
      />
      <BCModal
        open={isRequestDocumentationConfirmOpen}
        onClose={() => setIsRequestDocumentationConfirmOpen(false)}
        data={{
          title: t('carbonIntensity:step5.requestDocumentationConfirmTitle'),
          primaryButtonText: t('carbonIntensity:step5.requestDocumentation'),
          primaryButtonAction: confirmRequestDocumentation,
          secondaryButtonText: t('common:cancelBtn'),
          content: (
            <BCTypography variant="body1">
              {t('carbonIntensity:step5.requestDocumentationConfirmText')}
            </BCTypography>
          )
        }}
      />
      <BCModal
        open={isRequestPathwayChangesConfirmOpen}
        onClose={() => setIsRequestPathwayChangesConfirmOpen(false)}
        data={{
          title: t('carbonIntensity:step5.requestPathwayChangesConfirmTitle'),
          primaryButtonText: t('carbonIntensity:step5.requestPathwayChanges'),
          primaryButtonAction: confirmRequestPathwayChanges,
          secondaryButtonText: t('common:cancelBtn'),
          content: (
            <BCTypography variant="body1">
              {t('carbonIntensity:step5.requestPathwayChangesConfirmText')}
            </BCTypography>
          )
        }}
      />
      <BCModal
        open={isReturnToFirstVerificationConfirmOpen}
        onClose={() => {
          setIsReturnToFirstVerificationConfirmOpen(false)
          setReturnReasonError(null)
        }}
        data={{
          title: t(
            'carbonIntensity:step5.returnToFirstVerificationConfirmTitle'
          ),
          primaryButtonText: t(
            'carbonIntensity:step5.returnToFirstVerification'
          ),
          primaryButtonAction: confirmReturnToFirstVerification,
          secondaryButtonText: t('common:cancelBtn'),
          content: (
            <Stack spacing={2}>
              <BCTypography variant="body2">
                {t(
                  'carbonIntensity:step5.returnToFirstVerificationConfirmText'
                )}
              </BCTypography>
              <OutlinedInput
                multiline
                minRows={3}
                value={returnReason}
                error={!!returnReasonError}
                onChange={(event) => {
                  setReturnReason(event.target.value)
                  if (returnReasonError) setReturnReasonError(null)
                }}
                placeholder={t(
                  'carbonIntensity:step5.returnToFirstVerificationReasonPlaceholder'
                )}
                sx={{
                  width: '100%',
                  bgcolor: 'common.white',
                  borderRadius: 1,
                  '& .MuiOutlinedInput-notchedOutline': {
                    borderColor: returnReasonError ? 'error.main' : 'grey.400'
                  }
                }}
              />
              {returnReasonError && (
                <FormHelperText error sx={{ mt: 0 }}>
                  {returnReasonError}
                </FormHelperText>
              )}
            </Stack>
          )
        }}
      />
    </Box>
  )
}

GovernmentDecisionStep.displayName = 'GovernmentDecisionStep'
