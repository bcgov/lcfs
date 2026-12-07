import BCAlert, { BCAlert2 } from '@/components/BCAlert'
import BCBox from '@/components/BCBox'
import BCButton from '@/components/BCButton'
import { DownloadButton } from '@/components/DownloadButton'
import BCTypography from '@/components/BCTypography'
import { ROUTES } from '@/routes/routes'
import {
  faCheck,
  faBan,
  faSquareCheck
} from '@fortawesome/free-solid-svg-icons'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import Box from '@mui/material/Box'
import Grid from '@mui/material/Grid'
import Stack from '@mui/material/Stack'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import type { HTMLAttributes } from 'react'
import type {
  GetRowIdParams,
  RowClickedEvent,
  SelectionChangedEvent
} from 'ag-grid-community'
import type { AgGridReact } from 'ag-grid-react'
import type {
  BCGridRow,
  BCPaginationOptions
} from '@/components/BCDataGrid/types'
import type { BCAlert2Handle } from '@/components/BCAlert/BCAlert2'
import type { FilterSelectConfig } from '@/components/FilterToolbar/FilterToolbar'
import type { FilterToolbarPill } from '@/components/FilterToolbar/filterUtils'
import { chargingEquipmentColDefs } from '@/views/ChargingSite/components/_schema'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { govRoles } from '@/constants/roles'
import { useOrganizationNames } from '@/hooks/useOrganizations'
import '@/components/Loading'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { BulkActionModals } from './components/BulkActionModals'
import {
  useChargingEquipment,
  useDownloadChargingEquipment
} from '@/hooks/useChargingEquipment'

interface ChargingEquipmentRow extends BCGridRow {
  chargingEquipmentId?: number | string
  chargingSiteId?: number | string
  status?: string
}

interface OrganizationOption {
  organizationId: number | string
  name: string
  orgTypes?: string[]
  orgType?: string
  org_type?: string
}

interface SelectedOrganization {
  id: number | string | null
  label: string | null
}

type SelectMode = 'draft-updated' | 'validated'

const defaultSortModel = [{ field: 'updateDate', direction: 'desc' }]

const initialPaginationOptions = {
  page: 1,
  size: 25,
  sortOrders: defaultSortModel,
  filters: []
}

const EXCLUDED_ORG_TYPES = new Set([
  'exempted_supplier',
  'fuel_producer',
  'initiative_agreement_holder'
])

export const ChargingEquipment = () => {
  const { t } = useTranslation(['common', 'chargingEquipment', 'chargingSite'])
  const navigate = useNavigate()
  const location = useLocation()
  const gridRef = useRef<AgGridReact<BCGridRow> | null>(null)
  const alertRef = useRef<BCAlert2Handle | null>(null)
  const isProgrammaticSelection = useRef(false)
  const { hasAnyRole } = useCurrentUser()
  const isIDIR = hasAnyRole(...govRoles)

  // Alerts now use BCAlert2 via alertRef
  const [selectedRows, setSelectedRows] = useState<ChargingEquipmentRow[]>([])
  const [showSubmitModal, setShowSubmitModal] = useState(false)
  const [showDecommissionModal, setShowDecommissionModal] = useState(false)
  const [isExporting, setIsExporting] = useState(false)
  const [selectMode, setSelectMode] = useState<SelectMode | null>(null)

  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(initialPaginationOptions)

  // Organization filter state (for IDIR users)
  const [selectedOrg, setSelectedOrg] = useState<SelectedOrganization>(() => {
    const savedOrgFilter = sessionStorage.getItem('fse-index-orgFilter')
    if (savedOrgFilter) {
      try {
        return JSON.parse(savedOrgFilter) as SelectedOrganization
      } catch (error) {
        console.warn('Failed to parse saved organization filter:', error)
      }
    }
    return { id: null, label: null }
  })

  // Get organization names for IDIR users
  const { data: orgNames = [], isLoading: orgLoading } =
    useOrganizationNames<OrganizationOption>(
      null,
      { orgFilter: 'all' },
      { enabled: isIDIR }
    )

  const filteredOrgNames = useMemo(
    () =>
      (orgNames || []).filter((org) => {
        // Multi-type orgs (#4565): include the org if any of its types is
        // not excluded; fall back to the legacy single type.
        const orgTypeKeys = (
          org?.orgTypes?.length ? org.orgTypes : [org?.orgType || org?.org_type]
        )
          .filter(Boolean)
          .map((key) => String(key).toLowerCase())
        return (
          orgTypeKeys.length === 0 ||
          orgTypeKeys.some((key) => !EXCLUDED_ORG_TYPES.has(key))
        )
      }),
    [orgNames]
  )

  useEffect(() => {
    if (!selectedOrg.id) return
    const stillAvailable = filteredOrgNames.some(
      (org) => org.organizationId === selectedOrg.id
    )
    if (!stillAvailable) {
      setSelectedOrg({ id: null, label: null })
      sessionStorage.removeItem('fse-index-orgFilter')
    }
  }, [filteredOrgNames, selectedOrg.id])

  const renderOrganizationOption = useCallback(
    (
      props: HTMLAttributes<HTMLLIElement> & { key: string },
      option: unknown
    ) => {
      const name =
        typeof option === 'object' && option !== null && 'name' in option
          ? String(option.name)
          : ''
      return (
        <li {...props}>
          <Box display="flex" flexDirection="column">
            <BCTypography variant="body2">{name}</BCTypography>
          </Box>
        </li>
      )
    },
    []
  )

  // Enhanced organization change handler with caching
  const handleOrganizationChange = useCallback((option: unknown) => {
    const selectedOption =
      typeof option === 'object' &&
      option !== null &&
      'organizationId' in option
        ? (option as OrganizationOption)
        : null
    const id = selectedOption?.organizationId || null
    const label = selectedOption?.name || null
    const newSelectedOrg = { id, label }

    // Update state
    setSelectedOrg(newSelectedOrg)

    // Persist to session storage
    try {
      if (id && label) {
        sessionStorage.setItem(
          'fse-index-orgFilter',
          JSON.stringify(newSelectedOrg)
        )
      } else {
        sessionStorage.removeItem('fse-index-orgFilter')
      }
    } catch (error) {
      console.warn('Failed to update organization filter:', error)
    }
  }, [])

  // Find the selected organization object for the Autocomplete value
  const selectedOrgOption = useMemo(() => {
    if (!selectedOrg.id || !filteredOrgNames.length) return null
    return (
      filteredOrgNames.find((org) => org.organizationId === selectedOrg.id) ||
      null
    )
  }, [selectedOrg.id, filteredOrgNames])

  const filterToolbarConfig = useMemo<{
    selectFilters: FilterSelectConfig[]
    additionalPills: FilterToolbarPill[]
  } | null>(() => {
    if (!isIDIR) return null
    const selectFilters: FilterSelectConfig[] = [
      {
        id: 'organization',
        label: t('chargingEquipment:showFSEFor', 'Show FSE for:'),
        placeholder: t(
          'chargingEquipment:selectOrganization',
          'Select organization'
        ),
        value: selectedOrgOption,
        options: filteredOrgNames,
        onChange: (option: unknown) => handleOrganizationChange(option),
        getOptionLabel: (option: unknown) =>
          typeof option === 'object' && option !== null && 'name' in option
            ? String(option.name)
            : '',
        renderOption: renderOrganizationOption,
        isLoading: orgLoading,
        width: 320,
        isOptionEqualToValue: (option: unknown, value: unknown) => {
          if (
            typeof option !== 'object' ||
            option === null ||
            typeof value !== 'object' ||
            value === null ||
            !('organizationId' in option) ||
            !('organizationId' in value)
          ) {
            return false
          }
          return option.organizationId === value.organizationId
        }
      }
    ]

    const additionalPills: FilterToolbarPill[] =
      selectedOrg.id && selectedOrg.label
        ? [
            {
              id: `organization-${selectedOrg.id}`,
              label: t('common:Organization', 'Organization'),
              value: selectedOrg.label,
              type: 'select',
              onRemove: () => handleOrganizationChange(null)
            }
          ]
        : []

    return {
      selectFilters,
      additionalPills
    }
  }, [
    isIDIR,
    t,
    selectedOrgOption,
    filteredOrgNames,
    handleOrganizationChange,
    renderOrganizationOption,
    orgLoading,
    selectedOrg.id,
    selectedOrg.label
  ])

  // Include organization filter in pagination options for IDIR users
  const enhancedPaginationOptions = useMemo(() => {
    const options = { ...paginationOptions }
    if (isIDIR && selectedOrg.id) {
      // Add organization filter to the API request
      options.organizationId = selectedOrg.id
    }
    return options
  }, [paginationOptions, isIDIR, selectedOrg.id])

  const equipmentQuery = useChargingEquipment(enhancedPaginationOptions)
  const { isError, refetch } = equipmentQuery
  const { mutateAsync: downloadChargingEquipment } =
    useDownloadChargingEquipment()

  const {
    submitEquipment,
    decommissionEquipment,
    isSubmitting,
    isDecommissioning
  } = useChargingEquipment()

  // Check if we're on a nested route (like /new or /:id/edit)
  const isOnNestedRoute = location.pathname !== `${ROUTES.REPORTS.LIST}/fse`

  useEffect(() => {
    if (location.state?.message) {
      alertRef.current?.triggerAlert({
        message: location.state.message,
        severity: location.state.severity || 'info'
      })
      navigate(location.pathname, { replace: true, state: {} })
    }
  }, [location, navigate])

  const getRowId = useCallback((params: GetRowIdParams<BCGridRow>) => {
    return String(params.data.chargingEquipmentId)
  }, [])

  const defaultColDef = useMemo(
    () => ({
      floatingFilter: true,
      filter: 'agTextColumnFilter',
      filterParams: {
        filterOptions: ['contains'],
        suppressAndOrCondition: true
      },
      resizable: true,
      sortable: true
    }),
    []
  )

  const columnDefs = useMemo(
    () =>
      chargingEquipmentColDefs(t, isIDIR, {
        enableSelection: !isIDIR,
        showDateColumns: true,
        showIntendedUsers: true,
        showOrganizationColumn: isIDIR
      }),
    [t, isIDIR]
  )

  const handleNewFSE = () => {
    navigate(`${ROUTES.REPORTS.LIST}/fse/add`, {
      state: { returnTo: location.pathname }
    })
  }

  const handleSelectAllDraftUpdated = () => {
    // Ensure grid API is available
    const api = gridRef.current?.api
    if (!api) return

    if (selectMode === 'draft-updated') {
      // Deselect all
      isProgrammaticSelection.current = true
      api.deselectAll()
      setSelectMode(null)
      setTimeout(() => {
        isProgrammaticSelection.current = false
      }, 150)
    } else {
      // Select all Draft and Updated rows
      isProgrammaticSelection.current = true
      // Clear any existing selections first
      api.deselectAll()
      // Set mode state before starting selections
      setSelectMode('draft-updated')
      // Use a small delay to ensure deselectAll completes
      setTimeout(() => {
        api.forEachNode((node) => {
          const row = node.data as ChargingEquipmentRow | undefined
          if (row?.status === 'Draft' || row?.status === 'Updated') {
            node.setSelected(true)
          }
        })
        // Let ag-Grid finish emitting selection events before re-enabling handler logic
        setTimeout(() => {
          isProgrammaticSelection.current = false
        }, 150)
      }, 50)
    }
  }

  const handleSelectAllValidated = () => {
    // Ensure grid API is available
    const api = gridRef.current?.api
    if (!api) return

    if (selectMode === 'validated') {
      // Deselect all
      isProgrammaticSelection.current = true
      api.deselectAll()
      setSelectMode(null)
      setTimeout(() => {
        isProgrammaticSelection.current = false
      }, 150)
    } else {
      // Select all Validated rows
      isProgrammaticSelection.current = true
      // Clear any existing selections first
      api.deselectAll()
      // Set mode state before starting selections
      setSelectMode('validated')
      // Use a small delay to ensure deselectAll completes
      setTimeout(() => {
        api.forEachNode((node) => {
          const row = node.data as ChargingEquipmentRow | undefined
          if (row?.status === 'Validated') {
            node.setSelected(true)
          }
        })
        // Let ag-Grid finish emitting selection events before re-enabling handler logic
        setTimeout(() => {
          isProgrammaticSelection.current = false
        }, 150)
      }, 50)
    }
  }

  const handleRowClick = (
    params: RowClickedEvent<BCGridRow> & {
      column?: { getColId: () => string } | null
    }
  ) => {
    // Ignore clicks on the checkbox selection column
    const colId = params?.column?.getColId?.()
    if (colId === '__select__') return

    // Check if user is IDIR/government
    const isIDIR = hasAnyRole(...govRoles)

    const row = params.data as ChargingEquipmentRow | undefined
    if (!row) return
    const { chargingEquipmentId, chargingSiteId } = row

    if (isIDIR) {
      if (!chargingSiteId) return
      // For IDIR users, navigate to the charging site page for this FSE
      navigate(
        ROUTES.REPORTS.CHARGING_SITE.VIEW.replace(
          ':siteId',
          String(chargingSiteId)
        )
      )
      return
    }

    if (!chargingEquipmentId) return
    // For supplier users, navigate to edit route
    navigate(
      ROUTES.REPORTS.EDIT_FSE.replace(':fseId', String(chargingEquipmentId)),
      {
        state: { returnTo: location.pathname }
      }
    )
  }

  const handleSelectionChanged = (event: SelectionChangedEvent<BCGridRow>) => {
    const selectedNodes = event.api.getSelectedNodes()
    const selectedData = selectedNodes.flatMap((node) =>
      node.data ? [node.data as ChargingEquipmentRow] : []
    )
    setSelectedRows(selectedData)

    // Skip mode reconciliation while running programmatic select-all
    if (isProgrammaticSelection.current) return

    // Clear select mode if manual selection doesn't match the mode
    const allDraftUpdated = selectedData.every(
      (row) => row.status === 'Draft' || row.status === 'Updated'
    )
    const allValidated = selectedData.every((row) => row.status === 'Validated')

    if (!allDraftUpdated && selectMode === 'draft-updated') {
      setSelectMode(null)
    } else if (!allValidated && selectMode === 'validated') {
      setSelectMode(null)
    }
  }

  const handleBulkSubmit = async () => {
    // Only submit equipment with Draft or Updated status
    const equipmentIds = selectedRows
      .filter((row) => row.status === 'Draft' || row.status === 'Updated')
      .map((row) => row.chargingEquipmentId)

    if (equipmentIds.length === 0) {
      alertRef.current?.triggerAlert({
        message: 'No Draft or Updated equipment selected to submit',
        severity: 'warning'
      })
      return
    }

    try {
      const result = await submitEquipment(equipmentIds)
      alertRef.current?.triggerAlert({
        message:
          typeof result === 'object' && result !== null && 'message' in result
            ? String(result.message)
            : 'Equipment submitted',
        severity: 'success'
      })
      // Optimistically update grid statuses
      gridRef.current?.api?.forEachNode((node) => {
        const row = node.data as ChargingEquipmentRow | undefined
        if (
          row &&
          equipmentIds.includes(row.chargingEquipmentId) &&
          (row.status === 'Draft' || row.status === 'Updated')
        ) {
          node.updateData({ ...row, status: 'Submitted' })
        }
      })
      setShowSubmitModal(false)
      setSelectMode(null)
      refetch()
      gridRef.current?.api?.deselectAll()
    } catch (error) {
      alertRef.current?.triggerAlert({
        message:
          error instanceof Error ? error.message : 'Failed to submit equipment',
        severity: 'error'
      })
    }
  }

  const handleBulkDecommission = async () => {
    // Only decommission equipment with Validated status
    const equipmentIds = selectedRows
      .filter((row) => row.status === 'Validated')
      .map((row) => row.chargingEquipmentId)

    if (equipmentIds.length === 0) {
      alertRef.current?.triggerAlert({
        message: 'No Validated equipment selected to decommission',
        severity: 'warning'
      })
      return
    }

    try {
      const result = await decommissionEquipment(equipmentIds)
      alertRef.current?.triggerAlert({
        message:
          typeof result === 'object' && result !== null && 'message' in result
            ? String(result.message)
            : 'Equipment decommissioned',
        severity: 'success'
      })
      // Optimistically update grid statuses
      gridRef.current?.api?.forEachNode((node) => {
        const row = node.data as ChargingEquipmentRow | undefined
        if (
          row &&
          equipmentIds.includes(row.chargingEquipmentId) &&
          row.status === 'Validated'
        ) {
          node.updateData({ ...row, status: 'Decommissioned' })
        }
      })
      setShowDecommissionModal(false)
      setSelectMode(null)
      refetch()
      gridRef.current?.api?.deselectAll()
    } catch (error) {
      alertRef.current?.triggerAlert({
        message:
          error instanceof Error
            ? error.message
            : 'Failed to decommission equipment',
        severity: 'error'
      })
    }
  }

  const handleClearFilters = useCallback(() => {
    setPaginationOptions({ ...initialPaginationOptions })
    if (isIDIR) {
      handleOrganizationChange(null)
    }
  }, [isIDIR, handleOrganizationChange])

  const handleDownloadExcel = useCallback(async () => {
    setIsExporting(true)
    try {
      const requestPayload: BCPaginationOptions = {
        page: 1,
        size: 1000,
        sortOrders: paginationOptions?.sortOrders || [],
        filters: paginationOptions?.filters || []
      }

      if (isIDIR && selectedOrg.id) {
        requestPayload.organization_id = selectedOrg.id
      }

      await downloadChargingEquipment({ body: requestPayload })
    } catch (error) {
      alertRef.current?.triggerAlert({
        message:
          error instanceof Error
            ? error.message
            : 'Failed to download FSE Excel export.',
        severity: 'error'
      })
    } finally {
      setIsExporting(false)
    }
  }, [
    downloadChargingEquipment,
    paginationOptions?.sortOrders,
    paginationOptions?.filters,
    isIDIR,
    selectedOrg.id
  ])

  const canSubmit = selectedRows.some(
    (row) => row.status === 'Draft' || row.status === 'Updated'
  )

  const canDecommission = selectedRows.some((row) => row.status === 'Validated')

  if (isError) {
    return (
      <Grid container spacing={3}>
        <Grid item xs={12}>
          <BCTypography variant="h5" gutterBottom>
            {t('chargingEquipment:manageFSE')}
          </BCTypography>
          <BCAlert severity="error">
            {t('chargingEquipment:errorLoadingEquipment')}
            <br />
            <small>
              Please try refreshing the page. If the problem persists, contact
              support.
            </small>
          </BCAlert>
        </Grid>
      </Grid>
    )
  }

  return (
    <Grid container spacing={1}>
      {!isOnNestedRoute && (
        <Grid item xs={12}>
          <BCTypography variant="h5" gutterBottom color="primary">
            {isIDIR ? 'FSE index' : t('chargingEquipment:manageFSE')}
          </BCTypography>
          <BCTypography variant="body2" color="text.secondary" paragraph>
            {isIDIR
              ? 'Index of all FSE for all organizations. Processing FSE is done either through the charging site page or the compliance report.'
              : t('chargingEquipment:manageFSEDescription')}
          </BCTypography>
        </Grid>
      )}

      {!isOnNestedRoute && (
        <Grid item xs={12}>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} lg={7}>
              <Stack spacing={1} direction="row">
                {!isIDIR && (
                  <BCButton
                    variant="contained"
                    size="small"
                    color="primary"
                    onClick={handleNewFSE}
                  >
                    <BCTypography variant="subtitle2">
                      {t('chargingEquipment:newFSE')}
                    </BCTypography>
                  </BCButton>
                )}
                <DownloadButton
                  dataTest="download-fse-excel"
                  isDownloading={isExporting}
                  onDownload={handleDownloadExcel}
                  label="Download Excel"
                  downloadLabel="Generating Excel..."
                />
              </Stack>
            </Grid>
          </Grid>

          <BCBox sx={{ width: '100%', minHeight: 600, mt: 2 }}>
            <Box display="flex" justifyContent="space-between" mb={2} gap={2}>
              {!isIDIR ? (
                <Stack
                  direction={{ xs: 'column', sm: 'row' }}
                  spacing={2}
                  sx={{ flexWrap: 'wrap' }}
                >
                  <BCButton
                    variant="contained"
                    color="primary"
                    size="medium"
                    startIcon={<FontAwesomeIcon icon={faSquareCheck} />}
                    onClick={handleSelectAllDraftUpdated}
                  >
                    {t('chargingEquipment:selectAllDraftUpdated')}
                  </BCButton>

                  <BCButton
                    variant="contained"
                    color="primary"
                    size="medium"
                    startIcon={<FontAwesomeIcon icon={faSquareCheck} />}
                    onClick={handleSelectAllValidated}
                  >
                    {t('chargingEquipment:selectAllValidated')}
                  </BCButton>

                  <BCButton
                    variant="outlined"
                    color="primary"
                    size="medium"
                    startIcon={<FontAwesomeIcon icon={faCheck} />}
                    onClick={() => setShowSubmitModal(true)}
                    disabled={selectedRows.length === 0 || !canSubmit}
                  >
                    {t('chargingEquipment:submitSelected')}
                  </BCButton>

                  <BCButton
                    variant="outlined"
                    color="error"
                    size="medium"
                    startIcon={<FontAwesomeIcon icon={faBan} />}
                    onClick={() => setShowDecommissionModal(true)}
                    disabled={selectedRows.length === 0 || !canDecommission}
                  >
                    {t('chargingEquipment:setToDecommissioned')}
                  </BCButton>
                </Stack>
              ) : (
                <Box />
              )}
            </Box>

            <BCBox sx={{ width: '100%' }}>
              <BCGridViewer
                gridRef={gridRef}
                alertRef={alertRef}
                columnDefs={columnDefs}
                defaultColDef={defaultColDef}
                getRowId={getRowId}
                overlayLoadingTemplate="Loading FSE data..."
                overlayNoRowsTemplate="No FSE found"
                gridKey="charging-equipment"
                paginationOptions={paginationOptions}
                onPaginationChange={(opts) => setPaginationOptions(opts)}
                queryData={equipmentQuery}
                onRowClicked={handleRowClick}
                rowSelection="multiple"
                onSelectionChanged={handleSelectionChanged}
                suppressRowClickSelection={true}
                rowMultiSelectWithClick={false}
                filterToolbarConfig={filterToolbarConfig || undefined}
                onClearFilters={handleClearFilters}
              />
            </BCBox>
          </BCBox>
        </Grid>
      )}

      {!isOnNestedRoute && (
        <Grid item xs={12}>
          <BCAlert2 dismissible={true} ref={alertRef} data-test="alert-box" />
        </Grid>
      )}

      {!isOnNestedRoute && !isIDIR && (
        <BulkActionModals
          showSubmitModal={showSubmitModal}
          showDecommissionModal={showDecommissionModal}
          selectedCount={selectedRows.length}
          onSubmitConfirm={handleBulkSubmit}
          onDecommissionConfirm={handleBulkDecommission}
          onSubmitCancel={() => setShowSubmitModal(false)}
          onDecommissionCancel={() => setShowDecommissionModal(false)}
          isSubmitting={isSubmitting}
          isDecommissioning={isDecommissioning}
        />
      )}

      {/* Render nested routes (bulk add, single edit) */}
      <Outlet />
    </Grid>
  )
}
