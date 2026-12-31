import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useSnackbar } from 'notistack'
import { isAxiosError } from 'axios'
import { useTranslation } from 'react-i18next'
import { useForm, FormProvider } from 'react-hook-form'
import type { Resolver, SubmitErrorHandler } from 'react-hook-form'
import { yupResolver } from '@hookform/resolvers/yup'
import {
  useUser,
  useDeleteUser,
  useUpdateUser,
  useCreateUser
} from '@/hooks/useUser'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import {
  userInfoSchema,
  idirTextFields,
  bceidTextFields,
  defaultValues,
  statusOptions,
  allowedBceidRoleValues,
  DEPENDENT_BCEID_ROLES,
  type UserFormValues
} from './_schema'
import { ROUTES, buildPath } from '@/routes/routes'
import { BCFormRadio } from '@/components/BCForm/BCFormRadio'
import { BCFormText } from '@/components/BCForm/BCFormText'
import colors from '@/themes/base/colors'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import { faFloppyDisk, faTrash } from '@fortawesome/free-solid-svg-icons'
import BCButton from '@/components/BCButton'
import Box from '@mui/material/Box'
import Stack from '@mui/material/Stack'
import Dialog from '@mui/material/Dialog'
import DialogTitle from '@mui/material/DialogTitle'
import DialogContent from '@mui/material/DialogContent'
import DialogActions from '@mui/material/DialogActions'
import Tooltip from '@mui/material/Tooltip'
import BCTypography from '@/components/BCTypography'
import Grid2 from '@mui/material/Grid2'
import BCAlert from '@/components/BCAlert'
import Loading from '@/components/Loading'
import { IDIRSpecificRoleFields } from './components/IDIRSpecificRoleFields'
import { BCeIDSpecificRoleFields } from './components/BCeIDSpecificRoleFields'
import { UserImpactSummaryModal } from './components/UserImpactSummaryModal'
import { roles } from '@/constants/roles'
import { useOrganization, useOrganizationUser } from '@/hooks/useOrganization'

type AddEditUserProps = {
  handleSaveSuccess?: (result: unknown, variables: unknown) => void
  handleCancelEdit?: () => void
  userType?: 'idir' | 'bceid'
}

type EditedUser = {
  isSafeToRemove?: boolean
  isGovernmentUser?: boolean
  isActive?: boolean
  roles: { name: string }[]
  organization?: { organizationId?: number | string; name?: string }
  keycloakEmail?: string
  email?: string | null
  title?: string
  firstName?: string
  lastName?: string
  keycloakUsername?: string
  phone?: string | null
  mobilePhone?: string | null
}

const createUserResolver = (
  schema: ReturnType<typeof userInfoSchema>
): Resolver<UserFormValues> => {
  const resolve = yupResolver(schema, undefined, { raw: true })
  return async (values, context, options) => {
    const { errors } = await resolve(values, context, {
      ...options,
      names: options.names?.filter((name) => name !== 'userProfileID')
    })
    return Object.keys(errors).length
      ? { values: {}, errors }
      : { values, errors: {} }
  }
}

const LOGIN_IDENTITY_FIELDS = ['userName', 'keycloakEmail']

// switch between 'idir' and 'bceid'
export const AddEditUser = ({
  handleSaveSuccess,
  handleCancelEdit,
  userType = 'idir'
}: AddEditUserProps) => {
  const {
    data: currentUser,
    hasRoles,
    isLoading: isCurrentUserLoading
  } = useCurrentUser()
  const navigate = useNavigate()
  const { t } = useTranslation(['common', 'admin'])
  const { enqueueSnackbar } = useSnackbar()
  const { userID, orgID } = useParams()
  const [orgName, setOrgName] = useState<string | undefined>('')
  const [openConfirm, setOpenConfirm] = useState(false)

  const [showImpactModal, setShowImpactModal] = useState(false)
  const [pendingSave, setPendingSave] = useState<{
    userID: string | undefined
    payload: ReturnType<typeof buildPayload>
  } | null>(null)

  const isSupplier = hasRoles(roles.supplier)
  const roleOrgId = orgID || currentUser?.organization?.organizationId
  const isOrganizationUser = isSupplier && !!userID
  const organizationUser = useOrganizationUser<EditedUser>(roleOrgId, userID, {
    enabled: isOrganizationUser && !isCurrentUserLoading
  })
  const user = useUser<EditedUser>(userID, {
    enabled: !!userID && !isOrganizationUser,
    retry: false
  })
  const {
    data,
    isLoading: isUserLoading,
    isFetched: isUserFetched
  } = isOrganizationUser ? organizationUser : user

  const safeToDelete = data?.isSafeToRemove
  const isEditingGovernmentUser = data?.isGovernmentUser || false
  const isCurrentUserGovernment = Boolean(currentUser?.isGovernmentUser)

  const { data: orgData } = useOrganization(roleOrgId, {
    enabled: !!roleOrgId && (!!orgID || isSupplier)
  })
  const availableRoles = orgData?.availableRoles ?? null

  const schema = userInfoSchema(userType)
  const form = useForm<UserFormValues>({
    resolver: createUserResolver(schema),
    mode: 'onChange',
    defaultValues
  })
  const { handleSubmit, control, setValue, watch, reset, getValues } = form
  const [disabled, setDisabled] = useState(false)
  const textFields = useMemo(
    () =>
      hasRoles(roles.supplier) || orgName || userType === 'bceid'
        ? bceidTextFields(t)
        : idirTextFields(t),
    [hasRoles, orgName, t, userType]
  )
  // The login user name and email link a profile to its sign-in account, so
  // once the user exists only government administrators may change them.
  const isLoginIdentityLocked =
    !!userID && !hasRoles(roles.government, roles.administrator)
  const status = watch('status')
  const readOnly = watch('readOnly')
  const bceidRoles = watch('bceidRoles')

  const onUserOperationError = (error: Error) => {
    console.error('Error saving user:', error)
  }

  const {
    mutate: updateUser,
    isPending: isUpdating,
    isError: isUpdateError,
    error: updateError
  } = useUpdateUser({
    onSuccess: (result, variables) => {
      if (
        result &&
        typeof result === 'object' &&
        'data' in result &&
        result.data &&
        typeof result.data === 'object' &&
        'accountChangeEmailSent' in result.data &&
        result.data.accountChangeEmailSent === false
      ) {
        enqueueSnackbar(t('admin:accountChangeEmailFailed'), {
          variant: 'warning',
          autoHideDuration: 10000
        })
      }
      handleSaveSuccess?.(result, variables)
    },
    onError: onUserOperationError,
    isSupplier,
    organizationId: roleOrgId
  })

  const {
    mutate: createUser,
    isPending: isCreating,
    isError: isCreateError
  } = useCreateUser({
    onSuccess: handleSaveSuccess,
    onError: onUserOperationError,
    isSupplier,
    organizationId: roleOrgId
  })

  // Delete mutation hook (only used for BCeID users)
  const { mutate: deleteUser } = useDeleteUser()

  useEffect(() => {
    if (status !== 'Active') {
      setDisabled(true)
    } else {
      setDisabled(false)
    }
  }, [status])

  useEffect(() => {
    if (readOnly === roles.read_only.toLocaleLowerCase()) {
      setValue('bceidRoles', [])
    }
  }, [readOnly, setValue])

  useEffect(() => {
    if (bceidRoles.length > 0) {
      setValue('readOnly', '')
    }
    // IA Signer requires the user's IA Proponent assignment. LCJFIP
    // Administrator only requires the organization's Applicant availability.
    if (
      bceidRoles.includes(roles.ia_signer.toLowerCase()) &&
      !bceidRoles.includes(roles.ia_proponent.toLowerCase())
    ) {
      setValue(
        'bceidRoles',
        bceidRoles.filter((r) => r !== roles.ia_signer.toLowerCase())
      )
    }
  }, [bceidRoles, setValue])

  const idirRole = watch('idirRole')
  const iaRole = watch('iaRole')

  useEffect(() => {
    if (idirRole === roles.director.toLowerCase()) {
      setValue('iaRole', '')
    }
  }, [idirRole, setValue])

  useEffect(() => {
    if (iaRole && getValues('idirRole') === roles.director.toLowerCase()) {
      setValue('idirRole', '')
    }
  }, [iaRole, getValues, setValue])

  useEffect(() => {
    if (isUserFetched && data) {
      const dataRoles = data?.roles
        .map((role) => role.name.toLowerCase())
        .filter(
          (r) =>
            r !== roles.government.toLowerCase() &&
            r !== roles.supplier.toLowerCase()
        )

      const IDIR_COMPLIANCE_ROLES = [
        roles.analyst.toLowerCase(),
        roles.compliance_manager.toLowerCase(),
        roles.director.toLowerCase()
      ]
      const IDIR_IA_ROLES = [
        roles.ia_analyst.toLowerCase(),
        roles.ia_manager.toLowerCase()
      ]
      const IDIR_ADMIN_ROLES = [
        roles.administrator.toLowerCase(),
        roles.system_admin.toLowerCase()
      ]

      const userData: Partial<UserFormValues> = {
        keycloakEmail: data?.keycloakEmail,
        altEmail: data?.email || '',
        jobTitle: data?.title,
        firstName: data?.firstName,
        lastName: data?.lastName,
        userName: data?.keycloakUsername,
        phone: data?.phone,
        mobilePhone: data.mobilePhone ?? '',
        status: data?.isActive ? 'Active' : 'Inactive',
        readOnly: dataRoles
          .filter((r) => r === roles.read_only.toLowerCase())
          .join(''),
        adminRole: dataRoles.filter((r) => IDIR_ADMIN_ROLES.includes(r)),
        idirRole: dataRoles
          .filter((r) => IDIR_COMPLIANCE_ROLES.includes(r))
          .join(''),
        iaRole: dataRoles.filter((r) => IDIR_IA_ROLES.includes(r)).join(''),
        bceidRoles: dataRoles.includes(roles.read_only.toLowerCase())
          ? []
          : dataRoles
      }

      if (data.isGovernmentUser) {
        userData.bceidRoles = []
        userData.readOnly = ''
      } else {
        userData.adminRole = []
        userData.idirRole = ''
        userData.iaRole = ''
        setOrgName(data.organization?.name)
      }
      reset(userData)
    }
  }, [isUserFetched, data, reset])

  const allowedBceidRoles = useMemo(
    () => allowedBceidRoleValues(availableRoles),
    [availableRoles]
  )
  // Only government (IDIR) users may assign dependent roles such as IA Signer
  // and LCJFIP Administrator.
  const governmentManagedRoles = useMemo(
    () => Object.values(DEPENDENT_BCEID_ROLES).map((r) => r.toLowerCase()),
    []
  )

  const buildPayload = (values: UserFormValues) => {
    // Apply Yup casts to the validated values when preparing the API payload.
    const data = schema.cast(values)
    const isIDIRUser = !orgID && !hasRoles(roles.supplier)
    const emailValue = isIDIRUser
      ? data.keycloakEmail
      : data.altEmail === ''
        ? null
        : data.altEmail

    const payload = {
      userProfileId: userID,
      title: data.jobTitle,
      firstName: data.firstName,
      lastName: data.lastName,
      keycloakUsername: data.userName,
      keycloakEmail: data.keycloakEmail,
      email: emailValue,
      phone: data.phone,
      mobilePhone: data.mobilePhone || null,
      isActive: data.status === 'Active',
      organizationId: orgID || currentUser?.organizationId,
      roles:
        data.status === 'Active'
          ? [
              ...values.adminRole,
              ...(data.readOnly === ''
                ? (values.bceidRoles || []).filter((role) => {
                    if (
                      governmentManagedRoles.includes(role) &&
                      !isCurrentUserGovernment
                    ) {
                      return false
                    }
                    return (
                      allowedBceidRoles == null ||
                      allowedBceidRoles.includes(role)
                    )
                  })
                : []),
              data.idirRole,
              data.iaRole,
              data.readOnly
            ].filter((role): role is string => Boolean(role))
          : []
    }

    if (orgID || hasRoles(roles.supplier)) {
      payload.roles = [...payload.roles, roles.supplier.toLocaleLowerCase()]
    } else {
      payload.roles = [...payload.roles, roles.government.toLocaleLowerCase()]
    }

    return payload
  }

  const onSubmit = (data: UserFormValues) => {
    const payload = buildPayload(data)
    setPendingSave({ userID, payload })
    setShowImpactModal(true)
  }

  const handleConfirmSave = () => {
    setShowImpactModal(false)
    if (!pendingSave) return
    if (pendingSave.userID) {
      updateUser({ userID: pendingSave.userID, payload: pendingSave.payload })
    } else {
      createUser(pendingSave.payload)
    }
    setPendingSave(null)
  }

  const handleImpactModalClose = () => {
    setShowImpactModal(false)
    setPendingSave(null)
  }

  const onErrors: SubmitErrorHandler<UserFormValues> = (error) => {
    console.log(error)
  }

  // Handler for confirming deletion
  const handleConfirmDelete = () => {
    if (!userID) return
    deleteUser(userID, {
      onSuccess: () => {
        navigate(
          buildPath(ROUTES.ORGANIZATIONS.VIEW, {
            orgID: String(data?.organization?.organizationId)
          }),
          {
            state: {
              message: t('admin:deleteUser.success'),
              severity: 'success'
            }
          }
        )
      },
      onError: (error) => {
        console.error('Error deleting user:', error)
      }
    })
    setOpenConfirm(false)
  }

  // Cancel deletion
  const handleCancelDelete = () => {
    setOpenConfirm(false)
  }

  // Handler for delete button click – opens confirmation dialog
  const handleDelete = () => {
    if (!isEditingGovernmentUser && isCurrentUserGovernment && safeToDelete) {
      setOpenConfirm(true)
    }
  }

  const isPending = isUpdating || isCreating
  const isError = isUpdateError || isCreateError
  // The API rejects a change to your own roles or active status with a 403
  // and hides the reason, so explain it here.
  const isOwnProfile =
    !!userID && String(currentUser?.userProfileId) === String(userID)
  const saveErrorMessage =
    isOwnProfile &&
    isAxiosError(updateError) &&
    updateError.response?.status === 403
      ? t('admin:ownRoleChangeBlocked')
      : t('common:submitError')

  if (isUserLoading || isCurrentUserLoading) {
    return <Loading message="Loading..." />
  }

  if (isPending) {
    return <Loading message={userID ? 'Updating user...' : 'Adding user...'} />
  }

  return (
    <div>
      {isError && (
        <BCAlert severity="error" dismissible={true}>
          {saveErrorMessage}
        </BCAlert>
      )}
      <form onSubmit={handleSubmit(onSubmit, onErrors)} id={'user-form'}>
        <FormProvider {...form}>
          <Grid2 container columnSpacing={2.5} rowSpacing={0.5}>
            {/* Form fields */}
            <Grid2
              size={{
                xs: 12,
                md: 5,
                lg: 6
              }}
            >
              <Stack bgcolor={colors.background.grey} p={3} spacing={1} mb={3}>
                {textFields.map((field) => (
                  <BCFormText<UserFormValues>
                    data-test={field.name}
                    key={field.name}
                    control={control}
                    label={field.label}
                    name={field.name}
                    optional={field.optional}
                    disabled={
                      isLoginIdentityLocked &&
                      LOGIN_IDENTITY_FIELDS.includes(field.name)
                    }
                  />
                ))}
              </Stack>
            </Grid2>
            <Grid2
              size={{
                xs: 12,
                md: 7,
                lg: 6
              }}
            >
              <Stack bgcolor={colors.background.grey} p={3} spacing={2} mb={3}>
                <BCFormRadio<UserFormValues>
                  control={control}
                  name="status"
                  label="Status"
                  data-test="status"
                  options={statusOptions(t)}
                />
                {hasRoles(roles.supplier) || orgName || orgID ? (
                  <BCeIDSpecificRoleFields
                    form={form}
                    disabled={disabled}
                    isGovernmentUser={isCurrentUserGovernment}
                    availableRoles={availableRoles}
                    t={t}
                  />
                ) : (
                  <IDIRSpecificRoleFields
                    form={form}
                    disabled={disabled}
                    t={t}
                  />
                )}
              </Stack>
              <Grid2
                size={{
                  xs: 12,
                  md: 12,
                  lg: 12
                }}
              >
                <Box
                  p={3}
                  display="flex"
                  flexDirection={{ xs: 'column', sm: 'row' }}
                  justifyContent="space-between"
                  gap={{ xs: 2, sm: 0 }}
                >
                  <BCButton
                    type="submit"
                    variant="contained"
                    size="medium"
                    color="primary"
                    data-test="saveUser"
                    fullWidth={{ xs: true, sm: false }}
                    sx={{ ml: { xs: 0, sm: 2 } }}
                    startIcon={
                      <FontAwesomeIcon
                        icon={faFloppyDisk}
                        className="small-icon"
                      />
                    }
                  >
                    <BCTypography variant="button">{t('saveBtn')}</BCTypography>
                  </BCButton>
                  {/* Only render delete button for BCeID users */}
                  {userID &&
                    !isEditingGovernmentUser &&
                    isCurrentUserGovernment &&
                    (safeToDelete ? (
                      <BCButton
                        variant="outlined"
                        size="medium"
                        sx={{
                          backgroundColor: 'white.main',
                          borderColor: colors.error.main,
                          color: colors.error.main
                        }}
                        data-test="delete-user-btn"
                        startIcon={
                          <FontAwesomeIcon
                            icon={faTrash}
                            className="small-icon"
                          />
                        }
                        onClick={handleDelete}
                      >
                        <BCTypography variant="subtitle2" textTransform="none">
                          {t('admin:deleteUser.button')}
                        </BCTypography>
                      </BCButton>
                    ) : (
                      <Tooltip title={t('admin:deleteUser.notSafe')}>
                        <span style={{ display: 'inline-block' }}>
                          <BCButton
                            variant="outlined"
                            size="medium"
                            sx={{
                              backgroundColor: 'white.main',
                              borderColor: colors.error.main,
                              color: colors.error.main,
                              '&.Mui-disabled': {
                                backgroundColor: 'white.main',
                                borderColor: colors.error.main,
                                color: colors.error.main,
                                opacity: 0.5, // slightly faded to indicate disabled state
                                cursor: 'not-allowed',
                                width: '100%'
                              }
                            }}
                            disabled
                            data-test="delete-user-btn"
                            startIcon={
                              <FontAwesomeIcon
                                icon={faTrash}
                                className="small-icon"
                              />
                            }
                          >
                            <BCTypography
                              variant="subtitle2"
                              textTransform="none"
                            >
                              {t('admin:deleteUser.button')}
                            </BCTypography>
                          </BCButton>
                        </span>
                      </Tooltip>
                    ))}
                  <BCButton
                    variant="outlined"
                    size="medium"
                    color="primary"
                    data-test="cancel-btn"
                    fullWidth={{ xs: true, sm: false }}
                    sx={{
                      backgroundColor: 'white.main'
                    }}
                    onClick={handleCancelEdit}
                  >
                    <BCTypography variant="subtitle2" textTransform="none">
                      {t('cancelBtn')}
                    </BCTypography>
                  </BCButton>
                </Box>
              </Grid2>
            </Grid2>
          </Grid2>
        </FormProvider>
      </form>

      <UserImpactSummaryModal
        open={showImpactModal}
        onClose={handleImpactModalClose}
        onConfirm={handleConfirmSave}
        currentUserData={userID ? data : null}
        proposedRoles={pendingSave?.payload?.roles ?? []}
        proposedIsActive={pendingSave?.payload?.isActive ?? true}
        isNewUser={!userID}
        userId={userID ? Number(userID) : undefined}
        isCurrentUserGovernment={isCurrentUserGovernment}
      />

      {/* Confirmation Dialog for deletion */}
      <Dialog open={openConfirm} onClose={handleCancelDelete}>
        <DialogTitle>
          <BCTypography
            variant="subtitle1"
            component="span"
            color={colors.primary.main}
          >
            {t('admin:deleteUser.confirmTitle')}
          </BCTypography>
        </DialogTitle>
        <DialogContent sx={{ mt: 2 }}>
          <BCTypography variant="body5">
            {t('admin:deleteUser.confirmMessage')}
          </BCTypography>
        </DialogContent>
        <DialogActions>
          <BCButton
            variant="outlined"
            size="medium"
            color="primary"
            data-test="back-btn"
            sx={{
              backgroundColor: 'white.main'
            }}
            onClick={handleCancelDelete}
          >
            {t('cancelBtn')}
          </BCButton>
          <BCButton
            type="submit"
            variant="contained"
            size="medium"
            color="error"
            onClick={handleConfirmDelete}
          >
            {t('admin:deleteUser.button')}
          </BCButton>
        </DialogActions>
      </Dialog>
    </div>
  )
}
