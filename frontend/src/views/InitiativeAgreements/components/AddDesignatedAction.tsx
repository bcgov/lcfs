import { useState } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import Box from '@mui/material/Box'
import Tooltip from '@mui/material/Tooltip'
import AddIcon from '@mui/icons-material/Add'

import BCButton from '@/components/BCButton'
import BCModal from '@/components/BCModal'
import BCTypography from '@/components/BCTypography'
import ModalField from './ModalField'
import { useCreateDesignatedAction } from '@/hooks/useInitiativeAgreements'

interface AddDesignatedActionProps {
  initiativeAgreementId: number | string
  canAdd: boolean
  canEditPackage?: boolean
}

interface ErrorWithDisplayMessage {
  response?: { data?: { detail?: ReactNode } }
  message?: ReactNode
}

const getErrorDetail = (error: unknown): ReactNode | undefined => {
  const typedError = error as ErrorWithDisplayMessage
  return typedError?.response?.data?.detail || typedError?.message
}

// Adding a designated action while the agreement's package is open to
// edits (canAdd, from packageEditable, #5554): a Draft or a change order
// draft (#5555). Offered to whoever the API says may edit the package
// (canEditPackage, #5552), which includes the Director in a Draft or a
// change order draft. The API enforces both — this only disables a control
// that would be refused.
export const AddDesignatedAction = ({
  initiativeAgreementId,
  canAdd,
  canEditPackage = false
}: AddDesignatedActionProps) => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const [open, setOpen] = useState(false)
  const [name, setName] = useState('')
  const [credits, setCredits] = useState('')
  const [completionDate, setCompletionDate] = useState('')
  const [error, setError] = useState<ReactNode>('')

  const { mutate: createAction, isPending } = useCreateDesignatedAction(
    initiativeAgreementId
  )

  const close = () => {
    setOpen(false)
    setName('')
    setCredits('')
    setCompletionDate('')
    setError('')
  }

  const submit = () => {
    setError('')
    // The button is disabled without a name, but the guard belongs with
    // the action rather than only in the control's appearance.
    if (!name.trim()) return
    const creditAllocation = credits === '' ? null : Number(credits)
    if (creditAllocation !== null && !Number.isInteger(creditAllocation)) {
      setError(t('initiativeAgreement:actions.invalidCredits'))
      return
    }
    createAction(
      {
        name: name.trim(),
        creditAllocation,
        specifiedDate: completionDate === '' ? null : completionDate
      },
      {
        onSuccess: close,
        onError: (err) =>
          setError(
            getErrorDetail(err) ||
              (err instanceof Error ? err.message : undefined) ||
              t('initiativeAgreement:actions.createFailed')
          )
      }
    )
  }

  if (!canEditPackage) return null

  return (
    <>
      {/* Shown even when it cannot be used: a control that simply
          vanishes leaves someone hunting for a button that was never
          there. Disabled, it says why. */}
      <Tooltip
        title={
          canAdd
            ? t('initiativeAgreement:actions.addTooltip')
            : t('initiativeAgreement:actions.closedToNewActions')
        }
      >
        <span data-test="add-designated-action-tip">
          <BCButton
            type="button"
            variant="outlined"
            color="primary"
            size="small"
            startIcon={<AddIcon />}
            disabled={!canAdd}
            data-test="add-designated-action"
            onClick={() => setOpen(true)}
          >
            {t('initiativeAgreement:actions.add')}
          </BCButton>
        </span>
      </Tooltip>

      <BCModal
        open={open}
        onClose={close}
        data={{
          title: t('initiativeAgreement:actions.addTitle'),
          primaryButtonText: t('initiativeAgreement:actions.create'),
          primaryButtonAction: submit,
          primaryButtonDisabled: !name.trim() || isPending,
          secondaryButtonText: t('common:cancelBtn'),
          content: (
            <Box
              sx={{
                minWidth: { xs: 'auto', sm: 420 },
                display: 'flex',
                flexDirection: 'column',
                gap: 2,
                pt: 1
              }}
            >
              {error && (
                <BCTypography
                  variant="body4"
                  color="error"
                  data-test="add-action-error"
                >
                  {error}
                </BCTypography>
              )}
              <ModalField
                id="new-action-name"
                label={t('initiativeAgreement:actions.nameLabel')}
                value={name}
                autoFocus
                inputProps={{ 'data-test': 'new-action-name' }}
                onChange={(event) => setName(event.target.value)}
              />
              <ModalField
                id="new-action-credits"
                label={t('initiativeAgreement:actions.creditsLabel')}
                optional
                type="number"
                value={credits}
                inputProps={{ min: 0, 'data-test': 'new-action-credits' }}
                onChange={(event) => setCredits(event.target.value)}
              />
              <ModalField
                id="new-action-date"
                label={t('initiativeAgreement:actions.dateLabel')}
                optional
                type="date"
                value={completionDate}
                inputProps={{ 'data-test': 'new-action-date' }}
                onChange={(event) => setCompletionDate(event.target.value)}
              />
            </Box>
          )
        }}
      />
    </>
  )
}

export default AddDesignatedAction
