import {
  useEffect,
  useMemo,
  useState,
  type ChangeEvent,
  type KeyboardEvent as ReactKeyboardEvent
} from 'react'
import PropTypes from 'prop-types'
import { useTranslation } from 'react-i18next'
import { isAxiosError } from 'axios'
import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import ClickAwayListener from '@mui/material/ClickAwayListener'
import FormControl from '@mui/material/FormControl'
import FormControlLabel from '@mui/material/FormControlLabel'
import Paper from '@mui/material/Paper'
import Popper from '@mui/material/Popper'
import Radio from '@mui/material/Radio'
import RadioGroup from '@mui/material/RadioGroup'
import IconButton from '@mui/material/IconButton'
import Close from '@mui/icons-material/Close'
import { useUpdateUser } from '@/hooks/useUser'
import { roles } from '@/constants/roles'
import { idirRoleOptions } from '@/views/Users/AddEditUser/_schema'
import withFeatureFlag from '@/utils/withFeatureFlag'
import { FEATURE_FLAGS } from '@/constants/config'

const IDIR_IA_ROLES = [roles.ia_analyst, roles.ia_manager].map((role) =>
  role.toLowerCase()
)

type RoleOption = {
  label?: string
  header?: string
  value: string
}

type CurrentUser = {
  userProfileId?: number | string | null
  title?: string | null
  firstName?: string | null
  lastName?: string | null
  keycloakUsername?: string | null
  keycloakEmail?: string | null
  email?: string | null
  phone?: string | null
  mobilePhone?: string | null
  isActive?: boolean | null
  organizationId?: number | string | null
  organization?: {
    organizationId?: number | string | null
    name?: string | null
  }
  roles?: Array<{ name?: string | null }>
  isGovernmentUser?: boolean
}

interface RoleSwitcherProps {
  currentUser?: CurrentUser | null
  hasRoles?: (...roleNames: string[]) => boolean
  open: boolean
  anchorEl: HTMLElement | null
  onClose: () => void
}

const RoleSwitcherComponent = ({
  currentUser,
  hasRoles,
  open,
  anchorEl,
  onClose
}: RoleSwitcherProps) => {
  const { t } = useTranslation()
  const [selectedRole, setSelectedRole] = useState<string>('')
  const [isAdministratorSelected, setIsAdministratorSelected] =
    useState<boolean>(false)
  const [roleUpdateError, setRoleUpdateError] = useState<string | null>(null)
  const [areOptionsVisible, setAreOptionsVisible] = useState<boolean>(false)

  const isGovernmentAdmin = (currentUser?.isGovernmentUser &&
    hasRoles?.(roles.administrator)) as boolean
  const idirOptions = useMemo<RoleOption[]>(() => idirRoleOptions(t), [t])
  const optionsContainerId = 'role-switcher-options'

  const { savedRole, isSavedAdministrator } = useMemo(() => {
    const normalizedRoles = (currentUser?.roles || []).map(({ name }) =>
      name?.toLowerCase()
    )
    return {
      savedRole:
        idirOptions.find((option) => normalizedRoles.includes(option.value))
          ?.value || '',
      isSavedAdministrator: normalizedRoles.includes(
        roles.administrator.toLowerCase()
      )
    }
  }, [currentUser?.roles, idirOptions])

  useEffect(() => {
    setIsAdministratorSelected(isSavedAdministrator)
    setSelectedRole(savedRole)
  }, [currentUser?.roles, savedRole, isSavedAdministrator])

  useEffect(() => {
    if (!isGovernmentAdmin && open) {
      onClose()
    }
  }, [isGovernmentAdmin, open, onClose])

  // Kept apart from the effect above: onClose changes on every render of the
  // header, and collapsing then would hide the error of a refused change.
  useEffect(() => {
    if (!open) {
      setAreOptionsVisible(false)
    }
  }, [open])

  const { mutate: updateCurrentUserRoles, isPending: isUpdatingRoles } =
    useUpdateUser({
      onSuccess: (
        _data: unknown,
        variables: { meta?: { admin?: boolean; role?: string } } | undefined
      ) => {
        const meta = variables?.meta || {}
        if (typeof meta?.admin === 'boolean') {
          setIsAdministratorSelected(meta.admin)
        }
        if (meta?.role) {
          setSelectedRole(meta.role)
        }
        setRoleUpdateError(null)
        setAreOptionsVisible(false)
        onClose()
      },
      onError: (error: Error) => {
        console.error('Error updating current user roles:', error)
        setSelectedRole(savedRole)
        // A 403 means the API refused a change to your own roles, which it
        // allows only outside production. It hides the reason, so give it here.
        setRoleUpdateError(
          isAxiosError(error) && error.response?.status === 403
            ? t('admin:ownRoleChangeBlocked')
            : t('common:submitError')
        )
      }
    })

  const handleSaveRoles = ({
    nextRole = selectedRole,
    nextAdmin = isAdministratorSelected
  }: {
    nextRole?: string
    nextAdmin?: boolean
  } = {}) => {
    if (!currentUser?.userProfileId) {
      setRoleUpdateError(t('common:submitError'))
      return
    }

    if (!nextRole) {
      setRoleUpdateError(t('admin:userForm.selectRolePrompt'))
      return
    }

    // Keep every role the switcher does not manage, such as System Admin or
    // an IA role, so the save changes only the IDIR work role. Director
    // replaces an IA role, as it does in the user form.
    const switchedRoles = new Set([
      ...idirOptions.map((option) => option.value),
      roles.administrator.toLowerCase(),
      roles.government.toLowerCase(),
      ...(nextRole === roles.director.toLowerCase() ? IDIR_IA_ROLES : [])
    ])
    const keptRoles = (currentUser.roles || [])
      .map(({ name }) => name?.toLowerCase())
      .filter((name): name is string => !!name && !switchedRoles.has(name))

    const nextRoles = [
      ...(nextAdmin ? [roles.administrator.toLowerCase()] : []),
      ...keptRoles,
      nextRole,
      roles.government.toLowerCase()
    ]

    const payload = {
      userProfileId: currentUser.userProfileId,
      title: currentUser?.title || '',
      firstName: currentUser?.firstName || '',
      lastName: currentUser?.lastName || '',
      keycloakUsername: currentUser?.keycloakUsername || '',
      keycloakEmail: currentUser?.keycloakEmail || '',
      email: currentUser?.email || '',
      phone: currentUser?.phone || '',
      mobilePhone: currentUser?.mobilePhone || '',
      isActive:
        typeof currentUser?.isActive === 'boolean'
          ? currentUser.isActive
          : true,
      organizationId:
        currentUser?.organizationId ||
        currentUser?.organization?.organizationId ||
        null,
      roles: nextRoles
    }

    updateCurrentUserRoles({
      userID: currentUser.userProfileId,
      payload,
      meta: {
        admin: nextAdmin,
        role: nextRole
      }
    })
  }

  const handleRoleSelectionChange = (event: ChangeEvent<HTMLInputElement>) => {
    const value = event.target.value
    setSelectedRole(value)
    handleSaveRoles({ nextRole: value, nextAdmin: isAdministratorSelected })
  }

  const handleClose = (event?: MouseEvent | TouchEvent) => {
    if (event && anchorEl) {
      const target = event.target as Node | null
      if (target && (anchorEl === target || anchorEl.contains(target))) {
        return
      }
    }
    onClose()
    setRoleUpdateError(null)
    setAreOptionsVisible(false)
  }

  const toggleOptionsVisibility = () => {
    setAreOptionsVisible((prev) => !prev)
  }

  const handleTitleKeyDown = (event: ReactKeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      toggleOptionsVisibility()
    }
  }

  if (!anchorEl) {
    return null
  }

  return (
    <Popper
      open={isGovernmentAdmin}
      anchorEl={anchorEl}
      placement="bottom-start"
      disablePortal={false}
      modifiers={[
        {
          name: 'offset',
          options: {
            offset: [0.5, 15]
          }
        }
      ]}
    >
      <ClickAwayListener onClickAway={handleClose}>
        <Paper
          elevation={6}
          sx={{
            minWidth: 240,
            borderRadius: '0 0 8px 8px',
            overflow: 'hidden',
            border: 'none'
          }}
        >
          <BCBox
            display="flex"
            alignItems="center"
            justifyContent="space-between"
            px={2}
            py={1}
            role="button"
            tabIndex={0}
            aria-controls={optionsContainerId}
            aria-expanded={areOptionsVisible}
            onClick={toggleOptionsVisibility}
            onKeyDown={handleTitleKeyDown}
            sx={{
              backgroundColor: 'background.secondary',
              height: '35px',
              width: '100%',
              borderRadius: '0',
              cursor: 'pointer',
              outline: 'none',
              '&:focus-visible': {
                boxShadow: '0 0 0 2px rgba(56, 89, 138, 0.4)'
              }
            }}
          >
            <BCTypography
              variant="subtitle2"
              sx={{ fontWeight: 600, color: '#003366' }}
            >
              {t('roleSwitcher.title')}
            </BCTypography>
            {areOptionsVisible && (
              <IconButton
                size="small"
                aria-label={t('roleSwitcher.close')}
                onClick={(event) => {
                  event.stopPropagation()
                  handleClose()
                }}
                sx={{
                  color: '#003366'
                }}
              >
                <Close fontSize="small" />
              </IconButton>
            )}
          </BCBox>
          {areOptionsVisible && (
            <BCBox id={optionsContainerId} px={2} py={1}>
              <FormControl component="fieldset" disabled={isUpdatingRoles}>
                <RadioGroup
                  value={selectedRole}
                  onChange={handleRoleSelectionChange}
                  aria-label={t('roleSwitcher.buttonLabel')}
                >
                  {idirOptions.map((option) => (
                    <FormControlLabel
                      key={option.value}
                      value={option.value}
                      control={
                        <Radio
                          size="small"
                          sx={{
                            color: '#38598a',
                            '&.Mui-checked': { color: '#38598a' }
                          }}
                        />
                      }
                      label={
                        option.header ? (
                          <BCTypography variant="body4" component="span">
                            {option.header}
                          </BCTypography>
                        ) : (
                          option.label
                        )
                      }
                      sx={{ mt: 1 }}
                    />
                  ))}
                </RadioGroup>
              </FormControl>
              {roleUpdateError && (
                <BCTypography
                  variant="caption"
                  color="error"
                  sx={{ display: 'block', mt: 1.5 }}
                >
                  {roleUpdateError}
                </BCTypography>
              )}
            </BCBox>
          )}
        </Paper>
      </ClickAwayListener>
    </Popper>
  )
}

const RoleSwitcherComponentWithPropTypes = Object.assign(
  RoleSwitcherComponent,
  {
    propTypes: {
      currentUser: PropTypes.object,
      hasRoles: PropTypes.func,
      open: PropTypes.bool.isRequired,
      anchorEl: PropTypes.any,
      onClose: PropTypes.func.isRequired
    }
  }
)

export const RoleSwitcher = withFeatureFlag(
  RoleSwitcherComponentWithPropTypes,
  FEATURE_FLAGS.ROLE_SWITCHER
)

Object.assign(RoleSwitcher, {
  propTypes: RoleSwitcherComponentWithPropTypes.propTypes
})

export { RoleSwitcherComponent as RoleSwitcherBase }
