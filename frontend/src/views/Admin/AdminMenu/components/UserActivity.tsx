import type { AdminGridResponse } from './adminTypes'
import type { AgGridReact } from 'ag-grid-react'
import type { BCPaginationOptions } from '@/components/BCDataGrid/types'
import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import { useTranslation } from 'react-i18next'
import { useCallback, useMemo, useRef, useState } from 'react'
import {
  userActivityColDefs,
  defaultSortModel,
  type AdminActivityGridRow
} from '@/views/Admin/AdminMenu/components/_schema'
import { useGetUserActivities } from '@/hooks/useUser'
import { LinkRenderer } from '@/utils/grid/cellRenderers'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import '@/constants/schedules'
import ROUTES, { buildPath } from '@/routes/routes.js'

const initialPaginationOptions = {
  page: 1,
  size: 10,
  sortOrders: defaultSortModel,
  filters: []
}

export const UserActivity = () => {
  const { t } = useTranslation(['common', 'admin'])
  const gridRef = useRef<
    (AgGridReact<AdminActivityGridRow> & { clearFilters?: () => void }) | null
  >(null)

  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(initialPaginationOptions)

  const queryOptions = { cacheTime: 0, staleTime: 0 }
  const query = useGetUserActivities<AdminGridResponse<AdminActivityGridRow>>(
    paginationOptions,
    queryOptions
  )
  const queryData = query

  const getRowId = useCallback((params: { data: AdminActivityGridRow }) => {
    return `${params.data.actionTaken}-${params.data.transactionType}-${params.data.transactionId}`
  }, [])

  const defaultColDef = useMemo(
    () => ({
      cellRenderer: LinkRenderer,
      cellRendererParams: {
        isAbsolute: true,
        url: (data: {
          data: {
            transactionType: string
            transactionId: number
            compliancePeriod: string
          }
        }) => {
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

  const handleClearFilters = useCallback(() => {
    setPaginationOptions({ ...initialPaginationOptions })

    try {
      sessionStorage.removeItem('all-user-activities-grid-filter')
      sessionStorage.removeItem('all-user-activities-grid-column')
    } catch {
      // no-op if sessionStorage is unavailable
    }

    gridRef?.current?.clearFilters?.()
  }, [])

  return (
    <BCBox>
      <BCTypography variant="h5" color="primary" mb={2}>
        {t('admin:UserActivity')}
      </BCTypography>
      <BCBox component="div" sx={{ height: '100%', width: '100%' }}>
        <BCGridViewer<AdminActivityGridRow>
          gridRef={gridRef}
          gridKey="all-user-activities-grid"
          columnDefs={userActivityColDefs}
          queryData={queryData}
          dataKey="activities"
          getRowId={getRowId}
          overlayNoRowsTemplate={t('admin:activitiesNotFound')}
          defaultColDef={defaultColDef}
          paginationOptions={paginationOptions}
          onPaginationChange={(newPagination) =>
            setPaginationOptions((prev) => ({
              ...prev,
              ...newPagination
            }))
          }
          onClearFilters={handleClearFilters}
        />
      </BCBox>
    </BCBox>
  )
}
