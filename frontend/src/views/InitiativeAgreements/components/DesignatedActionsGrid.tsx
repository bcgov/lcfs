import type { AgGridReact } from 'ag-grid-react'
import { useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'

import BCBox from '@/components/BCBox'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import type {
  BCGridRow,
  BCPaginationOptions,
  BCGridQueryData,
  BCGridViewerProps
} from '@/components/BCDataGrid/types'
import { LinkRenderer } from '@/utils/grid/cellRenderers.jsx'
import {
  useDesignatedActions,
  type DesignatedActionGridRow
} from '@/hooks/useInitiativeAgreements'
import { getSessionPagination } from '@/utils/grid/sessionGridCache'
import { designatedActionColDefs } from '../_schema'

export const ACTIONS_GRID_KEY = 'designated-actions-grid'

const initialPaginationOptions = {
  page: 1,
  size: 10,
  sortOrders: [],
  filters: []
}

interface DesignatedActionsGridProps {
  initiativeAgreementId: number | string
}

// AG Grid of an agreement's designated actions (#4896). Rows navigate to
// the designated action detail route (#4840 builds the page itself).
export const DesignatedActionsGrid = ({
  initiativeAgreementId
}: DesignatedActionsGridProps) => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const gridRef = useRef<AgGridReact<BCGridRow> | null>(null)
  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(() =>
      getSessionPagination(ACTIONS_GRID_KEY, initialPaginationOptions)
    )

  const actionQuery = useDesignatedActions(
    initiativeAgreementId,
    paginationOptions
  )
  const queryData: BCGridQueryData<DesignatedActionGridRow> = {
    data: actionQuery.data,
    error: actionQuery.error,
    isError: actionQuery.isError,
    isLoading: actionQuery.isLoading
  }

  const columnDefs = useMemo<BCGridViewerProps['columnDefs']>(() => {
    const definitions = designatedActionColDefs(
      t,
      typeof initiativeAgreementId === 'number' ? initiativeAgreementId : null
    )
    if (typeof initiativeAgreementId !== 'string') return definitions

    return definitions.map((definition) =>
      definition.colId === 'actionNumber'
        ? {
            ...definition,
            valueGetter: (params) =>
              `DA${params.data?.actionNumber}-IA${initiativeAgreementId}`
          }
        : definition
    )
  }, [t, initiativeAgreementId])

  const getRowId: NonNullable<BCGridViewerProps['getRowId']> = (params) => {
    const row = params.data as DesignatedActionGridRow
    return row.designatedActionId.toString()
  }

  const defaultColDef = useMemo<BCGridViewerProps['defaultColDef']>(
    () => ({
      cellRenderer: LinkRenderer,
      cellRendererParams: {
        // Relative to the agreement detail route.
        url: (params: { data: unknown }) => {
          const row = params.data as DesignatedActionGridRow
          return `designated-actions/${row.designatedActionId}`
        }
      }
    }),
    []
  )

  return (
    <BCBox component="div" sx={{ height: '100%', width: '100%' }}>
      <BCGridViewer
        gridRef={gridRef}
        gridKey={ACTIONS_GRID_KEY}
        columnDefs={columnDefs}
        getRowId={getRowId}
        overlayNoRowsTemplate={t('initiativeAgreement:actions.noActionsFound')}
        defaultColDef={defaultColDef}
        queryData={queryData}
        dataKey="designatedActions"
        paginationOptions={paginationOptions}
        persistForLoginSession
        onPaginationChange={(newPagination: BCPaginationOptions) =>
          setPaginationOptions((prev) => ({
            ...prev,
            ...newPagination
          }))
        }
      />
    </BCBox>
  )
}

export default DesignatedActionsGrid
