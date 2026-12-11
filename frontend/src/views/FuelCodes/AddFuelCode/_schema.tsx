import type {
  CellClassParams,
  ICellEditorParams,
  ICellRendererParams,
  ValueSetterParams,
  ColDef
} from 'ag-grid-community'
import type { AxiosInstance } from 'axios'
import type { ReactNode } from 'react'
import type { OptionsData } from '@/types/schema'
import type { GridErrors } from '@/utils/grid/errorRenderers'
import { suppressKeyboardEvent } from '@/utils/grid/eventHandlers'
import { AsyncSuggestionEditor } from '@/components/BCDataGrid/components/Editors/AsyncSuggestionEditor'
import { AutocompleteCellEditor } from '@/components/BCDataGrid/components/Editors/AutocompleteCellEditor'
import { DateEditor } from '@/components/BCDataGrid/components/Editors/DateEditor'
import { NumberEditor } from '@/components/BCDataGrid/components/Editors/NumberEditor'
import { RequiredHeader } from '@/components/BCDataGrid/components/Renderers/RequiredHeader'
import { TransportModeDistanceCellEditor } from '@/components/BCDataGrid/components/Editors/TransportModeDistanceCellEditor'
import { apiRoutes } from '@/constants/routes'
import { CO_PROCESSED_OPTIONS } from '@/constants/statuses'
import i18n from '@/i18n'
import { CommonArrayRenderer } from '@/utils/grid/cellRenderers'
import BCTypography from '@/components/BCTypography'
import { actions, validation } from '@/components/BCDataGrid/columns'
import { numberFormatter } from '@/utils/formatters'
import { FuelCodeCellRenderer } from './FuelCodeCellRenderer'

const getFieldOptions = (optionsData?: OptionsData) => ({
  feedstock: optionsData?.fieldOptions?.feedstock || [],
  feedstockLocation: optionsData?.fieldOptions?.feedstockLocation || [],
  feedstockMisc: optionsData?.fieldOptions?.feedstockMisc || []
})

const cellErrorStyle = (params: CellClassParams) => {
  const validationFields =
    params.data.validationErrors ||
    (typeof params.data.validationMsg === 'object'
      ? params.data.validationMsg
      : null)

  if (validationFields?.[params.colDef.field as string]) {
    return { borderColor: 'red' }
  }
  return { borderColor: 'unset' }
}

const createCellRenderer =
  (
    field: string,
    customRenderer: ((params: ICellRendererParams) => ReactNode) | null = null
  ) =>
  (params: ICellRendererParams) => (
    <FuelCodeCellRenderer
      params={params}
      field={field}
      customRenderer={customRenderer}
    />
  )

const getTransportModeName = (value: unknown): string => {
  if (!value) return ''
  if (typeof value === 'string' || typeof value === 'number') {
    return value.toString()
  }
  const record = value as Record<string, unknown>
  return (
    getTransportModeName(record.transportMode) ||
    getTransportModeName(record.transport_mode) ||
    getTransportModeName(record.mode) ||
    getTransportModeName(record.name) ||
    getTransportModeName(record.label) ||
    getTransportModeName(record.value) ||
    getTransportModeName(record.feedstockFuelTransportMode) ||
    getTransportModeName(record.feedstock_fuel_transport_mode) ||
    getTransportModeName(record.finishedFuelTransportMode) ||
    getTransportModeName(record.finished_fuel_transport_mode)
  )
}

export const normalizeTransportModeDistances = (value: unknown) => {
  const values: unknown[] = Array.isArray(value)
    ? value
    : typeof value === 'string' && value.trim()
      ? value.split(',').map((item) => item.trim())
      : []

  return values
    .map((item) => {
      if (!item) return null
      if (typeof item === 'object') {
        return {
          transportMode: getTransportModeName(item),
          distance: (item as Record<string, unknown>).distance ?? ''
        }
      }
      return { transportMode: getTransportModeName(item), distance: '' }
    })
    .filter((item): item is NonNullable<typeof item> => !!item?.transportMode)
}

// The grid shows a missing distance as '', but the API only accepts a number
// or null, so send null when no distance was entered.
export const normalizeTransportModeDistancesForSave = (value: unknown) =>
  normalizeTransportModeDistances(value).map((item) => ({
    transport_mode: item.transportMode,
    distance: item.distance === '' ? null : item.distance
  }))

const renderTransportModeDistances = (params: ICellRendererParams) => {
  const values = normalizeTransportModeDistances(params.value)
  if (!values.length) return <BCTypography variant="body4">Select</BCTypography>
  return (
    <CommonArrayRenderer
      {...params}
      value={values.map(({ transportMode, distance }) =>
        distance === null || distance === undefined || distance === ''
          ? transportMode
          : `${transportMode} (${distance} km)`
      )}
    />
  )
}

const transportModeValueSetter = (params: ValueSetterParams) => {
  params.data[params.colDef.field as string] = normalizeTransportModeDistances(
    params.newValue
  )
  return true
}

export const fuelCodeColDefs = (
  optionsData: OptionsData | undefined,
  _errors: GridErrors,
  isCreate: boolean,
  canEdit: boolean,
  isNotesRequired: boolean = false,
  canEditCi: boolean = true
): ColDef[] => {
  const fieldOptions = getFieldOptions(optionsData)

  return [
    validation,
    actions({
      enableDuplicate: isCreate,
      enableDelete: canEdit,
      hide: !canEdit
    }),
    {
      field: 'id',
      hide: true
    },
    {
      field: 'fuelCodeId',
      hide: true
    },
    {
      field: 'prefixId',
      hide: true
    },
    {
      field: 'prefix',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.prefix'),
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: () => ({
        options:
          optionsData?.fuelCodePrefixes
            ?.filter((obj) => obj.prefix)
            .map((obj) => obj.prefix) || [],
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      }),
      suppressKeyboardEvent,
      minWidth: 135,
      valueGetter: (params) => {
        if (params.data?.fuelCodePrefix?.prefix) {
          return params.data.fuelCodePrefix.prefix
        } else if (params.data.prefixId) {
          const selectedOption = optionsData?.fuelCodePrefixes?.find(
            (obj) => obj.fuelCodePrefixId === params.data.prefixId
          )
          return selectedOption?.prefix || params.data.prefix
        }
        const selectedOption = optionsData?.fuelCodePrefixes?.find(
          (obj) => obj.prefix === params.data.prefix
        )
        if (selectedOption) {
          params.data.prefixId = selectedOption.fuelCodePrefixId
        }
        return params.data.prefix
      },
      valueSetter: (params) => {
        if (params.newValue !== params.oldValue) {
          const selectedPrefix = optionsData?.fuelCodePrefixes?.find(
            (obj) => obj.prefix === params.newValue
          )
          if (selectedPrefix) {
            params.data.prefixId = selectedPrefix.fuelCodePrefixId
            params.data.fuelCodePrefixId = selectedPrefix.fuelCodePrefixId
            params.data.fuelCodePrefix = selectedPrefix.fuelCodePrefix

            params.data.fuelSuffix = selectedPrefix.nextFuelCode
            params.data.prefix = selectedPrefix.prefix
            if (selectedPrefix.prefix === 'C-BCLCF') {
              params.data.fuelProductionFacilityCountry = 'Canada'
            }
          }
        }
        return true
      },
      cellRenderer: createCellRenderer('prefix', (params) => params.value)
    },
    {
      field: 'fuelSuffix',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.fuelSuffix'),
      cellDataType: 'text',
      cellRenderer: createCellRenderer('fuelSuffix'),
      cellEditor: AsyncSuggestionEditor,
      cellEditorParams: (params: ICellEditorParams) => ({
        queryKey: 'fuel-code-search',
        queryFn: async ({
          queryKey,
          client
        }: {
          queryKey: [string, string]
          client: AxiosInstance
        }) => {
          let path = apiRoutes.fuelCodeSearch
          path += `prefix=${encodeURIComponent(
            params.data.prefix || 'BCLCF'
          )}&distinctSearch=true&fuelCode=${encodeURIComponent(queryKey[1])}`
          const response = await client.get(path)
          return response.data?.fuelCodes || []
        },
        optionLabel: 'fuelCodes',
        title: 'fuelCode'
      }),
      suppressKeyboardEvent,
      valueGetter: (params) => {
        if (!params.data.fuelSuffix) {
          const prefix = params.data.prefix || 'BCLCF'
          return optionsData?.fuelCodePrefixes?.find(
            (obj) => obj.prefix === prefix
          )?.nextFuelCode
        }
        return params.data.fuelSuffix
      },
      minWidth: 120,
      tooltipValueGetter: () => 'select the next fuel code version'
    },
    {
      field: 'carbonIntensity',
      editable: canEdit && canEditCi,
      headerComponent: canEdit && canEditCi ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.carbonIntensity'),
      cellEditor: 'agNumberCellEditor',
      cellEditorParams: {
        precision: 2,
        showStepperButtons: false
      },
      type: 'leftAligned',
      minWidth: 275
    },
    {
      field: 'edrms',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.edrms'),
      cellEditor: 'agTextCellEditor',
      cellDataType: 'text',
      minWidth: 260
    },
    {
      field: 'company',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.company'),
      cellDataType: 'text',
      cellEditor: AsyncSuggestionEditor,
      cellEditorParams: (params: ICellEditorParams) => ({
        queryKey: 'company-name-search',
        queryFn: async ({
          queryKey,
          client
        }: {
          queryKey: [string, string]
          client: AxiosInstance
        }) => {
          let path = apiRoutes.fuelCodeSearch
          path += `company=${encodeURIComponent(queryKey[1])}`
          const response = await client.get(path)
          return response.data
        },
        title: 'company',
        api: params.api
      }),
      valueSetter: (params) => {
        params.data.company = params.newValue
        if (params.newValue === '') {
          params.data.contactName = ''
          params.data.contactEmail = ''
        }
        return true
      },
      suppressKeyboardEvent,
      minWidth: 300,
      cellRenderer: createCellRenderer('company')
    },
    {
      field: 'contactName',
      editable: canEdit,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.contactName'),
      cellEditor: AsyncSuggestionEditor,
      cellDataType: 'text',
      cellEditorParams: (params: ICellEditorParams) => ({
        queryKey: 'contact-name-search',
        queryFn: async ({
          queryKey,
          client
        }: {
          queryKey: [string, string]
          client: AxiosInstance
        }) => {
          let path = apiRoutes.fuelCodeSearch
          path += `company=${encodeURIComponent(
            params.data.company
          )}&contactName=${encodeURIComponent(queryKey[1])}`
          const response = await client.get(path)
          return response.data
        },
        title: 'contactName',
        enabled: params.data.company !== ''
      }),
      suppressKeyboardEvent,
      minWidth: 300,
      cellRenderer: createCellRenderer('contactName')
    },
    {
      field: 'contactEmail',
      editable: canEdit,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.contactEmail'),
      cellEditor: AsyncSuggestionEditor,
      cellDataType: 'text',
      cellEditorParams: (params: ICellEditorParams) => ({
        queryKey: 'contact-email-search',
        queryFn: async ({
          queryKey,
          client
        }: {
          queryKey: [string, string]
          client: AxiosInstance
        }) => {
          let path = apiRoutes.fuelCodeSearch
          path += `company=${encodeURIComponent(
            params.data.company
          )}&contactName=${encodeURIComponent(
            params.data.contactName
          )}&contactEmail=${encodeURIComponent(queryKey[1])}`
          const response = await client.get(path)
          return response.data
        },
        title: 'contactEmail',
        enabled: params.data.company !== '' && params.data.contactName !== ''
      }),
      suppressKeyboardEvent,
      minWidth: 320,
      cellRenderer: createCellRenderer('contactEmail')
    },
    {
      field: 'applicationDate',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.applicationDate'),
      maxWidth: 220,
      minWidth: 200,
      cellRenderer: createCellRenderer('applicationDate', (params) => (
        <BCTypography variant="body4">
          {params.value ? params.value : 'YYYY-MM-DD'}
        </BCTypography>
      )),
      suppressKeyboardEvent,
      cellEditor: DateEditor
    },
    {
      field: 'approvalDate',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.approvalDate'),
      maxWidth: 220,
      minWidth: 220,
      cellRenderer: createCellRenderer('approvalDate', (params) => (
        <BCTypography variant="body4">
          {params.value ? params.value : 'YYYY-MM-DD'}
        </BCTypography>
      )),

      suppressKeyboardEvent,
      cellEditor: DateEditor
    },
    {
      field: 'effectiveDate',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.effectiveDate'),
      maxWidth: 220,
      minWidth: 220,
      cellRenderer: createCellRenderer('effectiveDate', (params) => (
        <BCTypography variant="body4">
          {params.value ? params.value : 'YYYY-MM-DD'}
        </BCTypography>
      )),
      suppressKeyboardEvent,
      cellEditor: DateEditor
    },
    {
      field: 'expirationDate',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.expirationDate'),
      maxWidth: 220,
      minWidth: 220,
      cellRenderer: createCellRenderer('expirationDate', (params) => (
        <BCTypography variant="body4">
          {params.value ? params.value : 'YYYY-MM-DD'}
        </BCTypography>
      )),
      suppressKeyboardEvent,
      cellEditor: DateEditor
    },
    {
      field: 'fuelType',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.fuelType'),
      cellEditor: AutocompleteCellEditor,
      cellRenderer: createCellRenderer('fuelType'),
      valueGetter: (params) => {
        if (params.data?.fuelCodeType?.fuelType) {
          return params.data.fuelCodeType.fuelType
        } else if (params.data.fuelTypeId) {
          const selectedOption = optionsData?.fuelTypes?.find(
            (obj) => obj.fuelTypeId === params.data.fuelTypeId
          )
          return selectedOption?.fuelType || params.data.fuelType
        }
        const selectedOption = optionsData?.fuelTypes?.find(
          (obj) => obj.fuelType === params.data.fuelType
        )
        if (selectedOption) {
          params.data.fuelTypeId = selectedOption.fuelTypeId
        }
        return params.data.fuelType
      },
      valueSetter: (params) => {
        if (params.newValue) {
          const selectedFuelType = optionsData?.fuelTypes?.find(
            (obj) => obj.fuelType === params.newValue
          )
          params.data.fuelTypeId = selectedFuelType?.fuelTypeId
        }
        return params.data.fuelType
      },
      cellEditorParams: {
        options: optionsData?.fuelTypes
          .filter((fuel) => !fuel.fossilDerived)
          .map((obj) => obj.fuelType),
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      suppressKeyboardEvent,
      minWidth: 300
    },
    {
      field: 'feedstock',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.feedstock'),
      cellEditor: AutocompleteCellEditor,
      suppressKeyboardEvent,
      cellDataType: 'text',
      cellRenderer: createCellRenderer('feedstock'),
      cellEditorParams: {
        noLabel: true,
        options: fieldOptions.feedstock,
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: true,
        openOnFocus: true
      },
      minWidth: 300
    },
    {
      field: 'feedstockLocation',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.feedstockLocation'),
      cellEditor: AutocompleteCellEditor,
      suppressKeyboardEvent,
      cellDataType: 'text',
      cellRenderer: createCellRenderer('feedstockLocation'),
      cellEditorParams: {
        noLabel: true,
        options: fieldOptions.feedstockLocation,
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: true,
        openOnFocus: true
      },
      minWidth: 300
    },
    {
      field: 'feedstockMisc',
      editable: canEdit,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.misc'),
      cellEditor: AutocompleteCellEditor,
      suppressKeyboardEvent,
      cellDataType: 'text',
      cellRenderer: createCellRenderer('feedstockMisc'),
      cellEditorParams: {
        noLabel: true,
        options: fieldOptions.feedstockMisc,
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: true,
        openOnFocus: true
      },
      minWidth: 495
    },
    {
      field: 'coProcessed',
      editable: canEdit,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.coProcessed'),
      cellEditor: AutocompleteCellEditor,
      suppressKeyboardEvent,
      cellDataType: 'text',
      cellRenderer: createCellRenderer('coProcessed'),
      cellEditorParams: {
        noLabel: true,
        options: CO_PROCESSED_OPTIONS,
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      minWidth: 180
    },
    {
      field: 'fuelProductionFacilityCity',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t(
        'fuelCode:fuelCodeColLabels.fuelProductionFacilityCity'
      ),
      cellEditor: AsyncSuggestionEditor,
      suppressKeyboardEvent,
      cellDataType: 'text',
      cellRenderer: createCellRenderer('fuelProductionFacilityCity'),
      cellEditorParams: () => ({
        queryKey: 'fuel-production-city-search',
        queryFn: async ({
          queryKey,
          client
        }: {
          queryKey: [string, string]
          client: AxiosInstance
        }) => {
          let path = apiRoutes.fuelCodeSearch
          path += `fpCity=${encodeURIComponent(queryKey[1])}`
          const response = await client.get(path)
          return response.data
        },
        title: 'fuelProductionFacilityCity',
        enabled: true
      }),
      minWidth: 325,
      valueSetter: (params) => {
        if (!params.newValue || params.newValue === '') {
          params.data.fuelProductionFacilityCity = ''
          params.data.fuelProductionFacilityProvinceState = ''
          if (params.data.prefix !== 'C-BCLCF')
            params.data.fuelProductionFacilityCountry = ''
        }

        // Split the newValue by comma and trim spaces
        const [city = '', province = '', country = ''] = params.newValue
          .split(',')
          .map((val: string) => val.trim())
        params.data.fuelProductionFacilityCity = city
        params.data.fuelProductionFacilityProvinceState = province
        if (params.data.prefix !== 'C-BCLCF')
          params.data.fuelProductionFacilityCountry = country

        return true
      }
    },
    {
      field: 'fuelProductionFacilityProvinceState',
      editable: canEdit,
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t(
        'fuelCode:fuelCodeColLabels.fuelProductionFacilityProvinceState'
      ),
      cellEditor: AsyncSuggestionEditor,
      suppressKeyboardEvent,
      cellDataType: 'text',
      cellRenderer: createCellRenderer('fuelProductionFacilityProvinceState'),
      cellEditorParams: () => ({
        queryKey: 'fuel-production-province-search',
        queryFn: async ({
          queryKey,
          client
        }: {
          queryKey: [string, string]
          client: AxiosInstance
        }) => {
          let path = apiRoutes.fuelCodeSearch
          path += `fpProvince=${encodeURIComponent(queryKey[1])}`
          const response = await client.get(path)
          return response.data
        },
        title: 'fuelProductionFacilityProvinceState',
        enabled: true
      }),
      minWidth: 355,
      valueSetter: (params) => {
        if (!params.newValue || params.newValue === '') {
          params.data.fuelProductionFacilityProvinceState = ''
          if (params.data.prefix !== 'C-BCLCF')
            params.data.fuelProductionFacilityCountry = ''
        }
        const [province = '', country = ''] = params.newValue
          .split(',')
          .map((val: string) => val.trim())
        params.data.fuelProductionFacilityProvinceState = province
        if (params.data.prefix !== 'C-BCLCF')
          params.data.fuelProductionFacilityCountry = country

        return true
      }
    },
    {
      field: 'fuelProductionFacilityCountry',
      editable: (params) => canEdit && params.data.prefix !== 'C-BCLCF',
      tooltipValueGetter: (p) =>
        p.data.prefix === 'C-BCLCF'
          ? 'Cannot change country for C-BCLCF fuel codes'
          : '',
      headerComponent: canEdit ? RequiredHeader : undefined,
      headerName: i18n.t(
        'fuelCode:fuelCodeColLabels.fuelProductionFacilityCountry'
      ),
      cellEditor: AsyncSuggestionEditor,
      suppressKeyboardEvent,
      cellDataType: 'text',
      cellRenderer: createCellRenderer('fuelProductionFacilityCountry'),
      cellEditorParams: () => ({
        queryKey: 'fuel-production-country-search',
        queryFn: async ({
          queryKey,
          client
        }: {
          queryKey: [string, string]
          client: AxiosInstance
        }) => {
          let path = apiRoutes.fuelCodeSearch
          path += `fpCountry=${encodeURIComponent(queryKey[1])}`
          const response = await client.get(path)
          return response.data
        },
        title: 'fuelProductionFacilityCountry',
        enabled: true
      }),
      minWidth: 325,
      valueSetter: (params) => {
        const newCountry = params.newValue?.trim() || ''
        params.data.fuelProductionFacilityCountry = newCountry

        // Auto-change prefix logic: BCLCF <-> C-BCLCF based on country
        // PROXY prefix should NEVER be auto-changed
        const currentPrefix = params.data.prefix
        if (currentPrefix === 'PROXY' || currentPrefix === 'C-PROXY') {
          // PROXY prefixes are never auto-changed
          return true
        }

        const isCanada = newCountry.toLowerCase() === 'canada'

        if (isCanada && currentPrefix === 'BCLCF') {
          // Change BCLCF to C-BCLCF when country is Canada
          const cBclcfPrefix = optionsData?.fuelCodePrefixes?.find(
            (obj) => obj.prefix === 'C-BCLCF'
          )
          if (cBclcfPrefix) {
            params.data.prefixId = cBclcfPrefix.fuelCodePrefixId
            params.data.fuelCodePrefixId = cBclcfPrefix.fuelCodePrefixId
            params.data.prefix = 'C-BCLCF'
            params.data.fuelSuffix = cBclcfPrefix.nextFuelCode
          }
        } else if (!isCanada && currentPrefix === 'C-BCLCF') {
          // Change C-BCLCF back to BCLCF when country is not Canada
          const bclcfPrefix = optionsData?.fuelCodePrefixes?.find(
            (obj) => obj.prefix === 'BCLCF'
          )
          if (bclcfPrefix) {
            params.data.prefixId = bclcfPrefix.fuelCodePrefixId
            params.data.fuelCodePrefixId = bclcfPrefix.fuelCodePrefixId
            params.data.prefix = 'BCLCF'
            params.data.fuelSuffix = bclcfPrefix.nextFuelCode
          }
        }

        return true
      }
    },
    {
      field: 'facilityNameplateCapacity',
      editable: canEdit,
      headerName: i18n.t(
        'fuelCode:fuelCodeColLabels.facilityNameplateCapacity'
      ),
      valueFormatter: numberFormatter,
      cellEditor: NumberEditor,
      type: 'numericColumn',
      cellEditorParams: {
        precision: 0,
        min: 0,
        showStepperButtons: false
      },
      minWidth: 290
    },
    {
      field: 'facilityNameplateCapacityUnit',
      editable: canEdit,
      headerName: i18n.t(
        'fuelCode:fuelCodeColLabels.facilityNameplateCapacityUnit'
      ),
      cellEditor: AutocompleteCellEditor,
      cellRenderer: createCellRenderer('facilityNameplateCapacityUnit'),
      cellEditorParams: {
        options: optionsData?.facilityNameplateCapacityUnits || [],
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      suppressKeyboardEvent,
      minWidth: 300
    },
    {
      field: 'feedstockFuelTransportMode',
      editable: canEdit,
      headerName: i18n.t(
        'fuelCode:fuelCodeColLabels.feedstockFuelTransportMode'
      ),
      cellEditor: TransportModeDistanceCellEditor,
      cellEditorPopup: true,
      cellEditorPopupPosition: 'under',
      cellRenderer: createCellRenderer(
        'feedstockFuelTransportMode',
        renderTransportModeDistances
      ),
      cellRendererParams: {
        disableLink: true,
        marginTop: '0.7rem'
      },
      cellEditorParams: {
        options:
          optionsData?.transportModes?.map((obj) => obj.transportMode) || []
      },
      suppressKeyboardEvent,
      valueSetter: transportModeValueSetter,
      minWidth: 325
    },
    {
      field: 'finishedFuelTransportMode',
      editable: canEdit,
      headerName: i18n.t(
        'fuelCode:fuelCodeColLabels.finishedFuelTransportMode'
      ),
      cellEditor: TransportModeDistanceCellEditor,
      cellEditorPopup: true,
      cellEditorPopupPosition: 'under',
      cellRenderer: createCellRenderer('finishedFuelTransportMode', (params) =>
        renderTransportModeDistances(params)
      ),
      cellRendererParams: {
        disableLink: true,
        marginTop: '0.7rem'
      },
      cellEditorParams: {
        options:
          optionsData?.transportModes?.map((obj) => obj.transportMode) || []
      },
      suppressKeyboardEvent,
      valueSetter: transportModeValueSetter,
      minWidth: 325
    },
    {
      field: 'formerCompany',
      editable: canEdit,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.formerCompany'),
      cellEditor: AsyncSuggestionEditor,
      cellEditorParams: (params: ICellEditorParams) => ({
        queryKey: 'former-company-search',
        queryFn: async ({
          queryKey,
          client
        }: {
          queryKey: [string, string]
          client: AxiosInstance
        }) => {
          let path = apiRoutes.fuelCodeSearch
          path += `formerCompany=${encodeURIComponent(queryKey[1])}`
          const response = await client.get(path)
          return response.data
        },
        optionLabel: 'label',
        valueKey: 'value',
        groupBy: (option: string | { source?: string } | null | undefined) => {
          if (!option || typeof option === 'string') return ''
          return option.source === 'organization'
            ? 'Organizations'
            : 'Former companies'
        },
        title: 'formerCompany',
        api: params.api
      }),
      suppressKeyboardEvent,
      cellDataType: 'text',
      cellRenderer: createCellRenderer('formerCompany'),
      minWidth: 300
    },
    {
      field: 'notes',
      editable: canEdit,
      headerComponent: canEdit && isNotesRequired ? RequiredHeader : undefined,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.notes'),
      cellEditor: 'agTextCellEditor',
      cellDataType: 'text',
      cellRenderer: createCellRenderer('notes', (params) => {
        // Highlight notes field if it's required and empty
        const isEmpty = !params.value || params.value.trim() === ''
        const style = {
          color: isNotesRequired && isEmpty ? 'red' : 'inherit',
          fontStyle: isNotesRequired && isEmpty ? 'italic' : 'normal'
        }

        return (
          <div style={style}>
            {params.value ||
              (isNotesRequired && isEmpty ? 'Notes required' : '')}
          </div>
        )
      }),
      minWidth: 600
    },
    {
      field: 'additionalAttributeIds',
      editable: canEdit,
      headerName: i18n.t('fuelCode:fuelCodeColLabels.additionalAttributes'),
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: {
        options:
          optionsData?.additionalAttributes?.map(
            (attribute) => attribute.name
          ) || [],
        multiple: true,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      suppressKeyboardEvent,
      valueGetter: (params) => {
        const data = params.data as Record<string, unknown>
        let ids = (data?.additionalAttributeIds as number[] | undefined) || []
        if (!ids.length) {
          ids = (
            (data?.additionalAttributes as Array<Record<string, unknown>>) || []
          )
            .map((attribute) => Number(attribute.additionalAttributeId))
            .filter((id) => Number.isFinite(id))
        }
        return (optionsData?.additionalAttributes || [])
          .filter((attribute) =>
            (ids as number[]).includes(attribute.additionalAttributeId)
          )
          .map((attribute) => attribute.name)
      },
      valueSetter: (params) => {
        if (!params.data) return false
        const names = Array.isArray(params.newValue)
          ? params.newValue
          : typeof params.newValue === 'string'
            ? params.newValue
                .split(',')
                .map((value) => value.trim())
                .filter(Boolean)
            : []
        params.data.additionalAttributeIds = (
          optionsData?.additionalAttributes || []
        )
          .filter((attribute) => names.includes(attribute.name))
          .map((attribute) => attribute.additionalAttributeId)
        return true
      },
      cellRenderer: (params: ICellRendererParams) =>
        params.value?.length ? (
          <CommonArrayRenderer
            {...params}
            value={params.value as string[]}
            disableLink
          />
        ) : (
          <BCTypography variant="body4">Select</BCTypography>
        ),
      minWidth: 280
    }
  ]
}

export const defaultColDef = {
  editable: false,
  resizable: true,
  filter: false,
  floatingFilter: false,
  sortable: false,
  singleClickEdit: true,
  cellStyle: cellErrorStyle
}
