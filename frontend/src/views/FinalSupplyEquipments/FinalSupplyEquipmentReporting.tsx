import BCBox from '@/components/BCBox'
import { BCGridEditorPaginated } from '@/components/BCDataGrid/BCGridEditorPaginated'
import BCTypography from '@/components/BCTypography'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Autocomplete from '@mui/material/Autocomplete'
import Alert from '@mui/material/Alert'
import CircularProgress from '@mui/material/CircularProgress'
import { useCallback, useMemo, useRef, useState, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { Controller, useForm } from 'react-hook-form'
import { useNavigate, useParams } from 'react-router-dom'
import BCButton from '@/components/BCButton'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import {
  faDownload,
  faUpload,
  faEyeSlash,
  faFilterCircleXmark
} from '@fortawesome/free-solid-svg-icons'
import { useSiteNames } from '@/hooks/useChargingSite'
import type { ChargingSiteName } from '@/hooks/useChargingSite'
import { getFSEReportingColDefs } from './_schema'
import { useQueryClient } from '@tanstack/react-query'
import {
  invalidateFseReportingLists,
  useGetFSEReportingList,
  useSaveFSEReporting,
  useUpdateFSEReportingActiveStatus,
  useSetFSEReportingDefaultDates,
  useImportFSEReportingUpdate,
  useGetFSEReportingUpdateJobStatus
} from '@/hooks/useFinalSupplyEquipment'
import { useComplianceReportWithCache } from '@/hooks/useComplianceReports'
import { handleScheduleSave } from '@/utils/schedules'
import { defaultInitialPagination } from '@/constants/schedules'
import '@/routes/routes'
import { useApiService } from '@/services/useApiService'
import { apiRoutes } from '@/constants/routes'
import ImportDialog from '@/components/ImportDialog'
import type { AgGridReact } from 'ag-grid-react'
import type {
  BCGridRow,
  BCPaginationOptions,
  BCGridQueryData
} from '@/components/BCDataGrid/types'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import type { IRowNode, GridOptions } from 'ag-grid-community'
import type { CellValueChangedEvent, GetRowIdParams } from 'ag-grid-community'
import type { FinalSupplyEquipmentRow } from '@/hooks/useFinalSupplyEquipment'
import type { GridErrors, GridWarnings } from '@/types/schema'
import type { ScheduleSaveParams, ScheduleGridApi } from '@/utils/schedules'
import { getSelectionResult, reconcileSelectionForData } from './selectionUtils'

const inactiveRowsFilter = {
  field: 'isActive',
  type: 'equals',
  filterType: 'text',
  filter: 'false'
}

type FSEGridAlertHandle = FloatingAlertHandle & {
  showAlert?: (severity: string, message: string) => void
}

// The record a successful cell save wrote to, so later saves on the row go
// to it. An update answers with its id, which is a new revision when the row
// came from an earlier report version. A create answers with the new id.
const getSavedRecordId = (responseData: unknown) => {
  if (!responseData || typeof responseData !== 'object') return undefined
  const payload = responseData as {
    id?: unknown
    data?: Array<{ id?: unknown }>
  }
  const savedId = Number(payload.id ?? payload.data?.[0]?.id)
  return Number.isInteger(savedId) && savedId > 0 ? savedId : undefined
}

const getFSEGridRow = (
  row: BCGridRow | undefined
): FinalSupplyEquipmentRow | undefined => {
  if (!row) return undefined
  const chargingEquipmentId = row.chargingEquipmentId
  if (
    typeof chargingEquipmentId !== 'number' &&
    typeof chargingEquipmentId !== 'string'
  ) {
    return undefined
  }
  return { ...row, chargingEquipmentId }
}

const getScheduleSaveParams = (
  params: CellValueChangedEvent<BCGridRow>,
  data: FinalSupplyEquipmentRow
): ScheduleSaveParams<FinalSupplyEquipmentRow> => {
  const api: ScheduleGridApi<FinalSupplyEquipmentRow> = {
    forEachNode: (callback) =>
      params.api.forEachNode((node) => {
        const row = getFSEGridRow(node.data)
        if (!row) return
        callback({
          data: row,
          rowIndex: node.rowIndex,
          updateData: (updatedData) => node.updateData(updatedData)
        })
      })
  }
  return {
    node: {
      data,
      rowIndex: params.node.rowIndex,
      updateData: (updatedData) => params.node.updateData(updatedData)
    },
    api
  }
}

export const FinalSupplyEquipmentReporting = () => {
  const { t } = useTranslation()
  const apiService = useApiService()
  const [errors, setErrors] = useState<GridErrors>({})
  const [warnings, setWarnings] = useState<GridWarnings>({})
  const [isGridReady, setGridReady] = useState(false)
  const [selectedSiteOption, setSelectedSiteOption] =
    useState<ChargingSiteName | null>(null)
  const [hasSelectedRows, setHasSelectedRows] = useState(false)
  const [isDownloadingTemplate, setIsDownloadingTemplate] = useState(false)
  const [downloadError, setDownloadError] = useState('')
  const [isBulkUpdateDialogOpen, setIsBulkUpdateDialogOpen] = useState(false)
  // Pagination state
  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(() => ({ ...defaultInitialPagination }))
  const fseGridRef = useRef<AgGridReact<BCGridRow> | null>(null)
  const fseGridAlertRef = useRef<FSEGridAlertHandle | null>(null)
  const previousSelectionRef = useRef(new Set<number | string>())
  const globalSelectionRef = useRef(new Set<number | string>())
  const selectionContextKeyRef = useRef<string | null>(null)
  const validationStatusCacheRef = useRef(new Map<number | string, unknown>())
  const isSyncingSelectionRef = useRef(false)

  const navigate = useNavigate()
  const { complianceReportId, compliancePeriod } = useParams()

  const minDate = `${compliancePeriod}-01-01`
  const maxDate = `${compliancePeriod}-12-31`
  // Get report data from store
  const { data: reportData, isLoading: isReportLoading } =
    useComplianceReportWithCache(complianceReportId ?? '')
  const organizationId = reportData?.report?.organizationId
  const complianceReportGroupUuid =
    typeof reportData?.report?.complianceReportGroupUuid === 'string'
      ? reportData.report.complianceReportGroupUuid
      : undefined
  const { data: siteNames = [], isLoading: siteLoading } =
    useSiteNames(organizationId)

  const { control, watch } = useForm({
    defaultValues: {
      defaultFromDate: minDate,
      defaultToDate: maxDate
    }
  })

  const defaultFromDate = watch('defaultFromDate')
  const defaultToDate = watch('defaultToDate')

  const showingOnlyUnselected = useMemo(
    () =>
      (paginationOptions?.filters || []).some(
        (filter) =>
          filter.field === 'isActive' && String(filter.filter) === 'false'
      ),
    [paginationOptions]
  )

  // Query hook for data fetching
  const queryData = useGetFSEReportingList(
    complianceReportId,
    paginationOptions,
    { enabled: !!organizationId },
    organizationId,
    'all' // 'all' to fetch all equipments data.
  )
  const { data } = queryData
  const gridQueryData: BCGridQueryData<BCGridRow> = {
    ...queryData,
    data
  }
  const queryClient = useQueryClient()

  // Mutation hook for saving changes
  const { mutateAsync: saveRow } = useSaveFSEReporting(
    organizationId,
    complianceReportId
  )

  const { mutateAsync: updateActiveStatus } = useUpdateFSEReportingActiveStatus(
    complianceReportId,
    organizationId
  )

  // Mutation hook for set defaults
  const { mutateAsync: setDefaults } =
    useSetFSEReportingDefaultDates(complianceReportId)

  // Reset selection when the reporting scope changes, but preserve it across
  // page changes and ordinary paginated data refreshes.
  useEffect(() => {
    const contextKey = JSON.stringify({
      complianceReportId: complianceReportId ?? null,
      complianceReportGroupUuid: complianceReportGroupUuid ?? null,
      filters: paginationOptions.filters ?? []
    })

    if (selectionContextKeyRef.current !== contextKey) {
      selectionContextKeyRef.current = contextKey
      globalSelectionRef.current = new Set()
      previousSelectionRef.current = new Set()
      validationStatusCacheRef.current.clear()
      setHasSelectedRows(false)
    }

    if (!data?.finalSupplyEquipments) return

    const currentReportId = parseInt(complianceReportId ?? '')
    if (!Number.isInteger(currentReportId)) return

    const reconciledSelection = reconcileSelectionForData(
      globalSelectionRef.current,
      data.finalSupplyEquipments,
      currentReportId,
      complianceReportGroupUuid
    )

    globalSelectionRef.current = reconciledSelection
    setHasSelectedRows(reconciledSelection.size > 0)
  }, [
    data,
    complianceReportId,
    complianceReportGroupUuid,
    paginationOptions.filters
  ])

  // Set selected site option from cached pagination filters
  useEffect(() => {
    const paginationFilters = paginationOptions.filters ?? []
    if (siteNames.length > 0 && paginationFilters.length > 0) {
      const chargingSiteFilter = paginationFilters.find(
        (filter) => filter.field === 'chargingSiteId'
      )
      if (chargingSiteFilter && !selectedSiteOption) {
        const cachedSite = siteNames.find(
          (site) => site.chargingSiteId === chargingSiteFilter.filter
        )
        if (cachedSite) {
          setSelectedSiteOption(cachedSite)
        }
      }
    }
  }, [siteNames, paginationOptions.filters, selectedSiteOption])

  // Update grid selection when page data changes
  useEffect(() => {
    if (isGridReady && fseGridRef.current?.api && data) {
      const currentPageSelection = new Set<number | string>()
      const nodesToSelect: IRowNode<BCGridRow>[] = []
      const nodesToDeselect: IRowNode<BCGridRow>[] = []

      fseGridRef.current.api.forEachNode((node) => {
        const row = getFSEGridRow(node.data)
        const equipmentId = row?.chargingEquipmentId
        if (!equipmentId) return

        if (row.validationStatus !== undefined) {
          validationStatusCacheRef.current.set(
            equipmentId,
            row.validationStatus
          )
        } else if (validationStatusCacheRef.current.has(equipmentId)) {
          const cachedStatus = validationStatusCacheRef.current.get(equipmentId)
          if (row.validationStatus !== cachedStatus) {
            node.updateData({
              ...row,
              validationStatus: cachedStatus
            })
          }
        }

        if (globalSelectionRef.current.has(equipmentId)) {
          nodesToSelect.push(node)
          currentPageSelection.add(equipmentId)
        } else if (node.isSelected()) {
          nodesToDeselect.push(node)
        }
      })

      isSyncingSelectionRef.current = true
      try {
        if (nodesToSelect.length > 0) {
          fseGridRef.current.api.setNodesSelected({
            nodes: nodesToSelect,
            newValue: true
          })
        }
        if (nodesToDeselect.length > 0) {
          fseGridRef.current.api.setNodesSelected({
            nodes: nodesToDeselect,
            newValue: false
          })
        }
      } finally {
        isSyncingSelectionRef.current = false
      }
      previousSelectionRef.current = currentPageSelection
    }
  }, [data, isGridReady, paginationOptions.page])

  const syncGridSelection = useCallback(
    (targetSelection: Set<number | string>) => {
      if (!fseGridRef.current?.api) return

      isSyncingSelectionRef.current = true
      try {
        fseGridRef.current.api.forEachNode((node) => {
          const equipmentId = getFSEGridRow(node.data)?.chargingEquipmentId
          if (!equipmentId) return
          const shouldSelect = targetSelection.has(equipmentId)
          const currentlySelected = node.isSelected()
          if (shouldSelect !== currentlySelected) {
            node.setSelected?.(shouldSelect)
          }
        })
      } finally {
        isSyncingSelectionRef.current = false
      }
    },
    []
  )

  // Handle row selection changes
  const handleSelectionChanged = useCallback(async () => {
    if (isSyncingSelectionRef.current) return

    const gridApi = fseGridRef.current?.api
    const selectedNodes = gridApi?.getSelectedNodes() ?? []
    const currentSelection = new Set<number | string>(
      selectedNodes
        .map((node) => getFSEGridRow(node.data)?.chargingEquipmentId)
        .filter((equipmentId): equipmentId is number | string =>
          Boolean(equipmentId)
        )
    )

    const nodesToCreate: IRowNode<BCGridRow>[] = []
    const nodesToReactivate: IRowNode<BCGridRow>[] = []
    selectedNodes.forEach((node) => {
      const row = getFSEGridRow(node.data)
      const equipmentId = row?.chargingEquipmentId
      if (
        row &&
        equipmentId &&
        !previousSelectionRef.current.has(equipmentId)
      ) {
        if (row.chargingEquipmentComplianceId && row.isActive === false) {
          nodesToReactivate.push(node)
        } else if (!row.chargingEquipmentComplianceId) {
          nodesToCreate.push(node)
        }
      }
    })

    const newlyUnselectedIds: number[] = []
    const newlyUnselectedEquipmentIds: Array<number | string> = []
    const newlyUnselectedNodes: IRowNode<BCGridRow>[] = []
    gridApi?.forEachNode((node) => {
      const row = getFSEGridRow(node.data)
      const equipmentId = row?.chargingEquipmentId
      if (
        equipmentId &&
        previousSelectionRef.current.has(equipmentId) &&
        !currentSelection.has(equipmentId) &&
        row.chargingEquipmentComplianceId &&
        row.isActive !== false
      ) {
        newlyUnselectedIds.push(Number(row.chargingEquipmentComplianceId))
        newlyUnselectedEquipmentIds.push(equipmentId)
        newlyUnselectedNodes.push(node)
      }
    })

    if (
      nodesToCreate.length === 0 &&
      nodesToReactivate.length === 0 &&
      newlyUnselectedIds.length === 0
    ) {
      return
    }

    const selectionResult = getSelectionResult(globalSelectionRef.current)

    const revertSelection = () => {
      syncGridSelection(selectionResult)
      globalSelectionRef.current = new Set(selectionResult)
      previousSelectionRef.current = new Set(selectionResult)
      setHasSelectedRows(selectionResult.size > 0)
    }

    let created = false
    let reactivated = false
    let deactivated = false

    if (nodesToReactivate.length > 0) {
      try {
        await updateActiveStatus({
          reportingIds: nodesToReactivate.flatMap((node) => {
            const id = getFSEGridRow(node.data)?.chargingEquipmentComplianceId
            return id === undefined || id === null ? [] : [Number(id)]
          }),
          isActive: true
        })

        nodesToReactivate.forEach((node) => {
          const row = getFSEGridRow(node.data)
          const equipmentId = row?.chargingEquipmentId
          if (!row || !equipmentId) return
          selectionResult.add(equipmentId)
          node.updateData({
            ...row,
            isActive: true
          })
        })
        reactivated = true
      } catch (error) {
        console.error('Error reactivating FSE reporting records:', error)
        fseGridAlertRef.current?.triggerAlert({
          message: t('finalSupplyEquipment:errorAddDeleteRows'),
          severity: 'error'
        })
        revertSelection()
        return
      }
    }

    if (nodesToCreate.length > 0) {
      try {
        const newRows = nodesToCreate.flatMap((node) => {
          const row = getFSEGridRow(node.data)
          const chargingEquipmentId = row?.chargingEquipmentId
          if (
            !row ||
            (typeof chargingEquipmentId !== 'number' &&
              typeof chargingEquipmentId !== 'string')
          ) {
            return []
          }
          return [
            {
              supplyFromDate: defaultFromDate,
              supplyToDate: defaultToDate,
              kwhUsage: row.kwhUsage,
              complianceNotes: row.complianceNotes || null,
              chargingEquipmentId,
              chargingEquipmentVersion:
                typeof row.chargingEquipmentVersion === 'number'
                  ? row.chargingEquipmentVersion
                  : undefined,
              organizationId,
              complianceReportId,
              complianceReportGroupUuid
            }
          ]
        })

        const response = await saveRow(newRows)

        const createdRecords = response?.data?.data || []
        nodesToCreate.forEach((node, index) => {
          const row = getFSEGridRow(node.data)
          if (!row) return
          const equipmentId = row.chargingEquipmentId
          const createdData = Array.isArray(createdRecords)
            ? createdRecords[index]
            : createdRecords
          node.updateData({
            ...row,
            chargingEquipmentComplianceId:
              createdData?.chargingEquipmentComplianceId || createdData?.id,
            supplyFromDate: defaultFromDate,
            supplyToDate: defaultToDate,
            complianceReportId: parseInt(complianceReportId ?? ''),
            complianceReportGroupUuid,
            complianceNotes: row.complianceNotes || null,
            isActive: true
          })
          if (equipmentId) {
            selectionResult.add(equipmentId)
          }
        })
        created = true
      } catch (error) {
        console.error('Error creating FSE reporting records:', error)
        fseGridAlertRef.current?.triggerAlert({
          message: t('finalSupplyEquipment:errorAddDeleteRows'),
          severity: 'error'
        })
        revertSelection()
        return
      }
    }

    if (newlyUnselectedIds.length > 0) {
      try {
        await updateActiveStatus({
          reportingIds: newlyUnselectedIds,
          isActive: false
        })

        newlyUnselectedNodes.forEach((node) => {
          const row = getFSEGridRow(node.data)
          if (!row) return
          node.updateData({
            ...row,
            isActive: false
          })
        })
        newlyUnselectedEquipmentIds.forEach((id) => {
          validationStatusCacheRef.current.delete(id)
          selectionResult.delete(id)
        })
        deactivated = true
      } catch (error) {
        console.error('Error deactivating FSE reporting records:', error)
        fseGridAlertRef.current?.triggerAlert({
          message: t('finalSupplyEquipment:errorAddDeleteRows'),
          severity: 'error'
        })
        revertSelection()
        return
      }
    }

    globalSelectionRef.current = new Set(selectionResult)
    previousSelectionRef.current = new Set(selectionResult)
    setHasSelectedRows(selectionResult.size > 0)

    if (created) {
      fseGridAlertRef.current?.triggerAlert({
        message: t('finalSupplyEquipment:rowsCreatedSuccessfully'),
        severity: 'success'
      })
    } else if (reactivated) {
      fseGridAlertRef.current?.triggerAlert({
        message: t('finalSupplyEquipment:rowsReactivatedSuccessfully'),
        severity: 'success'
      })
    } else if (deactivated) {
      fseGridAlertRef.current?.triggerAlert({
        message: t('finalSupplyEquipment:rowsExcludedSuccessfully'),
        severity: 'success'
      })
    }
  }, [
    saveRow,
    updateActiveStatus,
    complianceReportId,
    complianceReportGroupUuid,
    defaultFromDate,
    defaultToDate,
    t,
    syncGridSelection,
    organizationId
  ])

  const gridOptions = useMemo<GridOptions<BCGridRow>>(
    () => ({
      rowSelection: {
        checkboxes: true,
        mode: 'multiRow',
        headerCheckbox: true,
        isRowSelectable: () => true,
        enableClickSelection: false
      },
      selectionColumnDef: {
        suppressHeaderMenuButton: true,
        pinned: 'left'
      },
      onSelectionChanged: () => handleSelectionChanged(),
      getRowId: (params: GetRowIdParams<BCGridRow>) =>
        params.data.chargingEquipmentId +
        '-' +
        params.data.chargingEquipmentVersion,
      stopEditingWhenCellsLoseFocus: true,
      getRowStyle: (params) =>
        params.data?.isActive === false
          ? { opacity: 0.6, backgroundColor: 'rgba(0,0,0,0.04)' }
          : undefined
    }),
    [handleSelectionChanged]
  )

  const columnDefs = useMemo(
    () =>
      getFSEReportingColDefs(
        minDate,
        maxDate,
        errors,
        warnings,
        parseInt(complianceReportId ?? ''),
        complianceReportGroupUuid
      ),
    [
      minDate,
      maxDate,
      errors,
      warnings,
      complianceReportId,
      complianceReportGroupUuid
    ]
  )

  const handleGridReady = useCallback(() => {
    setGridReady(true)
  }, [])

  // Handle individual cell edits with validation and saving
  const handleCellValueChanged = useCallback(
    async (params: CellValueChangedEvent<BCGridRow>) => {
      const row = getFSEGridRow(params.data)
      if (!row || row.isActive === false) return
      if (params.oldValue === params.newValue) return

      params.node.updateData({
        ...row,
        validationStatus: 'pending'
      })
      const equipmentId = row.chargingEquipmentId
      if (equipmentId) {
        validationStatusCacheRef.current.set(equipmentId, 'pending')
      }
      const updatedData: FinalSupplyEquipmentRow = {
        supplyFromDate: row.supplyFromDate || defaultFromDate,
        supplyToDate: row.supplyToDate || defaultToDate,
        kwhUsage: row.kwhUsage,
        complianceNotes: row.complianceNotes,
        chargingEquipmentComplianceId: row.chargingEquipmentComplianceId,
        chargingEquipmentId: row.chargingEquipmentId,
        chargingEquipmentVersion: row.chargingEquipmentVersion,
        complianceReportId: parseInt(complianceReportId ?? ''),
        complianceReportGroupUuid,
        organizationId,
        isActive: true
      }

      const responseData = await handleScheduleSave({
        alertRef: fseGridAlertRef,
        idField: 'chargingEquipmentComplianceId',
        labelPrefix: 'finalSupplyEquipment',
        params: getScheduleSaveParams(params, row),
        setErrors,
        setWarnings,
        saveRow,
        t,
        updatedData
      })
      const savedId =
        responseData.validationStatus === 'success'
          ? getSavedRecordId(responseData)
          : undefined
      const currentRow = getFSEGridRow(params.node.data) ?? row
      params.node.updateData({
        ...currentRow,
        ...(savedId && { chargingEquipmentComplianceId: savedId }),
        validationStatus: responseData.validationStatus,
        modified: responseData.modified
      })
      if (equipmentId) {
        validationStatusCacheRef.current.set(
          equipmentId,
          responseData.validationStatus
        )
      }
      params.api?.autoSizeAllColumns?.()
    },
    [
      saveRow,
      t,
      complianceReportId,
      complianceReportGroupUuid,
      defaultFromDate,
      defaultToDate,
      organizationId
    ]
  )

  const handleDownloadTemplate = useCallback(async () => {
    if (!complianceReportId) return
    try {
      setDownloadError('')
      setIsDownloadingTemplate(true)
      await apiService.download({
        url: apiRoutes.fseReportingUpdateTemplate.replace(
          ':reportID',
          String(complianceReportId)
        )
      })
    } catch (error: unknown) {
      const detail =
        error instanceof Error
          ? error.message
          : t('finalSupplyEquipment:bulkUpdate.downloadError')
      setDownloadError(detail)
    } finally {
      setIsDownloadingTemplate(false)
    }
  }, [complianceReportId, apiService, t])

  const handleSiteChange = useCallback(
    (_event: React.SyntheticEvent, newValue: ChargingSiteName | null) => {
      setSelectedSiteOption(newValue)
      // Update filters in pagination options
      setPaginationOptions((prev) => ({
        ...prev,
        page: 1,
        filters: [
          ...(newValue
            ? [
                {
                  field: 'chargingSiteId',
                  type: 'equals',
                  filterType: 'number',
                  filter: newValue.chargingSiteId
                }
              ]
            : []),
          ...(showingOnlyUnselected ? [inactiveRowsFilter] : [])
        ]
      }))
    },
    [showingOnlyUnselected]
  )

  const handleToggleUnselectedRows = useCallback(() => {
    setPaginationOptions((prev) => {
      const filters = prev?.filters || []
      const nextFilters = showingOnlyUnselected
        ? filters.filter((filter) => filter.field !== 'isActive')
        : [
            ...filters.filter((filter) => filter.field !== 'isActive'),
            inactiveRowsFilter
          ]

      return {
        ...prev,
        page: 1,
        filters: nextFilters
      }
    })
  }, [showingOnlyUnselected])

  const handleSetDefaultValues = useCallback(async () => {
    const selectedNodes = fseGridRef.current?.api.getSelectedNodes()
    if (!selectedNodes || selectedNodes.length === 0) {
      fseGridAlertRef.current?.showAlert?.(
        'warning',
        t('finalSupplyEquipment:noRowsSelected')
      )
      return
    }

    const equipmentIds = selectedNodes
      .map((node) => getFSEGridRow(node.data))
      .filter(
        (row): row is FinalSupplyEquipmentRow =>
          Boolean(row?.chargingEquipmentComplianceId) && row?.isActive !== false
      )
      .map((row) => row.chargingEquipmentId)

    if (equipmentIds.length === 0) {
      fseGridAlertRef.current?.showAlert?.(
        'warning',
        t('finalSupplyEquipment:noRowsSelected')
      )
      return
    }

    try {
      await setDefaults({
        supplyFromDate: defaultFromDate,
        supplyToDate: defaultToDate,
        equipmentIds,
        complianceReportId: parseInt(complianceReportId ?? ''),
        complianceReportGroupUuid,
        organizationId
      })
      fseGridAlertRef.current?.triggerAlert({
        message: t('finalSupplyEquipment:defaultValuesSet'),
        severity: 'success'
      })
    } catch (error) {
      console.error('Error setting default values:', error)
      fseGridAlertRef.current?.triggerAlert({
        message: t('finalSupplyEquipment:errorSettingDefaults'),
        severity: 'error'
      })
    }
  }, [
    defaultFromDate,
    defaultToDate,
    setDefaults,
    complianceReportId,
    complianceReportGroupUuid,
    organizationId,
    t
  ])

  // Validate date range
  const isDateRangeValid = useMemo(() => {
    if (!defaultFromDate || !defaultToDate) return true
    return new Date(defaultFromDate) <= new Date(defaultToDate)
  }, [defaultFromDate, defaultToDate])

  // Check if we should show the instructional message
  const shouldShowInstructionalMessage = useMemo(() => {
    return (
      data?.hasChargingEquipment === false &&
      (data?.pagination?.total || 0) === 0
    )
  }, [data])

  if (isReportLoading || !organizationId) {
    return (
      <Stack
        data-test="fse-reporting-loading"
        alignItems="center"
        justifyContent="center"
        sx={{ width: '100%', minHeight: 200 }}
      >
        <CircularProgress />
      </Stack>
    )
  }

  return (
    <Stack className="fse-reporting-container" spacing={6}>
      <BCBox component="header" className="fse-header-container">
        <BCTypography
          variant="h5"
          color="primary"
          className="fse-header-title"
          gutterBottom
        >
          {t('finalSupplyEquipment:fseReportingTitle')}
        </BCTypography>
        <BCTypography variant="body4" color="text" className="fse-header-desc">
          {t('finalSupplyEquipment:fseReportingDesc')}
        </BCTypography>
      </BCBox>

      {shouldShowInstructionalMessage && (
        <Alert severity="info">
          <BCTypography variant="body2">
            {t('finalSupplyEquipment:noChargingEquipmentMessage')}
          </BCTypography>
        </Alert>
      )}

      {!shouldShowInstructionalMessage && (
        <BCBox
          component="section"
          className="fse-controls-container"
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-start',
            gap: 3,
            flexWrap: { xs: 'wrap', lg: 'nowrap' }
          }}
        >
          {/* Left side: Date fields and buttons */}
          <BCBox
            sx={{
              display: 'flex',
              gap: 2,
              alignItems: 'flex-start',
              flexWrap: 'wrap'
            }}
          >
            <Controller
              name="defaultFromDate"
              control={control}
              rules={{
                validate: (value) => {
                  if (
                    value &&
                    defaultToDate &&
                    new Date(value) > new Date(defaultToDate)
                  ) {
                    return t('finalSupplyEquipment:fromDateMustBeBeforeToDate')
                  }
                  return true
                }
              }}
              render={({ field, fieldState: { error } }) => (
                <TextField
                  {...field}
                  label={t('finalSupplyEquipment:defaultFromDate')}
                  type="date"
                  InputLabelProps={{ shrink: true }}
                  inputProps={{ min: minDate, max: maxDate }}
                  size="small"
                  sx={{ minWidth: 180 }}
                  error={!!error || !isDateRangeValid}
                  helperText={error?.message}
                />
              )}
            />

            <Controller
              name="defaultToDate"
              control={control}
              rules={{
                validate: (value) => {
                  if (
                    value &&
                    defaultFromDate &&
                    new Date(value) < new Date(defaultFromDate)
                  ) {
                    return t('finalSupplyEquipment:toDateMustBeAfterFromDate')
                  }
                  return true
                }
              }}
              render={({ field, fieldState: { error } }) => (
                <TextField
                  {...field}
                  label={t('finalSupplyEquipment:defaultToDate')}
                  type="date"
                  InputLabelProps={{ shrink: true }}
                  inputProps={{ min: minDate, max: maxDate }}
                  size="small"
                  sx={{ minWidth: 180 }}
                  error={!!error || !isDateRangeValid}
                  helperText={error?.message}
                />
              )}
            />

            <BCButton
              variant="outlined"
              size="medium"
              color="primary"
              onClick={handleSetDefaultValues}
              disabled={!isDateRangeValid || !hasSelectedRows}
              sx={{ minWidth: 160, height: 40 }}
            >
              <BCTypography variant="body2">
                {t('finalSupplyEquipment:setDefaultValues')}
              </BCTypography>
            </BCButton>

            <BCButton
              variant="outlined"
              size="medium"
              color="primary"
              startIcon={
                isDownloadingTemplate ? null : (
                  <FontAwesomeIcon icon={faDownload} />
                )
              }
              onClick={handleDownloadTemplate}
              isLoading={isDownloadingTemplate}
              disabled={isDownloadingTemplate}
              sx={{ height: 40 }}
            >
              {t('finalSupplyEquipment:bulkUpdate.downloadTemplate')}
            </BCButton>

            <BCButton
              variant="outlined"
              size="medium"
              color="primary"
              startIcon={<FontAwesomeIcon icon={faUpload} />}
              onClick={() => setIsBulkUpdateDialogOpen(true)}
              sx={{ height: 40 }}
            >
              {t('finalSupplyEquipment:bulkUpdate.uploadTemplate')}
            </BCButton>
            <BCButton
              variant="outlined"
              size="medium"
              color={showingOnlyUnselected ? 'secondary' : 'primary'}
              startIcon={
                <FontAwesomeIcon
                  icon={
                    showingOnlyUnselected ? faFilterCircleXmark : faEyeSlash
                  }
                />
              }
              onClick={handleToggleUnselectedRows}
              sx={{ height: 40, whiteSpace: 'nowrap' }}
            >
              {showingOnlyUnselected
                ? t('common:showAll', 'Show all')
                : t(
                    'finalSupplyEquipment:showUnselectedRows',
                    'Show unselected rows only'
                  )}
            </BCButton>
          </BCBox>

          {/* Right side: Filter dropdown */}
          <BCBox
            sx={{
              display: 'flex',
              alignItems: 'center',
              gap: 1.5,
              marginLeft: 'auto'
            }}
          >
            <BCTypography
              variant="body2"
              color="text.primary"
              sx={{ whiteSpace: 'nowrap' }}
            >
              {t('finalSupplyEquipment:showFSEFor')}
            </BCTypography>
            <Autocomplete
              disablePortal
              id="site-selector"
              loading={siteLoading}
              options={siteNames}
              value={selectedSiteOption}
              getOptionLabel={(option) => option.siteName}
              isOptionEqualToValue={(option, value) =>
                option.chargingSiteId === value.chargingSiteId
              }
              onChange={handleSiteChange}
              fullWidth
              sx={{
                minWidth: 250,
                '& .MuiOutlinedInput-root': {
                  fontSize: '0.875rem'
                }
              }}
              renderInput={(params) => (
                <TextField
                  {...params}
                  placeholder={t('finalSupplyEquipment:selectSiteName')}
                  size="small"
                />
              )}
            />
          </BCBox>
        </BCBox>
      )}

      {downloadError && (
        <Alert severity="error" onClose={() => setDownloadError('')}>
          {downloadError}
        </Alert>
      )}

      {!shouldShowInstructionalMessage && (
        <BCGridEditorPaginated
          gridRef={fseGridRef}
          alertRef={fseGridAlertRef}
          gridKey="fse-reporting-grid"
          columnDefs={columnDefs}
          defaultColDef={{
            resizable: false,
            editable: true,
            singleClickEdit: true
          }}
          gridOptions={gridOptions}
          queryData={gridQueryData}
          dataKey="finalSupplyEquipments"
          getRowId={(params) =>
            String(
              params.data.chargingEquipmentId +
                '-' +
                params.data.chargingEquipmentVersion
            )
          }
          onGridReady={handleGridReady}
          onCellValueChanged={handleCellValueChanged}
          paginationOptions={paginationOptions}
          onPaginationChange={setPaginationOptions}
          enablePageCaching={true}
          showAddRowsButton={false}
          saveButtonProps={{
            enabled: true,
            text: t('finalSupplyEquipment:saveChanges'),
            confirmText: t('finalSupplyEquipment:saveConfirmation'),
            confirmLabel: t('finalSupplyEquipment:saveAnyway'),
            onSave: () => {
              navigate(
                `/compliance-reporting/${compliancePeriod}/${complianceReportId}`
              )
            }
          }}
          autoSizeStrategy={{
            type: 'fitCellContents',
            defaultMinWidth: 100,
            defaultMaxWidth: 600
          }}
        />
      )}

      <ImportDialog
        open={isBulkUpdateDialogOpen}
        close={() => setIsBulkUpdateDialogOpen(false)}
        complianceReportId={complianceReportId}
        isOverwrite={false}
        title={t('finalSupplyEquipment:bulkUpdate.dialogTitle')}
        importedLabel={t('finalSupplyEquipment:bulkUpdate.updatedCount')}
        skippedLabel={t('finalSupplyEquipment:bulkUpdate.skippedCount')}
        importHook={useImportFSEReportingUpdate}
        getJobStatusHook={useGetFSEReportingUpdateJobStatus}
        onComplete={() => {
          // The upload can change any row, as seen from every report version.
          invalidateFseReportingLists(queryClient)
        }}
      />
    </Stack>
  )
}

FinalSupplyEquipmentReporting.displayName = 'FinalSupplyEquipmentReporting'
