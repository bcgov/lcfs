import 'react'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import BCWidgetCard from '@/components/BCWidgetCard/BCWidgetCard'
import BCTypography from '@/components/BCTypography'
import withRole from '@/utils/withRole'
import { nonGovRoles } from '@/constants/roles'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import { faShareFromSquare } from '@fortawesome/free-solid-svg-icons'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { ROUTES } from '@/routes/routes'
import { HELP_GUIDE_URL } from '@/constants/common'
import type { ReactNode } from 'react'

const linkStyle = {
  textDecoration: 'underline',
  color: 'link.main',
  '&:hover': { color: 'info.main' }
}

export const UserSettingsLink = ({
  onClick,
  children
}: {
  onClick: () => void
  children: ReactNode
}) => (
  <ListItemButton onClick={onClick}>
    <Typography variant="subtitle2" sx={linkStyle} component="p">
      {children}
    </Typography>
  </ListItemButton>
)

export const OrgUserSettingsCard = () => {
  const { t } = useTranslation(['dashboard'])
  const { data: currentUser } = useCurrentUser()
  const navigate = useNavigate()

  const { title, firstName, lastName } = currentUser || {}
  const name = [firstName, lastName].filter(Boolean).join(' ')
  const displayName = [name, title].filter(Boolean).join(', ')

  return (
    <BCWidgetCard
      component="div"
      color="nav"
      icon="user"
      title={t('dashboard:orgUserSettings.title')}
      content={
        <Stack spacing={1}>
          <BCTypography
            variant="body2"
            sx={{ fontWeight: 'bold', color: '#003366' }}
          >
            {displayName}
          </BCTypography>

          <List component="nav" sx={{ maxWidth: '100%', mt: 1 }}>
            <UserSettingsLink
              onClick={() => navigate(ROUTES.NOTIFICATIONS.LIST)}
            >
              {t('dashboard:orgUserSettings.notifications')}
            </UserSettingsLink>

            <UserSettingsLink
              onClick={() => navigate(ROUTES.NOTIFICATIONS.SETTINGS)}
            >
              {t('dashboard:orgUserSettings.configureNotifications')}
            </UserSettingsLink>

            <ListItemButton
              component="a"
              href={HELP_GUIDE_URL}
              target="_blank"
              rel="noreferrer"
              aria-label={t('dashboard:orgUserSettings.helpLinkLabel')}
              sx={{
                '&.Mui-focusVisible': {
                  outline: '2px solid',
                  outlineColor: 'primary.main',
                  outlineOffset: '2px'
                }
              }}
            >
              <Typography variant="subtitle2" sx={linkStyle} component="p">
                {t('dashboard:orgUserSettings.help')}
                <FontAwesomeIcon
                  aria-hidden="true"
                  icon={faShareFromSquare}
                  style={{ color: '#547D59', marginLeft: 6 }}
                />
              </Typography>
            </ListItemButton>
          </List>
        </Stack>
      }
    />
  )
}

const OrgUserSettingsCardWithRole = withRole(OrgUserSettingsCard, nonGovRoles)

export default OrgUserSettingsCardWithRole
