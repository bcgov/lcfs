import type { AdminGridResponse } from './adminTypes'
import type { AgGridReact } from 'ag-grid-react'
import type { BCPaginationOptions } from '@/components/BCDataGrid/types'
import { useCallback, useMemo, useRef, useState } from 'react'
import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import { useTranslation } from 'react-i18next'
import {
  auditLogColDefs,
  defaultAuditLogSortModel,
  type AdminAuditLogGridRow
} from './_schema'
import { LinkRenderer } from '@/utils/grid/cellRenderers'
import '@/constants/schedules'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { useAuditLogs } from '@/hooks/useAuditLog.js'

const initialPaginationOptions = {
  page: 1,
  size: 10,
  sortOrders: defaultAuditLogSortModel,
  filters: []
}

export const AuditLog = () => {
  const { t } = useTranslation(['common', 'admin'])
  const gridRef = useRef<AgGridReact<AdminAuditLogGridRow> | null>(null)

  const gridOptions = {
    overlayNoRowsTemplate: t('admin:auditLogsNotFound'),
    suppressHeaderMenuButton: false,
    paginationPageSize: 20
  }

  const getRowId = useCallback((params: { data: AdminAuditLogGridRow }) => {
    return params.data.auditLogId.toString()
  }, [])

  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(initialPaginationOptions)

  const queryOptions = { cacheTime: 0, staleTime: 0 }
  const query = useAuditLogs<AdminGridResponse<AdminAuditLogGridRow>>(
    paginationOptions,
    queryOptions
  )
  const queryData = query

  const defaultColDef = useMemo(
    () => ({
      cellRenderer: LinkRenderer,
      cellRendererParams: {
        url: (data: { data: AdminAuditLogGridRow }) => data.data.auditLogId
      }
    }),
    []
  )

  return (
    <BCBox>
      <BCTypography variant="h5" color="primary" mb={2}>
        {t('admin:AuditLog')}
      </BCTypography>
      <BCGridViewer<AdminAuditLogGridRow>
        gridRef={gridRef}
        queryData={queryData}
        dataKey="auditLogs"
        columnDefs={auditLogColDefs(t)}
        gridKey="audit-log-grid"
        getRowId={getRowId}
        gridOptions={gridOptions}
        defaultSortModel={defaultAuditLogSortModel}
        enableCopyButton={false}
        enableExportButton={true}
        exportName="AuditLog"
        autoSizeStrategy={{
          type: 'fitGridWidth',
          defaultMinWidth: 50,
          defaultMaxWidth: 600
        }}
        defaultColDef={defaultColDef}
        paginationOptions={paginationOptions}
        onPaginationChange={(newPagination) =>
          setPaginationOptions((prev) => ({
            ...prev,
            ...newPagination
          }))
        }
      />
    </BCBox>
  )
}
