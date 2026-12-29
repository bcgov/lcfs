import { useTranslation } from 'react-i18next'
import Accordion from '@mui/material/Accordion'
import AccordionDetails from '@mui/material/AccordionDetails'
import AccordionSummary from '@mui/material/AccordionSummary'
import ExpandMoreIcon from '@mui/icons-material/ExpandMore'

import BCAlert from '@/components/BCAlert'
import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import { useLifecycleHistory } from '@/hooks/useInitiativeAgreements'

/**
 * Every status the agreement package has moved through, newest first
 * (#5759): from and to status, who, when, and the change order and reason
 * if any. Laid out like a DA/EOC's submission history. IDIR only; the API
 * refuses everyone else.
 */
export const PackageHistory = ({
  initiativeAgreementId
}: {
  initiativeAgreementId: number | string
}) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const { data: entries = [], isError } = useLifecycleHistory(
    initiativeAgreementId
  )
  if (!entries.length && !isError) return null

  const when = (date?: string | null) =>
    date
      ? new Date(date).toLocaleString()
      : t('initiativeAgreement:packageHistory.unknownDate')

  return (
    <BCBox mt={3} component="section" data-test="package-history">
      <BCTypography variant="h6" color="primary" component="h2" mb={1.5}>
        {t('initiativeAgreement:packageHistory.title')}
      </BCTypography>
      {isError ? (
        <BCAlert severity="error" data-test="package-history-error">
          {t('initiativeAgreement:packageHistory.loadFailed')}
        </BCAlert>
      ) : (
        <Accordion defaultExpanded>
          <AccordionSummary
            expandIcon={<ExpandMoreIcon />}
            id="package-history-header"
            aria-controls="package-history-content"
          >
            {t('initiativeAgreement:packageHistory.summary', {
              status: entries[0].toStatus,
              date: when(entries[0].createDate)
            })}
          </AccordionSummary>
          <AccordionDetails>
            {/* Newest first, numbered in the order they happened. */}
            <ol reversed style={{ margin: 0, paddingLeft: 24 }}>
              {entries.map((entry) => (
                <li
                  key={entry.initiativeAgreementLifecycleHistoryId}
                  data-test="package-history-entry"
                >
                  <BCTypography variant="body4" component="p">
                    <strong>
                      {entry.fromStatus
                        ? t('initiativeAgreement:packageHistory.statusChange', {
                            fromStatus: entry.fromStatus,
                            toStatus: entry.toStatus
                          })
                        : entry.toStatus}
                    </strong>
                    {entry.changeOrderNumber != null &&
                      ` (${t('initiativeAgreement:packageHistory.changeOrder', {
                        number: entry.changeOrderNumber
                      })})`}{' '}
                    {t('initiativeAgreement:packageHistory.by', {
                      actor:
                        entry.displayName ||
                        t('initiativeAgreement:packageHistory.system'),
                      date: when(entry.createDate)
                    })}
                  </BCTypography>
                  {entry.reason && (
                    <BCTypography
                      variant="body4"
                      component="p"
                      sx={{ whiteSpace: 'pre-wrap' }}
                    >
                      {entry.reason}
                    </BCTypography>
                  )}
                </li>
              ))}
            </ol>
          </AccordionDetails>
        </Accordion>
      )}
    </BCBox>
  )
}

export default PackageHistory
