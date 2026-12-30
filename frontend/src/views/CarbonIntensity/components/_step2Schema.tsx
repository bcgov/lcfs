import type {
  CellClassParams,
  ColDef,
  EditableCallbackParams,
  ICellEditorParams,
  ICellRendererParams,
  ITooltipParams,
  ValueGetterParams,
  ValueSetterParams
} from 'ag-grid-community'
import { ActionsRenderer } from '@/components/BCDataGrid/components/Renderers/ActionsRenderer'
import { AsyncSuggestionEditor } from '@/components/BCDataGrid/components/Editors/AsyncSuggestionEditor'
import { AutocompleteCellEditor } from '@/components/BCDataGrid/components/Editors/AutocompleteCellEditor'
import { DateEditor } from '@/components/BCDataGrid/components/Editors/DateEditor'
import { RequiredHeader } from '@/components/BCDataGrid/components/Renderers/RequiredHeader'
import { TransportModeDistanceCellEditor } from '@/components/BCDataGrid/components/Editors/TransportModeDistanceCellEditor'
import { apiRoutes } from '@/constants/routes'
import { suppressKeyboardEvent } from '@/utils/grid/eventHandlers'
import { changelogCellStyle } from '@/utils/grid/changelogCellStyle'
import colors from '@/themes/base/colors'
import BCTypography from '@/components/BCTypography'
import { CommonArrayRenderer } from '@/utils/grid/cellRenderers'
import i18n from '@/i18n'

type TransportModeDistance = {
  transportMode: string
  distance?: string | number | null
}
type PathwayLookupValue = {
  type?: string
  fuelCode?: string
  fuelType?: string
}
type GridValue =
  | string
  | number
  | boolean
  | null
  | undefined
  | string[]
  | number[]
  | AdditionalAttributeOption[]
  | TransportModeDistance[]
  | PathwayLookupValue
type TransportGridValue =
  | string
  | number
  | string[]
  | TransportModeDistance[]
  | null
  | undefined
export type PathwayGridRow = {
  [key: string]: GridValue
  id?: string
  pathwayId?: number | null
  applicationTypeId?: number | null
  fuelCodeTypeId?: number | null
  dataTypes?: string[] | null
  operatingDataFrom?: string | null
  operatingDataTo?: string | null
  fuelCodeId?: number | null
  proposedCi?: string | number | null
  fuelTypeId?: number | null
  feedstock?: string | null
  feedstockRegion?: string | null
  feedstockTransportMode?: string | string[] | TransportModeDistance[] | null
  finishedFuelTransportMode?: string | string[] | TransportModeDistance[] | null
  coproducts?: string | null
  coProcessed?: string | null
  additionalAttributeIds?: number[]
  // Change-log snapshots carry the attribute names only.
  additionalAttributes?: AdditionalAttributeOption[] | string[]
}
export type AdditionalAttributeOption = {
  additionalAttributeId: number
  key: string
  name: string
  active?: boolean
  displayOrder?: number | null
}
type IdLabelOption = {
  type?: string
  fuelCode?: string
  fuelType?: string
  pathwayApplicationTypeId?: number
  pathwayFuelCodeTypeId?: number
  fuelTypeId?: number
  fuelCodeId?: number
}
type FuelCodeOption = IdLabelOption & {
  fuelCode: string
  fuelCodeId: number
  fuelTypeId?: number
  feedstock?: string
  feedstockLocation?: string
}
export type PathwayOptions = {
  pathwayApplicationTypes?: PathwayApplicationType[]
  pathwayFuelCodeTypes?: IdLabelOption[]
  fuelTypes?: IdLabelOption[]
  transportModes?: string[]
  fuelCodes?: FuelCodeOption[]
  additionalAttributes?: AdditionalAttributeOption[]
}
export type PathwayApplicationType = {
  pathwayApplicationTypeId: number
  type: string
}
export type PathwayFuelCodeType = {
  pathwayFuelCodeTypeId?: number
  type?: string
}
type TransportModeEntry = string | TransportModeDistance | null | undefined
export type PathwayLookupRow = PathwayGridRow & {
  applicationType?: { type?: string }
  fuelCodeType?: { type?: string }
  fuelCode?: { fuelCode?: string }
  fuelType?: { fuelType?: string }
  operating_data_from?: string
  operating_data_to?: string
  actionType?: string
  updated?: boolean
}
type GridContext = { errors?: Record<string, string[]> }

const APPLICATION_TYPE_RENEWAL = 'Renewal'
const ADJACENT_TRANSPORT_MODE = 'Adjacent'

type FuelCodeSuggestionClient = {
  get: (path: string) => Promise<{ data: unknown }>
}
type FuelCodeSuggestionQueryContext = {
  queryKey: readonly [string, string?]
  client: FuelCodeSuggestionClient
}

const fuelCodeFieldSuggestionQuery =
  (field: string) =>
  async ({ queryKey, client }: FuelCodeSuggestionQueryContext) => {
    const searchTerm = queryKey[1] || ''
    let path = apiRoutes.ciApplicationFuelCodeFieldSearch
    path += `field=${encodeURIComponent(field)}&query=${encodeURIComponent(
      searchTerm
    )}`
    const response = await client.get(path)
    return response.data
  }

export const normalizeTransportModes = (
  value: string | number | TransportModeEntry[] | null | undefined
): string[] => {
  if (!value && value !== 0) return []
  if (Array.isArray(value)) {
    return value
      .map((item) => {
        if (!item) return ''
        if (typeof item === 'object') {
          return item.transportMode || ''
        }
        return item
      })
      .filter(Boolean)
  }
  if (typeof value === 'string' && value.trim()) {
    return value
      .split(',')
      .map((v) => v.trim())
      .filter(Boolean)
  }
  return []
}

export const isAdjacentTransportMode = (transportMode: unknown): boolean =>
  transportMode?.toString().trim().toLowerCase() ===
  ADJACENT_TRANSPORT_MODE.toLowerCase()

const normalizeTransportDistance = (
  transportMode: string,
  distance: string | number | null | undefined
): string | number | null | undefined =>
  isAdjacentTransportMode(transportMode) ? 0 : distance

export const normalizeTransportModeDistances = (
  value: string | number | TransportModeEntry[] | null | undefined,
  fallbackDistance: string | number | null = null
): TransportModeDistance[] =>
  normalizeTransportModes(value).map((transportMode) => {
    const source = Array.isArray(value)
      ? value.find((item) => {
          if (!item || typeof item !== 'object') return item === transportMode
          return item.transportMode === transportMode
        })
      : null
    return {
      transportMode,
      distance: normalizeTransportDistance(
        transportMode,
        source && typeof source === 'object'
          ? (source.distance ?? fallbackDistance)
          : fallbackDistance
      )
    }
  })

const hasSelectedTransportModes = (
  value: string | number | TransportModeEntry[] | null | undefined
) => normalizeTransportModeDistances(value).length > 0

const hasMissingTransportModeDistance = (
  value: string | number | TransportModeEntry[] | null | undefined
) => {
  const modes = normalizeTransportModeDistances(value)
  return (
    modes.length > 0 &&
    modes.some(
      ({ distance }) =>
        distance === null ||
        distance === undefined ||
        distance === '' ||
        Number.isNaN(Number(distance)) ||
        Number(distance) < 0
    )
  )
}

const renderTransportModeDistances = (
  value: string | number | TransportModeEntry[] | null | undefined
) => {
  const modes = normalizeTransportModeDistances(value)
  if (modes.length > 0) {
    return modes.map(({ transportMode, distance }) => {
      if (distance === null || distance === undefined || distance === '') {
        return transportMode
      }
      return `${transportMode} (${distance} km)`
    })
  }
  return []
}

const hasModeLevelDistances = (
  value: string | number | TransportModeEntry[] | null | undefined
) =>
  Array.isArray(value) &&
  value.some(
    (item) =>
      item &&
      typeof item === 'object' &&
      item.distance !== null &&
      item.distance !== undefined
  )

const transportModePayloadValue = (
  value: string | number | TransportModeEntry[] | null | undefined
) =>
  hasModeLevelDistances(value) ||
  normalizeTransportModes(value).some(isAdjacentTransportMode)
    ? normalizeTransportModeDistances(value)
    : normalizeTransportModes(value)

export const isRenewalRow = (
  data: PathwayGridRow | null | undefined,
  applicationTypes: PathwayApplicationType[] = []
) => {
  if (!data?.applicationTypeId) return false
  const match = applicationTypes?.find(
    (t) => t.pathwayApplicationTypeId === data.applicationTypeId
  )
  return match?.type === APPLICATION_TYPE_RENEWAL
}

const renderSelectPlaceholder = (
  params: ICellRendererParams<PathwayGridRow, unknown>
) => params.value || <BCTypography variant="body4">Select</BCTypography>

const renderTextPlaceholder = (
  params: ICellRendererParams<PathwayGridRow, unknown>
) => params.value || <BCTypography variant="body4">Enter value</BCTypography>

const renderNumberPlaceholder = (
  params: ICellRendererParams<PathwayGridRow, unknown>
) =>
  params.value !== null && params.value !== undefined && params.value !== '' ? (
    params.value
  ) : (
    <BCTypography variant="body4">Enter number</BCTypography>
  )

const coProcessedOptions = ['No', 'Yes - FCC', 'Yes - DHT', 'Yes - Other']

export const DATA_TYPE_OPERATIONAL = 'Operational'
export const DATA_TYPE_DESIGN = 'Design'
export const DATA_TYPE_TRIAL = 'Trial'
export const PATHWAY_DATA_TYPES = [
  DATA_TYPE_OPERATIONAL,
  DATA_TYPE_DESIGN,
  DATA_TYPE_TRIAL
]

/** De-duplicate data types, drop unknown values, and use the display order. */
export const normalizeDataTypes = (value: unknown): string[] => {
  const values = Array.isArray(value)
    ? value
    : typeof value === 'string'
      ? value.split(',').map((item) => item.trim())
      : []
  return PATHWAY_DATA_TYPES.filter((type) => values.includes(type))
}

export const formatDataTypes = (value: unknown): string =>
  normalizeDataTypes(value).join(', ')

/** Operating data dates are optional only when Design is the sole data type. */
export const requiresOperatingDates = (value: unknown): boolean => {
  const dataTypes = normalizeDataTypes(value)
  return !(dataTypes.length === 1 && dataTypes[0] === DATA_TYPE_DESIGN)
}

const parseIsoDate = (value: string): Date | null => {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value)
  if (!match) return null
  return new Date(
    Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3]))
  )
}

/**
 * True when the inclusive range spans at least one full year:
 * 2025-01-01 to 2025-12-31 passes, 2025-01-01 to 2025-12-30 does not.
 * Mirrors ``operating_dates_cover_full_year`` in the backend schema.
 */
export const operatingDatesCoverFullYear = (
  from?: string | null,
  to?: string | null
): boolean => {
  if (!from || !to) return false
  const start = parseIsoDate(from)
  const end = parseIsoDate(to)
  if (!start || !end) return false
  const anniversary = new Date(start)
  anniversary.setUTCFullYear(start.getUTCFullYear() + 1)
  // Feb 29 has no anniversary; setUTCFullYear rolls it to Mar 1, which
  // makes the year end on Feb 28 as the backend does.
  const day = 24 * 60 * 60 * 1000
  const coveredDays = Math.round((end.getTime() - start.getTime()) / day) + 1
  const yearDays = Math.round((anniversary.getTime() - start.getTime()) / day)
  return coveredDays >= yearDays
}

const FULL_YEAR_FUEL_CODE_DURATION_YEARS = 3

const fuelCodeTypeDurationYears = (type?: string | null): number => {
  const match = /(\d+)\s*-\s*year/i.exec(type || '')
  return match ? Number(match[1]) : 1
}

/** Operational data for a 3-year fuel code must cover a full year. */
export const requiresFullYearOfOperatingData = (
  row: PathwayGridRow,
  fuelCodeTypes: PathwayFuelCodeType[] = []
): boolean => {
  if (!normalizeDataTypes(row.dataTypes).includes(DATA_TYPE_OPERATIONAL)) {
    return false
  }
  const fuelCodeType = fuelCodeTypes.find(
    (type) => type.pathwayFuelCodeTypeId === row.fuelCodeTypeId
  )
  return (
    fuelCodeTypeDurationYears(fuelCodeType?.type) ===
    FULL_YEAR_FUEL_CODE_DURATION_YEARS
  )
}

/** Operational row on a 3-year fuel code whose dates are less than a year. */
export const hasPartialYearOperatingData = (
  row: PathwayGridRow,
  fuelCodeTypes: PathwayFuelCodeType[] = []
): boolean =>
  requiresFullYearOfOperatingData(row, fuelCodeTypes) &&
  Boolean(row.operatingDataFrom && row.operatingDataTo) &&
  !operatingDatesCoverFullYear(row.operatingDataFrom, row.operatingDataTo)

const cellErrorStyle = (
  params: CellClassParams<PathwayGridRow, unknown, GridContext>
) => {
  const id = params.data?.id
  const rowErrors = id ? params.context?.errors?.[id] : undefined
  if (params.colDef.field && rowErrors?.includes(params.colDef.field)) {
    return { borderColor: 'red' }
  }
  return { borderColor: 'unset' }
}

const transportModeCellRenderer = (
  params: ICellRendererParams<PathwayGridRow, TransportGridValue, unknown>
) => {
  const values = renderTransportModeDistances(params.value)
  if (values.length > 0) {
    return <CommonArrayRenderer {...params} value={values} disableLink />
  }
  return <BCTypography variant="body4">Select</BCTypography>
}

const transportModeSummaryRenderer = (
  params: ICellRendererParams<PathwayGridRow, TransportGridValue>
) => {
  const values = renderTransportModeDistances(params.value)
  if (values.length > 0) {
    return <CommonArrayRenderer {...params} value={values} disableLink />
  }
  return ''
}

const createTransportModeValueSetter =
  () =>
  (
    params: ValueSetterParams<PathwayGridRow, TransportGridValue, GridContext>
  ) => {
    if (!params.data) return false
    const field = params.colDef.field
    if (!field) return false
    params.data[field] = normalizeTransportModeDistances(params.newValue)
    return true
  }

/**
 * Apply the locked fields auto-populated from the selected fuel code on
 * a Renewal row. The fuel code carries the canonical fuel type, feedstock,
 * and feedstock region — the spec says these should be locked on
 * Renewal so the applicant cannot diverge from the source pathway.
 */
const applyFuelCodeAutofill = (
  rowData: PathwayGridRow,
  fuelCode?: FuelCodeOption
) => {
  if (!fuelCode) return rowData
  return {
    ...rowData,
    fuelCodeId: fuelCode.fuelCodeId,
    fuelTypeId: fuelCode.fuelTypeId ?? rowData.fuelTypeId,
    feedstock: fuelCode.feedstock ?? rowData.feedstock,
    feedstockRegion: fuelCode.feedstockLocation ?? rowData.feedstockRegion
  }
}

export const buildPathwayColDefs = ({
  optionsData,
  canEdit
}: {
  optionsData?: PathwayOptions
  canEdit: boolean
}): ColDef<PathwayGridRow>[] => {
  const applicationTypes = optionsData?.pathwayApplicationTypes || []
  const fuelCodeTypes = optionsData?.pathwayFuelCodeTypes || []
  const fuelTypes = optionsData?.fuelTypes || []
  const transportModes = optionsData?.transportModes || []
  const fuelCodes = optionsData?.fuelCodes || []
  const additionalAttributes = optionsData?.additionalAttributes || []

  const isRenewal = (params: { data?: PathwayGridRow }) =>
    isRenewalRow(params.data, applicationTypes)
  const lockedOnRenewal = (params: { data?: PathwayGridRow }) =>
    canEdit && !isRenewal(params)

  return [
    {
      colId: 'action',
      headerName: i18n.t('carbonIntensity:step2.action'),
      cellRenderer: ActionsRenderer,
      cellRendererParams: (params: { data?: PathwayGridRow }) => ({
        enableDuplicate: canEdit && !isRenewal(params),
        enableDelete: canEdit
      }),
      pinned: 'left' as const,
      maxWidth: 200,
      minWidth: 200,
      editable: false,
      suppressKeyboardEvent,
      filter: false
    },
    { field: 'id', hide: true },
    { field: 'pathwayId', hide: true },
    {
      field: 'applicationTypeId',
      headerName: i18n.t('carbonIntensity:step2.applicationType'),
      headerComponent: canEdit ? RequiredHeader : undefined,
      editable: canEdit,
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: {
        options: applicationTypes.map((t) => t.type),
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      suppressKeyboardEvent,
      cellRenderer: renderSelectPlaceholder,
      valueGetter: (params: ValueGetterParams<PathwayGridRow>) =>
        applicationTypes.find(
          (t) => t.pathwayApplicationTypeId === params.data?.applicationTypeId
        )?.type ?? '',
      valueSetter: (params: ValueSetterParams<PathwayGridRow>) => {
        if (!params.data) return false
        const match = applicationTypes.find((t) => t.type === params.newValue)
        if (!match) return false
        params.data.applicationTypeId = match.pathwayApplicationTypeId
        if (match.type === APPLICATION_TYPE_RENEWAL) {
          params.data.proposedCi = null
        } else {
          params.data.fuelCodeId = null
        }
        return true
      },
      minWidth: 230
    },
    {
      field: 'fuelCodeTypeId',
      headerName: i18n.t('carbonIntensity:step2.proposedFuelCodeType'),
      headerComponent: canEdit ? RequiredHeader : undefined,
      editable: canEdit,
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: {
        options: fuelCodeTypes.map((t) => t.type),
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      suppressKeyboardEvent,
      cellRenderer: renderSelectPlaceholder,
      valueGetter: (params: ValueGetterParams<PathwayGridRow>) =>
        fuelCodeTypes.find(
          (t) => t.pathwayFuelCodeTypeId === params.data?.fuelCodeTypeId
        )?.type ?? '',
      valueSetter: (params: ValueSetterParams<PathwayGridRow>) => {
        if (!params.data) return false
        const match = fuelCodeTypes.find((t) => t.type === params.newValue)
        if (!match) return false
        params.data.fuelCodeTypeId = match.pathwayFuelCodeTypeId
        return true
      },
      minWidth: 280
    },
    {
      field: 'dataTypes',
      headerName: i18n.t('carbonIntensity:step2.dataType'),
      headerComponent: canEdit ? RequiredHeader : undefined,
      editable: canEdit,
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: {
        options: PATHWAY_DATA_TYPES,
        multiple: true,
        disableCloseOnSelect: true,
        freeSolo: false,
        openOnFocus: true
      },
      suppressKeyboardEvent,
      valueGetter: (params: ValueGetterParams<PathwayGridRow>) =>
        normalizeDataTypes(params.data?.dataTypes),
      valueSetter: (params: ValueSetterParams<PathwayGridRow>) => {
        if (!params.data) return false
        params.data.dataTypes = normalizeDataTypes(params.newValue)
        return true
      },
      cellRenderer: (params: ICellRendererParams<PathwayGridRow, unknown>) => {
        const values = Array.isArray(params.value) ? params.value : []
        return values.length ? (
          <CommonArrayRenderer {...params} value={values} disableLink />
        ) : (
          <BCTypography variant="body4">Select</BCTypography>
        )
      },
      minWidth: 240
    },
    {
      field: 'operatingDataFrom',
      headerName: i18n.t('carbonIntensity:step2.operatingDataFrom'),
      editable: canEdit,
      cellEditor: DateEditor,
      suppressKeyboardEvent,
      cellRenderer: (params: ICellRendererParams<PathwayGridRow, unknown>) => (
        <BCTypography variant="body4">
          {String(params.value || 'YYYY-MM-DD')}
        </BCTypography>
      ),
      minWidth: 360
    },
    {
      field: 'operatingDataTo',
      headerName: i18n.t('carbonIntensity:step2.operatingDataTo'),
      editable: canEdit,
      cellEditor: DateEditor,
      suppressKeyboardEvent,
      cellRenderer: (params: ICellRendererParams<PathwayGridRow, unknown>) => (
        <BCTypography variant="body4">
          {String(params.value || 'YYYY-MM-DD')}
        </BCTypography>
      ),
      minWidth: 330
    },
    {
      field: 'fuelCodeId',
      headerName: i18n.t('carbonIntensity:step2.fuelCodeIteration'),
      // Only enabled (and required) for Renewal rows. The wireframe shows
      // this column greyed out for "New" rows.
      editable: (params: EditableCallbackParams<PathwayGridRow>) =>
        canEdit && isRenewal(params),
      headerComponent: canEdit ? RequiredHeader : undefined,
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: {
        options: fuelCodes.map((fc) => fc.fuelCode),
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      suppressKeyboardEvent,
      // When the applicant's organization owns no renewable iterations the
      // editor dropdown is empty; a browser tooltip on the cell explains why
      // (BCGridEditor sets enableBrowserTooltips).
      tooltipValueGetter: (params: ITooltipParams<PathwayGridRow>) =>
        isRenewal(params) && fuelCodes.length === 0
          ? i18n.t('carbonIntensity:step2.noEligibleFuelCodes')
          : null,
      cellRenderer: (params: ICellRendererParams<PathwayGridRow, unknown>) => {
        if (!isRenewal(params)) {
          return <BCTypography variant="body4">—</BCTypography>
        }
        const match = fuelCodes.find(
          (fc) => fc.fuelCodeId === params.data?.fuelCodeId
        )
        if (match) {
          return match.fuelCode
        }
        return (
          <BCTypography variant="body4">
            {fuelCodes.length === 0 ? 'No eligible iterations' : 'Select'}
          </BCTypography>
        )
      },
      cellStyle: (
        params: CellClassParams<PathwayGridRow, unknown, GridContext>
      ) => {
        const base = cellErrorStyle(params)
        if (!isRenewal(params)) {
          return { ...base, backgroundColor: '#f5f5f5' }
        }
        return base
      },
      valueGetter: (params: ValueGetterParams<PathwayGridRow>) => {
        const match = fuelCodes.find(
          (fc) => fc.fuelCodeId === params.data?.fuelCodeId
        )
        return match?.fuelCode ?? ''
      },
      valueSetter: (params: ValueSetterParams<PathwayGridRow>) => {
        if (!params.data) return false
        if (!params.newValue) {
          params.data.fuelCodeId = null
          return true
        }
        const match = fuelCodes.find((fc) => fc.fuelCode === params.newValue)
        if (!match) return false
        Object.assign(params.data, applyFuelCodeAutofill(params.data, match))
        return true
      },
      minWidth: 230
    },
    {
      field: 'proposedCi',
      headerName: i18n.t('carbonIntensity:step2.proposedCi'),
      headerComponent: canEdit ? RequiredHeader : undefined,
      // Proposed CI must stay editable for both New and Renewal applications
      // (ticket #4532) — it is never carried over from the existing fuel code.
      editable: canEdit,
      cellEditor: 'agNumberCellEditor',
      cellEditorParams: { precision: 2, showStepperButtons: false },
      type: 'numericColumn',
      cellRenderer: renderNumberPlaceholder,
      cellStyle: cellErrorStyle,
      minWidth: 280
    },
    {
      field: 'fuelTypeId',
      headerName: i18n.t('carbonIntensity:step2.fuelType'),
      headerComponent: canEdit ? RequiredHeader : undefined,
      editable: lockedOnRenewal,
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: {
        options: fuelTypes.map((ft) => ft.fuelType),
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      suppressKeyboardEvent,
      cellRenderer: renderSelectPlaceholder,
      cellStyle: (
        params: CellClassParams<PathwayGridRow, unknown, GridContext>
      ) => {
        const base = cellErrorStyle(params)
        if (isRenewal(params)) return { ...base, backgroundColor: '#f5f5f5' }
        return base
      },
      valueGetter: (params: ValueGetterParams<PathwayGridRow>) =>
        fuelTypes.find((t) => t.fuelTypeId === params.data?.fuelTypeId)
          ?.fuelType ?? '',
      valueSetter: (params: ValueSetterParams<PathwayGridRow>) => {
        if (!params.data) return false
        const match = fuelTypes.find((t) => t.fuelType === params.newValue)
        if (!match) return false
        params.data.fuelTypeId = match.fuelTypeId
        return true
      },
      minWidth: 220
    },
    {
      field: 'feedstock',
      headerName: i18n.t('carbonIntensity:step2.feedstock'),
      headerComponent: canEdit ? RequiredHeader : undefined,
      editable: lockedOnRenewal,
      cellEditor: AsyncSuggestionEditor,
      suppressKeyboardEvent,
      cellEditorParams: (params: ICellEditorParams<PathwayGridRow>) => ({
        queryKey: 'ci-feedstock-search',
        queryFn: fuelCodeFieldSuggestionQuery('feedstock'),
        api: params.api
      }),
      cellRenderer: renderTextPlaceholder,
      minWidth: 220
    },
    {
      field: 'feedstockRegion',
      headerName: i18n.t('carbonIntensity:step2.feedstockRegion'),
      headerComponent: canEdit ? RequiredHeader : undefined,
      editable: lockedOnRenewal,
      cellEditor: AsyncSuggestionEditor,
      suppressKeyboardEvent,
      cellEditorParams: (params: ICellEditorParams<PathwayGridRow>) => ({
        queryKey: 'ci-feedstock-location-search',
        queryFn: fuelCodeFieldSuggestionQuery('feedstockLocation'),
        api: params.api
      }),
      cellRenderer: renderTextPlaceholder,
      minWidth: 230
    },
    {
      field: 'feedstockTransportMode',
      headerName: i18n.t('carbonIntensity:step2.feedstockTransportMode'),
      headerComponent: canEdit ? RequiredHeader : undefined,
      editable: canEdit,
      cellEditor: TransportModeDistanceCellEditor,
      cellEditorPopup: true,
      cellEditorPopupPosition: 'under' as const,
      cellEditorParams: {
        options: transportModes
      },
      suppressKeyboardEvent,
      cellRenderer: transportModeCellRenderer,
      valueSetter: createTransportModeValueSetter(),
      minWidth: 320
    },
    {
      field: 'coproducts',
      headerName: i18n.t('carbonIntensity:step2.coproducts'),
      editable: canEdit,
      cellEditor: 'agTextCellEditor',
      cellRenderer: renderTextPlaceholder,
      minWidth: 240
    },
    {
      field: 'coProcessed',
      headerName: i18n.t('carbonIntensity:step2.coProcessed'),
      editable: canEdit,
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: {
        options: coProcessedOptions,
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      suppressKeyboardEvent,
      valueGetter: (params: ValueGetterParams<PathwayGridRow>) =>
        params.data?.coProcessed || 'No',
      valueSetter: (params: ValueSetterParams<PathwayGridRow>) => {
        if (!params.data) return false
        params.data.coProcessed = coProcessedOptions.includes(
          String(params.newValue)
        )
          ? String(params.newValue)
          : 'No'
        return true
      },
      cellRenderer: renderSelectPlaceholder,
      minWidth: 220
    },
    {
      field: 'finishedFuelTransportMode',
      headerName: i18n.t('carbonIntensity:step2.finishedFuelTransportMode'),
      headerComponent: canEdit ? RequiredHeader : undefined,
      editable: canEdit,
      cellEditor: TransportModeDistanceCellEditor,
      cellEditorPopup: true,
      cellEditorPopupPosition: 'under' as const,
      cellEditorParams: {
        options: transportModes
      },
      suppressKeyboardEvent,
      cellRenderer: transportModeCellRenderer,
      valueSetter: createTransportModeValueSetter(),
      minWidth: 340
    },
    {
      field: 'additionalAttributeIds',
      headerName: i18n.t('carbonIntensity:step2.additionalAttributes'),
      editable: canEdit,
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: {
        options: additionalAttributes.map((attribute) => attribute.name),
        multiple: true,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      suppressKeyboardEvent,
      valueGetter: (params: ValueGetterParams<PathwayGridRow>) =>
        additionalAttributes
          .filter((attribute) =>
            (params.data?.additionalAttributeIds || []).includes(
              attribute.additionalAttributeId
            )
          )
          .map((attribute) => attribute.name),
      valueSetter: (params: ValueSetterParams<PathwayGridRow>) => {
        if (!params.data) return false
        const names = Array.isArray(params.newValue)
          ? params.newValue
          : typeof params.newValue === 'string'
            ? params.newValue
                .split(',')
                .map((value) => value.trim())
                .filter(Boolean)
            : []
        params.data.additionalAttributeIds = additionalAttributes
          .filter((attribute) => names.includes(attribute.name))
          .map((attribute) => attribute.additionalAttributeId)
        return true
      },
      cellRenderer: (params: ICellRendererParams<PathwayGridRow, unknown>) => {
        const values = Array.isArray(params.value) ? params.value : []
        return values.length ? (
          <CommonArrayRenderer {...params} value={values} disableLink />
        ) : (
          <BCTypography variant="body4">Select</BCTypography>
        )
      },
      minWidth: 280
    }
  ].map((colDef) => ({
    cellStyle: cellErrorStyle,
    ...colDef
  }))
}

const formatSummaryDate = (
  value: string | number | Date | null | undefined
): string => {
  if (!value) return ''
  try {
    const d = new Date(value)
    if (Number.isNaN(d.getTime())) return String(value)
    return d.toISOString().slice(0, 10)
  } catch {
    return String(value)
  }
}

type PathwaySummaryValueParams = Pick<
  ValueGetterParams<PathwayLookupRow>,
  'data'
>
type PathwaySummaryColumn = Omit<ColDef<PathwayLookupRow>, 'valueGetter'> & {
  valueGetter?: (params: PathwaySummaryValueParams) => unknown
}

export const ciApplicationPathwaySummaryColDefs = ({
  optionsData,
  proposedFuelCodeEffectiveDate
}: {
  optionsData?: PathwayOptions
  proposedFuelCodeEffectiveDate?: string | null
}): PathwaySummaryColumn[] => {
  const applicationTypes = optionsData?.pathwayApplicationTypes || []
  const fuelCodeTypes = optionsData?.pathwayFuelCodeTypes || []
  const fuelTypes = optionsData?.fuelTypes || []

  const applicationTypeLabel = (data?: PathwayLookupRow) =>
    data?.applicationType?.type ||
    applicationTypes.find(
      (t) => t.pathwayApplicationTypeId === data?.applicationTypeId
    )?.type ||
    ''

  const fuelCodeTypeLabel = (data?: PathwayLookupRow) =>
    data?.fuelCodeType?.type ||
    fuelCodeTypes.find((t) => t.pathwayFuelCodeTypeId === data?.fuelCodeTypeId)
      ?.type ||
    ''

  const fuelCodeLabel = (data?: PathwayLookupRow) =>
    data?.fuelCode?.fuelCode || ''

  const fuelTypeLabel = (data?: PathwayLookupRow) =>
    data?.fuelType?.fuelType ||
    fuelTypes.find((t) => t.fuelTypeId === data?.fuelTypeId)?.fuelType ||
    ''

  return [
    {
      field: 'applicationTypeId',
      headerName: i18n.t('carbonIntensity:step2.applicationType'),
      valueGetter: ({ data }) => applicationTypeLabel(data),
      minWidth: 190
    },
    {
      field: 'fuelCodeTypeId',
      headerName: i18n.t('carbonIntensity:step2.proposedFuelCodeType'),
      valueGetter: ({ data }) => fuelCodeTypeLabel(data),
      minWidth: 240
    },
    {
      field: 'dataTypes',
      headerName: i18n.t('carbonIntensity:step2.dataType'),
      valueGetter: ({ data }) => formatDataTypes(data?.dataTypes),
      minWidth: 200
    },
    {
      field: 'operatingDataFrom',
      headerName: i18n.t('carbonIntensity:step2.operatingDataFrom'),
      valueGetter: ({ data }) =>
        formatSummaryDate(
          data?.operatingDataFrom ||
            data?.operating_data_from ||
            proposedFuelCodeEffectiveDate
        ),
      minWidth: 300
    },
    {
      field: 'operatingDataTo',
      headerName: i18n.t('carbonIntensity:step2.operatingDataTo'),
      valueGetter: ({ data }) =>
        formatSummaryDate(data?.operatingDataTo || data?.operating_data_to),
      minWidth: 280
    },
    {
      field: 'fuelCodeId',
      headerName: i18n.t('carbonIntensity:step2.fuelCodeIteration'),
      valueGetter: ({ data }) => fuelCodeLabel(data) || '—',
      minWidth: 210
    },
    {
      field: 'proposedCi',
      headerName: i18n.t('carbonIntensity:step2.proposedCi'),
      minWidth: 300
    },
    {
      field: 'fuelTypeId',
      headerName: i18n.t('carbonIntensity:step2.fuelType'),
      valueGetter: ({ data }) => fuelTypeLabel(data),
      minWidth: 220
    },
    {
      field: 'feedstock',
      headerName: i18n.t('carbonIntensity:step2.feedstock'),
      minWidth: 220
    },
    {
      field: 'feedstockRegion',
      headerName: i18n.t('carbonIntensity:step2.feedstockRegion'),
      minWidth: 220
    },
    {
      field: 'feedstockTransportMode',
      headerName: i18n.t('carbonIntensity:step2.feedstockTransportMode'),
      valueGetter: ({ data }) =>
        normalizeTransportModeDistances(data?.feedstockTransportMode),
      cellRenderer: transportModeSummaryRenderer,
      minWidth: 320
    },
    {
      field: 'coproducts',
      headerName: i18n.t('carbonIntensity:step2.coproducts'),
      minWidth: 240
    },
    {
      field: 'coProcessed',
      headerName: i18n.t('carbonIntensity:step2.coProcessed'),
      minWidth: 220
    },
    {
      field: 'finishedFuelTransportMode',
      headerName: i18n.t('carbonIntensity:step2.finishedFuelTransportMode'),
      valueGetter: ({ data }) =>
        normalizeTransportModeDistances(data?.finishedFuelTransportMode),
      cellRenderer: transportModeSummaryRenderer,
      minWidth: 340
    },
    {
      field: 'additionalAttributes',
      headerName: i18n.t('carbonIntensity:step2.additionalAttributes'),
      valueGetter: ({ data }) =>
        (data?.additionalAttributes || []).map((attribute) =>
          typeof attribute === 'string' ? attribute : attribute.name
        ),
      cellRenderer: (params: ICellRendererParams) => {
        const values = Array.isArray(params.value) ? params.value : []
        return values.length ? (
          <CommonArrayRenderer
            {...params}
            value={values as string[]}
            disableLink
          />
        ) : (
          ''
        )
      },
      minWidth: 280
    }
  ]
}

export const ciApplicationPathwayChangelogColDefs = ({
  optionsData,
  proposedFuelCodeEffectiveDate
}: {
  optionsData?: PathwayOptions
  proposedFuelCodeEffectiveDate?: string | null
}): ColDef<PathwayLookupRow>[] => [
  {
    field: 'actionType',
    headerName: i18n.t('carbonIntensity:summary.changeAction'),
    minWidth: 140,
    valueGetter: ({ data }) => {
      if (data?.actionType === 'UPDATE') {
        return data?.updated ? 'Edited old' : 'Edited new'
      }
      if (data?.actionType === 'DELETE') return 'Deleted'
      if (data?.actionType === 'CREATE') return 'Added'
      return data?.actionType || ''
    },
    cellStyle: (params) => {
      if (params.data?.actionType === 'UPDATE') {
        return { backgroundColor: colors.alerts.warning.background }
      }
    }
  },
  ...ciApplicationPathwaySummaryColDefs({
    optionsData,
    proposedFuelCodeEffectiveDate
  }).map((colDef) => ({
    ...colDef,
    cellStyle: (params: CellClassParams<PathwayLookupRow, unknown, unknown>) =>
      changelogCellStyle(params, colDef.field ?? '')
  }))
]

export const defaultColDef = {
  editable: false,
  resizable: true,
  filter: false,
  floatingFilter: false,
  sortable: false,
  singleClickEdit: true,
  wrapHeaderText: true,
  autoHeaderHeight: true
}

/**
 * Validate a single row client-side. Returns a list of bad field names;
 * empty list means the row is OK.
 */
export const validatePathwayRow = (
  row: PathwayGridRow,
  applicationTypes: PathwayApplicationType[],
  fuelCodeTypes: PathwayFuelCodeType[] = []
): string[] => {
  const errors = []
  if (!row.applicationTypeId) errors.push('applicationTypeId')
  if (!row.fuelCodeTypeId) errors.push('fuelCodeTypeId')
  const dataTypes = normalizeDataTypes(row.dataTypes)
  if (!dataTypes.length) {
    errors.push('dataTypes')
  } else if (requiresOperatingDates(dataTypes)) {
    if (!row.operatingDataFrom) errors.push('operatingDataFrom')
    if (!row.operatingDataTo) errors.push('operatingDataTo')
  }
  if (
    row.operatingDataFrom &&
    row.operatingDataTo &&
    row.operatingDataTo < row.operatingDataFrom
  ) {
    errors.push('operatingDataTo')
  } else if (hasPartialYearOperatingData(row, fuelCodeTypes)) {
    errors.push('operatingDataFrom', 'operatingDataTo')
  }
  if (
    row.proposedCi === null ||
    row.proposedCi === undefined ||
    row.proposedCi === '' ||
    Number.isNaN(Number(row.proposedCi))
  ) {
    errors.push('proposedCi')
  }
  if (!row.fuelTypeId) errors.push('fuelTypeId')
  if (!row.feedstock?.toString().trim()) errors.push('feedstock')
  if (!row.feedstockRegion?.toString().trim()) errors.push('feedstockRegion')
  if (!hasSelectedTransportModes(row.feedstockTransportMode)) {
    errors.push('feedstockTransportMode')
  } else if (hasMissingTransportModeDistance(row.feedstockTransportMode)) {
    errors.push('feedstockTransportMode', 'feedstockTransportModeDistance')
  }
  if (!hasSelectedTransportModes(row.finishedFuelTransportMode)) {
    errors.push('finishedFuelTransportMode')
  } else if (hasMissingTransportModeDistance(row.finishedFuelTransportMode)) {
    errors.push(
      'finishedFuelTransportMode',
      'finishedFuelTransportModeDistance'
    )
  }

  if (isRenewalRow(row, applicationTypes) && !row.fuelCodeId) {
    errors.push('fuelCodeId')
  }
  return errors
}

const FIELD_LABEL_KEYS: Record<string, string> = {
  applicationTypeId: 'carbonIntensity:step2.applicationType',
  fuelCodeTypeId: 'carbonIntensity:step2.proposedFuelCodeType',
  dataTypes: 'carbonIntensity:step2.dataType',
  operatingDataFrom: 'carbonIntensity:step2.operatingDataFrom',
  operatingDataTo: 'carbonIntensity:step2.operatingDataTo',
  fuelCodeId: 'carbonIntensity:step2.fuelCodeIteration',
  proposedCi: 'carbonIntensity:step2.proposedCi',
  fuelTypeId: 'carbonIntensity:step2.fuelType',
  feedstock: 'carbonIntensity:step2.feedstock',
  feedstockRegion: 'carbonIntensity:step2.feedstockRegion',
  feedstockTransportMode: 'carbonIntensity:step2.feedstockTransportMode',
  feedstockTransportModeDistance:
    'carbonIntensity:step2.feedstockTransportModeDistance',
  finishedFuelTransportMode: 'carbonIntensity:step2.finishedFuelTransportMode',
  coProcessed: 'carbonIntensity:step2.coProcessed',
  finishedFuelTransportModeDistance:
    'carbonIntensity:step2.finishedFuelTransportModeDistance'
}

export const fieldLabels = (
  fields: string[],
  t: (key: string) => string
): string[] =>
  fields
    .map((field) =>
      FIELD_LABEL_KEYS[field] ? t(FIELD_LABEL_KEYS[field]) : field
    )
    .filter(Boolean)

export const rowToApiPayload = (row: PathwayGridRow) => ({
  pathwayId: row.pathwayId ?? null,
  applicationTypeId: Number(row.applicationTypeId),
  fuelCodeTypeId: Number(row.fuelCodeTypeId),
  dataTypes: normalizeDataTypes(row.dataTypes),
  operatingDataFrom: row.operatingDataFrom || null,
  operatingDataTo: row.operatingDataTo || null,
  fuelCodeId: row.fuelCodeId ? Number(row.fuelCodeId) : null,
  proposedCi: Number(row.proposedCi),
  fuelTypeId: Number(row.fuelTypeId),
  feedstock: row.feedstock?.toString().trim() ?? '',
  feedstockRegion: row.feedstockRegion?.toString().trim() ?? '',
  feedstockTransportMode: transportModePayloadValue(row.feedstockTransportMode),
  coproducts: row.coproducts?.toString().trim() || null,
  coProcessed: row.coProcessed || 'No',
  finishedFuelTransportMode: transportModePayloadValue(
    row.finishedFuelTransportMode
  ),
  additionalAttributeIds: (row.additionalAttributeIds || []).map(Number)
})

export const apiToRow = (pathway: PathwayGridRow & { pathwayId: number }) => ({
  id: `pathway-${pathway.pathwayId}`,
  pathwayId: pathway.pathwayId,
  applicationTypeId: pathway.applicationTypeId,
  fuelCodeTypeId: pathway.fuelCodeTypeId,
  dataTypes: normalizeDataTypes(pathway.dataTypes),
  operatingDataFrom: pathway.operatingDataFrom || '',
  operatingDataTo: pathway.operatingDataTo || '',
  fuelCodeId: pathway.fuelCodeId,
  proposedCi: pathway.proposedCi != null ? Number(pathway.proposedCi) : null,
  fuelTypeId: pathway.fuelTypeId,
  feedstock: pathway.feedstock,
  feedstockRegion: pathway.feedstockRegion,
  feedstockTransportMode: hasModeLevelDistances(pathway.feedstockTransportMode)
    ? normalizeTransportModeDistances(pathway.feedstockTransportMode)
    : normalizeTransportModes(pathway.feedstockTransportMode),
  coproducts: pathway.coproducts,
  coProcessed: pathway.coProcessed || 'No',
  finishedFuelTransportMode: hasModeLevelDistances(
    pathway.finishedFuelTransportMode
  )
    ? normalizeTransportModeDistances(pathway.finishedFuelTransportMode)
    : normalizeTransportModes(pathway.finishedFuelTransportMode),
  additionalAttributeIds: (pathway.additionalAttributes || [])
    .map((attribute: unknown) =>
      typeof attribute === 'object' && attribute
        ? Number(
            (attribute as { additionalAttributeId?: number })
              .additionalAttributeId
          )
        : Number(attribute)
    )
    .filter((attributeId: number) => Number.isFinite(attributeId))
})
