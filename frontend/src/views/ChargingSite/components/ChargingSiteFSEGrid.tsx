import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import Grid from '@mui/material/Grid2'
import BCButton from '@/components/BCButton'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { chargingEquipmentColDefs } from './_schema'
import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import {
  useBulkUpdateEquipmentStatus,
  useChargingSiteEquipmentPaginated
} from '@/hooks/useChargingSite'
import { equipmentButtonConfigFn, buildButtonContext } from './buttonConfig'
import BCModal from '@/components/BCModal'
import { BCAlert2 } from '@/components/BCAlert'
import ROUTES from '@/routes/routes'
import colors from '@/themes/base/colors'
import type { CellClickedEvent, GridApi, GridOptions } from 'ag-grid-community'
import type { AgGridReact } from 'ag-grid-react'
import type {
  BCGridQueryData,
  BCGridRow,
  BCPaginationOptions
} from '@/components/BCDataGrid/types'
import type { BCAlert2Handle } from '@/components/BCAlert/BCAlert2'

interface ChargingEquipmentRow extends BCGridRow {
  chargingEquipmentId: number
  registrationNumber?: string | number
  status: { status: string }
  version?: number
  complianceYears?: Array<string | number>
  serialNumber?: string
  manufacturer?: string
  model?: string
  levelOfEquipment?: { name?: string }
  ports?: string
  intendedUseTypes?: Array<{ type?: string }>
  intendedUses?: Array<{ type?: string }>
  intendedUserTypes?: Array<{ typeName?: string }>
  intendedUsers?: Array<{ typeName?: string }>
  latitude?: number | string
  longitude?: number | string
  notes?: string
  rowKey?: string
  diff?: string[]
  isHistoryVersion?: boolean
  isHistoryGroupStart?: boolean
  isHistoryGroupEnd?: boolean
}

type EquipmentLabelValue =
  | string
  | number
  | { type?: string; typeName?: string }

interface ChargingEquipmentQueryData {
  equipments?: ChargingEquipmentRow[]
  pagination?: Record<string, unknown>
  status?: { status?: string }
  chargingSiteStatus?: string
  organizationId?: number | null
}

interface ChargingSiteFSEGridProps {
  hasAnyRole?: (...roles: string[]) => boolean
  hasRoles?: (...roles: string[]) => boolean
  historyMode?: boolean
  isIDIR?: boolean
  currentUser?: { userId?: number | string }
}

const initialPaginationOptions: BCPaginationOptions = {
  page: 1,
  size: 25,
  sortOrders: [] as Array<{ field?: string; direction?: string }>,
  filters: [] as Array<{
    field?: string
    filterType?: string
    type?: string
    filter?: unknown
  }>
}
const EMPTY_EQUIPMENT_LIST: ChargingEquipmentRow[] = []

const arrayOfStrings = (
  values: EquipmentLabelValue[] = [],
  selector?: (value: EquipmentLabelValue) => unknown
) =>
  [...values]
    .map((value) => (selector ? selector(value) : value))
    .filter(Boolean)
    .map(String)
    .sort()

const historyFieldConfig: Record<
  string,
  (row: ChargingEquipmentRow) => unknown
> = {
  status: (row) => row?.status?.status ?? '',
  version: (row) => row?.version ?? '',
  complianceYears: (row) => arrayOfStrings(row?.complianceYears || []),
  serialNumber: (row) => row?.serialNumber ?? '',
  manufacturer: (row) => row?.manufacturer ?? '',
  model: (row) => row?.model ?? '',
  levelOfEquipment: (row) => row?.levelOfEquipment?.name ?? '',
  ports: (row) => row?.ports ?? '',
  intendedUseTypes: (row) =>
    arrayOfStrings(row?.intendedUseTypes || row?.intendedUses, (item) =>
      typeof item === 'object' ? item.type || item : item
    ),
  intendedUserTypes: (row) =>
    arrayOfStrings(row?.intendedUserTypes || row?.intendedUsers, (item) =>
      typeof item === 'object' ? item.typeName || item : item
    ),
  latitude: (row) => row?.latitude ?? '',
  longitude: (row) => row?.longitude ?? '',
  notes: (row) => row?.notes ?? ''
}

const areValuesEqual = (left: unknown, right: unknown): boolean => {
  if (Array.isArray(left) || Array.isArray(right)) {
    return JSON.stringify(left || []) === JSON.stringify(right || [])
  }
  return left === right
}

const buildHistoryRows = (
  equipments: ChargingEquipmentRow[] = [],
  expandedRows: Set<string | number> = new Set()
): ChargingEquipmentRow[] => {
  const groups = new Map<string | number, ChargingEquipmentRow[]>()

  equipments.forEach((equipment) => {
    const registrationNumber =
      equipment.registrationNumber || `${equipment.chargingEquipmentId}`
    const group = groups.get(registrationNumber) || []
    group.push(equipment)
    groups.set(registrationNumber, group)
  })

  return [...groups.entries()].flatMap(([registrationNumber, versions]) => {
    const sortedVersions = [...versions].sort(
      (a, b) => (b.version || 0) - (a.version || 0)
    )
    const currentVersion = sortedVersions[0]!
    const hasHistory = sortedVersions.length > 1
    const isExpanded = expandedRows.has(registrationNumber)

    const currentRow = {
      ...currentVersion,
      actionType: 'CURRENT',
      diff: [],
      hasHistory,
      isHistoryGroupStart: true,
      isHistoryGroupEnd: !hasHistory || !isExpanded,
      isCurrentVersionRow: true,
      isExpanded,
      rowKey: `${registrationNumber}-${currentVersion.version}-current`
    }

    if (!hasHistory || !isExpanded) {
      return [currentRow]
    }

    const historyRows = sortedVersions.slice(1).map((versionRow, index) => {
      const compareTo = sortedVersions[index]!
      const diff = Object.entries(historyFieldConfig)
        .filter(
          ([, getter]) => !areValuesEqual(getter(versionRow), getter(compareTo))
        )
        .map(([field]) => field)

      return {
        ...versionRow,
        actionType: 'UPDATE',
        updated: false,
        diff,
        hasHistory: false,
        isHistoryGroupStart: false,
        isHistoryGroupEnd: index === sortedVersions.length - 2,
        isCurrentVersionRow: false,
        isHistoryVersion: true,
        parentRegistrationNumber: registrationNumber,
        rowKey: `${registrationNumber}-${versionRow.version}-history`
      }
    })

    return [currentRow, ...historyRows]
  })
}

export const ChargingSiteFSEGrid = ({
  hasAnyRole,
  hasRoles,
  historyMode = false,
  isIDIR,
  currentUser
}: ChargingSiteFSEGridProps) => {
  const { t } = useTranslation(['chargingSite'])
  const navigate = useNavigate()
  const location = useLocation()
  const gridRef = useRef<AgGridReact<BCGridRow> | null>(null)
  const alertRef = useRef<BCAlert2Handle | null>(null)
  const historyModeInitializedRef = useRef(false)

  const [modalData, setModalData] = useState<Record<string, unknown> | null>(
    null
  )
  const [selectedRows, setSelectedRows] = useState<number[]>([])
  const [expandedHistoryRows, setExpandedHistoryRows] = useState<
    Set<string | number>
  >(new Set())
  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(initialPaginationOptions)

  const { siteId } = useParams()
  const equipmentQuery = useChargingSiteEquipmentPaginated(
    siteId,
    paginationOptions,
    { historyMode }
  )
  const { data: rawEquipmentData, refetch } = equipmentQuery
  const equipmentData = rawEquipmentData as
    | ChargingEquipmentQueryData
    | undefined
  const viewerQueryData =
    equipmentQuery as unknown as BCGridQueryData<BCGridRow>

  const { mutateAsync: bulkUpdateStatus, isPending: isUpdating } =
    useBulkUpdateEquipmentStatus()

  const equipmentList = useMemo<ChargingEquipmentRow[]>(
    () => equipmentData?.equipments || EMPTY_EQUIPMENT_LIST,
    [equipmentData?.equipments]
  )
  const visibleEquipmentRows = useMemo(() => {
    if (!historyMode) return equipmentList
    return buildHistoryRows(equipmentList, expandedHistoryRows)
  }, [equipmentList, expandedHistoryRows, historyMode])

  useEffect(() => {
    if (!historyMode) {
      historyModeInitializedRef.current = false
      setExpandedHistoryRows(new Set())
      return
    }

    if (historyModeInitializedRef.current || equipmentList.length === 0) {
      return
    }

    setExpandedHistoryRows(
      new Set(
        equipmentList.map(
          (equipment) =>
            equipment.registrationNumber || `${equipment.chargingEquipmentId}`
        )
      )
    )
    historyModeInitializedRef.current = true
  }, [historyMode, equipmentList])

  // Check if selected equipment can be submitted (only from Draft status)
  const canSubmit = useMemo(() => {
    if (historyMode || selectedRows.length === 0) return false
    const selectedEquipment = equipmentList.filter((eq) =>
      selectedRows.includes(eq.chargingEquipmentId)
    )
    return selectedEquipment.every(
      (eq) => eq.status.status === 'Draft' || eq.status.status === 'Updated'
    )
  }, [historyMode, selectedRows, equipmentList])

  // Check if selected equipment can be returned to draft (only from Submitted status)
  const canReturnToDraft = useMemo(() => {
    if (historyMode || selectedRows.length === 0) return false
    const selectedEquipment = equipmentList.filter((eq) =>
      selectedRows.includes(eq.chargingEquipmentId)
    )
    return selectedEquipment.every((eq) =>
      isIDIR
        ? eq.status.status === 'Submitted'
        : eq.status.status === 'Submitted' || eq.status.status === 'Validated'
    )
  }, [historyMode, selectedRows, equipmentList, isIDIR])

  // Check if selected equipment can be validated (only from Submitted status)
  const canValidate = useMemo(() => {
    if (historyMode || selectedRows.length === 0) return false
    const selectedEquipment = equipmentList.filter((eq) =>
      selectedRows.includes(eq.chargingEquipmentId)
    )
    return selectedEquipment.every((eq) => eq.status.status === 'Submitted')
  }, [historyMode, selectedRows, equipmentList])

  // Check if selected equipment can be decommissioned (only from Validated status)
  const canSetToDecommission = useMemo(() => {
    if (historyMode || selectedRows.length === 0) return false
    const selectedEquipment = equipmentList.filter((eq) =>
      selectedRows.includes(eq.chargingEquipmentId)
    )
    return selectedEquipment.every((eq) => eq.status.status === 'Validated')
  }, [historyMode, selectedRows, equipmentList])

  // Handle row selection for bulk operations
  const handleSelectionChanged = useCallback((api: GridApi<BCGridRow>) => {
    const selectedNodes = api.getSelectedNodes()
    const selectedIds = selectedNodes
      .map((node) => node.data?.chargingEquipmentId)
      .filter((id): id is number => typeof id === 'number')
    setSelectedRows(selectedIds)
  }, [])

  // Toggle select all equipment by status (accepts a single status string or array of statuses)
  const handleToggleSelectByStatus = useCallback(
    (status: string | string[]) => {
      const statuses = Array.isArray(status) ? status : [status]
      const equipmentWithStatus = equipmentList.filter((equipment) =>
        statuses.includes(equipment.status.status)
      )
      const equipmentIds = equipmentWithStatus.map(
        (equipment) => equipment.chargingEquipmentId
      )

      // Check if all equipment of this status is already selected
      const allSelected =
        equipmentIds.length > 0 &&
        equipmentIds.every((id) => selectedRows.includes(id))

      let newSelection
      if (allSelected) {
        // Unselect all equipment of this status
        newSelection = selectedRows.filter((id) => !equipmentIds.includes(id))
      } else {
        // Select all equipment of this status (merge with existing selection)
        newSelection = [...new Set([...selectedRows, ...equipmentIds])]
      }

      setSelectedRows(newSelection)

      // Update grid selection
      if (gridRef.current) {
        gridRef.current.api.forEachNode((node) => {
          const id = node.data?.chargingEquipmentId
          const isSelected = typeof id === 'number' && newSelection.includes(id)
          node.setSelected(isSelected)
        })
      }
    },
    [equipmentList, selectedRows]
  )

  // Handle pagination changes
  const handlePaginationChange = useCallback(
    (newPaginationOptions: BCPaginationOptions) => {
      setPaginationOptions(newPaginationOptions)
      setSelectedRows([])
      setExpandedHistoryRows(new Set())
    },
    []
  )

  // Clear all selections and filters
  const handleClearFilters = useCallback(() => {
    setSelectedRows([])
    setExpandedHistoryRows(new Set())
    setPaginationOptions((prev) => ({
      ...prev,
      page: 1,
      size: 25,
      filters: [],
      sortOrders: []
    }))
    if (gridRef.current && gridRef.current.api) {
      gridRef.current.api.setFilterModel(null)
      gridRef.current.api.deselectAll()
    }
  }, [setPaginationOptions])

  const handleToggleHistory = useCallback(
    (registrationNumber: string | number) => {
      setExpandedHistoryRows((prev) => {
        const next = new Set(prev)
        if (next.has(registrationNumber)) {
          next.delete(registrationNumber)
        } else {
          next.add(registrationNumber)
        }
        return next
      })
    },
    []
  )

  // Navigate to create FSE page with siteId pre-selected
  const handleCreateFSE = useCallback(() => {
    navigate(`${ROUTES.REPORTS.LIST}/fse/add`, {
      state: {
        returnTo: location.pathname,
        chargingSiteId: parseInt(siteId!)
      }
    })
  }, [navigate, location.pathname, siteId])

  // Preserve the callback's original refresh triggers while satisfying deps.
  const bulkUpdateOriginalDependencies = [
    historyMode,
    selectedRows,
    siteId,
    bulkUpdateStatus,
    handleClearFilters,
    equipmentList,
    navigate
  ]
  const previousBulkUpdateDependenciesRef = useRef(
    bulkUpdateOriginalDependencies
  )
  const bulkUpdateClosureInputsRef = useRef({ refetch, t })
  if (
    bulkUpdateOriginalDependencies.some(
      (dependency, index) =>
        !Object.is(dependency, previousBulkUpdateDependenciesRef.current[index])
    )
  ) {
    previousBulkUpdateDependenciesRef.current = bulkUpdateOriginalDependencies
    bulkUpdateClosureInputsRef.current = { refetch, t }
  }
  const { refetch: refetchOnBulkUpdate, t: translateOnBulkUpdate } =
    bulkUpdateClosureInputsRef.current

  // Bulk status update handlers
  const handleBulkStatusUpdate = useCallback(
    async (newStatus: string) => {
      if (historyMode) return
      if (selectedRows.length === 0) return

      try {
        await bulkUpdateStatus({
          siteId: parseInt(siteId!),
          equipmentIds: selectedRows,
          newStatus
        })

        // If moving to Draft, check if all equipment on this site will now be Draft
        if (newStatus === 'Draft') {
          const allWillBeDraft = equipmentList.every(
            (eq) =>
              selectedRows.includes(eq.chargingEquipmentId) ||
              eq.status.status === 'Draft'
          )
          if (allWillBeDraft) {
            navigate(ROUTES.REPORTS.CHARGING_SITE.INDEX)
            return
          }
        }

        refetchOnBulkUpdate()
        handleClearFilters()
        alertRef.current?.triggerAlert({
          message: translateOnBulkUpdate('equipmentBulkUpdateSuccess'),
          severity: 'success'
        })
      } catch (error) {
        console.error('Failed to update equipment status:', error)
        const response =
          typeof error === 'object' && error !== null && 'response' in error
            ? error.response
            : undefined
        const detail =
          typeof response === 'object' &&
          response !== null &&
          'data' in response
            ? response.data
            : undefined
        const message =
          typeof detail === 'object' && detail !== null && 'detail' in detail
            ? detail.detail
            : error instanceof Error
              ? error.message
              : 'Unable to update equipment status.'
        alertRef.current?.triggerAlert({
          message:
            typeof message === 'string'
              ? message
              : 'Unable to update equipment status.',
          severity: 'error'
        })
      } finally {
        setModalData(null)
      }
    },
    [
      historyMode,
      selectedRows,
      siteId,
      bulkUpdateStatus,
      handleClearFilters,
      equipmentList,
      navigate,
      refetchOnBulkUpdate,
      translateOnBulkUpdate
    ]
  )

  const gridOptions = useMemo<GridOptions<BCGridRow>>(
    () => ({
      rowSelection: historyMode
        ? undefined
        : {
            checkboxes: true,
            mode: 'multiRow',
            headerCheckbox: true,
            isRowSelectable: (params) => {
              const status = params.data?.status
              const statusName =
                typeof status === 'object' &&
                status !== null &&
                'status' in status
                  ? status.status
                  : undefined
              return statusName !== 'Submitted' || Boolean(isIDIR)
            }
          },
      selectionColumnDef: historyMode
        ? undefined
        : {
            suppressHeaderMenuButton: true,
            pinned: 'left'
          },
      suppressRowClickSelection: !historyMode,
      onSelectionChanged: historyMode
        ? undefined
        : (event) => handleSelectionChanged(event.api),
      getRowId: (params) =>
        String(params.data?.rowKey || params.data?.chargingEquipmentId)
    }),
    [handleSelectionChanged, historyMode, isIDIR]
  )

  const handleCellClicked = useCallback(
    (params: CellClickedEvent<BCGridRow>) => {
      // For IDIR users, prevent navigation - they don't need edit access
      if (isIDIR || historyMode) {
        return
      }

      const colId = params?.column?.getColId?.()
      if (colId === 'ag-Grid-ControlsColumn') return
      const chargingEquipmentId = params.data?.chargingEquipmentId
      navigate(`${ROUTES.REPORTS.LIST}/fse/${chargingEquipmentId}/edit`, {
        state: {
          returnTo: location.pathname,
          chargingSiteId: siteId // Pass siteId to lock the Charging Site field
        }
      })
    },
    [navigate, siteId, isIDIR, historyMode, location.pathname]
  )

  // Build context for button configuration
  // Preserve the original memo refresh triggers for omitted context values.
  const buttonContextOriginalDependencies = [
    setModalData,
    equipmentList,
    selectedRows,
    isUpdating,
    canValidate,
    canReturnToDraft,
    canSubmit,
    canSetToDecommission,
    equipmentData?.chargingSiteStatus,
    equipmentData?.organizationId,
    currentUser?.userId,
    handleToggleSelectByStatus,
    handleBulkStatusUpdate,
    handleClearFilters,
    handleCreateFSE
  ]
  const previousButtonContextDependenciesRef = useRef(
    buttonContextOriginalDependencies
  )
  const buttonContextInputsRef = useRef({
    t,
    currentUser,
    hasAnyRole,
    hasRoles,
    chargingSiteStatus: equipmentData?.status?.status || 'Draft'
  })
  if (
    buttonContextOriginalDependencies.some(
      (dependency, index) =>
        !Object.is(
          dependency,
          previousButtonContextDependenciesRef.current[index]
        )
    )
  ) {
    previousButtonContextDependenciesRef.current =
      buttonContextOriginalDependencies
    buttonContextInputsRef.current = {
      t,
      currentUser,
      hasAnyRole,
      hasRoles,
      chargingSiteStatus: equipmentData?.status?.status || 'Draft'
    }
  }
  const buttonContextInputs = buttonContextInputsRef.current
  const buttonContext = useMemo(() => {
    return buildButtonContext({
      t: buttonContextInputs.t,
      setModalData,
      equipmentList,
      selectedRows,
      isUpdating,
      canValidate,
      canReturnToDraft,
      canSubmit,
      canSetToDecommission,
      chargingSiteStatus: buttonContextInputs.chargingSiteStatus,
      organizationId: equipmentData?.organizationId || null,
      currentUser: buttonContextInputs.currentUser,
      hasAnyRole: buttonContextInputs.hasAnyRole,
      hasRoles: (role) => buttonContextInputs.hasRoles?.(role ?? '') ?? false,
      handleToggleSelectByStatus,
      handleBulkStatusUpdate,
      handleClearFilters,
      handleCreateFSE
    })
  }, [
    buttonContextInputs,
    setModalData,
    equipmentList,
    selectedRows,
    isUpdating,
    canValidate,
    canReturnToDraft,
    canSubmit,
    canSetToDecommission,
    equipmentData?.organizationId,
    handleToggleSelectByStatus,
    handleBulkStatusUpdate,
    handleClearFilters,
    handleCreateFSE
  ])

  // Get configured buttons based on user role and context
  const availableButtons = useMemo(() => {
    if (historyMode) return []
    return equipmentButtonConfigFn(buttonContext)
  }, [buttonContext, historyMode])

  return (
    <>
      {/* Equipment Processing Section */}
      <Grid size={12} sx={{ mt: { xs: 2, md: 4 } }}>
        <BCBox sx={{ mb: 3 }}>
          <BCTypography variant="h6" color="primary">
            {historyMode
              ? t('historyGridTitle')
              : isIDIR
                ? t('equipmentProcessingTitle')
                : t('gridTitle')}
          </BCTypography>
          <BCTypography variant="body4" color="text" mt={1} component="div">
            {historyMode
              ? t('historyGridDescription')
              : isIDIR
                ? t('equipmentProcessingDescription')
                : t('gridDescription')}
          </BCTypography>
        </BCBox>
        <BCModal
          open={!!modalData}
          onClose={() => setModalData(null)}
          data={modalData}
        />
        {/* Dynamic Action Buttons Based on Role */}
        {availableButtons.length > 0 && (
          <Grid container spacing={2} sx={{ mb: 3 }}>
            {availableButtons.map((button) => (
              <Grid
                size={{
                  xs: 12,
                  sm: 6,
                  md: 12 / availableButtons.length
                }}
                key={button.id}
              >
                <BCButton
                  variant={button.variant as 'contained' | 'outlined'}
                  color={button.color}
                  type="button"
                  startIcon={button.startIcon}
                  onClick={button.handler}
                  disabled={button.disabled}
                  title={button.title}
                  fullWidth
                >
                  {button.label}
                </BCButton>
              </Grid>
            ))}
          </Grid>
        )}
        <BCAlert2 dismissible={true} ref={alertRef} data-test="alert-box" />

        {/* Data Grid */}
        <BCBox sx={{ width: '100%' }}>
          <BCGridViewer
            gridRef={gridRef}
            alertRef={alertRef}
            columnDefs={chargingEquipmentColDefs(t, isIDIR, {
              enableSelection: false,
              historyMode,
              onToggleHistory: handleToggleHistory,
              expandedRows: expandedHistoryRows,
              showIntendedUsers: true,
              showLocationFields: true,
              showPorts: true,
              showNotes: true
            })}
            queryData={
              historyMode
                ? {
                    ...equipmentQuery,
                    data: {
                      ...equipmentData,
                      equipments: visibleEquipmentRows,
                      pagination: {
                        ...(equipmentData?.pagination || {}),
                        total: visibleEquipmentRows.length
                      }
                    }
                  }
                : viewerQueryData
            }
            dataKey="equipments"
            getRowId={(params) =>
              String(params.data?.rowKey || params.data.chargingEquipmentId)
            }
            paginationOptions={paginationOptions}
            onPaginationChange={handlePaginationChange}
            onCellClicked={historyMode ? undefined : handleCellClicked}
            overlayNoRowsTemplate={t('chargingSite:noChargingEquipmentsFnd')}
            gridOptions={gridOptions}
            enableCopyButton={false}
            gridKey="charging-site-equipment"
            autoSizeStrategy={{
              type: 'fitCellContents',
              defaultMinWidth: 100,
              defaultMaxWidth: 600
            }}
            defaultColDef={{
              filter: false,
              sortable: true,
              resizable: true,
              minWidth: 100
            }}
            getRowStyle={(params) => {
              const row = params.data as ChargingEquipmentRow | undefined
              if (!historyMode) return undefined

              const style: Record<string, string | number> = {}
              if (row?.isHistoryVersion) {
                const backgroundColor = row.diff?.length
                  ? colors.alerts.warning.background
                  : '#f6f8fb'
                if (backgroundColor) style.backgroundColor = backgroundColor
              }
              if (row?.isHistoryGroupStart) {
                style.borderTop = `2px solid ${colors.grey[600]}`
              }
              if (row?.isHistoryGroupEnd) {
                style.borderBottom = `2px solid ${colors.grey[600]}`
              }
              return style
            }}
          />
        </BCBox>
      </Grid>
    </>
  )
}
