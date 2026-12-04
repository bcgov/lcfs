import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { MouseEvent } from 'react'
import BCTypography from '@/components/BCTypography'
import Grid2 from '@mui/material/Grid2'
import { useTranslation } from 'react-i18next'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import BCBox from '@/components/BCBox'
import { BCGridEditor } from '@/components/BCDataGrid/BCGridEditor'
import { defaultColDef, finalSupplyEquipmentColDefs } from './_schema'
import {
  useFinalSupplyEquipmentOptions,
  useGetFinalSupplyEquipments,
  useSaveFinalSupplyEquipment,
  useImportFinalSupplyEquipment,
  useGetFinalSupplyEquipmentImportJobStatus
} from '@/hooks/useFinalSupplyEquipment'
import { v4 as uuid } from 'uuid'
import { ROUTES, buildPath } from '@/routes/routes'
import { handleScheduleDelete, handleScheduleSave } from '@/utils/schedules'
import { isArrayEmpty } from '@/utils/array'
import { useApiService } from '@/services/useApiService'
import { apiRoutes } from '@/constants/routes/index'
import BCButton from '@/components/BCButton'
import Menu from '@mui/material/Menu'
import MenuItem from '@mui/material/MenuItem'
import { faCaretDown } from '@fortawesome/free-solid-svg-icons'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import ImportDialog from '@/components/ImportDialog'

import { FEATURE_FLAGS, isFeatureEnabled } from '@/constants/config'
import { useComplianceReportWithCache } from '@/hooks/useComplianceReports'
import {
  getCurrentQuarter,
  getQuarterDateRange
} from '@/utils/dateQuarterUtils'
import type { AgGridReact } from 'ag-grid-react'
import type {
  ColDef,
  FirstDataRenderedEvent,
  GridOptions
} from 'ag-grid-community'
import type {
  BCGridEditContext,
  BCGridRow
} from '@/components/BCDataGrid/types'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import type { GridWarnings } from '@/types/schema'
import type {
  ScheduleRow,
  ScheduleGridParams,
  ScheduleGridApi
} from '@/utils/schedules'
import type { RowDataTransaction } from 'ag-grid-community'

type FSEGridRow = ScheduleRow & {
  id?: string | number
  chargingEquipmentId?: string | number
  chargingEquipmentVersion?: number
  complianceReportId?: number | string | null
  supplyFromDate?: string | null
  supplyToDate?: string | null
  organizationName?: string
}

type FSEGridAlertHandle = FloatingAlertHandle & {
  clearAlert?: () => void
}

const getFSEGridRow = (row: BCGridRow | undefined): FSEGridRow | undefined => {
  if (!row) return undefined
  const equipmentId = row.chargingEquipmentId
  const equipmentVersion = row.chargingEquipmentVersion
  const id = row.id
  if (typeof id === 'string' || typeof id === 'number') {
    return { ...row, id }
  }
  if (typeof equipmentId === 'string' || typeof equipmentId === 'number') {
    return {
      ...row,
      id: `${equipmentId}-${String(equipmentVersion ?? '')}`
    }
  }
  return undefined
}

const createScheduleParams = (
  context: BCGridEditContext<BCGridRow>
): ScheduleGridParams<FSEGridRow> | undefined => {
  const currentRow = getFSEGridRow(context.node.data)
  if (!currentRow) return undefined

  const api: ScheduleGridApi<FSEGridRow> = {
    applyTransaction: (transaction) =>
      context.api.applyTransaction(transaction),
    forEachNode: (callback) =>
      context.api.forEachNode((node) => {
        const row = getFSEGridRow(node.data)
        if (!row) return
        callback({
          data: row,
          rowIndex: node.rowIndex,
          updateData: (data) => node.updateData(data)
        })
      }),
    isRowDataEmpty: () => context.api.getDisplayedRowCount() === 0,
    startEditingCell: (params) =>
      context.api.startEditingCell({
        rowIndex: params.rowIndex ?? 0,
        colKey: params.colKey
      })
  }

  const saveParams: ScheduleGridParams<FSEGridRow> = {
    node: {
      data: currentRow,
      rowIndex: context.node.rowIndex,
      updateData: (data) => context.node.updateData(data)
    },
    api
  }
  return saveParams
}

/*
 * @deprecated - Final Supply Equipment schedule is deprecated and will be removed in a future release.
 * Please do not add any new features or make changes to this file without approval from the BC Gov team.
 */
export const AddEditFinalSupplyEquipments = () => {
  const [rowData, setRowData] = useState<FSEGridRow[]>([])
  const gridRef = useRef<AgGridReact<BCGridRow> | null>(null)
  const [errors, setErrors] = useState<Record<string, string | string[]>>({})
  const [warnings, setWarnings] = useState<GridWarnings>({})
  const [columnDefs, setColumnDefs] = useState<ColDef<BCGridRow>[]>([])
  const [isGridReady, setGridReady] = useState(false)
  const [isDownloading, setIsDownloading] = useState(false)
  const [isImportDialogOpen, setIsImportDialogOpen] = useState(false)
  const [isOverwrite, setIsOverwrite] = useState(false)
  const [hideOverwrite, setHideOverwrite] = useState(false)
  const apiService = useApiService()

  const alertRef = useRef<FSEGridAlertHandle | null>(null)
  const location = useLocation()
  const { t } = useTranslation(['common', 'finalSupplyEquipment', 'reports'])
  const guides = t('finalSupplyEquipment:reportingResponsibilityInfo', {
    returnObjects: true
  }) as string[]

  const { complianceReportId, compliancePeriod } = useParams()
  const navigate = useNavigate()

  const { data: currentReport, isLoading } = useComplianceReportWithCache(
    complianceReportId ?? ''
  )

  const {
    data: optionsData,
    isLoading: optionsLoading,
    isFetched
  } = useFinalSupplyEquipmentOptions()

  const version = currentReport?.report?.version ?? 0
  const isOriginalReport = version === 0

  // Determine if this is an early issuance report and get current quarter
  const isEarlyIssuance =
    currentReport?.report?.reportingFrequency === 'Quarterly'
  const currentQuarter = isEarlyIssuance
    ? getCurrentQuarter(compliancePeriod ?? '')
    : null

  // Calculate default dates based on report type
  const defaultDates = useMemo(() => {
    if (isEarlyIssuance && currentQuarter) {
      return getQuarterDateRange(currentQuarter, compliancePeriod ?? '')
    }
    return {
      from: `${compliancePeriod}-01-01`,
      to: `${compliancePeriod}-12-31`
    }
  }, [isEarlyIssuance, currentQuarter, compliancePeriod])

  const { mutateAsync: saveRow } =
    useSaveFinalSupplyEquipment(complianceReportId)
  const {
    data,
    isLoading: equipmentsLoading,
    refetch
  } = useGetFinalSupplyEquipments(complianceReportId)

  // Decide when to hide or show Overwrite based on isOriginalReport + existing data
  useEffect(() => {
    const hasData = (data?.finalSupplyEquipments?.length ?? 0) > 0
    if (!isOriginalReport && hasData) {
      setHideOverwrite(true)
    } else {
      setHideOverwrite(false)
    }
  }, [data, isOriginalReport])

  const gridOptions = useMemo<GridOptions<BCGridRow>>(
    () => ({
      overlayNoRowsTemplate: t(
        'finalSupplyEquipment:noFinalSupplyEquipmentsFound'
      ),
      autoSizeStrategy: {
        type: 'fitCellContents',
        defaultMinWidth: 50,
        defaultMaxWidth: 600,
        scaleUpToFitGridWidth: true
      }
    }),
    [t]
  )

  useEffect(() => {
    if (location.state?.message) {
      alertRef.current?.triggerAlert({
        message: location.state.message,
        severity: location.state.severity || 'info'
      })
    }
  }, [location.state])

  const onGridReady = () => {
    setGridReady(true)
  }

  useEffect(() => {
    if (isGridReady && data) {
      const defaultOrgName = optionsData?.organizationNames?.[0] || ''

      const equipments = data.finalSupplyEquipments
      if (isArrayEmpty(data)) {
        setRowData([
          {
            id: uuid(),
            complianceReportId,
            supplyFromDate: defaultDates.from,
            supplyToDate: defaultDates.to,
            organizationName: defaultOrgName
          }
        ])
      } else {
        setRowData([
          ...equipments.map((item) => ({
            ...item,
            id: uuid()
          })),
          {
            id: uuid(),
            complianceReportId,
            supplyFromDate: defaultDates.from,
            supplyToDate: defaultDates.to,
            organizationName: defaultOrgName
          }
        ])
      }

      setTimeout(() => {
        const gridApi = gridRef.current?.api
        if (!gridApi) return
        const lastRowIndex = gridApi.getLastDisplayedRowIndex()
        gridApi.startEditingCell({
          rowIndex: lastRowIndex,
          colKey: 'organizationName'
        })
      }, 100)
    }
  }, [
    compliancePeriod,
    complianceReportId,
    data,
    isGridReady,
    gridRef,
    defaultDates,
    optionsData?.organizationNames
  ])

  useEffect(() => {
    if (optionsData && (optionsData.levelsOfEquipment?.length ?? 0) > 0) {
      const updatedColumnDefs = finalSupplyEquipmentColDefs(
        optionsData,
        compliancePeriod ?? '',
        errors,
        warnings,
        isGridReady
      )
      setColumnDefs(updatedColumnDefs)
    }
  }, [compliancePeriod, errors, warnings, optionsData, isGridReady])

  const onFirstDataRendered = useCallback(
    (params: FirstDataRenderedEvent<BCGridRow>) => {
      params.api?.autoSizeAllColumns?.({ scaleUpToFitGridWidth: true })
    },
    []
  )

  const onCellEditingStopped = useCallback(
    async (params: BCGridEditContext<BCGridRow>) => {
      const rowData = params.node.data
      const scheduleParams = createScheduleParams(params)
      if (!rowData || !scheduleParams) return
      if (params.oldValue === params.newValue) return

      params.node.updateData({
        ...rowData,
        validationStatus: 'pending'
      })

      alertRef.current?.triggerAlert({
        message: 'Updating row...',
        severity: 'pending'
      })

      // clean up any null or empty string values
      const updatedData = Object.entries(params.node.data!)
        .filter(([, value]) => value !== null && value !== '')
        .reduce<Record<string, unknown>>((acc, [key, value]) => {
          acc[key] = value
          return acc
        }, {})

      const responseData = await handleScheduleSave({
        alertRef,
        idField: 'finalSupplyEquipmentId',
        labelPrefix: 'finalSupplyEquipment:finalSupplyEquipmentColLabels',
        params: scheduleParams,
        setErrors,
        setWarnings,
        saveRow,
        t,
        updatedData
      })

      alertRef.current?.clearAlert?.()
      params.node.updateData(responseData)
      params.api?.autoSizeAllColumns?.({ scaleUpToFitGridWidth: true })
    },
    [saveRow, t]
  )

  const onAction = async (
    action: string,
    params?: unknown
  ): Promise<RowDataTransaction<BCGridRow> | void> => {
    if (!params || typeof params !== 'object' || !('node' in params)) return
    const context = params as BCGridEditContext<BCGridRow>
    const rowData = getFSEGridRow(context.node.data)
    const scheduleParams = createScheduleParams(context)
    if (!rowData || !scheduleParams) return
    if (action === 'delete') {
      const defaultOrgName = optionsData?.organizationNames?.[0] || ''
      await handleScheduleDelete(
        scheduleParams,
        'finalSupplyEquipmentId',
        saveRow,
        alertRef,
        setRowData,
        {
          complianceReportId,
          supplyFromDate: defaultDates.from,
          supplyToDate: defaultDates.to,
          organizationName: defaultOrgName
        },
        'organizationName' // First editable column for focus after clearing
      )
    }
    if (action === 'duplicate') {
      const newRowID = uuid()
      const duplicatedRow = {
        ...rowData,
        id: newRowID,
        kwhUsage: null,
        serialNbr: null,
        latitude: null,
        longitude: null,
        finalSupplyEquipmentId: null,
        finalSupplyEquipment: null,
        validationStatus: 'error',
        modified: true
      }

      const transaction = {
        add: [duplicatedRow],
        addIndex: (context.node.rowIndex ?? 0) + 1
      }

      setErrors({ [newRowID]: 'finalSupplyEquipment' })

      alertRef.current?.triggerAlert({
        message: 'Unable to save row: Final supply equipment fields required',
        severity: 'error'
      })
      return transaction
    }
  }

  const handleDownload = async (includeData: boolean) => {
    try {
      handleCloseDownloadMenu()
      setIsDownloading(true)
      const endpoint = includeData
        ? apiRoutes.exportFinalSupplyEquipments.replace(
            ':reportID',
            String(complianceReportId)
          )
        : apiRoutes.downloadFinalSupplyEquipmentsTemplate.replace(
            ':reportID',
            String(complianceReportId)
          )
      await apiService.download({ url: endpoint })
    } catch (error) {
      console.error(
        'Error downloading final supply equipment information:',
        error
      )
    } finally {
      setIsDownloading(false)
    }
  }

  const openFileImportDialog = (isOverwrite: boolean) => {
    setIsImportDialogOpen(true)
    setIsOverwrite(isOverwrite)
    handleCloseDownloadMenu()
  }

  const handleNavigateBack = useCallback(() => {
    navigate(
      buildPath(ROUTES.REPORTS.VIEW, {
        compliancePeriod: compliancePeriod ?? '',
        complianceReportId: complianceReportId ?? ''
      }),
      {
        state: {
          expandedSchedule: 'finalSupplyEquipments',
          message: t('finalSupplyEquipment:scheduleUpdated'),
          severity: 'success'
        }
      }
    )
  }, [navigate, compliancePeriod, complianceReportId, t])

  const onAddRows = useCallback(
    (numRows: number) => {
      const defaultOrgName = optionsData?.organizationNames?.[0] || ''
      return Array(numRows)
        .fill(undefined)
        .map(() => ({
          id: uuid(),
          complianceReportId,
          supplyFromDate: defaultDates.from,
          supplyToDate: defaultDates.to,
          organizationName: defaultOrgName,
          validationStatus: 'error',
          modified: true
        }))
    },
    [complianceReportId, defaultDates, optionsData?.organizationNames]
  )

  const [downloadAnchorEl, setDownloadAnchorEl] = useState<HTMLElement | null>(
    null
  )
  const [importAnchorEl, setImportAnchorEl] = useState<HTMLElement | null>(null)
  const isDownloadOpen = Boolean(downloadAnchorEl)
  const isImportOpen = Boolean(importAnchorEl)
  const handleDownloadClick = (event: MouseEvent<HTMLButtonElement>) => {
    setDownloadAnchorEl(event.currentTarget)
  }
  const handleCloseDownloadMenu = () => {
    setDownloadAnchorEl(null)
  }
  const handleImportClick = (event: MouseEvent<HTMLButtonElement>) => {
    setImportAnchorEl(event.currentTarget)
  }
  const handleCloseImportMenu = () => {
    setImportAnchorEl(null)
  }

  return (
    isFetched &&
    !equipmentsLoading &&
    !isLoading && (
      <Grid2 className="add-edit-final-supply-equipment-container" mx={-1}>
        <div className="header">
          <BCTypography variant="h5" color="primary">
            {t('finalSupplyEquipment:fseTitle')}
          </BCTypography>
          <BCBox my={2.5} component="div">
            {guides.map((v, i) => (
              <BCTypography
                key={i}
                variant="body4"
                color="text"
                mt={0.5}
                component="div"
                dangerouslySetInnerHTML={{ __html: v }}
              />
            ))}
          </BCBox>
        </div>
        {isFeatureEnabled(FEATURE_FLAGS.FSE_IMPORT_EXPORT) && (
          <BCBox>
            <BCButton
              color="primary"
              variant="outlined"
              aria-controls={isDownloadOpen ? 'download-menu' : undefined}
              aria-haspopup="true"
              aria-expanded={isDownloadOpen ? 'true' : undefined}
              onClick={handleDownloadClick}
              endIcon={<FontAwesomeIcon icon={faCaretDown} />}
              isLoading={isDownloading}
            >
              {t('common:importExport.export.btn')}
            </BCButton>
            <Menu
              id="download-menu"
              anchorEl={downloadAnchorEl}
              anchorOrigin={{
                vertical: 'bottom',
                horizontal: 'right'
              }}
              transformOrigin={{
                vertical: 'top',
                horizontal: 'right'
              }}
              open={isDownloadOpen}
              onClose={handleCloseDownloadMenu}
            >
              <MenuItem
                disabled={isDownloading}
                onClick={() => {
                  handleDownload(true)
                }}
              >
                {t('common:importExport.export.withDataBtn')}
              </MenuItem>
              <MenuItem
                disabled={isDownloading}
                onClick={() => {
                  handleDownload(false)
                }}
              >
                {t('common:importExport.export.withoutDataBtn')}
              </MenuItem>
            </Menu>
            <BCButton
              style={{ marginLeft: '12px' }}
              color="primary"
              variant="outlined"
              aria-controls={isImportOpen ? 'import-menu' : undefined}
              aria-haspopup="true"
              aria-expanded={isImportOpen ? 'true' : undefined}
              onClick={handleImportClick}
              endIcon={<FontAwesomeIcon icon={faCaretDown} />}
            >
              {t('common:importExport.import.btn')}
            </BCButton>

            <Menu
              id="import-menu"
              slotProps={{
                paper: {
                  style: {
                    maxWidth: 240
                  }
                }
              }}
              anchorEl={importAnchorEl}
              anchorOrigin={{
                vertical: 'bottom',
                horizontal: 'right'
              }}
              transformOrigin={{
                vertical: 'top',
                horizontal: 'right'
              }}
              open={isImportOpen}
              onClose={handleCloseImportMenu}
            >
              {' '}
              {!hideOverwrite && (
                <MenuItem
                  onClick={() => {
                    openFileImportDialog(true)
                    handleCloseImportMenu()
                  }}
                >
                  {t('common:importExport.import.dialog.buttons.overwrite')}
                </MenuItem>
              )}
              <MenuItem
                onClick={() => {
                  openFileImportDialog(false)
                  handleCloseImportMenu()
                }}
              >
                {t('common:importExport.import.dialog.buttons.append')}
              </MenuItem>
            </Menu>
          </BCBox>
        )}
        <BCBox my={2} component="div" style={{ height: '100%', width: '100%' }}>
          <BCGridEditor
            gridRef={gridRef}
            alertRef={alertRef}
            stopEditingWhenCellsLoseFocus
            columnDefs={columnDefs}
            defaultColDef={defaultColDef}
            onGridReady={onGridReady}
            rowData={rowData}
            onAddRows={onAddRows}
            gridOptions={gridOptions}
            loading={optionsLoading || equipmentsLoading}
            onCellEditingStopped={onCellEditingStopped}
            onAction={onAction}
            onFirstDataRendered={onFirstDataRendered}
            showAddRowsButton={true}
            saveButtonProps={{
              enabled: true,
              text: t('report:saveReturn'),
              onSave: handleNavigateBack,
              confirmText: t('report:incompleteReport'),
              confirmLabel: t('report:returnToReport')
            }}
          />
        </BCBox>
        <ImportDialog
          open={isImportDialogOpen}
          close={() => {
            setIsImportDialogOpen(false)
            refetch()
          }}
          complianceReportId={complianceReportId}
          isOverwrite={isOverwrite}
          importHook={useImportFinalSupplyEquipment}
          getJobStatusHook={useGetFinalSupplyEquipmentImportJobStatus}
          invalidateComplianceReportOnComplete
        />
      </Grid2>
    )
  )
}
