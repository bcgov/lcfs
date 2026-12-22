import { useCallback, useMemo, useRef, useState } from 'react'
import type {
  CellClickedEvent,
  GridApi,
  GridReadyEvent,
  RowClassParams,
  RowClickedEvent,
  SelectionChangedEvent,
  IRowNode
} from 'ag-grid-community'
import type { UseMutationResult } from '@tanstack/react-query'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import type {
  BCGridQueryData,
  BCGridRow,
  BCPaginationOptions
} from '@/components/BCDataGrid/types'
import type { AgGridReact } from 'ag-grid-react'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import Grid from '@mui/material/Grid'
import Stack from '@mui/material/Stack'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import { faSquareCheck } from '@fortawesome/free-solid-svg-icons'
import BCButton from '@/components/BCButton'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { ClearFiltersButton } from '@/components/ClearFiltersButton'
import { columnDefs, routesMapping, defaultSortModel } from './_schema'
import {
  useDeleteNotificationMessages,
  useGetNotificationMessages,
  useMarkNotificationAsRead
} from '@/hooks/useNotifications'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import '@/constants/schedules'

const initialPaginationOptions = {
  page: 1,
  size: 10,
  sortOrders: defaultSortModel,
  filters: []
}

type NotificationGridRow = BCGridRow & {
  notificationMessageId: number | string
  type: string
  message: string
  isRead?: boolean
}
type NotificationMutationPayload = {
  applyToAll?: boolean
  notification_ids?: Array<number | string>
  length?: number
}
type RouteMessage = {
  id: string
  service?: string
  compliancePeriod?: string
  linkPath?: string
}

export const Notifications = () => {
  const gridRef = useRef<
    (AgGridReact<BCGridRow> & { clearFilters?: () => void }) | null
  >(null)
  const alertRef = useRef<FloatingAlertHandle | null>(null)
  const [gridApi, setGridApi] = useState<GridApi<BCGridRow> | null>(null)
  const [isAllSelected, setIsAllSelected] = useState(false)
  const [selectedRowCount, setSelectedRowCount] = useState(0)

  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(initialPaginationOptions)

  const { t } = useTranslation(['notifications'])
  const navigate = useNavigate()
  const { data: currentUser } = useCurrentUser()
  const { refetch } = useGetNotificationMessages()
  const markAsReadMutation = useMarkNotificationAsRead()
  const deleteMutation = useDeleteNotificationMessages()

  const notificationQuery = useGetNotificationMessages(paginationOptions, {
    gcTime: 0,
    staleTime: 0
  })
  const queryData: BCGridQueryData<BCGridRow> = {
    data: notificationQuery.data
      ? {
          notifications: notificationQuery.data.notifications,
          pagination: notificationQuery.data.pagination
        }
      : null,
    error: notificationQuery.error,
    isError: notificationQuery.isError,
    isLoading: notificationQuery.isLoading
  }

  // row class rules for unread messages
  const rowClassRules = useMemo(
    () => ({
      'unread-row': (params: RowClassParams<BCGridRow>) => !params.data?.isRead
    }),
    []
  )
  const selectionColumnDef = useMemo(() => {
    return {
      sortable: false,
      resizable: false,
      suppressHeaderMenuButton: true,
      headerTooltip: 'Checkboxes indicate selection'
    }
  }, [])
  const rowSelection = useMemo(() => {
    return {
      mode: 'multiRow' as const
    }
  }, [])

  // Consolidated mutation handler
  const handleMutation = useCallback(
    (
      mutation: UseMutationResult<unknown, Error, unknown, unknown>,
      selectedNotifications: NotificationMutationPayload,
      successMessage?: string,
      errorMessage?: string
    ) => {
      if (selectedNotifications.length === 0) {
        alertRef.current?.triggerAlert({
          message: t('notifications:noNotificationsSelectedText'),
          severity: 'warning'
        })
        return
      }
      mutation.mutate(selectedNotifications, {
        onSuccess: () => {
          // oxlint-disable-next-line chai-friendly/no-unused-expressions
          successMessage &&
            alertRef.current?.triggerAlert({
              message: t(successMessage),
              severity: 'success'
            })
          refetch()
        },
        onError: (error: Error) => {
          alertRef.current?.triggerAlert({
            message: t(errorMessage as string, { error: error.message }),
            severity: 'error'
          })
        }
      })
    },
    [t, refetch]
  )

  const onGridReady = useCallback((params: GridReadyEvent<BCGridRow>) => {
    setGridApi(params.api)
  }, [])

  // Toggle selection for visible rows
  const toggleSelectVisibleRows = useCallback(() => {
    if (!gridApi) return
    gridApi.forEachNodeAfterFilterAndSort((node) => {
      node.setSelected(!isAllSelected)
    })
    setIsAllSelected(!isAllSelected)
  }, [gridApi, isAllSelected])

  // event handlers for delete, markAsRead, and row-level deletes
  const handleMarkAsRead = useCallback(() => {
    if (!gridApi) return
    const payload = isAllSelected
      ? { applyToAll: true }
      : {
          notification_ids: gridApi
            .getSelectedNodes()
            .map((n) => (n.data as NotificationGridRow).notificationMessageId)
        }
    handleMutation(
      markAsReadMutation,
      payload,
      'notifications:markAsReadSuccessText',
      'notifications:markAsReadErrorText'
    )
  }, [gridApi, isAllSelected, handleMutation, markAsReadMutation])

  const handleDelete = useCallback(() => {
    if (!gridApi) return
    const payload = isAllSelected
      ? { applyToAll: true }
      : {
          notification_ids: gridApi
            .getSelectedNodes()
            .map((n) => (n.data as NotificationGridRow).notificationMessageId)
        }
    handleMutation(
      deleteMutation,
      payload,
      'notifications:deleteSuccessText',
      'notifications:deleteErrorText'
    )
  }, [gridApi, isAllSelected, handleMutation, deleteMutation])

  const handleRowClicked = useCallback(
    (params: RowClickedEvent<BCGridRow>) => {
      const row = params.data as NotificationGridRow
      const { id, service, compliancePeriod, linkPath } = JSON.parse(
        row.message
      ) as RouteMessage
      // Select the appropriate route based on the notification type
      // For fuel codes, use the notification type since they don't have a service field
      const serviceKey = service || row.type
      // Mention links, and the EOC information request notices (#5545), are
      // resolved alongside their email links on the server, including the
      // parent agreement needed to open a designated action.
      const routeTemplate = linkPath
        ? linkPath
        : routesMapping(currentUser)[serviceKey]

      const action = (params.event?.target as HTMLElement | null)?.dataset
        .action
      if (routeTemplate && action !== 'delete') {
        navigate(
          // replace any matching query params by chaining these replace methods
          routeTemplate
            .replace(':transactionId', id)
            .replace(':transferId', id)
            .replace(':compliancePeriod', String(compliancePeriod))
            .replace(':complianceReportId', id)
            .replace(':ciApplicationId', id)
            .replace(':fuelCodeID', id)
        )
        handleMutation(markAsReadMutation, {
          notification_ids: [row.notificationMessageId]
        })
      }
    },
    [currentUser, navigate, markAsReadMutation, handleMutation]
  )

  const onCellClicked = useCallback(
    (params: CellClickedEvent<BCGridRow>) => {
      if (
        params.column.getColId() === 'action' &&
        (params.event?.target as HTMLElement | null)?.dataset.action
      ) {
        handleMutation(
          deleteMutation,
          {
            notification_ids: [
              (params.data as NotificationGridRow).notificationMessageId
            ]
          },
          'notifications:deleteSuccessText',
          'notifications:deleteErrorText'
        )
      }
    },
    [handleMutation, deleteMutation]
  )

  const onSelectionChanged = useCallback(
    (params: SelectionChangedEvent<BCGridRow>) => {
      const { api } = params
      const visibleRows: IRowNode<BCGridRow>[] = []
      api.forEachNodeAfterFilterAndSort((node) => {
        visibleRows.push(node)
      })
      const selectedRows = visibleRows.filter((node) => node.isSelected())
      setSelectedRowCount(selectedRows.length)
      setIsAllSelected(
        visibleRows.length > 0 && visibleRows.length === selectedRows.length
      )
    },
    []
  )

  const handleClearFilters = () => {
    setPaginationOptions(initialPaginationOptions)
    if (gridRef && gridRef.current) {
      gridRef.current.clearFilters?.()
    }
  }

  return (
    <Grid>
      <Stack direction="row" spacing={1} component="div" mb={2}>
        <BCButton
          data-test="select-all"
          variant={isAllSelected ? 'outlined' : 'contained'}
          color="primary"
          startIcon={
            <FontAwesomeIcon
              icon={faSquareCheck}
              className="small-icon fa-regular"
            />
          }
          onClick={toggleSelectVisibleRows}
        >
          {isAllSelected
            ? t('notifications:buttonStack.unselectAll')
            : t('notifications:buttonStack.selectAll')}
        </BCButton>
        <BCButton
          data-test="mark-as-read"
          variant="contained"
          color="primary"
          onClick={handleMarkAsRead}
          disabled={selectedRowCount === 0}
        >
          {t('notifications:buttonStack.markAsRead')}
        </BCButton>
        <BCButton
          data-test="mark-as-unread"
          variant="outlined"
          color="error"
          onClick={handleDelete}
          disabled={selectedRowCount === 0}
        >
          {t('notifications:buttonStack.deleteSelected')}
        </BCButton>
        <ClearFiltersButton onClick={handleClearFilters} />
      </Stack>
      <BCGridViewer
        gridKey="notifications-grid"
        onGridReady={onGridReady}
        gridRef={gridRef}
        alertRef={alertRef}
        columnDefs={columnDefs(t, currentUser)}
        queryData={queryData}
        dataKey="notifications"
        overlayNoRowsTemplate={t('notifications:noNotificationsFound')}
        autoSizeStrategy={{
          type: 'fitGridWidth',
          defaultMinWidth: 50,
          defaultMaxWidth: 600
        }}
        rowSelection={rowSelection}
        rowClassRules={rowClassRules}
        onCellClicked={onCellClicked}
        selectionColumnDef={selectionColumnDef}
        onSelectionChanged={onSelectionChanged}
        onRowClicked={handleRowClicked}
        paginationOptions={paginationOptions}
        onPaginationChange={(newPagination) =>
          setPaginationOptions((prev) => ({
            ...prev,
            ...newPagination
          }))
        }
      />
    </Grid>
  )
}
