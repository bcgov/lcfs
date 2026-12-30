import { useState } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import Tooltip from '@mui/material/Tooltip'

import BCBox from '@/components/BCBox'
import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import { useRequestDesignatedActionInformation } from '@/hooks/useInitiativeAgreements'

interface RequestInformationActionProps {
  designatedActionId: number | string
  /** Every EOC marked for a request says what is missing. */
  complete: boolean
  /** Finishes pending saves; the request is not sent if it fails. */
  beforeRequest?: () => Promise<void>
  onChanged?: () => void
}

interface ErrorWithDisplayMessage {
  response?: { data?: { detail?: ReactNode } }
  message?: ReactNode
}

const getErrorDetail = (error: unknown): ReactNode | undefined => {
  const typedError = error as ErrorWithDisplayMessage
  return typedError?.response?.data?.detail || typedError?.message
}

// Asks the proponent to revise the whole action's evidence (#5516). The
// request is made up of the EOCs' own Missing information, and changes no
// status. It stays beside the per-EOC request (#5545) until the business
// area decides whether that replaces it (#5760).
export const RequestInformationAction = ({
  designatedActionId,
  complete,
  beforeRequest,
  onChanged
}: RequestInformationActionProps) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const [error, setError] = useState<ReactNode>('')
  const [waitingForSave, setWaitingForSave] = useState(false)
  const { mutate: requestInformation, isPending } =
    useRequestDesignatedActionInformation(designatedActionId)

  const fail = (err: unknown) =>
    setError(
      getErrorDetail(err) || t('initiativeAgreement:workflow.actionFailed')
    )

  const start = async () => {
    setError('')
    setWaitingForSave(true)
    try {
      await beforeRequest?.()
      requestInformation(undefined, { onSuccess: onChanged, onError: fail })
    } catch (err) {
      fail(err)
    } finally {
      setWaitingForSave(false)
    }
  }

  return (
    <BCBox mt={2} data-test="request-information-action">
      {error && (
        <BCTypography
          variant="body4"
          color="error"
          component="p"
          data-test="workflow-error"
          sx={{ mb: 1 }}
        >
          {error}
        </BCTypography>
      )}
      <Tooltip
        title={t(
          complete
            ? 'initiativeAgreement:workflow.requestInformationTip'
            : 'initiativeAgreement:workflow.blockedNoMissingInformation'
        )}
      >
        {/* A disabled button fires no pointer events; the span does. */}
        <span data-test="workflow-tip-request_information">
          <BCButton
            type="button"
            variant="outlined"
            color="error"
            size="small"
            disabled={isPending || waitingForSave || !complete}
            data-test="workflow-request_information"
            onClick={start}
          >
            {t('initiativeAgreement:workflow.requestInformation')}
          </BCButton>
        </span>
      </Tooltip>
    </BCBox>
  )
}

export default RequestInformationAction
