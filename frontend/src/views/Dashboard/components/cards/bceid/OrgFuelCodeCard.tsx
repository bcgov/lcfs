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
import { withFeatureFlag } from '@/utils/withFeatureFlag'
import { roles } from '@/constants/roles'
import { FEATURE_FLAGS } from '@/constants/config'
import { ROUTES } from '@/routes/routes'
import { useOrgFuelCodeCounts } from '@/hooks/useDashboard'
import { CountDisplay } from '../../CountDisplay'
import { countDigits } from '../../countDigits'

const linkSx = {
  textDecoration: 'underline',
  '&:hover': { color: 'info.main' }
}

const OrgFuelCodeCard = () => {
  const { t } = useTranslation(['dashboard'])
  const navigate = useNavigate()
  const { data: counts, isLoading } = useOrgFuelCodeCounts()

  // CI applicants create carbon intensity applications that become fuel codes
  // once approved by government, so this "Fuel codes" card surfaces the org's
  // in-draft and submitted-for-review CI applications.
  const draftCount = counts?.draft || 0
  const submittedCount = counts?.submitted || 0
  const hasApplications = draftCount > 0 || submittedCount > 0
  // One counter width for the whole list, so its links line up (#4911).
  const digits = countDigits(draftCount, submittedCount)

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
          sx={linkSx}
          onClick={onClick}
        >
          {text}
        </BCTypography>
      </ListItemButton>
    ) : null
  }

  const renderPlainLink = (text: string, onClick: () => void) => (
    <ListItemButton component="a" onClick={onClick}>
      <CountDisplay digits={digits} hidden />
      <BCTypography variant="body2" color="link" sx={linkSx} onClick={onClick}>
        {text}
      </BCTypography>
    </ListItemButton>
  )

  const goToList = () => navigate(ROUTES.CI_APPLICATIONS.LIST)
  const goToNew = () => navigate(ROUTES.CI_APPLICATIONS.ADD)

  return (
    <BCWidgetCard
      component="div"
      title={t('dashboard:orgFuelCodes.title')}
      sx={{ '& .MuiCardContent-root': { padding: '16px' } }}
      content={
        isLoading ? (
          <Loading message={t('dashboard:orgFuelCodes.loadingMessage')} />
        ) : (
          <Stack spacing={1}>
            {hasApplications ? (
              <BCTypography variant="body2" sx={{ marginBottom: 0 }}>
                {t('dashboard:orgFuelCodes.thereAre')}
              </BCTypography>
            ) : (
              <BCTypography variant="body2" style={{ marginTop: '10px' }}>
                {t('dashboard:orgFuelCodes.noApplications')}
              </BCTypography>
            )}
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
                t('dashboard:orgFuelCodes.inDraft'),
                draftCount,
                goToList
              )}
              {renderLinkWithCount(
                t('dashboard:orgFuelCodes.submittedForReview'),
                submittedCount,
                goToList
              )}
              {renderPlainLink(t('dashboard:orgFuelCodes.viewAll'), goToList)}
              {renderPlainLink(t('dashboard:orgFuelCodes.startNew'), goToNew)}
            </List>
          </Stack>
        )
      }
    />
  )
}

const AllowedRoles = [roles.ci_applicant]
const OrgFuelCodeCardWithRole = withRole(OrgFuelCodeCard, AllowedRoles)

// Gate the card behind the CI applications feature flag (off in prod) so it
// only appears where the feature is enabled — mirroring the flag gating on the
// CI application routes. No redirect: this is a dashboard card, not a route, so
// it simply renders nothing when the flag is off.
const OrgFuelCodeCardGated = withFeatureFlag(
  OrgFuelCodeCardWithRole,
  FEATURE_FLAGS.CI_APPLICATIONS
)

export default OrgFuelCodeCardGated
