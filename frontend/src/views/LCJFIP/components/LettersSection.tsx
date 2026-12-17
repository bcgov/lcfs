import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import Divider from '@mui/material/Divider'
import IconButton from '@mui/material/IconButton'
import MenuItem from '@mui/material/MenuItem'
import Stack from '@mui/material/Stack'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import DeleteOutline from '@mui/icons-material/DeleteOutline'
import BCAlert from '@/components/BCAlert'
import BCBox from '@/components/BCBox'
import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import {
  useDownloadLCJFIPLetter,
  useIssueLCJFIPLetter,
  useLCJFIPLetters,
  usePreviewLCJFIPLetter,
  type LCJFIPApplication,
  type LCJFIPLetterPreview,
  type LCJFIPLetterRequest,
  type LCJFIPLetterType
} from '@/hooks/useLCJFIP'
import { lettersFor, parseApplicationNumber } from '../letters'
import { visuallyHidden } from './visuallyHidden'

// IDIR letter generation for an approved LCJFIP application (#5284, #5285,
// #5286). The analyst previews a letter, with every unresolved field marked,
// then issues it. Issued letters are listed with a PDF download.

type Row = { applicationId: number; amount: string }

type ServerError = {
  response?: {
    data?: { errors?: { message?: string }[]; detail?: unknown }
  }
}

const todayInPacific = () =>
  new Date().toLocaleDateString('en-CA', { timeZone: 'America/Vancouver' })

const toAmount = (value: string): number | null => {
  const trimmed = value.trim()
  if (!trimmed) return null
  const amount = Number(trimmed)
  return Number.isFinite(amount) ? amount : null
}

const serverMessages = (error: unknown): string[] => {
  const data = (error as ServerError)?.response?.data
  const messages = (data?.errors ?? [])
    .map((entry) => entry.message)
    .filter((message): message is string => !!message)
  if (messages.length) return messages
  return typeof data?.detail === 'string' ? [data.detail] : []
}

export const LettersSection = ({
  application,
  canIssue
}: {
  application: LCJFIPApplication
  canIssue: boolean
}) => {
  const { t } = useTranslation(['lcjfip', 'common'])
  const applicationId = application.lcjfipApplicationId
  const isCredit = application.incentiveType === 'Credit'
  const letterTypes = lettersFor(application.incentiveType)

  const [letterType, setLetterType] = useState<LCJFIPLetterType>('Award')
  const [reference, setReference] = useState('')
  const [letterDate, setLetterDate] = useState(todayInPacific)
  const [awardAmount, setAwardAmount] = useState(
    application.estimatedIncentiveAmount?.toString() ?? ''
  )
  const [rows, setRows] = useState<Row[]>([{ applicationId, amount: '' }])
  const [toAdd, setToAdd] = useState('')
  const [preview, setPreview] = useState<{
    key: string
    result: LCJFIPLetterPreview
  } | null>(null)
  const [errors, setErrors] = useState<string[]>([])
  const [notice, setNotice] = useState<string | null>(null)

  const lettersQuery = useLCJFIPLetters(applicationId)
  const previewMutation = usePreviewLCJFIPLetter()
  const issueMutation = useIssueLCJFIPLetter()
  const downloadMutation = useDownloadLCJFIPLetter()

  const isDisbursement = letterType !== 'Award'
  const usesReference = letterType !== 'CashDisbursement'

  const request: LCJFIPLetterRequest = useMemo(
    () => ({
      letterType,
      reference: usesReference ? reference.trim() || null : null,
      letterDate: letterDate || null,
      lines: isDisbursement
        ? rows.map((row) => ({
            lcjfipApplicationId: row.applicationId,
            amount: toAmount(row.amount)
          }))
        : [
            {
              lcjfipApplicationId: applicationId,
              amount: toAmount(awardAmount)
            }
          ]
    }),
    [
      letterType,
      usesReference,
      reference,
      letterDate,
      isDisbursement,
      rows,
      applicationId,
      awardAmount
    ]
  )
  const requestKey = JSON.stringify(request)
  const previewIsCurrent = preview?.key === requestKey

  const handlePreview = async () => {
    setErrors([])
    setNotice(null)
    try {
      const result = await previewMutation.mutateAsync({
        applicationId,
        request
      })
      setPreview({ key: requestKey, result })
    } catch (error) {
      setPreview(null)
      const messages = serverMessages(error)
      setErrors(
        messages.length ? messages : [t('lcjfip:letters.previewFailed')]
      )
    }
  }

  const handleIssue = async () => {
    setErrors([])
    try {
      await issueMutation.mutateAsync({ applicationId, request })
      setPreview(null)
      setNotice(t('lcjfip:letters.issued'))
    } catch (error) {
      const messages = serverMessages(error)
      setErrors(messages.length ? messages : [t('lcjfip:letters.issueFailed')])
    }
  }

  const handleDownload = async (letterId: number) => {
    setErrors([])
    try {
      await downloadMutation.mutateAsync(letterId)
    } catch {
      setErrors([t('lcjfip:letters.downloadFailed')])
    }
  }

  const addRow = () => {
    const id = parseApplicationNumber(toAdd)
    if (id === null || rows.some((row) => row.applicationId === id)) return
    setRows([...rows, { applicationId: id, amount: '' }])
    setToAdd('')
  }

  const amountLabel = isDisbursement
    ? isCredit
      ? t('lcjfip:letters.authorizedCredit')
      : t('lcjfip:letters.authorizedCash')
    : isCredit
      ? t('lcjfip:letters.awardAmountCredit')
      : t('lcjfip:letters.awardAmountCash')

  const busy = previewMutation.isPending || issueMutation.isPending
  const letters = lettersQuery.data ?? []

  return (
    <BCBox data-test="lcjfip-letters">
      <BCTypography variant="h6" component="h3" color="primary" mb={1}>
        {t('lcjfip:letters.heading')}
      </BCTypography>
      <BCTypography variant="body2" mb={2}>
        {t('lcjfip:letters.intro')}
      </BCTypography>

      <Stack spacing={2} sx={{ maxWidth: 640 }}>
        <TextField
          select
          label={t('lcjfip:letters.letterType')}
          value={letterType}
          onChange={(event) =>
            setLetterType(event.target.value as LCJFIPLetterType)
          }
          size="small"
          inputProps={{ 'data-test': 'lcjfip-letter-type' }}
        >
          {letterTypes.map((type) => (
            <MenuItem key={type} value={type}>
              {t(`lcjfip:letters.types.${type}`)}
            </MenuItem>
          ))}
        </TextField>

        {usesReference && (
          <TextField
            label={t('lcjfip:letters.reference')}
            value={reference}
            onChange={(event) => setReference(event.target.value)}
            size="small"
            inputProps={{ maxLength: 100, 'data-test': 'lcjfip-letter-ref' }}
          />
        )}

        <TextField
          label={t('lcjfip:letters.letterDate')}
          type="date"
          value={letterDate}
          onChange={(event) => setLetterDate(event.target.value)}
          size="small"
          InputLabelProps={{ shrink: true }}
          inputProps={{ 'data-test': 'lcjfip-letter-date' }}
        />

        {!isDisbursement && (
          <TextField
            label={amountLabel}
            type="number"
            value={awardAmount}
            onChange={(event) => setAwardAmount(event.target.value)}
            size="small"
            helperText={
              application.estimatedIncentiveAmount !== null
                ? t('lcjfip:letters.estimateHint', {
                    amount:
                      application.estimatedIncentiveAmount.toLocaleString(
                        'en-CA'
                      )
                  })
                : undefined
            }
            inputProps={{
              min: 0,
              step: isCredit ? 1 : 0.01,
              'data-test': 'lcjfip-letter-award-amount'
            }}
          />
        )}
      </Stack>

      {isDisbursement && (
        <BCBox mt={3}>
          <BCTypography variant="subtitle1" component="h4">
            {t('lcjfip:letters.disbursementsHeading')}
          </BCTypography>
          <BCTypography variant="body2" mb={1}>
            {t('lcjfip:letters.disbursementsHelp')}
          </BCTypography>
          <Table size="small" sx={{ maxWidth: 640 }}>
            <TableHead>
              <TableRow>
                <TableCell>{t('lcjfip:letters.applicationNumber')}</TableCell>
                <TableCell>{amountLabel}</TableCell>
                <TableCell>
                  <BCBox component="span" sx={visuallyHidden}>
                    {t('lcjfip:letters.columns.actions')}
                  </BCBox>
                </TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {rows.map((row, index) => {
                const number = `JF-${row.applicationId}`
                const self = row.applicationId === applicationId
                return (
                  <TableRow key={row.applicationId}>
                    <TableCell>
                      {self
                        ? t('lcjfip:letters.thisApplication', { number })
                        : number}
                    </TableCell>
                    <TableCell>
                      <TextField
                        type="number"
                        size="small"
                        value={row.amount}
                        onChange={(event) =>
                          setRows(
                            rows.map((other, i) =>
                              i === index
                                ? { ...other, amount: event.target.value }
                                : other
                            )
                          )
                        }
                        inputProps={{
                          min: 0,
                          step: isCredit ? 1 : 0.01,
                          'aria-label': `${amountLabel}, ${number}`,
                          'data-test': `lcjfip-letter-amount-${row.applicationId}`
                        }}
                      />
                    </TableCell>
                    <TableCell>
                      {!self && (
                        <IconButton
                          aria-label={t('lcjfip:letters.remove', { number })}
                          onClick={() =>
                            setRows(rows.filter((_, i) => i !== index))
                          }
                        >
                          <DeleteOutline />
                        </IconButton>
                      )}
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
          <Stack direction="row" spacing={1} mt={1} alignItems="center">
            <TextField
              size="small"
              label={t('lcjfip:letters.addApplicationLabel')}
              value={toAdd}
              onChange={(event) => setToAdd(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter') {
                  event.preventDefault()
                  addRow()
                }
              }}
              inputProps={{ 'data-test': 'lcjfip-letter-add-input' }}
            />
            <BCButton
              variant="outlined"
              color="primary"
              size="small"
              onClick={addRow}
              disabled={parseApplicationNumber(toAdd) === null}
              data-test="lcjfip-letter-add"
            >
              {t('lcjfip:letters.addApplication')}
            </BCButton>
          </Stack>
        </BCBox>
      )}

      <Stack direction="row" spacing={2} mt={3}>
        <BCButton
          variant="outlined"
          color="primary"
          onClick={handlePreview}
          disabled={busy}
          data-test="lcjfip-letter-preview"
        >
          {t('lcjfip:letters.preview')}
        </BCButton>
        {canIssue && (
          <BCButton
            variant="contained"
            color="primary"
            onClick={handleIssue}
            disabled={busy || !previewIsCurrent || !preview?.result.canIssue}
            data-test="lcjfip-letter-issue"
          >
            {t('lcjfip:letters.issue')}
          </BCButton>
        )}
      </Stack>
      {!canIssue && (
        <BCTypography variant="body2" color="text.secondary" mt={1}>
          {t('lcjfip:letters.analystOnly')}
        </BCTypography>
      )}

      <BCBox aria-live="polite" mt={2}>
        {errors.length > 0 && (
          <BCAlert severity="error" data-test="lcjfip-letter-errors">
            {errors.map((message) => (
              <div key={message}>{message}</div>
            ))}
          </BCAlert>
        )}
        {notice && (
          <BCAlert severity="success" data-test="lcjfip-letter-notice">
            {notice}
          </BCAlert>
        )}
      </BCBox>

      {preview && (
        <BCBox mt={2} data-test="lcjfip-letter-preview-panel">
          {!previewIsCurrent && (
            <BCAlert severity="warning" sx={{ mb: 1 }}>
              {t('lcjfip:letters.previewStale')}
            </BCAlert>
          )}
          {preview.result.missingFields.length > 0 ? (
            <BCAlert
              severity="warning"
              sx={{ mb: 1 }}
              data-test="lcjfip-letter-missing"
            >
              {t('lcjfip:letters.missing')}
              <ul>
                {preview.result.missingFields.map((field) => (
                  <li key={field}>{field}</li>
                ))}
              </ul>
            </BCAlert>
          ) : (
            <BCAlert severity="info" sx={{ mb: 1 }}>
              {t('lcjfip:letters.ready')}
            </BCAlert>
          )}
          {/* No scripts or same-origin access: the preview is display only. */}
          <iframe
            title={t('lcjfip:letters.previewTitle')}
            srcDoc={preview.result.html}
            sandbox=""
            style={{
              width: '100%',
              maxWidth: 860,
              height: 900,
              border: '1px solid #ccc',
              background: '#fff'
            }}
          />
        </BCBox>
      )}

      <Divider sx={{ my: 3 }} />

      <BCTypography variant="subtitle1" component="h4" mb={1}>
        {t('lcjfip:letters.issuedHeading')}
      </BCTypography>
      {letters.length === 0 ? (
        <BCTypography variant="body2" color="text.secondary">
          {t('lcjfip:letters.noLetters')}
        </BCTypography>
      ) : (
        <Table size="small" data-test="lcjfip-issued-letters">
          <TableHead>
            <TableRow>
              <TableCell>{t('lcjfip:letters.columns.letter')}</TableCell>
              <TableCell>{t('lcjfip:letters.columns.reference')}</TableCell>
              <TableCell>{t('lcjfip:letters.columns.date')}</TableCell>
              <TableCell>{t('lcjfip:letters.columns.applications')}</TableCell>
              <TableCell>{t('lcjfip:letters.columns.issuedBy')}</TableCell>
              <TableCell>
                <BCBox component="span" sx={visuallyHidden}>
                  {t('lcjfip:letters.columns.actions')}
                </BCBox>
              </TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {letters.map((letter) => (
              <TableRow key={letter.lcjfipLetterId}>
                <TableCell>{letter.title}</TableCell>
                <TableCell>{letter.reference ?? ''}</TableCell>
                <TableCell>{letter.letterDate}</TableCell>
                <TableCell>{letter.applicationNumbers.join(', ')}</TableCell>
                <TableCell>{letter.issuedBy ?? ''}</TableCell>
                <TableCell>
                  <BCButton
                    variant="text"
                    color="primary"
                    size="small"
                    onClick={() => handleDownload(letter.lcjfipLetterId)}
                    disabled={downloadMutation.isPending}
                    aria-label={t('lcjfip:letters.downloadLabel', {
                      title: letter.title,
                      date: letter.letterDate
                    })}
                  >
                    {t('lcjfip:letters.download')}
                  </BCButton>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </BCBox>
  )
}
