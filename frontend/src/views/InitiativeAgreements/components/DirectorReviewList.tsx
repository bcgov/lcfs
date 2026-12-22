import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Link as RouterLink } from 'react-router-dom'
import Link from '@mui/material/Link'
import Paper from '@mui/material/Paper'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'

import BCAlert from '@/components/BCAlert'
import BCTypography from '@/components/BCTypography'
import { useDesignatedActions } from '@/hooks/useInitiativeAgreements'
import { ROUTES, buildPath } from '@/routes/routes'
import { AWAITING_DIRECTOR_FILTERS } from '../directorReview'

// The list endpoint's largest page: an agreement has far fewer actions.
const MAX_ROWS = 200

const credits = (value?: number | null) =>
  value == null ? '—' : value.toLocaleString()

interface DirectorReviewListProps {
  initiativeAgreementId: number | string
}

// The agreement's designated actions waiting for the Director (#5017): what
// was recommended, and a link to the page that holds the evidence, history
// and decision. Nothing shows while nothing is waiting.
export const DirectorReviewList = ({
  initiativeAgreementId
}: DirectorReviewListProps) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const titleId = useId()
  const { data, isError } = useDesignatedActions(initiativeAgreementId, {
    page: 1,
    size: MAX_ROWS,
    sortOrders: [],
    filters: AWAITING_DIRECTOR_FILTERS
  })
  const actions = data?.designatedActions ?? []

  if (isError) {
    return (
      <BCAlert severity="error" data-test="director-review-error">
        {t('initiativeAgreement:directorReview.loadFailed')}
      </BCAlert>
    )
  }
  if (actions.length === 0) return null

  return (
    <Paper
      component="section"
      variant="outlined"
      aria-labelledby={titleId}
      sx={{ p: 3, mt: 3 }}
      data-test="director-review-list"
    >
      <BCTypography id={titleId} variant="h6" color="primary">
        {t('initiativeAgreement:directorReview.title')}
      </BCTypography>
      <BCTypography variant="body4" component="p" sx={{ mb: 1 }}>
        {t('initiativeAgreement:directorReview.intro')}
      </BCTypography>
      {/* Focusable, so a keyboard can scroll it on a narrow screen. */}
      <TableContainer tabIndex={0} role="group" aria-labelledby={titleId}>
        <Table size="small" aria-labelledby={titleId}>
          <TableHead>
            <TableRow>
              <TableCell scope="col">
                {t('initiativeAgreement:directorReview.action')}
              </TableCell>
              <TableCell scope="col" align="right">
                {t('initiativeAgreement:directorReview.recommendedCredits')}
              </TableCell>
              <TableCell scope="col" align="right">
                {t('initiativeAgreement:directorReview.maximumCredits')}
              </TableCell>
              <TableCell scope="col">
                {t('initiativeAgreement:directorReview.analyst')}
              </TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {actions.map((action) => (
              <TableRow key={action.designatedActionId}>
                <TableCell component="th" scope="row" sx={{ minWidth: 200 }}>
                  <Link
                    component={RouterLink}
                    // The theme gives links the text colour.
                    sx={{ color: 'link.main' }}
                    to={buildPath(ROUTES.INITIATIVE_AGREEMENTS.ACTION_VIEW, {
                      initiativeAgreementId,
                      designatedActionId: action.designatedActionId
                    })}
                  >
                    {action.actionNumber}. {action.name}
                  </Link>
                </TableCell>
                <TableCell align="right">
                  {action.submissionRecommended === false
                    ? t('initiativeAgreement:submissionReview.notRecommended')
                    : credits(action.recommendedCredits)}
                </TableCell>
                <TableCell align="right">
                  {credits(action.creditAllocation)}
                </TableCell>
                <TableCell>{action.assignedAnalyst?.fullName || '—'}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
    </Paper>
  )
}

export default DirectorReviewList
