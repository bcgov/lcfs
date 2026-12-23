import { CI_APPLICATION_STEPS } from './components/ciWorkflowHelpers'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode, SyntheticEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import Accordion from '@mui/material/Accordion'
import AccordionDetails from '@mui/material/AccordionDetails'
import AccordionSummary from '@mui/material/AccordionSummary'
import Box from '@mui/material/Box'
import ExpandMore from '@mui/icons-material/ExpandMore'
import Grid2 from '@mui/material/Grid2'

import BCAlert, { FloatingAlert } from '@/components/BCAlert'
import BCBox from '@/components/BCBox'
import BCModal, { type ModalData } from '@/components/BCModal'
import BCTypography from '@/components/BCTypography'
import Loading from '@/components/Loading'
import { roles } from '@/constants/roles'
import withRole from '@/utils/withRole'
import ROUTES from '@/routes/routes'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import {
  useCIApplicationOptions,
  useCreateCIApplication,
  useDeleteCIApplication,
  useGetCIApplication,
  useSubmitCIApplication,
  useUpdateCIApplicationStep1,
  useUpdateCIApplicationStep2,
  useUpdateCIApplicationStep3,
  useUpdateCIApplicationStep4
} from '@/hooks/useCIApplication'

import { CIApplicationProgress } from './components/CIApplicationProgress'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import type {
  CIApplicationStep1SavePayload,
  CIApplicationStep3SavePayload,
  CIApplicationStep4SavePayload
} from './ciApplication.types'
import type { ProposedFuelPathwaysSavePayload } from './components/ProposedFuelPathwaysStep'
import type { SubmitPayload } from './components/SignAndSubmitStep'
import { getCIApplicationDisplayStatus } from './components/ciApplicationDisplayStatus'
import { getCIResumeStep } from './ciResumeStep'
import { ApplicationInformationStep } from './components/ApplicationInformationStep'
import { ApplicationSummary } from './components/ApplicationSummary'
import { ProposedFuelPathwaysStep } from './components/ProposedFuelPathwaysStep'
import { DocumentsModellingStep } from './components/DocumentsModellingStep'
import { SignAndSubmitStep } from './components/SignAndSubmitStep'
import { GovernmentDecisionStep } from './components/GovernmentDecisionStep'
import { GeneratedFuelCodesSection } from './components/GeneratedFuelCodesSection'
import { ApprovalSummarySection } from './components/ApprovalSummarySection'
import { StepStub } from './components/StepStub'
import { FuelCodesTabs } from './components/FuelCodesTabs'
import '@/themes/base/colors'
import BCWidgetCard from '@/components/BCWidgetCard/BCWidgetCard'

const getApiError = (err: unknown, fallback: string): string => {
  const error = (err && typeof err === 'object' ? err : {}) as {
    message?: string
    response?: {
      data?: {
        errors?: Array<{ message?: string }>
        detail?: unknown
        message?: unknown
      }
    }
  }
  const data = error.response?.data
  if (!data) return error.message || fallback
  if (Array.isArray(data.errors) && data.errors[0]?.message) {
    return data.errors[0].message
  }
  if (typeof data.detail === 'string' && data.detail) return data.detail
  if (
    typeof data.message === 'string' &&
    data.message !== 'Validation failed'
  ) {
    return data.message
  }
  return error.message || fallback
}

const STEP_KEYS = CI_APPLICATION_STEPS.map((s) => s.key)

const EditViewCIApplicationBase = () => {
  const { t } = useTranslation(['common', 'carbonIntensity'])
  const navigate = useNavigate()
  const alertRef = useRef<FloatingAlertHandle | null>(null)
  const { ciApplicationId } = useParams()
  const isAdd = !ciApplicationId

  const { data: currentUser, hasAnyRole, hasRoles } = useCurrentUser()

  const { data: ciApplication, isLoading: isLoadingApplication } =
    useGetCIApplication(ciApplicationId)
  const { data: tableOptions, isLoading: isLoadingOptions } =
    useCIApplicationOptions()

  const [searchParams, setSearchParams] = useSearchParams()
  const [isDocumentEditorOpen, setIsDocumentEditorOpen] = useState(false)
  const [supplierRequestDate, setSupplierRequestDate] = useState<string | null>(
    null
  )
  // First incomplete step of the saved draft — where the applicant should
  // resume (#4588). Derived from the persisted application, so it is stable
  // across sessions and identical for any user opening the same draft.
  const resumeStep = useMemo(
    () => getCIResumeStep(ciApplication),
    [ciApplication]
  )

  // An explicit `?step=N` always wins: deep links, browser back/forward, and
  // every in-wizard navigation write it. Only the very first open of a draft
  // (no `step` param yet) falls back to the resume step instead of Step 1.
  const stepParam = searchParams.get('step')
  const stepFromUrl = (() => {
    if (stepParam == null) return null
    const raw = Number.parseInt(stepParam, 10)
    if (Number.isNaN(raw)) return 0
    return Math.max(0, Math.min(STEP_KEYS.length - 1, raw - 1))
  })()
  const activeStep = stepFromUrl ?? resumeStep

  const [expanded, setExpanded] = useState<string[]>([STEP_KEYS[activeStep]])
  const [modalData, setModalData] = useState<ModalData | null>(null)

  // Sync the expanded accordion when the active step changes after mount
  // (back/forward navigation, or the resume step resolving once the draft
  // loads). Initial value is already correct via useState.
  const didMount = useRef(false)
  useEffect(() => {
    if (!didMount.current) {
      didMount.current = true
      return
    }
    setExpanded([STEP_KEYS[activeStep]])
  }, [activeStep])

  // Once a submitted/terminal application loads, surface the Government
  // decision panel by default — the wizard accordions for Steps 1–4 are
  // hidden in that state, so step1..step4 in `expanded` would render
  // nothing visible. Runs once when the status flips to non-Draft.
  const didSyncSubmittedExpanded = useRef(false)

  const { mutateAsync: createDraft, isPending: isCreating } =
    useCreateCIApplication()
  const { mutateAsync: updateStep1, isPending: isUpdating } =
    useUpdateCIApplicationStep1(ciApplicationId)
  const { mutateAsync: updateStep2, isPending: isUpdatingStep2 } =
    useUpdateCIApplicationStep2(ciApplicationId)
  const { mutateAsync: updateStep3, isPending: isUpdatingStep3 } =
    useUpdateCIApplicationStep3(ciApplicationId)
  const { mutateAsync: updateStep4, isPending: isUpdatingStep4 } =
    useUpdateCIApplicationStep4(ciApplicationId)
  const { mutateAsync: submitApplication, isPending: isSubmitting } =
    useSubmitCIApplication(ciApplicationId)
  const { mutateAsync: deleteDraft, isPending: isDeleting } =
    useDeleteCIApplication()

  const isSaving =
    isCreating ||
    isUpdating ||
    isUpdatingStep2 ||
    isUpdatingStep3 ||
    isUpdatingStep4 ||
    isSubmitting

  const isGovernment = !!hasAnyRole?.(
    roles.government,
    roles.analyst,
    roles.compliance_manager,
    roles.director
  )

  const ciApplicationWithSupplierRequest = supplierRequestDate
    ? { ...ciApplication, supplierRequestDate }
    : ciApplication

  const handleAccordionToggle =
    (key: string) => (_: SyntheticEvent, isOpen: boolean) => {
      setExpanded((prev) =>
        isOpen
          ? Array.from(new Set([...prev, key]))
          : prev.filter((k) => k !== key)
      )
    }

  const goToStep = useCallback(
    (index: number) => {
      const clamped = Math.max(0, Math.min(STEP_KEYS.length - 1, index))
      const stepKey = STEP_KEYS[clamped]
      setSearchParams(
        (prev) => {
          const next = new URLSearchParams(prev)
          next.set('step', String(clamped + 1))
          return next
        },
        { replace: true }
      )
      setExpanded([stepKey])
      if (typeof document !== 'undefined') {
        requestAnimationFrame(() => {
          document
            .querySelector(`[data-test="ci-step-accordion-${stepKey}"]`)
            ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
        })
      }
    },
    [setSearchParams]
  )

  const handleSubmitApplication = useCallback(
    async (payload: SubmitPayload) => {
      try {
        await submitApplication(payload)
        alertRef.current?.triggerAlert?.({
          message: t('carbonIntensity:step4.submitSuccess'),
          severity: 'success'
        })
        goToStep(4)
      } catch (err) {
        alertRef.current?.triggerAlert?.({
          message: getApiError(err, 'Failed to submit application.'),
          severity: 'error'
        })
      } finally {
        setModalData(null)
      }
    },
    [submitApplication, goToStep, t]
  )

  // Step 4 consultant block auto-saves on blur (#4772). Unlike Steps 1-3 this
  // must not advance the wizard — the applicant is still on Step 4.
  const handleStep4AutoSave = useCallback(
    async (payload: CIApplicationStep4SavePayload) => {
      try {
        await updateStep4(payload)
        alertRef.current?.triggerAlert?.({
          message: t('carbonIntensity:step4.autoSaveSuccess'),
          severity: 'success'
        })
      } catch (err) {
        alertRef.current?.triggerAlert?.({
          message: getApiError(err, 'Failed to save consultant details.'),
          severity: 'error'
        })
      }
    },
    [updateStep4, t]
  )

  const handleStep3Save = useCallback(
    async (payload: CIApplicationStep3SavePayload) => {
      try {
        await updateStep3(payload)
        alertRef.current?.triggerAlert?.({
          message: t('carbonIntensity:step3.saveSuccess'),
          severity: 'success'
        })
        goToStep(3)
      } catch (err) {
        alertRef.current?.triggerAlert?.({
          message: getApiError(err, 'Failed to save Step 3.'),
          severity: 'error'
        })
      }
    },
    [updateStep3, goToStep, t]
  )

  const handleSupplementalDocumentsSubmit = useCallback(
    async (payload: CIApplicationStep3SavePayload) => {
      try {
        await updateStep3(payload)
        alertRef.current?.triggerAlert?.({
          message: t('carbonIntensity:step3.saveSuccess'),
          severity: 'success'
        })
        setIsDocumentEditorOpen(false)
      } catch (err) {
        alertRef.current?.triggerAlert?.({
          message: getApiError(err, 'Failed to submit additional documents.'),
          severity: 'error'
        })
      }
    },
    [updateStep3, t]
  )

  const handleStep2Save = useCallback(
    async (payload: ProposedFuelPathwaysSavePayload) => {
      try {
        await updateStep2(payload)
        alertRef.current?.triggerAlert?.({
          message: t('carbonIntensity:step2.saveSuccess'),
          severity: 'success'
        })
        goToStep(2)
      } catch (err) {
        alertRef.current?.triggerAlert?.({
          message: getApiError(err, 'Failed to save proposed fuel pathways.'),
          severity: 'error'
        })
      }
    },
    [updateStep2, goToStep, t]
  )

  const handleStep1Save = useCallback(
    async (payload: CIApplicationStep1SavePayload) => {
      try {
        if (isAdd) {
          const created = await createDraft(payload)
          alertRef.current?.triggerAlert?.({
            message: t('carbonIntensity:step1.saveSuccess'),
            severity: 'success'
          })
          navigate(
            ROUTES.CI_APPLICATIONS.EDIT.replace(
              ':ciApplicationId',
              created.ciApplicationId
            ),
            { replace: true }
          )
        } else {
          await updateStep1(payload)
          alertRef.current?.triggerAlert?.({
            message: t('carbonIntensity:step1.saveSuccess'),
            severity: 'success'
          })
        }
        goToStep(1)
        return true
      } catch (err) {
        alertRef.current?.triggerAlert?.({
          message: getApiError(err, 'Failed to save application information.'),
          severity: 'error'
        })
        return false
      }
    },
    [isAdd, createDraft, updateStep1, navigate, goToStep, t]
  )

  const openDeleteConfirmation = () => {
    setModalData({
      primaryButtonAction: handleConfirmDelete,
      primaryButtonText: t('common:deleteBtn'),
      secondaryButtonText: t('common:cancelBtn'),
      title: t('carbonIntensity:step1.deleteConfirmTitle'),
      content: (
        <BCTypography variant="body1">
          {t('carbonIntensity:step1.deleteConfirmText')}
        </BCTypography>
      )
    })
  }

  const handleConfirmDelete = async () => {
    try {
      await deleteDraft(ciApplicationId)
      navigate(ROUTES.CI_APPLICATIONS.LIST, {
        state: {
          message: t('carbonIntensity:step1.deleteSuccess'),
          severity: 'success'
        }
      })
    } catch (err) {
      alertRef.current?.triggerAlert?.({
        message: getApiError(err, 'Failed to delete CI application.'),
        severity: 'error'
      })
    } finally {
      setModalData(null)
    }
  }

  const organizationInfo = useMemo(() => {
    // Loaded application — backend returns the full org block (name,
    // operating name, email, phone) on `ci_application.organization`.
    if (ciApplication?.organization) return ciApplication.organization
    // Add mode — the current user's `organization` is the
    // OrganizationSummaryResponseSchema, which only carries name and
    // operatingName. Show what we have; email/phone/address fill in
    // after the draft is saved and re-fetched.
    if (currentUser?.organization) {
      const org = currentUser.organization
      return {
        organizationId: org.organizationId,
        name: org.name,
        operatingName: org.operatingName
      }
    }
    return null
  }, [ciApplication, currentUser])

  const isDraft = ciApplication?.status?.status === 'Draft'
  const displayStatus = getCIApplicationDisplayStatus(ciApplication)
  const isSubmittedOrTerminal = Boolean(
    ciApplication?.status?.status && ciApplication.status.status !== 'Draft'
  )
  const canDelete = !!ciApplicationId && (!ciApplication || isDraft)
  const isDecisionReadOnly =
    ciApplication?.status?.status === 'Completed' ||
    ciApplication?.status?.status === 'Withdrawn'
  const canManageSummaryDocuments =
    isGovernment && isSubmittedOrTerminal && !isDecisionReadOnly
  const canSupplementallyEditPathways =
    !isGovernment &&
    ciApplication?.status?.status === 'Submitted' &&
    !!ciApplication?.pathwaySupplementalEditEnabled
  // After an analyst requests further documentation, the BCeID supplier may
  // upload additional documents to their submitted application (#4644).
  const canSupplementallyEditDocuments =
    !isGovernment &&
    ciApplication?.status?.status === 'Submitted' &&
    !!ciApplication?.documentUploadEnabled
  const hasSigningAuthority = !!hasRoles?.(roles.signing_authority)

  // Hooks must run on every render — keep this above the loading-state
  // early return so hook order stays stable across renders.
  useEffect(() => {
    if (isSubmittedOrTerminal && !didSyncSubmittedExpanded.current) {
      didSyncSubmittedExpanded.current = true
      setExpanded(['step5', 'summary', 'generatedFuelCodes'])
    }
  }, [isSubmittedOrTerminal])

  if (isLoadingOptions || (!isAdd && isLoadingApplication)) {
    return <Loading />
  }

  const stepBodies: Record<string, ReactNode> = {
    step1: (
      <ApplicationInformationStep
        ciApplication={ciApplication}
        organization={organizationInfo}
        unitsOfMeasure={tableOptions?.unitsOfMeasure || []}
        onSave={handleStep1Save}
        onDelete={canDelete ? openDeleteConfirmation : null}
        isSaving={isSaving || isDeleting}
        readOnly={isGovernment || (!isAdd && !isDraft)}
        showEffectiveDateNotice={!isGovernment}
        showOrgInfoConfirmation={!isGovernment}
      />
    ),
    step2: ciApplicationId ? (
      <ProposedFuelPathwaysStep
        ciApplication={ciApplication}
        optionsData={tableOptions}
        onSave={handleStep2Save}
        onDelete={canDelete ? openDeleteConfirmation : null}
        onValidationError={(message) =>
          alertRef.current?.triggerAlert?.({ message, severity: 'error' })
        }
        isSaving={isSaving || isDeleting}
        readOnly={!isDraft}
      />
    ) : (
      <StepStub titleKey="carbonIntensity:steps.step2" />
    ),
    step3: ciApplicationId ? (
      <DocumentsModellingStep
        ciApplication={ciApplication}
        onSave={handleStep3Save}
        onDelete={canDelete ? openDeleteConfirmation : null}
        isSaving={isSaving || isDeleting}
        readOnly={!isDraft}
        showTitle={false}
      />
    ) : (
      <StepStub titleKey="carbonIntensity:steps.step3" />
    ),
    step4: ciApplicationId ? (
      <SignAndSubmitStep
        ciApplication={ciApplication}
        currentUser={currentUser}
        onSave={handleSubmitApplication}
        onAutoSave={handleStep4AutoSave}
        onDelete={canDelete ? openDeleteConfirmation : null}
        isSaving={isSaving || isDeleting}
        readOnly={!isDraft}
        hasSigningAuthority={hasSigningAuthority}
      />
    ) : (
      <StepStub titleKey="carbonIntensity:steps.step4" />
    ),
    step5Decision: isSubmittedOrTerminal ? (
      <GovernmentDecisionStep
        ciApplication={ciApplicationWithSupplierRequest!}
        isGovernment={isGovernment}
        readOnly={isDecisionReadOnly}
        onSupplierRequest={() =>
          setSupplierRequestDate(new Date().toISOString())
        }
        showComments={false}
        showTitle={false}
      />
    ) : (
      <StepStub titleKey="carbonIntensity:steps.step5" />
    ),
    step5Comments: isSubmittedOrTerminal ? (
      <GovernmentDecisionStep
        ciApplication={ciApplication!}
        isGovernment={isGovernment}
        readOnly={isDecisionReadOnly}
        showDecisionPanel={false}
        showTitle={false}
        showCommentsTitle={false}
      />
    ) : (
      <StepStub titleKey="carbonIntensity:steps.step5" />
    ),
    step5: <StepStub titleKey="carbonIntensity:steps.step5" />
  }

  return (
    <Grid2 className="ci-application-edit-container" mx={-1}>
      <FuelCodesTabs />
      <FloatingAlert ref={alertRef} />

      <BCTypography variant="h5" color="primary" data-test="title" my={2}>
        {t('carbonIntensity:carbonIntensityApplication')}
      </BCTypography>

      <CIApplicationProgress
        activeStep={activeStep}
        ciApplication={ciApplicationWithSupplierRequest}
      />

      {!isAdd && ciApplication?.status?.status && (
        <Box mb={2}>
          <BCAlert severity="info">{`Status: ${displayStatus}`}</BCAlert>
        </Box>
      )}

      {/*
        On submitted/terminal applications the editable Steps 1–4
        collapse into a single read-only "Application information"
        accordion below the Government decision panel, per the wireframe.
        Drafts (and new applications) keep the full wizard.
      */}
      {isSubmittedOrTerminal ? (
        <>
          {isGovernment && (
            <BCBox mb={3} data-test="ci-step5-decision-inline">
              {stepBodies.step5Decision}
            </BCBox>
          )}
          {ciApplication?.status?.status === 'Completed' &&
            ciApplication.ciApplicationId != null && (
              <BCBox mb={4} data-test="ci-approval-summary-inline">
                <ApprovalSummarySection
                  ciApplicationId={ciApplication.ciApplicationId}
                />
              </BCBox>
            )}
          {isGovernment &&
            (ciApplication?.generatedFuelCodes?.length ?? 0) > 0 && (
              <BCBox mb={4} data-test="ci-generated-fuel-codes-inline">
                <Accordion
                  key="generatedFuelCodes"
                  expanded={expanded.includes('generatedFuelCodes')}
                  onChange={handleAccordionToggle('generatedFuelCodes')}
                  data-test="ci-generated-fuel-codes-accordion"
                >
                  <AccordionSummary
                    expandIcon={
                      <ExpandMore sx={{ width: '2rem', height: '2rem' }} />
                    }
                  >
                    <BCTypography
                      style={{ display: 'flex', alignItems: 'center' }}
                      variant="h6"
                      color="primary"
                      component="div"
                    >
                      {t('carbonIntensity:step5.generatedFuelCodesHeader')}
                    </BCTypography>
                  </AccordionSummary>
                  <AccordionDetails>
                    <BCBox p={1}>
                      <GeneratedFuelCodesSection
                        ciApplication={ciApplication!}
                        readOnly={ciApplication?.status?.status !== 'Submitted'}
                      />
                    </BCBox>
                  </AccordionDetails>
                </Accordion>
              </BCBox>
            )}
          <BCBox mb={4} data-test="ci-step5-comments-inline">
            <Accordion
              key="step5"
              expanded={expanded.includes('step5')}
              onChange={handleAccordionToggle('step5')}
              data-test="ci-step-accordion-step5"
            >
              <AccordionSummary
                expandIcon={
                  <ExpandMore sx={{ width: '2rem', height: '2rem' }} />
                }
              >
                <BCTypography
                  style={{ display: 'flex', alignItems: 'center' }}
                  variant="h6"
                  color="primary"
                  component="div"
                >
                  {isGovernment
                    ? t('carbonIntensity:step5.commentsToOrganizationHeader')
                    : t('carbonIntensity:step5.commentsToGovernmentHeader')}
                </BCTypography>
              </AccordionSummary>
              <AccordionDetails>
                <BCBox p={1}>{stepBodies.step5Comments}</BCBox>
              </AccordionDetails>
            </Accordion>
          </BCBox>
          <BCWidgetCard
            component="div"
            style={{ height: 'fit-content' }}
            title={t('carbonIntensity:summary.header')}
            sx={{ mt: 2, '& .MuiCardContent-root': { padding: '16px' } }}
            content={
              <BCBox
                sx={{
                  marginTop: '5px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 2
                }}
              >
                <ApplicationSummary
                  ciApplication={ciApplication!}
                  currentUser={currentUser}
                  canEditDocuments={
                    canManageSummaryDocuments || canSupplementallyEditDocuments
                  }
                  onEditDocuments={() => setIsDocumentEditorOpen(true)}
                  canEditPathways={canSupplementallyEditPathways}
                  showOrgInfoConfirmation={!isGovernment}
                  pathwayEditorOptionsData={tableOptions}
                  onSavePathways={handleStep2Save}
                  onPathwayValidationError={(message) =>
                    alertRef.current?.triggerAlert?.({
                      message,
                      severity: 'error'
                    })
                  }
                  isSavingPathways={isSaving}
                />
              </BCBox>
            }
          />
        </>
      ) : (
        CI_APPLICATION_STEPS.map((step, index) => (
          <Accordion
            key={step.key}
            expanded={expanded.includes(step.key)}
            onChange={handleAccordionToggle(step.key)}
            data-test={`ci-step-accordion-${step.key}`}
            sx={{ mb: 1, scrollMarginTop: 96 }}
          >
            <AccordionSummary
              expandIcon={<ExpandMore sx={{ width: '2rem', height: '2rem' }} />}
            >
              <BCTypography
                variant="subtitle1"
                sx={{ fontWeight: 600 }}
                color="primary"
              >
                {`${index + 1}. ${t(step.labelKey)}`}
              </BCTypography>
            </AccordionSummary>
            <AccordionDetails>
              <BCBox p={1}>{stepBodies[step.key]}</BCBox>
            </AccordionDetails>
          </Accordion>
        ))
      )}

      {modalData && (
        <BCModal
          open={!!modalData}
          onClose={() => setModalData(null)}
          data={modalData}
        />
      )}
      <BCModal
        open={isDocumentEditorOpen}
        onClose={() => setIsDocumentEditorOpen(false)}
        data={
          isDocumentEditorOpen
            ? {
                title: t('carbonIntensity:step3.uploadedHeader'),
                secondaryButtonText: t('common:cancelBtn'),
                secondaryButtonAction: () => setIsDocumentEditorOpen(false),
                content: (
                  <DocumentsModellingStep
                    ciApplication={ciApplication}
                    onSave={
                      canSupplementallyEditDocuments
                        ? handleSupplementalDocumentsSubmit
                        : async () => {}
                    }
                    isSaving={isUpdatingStep3}
                    readOnly={false}
                    showTitle={false}
                    showSaveControls={canSupplementallyEditDocuments}
                  />
                )
              }
            : null
        }
      />
    </Grid2>
  )
}

export const EditViewCIApplication = withRole(
  EditViewCIApplicationBase,
  [roles.ci_applicant, roles.government],
  ROUTES.DASHBOARD
)
EditViewCIApplication.displayName = 'EditViewCIApplication'
