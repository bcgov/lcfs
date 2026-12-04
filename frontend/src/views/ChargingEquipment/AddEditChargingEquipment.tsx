import { faArrowLeft } from '@fortawesome/free-solid-svg-icons'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import { yupResolver } from '@hookform/resolvers/yup'
import Box from '@mui/material/Box'
import '@mui/material/FormControl'
import '@mui/material/FormControlLabel'
import '@mui/material/FormLabel'
import Grid from '@mui/material/Grid'
import '@mui/material/InputLabel'
import '@mui/material/MenuItem'
import Paper from '@mui/material/Paper'
import '@mui/material/Radio'
import '@mui/material/RadioGroup'
import '@mui/material/Select'
import '@mui/material/TextField'
import '@mui/material/Chip'
import '@mui/material/OutlinedInput'
import '@mui/material/Checkbox'
import '@mui/material/ListItemText'
import BCTypography from '@/components/BCTypography'
import BCBox from '@/components/BCBox'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useForm } from 'react-hook-form'
import type { Resolver } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { bulkChargingEquipmentColDefs, defaultBulkColDef } from './_bulkSchema'
import { chargingEquipmentSchema } from './_formSchema'
import { createDuplicatedBulkRow, isRowValid } from './bulkRowHelpers'

import BCAlert, { BCAlert2 } from '@/components/BCAlert'
import type { BCAlert2Handle } from '@/components/BCAlert/BCAlert2'
import BCButton from '@/components/BCButton'
import { BCGridEditor } from '@/components/BCDataGrid/BCGridEditor'
import Loading from '@/components/Loading'
import { ROUTES } from '@/routes/routes'
import {
  useGetChargingEquipment,
  useCreateChargingEquipment,
  useUpdateChargingEquipment,
  useDeleteChargingEquipment,
  useChargingEquipmentMetadata,
  useChargingSites,
  useOrganizations,
  useHasAllocationAgreements
} from '@/hooks/useChargingEquipment'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { govRoles } from '@/constants/roles'
import { ExcelUpload } from './components/ExcelUpload'
import type { ImportSummary } from './components/ExcelUpload'
import { handleScheduleDelete, handleScheduleSave } from '@/utils/schedules'
import { useApiService } from '@/services/useApiService'
import { apiRoutes } from '@/constants/routes'
import { v4 as uuid } from 'uuid'
import type { AgGridReact } from 'ag-grid-react'
import type { GridApi } from 'ag-grid-community'
import type {
  BCGridEditContext,
  BCGridRow
} from '@/components/BCDataGrid/types'
import type { BulkChargingEquipmentRow } from './bulkRowHelpers'
import type { ScheduleGridApi, ScheduleGridParams } from '@/utils/schedules'

interface AddEditChargingEquipmentProps {
  mode?: 'single' | 'bulk'
}

interface ChargingEquipmentRecord extends BulkChargingEquipmentRow {
  id?: number | string
  chargingEquipmentId?: number | string | null
  intendedUses?: Array<{ endUseTypeId: number }>
  intendedUsers?: Array<{ endUserTypeId: number }>
  levelOfEquipmentName?: string
  deleted?: boolean
}

interface ImportApiEquipment extends ChargingEquipmentRecord {
  intendedUses?: Array<{ endUseTypeId: number }>
  intendedUsers?: Array<{ endUserTypeId: number }>
}

interface ChargingSiteOption {
  chargingSiteId: number
  siteName: string
  latitude?: number
  longitude?: number
}

interface EquipmentLevelOption {
  levelOfEquipmentId: number
  name: string
}

interface EndUseOption {
  endUseTypeId: number
  type: string
  typeName?: string
}

interface EndUserOption {
  endUserTypeId: number
  typeName: string
}

interface OrganizationOption {
  organizationId: number
  name: string
}

interface ChargingEquipmentGridActionParams {
  node: ScheduleGridParams<BulkChargingEquipmentRow>['node']
  api: ScheduleGridApi<BulkChargingEquipmentRow> & {
    applyTransaction: (transaction: {
      remove: BulkChargingEquipmentRow[]
    }) => unknown
  }
  data: BulkChargingEquipmentRow
  rowIndex?: number | null
}

interface ChargingEquipmentFormValues {
  chargingSiteId: string | number
  serialNumber: string
  manufacturer: string
  model: string
  levelOfEquipmentId: string | number
  ports: string
  notes: string
  latitude: string | number
  longitude: string | number
  intendedUseIds: Array<number | string>
  intendedUserIds: Array<number | string>
}

const toScheduleGridApi = (
  api: GridApi<BCGridRow>
): ScheduleGridApi<BulkChargingEquipmentRow> => ({
  forEachNode: (callback) =>
    api.forEachNode((node) => {
      const data = node.data as BulkChargingEquipmentRow | undefined
      if (data) {
        callback({
          data,
          updateData: (nextData) => node.updateData(nextData)
        })
      }
    })
})

const toErrorMessage = (error: unknown): string =>
  error instanceof Error ? error.message : 'An unexpected error occurred'

export const AddEditChargingEquipment = ({
  mode
}: AddEditChargingEquipmentProps) => {
  const { t } = useTranslation(['common', 'chargingEquipment'])
  const navigate = useNavigate()
  const alertRef = useRef<BCAlert2Handle>(null)
  const location = useLocation()
  // Route param is defined as :fseId in routes; use that
  const { fseId } = useParams()

  // Determine mode: 'single' (edit existing), 'bulk' (mass input)
  const operationMode = mode || (fseId ? 'single' : 'bulk')
  const isEdit = operationMode === 'single' && Boolean(fseId)
  const isBulkMode = operationMode === 'bulk'

  const { data: currentUser, hasAnyRole } = useCurrentUser()
  const apiService = useApiService()
  const userData = currentUser as
    | { organization?: { organizationId?: number } }
    | undefined
  const organizationId = userData?.organization?.organizationId

  // Check if user is IDIR/government - they should not access this component
  useEffect(() => {
    const isIDIR = hasAnyRole(...govRoles)
    if (isIDIR) {
      // Redirect IDIR users back to the main FSE list
      navigate(ROUTES.REPORTS.LIST + '/fse', {
        replace: true,
        state: {
          message:
            'IDIR users cannot edit FSE equipment directly. Use the FSE processing workflow through charging sites.',
          severity: 'info'
        }
      })
    }
  }, [hasAnyRole, navigate])

  // Hooks for data and mutations
  const equipmentQuery = useGetChargingEquipment(fseId)
  const equipment = equipmentQuery.data as ChargingEquipmentRecord | undefined
  const { isLoading: equipmentLoading, isError: equipmentError } =
    equipmentQuery

  const {
    levels: untypedLevels,
    endUseTypes: untypedEndUseTypes,
    endUserTypes: untypedEndUserTypes,
    isLoading: metadataLoading
  } = useChargingEquipmentMetadata()
  const levels = untypedLevels as EquipmentLevelOption[]
  const endUseTypes = untypedEndUseTypes as EndUseOption[]
  const endUserTypes = untypedEndUserTypes as EndUserOption[]

  const chargingSitesQuery = useChargingSites()
  const chargingSites = chargingSitesQuery.data as
    | ChargingSiteOption[]
    | undefined
  const { isLoading: sitesLoading } = chargingSitesQuery
  const organizationsQuery = useOrganizations()
  const organizations = organizationsQuery.data as
    | OrganizationOption[]
    | undefined
  const { isLoading: orgsLoading } = organizationsQuery
  useHasAllocationAgreements()

  const createMutation = useCreateChargingEquipment()
  const updateMutation = useUpdateChargingEquipment()
  const deleteMutation = useDeleteChargingEquipment()

  // Bulk mode state (grid-based input like Charging Site/FSE)
  const [bulkData, setBulkData] = useState<BulkChargingEquipmentRow[]>([])
  const [singleRowData, setSingleRowData] = useState<
    BulkChargingEquipmentRow[]
  >([])
  useMemo(
    () =>
      bulkData.some(
        (row) => !row.chargingEquipmentId && !row.charging_equipment_id
      ),
    [bulkData]
  )
  const [gridErrors, setGridErrors] = useState<Record<string, string[]>>({})
  const [gridWarnings, setGridWarnings] = useState<Record<string, string[]>>({})
  const gridRef = useRef<AgGridReact<BulkChargingEquipmentRow>>(null)
  const lastImportJobIdRef = useRef<string | number | null>(null)

  // Get pre-populated charging site ID from location state
  const prePopulatedChargingSiteId = location.state?.chargingSiteId || null

  // Lock the Charging Site field only when coming from a Charging Site page
  // (indicated by having a chargingSiteId in the location state)
  const isChargingSiteLocked = Boolean(prePopulatedChargingSiteId)

  // Navigate back to origin page or default to Manage FSE
  const navigateBack = useCallback(() => {
    navigate(location.state?.returnTo || `${ROUTES.REPORTS.LIST}/fse`)
  }, [navigate, location.state?.returnTo])

  const handleCancel = useCallback(() => {
    navigateBack()
  }, [navigateBack])

  const loadImportedChargingEquipment = useCallback(
    async (summary: ImportSummary | null = null) => {
      const createdCount = summary?.created ?? 0

      if (!organizationId) {
        alertRef.current?.triggerAlert({
          message: t('chargingEquipment:importMissingOrg', {
            defaultValue:
              'Organization information is required before refreshing imported equipment.'
          }),
          severity: 'error'
        })
        return
      }

      if (!createdCount) {
        alertRef.current?.triggerAlert({
          message: t('chargingEquipment:importNoRows', {
            defaultValue: 'No charging equipment rows were imported.'
          }),
          severity: 'info'
        })
        return
      }

      try {
        const payload = {
          page: 1,
          size: createdCount,
          sort_orders: [
            {
              field: 'create_date',
              direction: 'desc'
            }
          ],
          filters: [],
          organization_id: organizationId
        }

        const response = await apiService.post(
          apiRoutes.chargingEquipment.list,
          payload
        )
        const payloadData = response?.data ?? response
        const equipments: ImportApiEquipment[] =
          payloadData?.items ?? payloadData?.data?.items ?? []
        const limitedItems = equipments.slice(0, createdCount).reverse()

        if (!limitedItems.length) {
          alertRef.current?.triggerAlert({
            message: t('chargingEquipment:importNoRows', {
              defaultValue: 'No charging equipment records were returned.'
            }),
            severity: 'info'
          })
          return
        }

        const formattedRows: BulkChargingEquipmentRow[] = limitedItems.map(
          (item) => {
            const levelMatch = (levels || []).find(
              (level) =>
                level?.name?.toLowerCase() ===
                (item?.levelOfEquipmentName || '').toLowerCase()
            )

            return {
              id: item?.chargingEquipmentId ?? uuid(),
              chargingEquipmentId: item?.chargingEquipmentId ?? null,
              chargingSiteId: item?.chargingSiteId ?? '',
              serialNumber: item?.serialNumber ?? '',
              manufacturer: item?.manufacturer ?? '',
              model: item?.model ?? '',
              levelOfEquipmentId:
                levelMatch?.levelOfEquipmentId ??
                item?.levelOfEquipmentId ??
                '',
              ports: item?.ports ?? '',
              latitude: item?.latitude ?? 0,
              longitude: item?.longitude ?? 0,
              notes: item?.notes ?? '',
              intendedUseIds: (item?.intendedUses || []).map((use) =>
                Number(use?.endUseTypeId)
              ),
              intendedUserIds: (item?.intendedUsers || []).map((user) =>
                Number(user?.endUserTypeId)
              ),
              status: item?.status || 'Draft',
              registrationNumber: item?.registrationNumber || '',
              validationStatus: 'valid',
              modified: false
            }
          }
        )

        setBulkData(formattedRows)
        setGridErrors({})
        setGridWarnings({})

        alertRef.current?.triggerAlert({
          message: t('chargingEquipment:importRefreshSuccess', {
            count: createdCount,
            rejected: summary?.rejected ?? 0,
            defaultValue:
              (summary?.rejected ?? 0) > 0
                ? `${createdCount} rows imported, ${summary?.rejected ?? 0} rejected.`
                : `${createdCount} charging equipment rows imported.`
          }),
          severity: (summary?.rejected ?? 0) > 0 ? 'warning' : 'success'
        })
      } catch (error: unknown) {
        console.error('Error loading charging equipment after import:', error)
        alertRef.current?.triggerAlert({
          message:
            (typeof error === 'object' && error !== null && 'response' in error
              ? (error.response as { data?: { detail?: string } })?.data?.detail
              : undefined) ||
            t('chargingEquipment:importRefreshError', {
              defaultValue:
                'Unable to refresh charging equipment data after import.'
            }),
          severity: 'error'
        })
      }
    },
    [
      alertRef,
      apiService,
      organizationId,
      levels,
      setBulkData,
      setGridErrors,
      setGridWarnings,
      t
    ]
  )

  const handleImportComplete = useCallback(
    (summary: ImportSummary) => {
      if (summary.jobId && summary.jobId === lastImportJobIdRef.current) {
        return
      }
      if (summary.jobId) {
        lastImportJobIdRef.current = summary.jobId
      }
      loadImportedChargingEquipment(summary)
    },
    [loadImportedChargingEquipment]
  )

  // Unified save handler for grid rows (create/update/delete)
  const saveRow = useCallback(
    async (data: BulkChargingEquipmentRow) => {
      // Map API shape; when editing existing, backend uses id param
      if (data.deleted) {
        if (data.chargingEquipmentId) {
          await deleteMutation.mutateAsync(
            parseInt(String(data.chargingEquipmentId), 10)
          )
        }
        return { data: { chargingEquipmentId: data.chargingEquipmentId } }
      }

      if (data.chargingEquipmentId) {
        const updated = await updateMutation.mutateAsync({
          id: parseInt(String(data.chargingEquipmentId), 10),
          data
        })
        return { data: updated }
      }

      const created = await createMutation.mutateAsync(data)
      return { data: created }
    },
    [createMutation, updateMutation, deleteMutation]
  )

  // Grid event handlers
  const handleCellEditingStopped = useCallback(
    async (params: BCGridEditContext) => {
      if (params.oldValue === params.newValue) return
      const rowData = params.node.data as BulkChargingEquipmentRow | undefined
      if (!rowData) return

      const updatedData: ChargingEquipmentRecord = {
        ...Object.entries(rowData)
          .filter(
            ([, value]) => value !== null && value !== '' && value !== undefined
          )
          .reduce<Record<string, unknown>>((acc, [key, value]) => {
            acc[key] = value
            return acc
          }, {}),
        chargingEquipmentId: equipment?.chargingEquipmentId,
        status: equipment?.status || 'Draft'
      }

      const canEdit =
        !isEdit ||
        (equipment?.status &&
          ['Draft', 'Updated', 'Validated'].includes(equipment.status))
      if (!canEdit) return

      // Validate required fields before saving
      if (!isRowValid(rowData)) {
        params.node.updateData({
          ...rowData,
          validationStatus: 'error'
        })
        setGridErrors({
          [String(rowData.id)]: ['intendedUseIds', 'intendedUserIds']
        })
        alertRef.current?.triggerAlert({
          message: t('chargingEquipment:validation.fillRequiredFields'),
          severity: 'error'
        })
        return
      }

      try {
        const responseData = await handleScheduleSave({
          alertRef,
          idField: 'chargingEquipmentId',
          labelPrefix: 'chargingEquipment',
          params: {
            node: { data: rowData },
            api: toScheduleGridApi(params.api)
          },
          setErrors: setGridErrors,
          setWarnings: setGridWarnings,
          saveRow,
          t,
          updatedData
        })

        params.node.updateData(responseData)
        setSingleRowData([responseData])

        // Only show success if save actually succeeded
        // (handleScheduleSave sets validationStatus on error/warning)
        if (
          responseData.validationStatus === 'success' ||
          !responseData.validationStatus
        ) {
          alertRef.current?.triggerAlert({
            message: isEdit
              ? t('chargingEquipment:updateSuccess')
              : t('chargingEquipment:createSuccess'),
            severity: 'success'
          })
        }
      } catch (error: unknown) {
        alertRef.current?.triggerAlert({
          message: toErrorMessage(error) || 'Failed to save equipment',
          severity: 'error'
        })
      }
    },
    [equipment, isEdit, alertRef, saveRow, t]
  )

  const handleGridAction = useCallback(
    async (action: string, params: unknown) => {
      if (
        typeof params !== 'object' ||
        params === null ||
        !('node' in params)
      ) {
        return
      }
      const gridParams = params as ChargingEquipmentGridActionParams
      if (action === 'delete' && isEdit && equipment?.status === 'Draft') {
        try {
          await handleScheduleDelete(
            gridParams,
            'chargingEquipmentId',
            deleteMutation.mutateAsync,
            alertRef,
            () => {},
            {}
          )
          handleCancel()
        } catch (error: unknown) {
          alertRef.current?.triggerAlert({
            message: toErrorMessage(error) || 'Failed to delete equipment',
            severity: 'error'
          })
        }
      }
    },
    [isEdit, equipment, deleteMutation.mutateAsync, handleCancel]
  )

  // Form setup with react-hook-form and yup validation
  const { reset } = useForm<ChargingEquipmentFormValues>({
    resolver: yupResolver(
      chargingEquipmentSchema
    ) as Resolver<ChargingEquipmentFormValues>,
    defaultValues: {
      chargingSiteId: '',
      serialNumber: '',
      manufacturer: '',
      model: '',
      levelOfEquipmentId: '',
      ports: '',
      notes: '',
      latitude: 0,
      longitude: 0,
      intendedUseIds: [],
      intendedUserIds: []
    }
  })

  // Load equipment data into form when editing
  useEffect(() => {
    if (isEdit && equipment) {
      reset({
        chargingSiteId: equipment.chargingSiteId || '',
        serialNumber: equipment.serialNumber || '',
        manufacturer: equipment.manufacturer || '',
        model: equipment.model || '',
        levelOfEquipmentId: equipment.levelOfEquipmentId || '',
        ports: equipment.ports || '',
        notes: equipment.notes || '',
        latitude: equipment.latitude || 0,
        longitude: equipment.longitude || 0,
        intendedUseIds:
          equipment.intendedUses?.map((use) => use.endUseTypeId) || [],
        intendedUserIds:
          equipment.intendedUsers?.map((user) => user.endUserTypeId) || []
      })
    }
  }, [equipment, reset, isEdit])

  // Handle form submission

  // Handle delete

  // Default empty row template
  const getEmptyRow = useCallback(
    (id: string | number = uuid()): BulkChargingEquipmentRow => {
      const chargingSiteIdValue = prePopulatedChargingSiteId
        ? Number(prePopulatedChargingSiteId)
        : ''

      const row = {
        id,
        chargingSiteId: chargingSiteIdValue,
        serialNumber: '',
        manufacturer: '',
        model: '',
        levelOfEquipmentId: '',
        ports: '',
        latitude: 0,
        longitude: 0,
        notes: '',
        intendedUseIds: [],
        intendedUserIds: [],
        registrationNumber: ''
      }

      // If charging site is pre-populated, also set the lat/long from the site
      if (prePopulatedChargingSiteId && chargingSites) {
        const site = chargingSites.find(
          (s) => s.chargingSiteId === Number(prePopulatedChargingSiteId)
        )
        if (site) {
          row.latitude = site.latitude || 0
          row.longitude = site.longitude || 0
        }
      }

      return row
    },
    [prePopulatedChargingSiteId, chargingSites]
  )

  const buildSingleRowData = useCallback(
    (equipmentData: ChargingEquipmentRecord = {}): BulkChargingEquipmentRow => {
      const baseId =
        equipmentData?.chargingEquipmentId ?? equipmentData?.id ?? uuid()

      return {
        id: baseId,
        chargingEquipmentId: equipmentData?.chargingEquipmentId,
        chargingSiteId: equipmentData?.chargingSiteId || '',
        serialNumber: equipmentData?.serialNumber || '',
        manufacturer: equipmentData?.manufacturer || '',
        model: equipmentData?.model || '',
        levelOfEquipmentId: equipmentData?.levelOfEquipmentId || '',
        ports: equipmentData?.ports || '',
        latitude: equipmentData?.latitude || 0,
        longitude: equipmentData?.longitude || 0,
        notes: equipmentData?.notes || '',
        intendedUseIds:
          equipmentData?.intendedUses?.map((use) => use.endUseTypeId) ||
          equipmentData?.intendedUseIds ||
          [],
        intendedUserIds:
          equipmentData?.intendedUsers?.map((user) => user.endUserTypeId) ||
          equipmentData?.intendedUserIds ||
          [],
        status: equipmentData?.status || 'Draft',
        registrationNumber: equipmentData?.registrationNumber || ''
      }
    },
    []
  )

  // Bulk mode handlers
  const handleAddRow = useCallback(() => {
    setBulkData((prev) => [...prev, getEmptyRow()])
  }, [getEmptyRow])

  // Auto-create one row on load to match Charging Site UX
  useEffect(() => {
    if (isBulkMode && bulkData.length === 0 && !sitesLoading) {
      handleAddRow()
    }
  }, [isBulkMode, bulkData.length, handleAddRow, sitesLoading])

  useEffect(() => {
    if (isBulkMode) {
      setSingleRowData([])
      return
    }

    if (isEdit && equipment) {
      setSingleRowData([buildSingleRowData(equipment)])
    } else if (!isEdit && !equipmentLoading) {
      setSingleRowData([buildSingleRowData()])
    }
  }, [buildSingleRowData, equipment, equipmentLoading, isBulkMode, isEdit])

  const handleBulkSave = async () => {
    try {
      const rowData: BulkChargingEquipmentRow[] = []
      gridRef.current?.api?.forEachNode((node) => {
        if (node.data) rowData.push(node.data)
      })
      const hasActiveImport = rowData.some((row) => row.isImportPending)
      if (hasActiveImport) {
        alertRef.current?.triggerAlert({
          message: t('chargingEquipment:importInProgressWarning'),
          severity: 'info'
        })
        return
      }

      const pendingRows = rowData.filter((row) => row.isImportPending)
      if (pendingRows.length > 0) {
        alertRef.current?.triggerAlert({
          message: t('chargingEquipment:importInProgressWarning'),
          severity: 'info'
        })
        return
      }

      const validRows = rowData.filter(isRowValid)

      if (validRows.length === 0) {
        alertRef.current?.triggerAlert({
          message: t('chargingEquipment:validation.fillRequiredFields'),
          severity: 'warning'
        })
        return
      }

      const rowsToSave = validRows.filter(
        (row) => !row.chargingEquipmentId && !row.charging_equipment_id
      )

      if (rowsToSave.length === 0) {
        // All rows already saved, just navigate back to origin
        navigateBack()
        return
      }

      await Promise.all(rowsToSave.map((row) => saveRow(row)))

      alertRef.current?.triggerAlert({
        message: `Successfully saved ${rowsToSave.length} charging equipment entries.`,
        severity: 'success'
      })

      navigateBack()
    } catch (error: unknown) {
      alertRef.current?.triggerAlert({
        message: toErrorMessage(error) || 'Error saving bulk data',
        severity: 'error'
      })
    }
  }

  const handleBulkGridActions = useCallback(
    async (action: string, params: unknown) => {
      if (
        typeof params !== 'object' ||
        params === null ||
        !('node' in params) ||
        !('api' in params) ||
        !('data' in params)
      ) {
        return null
      }
      const gridParams = params as ChargingEquipmentGridActionParams
      if (action === 'delete') {
        const hasPersistedId =
          Boolean(gridParams.node.data?.chargingEquipmentId) ||
          Boolean(gridParams.node.data?.charging_equipment_id)

        if (!hasPersistedId) {
          gridParams.api.applyTransaction({ remove: [gridParams.node.data] })
          setBulkData((prevRows = []) => {
            const filtered = prevRows.filter(
              (row) => row.id !== gridParams.data.id
            )
            if (filtered.length === 0) {
              return [getEmptyRow()]
            }
            return filtered
          })
          return null
        }

        await handleScheduleDelete(
          gridParams,
          'chargingEquipmentId',
          saveRow,
          alertRef,
          setBulkData,
          getEmptyRow()
        )
        return null
      }

      if (action === 'duplicate') {
        let duplicatedRow = null
        setBulkData((prevRows) => {
          const existingRows = prevRows || []
          const nextRow = createDuplicatedBulkRow(gridParams.data, existingRows)
          const updatedRows = [...existingRows]
          const insertIndex = existingRows.findIndex(
            (row) => row.id === gridParams.data.id
          )
          const targetIndex =
            insertIndex === -1 ? updatedRows.length : insertIndex + 1
          updatedRows.splice(targetIndex, 0, nextRow)
          duplicatedRow = nextRow
          return updatedRows
        })

        return {
          add: duplicatedRow ? [duplicatedRow] : [],
          addIndex:
            typeof gridParams.rowIndex === 'number'
              ? gridParams.rowIndex + 1
              : undefined
        }
      }

      return null
    },
    [alertRef, getEmptyRow, saveRow, setBulkData]
  )

  if (equipmentLoading || metadataLoading || sitesLoading || orgsLoading) {
    return <Loading />
  }

  if (isEdit && equipmentError) {
    return (
      <BCAlert severity="error">{t('chargingEquipment:loadError')}</BCAlert>
    )
  }

  const canEdit = Boolean(
    !isEdit ||
    (equipment?.status &&
      ['Draft', 'Updated', 'Validated'].includes(equipment.status))
  )

  const containerSx = { width: '100%', px: { xs: 2, md: 3 } }

  // Render bulk mode
  if (isBulkMode) {
    return (
      <BCBox sx={containerSx}>
        <Grid container spacing={3}>
          <Grid item xs={12}>
            <Box
              display="flex"
              justifyContent="space-between"
              alignItems="center"
              flexWrap="wrap"
              gap={2}
              mb={0}
            >
              <BCTypography variant="h5" color="primary">
                {t('chargingEquipment:newFSE')}
              </BCTypography>
              <BCButton
                variant="outlined"
                startIcon={<FontAwesomeIcon icon={faArrowLeft} />}
                onClick={handleCancel}
              >
                {t('common:back')}
              </BCButton>
            </Box>
          </Grid>

          <Grid item xs={12}>
            <Paper sx={{ p: 3 }}>
              {!isChargingSiteLocked && (
                <>
                  <BCTypography variant="h6" gutterBottom color="primary">
                    {t('chargingEquipment:bulkInputTitle')}
                  </BCTypography>
                  <BCTypography
                    variant="body2"
                    color="text.secondary"
                    paragraph
                  >
                    {t('chargingEquipment:bulkInputDescription')}
                  </BCTypography>

                  <ExcelUpload
                    chargingSites={chargingSites}
                    levels={levels}
                    endUseTypes={endUseTypes}
                    endUserTypes={endUserTypes}
                    organizationId={organizationId}
                    onImportComplete={handleImportComplete}
                  />
                </>
              )}

              <BCGridEditor
                gridRef={gridRef}
                rowData={bulkData}
                columnDefs={bulkChargingEquipmentColDefs(
                  chargingSites,
                  organizations,
                  levels,
                  endUseTypes,
                  endUserTypes,
                  gridErrors,
                  gridWarnings,
                  { enableDuplicate: true },
                  true,
                  true,
                  isChargingSiteLocked
                )}
                defaultColDef={defaultBulkColDef}
                stopEditingWhenCellsLoseFocus
                onCellEditingStopped={async (params) => {
                  if (params.oldValue === params.newValue) return
                  const rowData = params.node.data as
                    | BulkChargingEquipmentRow
                    | undefined
                  if (!rowData) return

                  const pendingRowData = {
                    ...rowData,
                    validationStatus: 'pending'
                  }
                  params.node.updateData(pendingRowData)

                  const updatedData: BulkChargingEquipmentRow = {
                    ...Object.entries(pendingRowData)
                      .filter(
                        ([, value]) =>
                          value !== null && value !== '' && value !== undefined
                      )
                      .reduce<Record<string, unknown>>((acc, [key, value]) => {
                        acc[key] = value
                        return acc
                      }, {}),
                    chargingEquipmentId: pendingRowData.chargingEquipmentId,
                    status: 'Draft'
                  }

                  const responseData = await handleScheduleSave({
                    alertRef,
                    idField: 'chargingEquipmentId',
                    labelPrefix: 'chargingEquipment',
                    params: {
                      node: { data: pendingRowData },
                      api: toScheduleGridApi(params.api)
                    },
                    setErrors: setGridErrors,
                    setWarnings: setGridWarnings,
                    saveRow,
                    t,
                    updatedData
                  })

                  params.node.updateData(responseData)

                  // Update bulkData state with the saved data including chargingEquipmentId
                  const updatedBulkData = [...bulkData]
                  const rowIndex = updatedBulkData.findIndex(
                    (row) => row.id === rowData.id
                  )
                  if (rowIndex >= 0) {
                    updatedBulkData[rowIndex] = responseData
                    setBulkData(updatedBulkData)
                  }
                }}
                onCellValueChanged={(params) => {
                  const updatedData = [...bulkData]
                  const rowIndex = updatedData.findIndex(
                    (row) => row.id === params.data.id
                  )
                  if (rowIndex >= 0) {
                    updatedData[rowIndex] = params.data
                    setBulkData(updatedData)
                  }
                }}
                onAction={handleBulkGridActions}
                onAddRows={(numRows) =>
                  Array.from({ length: numRows }, () => getEmptyRow())
                }
                saveButtonProps={{
                  enabled: true,
                  text: t('chargingEquipment:saveAndReturn'),
                  onSave: handleBulkSave,
                  confirmText: 'You have unsaved or invalid rows.',
                  confirmLabel: 'Save and return'
                }}
                suppressRowClickSelection={true}
              />

              <Box display="flex" gap={2} mt={2}>
                <BCButton variant="outlined" onClick={handleCancel}>
                  {t('common:back')}
                </BCButton>
              </Box>
            </Paper>
          </Grid>

          <Grid item xs={12}>
            <BCAlert2 ref={alertRef} dismissible={true} sx={{ mb: 1 }} />
          </Grid>
        </Grid>
      </BCBox>
    )
  }

  // Render single edit mode (simpler styling and conditional read-only per status)
  // Match Charging Site add/edit container layout
  return (
    <BCBox sx={containerSx}>
      <Grid container spacing={1}>
        <Grid item xs={12}>
          <BCAlert2 ref={alertRef} dismissible={true} sx={{ mb: 0.5 }} />
        </Grid>
        <Grid item xs={12}>
          <Box
            display="flex"
            justifyContent="space-between"
            alignItems="center"
            flexWrap="wrap"
            gap={2}
            mb={1}
            mt={3}
          >
            <Box>
              <BCTypography variant="h5" color="primary">
                {isEdit
                  ? t('chargingEquipment:editFSEShort')
                  : t('chargingEquipment:newFSE')}
              </BCTypography>
              {isEdit && equipment && (
                <BCTypography
                  variant="body2"
                  color="text.secondary"
                  component="div"
                >
                  {equipment.status} •{' '}
                  {t('chargingEquipment:registrationNumber')}:{' '}
                  {equipment.registrationNumber || ''}
                </BCTypography>
              )}
            </Box>
            <BCButton
              variant="outlined"
              startIcon={<FontAwesomeIcon icon={faArrowLeft} />}
              onClick={handleCancel}
            >
              {t('common:back')}
            </BCButton>
          </Box>
        </Grid>
        <Grid item xs={12}>
          <Box sx={{ width: '100%' }}>
            <BCGridEditor
              gridRef={gridRef}
              alertRef={alertRef}
              stopEditingWhenCellsLoseFocus
              columnDefs={bulkChargingEquipmentColDefs(
                chargingSites,
                organizations,
                levels,
                endUseTypes,
                endUserTypes,
                gridErrors,
                gridWarnings,
                { enableDelete: isEdit && equipment?.status === 'Draft' },
                true,
                isEdit && equipment?.status === 'Draft',
                isChargingSiteLocked // Lock only when coming from Charging Site page
              )}
              defaultColDef={{ ...defaultBulkColDef, singleClickEdit: canEdit }}
              rowData={singleRowData}
              onCellEditingStopped={handleCellEditingStopped}
              onAction={handleGridAction}
              showAddRowsButton={false}
              saveButtonProps={{
                enabled: true,
                text: t('chargingEquipment:saveAndReturn'),
                onSave: navigateBack,
                confirmText:
                  'There are unsaved changes or validation errors. Are you sure you want to leave?',
                confirmLabel: t('chargingEquipment:saveAndReturn')
              }}
            />
          </Box>
        </Grid>
      </Grid>
    </BCBox>
  )
}

export default AddEditChargingEquipment
