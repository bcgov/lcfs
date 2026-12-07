import { useState, useEffect, useMemo, useRef, useCallback } from 'react'
import BCTypography from '@/components/BCTypography'
import Grid2 from '@mui/material/Grid2'
import { useTranslation } from 'react-i18next'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import BCBox from '@/components/BCBox'
import { BCGridEditor } from '@/components/BCDataGrid/BCGridEditor'
import {
  defaultColDef,
  allocationAgreementColDefs,
  PROVISION_APPROVED_FUEL_CODE
} from './_schema'
import {
  useAllocationAgreementOptions,
  useGetAllocationAgreementsList,
  useSaveAllocationAgreement,
  useImportAllocationAgreement,
  useGetAllocationAgreementImportJobStatus
} from '@/hooks/useAllocationAgreement'
import { useComplianceReportWithCache } from '@/hooks/useComplianceReports'
import { v4 as uuid } from 'uuid'
import Papa from 'papaparse'
import { ROUTES, buildPath } from '@/routes/routes'
import { flattenNestedFields } from './allocationAgreementUtils'
import { DEFAULT_CI_FUEL, REPORT_SCHEDULES } from '@/constants/common'
import { handleScheduleDelete, handleScheduleSave } from '@/utils/schedules'
import ImportDialog from '@/components/ImportDialog'
import '@/constants/config'
import '@mui/material/Menu'
import '@mui/material/MenuItem'
import '@/components/BCButton'
import '@fortawesome/react-fontawesome'
import '@fortawesome/free-solid-svg-icons'
import type {
  BCGridRow,
  BCGridEditContext,
  BCGridRef
} from '@/components/BCDataGrid/types'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import type {
  GridReadyEvent,
  CellValueChangedEvent,
  FirstDataRenderedEvent,
  GridApi,
  ColDef,
  GridOptions
} from 'ag-grid-community'
import type { GridErrors, GridWarnings, OptionsData } from '@/types/schema'
import type {
  ScheduleGridParams,
  ScheduleRow,
  ScheduleSaveParams
} from '@/utils/schedules'

interface AllocationAgreementRow extends ScheduleRow {
  allocationAgreementId?: number | string
  complianceReportId?: string | number
  compliancePeriod?: string
  fuelType?: unknown
  fuelCode?: unknown
  fuelCategory?: unknown
  provisionOfTheAct?: unknown
  provisionOfTheActId?: unknown
  quantity?: unknown
  ciOfFuel?: unknown
  transactionPartner?: unknown
  allocationTransactionType?: unknown
  isNewSupplementalEntry?: boolean
  modified?: boolean
}

interface AllocationAgreementList {
  allocationAgreements?: AllocationAgreementRow[]
}

interface AllocationAgreementImportJobStatus {
  progress: number
  status: string
  created: number
  skipped?: number
  rejected: number
  errors: string[]
}

type AllocationAgreementImportOptions = {
  onSuccess: (data: unknown) => void
  onError: (error: Error) => void
}

const useAllocationAgreementImport = (
  complianceReportId: number | string | null | undefined,
  options: AllocationAgreementImportOptions
) => {
  const { mutate } = useImportAllocationAgreement(complianceReportId, options)
  return { mutate }
}

const useAllocationAgreementImportJobStatus = (jobId: string | number | null) =>
  useGetAllocationAgreementImportJobStatus<AllocationAgreementImportJobStatus>(
    jobId
  )

export const AddEditAllocationAgreements = () => {
  const [rowData, setRowData] = useState<AllocationAgreementRow[]>([])
  const gridRef = useRef<BCGridRef['current']>(null)
  const isPastingRef = useRef(false)
  const rowEditVersions = useRef(new WeakMap<object, number>())
  const rowSaveVersions = useRef(new WeakMap<object, number>())
  const [errors, setErrors] = useState<GridErrors>({})
  const [warnings, setWarnings] = useState<GridWarnings>({})
  const [isImportDialogOpen, setIsImportDialogOpen] = useState(false)
  const [isOverwrite] = useState(false)
  const [columnDefs, setColumnDefs] = useState<ColDef[]>([])
  const alertRef = useRef<FloatingAlertHandle | null>(null)
  const location = useLocation()
  const { t } = useTranslation(['common', 'allocationAgreement', 'reports'])
  const guides = useMemo(
    () =>
      t('allocationAgreement:allocationAgreementGuides', {
        returnObjects: true
      }),
    [t]
  ) as string[]
  const params = useParams()
  const { complianceReportId, compliancePeriod } = params
  const navigate = useNavigate()
  const { data: currentReport, isLoading } = useComplianceReportWithCache(
    complianceReportId!
  )

  const version = currentReport?.report?.version ?? 0

  const isSupplemental = version !== 0
  const isEarlyIssuance =
    currentReport?.report?.reportingFrequency === REPORT_SCHEDULES.QUARTERLY

  const {
    data: optionsData,
    isLoading: optionsLoading,
    isFetched
  } = useAllocationAgreementOptions<OptionsData>({ compliancePeriod })
  const { mutateAsync: saveRow } = useSaveAllocationAgreement({
    complianceReportId: complianceReportId!
  })

  const {
    data,
    isLoading: allocationAgreementsLoading,
    refetch
  } = useGetAllocationAgreementsList<AllocationAgreementList>({
    complianceReportId,
    changelog: isSupplemental
  })

  const gridOptions = useMemo<GridOptions<BCGridRow>>(
    () => ({
      overlayNoRowsTemplate: t(
        'allocationAgreement:noAllocationAgreementsFound'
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
  }, [location.state?.message, location.state?.severity])

  const validate = (
    params: BCGridEditContext<BCGridRow>,
    validationFn: (value: unknown) => boolean,
    errorMessage: string,
    targetAlertRef: typeof alertRef,
    field?: string
  ) => {
    const value = field ? params.node?.data![field] : params

    if (field && params.colDef?.field !== field) {
      return true
    }

    if (!validationFn(value)) {
      targetAlertRef.current?.triggerAlert({
        message: errorMessage,
        severity: 'error'
      })
      return false
    }
    return true // Proceed with the update
  }

  const onGridReady = useCallback(
    async (params: GridReadyEvent<BCGridRow>) => {
      if (
        Array.isArray(data!.allocationAgreements) &&
        data!.allocationAgreements.length > 0
      ) {
        const updatedRowData = data!.allocationAgreements.map((item) => ({
          ...flattenNestedFields(item),
          complianceReportId,
          compliancePeriod,
          isNewSupplementalEntry:
            isSupplemental &&
            item.complianceReportId === Number(complianceReportId),
          id: item.id || uuid() // Ensure every item has a unique ID
        }))
        setRowData([...updatedRowData, { id: uuid() }])
      } else {
        setRowData([{ id: uuid(), complianceReportId, compliancePeriod }])
      }

      setTimeout(() => {
        const lastRowIndex = params.api.getLastDisplayedRowIndex()
        params.api.setFocusedCell(lastRowIndex, 'allocationTransactionType')
        params.api.startEditingCell({
          rowIndex: lastRowIndex,
          colKey: 'allocationTransactionType'
        })
      }, 100)
    },
    [data, complianceReportId, compliancePeriod, isSupplemental]
  )

  useEffect(() => {
    const orgName = (
      currentReport?.report?.organization as
        | { name?: string }
        | null
        | undefined
    )?.name
    const updatedColumnDefs = allocationAgreementColDefs(
      optionsData,
      orgName,
      errors,
      warnings,
      isSupplemental,
      compliancePeriod!,
      isEarlyIssuance
    )
    setColumnDefs(updatedColumnDefs)
  }, [
    optionsData,
    currentReport,
    errors,
    warnings,
    isSupplemental,
    compliancePeriod,
    isEarlyIssuance
  ])

  useEffect(() => {
    // Skip row data updates while a paste operation is in progress
    // to prevent cache invalidation from wiping unsaved pasted rows
    if (isPastingRef.current) return

    if (
      !allocationAgreementsLoading &&
      data?.allocationAgreements &&
      data.allocationAgreements.length > 0
    ) {
      setRowData((previousRows) => {
        const updatedRowData = data!.allocationAgreements!.map((item) => {
          let matchingRow = previousRows.find(
            (row) => row.allocationAgreementId === item.allocationAgreementId
          )
          if (!matchingRow) {
            matchingRow = previousRows.find(
              (row) =>
                row.allocationAgreementId === undefined ||
                row.allocationAgreementId === null
            )
          }
          return {
            ...flattenNestedFields(item),
            complianceReportId,
            compliancePeriod,
            isNewSupplementalEntry:
              isSupplemental &&
              item.complianceReportId === Number(complianceReportId),
            id: matchingRow ? matchingRow.id : uuid()
          }
        })
        return [
          ...updatedRowData,
          { id: uuid(), complianceReportId, compliancePeriod }
        ]
      })
    } else {
      setRowData([{ id: uuid(), complianceReportId, compliancePeriod }])
    }
  }, [
    data,
    allocationAgreementsLoading,
    isSupplemental,
    complianceReportId,
    compliancePeriod
  ])

  const onFirstDataRendered = useCallback((params: FirstDataRenderedEvent) => {
    params.api?.autoSizeAllColumns?.({ scaleUpToFitGridWidth: true })
  }, [])

  const onCellValueChanged = useCallback(
    async (params: CellValueChangedEvent<BCGridRow>) => {
      rowEditVersions.current.set(
        params.node,
        (rowEditVersions.current.get(params.node) || 0) + 1
      )
      setWarnings({}) // Reset warnings

      if (params.colDef.field === 'provisionOfTheAct') {
        params.node.setDataValue('fuelCode', '') // Reset fuelCode if provisionOfTheAct changes
      }

      const field = params.colDef.field
      if (
        field &&
        ['fuelType', 'fuelCode', 'provisionOfTheAct'].includes(field)
      ) {
        let ciOfFuel = 0

        const selectedFuelType = optionsData?.fuelTypes?.find(
          (obj) => params.data!.fuelType === obj.fuelType
        )

        if (params.colDef.field === 'fuelType') {
          if (selectedFuelType) {
            // Reset and set dependent fields for fuelType
            const fuelCategoryOptions = selectedFuelType.fuelCategories.map(
              (item) => item.fuelCategory
            )

            // Set to null if multiple options, otherwise use the first item
            const categoryValue =
              fuelCategoryOptions.length === 1 ? fuelCategoryOptions[0] : null

            params.node.setDataValue('fuelCategory', categoryValue)

            // Reset provisionOfTheAct and provisionOfTheActId fields
            if (selectedFuelType.provisions.length === 1) {
              params.node.setDataValue(
                'provisionOfTheAct',
                selectedFuelType.provisions[0].name
              )
              params.node.setDataValue(
                'provisionOfTheActId',
                selectedFuelType.provisions[0].provisionOfTheActId
              )
            } else {
              params.node.setDataValue('provisionOfTheAct', null)
              params.node.setDataValue('provisionOfTheActId', null)
            }
          } else {
            // Reset all related fields if no valid fuelType is selected
            params.node.setDataValue('fuelCategory', null)
            params.node.setDataValue('provisionOfTheAct', null)
            params.node.setDataValue('provisionOfTheActId', null)
          }
        }

        if (params.data!.provisionOfTheAct === PROVISION_APPROVED_FUEL_CODE) {
          // Logic for approved fuel code provision
          const fuelCode = selectedFuelType?.fuelCodes?.find(
            (item) => item.fuelCode === params.data!.fuelCode
          )
          ciOfFuel = fuelCode?.fuelCodeCarbonIntensity || 0
        } else {
          // Default carbon intensity for fuel type
          ciOfFuel = selectedFuelType?.defaultCarbonIntensity || 0
        }

        // Set the carbon intensity value
        params.node.setDataValue('ciOfFuel', ciOfFuel)
      }

      if (params.colDef.field === 'fuelCategory') {
        const selectedFuelType = optionsData?.fuelTypes?.find(
          (obj) => params.node.data!.fuelType === obj.fuelType
        )

        if (selectedFuelType) {
          const validFuelCategory = selectedFuelType.fuelCategories.find(
            (item) => item.fuelCategory === params.data!.fuelCategory
          )

          // Reset fuelCategory if the selected one is invalid
          if (!validFuelCategory) {
            params.node.setDataValue('fuelCategory', null)
          }
        }
      }
    },
    [optionsData]
  )

  const onCellEditingStopped = useCallback(
    async (params: BCGridEditContext<BCGridRow>) => {
      if (params.oldValue === params.newValue) return

      const fieldName = params.colDef?.field

      // User cannot select their own organization as the transaction partner
      if (fieldName === 'transactionPartner') {
        const orgName = (
          currentReport?.report?.organization as
            | { name?: string }
            | null
            | undefined
        )?.name
        if (
          params.newValue === orgName ||
          (typeof params.newValue === 'object' &&
            (params.newValue as { name?: string }).name === orgName)
        ) {
          alertRef.current?.triggerAlert({
            message:
              'You cannot select your own organization as the transaction partner.',
            severity: 'error'
          })
          params.node.setDataValue('transactionPartner', '')
          return
        }
        params.node.setDataValue(
          'transactionPartner',
          typeof params.newValue === 'string'
            ? params.newValue
            : (params.newValue as { name?: string } | null | undefined)?.name
        )
      }

      const isValid = validate(
        params,
        (value) => {
          return (
            value !== null && !isNaN(value as number) && (value as number) > 0
          )
        },
        'Quantity supplied must be greater than 0.',
        alertRef,
        'quantity'
      )

      if (!isValid) {
        return
      }

      params.node.updateData({
        ...params.node.data!,
        validationStatus: 'pending'
      })

      alertRef.current?.triggerAlert({
        message: 'Updating row...',
        severity: 'pending'
      })

      let updatedData = Object.entries(params.node.data!)
        .filter(([, value]) => value !== null && value !== '')
        .reduce<BCGridRow>((acc, [key, value]) => {
          acc[key] = value
          return acc
        }, {})

      if (updatedData.fuelType === 'Other') {
        updatedData.ciOfFuel =
          DEFAULT_CI_FUEL[updatedData.fuelCategory as string]
      }

      const editVersion = rowEditVersions.current.get(params.node)
      const saveVersion = (rowSaveVersions.current.get(params.node) || 0) + 1
      rowSaveVersions.current.set(params.node, saveVersion)
      const isSuperseded = () =>
        rowSaveVersions.current.get(params.node) !== saveVersion
      updatedData = await handleScheduleSave({
        alertRef,
        idField: 'allocationAgreementId',
        labelPrefix: 'allocationAgreement:allocationAgreementColLabels',
        params: {
          node: {
            get data() {
              return params.node.data!
            },
            updateData: (row) => params.node.updateData(row)
          },
          api: {
            forEachNode: (callback) =>
              params.api.forEachNode((node) =>
                callback({
                  data: node.data ?? {},
                  updateData: (row) => node.updateData(row)
                })
              )
          }
        } satisfies ScheduleSaveParams<ScheduleRow>,
        setErrors,
        setWarnings,
        saveRow,
        t,
        updatedData,
        isCurrent: () =>
          rowEditVersions.current.get(params.node) === editVersion,
        isSuperseded
      })

      if (isSuperseded()) return

      updatedData.ciOfFuel = params.node.data!.ciOfFuel

      // The backend may return nested objects for fields the grid expects as strings
      updatedData = flattenNestedFields(updatedData)

      params.node.updateData(updatedData)
      params.api?.autoSizeAllColumns?.({ scaleUpToFitGridWidth: true })
    },
    [currentReport?.report?.organization, saveRow, t]
  )

  const handlePaste = useCallback(
    async (event: ClipboardEvent, context?: unknown) => {
      const { api: gridApi } = context as { api?: GridApi<BCGridRow> }
      if (!gridApi) return

      const clipboardData =
        event.clipboardData ||
        (window as Window & { clipboardData?: DataTransfer }).clipboardData!
      const pastedData = clipboardData.getData('text/plain')
      if (!pastedData?.trim()) return

      const displayedColumns = gridApi.getAllDisplayedColumns()
      const editableColumns = displayedColumns.filter(
        (col) => col.getColDef().field && col.getColDef().field !== 'action'
      )
      const headerRow = editableColumns
        .map((column) => column.getColDef().field)
        .join('\t')
      const parsedData = Papa.parse<Record<string, string | number>>(
        headerRow + '\n' + pastedData,
        {
          delimiter: '\t',
          header: true,
          transform: (value: string) => {
            if (value === '' || value == null) return value
            const num = Number(value)
            return isNaN(num) ? value : num
          },
          skipEmptyLines: true
        }
      ) as Exclude<
        ReturnType<typeof Papa.parse<Record<string, string | number>>>,
        void
      >

      if (
        parsedData.data.length <= 0 ||
        Object.keys(parsedData.data[0]).length < 2
      ) {
        return
      }

      // Prevent the data-watching useEffect from overwriting rows during paste
      isPastingRef.current = true

      const newData = parsedData.data.map((row) => ({
        ...row,
        id: uuid(),
        modified: true,
        complianceReportId,
        compliancePeriod,
        // Backend expects integer quantities — round any decimal values
        ...(row.quantity != null && row.quantity !== ''
          ? { quantity: Math.round(Number(row.quantity)) }
          : {})
      }))
      const transactions = gridApi.applyTransaction({ add: newData })!
      const addedNodes = transactions.add!

      const firstEditableCol = editableColumns[0]
      const colDef = firstEditableCol?.getColDef() || {
        field: 'allocationTransactionType'
      }
      const field = colDef.field ?? 'allocationTransactionType'

      alertRef.current?.triggerAlert({
        message: `Saving ${addedNodes.length} rows...`,
        severity: 'pending'
      })

      let savedCount = 0
      let errorCount = 0
      for (const node of addedNodes) {
        try {
          await onCellEditingStopped({
            node,
            data: node.data!,
            oldValue: '',
            newValue: node.data![field],
            colDef,
            column: firstEditableCol,
            api: gridApi
          })
          savedCount++
        } catch {
          errorCount++
        }
      }

      isPastingRef.current = false

      if (errorCount > 0) {
        alertRef.current?.triggerAlert({
          message: `Saved ${savedCount} rows with ${errorCount} errors.`,
          severity: 'warning'
        })
      } else {
        alertRef.current?.triggerAlert({
          message: `Successfully saved ${savedCount} rows.`,
          severity: 'success'
        })
      }

      // Refetch once to sync with backend
      refetch()
    },
    [onCellEditingStopped, complianceReportId, compliancePeriod, refetch]
  )

  const onAction = async (action: string, params?: unknown) => {
    if (action === 'delete' || action === 'undo') {
      await handleScheduleDelete(
        params as ScheduleGridParams<AllocationAgreementRow>,
        'allocationAgreementId',
        saveRow,
        alertRef,
        setRowData,
        {
          complianceReportId,
          compliancePeriod
        },
        'allocationTransactionType' // First editable column for focus after clearing
      )
    }
  }

  const handleNavigateBack = useCallback(() => {
    navigate(
      buildPath(ROUTES.REPORTS.VIEW, {
        compliancePeriod: compliancePeriod!,
        complianceReportId: complianceReportId!
      }),
      {
        state: {
          expandedSchedule: 'allocationAgreements',
          message: t('allocationAgreement:scheduleUpdated'),
          severity: 'success'
        }
      }
    )
  }, [navigate, compliancePeriod, complianceReportId, t])

  return (
    isFetched &&
    !allocationAgreementsLoading &&
    !isLoading && (
      <Grid2 className="add-edit-allocation-agreement-container" mx={-1}>
        <div className="header">
          <BCTypography variant="h5" color="primary">
            {t('allocationAgreement:allocationAgreementTitle')}
          </BCTypography>
          <BCBox my={2}>
            {guides.map((v, i) => (
              <BCTypography
                key={i}
                variant="body4"
                color="text"
                my={0.5}
                component="div"
              >
                {v}
              </BCTypography>
            ))}
          </BCBox>
        </div>
        {/* 
          Temporarily hidden
          Excel import/export causing validation issues
          TODO: Re-enable after validation logic is fixed
        */}
        {/* {isFeatureEnabled(FEATURE_FLAGS.ALLOCATION_AGREEMENT_IMPORT_EXPORT) &&
          !isEarlyIssuance && (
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
          )} */}
        <BCBox my={2} component="div" style={{ height: '100%', width: '100%' }}>
          <BCGridEditor
            gridRef={gridRef}
            alertRef={alertRef}
            columnDefs={columnDefs}
            enableMinWidthRelaxation={false}
            defaultColDef={defaultColDef}
            handlePaste={handlePaste}
            onGridReady={onGridReady}
            rowData={rowData}
            gridOptions={gridOptions}
            loading={optionsLoading || allocationAgreementsLoading}
            loadingMessage={'Loading...'}
            onCellValueChanged={onCellValueChanged}
            onCellEditingStopped={onCellEditingStopped}
            onAction={onAction}
            stopEditingWhenCellsLoseFocus
            onFirstDataRendered={onFirstDataRendered}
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
          importHook={useAllocationAgreementImport}
          getJobStatusHook={useAllocationAgreementImportJobStatus}
          invalidateComplianceReportOnComplete
        />
      </Grid2>
    )
  )
}
