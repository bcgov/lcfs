import type { AdminGridResponse } from './adminTypes'
import type { AgGridReact } from 'ag-grid-react'
import type { BCPaginationOptions } from '@/components/BCDataGrid/types'
import type { BCAlert2Handle } from '@/components/BCAlert/BCAlert2'
import Loading from '@/components/Loading'
import BCTypography from '@/components/BCTypography'
import { BCAlert2, FloatingAlert } from '@/components/BCAlert'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useUser, useUserActivities } from '@/hooks/useUser'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useTranslation } from 'react-i18next'
import '@/utils/formatters'
import { LinkRenderer } from '@/utils/grid/cellRenderers'
import {
  defaultSortModel,
  userActivityColDefs,
  type AdminActivityGridRow
} from '@/views/Admin/AdminMenu/components/_schema'
import { ROUTES, buildPath } from '@/routes/routes'
import { roles } from '@/constants/roles'
import { useOrganizationUser } from '@/hooks/useOrganization'
import { Role } from '@/components/Role'
import BCWidgetCard from '@/components/BCWidgetCard/BCWidgetCard'
import BCBox from '@/components/BCBox'
import { UserProfile, type AdminUserProfile } from './UserProfile'
import { AddEditUser } from '@/views/Users'

export const UserDetailsCard = ({
  addMode = false,
  userType = 'idir'
}: {
  addMode?: boolean
  userType?: 'idir' | 'bceid'
}) => {
  const { t } = useTranslation(['common', 'admin'])
  const [isEditMode, setIsEditMode] = useState(addMode)
  const gridRef = useRef<AgGridReact<AdminActivityGridRow> | null>(null)
  const alertRef = useRef<BCAlert2Handle | null>(null)

  // Pagination state
  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>({
      page: 1,
      size: 20,
      sortOrders: defaultSortModel,
      filters: []
    })

  const gridOptions = {
    overlayNoRowsTemplate: t('admin:activitiesNotFound'),
    suppressHeaderMenuButton: false,
    paginationPageSize: 20
  }

  const { userID, orgID } = useParams()
  const navigate = useNavigate()
  const { data: currentUser, hasRoles } = useCurrentUser()

  const { data, isLoading, isError, error, refetch } = hasRoles(roles.supplier)
    ? // oxlint-disable-next-line react/rules-of-hooks
      useOrganizationUser<AdminUserProfile>(
        orgID || currentUser?.organization.organizationId,
        userID
      )
    : // oxlint-disable-next-line react/rules-of-hooks
      useUser<AdminUserProfile>(parseInt(userID ?? ''), {})

  const canEdit = hasRoles(roles.administrator) || hasRoles(roles.manage_users)
  const gridKey = `user-activity-grid-${userID}`

  // Use the user activities hook
  const query = useUserActivities<AdminGridResponse<AdminActivityGridRow>>(
    userID,
    paginationOptions,
    {}
  )
  const queryData = query

  const getRowId = useCallback((params: { data: AdminActivityGridRow }) => {
    return `${params.data.transactionType.toLowerCase()}-${
      params.data.transactionId
    }-${params.data.actionTaken.toLowerCase()}`
  }, [])

  const orgName = useMemo(() => {
    if (!data?.isGovernmentUser) {
      return data?.organization?.name
    }
    return null
  }, [data])

  const defaultColDef = useMemo(
    () => ({
      cellRenderer: LinkRenderer,
      cellRendererParams: {
        isAbsolute: true,
        url: (data: { data: AdminActivityGridRow }) => {
          const { transactionType, transactionId, compliancePeriod } = data.data
          switch (transactionType) {
            case 'Transfer':
              return buildPath(ROUTES.TRANSFERS.VIEW, {
                transferId: transactionId
              })
            case 'AdminAdjustment':
              return buildPath(ROUTES.TRANSACTIONS.ADMIN_ADJUSTMENT.VIEW, {
                transactionId
              })
            case 'InitiativeAgreement':
              return buildPath(ROUTES.TRANSACTIONS.INITIATIVE_AGREEMENT.VIEW, {
                transactionId
              })
            case 'ComplianceReport':
              return buildPath(ROUTES.REPORTS.VIEW, {
                compliancePeriod,
                complianceReportId: transactionId
              })
          }
        }
      }
    }),
    []
  )

  const handleEditClick = useCallback(() => {
    setIsEditMode(true)
  }, [])

  const handleNavigation = useCallback(() => {
    const statusMessage = {
      state: {
        message: t('admin:createSuccessMessage'),
        severity: 'success'
      }
    }
    if (hasRoles(roles.supplier)) {
      navigate(ROUTES.ORGANIZATION.ORG, statusMessage)
    } else if (orgID) {
      navigate(buildPath(ROUTES.ORGANIZATIONS.VIEW, { orgID }), statusMessage)
    } else {
      navigate(ROUTES.ADMIN.USERS.LIST, statusMessage)
    }
  }, [t, hasRoles, navigate, orgID])
  const handleCancelEdit = useCallback(() => {
    if (addMode) {
      handleNavigation()
    } else {
      setIsEditMode(false)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    }
  }, [addMode, handleNavigation])

  const handleSaveSuccess = useCallback(() => {
    if (addMode) {
      handleNavigation()
    } else {
      alertRef.current?.triggerAlert({
        message: t('admin:editSuccessMessage'),
        severity: 'success'
      })
      setIsEditMode(false)
      refetch()
      window.scrollTo({ top: 0, behavior: 'smooth' })
    }
  }, [addMode, handleNavigation, refetch, t])

  useEffect(() => {
    if (isError) {
      alertRef.current?.triggerAlert({
        message:
          (error as Error & { response?: { data?: { detail?: string } } })
            .response?.data?.detail || error.message,
        severity: 'error'
      })
    }
  }, [isError, error])

  if (isError) {
    return (
      <>
        <BCAlert2 ref={alertRef} data-test="alert-box" delay={10000} />
      </>
    )
  }

  if (isLoading) return <Loading />

  return (
    <>
      <FloatingAlert ref={alertRef} data-test="alert-box" />
      <BCBox
        sx={{
          width: '100%',
          maxWidth: {
            xs: '100%',
            md: isEditMode ? '100%' : '50%'
          }
        }}
      >
        <BCWidgetCard
          id="user-card"
          title={
            isEditMode
              ? userID
                ? `Edit user ${orgID ? 'to ' + orgName : ''}`
                : 'Add user'
              : t('admin:userDetails')
          }
          color="nav"
          editButton={
            canEdit && !isEditMode
              ? {
                  text: t('admin:editBtn'),
                  onClick: handleEditClick,
                  id: 'edit-user-button'
                }
              : null
          }
          content={
            isEditMode ? (
              <AddEditUser
                // A save error belongs to one user, so start over for another.
                key={userID}
                handleSaveSuccess={handleSaveSuccess}
                handleCancelEdit={handleCancelEdit}
                userType={userType}
              />
            ) : (
              <UserProfile data={data!} />
            )
          }
        />
      </BCBox>
      {!addMode && (
        <Role roles={[roles.administrator, roles.manage_users]}>
          <BCTypography variant="h5" color="primary" mb={1}>
            {t('admin:UserActivity')}
          </BCTypography>
          <BCBox sx={{ overflowX: 'auto' }}>
            <BCGridViewer<AdminActivityGridRow>
              gridRef={gridRef}
              gridKey={gridKey}
              columnDefs={userActivityColDefs}
              queryData={queryData}
              dataKey="activities"
              paginationOptions={paginationOptions}
              onPaginationChange={setPaginationOptions}
              getRowId={getRowId}
              gridOptions={gridOptions}
              enableCopyButton={false}
              defaultColDef={defaultColDef}
            />
          </BCBox>
        </Role>
      )}
    </>
  )
}

export default UserDetailsCard
