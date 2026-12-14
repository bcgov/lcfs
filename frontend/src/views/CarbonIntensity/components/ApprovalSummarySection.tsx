import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import Box from '@mui/material/Box'
import CircularProgress from '@mui/material/CircularProgress'
import Stack from '@mui/material/Stack'
import type { SxProps, Theme } from '@mui/material/styles'
import FileDownloadOutlined from '@mui/icons-material/FileDownloadOutlined'

import BCAlert from '@/components/BCAlert'
import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import BCWidgetCard from '@/components/BCWidgetCard/BCWidgetCard'
import {
  useCIApprovalSummary,
  useDownloadCIApprovalSummaryPdf
} from '@/hooks/useCIApplication'
import { timezoneFormatter } from '@/utils/formatters'
import { sanitizeDocumentHtml } from '@/utils/sanitizeDocumentHtml'

// Screen styles for the document classes the PDF uses
// (backend/lcfs/services/document_generation/assets/css/print.css), so the
// portal reads like the PDF without the page furniture.
const documentSx: SxProps<Theme> = {
  // Set explicitly: the card and dialog bodies inherit larger type.
  color: '#2d2d2d',
  fontSize: '0.9375rem',
  lineHeight: 1.5,
  '& .document-section + .document-section': { mt: 3 },
  '& h2': {
    m: 0,
    mb: 1.5,
    pb: 0.75,
    borderBottom: '1px solid #d8d8d8',
    color: 'primary.main',
    fontSize: '1.0625rem',
    fontWeight: 700
  },
  '& p': { m: 0, mb: 1 },
  '& dl.facts': {
    display: 'grid',
    gridTemplateColumns: { xs: '1fr', sm: '14rem 1fr' },
    columnGap: 2,
    rowGap: 0.75,
    m: 0
  },
  '& dl.facts dt': { fontWeight: 700, color: '#474543' },
  '& dl.facts dd': { m: 0, mb: { xs: 1, sm: 0 } },
  '& table.data-table': {
    width: '100%',
    borderCollapse: 'collapse',
    fontSize: '0.875rem'
  },
  '& table.data-table th': {
    p: 1,
    textAlign: 'left',
    fontWeight: 700,
    backgroundColor: '#f3f2f1',
    borderBottom: '2px solid',
    borderBottomColor: 'primary.main'
  },
  '& table.data-table td': {
    p: 1,
    verticalAlign: 'top',
    borderBottom: '1px solid #e3e3e3'
  },
  '& table.data-table .numeric': {
    textAlign: 'right',
    fontVariantNumeric: 'tabular-nums'
  },
  '& .callout': {
    p: 2,
    borderLeft: '3px solid',
    borderLeftColor: 'primary.main',
    backgroundColor: '#f7f9fc'
  },
  '& .callout p:last-child': { mb: 0 },
  '& .signature': { mt: 3 },
  '& .signature-name': { fontWeight: 700 }
}

export const ApprovalSummaryContent = ({
  html,
  dataTest = 'ci-approval-summary-content'
}: {
  html: string | null | undefined
  dataTest?: string
}) => {
  const clean = useMemo(() => sanitizeDocumentHtml(html), [html])
  return (
    <Box
      sx={{ ...documentSx, overflowX: 'auto' }}
      data-test={dataTest}
      // Sanitized above.
      dangerouslySetInnerHTML={{ __html: clean }}
    />
  )
}

type ApprovalSummarySectionProps = {
  ciApplicationId: number | string
}

/**
 * The approval summary of a completed CI application (#4810): the approved
 * text as issued at the Director's approval, with a PDF of the same text.
 */
export const ApprovalSummarySection = ({
  ciApplicationId
}: ApprovalSummarySectionProps) => {
  const { t } = useTranslation(['carbonIntensity'])
  const {
    data: summary,
    isLoading,
    isError
  } = useCIApprovalSummary(ciApplicationId)
  const download = useDownloadCIApprovalSummaryPdf(ciApplicationId)
  const [downloadFailed, setDownloadFailed] = useState(false)

  const handleDownload = () => {
    setDownloadFailed(false)
    download.mutate(undefined, { onError: () => setDownloadFailed(true) })
  }

  let content
  if (isLoading) {
    content = (
      <Box sx={{ display: 'flex', justifyContent: 'center', py: 3 }}>
        <CircularProgress size={28} />
      </Box>
    )
  } else if (isError) {
    content = (
      <BCAlert severity="error" noFade>
        {t('carbonIntensity:approvalSummary.loadError')}
      </BCAlert>
    )
  } else if (!summary) {
    content = (
      <BCTypography variant="body2" color="text.secondary">
        {t('carbonIntensity:approvalSummary.notIssued')}
      </BCTypography>
    )
  } else {
    content = (
      <Stack spacing={2}>
        <Stack
          direction={{ xs: 'column', sm: 'row' }}
          spacing={1}
          justifyContent="space-between"
          alignItems={{ xs: 'flex-start', sm: 'center' }}
        >
          <BCTypography
            variant="body2"
            color="text.secondary"
            data-test="ci-approval-summary-meta"
          >
            {t('carbonIntensity:approvalSummary.issuedMeta', {
              reference: summary.reference,
              date: timezoneFormatter({ value: summary.generatedAt })
            })}
          </BCTypography>
          <BCButton
            variant="outlined"
            color="primary"
            size="small"
            startIcon={<FileDownloadOutlined />}
            onClick={handleDownload}
            disabled={download.isPending}
            data-test="ci-approval-summary-download"
          >
            {download.isPending
              ? t('carbonIntensity:approvalSummary.downloading')
              : t('carbonIntensity:approvalSummary.downloadPdf')}
          </BCButton>
        </Stack>
        {downloadFailed && (
          <BCAlert severity="error" noFade>
            {t('carbonIntensity:approvalSummary.downloadError')}
          </BCAlert>
        )}
        <ApprovalSummaryContent html={summary.contentHtml} />
      </Stack>
    )
  }

  return (
    <BCWidgetCard
      component="div"
      style={{ height: 'fit-content' }}
      title={t('carbonIntensity:approvalSummary.header')}
      sx={{ '& .MuiCardContent-root': { padding: '16px' } }}
      data-test="ci-approval-summary"
      content={content}
    />
  )
}

ApprovalSummarySection.displayName = 'ApprovalSummarySection'
