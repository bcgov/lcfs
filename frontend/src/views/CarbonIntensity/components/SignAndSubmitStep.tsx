import { useEffect, useMemo, useRef, useState } from 'react'
import type { InputHTMLAttributes } from 'react'
import { useTranslation } from 'react-i18next'
import Box from '@mui/material/Box'
import Checkbox from '@mui/material/Checkbox'
import FormControl from '@mui/material/FormControl'
import FormControlLabel from '@mui/material/FormControlLabel'
import FormHelperText from '@mui/material/FormHelperText'
import InputLabel from '@mui/material/InputLabel'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Tooltip from '@mui/material/Tooltip'

import BCButton from '@/components/BCButton'
import BCBox from '@/components/BCBox'
import BCModal from '@/components/BCModal'
import BCTypography from '@/components/BCTypography'
import type {
  CIApplication,
  CIApplicationStep4SavePayload
} from '../ciApplication.types'

type ConsultantValues = {
  consent: boolean
  name: string
  company: string
  email: string
}
type ApplicationAutoSave = {
  draft: ConsultantValues
  saved: ConsultantValues
  observed: ConsultantValues
  queued?: ConsultantValues
  queue?: Promise<void>
}
export type Step4AutoSaveState = Map<number, ApplicationAutoSave>

const sameConsultantValues = (
  current: ConsultantValues,
  next: ConsultantValues
) =>
  current.consent === next.consent &&
  current.name === next.name &&
  current.company === next.company &&
  current.email === next.email

export type SubmitPayload = {
  declarationInformationTrue: boolean
  declarationResponse8Weeks: boolean
  declarationSection206: boolean
  consultantConsent: boolean
  consultantName: string | null
  consultantCompany: string | null
  consultantEmail: string | null
}
type SignAndSubmitStepProps = {
  ciApplication?: CIApplication | null
  currentUser?: {
    firstName?: string
    lastName?: string
    title?: string
    email?: string
  } | null
  onSave?: (payload: SubmitPayload) => unknown | Promise<unknown>
  onAutoSave?: (
    payload: CIApplicationStep4SavePayload
  ) => unknown | Promise<unknown>
  autoSaveState?: Step4AutoSaveState
  onDelete?: (() => void) | null
  isSaving?: boolean
  readOnly?: boolean
  hasSigningAuthority?: boolean
}

const testInputProps = (
  testId: string
): InputHTMLAttributes<HTMLInputElement> =>
  ({ 'data-test': testId }) as InputHTMLAttributes<HTMLInputElement>

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

/**
 * Step 4 — Sign & submit. Renders a locked summary of the CI application
 * (Steps 1-3) plus the three required declarations, signing-authority
 * info auto-filled from the current user, and an optional consultant
 * block. The `Submit application` button performs final validation and
 * delegates the actual mutation to the parent through `onSave`.
 *
 * The consultant fields auto-save on blur through `onAutoSave` (#4772).
 * Step 4 had no save path at all, so details typed here were lost whenever
 * the applicant left the draft instead of submitting.
 */
export const SignAndSubmitStep = ({
  ciApplication,
  currentUser,
  onSave,
  onAutoSave,
  autoSaveState,
  onDelete,
  isSaving = false,
  readOnly = false,
  hasSigningAuthority = true
}: SignAndSubmitStepProps) => {
  const { t } = useTranslation(['common', 'carbonIntensity'])

  const [decl1, setDecl1] = useState(false)
  const [decl2, setDecl2] = useState(false)
  const [decl3, setDecl3] = useState(false)

  const name = ciApplication?.consultantName || ''
  const company = ciApplication?.consultantCompany || ''
  const email = ciApplication?.consultantEmail || ''
  const ciApplicationId = ciApplication?.ciApplicationId
  const localAutoSaveState = useRef<Step4AutoSaveState>(new Map())
  const applications = autoSaveState ?? localAutoSaveState.current
  const [consultant, setConsultant] = useState(
    () =>
      (ciApplicationId && applications.get(ciApplicationId)?.draft) || {
        consent: !!(name || company || email),
        name,
        company,
        email
      }
  )
  const {
    consent: consultantConsent,
    name: consultantName,
    company: consultantCompany,
    email: consultantEmail
  } = consultant

  const [errors, setErrors] = useState<Record<string, string | undefined>>({})
  const [isSubmitConfirmOpen, setIsSubmitConfirmOpen] = useState(false)
  const [pendingPayload, setPendingPayload] = useState<SubmitPayload | null>(
    null
  )

  // Refresh clean drafts without disturbing edits or pending saves.
  useEffect(() => {
    const fromProps = {
      consent: !!(name || company || email),
      name,
      company,
      email
    }
    if (!ciApplicationId) {
      setConsultant(fromProps)
      return
    }
    let application = applications.get(ciApplicationId)
    if (!application) {
      application = { draft: fromProps, saved: fromProps, observed: fromProps }
      applications.set(ciApplicationId, application)
    } else if (
      !sameConsultantValues(application.observed, fromProps) &&
      !application.queue &&
      !application.queued
    ) {
      if (sameConsultantValues(application.draft, application.saved)) {
        application.draft = fromProps
      }
      application.saved = fromProps
    }
    application.observed = fromProps
    setConsultant(application.draft)
  }, [applications, ciApplicationId, name, company, email])

  const updateConsultant = (changes: Partial<ConsultantValues>) => {
    const next = { ...consultant, ...changes }
    const application = ciApplicationId
      ? applications.get(ciApplicationId)
      : undefined
    if (application) application.draft = next
    setConsultant(next)
    return next
  }

  const autoSave = (draft: ConsultantValues) => {
    if (readOnly || !ciApplicationId || !onAutoSave) return
    const application = applications.get(ciApplicationId)
    if (!application) return

    // Keep hidden fields in the draft while clearing the persisted details.
    const next = draft.consent
      ? draft
      : { consent: false, name: '', company: '', email: '' }
    if (sameConsultantValues(application.queued ?? application.saved, next))
      return

    application.queued = next
    const payload: CIApplicationStep4SavePayload = {
      consultantConsent: next.consent,
      consultantName: next.name.trim() || null,
      consultantCompany: next.company.trim() || null,
      consultantEmail: next.email.trim() || null
    }

    const queue = (application.queue ?? Promise.resolve()).then(async () => {
      try {
        await onAutoSave(payload)
        application.saved = next
      } catch {
        // A later blur can retry a failed save.
      } finally {
        if (application.queue === queue) {
          delete application.queued
          delete application.queue
        }
      }
    })
    application.queue = queue
  }

  const handleConsultantBlur = () => autoSave(consultant)

  const handleConsentChange = (checked: boolean) => {
    const next = updateConsultant({ consent: checked })
    if (!checked || next.name || next.company || next.email) autoSave(next)
  }

  const signingAuthority = useMemo(() => {
    if (!currentUser) return { name: '', title: '', email: '' }
    return {
      name: `${currentUser.firstName || ''} ${currentUser.lastName || ''}`.trim(),
      title: currentUser.title || '',
      email: currentUser.email || ''
    }
  }, [currentUser])

  const declarationsDisabled = readOnly || !hasSigningAuthority
  const declarationTooltip = !hasSigningAuthority
    ? t('carbonIntensity:step4.declarations.signingAuthorityRequired')
    : ''
  const buildSubmitPayload = (): SubmitPayload => ({
    declarationInformationTrue: decl1,
    declarationResponse8Weeks: decl2,
    declarationSection206: decl3,
    consultantConsent,
    consultantName: consultantConsent ? consultantName.trim() : null,
    consultantCompany: consultantConsent ? consultantCompany.trim() : null,
    consultantEmail: consultantConsent ? consultantEmail.trim() : null
  })

  const handleSubmit = () => {
    if (!hasSigningAuthority) return

    const newErrors: Record<string, string> = {}
    if (!(decl1 && decl2 && decl3)) {
      newErrors.declarations = t(
        'carbonIntensity:step4.validation.allDeclarationsRequired'
      )
    }
    if (consultantConsent) {
      if (!consultantName.trim()) {
        newErrors.consultantName = t(
          'carbonIntensity:step4.validation.consultantNameRequired'
        )
      }
      if (!consultantCompany.trim()) {
        newErrors.consultantCompany = t(
          'carbonIntensity:step4.validation.consultantCompanyRequired'
        )
      }
      if (!consultantEmail.trim()) {
        newErrors.consultantEmail = t(
          'carbonIntensity:step4.validation.consultantEmailRequired'
        )
      } else if (!EMAIL_REGEX.test(consultantEmail.trim())) {
        newErrors.consultantEmail = t(
          'carbonIntensity:step4.validation.consultantEmailInvalid'
        )
      }
    }
    if (Object.keys(newErrors).length) {
      setErrors(newErrors)
      return
    }
    setErrors({})

    // Confirm before the irreversible submit (#4773).
    setPendingPayload(buildSubmitPayload())
    setIsSubmitConfirmOpen(true)
  }

  const closeSubmitConfirm = () => {
    setIsSubmitConfirmOpen(false)
    setPendingPayload(null)
  }

  const confirmSubmit = () => {
    const payload = pendingPayload
    closeSubmitConfirm()
    if (payload) onSave?.(payload)
  }

  return (
    <Box>
      <BCTypography
        variant="subtitle1"
        sx={{ fontWeight: 600, mb: 1 }}
        data-test="ci-step4-signing-authority-header"
      >
        {t('carbonIntensity:step4.signingAuthorityHeader')}
      </BCTypography>

      <Stack spacing={2.5} sx={{ mb: 3 }}>
        <FormControl error={!!errors.declarations}>
          <Stack spacing={2}>
            <FormControlLabel
              sx={{ alignItems: 'flex-start', m: 0 }}
              control={
                <Tooltip title={declarationTooltip} arrow>
                  <span data-test="ci-step4-decl-1-tooltip">
                    <Checkbox
                      checked={decl1}
                      onChange={(e) => setDecl1(e.target.checked)}
                      disabled={declarationsDisabled}
                      sx={{ pt: 0, pb: 0 }}
                      inputProps={testInputProps('ci-step4-decl-1')}
                    />
                  </span>
                </Tooltip>
              }
              label={
                <BCTypography variant="body2" component="span">
                  {t('carbonIntensity:step4.declarations.informationTrue')}{' '}
                  <BCTypography
                    component="span"
                    variant="body2"
                    sx={{ fontStyle: 'italic', fontWeight: 700 }}
                  >
                    {t('carbonIntensity:step4.declarations.requiredSuffix')}
                  </BCTypography>
                </BCTypography>
              }
            />
            <FormControlLabel
              sx={{ alignItems: 'flex-start', m: 0 }}
              control={
                <Tooltip title={declarationTooltip} arrow>
                  <span data-test="ci-step4-decl-2-tooltip">
                    <Checkbox
                      checked={decl2}
                      onChange={(e) => setDecl2(e.target.checked)}
                      disabled={declarationsDisabled}
                      sx={{ pt: 0, pb: 0 }}
                      inputProps={testInputProps('ci-step4-decl-2')}
                    />
                  </span>
                </Tooltip>
              }
              label={
                <BCTypography variant="body2" component="span">
                  {t('carbonIntensity:step4.declarations.response8Weeks')}{' '}
                  <BCTypography
                    component="span"
                    variant="body2"
                    sx={{ fontStyle: 'italic', fontWeight: 700 }}
                  >
                    {t('carbonIntensity:step4.declarations.requiredSuffix')}
                  </BCTypography>
                </BCTypography>
              }
            />
            <FormControlLabel
              sx={{ alignItems: 'flex-start', m: 0 }}
              control={
                <Tooltip title={declarationTooltip} arrow>
                  <span data-test="ci-step4-decl-3-tooltip">
                    <Checkbox
                      checked={decl3}
                      onChange={(e) => setDecl3(e.target.checked)}
                      disabled={declarationsDisabled}
                      sx={{ pt: 0, pb: 0 }}
                      inputProps={testInputProps('ci-step4-decl-3')}
                    />
                  </span>
                </Tooltip>
              }
              label={
                <BCTypography variant="body2" component="span">
                  {t('carbonIntensity:step4.declarations.section206')}{' '}
                  <BCTypography
                    component="span"
                    variant="body2"
                    sx={{ fontStyle: 'italic', fontWeight: 700 }}
                  >
                    {t('carbonIntensity:step4.declarations.requiredSuffix')}
                  </BCTypography>
                </BCTypography>
              }
            />
          </Stack>
          {errors.declarations && (
            <FormHelperText data-test="ci-step4-decl-error" sx={{ mt: 1 }}>
              {errors.declarations}
            </FormHelperText>
          )}
        </FormControl>
      </Stack>

      <BCBox sx={{ mb: 3 }} data-test="ci-step4-signing-authority-block">
        <BCTypography variant="body2">
          <strong>{t('carbonIntensity:step4.signingAuthorityLabel')}</strong>{' '}
          {signingAuthority.name}
        </BCTypography>
        {signingAuthority.title && (
          <BCTypography variant="body2">
            <strong>{t('carbonIntensity:step4.titleLabel')}</strong>{' '}
            {signingAuthority.title}
          </BCTypography>
        )}
        <BCTypography variant="body2">
          <strong>{t('carbonIntensity:step4.emailLabel')}</strong>{' '}
          {signingAuthority.email}
        </BCTypography>
      </BCBox>

      <BCBox
        sx={{
          border: 1,
          borderColor: 'divider',
          borderRadius: 1,
          p: 2,
          mb: 2
        }}
      >
        <FormControlLabel
          control={
            <Checkbox
              checked={consultantConsent}
              onChange={(e) => handleConsentChange(e.target.checked)}
              disabled={readOnly}
              inputProps={testInputProps('ci-step4-consultant-consent')}
            />
          }
          label={t('carbonIntensity:step4.consultantConsentLabel')}
        />
        {consultantConsent && (
          <Stack
            direction={{ xs: 'column', md: 'row' }}
            spacing={2}
            sx={{ mt: 2 }}
          >
            <Box flex={1}>
              <InputLabel htmlFor="ci-step4-consultant-name" sx={{ pb: 1 }}>
                {t('carbonIntensity:step4.consultantNameLabel')}
              </InputLabel>
              <TextField
                id="ci-step4-consultant-name"
                value={consultantName}
                onChange={(e) => {
                  updateConsultant({ name: e.target.value })
                  if (errors.consultantName) {
                    setErrors((prev) => ({
                      ...prev,
                      consultantName: undefined
                    }))
                  }
                }}
                onBlur={handleConsultantBlur}
                disabled={readOnly}
                fullWidth
                variant="outlined"
                error={!!errors.consultantName}
                helperText={errors.consultantName}
                inputProps={testInputProps('ci-step4-consultant-name')}
              />
            </Box>
            <Box flex={1}>
              <InputLabel htmlFor="ci-step4-consultant-company" sx={{ pb: 1 }}>
                {t('carbonIntensity:step4.consultantCompanyLabel')}
              </InputLabel>
              <TextField
                id="ci-step4-consultant-company"
                value={consultantCompany}
                onChange={(e) => {
                  updateConsultant({ company: e.target.value })
                  if (errors.consultantCompany) {
                    setErrors((prev) => ({
                      ...prev,
                      consultantCompany: undefined
                    }))
                  }
                }}
                onBlur={handleConsultantBlur}
                disabled={readOnly}
                fullWidth
                variant="outlined"
                error={!!errors.consultantCompany}
                helperText={errors.consultantCompany}
                inputProps={testInputProps('ci-step4-consultant-company')}
              />
            </Box>
            <Box flex={1}>
              <InputLabel htmlFor="ci-step4-consultant-email" sx={{ pb: 1 }}>
                {t('carbonIntensity:step4.consultantEmailLabel')}
              </InputLabel>
              <TextField
                id="ci-step4-consultant-email"
                value={consultantEmail}
                onChange={(e) => {
                  updateConsultant({ email: e.target.value })
                  if (errors.consultantEmail) {
                    setErrors((prev) => ({
                      ...prev,
                      consultantEmail: undefined
                    }))
                  }
                }}
                onBlur={handleConsultantBlur}
                disabled={readOnly}
                fullWidth
                variant="outlined"
                error={!!errors.consultantEmail}
                helperText={errors.consultantEmail}
                inputProps={testInputProps('ci-step4-consultant-email')}
              />
            </Box>
          </Stack>
        )}
      </BCBox>

      {/* Delete sits far right, away from the primary action (#4770). */}
      <Stack
        direction="row"
        spacing={2}
        sx={{ mt: 2 }}
        alignItems="center"
        justifyContent="space-between"
      >
        <BCButton
          type="button"
          variant="contained"
          color="primary"
          onClick={handleSubmit}
          disabled={
            readOnly ||
            isSaving ||
            !hasSigningAuthority ||
            !(decl1 && decl2 && decl3)
          }
          data-test="ci-step4-submit-btn"
        >
          {t('carbonIntensity:step4.submit')}
        </BCButton>
        {ciApplication?.ciApplicationId && onDelete && (
          <BCButton
            type="button"
            variant="outlined"
            color="error"
            onClick={onDelete}
            disabled={readOnly || isSaving}
            data-test="ci-step4-delete-btn"
          >
            {t('carbonIntensity:step1.deleteDraft')}
          </BCButton>
        )}
      </Stack>

      <BCModal
        open={isSubmitConfirmOpen}
        onClose={closeSubmitConfirm}
        data={{
          title: t('common:confirmation'),
          primaryButtonText: t('carbonIntensity:step4.submit'),
          primaryButtonAction: confirmSubmit,
          secondaryButtonText: t('common:cancelBtn'),
          content: t('carbonIntensity:step4.submitConfirmText')
        }}
      />
    </Box>
  )
}

SignAndSubmitStep.displayName = 'SignAndSubmitStep'
