import type { AdminGridResponse } from './adminTypes'
import type { AgGridReact } from 'ag-grid-react'
import type { BCPaginationOptions } from '@/components/BCDataGrid/types'
import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import { useTranslation } from 'react-i18next'
import { useCallback, useRef, useState } from 'react'
import {
  userLoginHistoryColDefs,
  defaultSortModel,
  type AdminUserLoginHistoryGridRow
} from '@/views/Admin/AdminMenu/components/_schema'
import { useGetUserLoginHistory } from '@/hooks/useUser'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import '@/constants/schedules'

const initialPaginationOptions = {
  page: 1,
  size: 10,
  sortOrders: defaultSortModel,
  filters: []
}

export const UserLoginHistory = () => {
  const { t } = useTranslation(['common', 'admin'])
  const gridRef = useRef<AgGridReact<AdminUserLoginHistoryGridRow> | null>(null)

  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(initialPaginationOptions)
  const queryOptions = { cacheTime: 0, staleTime: 0 }
  const query = useGetUserLoginHistory<
    AdminGridResponse<AdminUserLoginHistoryGridRow>
  >(paginationOptions, queryOptions)
  const queryData = query

  const getRowId = useCallback(
    (params: { data: AdminUserLoginHistoryGridRow }) => {
      return params.data.userLoginHistoryId.toString()
    },
    []
  )

  return (
    <BCBox>
      <BCTypography variant="h5" color="primary" mb={2}>
        {t('admin:UserLoginHistory')}
      </BCTypography>
      <BCBox component="div" sx={{ height: '100%', width: '100%' }}>
        <BCGridViewer<AdminUserLoginHistoryGridRow>
          gridRef={gridRef}
          gridKey="user-login-history-grid"
          columnDefs={userLoginHistoryColDefs(t)}
          queryData={queryData}
          dataKey="histories"
          getRowId={getRowId}
          overlayNoRowsTemplate={t('admin:historiesNotFound')}
          autoSizeStrategy={{
            defaultMinWidth: 50,
            defaultMaxWidth: 600,
            type: 'fitGridWidth'
          }}
          paginationOptions={paginationOptions}
          onPaginationChange={(newPagination) =>
            setPaginationOptions((prev) => ({
              ...prev,
              ...newPagination
            }))
          }
        />
      </BCBox>
    </BCBox>
  )
}
