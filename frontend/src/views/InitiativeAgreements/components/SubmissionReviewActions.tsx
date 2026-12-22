import { useId, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Tooltip from '@mui/material/Tooltip'

import BCBox from '@/components/BCBox'
import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import { useSubmissionReview } from '@/hooks/useInitiativeAgreements'
import { visuallyHidden } from '../submissionStatus'

// Review steps on the latest DA/EOC submission (#5755). Which buttons show
// is the API's call: submissionActions comes from SUBMISSION_TRANSITIONS,
// the table the endpoint enforces, so the page never offers a step the
// server would refuse.
export const SUBMISSION_RECOMMEND = 'recommend'
export const SUBMISSION_NOT_RECOMMEND = 'not_recommend'
export const SUBMISSION_RECOMMEND_TO_DIRECTOR = 'recommend_to_director'
export const SUBMISSION_RETURN_TO_ANALYST = 'return_to_analyst'
export const SUBMISSION_RETURN_TO_MANAGER = 'return_to_manager'
export const SUBMISSION_APPROVE = 'approve'
export const SUBMISSION_REJECT = 'reject'

// Steps that must say why; the API requires the comment too.
const REQUIRES_COMMENT = new Set([
  SUBMISSION_NOT_RECOMMEND,
  SUBMISSION_RETURN_TO_ANALYST,
  SUBMISSION_RETURN_TO_MANAGER,
  SUBMISSION_REJECT
])

// Approval issues credits, so it is confirmed first, as recording a credit
// transfer is (#5017).
const REQUIRES_DIALOG = new Set([...REQUIRES_COMMENT, SUBMISSION_APPROVE])

const BUTTONS: Array<{
  action: string
  variant: 'contained' | 'outlined'
  colour: 'primary' | 'error'
}> = [
  { action: SUBMISSION_RECOMMEND, variant: 'contained', colour: 'primary' },
  { action: SUBMISSION_NOT_RECOMMEND, variant: 'outlined', colour: 'primary' },
  {
    action: SUBMISSION_RECOMMEND_TO_DIRECTOR,
    variant: 'contained',
    colour: 'primary'
  },
  { action: SUBMISSION_APPROVE, variant: 'contained', colour: 'primary' },
  {
    action: SUBMISSION_RETURN_TO_ANALYST,
    variant: 'outlined',
    colour: 'primary'
  },
  {
    action: SUBMISSION_RETURN_TO_MANAGER,
    variant: 'outlined',
    colour: 'primary'
  },
  { action: SUBMISSION_REJECT, variant: 'outlined', colour: 'error' }
]

interface ErrorWithDetail {
  response?: { data?: { detail?: ReactNode } }
  message?: ReactNode
}

const errorDetail = (error: unknown): ReactNode | undefined => {
  const typed = error as ErrorWithDetail
  return typed?.response?.data?.detail || typed?.message
}

interface SubmissionReviewActionsProps {
  designatedActionId: number | string
  submissionActions?: string[]
  recommendedCredits?: number | null
  // False when the analyst did not recommend the submission.
  recommended?: boolean | null
  // Who receives the credits, named before the Director approves.
  organizationName?: string | null
  allEvidenceSatisfactory?: boolean
  hasOpenInformationRequest?: boolean
  onChanged?: () => void
}

export const SubmissionReviewActions = ({
  designatedActionId,
  submissionActions = [],
  recommendedCredits,
  recommended,
  organizationName,
  allEvidenceSatisfactory = false,
  hasOpenInformationRequest = false,
  onChanged
}: SubmissionReviewActionsProps) => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const [pendingAction, setPendingAction] = useState<string | null>(null)
  const [comment, setComment] = useState('')
  const [commentError, setCommentError] = useState(false)
  const [error, setError] = useState<ReactNode>('')
  const [announcement, setAnnouncement] = useState('')
  const commentRef = useRef<HTMLTextAreaElement | null>(null)
  const id = useId()
  const titleId = `${id}-title`
  const errorId = `${id}-error`
  const approveTextId = `${id}-approve`
  const { mutate: review, isPending } = useSubmissionReview(designatedActionId)

  const visible = BUTTONS.filter((button) =>
    submissionActions.includes(button.action)
  )
  if (visible.length === 0 && !error) return null

  const blockedReason = (action: string): string | null => {
    if (
      [SUBMISSION_RECOMMEND, SUBMISSION_NOT_RECOMMEND].includes(action) &&
      hasOpenInformationRequest
    ) {
      return t('initiativeAgreement:submissionReview.blockedByOpenRequest')
    }
    if (action === SUBMISSION_APPROVE && recommended === false) {
      return t('initiativeAgreement:submissionReview.blockedByNotRecommended')
    }
    if (action === SUBMISSION_RECOMMEND) {
      if (!allEvidenceSatisfactory) {
        return t('initiativeAgreement:submissionReview.blockedByEvidence')
      }
      if (recommendedCredits == null) {
        return t('initiativeAgreement:submissionReview.blockedByCredits')
      }
    }
    return null
  }

  const close = () => {
    if (isPending) return
    setPendingAction(null)
    setComment('')
    setCommentError(false)
    setError('')
  }

  const run = (action: string, payload: Record<string, unknown> = {}) => {
    setError('')
    review(
      { action, ...payload },
      {
        onSuccess: (profile) => {
          setPendingAction(null)
          setComment('')
          setCommentError(false)
          setAnnouncement(
            t('initiativeAgreement:submissionReview.done', {
              status: profile?.submissionStatus ?? ''
            })
          )
          onChanged?.()
        },
        onError: (err) =>
          setError(
            errorDetail(err) ||
              t('initiativeAgreement:submissionReview.actionFailed')
          )
      }
    )
  }

  const start = (action: string) => {
    setError('')
    if (REQUIRES_DIALOG.has(action)) {
      setPendingAction(action)
      return
    }
    run(
      action,
      action === SUBMISSION_RECOMMEND
        ? { recommendedCredits: recommendedCredits ?? null }
        : {}
    )
  }

  const confirm = () => {
    if (!pendingAction) return
    if (!REQUIRES_COMMENT.has(pendingAction)) {
      run(pendingAction)
      return
    }
    if (!comment.trim()) {
      setCommentError(true)
      commentRef.current?.focus()
      return
    }
    run(pendingAction, { comment: comment.trim() })
  }

  return (
    <BCBox
      mt={3}
      component="section"
      aria-label={t('initiativeAgreement:submissionReview.groupLabel')}
      data-test="submission-review-actions"
    >
      {/* Announces the outcome of a step to screen readers. */}
      <BCBox
        role="status"
        aria-live="polite"
        sx={visuallyHidden}
        data-test="submission-review-announcement"
      >
        {announcement}
      </BCBox>
      {error && !pendingAction && (
        <BCTypography
          variant="body4"
          color="error"
          component="p"
          role="alert"
          data-test="submission-review-error"
          sx={{ mb: 1 }}
        >
          {error}
        </BCTypography>
      )}
      <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap>
        {visible.map((button) => {
          const blocked = blockedReason(button.action)
          return (
            // The span keeps the tooltip working on a disabled button.
            <Tooltip
              key={button.action}
              title={
                blocked ??
                t(`initiativeAgreement:submissionReview.tip.${button.action}`)
              }
            >
              <span>
                <BCButton
                  type="button"
                  variant={button.variant}
                  color={button.colour}
                  size="small"
                  disabled={isPending || Boolean(blocked)}
                  aria-description={blocked ?? undefined}
                  data-test={`submission-review-${button.action}`}
                  onClick={() => start(button.action)}
                >
                  {t(
                    `initiativeAgreement:submissionReview.actions.${button.action}`
                  )}
                </BCButton>
              </span>
            </Tooltip>
          )
        })}
      </Stack>

      <Dialog
        open={Boolean(pendingAction)}
        onClose={close}
        aria-labelledby={titleId}
        aria-describedby={
          pendingAction === SUBMISSION_APPROVE ? approveTextId : undefined
        }
        data-test="submission-review-dialog"
      >
        <DialogTitle id={titleId}>
          {pendingAction
            ? t(`initiativeAgreement:submissionReview.confirm.${pendingAction}`)
            : ''}
        </DialogTitle>
        <DialogContent sx={{ minWidth: { xs: 'auto', sm: 420 } }}>
          {pendingAction === SUBMISSION_APPROVE ? (
            <BCTypography
              id={approveTextId}
              variant="body4"
              component="p"
              data-test="submission-review-approve-text"
              sx={{ mt: 2 }}
            >
              {t('initiativeAgreement:submissionReview.approveText', {
                credits: (recommendedCredits ?? 0).toLocaleString(),
                organization:
                  organizationName ||
                  t(
                    'initiativeAgreement:submissionReview.approveUnnamedOrganization'
                  )
              })}
            </BCTypography>
          ) : (
            <TextField
              multiline
              minRows={4}
              fullWidth
              autoFocus
              required
              margin="dense"
              label={t('initiativeAgreement:submissionReview.commentLabel')}
              value={comment}
              error={commentError}
              helperText={
                commentError
                  ? t('initiativeAgreement:submissionReview.commentRequired')
                  : t('initiativeAgreement:submissionReview.commentHelp')
              }
              inputRef={commentRef}
              inputProps={{ 'data-test': 'submission-review-comment' }}
              FormHelperTextProps={{
                role: commentError ? 'alert' : undefined
              }}
              onChange={(event) => {
                setComment(event.target.value)
                if (event.target.value.trim()) setCommentError(false)
              }}
            />
          )}
          {error && (
            <BCTypography
              id={errorId}
              variant="body4"
              color="error"
              component="p"
              role="alert"
              data-test="submission-review-dialog-error"
              sx={{ mt: 1 }}
            >
              {error}
            </BCTypography>
          )}
        </DialogContent>
        <DialogActions>
          <BCButton
            type="button"
            variant="outlined"
            color="primary"
            disabled={isPending}
            onClick={close}
            data-test="submission-review-cancel"
          >
            {t('common:cancelBtn')}
          </BCButton>
          <BCButton
            type="button"
            variant="contained"
            color={pendingAction === SUBMISSION_REJECT ? 'error' : 'primary'}
            disabled={isPending}
            aria-describedby={error ? errorId : undefined}
            onClick={confirm}
            data-test="submission-review-confirm"
          >
            {pendingAction
              ? t(
                  `initiativeAgreement:submissionReview.actions.${pendingAction}`
                )
              : ''}
          </BCButton>
        </DialogActions>
      </Dialog>
    </BCBox>
  )
}

export default SubmissionReviewActions
