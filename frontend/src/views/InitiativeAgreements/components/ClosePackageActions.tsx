import { useId, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'

import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import { useCloseAgreement } from '@/hooks/useInitiativeAgreements'
import type { InitiativeAgreementProfile } from '@/hooks/useInitiativeAgreements'

const COMPLETE = 'complete'
const CANCEL = 'cancel'
type CloseAction = typeof COMPLETE | typeof CANCEL

interface ClosePackageActionsProps {
  agreement: InitiativeAgreementProfile
  onSuccess?: (action: CloseAction) => void
}

const errorDetail = (error: unknown): ReactNode | undefined => {
  const detail = (error as { response?: { data?: { detail?: unknown } } })
    ?.response?.data?.detail
  return typeof detail === 'string' ? detail : undefined
}

// A Director completes or cancels an Underway package (#5758). The API says
// which of the two this caller has now (packageActions), so the page and the
// server cannot disagree. Both ask for confirmation, and canceling needs a
// reason. A refusal, such as a designated action that is still under review,
// stays in the dialog, where it can be read before going back.
export const ClosePackageActions = ({
  agreement,
  onSuccess
}: ClosePackageActionsProps) => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const [open, setOpen] = useState(false)
  // Kept while the dialog closes, so its text does not change on the way out.
  const [action, setAction] = useState<CloseAction>(COMPLETE)
  const [reason, setReason] = useState('')
  const [reasonMissing, setReasonMissing] = useState(false)
  const [error, setError] = useState<ReactNode>('')
  const reasonRef = useRef<HTMLTextAreaElement | null>(null)
  const id = useId()
  const { mutate: closeAgreement, isPending } = useCloseAgreement(
    agreement.initiativeAgreementId
  )

  const offered = agreement.packageActions ?? []
  if (offered.length === 0) return null

  const start = (next: CloseAction) => {
    setAction(next)
    setReason('')
    setReasonMissing(false)
    setError('')
    setOpen(true)
  }

  const confirm = () => {
    if (action === CANCEL && !reason.trim()) {
      setReasonMissing(true)
      reasonRef.current?.focus()
      return
    }
    setError('')
    closeAgreement(
      { action, ...(action === CANCEL ? { reason: reason.trim() } : {}) },
      {
        onSuccess: () => {
          setOpen(false)
          onSuccess?.(action)
        },
        onError: (err) =>
          setError(
            errorDetail(err) || t('initiativeAgreement:closePackage.failed')
          )
      }
    )
  }

  return (
    <Stack
      direction="row"
      spacing={2}
      mt={3}
      flexWrap="wrap"
      useFlexGap
      justifyContent="flex-end"
      role="group"
      aria-label={t('initiativeAgreement:closePackage.groupLabel')}
      data-test="close-package-actions"
    >
      {offered.includes(CANCEL) && (
        <BCButton
          type="button"
          variant="outlined"
          color="error"
          data-test="cancel-package-button"
          onClick={() => start(CANCEL)}
        >
          {t('initiativeAgreement:closePackage.cancel.button')}
        </BCButton>
      )}
      {offered.includes(COMPLETE) && (
        <BCButton
          type="button"
          variant="contained"
          color="primary"
          data-test="complete-package-button"
          onClick={() => start(COMPLETE)}
        >
          {t('initiativeAgreement:closePackage.complete.button')}
        </BCButton>
      )}

      <Dialog
        open={open}
        onClose={() => !isPending && setOpen(false)}
        aria-labelledby={`${id}-title`}
        aria-describedby={`${id}-message`}
        data-test="close-package-dialog"
      >
        <DialogTitle id={`${id}-title`}>
          {t(`initiativeAgreement:closePackage.${action}.title`)}
        </DialogTitle>
        <DialogContent>
          <BCTypography
            id={`${id}-message`}
            variant="body4"
            component="p"
            data-test="close-package-message"
            sx={{ mt: 2 }}
          >
            {t(`initiativeAgreement:closePackage.${action}.message`)}
          </BCTypography>
          {action === CANCEL && (
            <TextField
              multiline
              minRows={3}
              fullWidth
              autoFocus
              required
              margin="normal"
              label={t('initiativeAgreement:closePackage.cancel.reasonLabel')}
              value={reason}
              error={reasonMissing}
              helperText={t(
                reasonMissing
                  ? 'initiativeAgreement:closePackage.cancel.reasonRequired'
                  : 'initiativeAgreement:closePackage.cancel.reasonHelp'
              )}
              inputRef={reasonRef}
              inputProps={{ 'data-test': 'cancel-package-reason' }}
              FormHelperTextProps={{
                role: reasonMissing ? 'alert' : undefined
              }}
              onChange={(event) => {
                setReason(event.target.value)
                if (event.target.value.trim()) setReasonMissing(false)
              }}
            />
          )}
          {error && (
            <BCTypography
              variant="body4"
              color="error"
              component="p"
              role="alert"
              data-test="close-package-error"
              sx={{ mt: 1 }}
            >
              {error}
            </BCTypography>
          )}
        </DialogContent>
        <DialogActions>
          {/* "Cancel" here would be read as canceling the agreement. */}
          <BCButton
            type="button"
            variant="outlined"
            color="primary"
            disabled={isPending}
            data-test="close-package-back"
            onClick={() => setOpen(false)}
          >
            {t('initiativeAgreement:closePackage.goBack')}
          </BCButton>
          <BCButton
            type="button"
            variant="contained"
            color={action === CANCEL ? 'error' : 'primary'}
            disabled={isPending}
            data-test="close-package-confirm"
            onClick={confirm}
          >
            {t(`initiativeAgreement:closePackage.${action}.button`)}
          </BCButton>
        </DialogActions>
      </Dialog>
    </Stack>
  )
}
