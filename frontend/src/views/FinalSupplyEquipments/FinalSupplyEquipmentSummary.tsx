import BCBox from '@/components/BCBox'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { LinkRenderer } from '@/utils/grid/cellRenderers'
import Grid2 from '@mui/material/Grid2'
import { useCallback, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useParams } from 'react-router-dom'
import { COMPLIANCE_REPORT_STATUSES } from '@/constants/statuses'
import { finalSupplyEquipmentSummaryColDefs } from '@/views/FinalSupplyEquipments/_schema'
import { defaultInitialPagination } from '@/constants/schedules'
import GeoMapping from './GeoMapping'
import FormControlLabel from '@mui/material/FormControlLabel'
import Switch from '@mui/material/Switch'
import { useGetFSEReportingList } from '@/hooks/useFinalSupplyEquipment'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { govRoles, roles } from '@/constants/roles'
import { ComplianceUnitsTotal } from '@/views/ComplianceReports/components/ComplianceUnitsTotal'
import type { AgGridReact } from 'ag-grid-react'
import type {
  BCGridRow,
  BCPaginationOptions,
  BCGridQueryData
} from '@/components/BCDataGrid/types'
import type { GetRowIdParams, GridOptions, ColDef } from 'ag-grid-community'
import type { FinalSupplyEquipmentRow } from '@/hooks/useFinalSupplyEquipment'

interface FinalSupplyEquipmentSummaryProps {
  status: string
  organizationId?: number | string | null
}

export const FinalSupplyEquipmentSummary = ({
  status,
  organizationId
}: FinalSupplyEquipmentSummaryProps) => {
  const [showMap, setShowMap] = useState(false)
  const { complianceReportId } = useParams()
  const { hasAnyRole } = useCurrentUser()
  const isIDIR = hasAnyRole(...govRoles)

  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(() => ({ ...defaultInitialPagination }))
  const queryData = useGetFSEReportingList(
    complianceReportId,
    paginationOptions,
    {},
    organizationId,
    'summary',
    // A Draft shows its own saved rows, as its FSE reporting page does.
    // vw_fse_base holds only the latest submitted version of each report.
    status === COMPLIANCE_REPORT_STATUSES.DRAFT ? undefined : 'vw_fse_base'
  )
  const { data: fseData } = queryData
  const canEditReporting = hasAnyRole(roles.compliance_reporting, roles.analyst)

  const gridQueryData: BCGridQueryData<BCGridRow> = {
    data: fseData,
    error: queryData.error,
    isError: queryData.isError,
    isLoading: queryData.isLoading
  }

  const gridRef = useRef<AgGridReact<BCGridRow> | null>(null)
  const { t } = useTranslation(['common', 'finalSupplyEquipment'])

  const gridOptions = useMemo<GridOptions<BCGridRow>>(
    () => ({
      overlayNoRowsTemplate: t(
        'finalSupplyEquipment:noFinalSupplyEquipmentsFound'
      ),
      autoSizeStrategy: {
        type: 'fitCellContents',
        defaultMinWidth: 50,
        defaultMaxWidth: 600
      },
      enableCellTextSelection: true,
      ensureDomOrder: true
    }),
    [t]
  )
  const defaultColDef = useMemo<ColDef<BCGridRow>>(
    () => ({
      floatingFilter: true,
      filter: false,
      cellRenderer:
        status === COMPLIANCE_REPORT_STATUSES.DRAFT && canEditReporting
          ? LinkRenderer
          : undefined,
      cellRendererParams: {
        url: () => 'fse-reporting'
      }
    }),
    [canEditReporting, status]
  )
  const columns = useMemo(() => {
    return finalSupplyEquipmentSummaryColDefs(t, status, isIDIR)
  }, [t, status, isIDIR])
  const getRowId = (params: GetRowIdParams<FinalSupplyEquipmentRow>) => {
    return String(params.data.chargingEquipmentId)
  }
  const handlePaginationChange = useCallback(
    (newPaginationOptions: BCPaginationOptions) => {
      setPaginationOptions(newPaginationOptions)
    },
    []
  )

  return (
    <Grid2
      className="final-supply-equipment-container"
      data-test="fse-summary-container"
      mx={-1}
    >
      <BCBox component="div" sx={{ height: '100%', width: '100%' }}>
        {fseData?.totalKwhUsage !== undefined &&
          fseData?.totalKwhUsage !== null && (
            <ComplianceUnitsTotal
              label={t('finalSupplyEquipment:totalKwhUsage')}
              value={fseData.totalKwhUsage}
              dataTest="fse-total-kwh-usage"
            />
          )}
        <BCGridViewer
          gridKey="final-supply-equipments"
          gridRef={gridRef}
          columnDefs={columns}
          queryData={gridQueryData}
          dataKey="finalSupplyEquipments"
          getRowId={getRowId}
          gridOptions={gridOptions}
          enableCopyButton={false}
          defaultColDef={defaultColDef}
          suppressPagination={(fseData?.pagination?.total || 0) <= 10}
          paginationOptions={paginationOptions}
          onPaginationChange={handlePaginationChange}
          enablePageCaching={false}
        />
      </BCBox>
      <>
        {/* Toggle Map Switch */}
        <FormControlLabel
          control={
            <Switch
              sx={{ mt: -1 }}
              checked={showMap}
              onChange={() => setShowMap(!showMap)}
            />
          }
          label={showMap ? 'Hide Map' : 'Show Map'}
          sx={{ mt: 2 }}
        />

        {/* Conditional Rendering of MapComponent */}
        {showMap && (
          <GeoMapping complianceReportId={complianceReportId} data={fseData} />
        )}
      </>
    </Grid2>
  )
}

FinalSupplyEquipmentSummary.displayName = 'FinalSupplyEquipmentSummary'
