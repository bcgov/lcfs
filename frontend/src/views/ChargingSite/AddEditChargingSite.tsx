import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import BCTypography from '@/components/BCTypography'
import Grid2 from '@mui/material/Grid2'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import { faDownload, faUpload } from '@fortawesome/free-solid-svg-icons'

import { useTranslation } from 'react-i18next'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import BCBox from '@/components/BCBox'
import { BCGridEditor } from '@/components/BCDataGrid/BCGridEditor'
import { defaultColDef, chargingSiteColDefs } from './components/_schema'
import { v4 as uuid } from 'uuid'
import { ROUTES } from '@/routes/routes'
import { handleScheduleDelete, handleScheduleSave } from '@/utils/schedules'
import { isArrayEmpty } from '@/utils/array'
import { useApiService } from '@/services/useApiService'
import { apiRoutes } from '@/constants/routes/index'
import BCButton from '@/components/BCButton/index.jsx'
import ImportDialog from '@/components/ImportDialog'
import type { ImportHookOptions } from '@/components/ImportDialog'

import { FEATURE_FLAGS, isFeatureEnabled } from '@/constants/config'
import {
  useSaveChargingSite,
  useImportChargingSites,
  useGetChargingSitesImportJobStatus
} from '@/hooks/useChargingSite'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import type { AgGridReact } from 'ag-grid-react'
import type {
  BCGridEditContext,
  BCPaginationFilter,
  BCPaginationOptions
} from '@/components/BCDataGrid/types'
import type {
  FirstDataRenderedEvent,
  ColDef,
  GridOptions
} from 'ag-grid-community'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import type { ScheduleGridParams, ScheduleSaveParams } from '@/utils/schedules'
import type { BCGridRow } from '@/components/BCDataGrid/types'

interface ImportJobSummary {
  jobId?: string | number
  created: number
  progress: number
  status: string
  rejected: number
  skipped?: number
  errors: string[]
}

type ChargingSiteAlertHandle = FloatingAlertHandle & { clearAlert?: () => void }

const useChargingSitesImportStatus = (jobId: string | number | null) => {
  const query = useGetChargingSitesImportJobStatus(
    jobId === null ? null : String(jobId)
  )
  return {
    data: query.data as ImportJobSummary | undefined,
    refetch: async () => {
      await query.refetch()
    }
  }
}

const useChargingSitesImportHook = (
  organizationId: number | string | null | undefined,
  options: ImportHookOptions
) => {
  const mutation = useImportChargingSites(organizationId, {
    onSuccess: (data) => options.onSuccess(data),
    onError: options.onError
  })
  return { mutate: mutation.mutate }
}

type ChargingSiteRow = BCGridRow & {
  id?: string
  chargingSiteId?: number | string | null
  organizationId?: number | null
  siteName?: string
  status?: { status?: string }
  currentStatus?: string
  validationStatus?: string
  modified?: boolean
  [key: string]: unknown
}

interface AddEditChargingSiteProps {
  isEditMode?: boolean
  setIsEditMode?: (value: boolean) => void
  data?: ChargingSiteRow
  refetch?: () => unknown
}

// Sent even when blank so the backend can clear them (see onCellEditingStopped).
const ALLOCATING_ORG_FIELDS = [
  'allocatingOrganizationId',
  'allocatingOrganizationName'
]

export const AddEditChargingSite = (props: AddEditChargingSiteProps) => {
  const { isEditMode = false, setIsEditMode, data, refetch } = props
  const [rowData, setRowData] = useState<ChargingSiteRow[]>([])
  const gridRef = useRef<AgGridReact<BCGridRow> | null>(null)
  const [errors, setErrors] = useState<Record<string | number, string[]>>({})
  const [warnings, setWarnings] = useState<Record<string | number, string[]>>(
    {}
  )
  const [columnDefs, setColumnDefs] = useState<ColDef<BCGridRow>[]>([])
  const [isGridReady, setGridReady] = useState(false)
  const [isDownloading, setIsDownloading] = useState(false)
  const [isImportDialogOpen, setIsImportDialogOpen] = useState(false)
  const [isOverwrite, setIsOverwrite] = useState(false)
  const apiService = useApiService()

  const alertRef = useRef<ChargingSiteAlertHandle | null>(null)
  const importResultAppliedRef = useRef(false)
  const lastImportSummaryRef = useRef<ImportJobSummary | null>(null)
  const location = useLocation()
  const { siteId } = useParams()
  const { t } = useTranslation(['common', 'chargingSite'])

  const { data: currentUser, hasRoles } = useCurrentUser()

  const organizationId = useMemo(
    () => currentUser?.organization?.organizationId ?? null,
    [currentUser]
  )
  const navigate = useNavigate()

  const { mutateAsync: saveRow } = useSaveChargingSite(organizationId)

  const gridOptions = useMemo<GridOptions<BCGridRow>>(
    () => ({
      overlayNoRowsTemplate: t('chargingSite:noSitesFound')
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
    if (!isGridReady) return

    if (isEditMode && data && rowData.length === 0) {
      setRowData([{ ...data, id: uuid() }])
    } else if (!isEditMode && isArrayEmpty(rowData)) {
      setRowData([
        {
          id: uuid(),
          chargingSiteId: null,
          organizationId
        }
      ])
    }

    const gridApi = gridRef.current?.api

    const timeout = setTimeout(() => {
      const lastRowIndex = gridApi?.getLastDisplayedRowIndex?.()
      if (typeof lastRowIndex === 'number') {
        gridApi?.startEditingCell({
          rowIndex: lastRowIndex,
          colKey: 'siteName'
        })
      }
    }, 100)

    return () => clearTimeout(timeout)
  }, [isGridReady, isEditMode, data, rowData, organizationId])

  useEffect(() => {
    const updatedColumnDefs = chargingSiteColDefs(errors, warnings)
    setColumnDefs(updatedColumnDefs)
  }, [errors, warnings, isGridReady])

  const onFirstDataRendered = useCallback(
    (params: FirstDataRenderedEvent<BCGridRow>) => {
      params.api?.autoSizeAllColumns?.({ scaleUpToFitGridWidth: true })
    },
    []
  )

  const onCellEditingStopped = useCallback(
    async (params: BCGridEditContext<BCGridRow>) => {
      if (params.oldValue === params.newValue) return

      const siteRow = params.node.data as ChargingSiteRow

      params.node.updateData({
        ...siteRow,
        validationStatus: 'pending'
      })

      alertRef.current?.triggerAlert({
        message: 'Updating row...',
        severity: 'pending'
      })

      // Clean up null / empty values so unset fields are omitted from the
      // payload. The allocating organization fields are the exception: the
      // backend treats a missing key as "unchanged", so a cleared value must
      // be sent explicitly as null or the old value silently survives.
      const updatedData: ChargingSiteRow = {
        ...Object.entries(siteRow)
          .filter(([key, value]) => {
            if (ALLOCATING_ORG_FIELDS.includes(key)) return true
            return value !== null && value !== '' && value !== undefined
          })
          .reduce<Record<string, unknown>>((acc, [key, value]) => {
            acc[key] = ALLOCATING_ORG_FIELDS.includes(key)
              ? value === '' || value === undefined
                ? null
                : value
              : value
            return acc
          }, {}),
        currentStatus:
          siteRow.status?.status || siteRow.currentStatus || 'Draft',
        organizationId
      }

      const scheduleParams: ScheduleSaveParams<ChargingSiteRow> = {
        node: {
          data: siteRow,
          rowIndex: params.node.rowIndex
        },
        api: {
          forEachNode: (callback) =>
            params.api.forEachNode((node) => {
              if (node.data)
                callback({
                  data: node.data as ChargingSiteRow,
                  rowIndex: node.rowIndex
                })
            })
        }
      }
      const responseData = await handleScheduleSave({
        alertRef,
        idField: 'chargingSiteId',
        labelPrefix: 'chargingSite:columnLabels',
        params: scheduleParams,
        setErrors,
        setWarnings,
        saveRow: async (row) => {
          const response = await saveRow(row)
          return { data: response.data }
        },
        t,
        updatedData
      })

      // Only clear alert and set to valid if the save was successful
      if (responseData.validationStatus === 'success') {
        alertRef.current?.clearAlert?.()
        setRowData([responseData])
        params.node.updateData({ ...responseData, validationStatus: 'valid' })
        if (
          isEditMode &&
          siteId &&
          responseData?.chargingSiteId &&
          String(responseData.chargingSiteId) !== String(siteId)
        ) {
          navigate(
            ROUTES.REPORTS.CHARGING_SITE.VIEW.replace(
              ':siteId',
              String(responseData.chargingSiteId)
            ),
            { replace: true }
          )
        }
      } else {
        // Update with error/warning status but keep the alert visible
        params.node.updateData({ ...responseData })
      }
      params.api?.autoSizeAllColumns?.({ scaleUpToFitGridWidth: true })
    },
    [isEditMode, navigate, organizationId, saveRow, siteId, t]
  )

  const onAction = useCallback(
    async (action: string, params?: unknown) => {
      if (action !== 'delete') {
        return
      }

      const scheduleParams = params as ScheduleGridParams<ChargingSiteRow>

      const deletionSucceeded = await handleScheduleDelete(
        scheduleParams,
        'chargingSiteId',
        saveRow,
        alertRef,
        setRowData,
        {
          organizationId
        },
        'siteName' // First editable column for focus after clearing
      )

      if (
        deletionSucceeded &&
        isEditMode &&
        scheduleParams.node.data.chargingSiteId
      ) {
        const successMessage = t('chargingSite:messages.siteDeleted', {
          defaultValue: 'Charging site deleted successfully.'
        })

        navigate(ROUTES.REPORTS.CHARGING_SITE.INDEX, {
          replace: true,
          state: {
            message: successMessage,
            severity: 'success'
          }
        })
      }
    },
    [alertRef, isEditMode, navigate, organizationId, saveRow, setRowData, t]
  )

  const handleDownload = async () => {
    if (!organizationId) {
      return
    }

    try {
      setIsDownloading(true)
      const endpoint = apiRoutes.downloadChargingSitesTemplate.replace(
        ':orgID',
        organizationId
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
    importResultAppliedRef.current = false
    lastImportSummaryRef.current = null
  }

  const loadImportedChargingSites = useCallback(
    async (jobSummary: ImportJobSummary | null = null) => {
      if (jobSummary) {
        lastImportSummaryRef.current = jobSummary
      } else if (lastImportSummaryRef.current) {
        jobSummary = lastImportSummaryRef.current
      }

      const isGovernmentUser = hasRoles?.('Government')
      const createdCount = jobSummary?.created ?? null

      if (!isGovernmentUser && !organizationId) {
        return
      }

      if (createdCount === 0) {
        alertRef.current?.triggerAlert({
          message: t('chargingSite:importNoRows', {
            defaultValue: 'No charging sites were imported.'
          }),
          severity: 'info'
        })
        setRowData([
          {
            id: uuid(),
            chargingSiteId: null,
            organizationId,
            validationStatus: 'error',
            modified: true
          }
        ])
        setErrors({})
        setWarnings({})
        importResultAppliedRef.current = true
        return
      }

      if (!createdCount) {
        return
      }

      try {
        const paginationPayload: BCPaginationOptions & {
          filters: BCPaginationFilter[]
        } = {
          page: 1,
          size: createdCount,
          sortOrders: [
            {
              field: 'createDate',
              direction: 'desc'
            }
          ],
          filters: []
        }

        if (organizationId) {
          paginationPayload.filters.push({
            field: 'organizationId',
            filterType: 'number',
            type: 'equals',
            filter: organizationId
          })
        }

        const endpoint = isGovernmentUser
          ? apiRoutes.getAllChargingSites
          : apiRoutes.getAllChargingSitesByOrg.replace(':orgID', organizationId)

        const response = await apiService.post(endpoint, paginationPayload)
        const payload = response?.data ?? response
        const sites: ChargingSiteRow[] = payload?.chargingSites || []

        const limitedSites = sites.slice(0, createdCount).reverse()

        const formattedRows: ChargingSiteRow[] = limitedSites.map((site) => ({
          ...site,
          id: uuid(),
          organizationId: site.organizationId ?? organizationId,
          currentStatus: site.status?.status || site.currentStatus || 'Draft',
          validationStatus: 'valid',
          modified: false
        }))

        if (!isGovernmentUser) {
          formattedRows.push({
            id: uuid(),
            chargingSiteId: null,
            organizationId,
            validationStatus: 'error',
            modified: true
          })
        }

        setRowData(formattedRows)
        setErrors({})
        setWarnings({})
        importResultAppliedRef.current = true

        alertRef.current?.triggerAlert({
          message: t('chargingSite:importSuccess', {
            defaultValue: 'Charging sites have been refreshed.'
          }),
          severity: 'success'
        })
      } catch (error) {
        console.error('Error loading charging sites after import:', error)
        alertRef.current?.triggerAlert({
          message: t('chargingSite:importRefreshError', {
            defaultValue: 'Unable to refresh charging site data after import.'
          }),
          severity: 'error'
        })
      }
    },
    [apiService, organizationId, hasRoles, t, setErrors, setWarnings]
  )

  const handleImportComplete = () => {
    // Refresh the current data if in edit mode
    if (isEditMode && refetch) {
      refetch()
    } else if (
      !isEditMode &&
      !importResultAppliedRef.current &&
      lastImportSummaryRef.current
    ) {
      loadImportedChargingSites(lastImportSummaryRef.current)
    }
    // Close the dialog
    setIsImportDialogOpen(false)
  }

  const handleNavigateBack = useCallback(() => {
    if (isEditMode) {
      setIsEditMode?.(false)
      const latestSiteId = rowData?.[0]?.chargingSiteId
      if (latestSiteId && siteId && String(latestSiteId) !== String(siteId)) {
        navigate(
          ROUTES.REPORTS.CHARGING_SITE.VIEW.replace(
            ':siteId',
            String(latestSiteId)
          ),
          { replace: true }
        )
        return
      }
      refetch?.()
      return
    }

    navigate(ROUTES.REPORTS.CHARGING_SITE.INDEX)
  }, [isEditMode, navigate, refetch, rowData, setIsEditMode, siteId])

  const onAddRows = useCallback(
    (numRows: number) => {
      return Array.from({ length: numRows }).map(() => ({
        id: uuid(),
        organizationId,
        validationStatus: 'error',
        modified: true
      }))
    },
    [organizationId]
  )

  return (
    <Grid2 className="add-edit-charging-site-container">
      <div className="header">
        <BCTypography variant="h5" color="primary">
          {isEditMode ? data?.siteName : t('chargingSite:addNewSite')}
        </BCTypography>
        {!isEditMode && (
          <BCBox my={2.5} component="div">
            <BCTypography variant="body4" color="text" mt={0.5} component="div">
              {t('chargingSite:templateDescriptor')}
            </BCTypography>
          </BCBox>
        )}
      </div>
      {isFeatureEnabled(FEATURE_FLAGS.FSE_IMPORT_EXPORT) && !isEditMode && (
        <BCBox>
          <BCButton
            color="primary"
            variant="outlined"
            startIcon={<FontAwesomeIcon icon={faDownload} />}
            onClick={handleDownload}
            isLoading={isDownloading}
          >
            {t('common:importExport.export.btn')}
          </BCButton>
          <BCButton
            style={{ marginLeft: '12px' }}
            color="primary"
            variant="outlined"
            startIcon={<FontAwesomeIcon icon={faUpload} />}
            onClick={() => {
              openFileImportDialog(false)
            }}
          >
            {t('chargingSite:importBtn')}
          </BCButton>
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
          autoSizeStrategy={{
            type: 'fitCellContents',
            defaultMinWidth: 50,
            defaultMaxWidth: 600,
            scaleUpToFitGridWidth: true
          }}
          onCellEditingStopped={onCellEditingStopped}
          onAction={onAction}
          onFirstDataRendered={onFirstDataRendered}
          showAddRowsButton={!isEditMode}
          saveButtonProps={{
            enabled: true,
            text: t('common:saveReturnBtn'),
            onSave: handleNavigateBack
            // confirmText: t('report:incompleteReport'),
            // confirmLabel: t('report:returnToReport')
          }}
        />
      </BCBox>
      <ImportDialog
        open={isImportDialogOpen}
        close={handleImportComplete}
        complianceReportId={organizationId}
        isOverwrite={isOverwrite}
        importHook={useChargingSitesImportHook}
        getJobStatusHook={useChargingSitesImportStatus}
        onComplete={loadImportedChargingSites}
      />
    </Grid2>
  )
}
