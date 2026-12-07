import 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import Stack from '@mui/material/Stack'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import BCWidgetCard from '@/components/BCWidgetCard/BCWidgetCard'
import BCTypography from '@/components/BCTypography'
import Loading from '@/components/Loading'
import withRole from '@/utils/withRole'
import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'
import { useOrganization } from '@/hooks/useOrganization'
import { useOrgComplianceReportCounts } from '@/hooks/useDashboard'
import { FILTER_KEYS } from '@/constants/common'
import { COMPLIANCE_REPORT_STATUSES } from '@/constants/statuses'
import { CountDisplay } from '../../CountDisplay'
import { countDigits } from '../../countDigits'

const OrgComplianceReportsCard = () => {
  const { t } = useTranslation(['dashboard'])
  const navigate = useNavigate()
  const { data: orgData } = useOrganization(null)
  const { data: counts, isLoading } = useOrgComplianceReportCounts()

  const handleNavigation = (route: string, status: string) => {
    const filter = JSON.stringify({
      status: { filterType: 'text', type: 'equals', filter: status }
    })
    sessionStorage.setItem(FILTER_KEYS.COMPLIANCE_REPORT_GRID, filter)
    navigate(route)
  }

  const renderLinkWithCount = (
    text: string,
    count: number,
    onClick: () => void
  ) => {
    return count > 0 ? (
      <ListItemButton component="a" onClick={onClick}>
        <CountDisplay count={count} digits={digits} />
        <BCTypography
          variant="body2"
          color="link"
          sx={{
            textDecoration: 'underline',
            '&:hover': { color: 'info.main' }
          }}
          onClick={onClick}
        >
          {text}
        </BCTypography>
      </ListItemButton>
    ) : null
  }

  const inProgressCount = counts?.inProgress || 0
  const awaitingGovReviewCount = counts?.awaitingGovReview || 0
  // One counter width for the whole card, so its links line up (#4911).
  const digits = countDigits(inProgressCount, awaitingGovReviewCount)

  return (
    <BCWidgetCard
      component="div"
      title={t('dashboard:orgComplianceReports.title')}
      sx={{ '& .MuiCardContent-root': { padding: '16px' } }}
      content={
        isLoading ? (
          <Loading
            message={t('dashboard:orgComplianceReports.loadingMessage')}
          />
        ) : (
          <Stack spacing={1}>
            {inProgressCount === 0 && awaitingGovReviewCount === 0 ? (
              <BCTypography variant="body2" style={{ marginTop: '10px' }}>
                {t('dashboard:orgComplianceReports.noActionRequired')}
              </BCTypography>
            ) : (
              <>
                <BCTypography variant="body2" sx={{ marginBottom: 0 }}>
                  {t('dashboard:orgComplianceReports.orgHas', {
                    name: orgData?.name
                  })}
                </BCTypography>
                <List
                  component="div"
                  sx={{
                    maxWidth: '100%',
                    padding: 0,
                    '& .MuiListItemButton-root': {
                      padding: '2px 0'
                    }
                  }}
                >
                  {renderLinkWithCount(
                    t('dashboard:orgComplianceReports.inProgress'),
                    inProgressCount,
                    () =>
                      handleNavigation(
                        ROUTES.REPORTS.LIST,
                        COMPLIANCE_REPORT_STATUSES.DRAFT
                      )
                  )}
                  {renderLinkWithCount(
                    t('dashboard:orgComplianceReports.awaitingGovReview'),
                    awaitingGovReviewCount,
                    () =>
                      handleNavigation(
                        ROUTES.REPORTS.LIST,
                        COMPLIANCE_REPORT_STATUSES.SUBMITTED
                      )
                  )}
                </List>
              </>
            )}
            {
              <ListItemButton
                component="a"
                // Outside the list, so it takes the list rows' padding
                // itself; the empty counter then lines its link up.
                sx={{ padding: '2px 0' }}
                onClick={() => navigate(ROUTES.CREDIT_CALCULATOR)}
              >
                <CountDisplay digits={digits} hidden />
                <BCTypography
                  variant="body2"
                  color="link"
                  sx={{
                    textDecoration: 'underline',
                    '&:hover': { color: 'info.main' }
                  }}
                  onClick={() => navigate(ROUTES.CREDIT_CALCULATOR)}
                >
                  {t('report:calcTitle')}
                </BCTypography>
              </ListItemButton>
            }
          </Stack>
        )
      }
    />
  )
}

const AllowedRoles = [roles.compliance_reporting, roles.signing_authority]
const OrgComplianceReportsWidgetWithRole = withRole(
  OrgComplianceReportsCard,
  AllowedRoles
)

export default OrgComplianceReportsWidgetWithRole
