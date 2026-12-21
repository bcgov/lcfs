import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import Stack from '@mui/material/Stack'
import Grid2 from '@mui/material/Grid2'
import { v4 as uuid } from 'uuid'
import { BCGridEditor } from '@/components/BCDataGrid/BCGridEditor'
import type {
  BCGridEditContext,
  BCGridEditorProps,
  BCGridRef,
  BCGridRow
} from '@/components/BCDataGrid/types'
import Loading from '@/components/Loading'
import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'
import {
  useFuelCodeMutation,
  useFuelCodeOptions,
  useGetFuelCode,
  type FuelCodeDetailData
} from '@/hooks/useFuelCode'
import withRole from '@/utils/withRole'
import {
  defaultColDef,
  fuelCodeColDefs,
  normalizeTransportModeDistancesForSave
} from './_schema'
import { getAdditionalAttributeIds } from './additionalAttributes'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import BCAlert from '@/components/BCAlert'
import type { AlertSeverity } from '@/components/BCAlert/BCAlertRoot'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import BCButton from '@/components/BCButton'
import BCModal, { type ModalData } from '@/components/BCModal'
import BCTypography from '@/components/BCTypography'
import { FUEL_CODE_STATUSES, type FuelCodeStatus } from '@/constants/statuses'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import type { OptionsData } from '@/types/schema'
import type { GridErrors } from '@/utils/grid/errorRenderers'
import type {
  CellClickedEvent,
  CellValueChangedEvent,
  ColDef,
  Column,
  EditableCallbackParams,
  GetRowIdParams,
  GridApi,
  RowClassParams,
  RowDataTransaction
} from 'ag-grid-community'
import Papa from 'papaparse'
import {
  fuelCodeButtonConfigFn,
  buildFuelCodeButtonContext
} from './buttonConfigs'

type FuelCodeRow = BCGridRow & {
  id?: string
  fuelCodeId?: number | string | null
  prefix?: string
  fuelSuffix?: string
  notes?: string | null
  modified?: boolean
  validationStatus?: 'pending' | 'success' | 'warning' | 'error'
}

type FilteredFuelCodeRow = FuelCodeRow & { fuelCodeId?: number | string }
type FuelCodeEditEvent = Pick<
  BCGridEditContext<FuelCodeRow>,
  'node' | 'oldValue' | 'newValue'
>
type FuelCodeActionEvent = Pick<
  CellClickedEvent<FuelCodeRow>,
  'api' | 'node' | 'data'
>
type FuelCodeButtonOperation =
  | 'save'
  | 'edit'
  | 'recommend'
  | 'approve'
  | 'delete'
  | 'return'

interface FuelCodeEditorState {
  rowData: FuelCodeRow[]
  errors: GridErrors
  columnDefs: ColDef<BCGridRow>[]
  isGridReady: boolean
  modalData: ModalData | null
  initialized: boolean
  isInEditMode: boolean
  originalStatus: FuelCodeStatus | null
  pendingUpdates: Set<string>
  isUpdating: boolean
  isButtonOperationInProgress: boolean
  currentButtonOperation: FuelCodeButtonOperation | null
}

type FuelCodeErrorDetail =
  | string
  | { loc?: string | (string | number)[]; msg?: string }[]

interface FuelCodeRequestError {
  message?: string
  response?: {
    data?: {
      errors?: { fields?: string[]; message?: string }[]
      detail?: FuelCodeErrorDetail
    }
  }
}

type PastedFuelCodeRow = Record<string, string | number | undefined>

const NON_EDITABLE_STATUSES: (FuelCodeStatus | undefined)[] = [
  FUEL_CODE_STATUSES.APPROVED,
  FUEL_CODE_STATUSES.RECOMMENDED
]
const DEFAULT_PREFIX = 'BCLCF'

const transformExistingFuelCodeData = (
  existingFuelCode: FuelCodeDetailData | undefined
): FuelCodeRow | null => {
  if (!existingFuelCode) return null

  return {
    ...existingFuelCode,
    id: existingFuelCode.id || uuid(),
    feedstockFuelTransportMode:
      existingFuelCode.feedstockFuelTransportModes?.map((mode) => ({
        transportMode: mode.feedstockFuelTransportMode.transportMode,
        distance: mode.distance ?? ''
      })) || [],
    finishedFuelTransportMode:
      existingFuelCode.finishedFuelTransportModes?.map((mode) => ({
        transportMode: mode.finishedFuelTransportMode.transportMode,
        distance: mode.distance ?? ''
      })) || [],
    additionalAttributeIds: getAdditionalAttributeIds(existingFuelCode)
  }
}

const createDefaultRow = (
  optionsData: OptionsData | undefined
): FuelCodeRow => {
  const defaultPrefix = optionsData?.fuelCodePrefixes?.find(
    (item) => item.prefix === DEFAULT_PREFIX
  )
  return {
    id: uuid(),
    prefixId: defaultPrefix?.fuelCodePrefixId || 1,
    prefix: defaultPrefix?.prefix || DEFAULT_PREFIX,
    fuelSuffix: defaultPrefix?.nextFuelCode,
    coProcessed: 'No',
    isNewRow: true,
    modified: false
  }
}

const filterNonNullValues = (data: FuelCodeRow): FilteredFuelCodeRow => {
  const result: FilteredFuelCodeRow = {}
  for (const [key, value] of Object.entries(data)) {
    if (value !== null && value !== '') {
      result[key] = value
    }
  }
  return result
}

const normalizeFuelCodeRowForSave = (row: FilteredFuelCodeRow) => ({
  ...row,
  feedstockFuelTransportMode: normalizeTransportModeDistancesForSave(
    row.feedstockFuelTransportMode
  ),
  finishedFuelTransportMode: normalizeTransportModeDistancesForSave(
    row.finishedFuelTransportMode
  )
})

const formatFastApiDetail = (detail: FuelCodeErrorDetail | undefined) => {
  if (!Array.isArray(detail)) return detail
  return detail
    .map((item) => {
      const loc = Array.isArray(item?.loc) ? item.loc.join('.') : item?.loc
      return [loc, item?.msg].filter(Boolean).join(': ')
    })
    .filter(Boolean)
    .join('; ')
}

// The API's explanation when it has one (e.g. why a fuel code is locked),
// else the generic request error.
const describeApiError = (error: unknown) => {
  const requestError = error as FuelCodeRequestError
  return (
    formatFastApiDetail(requestError.response?.data?.detail) ||
    requestError.message
  )
}

const AddEditFuelCodeBase = () => {
  const { fuelCodeID } = useParams()
  const gridRef: BCGridRef = useRef(null)
  const alertRef = useRef<FloatingAlertHandle | null>(null)
  const { t } = useTranslation(['common', 'fuelCode'])
  const navigate = useNavigate()

  // Consolidated state
  const [state, setState] = useState<FuelCodeEditorState>({
    rowData: [],
    errors: {},
    columnDefs: [],
    isGridReady: false,
    modalData: null,
    initialized: false,
    isInEditMode: false,
    originalStatus: null,
    pendingUpdates: new Set(),
    isUpdating: false,
    isButtonOperationInProgress: false,
    currentButtonOperation: null
  })

  const {
    rowData,
    errors,
    columnDefs,
    isGridReady,
    modalData,
    initialized,
    isInEditMode,
    originalStatus,
    pendingUpdates,
    isUpdating
  } = state

  // state setters
  const updateState = useCallback(
    (
      updates:
        | Partial<FuelCodeEditorState>
        | ((prev: FuelCodeEditorState) => Partial<FuelCodeEditorState>)
    ) => {
      setState((prev) => ({
        ...prev,
        ...(typeof updates === 'function' ? updates(prev) : updates)
      }))
    },
    []
  )

  const updatePendingUpdates = useCallback(
    (updater: Set<string> | ((prev: Set<string>) => Set<string>)) => {
      setState((prev) => ({
        ...prev,
        pendingUpdates:
          typeof updater === 'function' ? updater(prev.pendingUpdates) : updater
      }))
    },
    []
  )
  const setButtonOperationState = useCallback(
    (
      isLoading: boolean,
      operationName: FuelCodeButtonOperation | null = null
    ) => {
      setState((prev) => ({
        ...prev,
        isButtonOperationInProgress: isLoading,
        currentButtonOperation: isLoading ? operationName : null
      }))
    },
    []
  )
  // Hooks
  const { hasRoles } = useCurrentUser()
  const {
    data: optionsData,
    isLoading,
    isFetched,
    refetch: refetchOptions
  } = useFuelCodeOptions()

  const fuelCodeMutation = useFuelCodeMutation()

  const {
    data: existingFuelCode,
    isLoading: isLoadingExistingCode,
    refetch
  } = useGetFuelCode(fuelCodeID)

  const getRowId = useCallback(({ data }: GetRowIdParams<FuelCodeRow>) => {
    if (data.id) return data.id
    const newId = uuid()
    data.id = newId
    return newId
  }, [])

  const computedValues = useMemo(() => {
    const isEditable = !NON_EDITABLE_STATUSES.includes(
      existingFuelCode?.fuelCodeStatus.status
    )
    const isAnalyst = hasRoles(roles.analyst)
    const transformedExistingData =
      transformExistingFuelCodeData(existingFuelCode)

    const shouldShowEditButton =
      !isInEditMode && existingFuelCode && !isUpdating
    const shouldShowSaveButton =
      (isInEditMode || !existingFuelCode) && !isUpdating

    let titleText = t('fuelCode:newFuelCodeTitle')
    if (existingFuelCode) {
      const status = existingFuelCode.fuelCodeStatus.status
      titleText =
        status === FUEL_CODE_STATUSES.DRAFT && isInEditMode
          ? t('fuelCode:editFuelCodeTitle')
          : t('fuelCode:viewFuelCodeTitle')
    }

    const showGuideText =
      !existingFuelCode ||
      existingFuelCode.fuelCodeStatus.status === FUEL_CODE_STATUSES.DRAFT

    const isNotesRequired =
      existingFuelCode?.fuelCodeStatus.status === FUEL_CODE_STATUSES.DRAFT &&
      existingFuelCode?.isNotesRequired

    const hasNotesValidationError =
      isNotesRequired && (!rowData[0]?.notes || rowData[0].notes.trim() === '')

    // Set when these pages can no longer process the fuel code (#5308).
    const legacyLockReason = existingFuelCode?.legacyLockReason ?? null

    return {
      isEditable,
      isAnalyst,
      transformedExistingData,
      shouldShowEditButton,
      shouldShowSaveButton,
      titleText,
      showGuideText,
      isNotesRequired,
      hasNotesValidationError,
      legacyLockReason
    }
  }, [existingFuelCode, hasRoles, isInEditMode, isUpdating, t, rowData])

  // Track original status when fuel code is first loaded
  useEffect(() => {
    if (existingFuelCode && originalStatus === null) {
      updateState({ originalStatus: existingFuelCode.fuelCodeStatus.status })
    }
  }, [existingFuelCode, originalStatus, updateState])

  // Initialize row data once when all dependencies are ready
  useEffect(() => {
    if (!initialized && isFetched && !isLoadingExistingCode && isGridReady) {
      const initialData = computedValues.transformedExistingData
        ? [
            {
              ...computedValues.transformedExistingData,
              id: computedValues.transformedExistingData.id || uuid()
            }
          ]
        : [createDefaultRow(optionsData)]

      updateState({
        rowData: initialData,
        initialized: true
      })
    }
  }, [
    initialized,
    isFetched,
    isLoadingExistingCode,
    isGridReady,
    computedValues.transformedExistingData,
    optionsData,
    updateState
  ])

  const enhancedColumnDefs = useMemo(() => {
    if (!optionsData) return []

    const canEditGrid = (isInEditMode || !existingFuelCode) && !isUpdating
    const updatedColumnDefs = fuelCodeColDefs(
      optionsData,
      errors,
      !existingFuelCode,
      canEditGrid,
      computedValues.isNotesRequired,
      existingFuelCode?.canEditCi
    )

    return updatedColumnDefs.map((colDef) => ({
      ...colDef,
      editable: (params: EditableCallbackParams<FuelCodeRow>) => {
        const isRowUpdating = pendingUpdates.has(params.data!.id!)
        const originalEditable =
          typeof colDef.editable === 'function'
            ? colDef.editable(params)
            : colDef.editable
        return (originalEditable && !isRowUpdating && !isUpdating) as boolean
      }
    }))
  }, [
    optionsData,
    errors,
    existingFuelCode,
    isInEditMode,
    computedValues.isNotesRequired,
    pendingUpdates,
    isUpdating
  ])

  // Update column definitions
  useEffect(() => {
    updateState({ columnDefs: enhancedColumnDefs })
  }, [enhancedColumnDefs, updateState])

  const gridOptions = useMemo(
    () => ({
      getRowId,
      suppressClickEdit: isUpdating,
      suppressCellSelection: isUpdating,
      suppressRowDrag: isUpdating,
      suppressRowClick: isUpdating,
      loadingOverlayComponent: 'customLoadingOverlay',
      loadingOverlayComponentParams: {
        loadingMessage: 'Updating data...'
      }
    }),
    [isUpdating, getRowId]
  )

  const getRowStyle = useCallback(
    (params: RowClassParams<FuelCodeRow>) => {
      const isRowUpdating = pendingUpdates.has(params.data!.id!)
      return {
        opacity: isRowUpdating ? 0.6 : 1,
        pointerEvents: isRowUpdating ? 'none' : 'auto',
        background: isRowUpdating ? '#f5f5f5' : 'transparent'
      }
    },
    [pendingUpdates]
  )

  // BCGridEditor sizes columns (fit when they fit, else scroll); calling
  // sizeColumnsToFit() here squeezed every column into the viewport.
  const onGridReady = useCallback(() => {
    updateState({ isGridReady: true })
  }, [updateState])

  const handleError = useCallback(
    (error: unknown, message: string, severity: AlertSeverity = 'error') => {
      console.error('Error:', error)
      alertRef.current?.triggerAlert({ message, severity })
    },
    []
  )

  const updateRowWithValidation = useCallback(
    async (
      params: FuelCodeEditEvent,
      updatedData: FilteredFuelCodeRow
    ): Promise<FuelCodeRow> => {
      const rowId = params.node.data!.id || uuid()

      try {
        // Add to pending updates
        updatePendingUpdates((prev) => new Set([...prev, rowId]))
        updateState({ isUpdating: true })

        // Clear previous errors for this row
        updateState((prev) => ({
          errors: { ...prev.errors, [rowId]: undefined }
        }))

        const saveData = normalizeFuelCodeRowForSave(updatedData)
        const action =
          saveData.validationStatus === 'pending'
            ? 'save'
            : saveData.fuelCodeId
              ? 'update'
              : 'create'

        const result = await fuelCodeMutation.mutateAsync({
          action,
          data: { ...saveData, id: rowId },
          fuelCodeId: saveData.fuelCodeId
        })

        const finalData: FuelCodeRow = {
          ...saveData,
          id: rowId,
          fuelCodeId: result!.data.fuelCodeId,
          fuelSuffix: result!.data.fuelSuffix,
          validationStatus: 'success',
          isNewRow: false,
          modified: false
        }

        alertRef.current?.triggerAlert({
          message: 'Row updated successfully.',
          severity: 'success'
        })

        return finalData
      } catch (error) {
        const requestError = error as FuelCodeRequestError
        const isNewRow = !updatedData.fuelCodeId
        const severity = isNewRow ? 'warning' : 'error'

        let errMsg = 'Unable to save row'
        if (requestError.response?.data?.errors?.[0]) {
          const { fields, message } = requestError.response.data.errors[0]
          const fieldLabels = fields?.map((field) =>
            t(`fuelCode:fuelCodeColLabels.${field}`)
          )
          errMsg = `Unable to save row: ${fieldLabels?.length === 1 ? fieldLabels[0] : ''} ${message}`
        } else {
          errMsg = `Unable to save row: ${
            formatFastApiDetail(requestError.response?.data?.detail) ||
            requestError.message
          }`
        }

        // Mark the row as unsaved (an empty list when the API names no
        // fields), so Save stays disabled until the row saves.
        updateState((prev) => ({
          errors: {
            ...prev.errors,
            [rowId]:
              requestError.response?.data?.errors?.flatMap(
                (e) => e.fields ?? []
              ) ?? []
          }
        }))

        handleError(error, errMsg, severity)

        return {
          ...updatedData,
          id: rowId,
          validationStatus: severity,
          validationMsg: errMsg
        }
      } finally {
        // Remove from pending updates and clear the global updating state in
        // one update. Setting state from inside another state updater can be
        // lost and leave the grid's loading overlay up for good.
        setState((prev) => {
          const newSet = new Set(prev.pendingUpdates)
          newSet.delete(rowId)
          return {
            ...prev,
            pendingUpdates: newSet,
            isUpdating: newSet.size > 0
          }
        })
      }
    },
    [fuelCodeMutation, t, handleError, updatePendingUpdates, updateState]
  )

  const onCellValueChanged = useCallback(
    (params: CellValueChangedEvent<FuelCodeRow>) => {
      const rowId = params.data.id || uuid()
      if (!params.data.id) {
        params.data.id = rowId
      }

      const updatedData = {
        ...params.data,
        id: rowId,
        modified: true
      }

      if (params.colDef.field === 'prefix') {
        const nextFuelCode = optionsData?.fuelCodePrefixes?.find(
          (item) => item.prefix === params.newValue
        )?.nextFuelCode
        updatedData.fuelSuffix = nextFuelCode
      }

      params.api.applyTransaction({ update: [updatedData] })
    },
    [optionsData?.fuelCodePrefixes]
  )

  const onCellEditingStopped = useCallback(
    async (params: FuelCodeEditEvent) => {
      if (params.oldValue === params.newValue) return

      const rowId = params.node.data!.id || uuid()
      if (!params.node.data!.id) {
        params.node.data!.id = rowId
      }

      if (pendingUpdates.has(rowId)) {
        alertRef.current?.triggerAlert({
          message: 'Please wait for the current update to complete.',
          severity: 'warning'
        })
        return
      }

      params.node.updateData({
        ...params.node.data,
        validationStatus: 'pending'
      })

      alertRef.current?.triggerAlert({
        message: 'Updating row...',
        severity: 'pending'
      })

      const filteredData = filterNonNullValues(params.node.data!)
      const finalData = await updateRowWithValidation(params, filteredData)
      params.node.updateData(finalData)
    },
    [updateRowWithValidation, pendingUpdates]
  )

  const handleSaveSuccess = useCallback(async () => {
    if (fuelCodeID) {
      await refetch()
    }
    updateState({ isInEditMode: false, modalData: null })
    navigate(ROUTES.FUEL_CODES.LIST, {
      state: {
        message: t(
          'fuelCode:saveSuccessMessage',
          'Fuel code saved successfully.'
        ),
        severity: 'success'
      }
    })
  }, [refetch, fuelCodeID, t, navigate, updateState])

  const handleDeleteFuelCode = useCallback(
    async (
      fuelCodeId: FuelCodeRow['fuelCodeId'],
      params: FuelCodeActionEvent
    ) => {
      if (fuelCodeId) {
        try {
          await fuelCodeMutation.mutateAsync({ action: 'delete', fuelCodeId })
          alertRef.current?.triggerAlert({
            message: 'Row deleted successfully.',
            severity: 'success'
          })
        } catch (error) {
          handleError(error, `Error deleting row: ${(error as Error).message}`)
          return
        }
      }

      params.api.applyTransaction({ remove: [params.node.data!] })
      updateState((prev) => ({
        modalData: null,
        errors: { ...prev.errors, [params.node.data!.id!]: undefined }
      }))
    },
    [fuelCodeMutation, handleError, updateState]
  )

  const openDeleteModal = useCallback(
    (fuelCodeId: FuelCodeRow['fuelCodeId'], params: FuelCodeActionEvent) => {
      updateState({
        modalData: {
          primaryButtonAction: () => handleDeleteFuelCode(fuelCodeId, params),
          primaryButtonText: t('fuelCode:deleteFuelCodeBtn'),
          secondaryButtonText: t('cancelBtn'),
          title: t('fuelCode:deleteFuelCode'),
          content: (
            <Stack>
              <BCTypography variant="h6">
                {t('fuelCode:deleteFuelCode')}
              </BCTypography>
              <BCTypography mt={1} variant="body5">
                {t('fuelCode:deleteConfirmText')}
              </BCTypography>
            </Stack>
          )
        }
      })
    },
    [handleDeleteFuelCode, t, updateState]
  )

  const parsePastedData = useCallback(
    (pastedData: string, headerRow: string) => {
      return Papa.parse<PastedFuelCodeRow>(headerRow + '\n' + pastedData, {
        delimiter: '\t',
        header: true,
        transform: (value: string, field: string) => {
          const dateRegex = /^\d{4}-\d{2}-\d{2}$/
          if (field.toLowerCase().includes('date') && !dateRegex.test(value)) {
            const parsedDate = new Date(value)
            if (!isNaN(+parsedDate)) {
              return parsedDate.toISOString().split('T')[0]
            }
          }
          const num = Number(value)
          return isNaN(num) ? value : num
        },
        skipEmptyLines: true
      })!
    },
    []
  )

  const handlePaste = useCallback<
    NonNullable<BCGridEditorProps['handlePaste']>
  >(
    (event, context) => {
      const { api } = context as { api: GridApi<BCGridRow> }
      if (isUpdating) return

      const clipboardData =
        event.clipboardData ||
        (window as Window & { clipboardData?: DataTransfer }).clipboardData!
      const pastedData = clipboardData.getData('text/plain')

      const headerRow = api
        .getAllDisplayedColumns()
        .map((column) => (column as Column & { colDef: ColDef }).colDef.field)
        .filter(Boolean)
        .join('\t')

      const parsedData = parsePastedData(pastedData, headerRow)
      if (!parsedData.data?.length) return

      const newData = parsedData.data.map((row) => ({
        ...row,
        id: uuid(),
        prefixId: optionsData?.fuelCodePrefixes?.find(
          (o) => o.prefix === row.prefix
        )?.fuelCodePrefixId,
        fuelTypeId: optionsData?.fuelTypes?.find(
          (o) => o.fuelType === row.fuelType
        )?.fuelTypeId,
        fuelSuffix: row.fuelSuffix?.toString(),
        feedstockFuelTransportMode:
          typeof row.feedstockFuelTransportMode === 'string'
            ? row.feedstockFuelTransportMode
                ?.split(',')
                .map((item) => item.trim()) || []
            : row.feedstockFuelTransportMode || [],
        finishedFuelTransportMode:
          typeof row.finishedFuelTransportMode === 'string'
            ? row.finishedFuelTransportMode
                ?.split(',')
                .map((item) => item.trim()) || []
            : row.finishedFuelTransportMode || [],
        modified: true,
        isNewRow: true
      }))

      const transactions = api.applyTransaction({ add: newData })
      transactions!.add.forEach((node) => {
        onCellEditingStopped({
          node,
          oldValue: '',
          newValue: undefined
        })
      })
    },
    [parsePastedData, onCellEditingStopped, optionsData, isUpdating]
  )

  const duplicateFuelCode = useCallback(
    async (
      params: FuelCodeActionEvent
    ): Promise<RowDataTransaction<BCGridRow> | null> => {
      const originalData: FuelCodeRow = params.data!
      const originalPrefix = originalData.prefix || DEFAULT_PREFIX
      const newRowId = uuid()

      try {
        const updatedOptions = await refetchOptions()
        const selectedPrefix = updatedOptions.data!.fuelCodePrefixes?.find(
          (p) => p.prefix === originalPrefix
        )

        const newRow = {
          ...originalData,
          additionalAttributeIds: getAdditionalAttributeIds(originalData),
          id: newRowId,
          fuelCodeId: null,
          modified: true,
          isNewRow: true,
          validationStatus: 'error',
          validationMsg: 'Fill in the missing fields'
        }

        if (selectedPrefix) {
          Object.assign(newRow, {
            prefixId: selectedPrefix.fuelCodePrefixId,
            prefix: selectedPrefix.prefix,
            fuelSuffix: selectedPrefix.nextFuelCode
          })
        }

        if (originalData.fuelCodeId) {
          const response = await fuelCodeMutation.mutateAsync({
            action: 'create',
            data: newRow
          })
          return {
            add: [
              {
                ...response!.data,
                id: newRowId,
                modified: false,
                isNewRow: false,
                validationStatus: 'success'
              }
            ]
          }
        }

        return { add: [newRow] }
      } catch (error) {
        handleError(error, `Error duplicating row: ${(error as Error).message}`)
        return null
      }
    },
    [refetchOptions, fuelCodeMutation, handleError]
  )

  const onAction = useCallback<NonNullable<BCGridEditorProps['onAction']>>(
    async (action, params) => {
      switch (action) {
        case 'duplicate':
          return await duplicateFuelCode(params as FuelCodeActionEvent)

        case 'delete': {
          const actionEvent = params as FuelCodeActionEvent
          const row: FuelCodeRow = actionEvent.data!
          openDeleteModal(row.fuelCodeId, actionEvent)
          break
        }

        case 'add': {
          const updatedOptions = await refetchOptions()
          const defaultPrefix = updatedOptions.data!.fuelCodePrefixes!.find(
            (item) => item.prefix === DEFAULT_PREFIX
          )

          return {
            add: [
              {
                id: uuid(),
                prefixId: defaultPrefix!.fuelCodePrefixId,
                prefix: defaultPrefix!.prefix,
                fuelSuffix: defaultPrefix!.nextFuelCode,
                modified: true,
                isNewRow: true,
                validationStatus: 'error',
                validationMsg: 'Fill in missing fields'
              }
            ]
          }
        }

        default:
          return null
      }
    },
    [duplicateFuelCode, openDeleteModal, refetchOptions]
  )

  const buttonContext = useMemo(() => {
    const baseHandlers = {
      handleSave: async () => {
        if (state.isButtonOperationInProgress) return
        try {
          setButtonOperationState(true, 'save')
          if (computedValues.hasNotesValidationError) {
            alertRef.current?.triggerAlert({
              message: t('fuelCode:notesRequiredMessage'),
              severity: 'error'
            })
            return
          }
          await handleSaveSuccess()
        } catch (error) {
          handleError(
            error,
            `Error saving fuel code: ${describeApiError(error)}`
          )
        } finally {
          setButtonOperationState(false)
        }
      },
      handleEdit: async () => {
        if (state.isButtonOperationInProgress) return
        try {
          setButtonOperationState(true, 'edit')
          if (originalStatus === null && existingFuelCode) {
            updateState({
              originalStatus: existingFuelCode.fuelCodeStatus.status
            })
          }
          if (
            existingFuelCode!.fuelCodeStatus.status !== FUEL_CODE_STATUSES.DRAFT
          ) {
            await fuelCodeMutation.mutateAsync({
              action: 'update',
              data: { status: FUEL_CODE_STATUSES.DRAFT },
              fuelCodeId: fuelCodeID
            })
            await refetch()
          }
          updateState({ isInEditMode: true, modalData: null })
          alertRef.current?.triggerAlert({
            message: t('fuelCode:editModeEnabledMessage'),
            severity: 'success'
          })
        } catch (error) {
          handleError(
            error,
            `Error enabling edit mode: ${describeApiError(error)}`
          )
        } finally {
          setButtonOperationState(false)
        }
      },
      handleRecommend: async () => {
        if (state.isButtonOperationInProgress) return
        try {
          setButtonOperationState(true, 'recommend')
          await fuelCodeMutation.mutateAsync({
            action: 'update',
            data: { status: FUEL_CODE_STATUSES.RECOMMENDED },
            fuelCodeId: fuelCodeID
          })
          await refetch()
          updateState({ modalData: null })
          alertRef.current?.triggerAlert({
            message: t('fuelCode:recommendSuccessMessage'),
            severity: 'success'
          })
        } catch (error) {
          handleError(
            error,
            `Error recommending fuel code: ${describeApiError(error)}`
          )
        } finally {
          setButtonOperationState(false)
        }
      },
      handleApprove: async () => {
        if (state.isButtonOperationInProgress) return
        try {
          setButtonOperationState(true, 'approve')
          await fuelCodeMutation.mutateAsync({
            action: 'update',
            data: { status: FUEL_CODE_STATUSES.APPROVED },
            fuelCodeId: fuelCodeID
          })
          await refetch()
          updateState({ modalData: null })
          alertRef.current?.triggerAlert({
            message: t('fuelCode:approveSuccessMessage'),
            severity: 'success'
          })
        } catch (error) {
          handleError(
            error,
            `Error approving fuel code: ${describeApiError(error)}`
          )
        } finally {
          setButtonOperationState(false)
        }
      },
      handleDelete: async () => {
        if (state.isButtonOperationInProgress) return
        try {
          setButtonOperationState(true, 'delete')
          if (fuelCodeID) {
            await fuelCodeMutation.mutateAsync({
              action: 'delete',
              fuelCodeId: fuelCodeID
            })
            updateState({ modalData: null })
            navigate(ROUTES.FUEL_CODES.LIST, {
              state: {
                message: t('fuelCode:deleteSuccessMessage'),
                severity: 'success'
              }
            })
          }
        } catch (error) {
          handleError(
            error,
            `Error deleting fuel code: ${describeApiError(error)}`
          )
        } finally {
          setButtonOperationState(false)
        }
      },
      handleReturnToAnalyst: async () => {
        if (state.isButtonOperationInProgress) return
        try {
          setButtonOperationState(true, 'return')
          // Set original status before changing to draft if not already set
          if (originalStatus === null && existingFuelCode) {
            updateState({
              originalStatus: existingFuelCode.fuelCodeStatus.status
            })
          }

          await fuelCodeMutation.mutateAsync({
            action: 'update',
            data: { status: FUEL_CODE_STATUSES.DRAFT },
            fuelCodeId: fuelCodeID
          })
          await refetch()
          updateState({ modalData: null })
          alertRef.current?.triggerAlert({
            message: t('fuelCode:returnToAnalystSuccessMessage'),
            severity: 'success'
          })
        } catch (error) {
          handleError(
            error,
            `Error returning to analyst: ${describeApiError(error)}`
          )
        } finally {
          setButtonOperationState(false)
        }
      }
    }

    return buildFuelCodeButtonContext({
      fuelCode: existingFuelCode,
      hasRoles,
      t,
      setModalData: (data: ModalData) => updateState({ modalData: data }),
      ...baseHandlers,
      hasChanges: rowData.some((row) => row.modified),
      hasValidationErrors:
        Object.values(errors).some(Boolean) ||
        computedValues.hasNotesValidationError,
      isComplete: !!existingFuelCode,
      canEdit: computedValues.isEditable && !isUpdating,
      canDelete:
        computedValues.isEditable &&
        !isUpdating &&
        (!fuelCodeID ||
          existingFuelCode?.fuelCodeStatus.status === FUEL_CODE_STATUSES.DRAFT),
      shouldShowEditButton: computedValues.shouldShowEditButton,
      shouldShowSaveButton: computedValues.shouldShowSaveButton,
      isInEditMode,
      isUpdating,
      isButtonOperationInProgress: state.isButtonOperationInProgress,
      currentButtonOperation: state.currentButtonOperation,
      isLocked: !!computedValues.legacyLockReason
    })
  }, [
    existingFuelCode,
    hasRoles,
    t,
    rowData,
    errors,
    computedValues,
    isUpdating,
    fuelCodeID,
    originalStatus,
    isInEditMode,
    handleSaveSuccess,
    handleError,
    fuelCodeMutation,
    refetch,
    updateState,
    state.isButtonOperationInProgress,
    state.currentButtonOperation,
    setButtonOperationState,
    navigate
  ])

  const buttonConfig = useMemo(() => {
    const config = fuelCodeButtonConfigFn(buttonContext)
    return config[buttonContext.currentStatus] || []
  }, [buttonContext])
  const popupParent = useMemo(
    () => (typeof document === 'undefined' ? undefined : document.body),
    []
  )

  // Loading states
  if (isLoading || isLoadingExistingCode) {
    return <Loading />
  }

  if (!isFetched) {
    return null
  }

  return (
    <>
      <Grid2 className="add-edit-fuel-code-container">
        <div className="header">
          <BCTypography
            variant="h5"
            color="primary"
            data-test="fuel-code-form-title"
          >
            {computedValues.titleText}
          </BCTypography>
          {computedValues.showGuideText && isInEditMode && (
            <BCTypography variant="body2" mt={2} mb={3}>
              {t('fuelCode:fuelCodeEntryGuide')}
            </BCTypography>
          )}
          {computedValues.isNotesRequired && isInEditMode && (
            <BCTypography variant="body2" mt={2} mb={3} color="warning.main">
              {t('fuelCode:notesRequiredWarning')}
            </BCTypography>
          )}
          {computedValues.legacyLockReason && (
            <BCAlert
              severity="info"
              noFade
              sx={{ mt: 2 }}
              data-test="fuel-code-legacy-lock"
            >
              {t(`fuelCode:legacyLock.${computedValues.legacyLockReason}`)}
              {existingFuelCode!.openCiApplicationId && (
                <>
                  {' '}
                  <Link
                    to={ROUTES.CI_APPLICATIONS.EDIT.replace(
                      ':ciApplicationId',
                      String(existingFuelCode!.openCiApplicationId)
                    )}
                  >
                    {t('fuelCode:legacyLock.ciApplicationLink')}
                  </Link>
                </>
              )}
            </BCAlert>
          )}
        </div>

        <BCGridEditor
          gridRef={gridRef}
          alertRef={alertRef}
          columnDefs={columnDefs}
          defaultColDef={defaultColDef}
          onGridReady={onGridReady}
          rowData={rowData}
          onCellValueChanged={onCellValueChanged}
          onCellEditingStopped={onCellEditingStopped}
          onAction={onAction}
          showAddRowsButton={
            !existingFuelCode && computedValues.isAnalyst && !isUpdating
          }
          context={{ errors, pendingUpdates, isUpdating }}
          handlePaste={isUpdating ? undefined : handlePaste}
          gridOptions={gridOptions}
          getRowStyle={getRowStyle}
          loading={isUpdating}
          {...{ loadingText: 'Updating data...' }}
          showMandatoryColumns={isInEditMode}
          popupParent={popupParent}
        />

        <Stack
          direction={{ md: 'column', lg: 'row' }}
          spacing={{ xs: 2, sm: 2, md: 3 }}
          useFlexGap
          flexWrap="wrap"
        >
          {buttonConfig.map((button) => (
            <BCButton
              key={button.id}
              variant={button.variant}
              size="medium"
              color={button.color}
              startIcon={
                button.startIcon && (
                  <FontAwesomeIcon
                    icon={button.startIcon}
                    className="small-icon"
                  />
                )
              }
              loading={state.isButtonOperationInProgress}
              onClick={button.handler}
              data-test={button.id}
              disabled={
                button.disabled ||
                isUpdating ||
                state.isButtonOperationInProgress
              }
            >
              <BCTypography variant="subtitle2">{button.label}</BCTypography>
            </BCButton>
          ))}
        </Stack>
      </Grid2>

      <BCModal
        open={!!modalData}
        onClose={() =>
          !state.isButtonOperationInProgress && updateState({ modalData: null })
        }
        data={
          modalData
            ? {
                ...modalData,
                primaryButtonAction: state.isButtonOperationInProgress
                  ? undefined
                  : modalData.primaryButtonAction,
                primaryButtonDisabled: state.isButtonOperationInProgress
              }
            : null
        }
      />
    </>
  )
}

export const AddEditFuelCode = withRole(
  AddEditFuelCodeBase,
  [roles.government],
  ROUTES.DASHBOARD
)
