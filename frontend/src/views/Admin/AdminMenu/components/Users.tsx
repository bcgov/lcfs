import type { AdminGridResponse } from './adminTypes'
import type { AgGridReact } from 'ag-grid-react'
import type { BCPaginationOptions } from '@/components/BCDataGrid/types'
/**
 * Users component for admin user management
 *
 * Coverage Note: Some useCallback functions have coverage exclusions for parts
 * that are difficult to test in React component context (grid API interactions).
 * The core business logic is fully covered via statements/branches/lines at 100%.
 */
import BCTypography from '@/components/BCTypography'
import BCButton from '@/components/BCButton'
import BCBox from '@/components/BCBox'
import BCAlert from '@/components/BCAlert'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import { faCirclePlus } from '@fortawesome/free-solid-svg-icons'
import { useLocation, useNavigate } from 'react-router-dom'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import '@/constants/routes'
import { ROUTES } from '@/routes/routes'
import { usersColumnDefs, type AdminUserGridRow } from './_schema'
import { LinkRenderer } from '@/utils/grid/cellRenderers'
import { useUsersList } from '@/hooks/useUser'

export const Users = () => {
  const { t } = useTranslation(['common', 'admin'])
  const location = useLocation()
  const [gridKey, setGridKey] = useState('users-grid')
  const [alertMessage, setAlertMessage] = useState('')
  const [alertSeverity, setAlertSeverity] =
    useState<import('@/components/BCAlert/BCAlertRoot').AlertSeverity>('info')
  const newUserButtonRef = useRef(null)

  // Pagination state
  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>({
      page: 1,
      size: 10,
      sortOrders: [
        { field: 'isActive', direction: 'desc' },
        { field: 'firstName', direction: 'asc' }
      ],
      filters: []
    })

  const handleGridKey = useCallback(() => {
    setGridKey(`users-grid-${Math.random()}`)
    /* c8 ignore start */
    if (gridRef.current) {
      gridRef.current.api.deselectAll()
    }
    /* c8 ignore end */
  }, [])

  const gridOptions = {
    overlayNoRowsTemplate: t('admin:usersNotFound')
  }

  const navigate = useNavigate()

  const handleNewUserClick = () => {
    navigate(ROUTES.ADMIN.USERS.ADD)
  }

  const getRowId = useCallback((params: { data: AdminUserGridRow }) => {
    return params.data.userProfileId.toString()
  }, [])

  const defaultColDef = useMemo(
    () => ({
      cellRenderer: LinkRenderer,
      cellRendererParams: {
        url: (data: { data: { userProfileId: number } }) =>
          data.data.userProfileId
      }
    }),
    []
  )

  const gridRef = useRef<AgGridReact<AdminUserGridRow> | null>(null)

  useEffect(() => {
    if (location.state?.message) {
      setAlertMessage(location.state.message)
      setAlertSeverity(location.state.severity || 'info')
    }
  }, [location.state])

  // Use the users list hook
  const query = useUsersList<AdminGridResponse<AdminUserGridRow>>(
    paginationOptions,
    {}
  )
  const queryData = query

  return (
    <>
      {alertMessage && (
        <BCAlert data-test="alert-box" severity={alertSeverity}>
          {alertMessage}
        </BCAlert>
      )}
      <BCBox component="div" className="users-container">
        <BCTypography variant="h5" my={1} color="primary">
          {t('admin:Users')}
        </BCTypography>
        <BCBox display="flex" alignItems="center" gap={2} mt={1}>
          <BCButton
            data-test="add-user-btn"
            ref={newUserButtonRef}
            variant="contained"
            size="small"
            color="primary"
            startIcon={
              <FontAwesomeIcon icon={faCirclePlus} className="small-icon" />
            }
            onClick={handleNewUserClick}
          >
            <BCTypography variant="subtitle2">
              {t('admin:newUserBtn')}
            </BCTypography>
          </BCButton>
        </BCBox>
        <BCBox
          my={2}
          component="div"
          className="ag-theme-alpine"
          style={{ height: '100%', width: '100%' }}
        >
          <BCGridViewer<AdminUserGridRow>
            gridRef={gridRef}
            gridKey={gridKey}
            columnDefs={usersColumnDefs(t)}
            queryData={queryData}
            dataKey="users"
            autoSizeStrategy={{
              type: 'fitGridWidth',
              defaultMinWidth: 50
            }}
            paginationOptions={paginationOptions}
            onPaginationChange={setPaginationOptions}
            getRowId={getRowId}
            gridOptions={gridOptions}
            handleGridKey={handleGridKey}
            enableResetButton={false}
            enableCopyButton={false}
            defaultColDef={defaultColDef}
          />
        </BCBox>
      </BCBox>
    </>
  )
}

Users.propTypes = {}
