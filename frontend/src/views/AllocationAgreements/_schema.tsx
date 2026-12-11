import type {
  ICellEditorParams,
  ICellRendererParams,
  RowClassParams,
  ColDef
} from 'ag-grid-community'
import type { GridErrors, GridWarnings, OptionsData } from '@/types/schema'
import type { ApiServiceInstance } from '@/services/useApiService'
import { actions, validation } from '@/components/BCDataGrid/columns'
import { AsyncSuggestionEditor } from '@/components/BCDataGrid/components/Editors/AsyncSuggestionEditor'
import { AutocompleteCellEditor } from '@/components/BCDataGrid/components/Editors/AutocompleteCellEditor'
import { NumberEditor } from '@/components/BCDataGrid/components/Editors/NumberEditor'
import { RequiredHeader } from '@/components/BCDataGrid/components/Renderers/RequiredHeader'
import BCTypography from '@/components/BCTypography'
import { apiRoutes } from '@/constants/routes'
import { ACTION_STATUS_MAP } from '@/constants/schemaConstants'
import i18n from '@/i18n'
import colors from '@/themes/base/colors'
import { formatNumberWithCommas as valueFormatter } from '@/utils/formatters'
import {
  fuelTypeOtherConditionalStyle,
  isFuelTypeOther
} from '@/utils/fuelTypeOther'
import { SelectRenderer } from '@/utils/grid/cellRenderers'
import { changelogCellStyle } from '@/utils/grid/changelogCellStyle'
import {
  StandardCellStyle,
  StandardCellWarningAndErrors
} from '@/utils/grid/errorRenderers'
import { suppressKeyboardEvent } from '@/utils/grid/eventHandlers'
import { isQuarterEditable } from '@/utils/grid/cellEditables'

export const PROVISION_APPROVED_FUEL_CODE = 'Fuel code - section 19 (b) (i)'

export const allocationAgreementColDefs = (
  optionsData: OptionsData | undefined,
  orgName: string | undefined,
  errors: GridErrors,
  warnings: GridWarnings,
  isSupplemental: boolean,
  compliancePeriod: string | number,
  isEarlyIssuance: boolean = false
): ColDef[] => {
  const baseColumns: ColDef[] = [
    validation,
    actions((params: ICellRendererParams) => {
      return {
        enableDuplicate: false,
        enableDelete: !params.data.isNewSupplementalEntry,
        enableUndo: isSupplemental && params.data.isNewSupplementalEntry,
        enableStatus:
          isSupplemental &&
          params.data.isNewSupplementalEntry &&
          ACTION_STATUS_MAP[
            params.data.actionType as keyof typeof ACTION_STATUS_MAP
          ]
      }
    }),
    {
      field: 'id',
      cellEditor: 'agTextCellEditor',
      cellDataType: 'text',
      hide: true
    },
    {
      field: 'complianceReportId',
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.complianceReportId'
      ),
      cellEditor: 'agTextCellEditor',
      cellDataType: 'text',
      hide: true
    },
    {
      field: 'allocationAgreementId',
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.allocationAgreementId'
      ),
      cellEditor: 'agTextCellEditor',
      cellDataType: 'text',
      hide: true
    },
    {
      field: 'allocationTransactionType',
      headerComponent: RequiredHeader,
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.allocationTransactionType'
      ),
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: {
        options: ['Allocated from', 'Allocated to'],
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      cellRenderer: SelectRenderer,
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      suppressKeyboardEvent,
      minWidth: 175,
      editable: true,
      tooltipValueGetter: () =>
        'Select whether the fuel was purchased or sold under the allocation agreement'
    },
    {
      field: 'transactionPartner',
      headerComponent: RequiredHeader,
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.transactionPartner'
      ),
      cellDataType: 'object',
      cellEditor: AsyncSuggestionEditor,
      cellEditorParams: (params: ICellEditorParams) => ({
        queryKey: 'trading-partner-name-search',
        queryFn: async ({
          queryKey,
          client
        }: {
          queryKey: [string, string]
          client: import('axios').AxiosInstance
        }) => {
          let path = apiRoutes.organizationSearch
          path += 'org_name=' + queryKey[1]
          const response = await client.get(path)
          const filteredData = response.data.filter(
            (org: { name: string }) => org.name !== orgName
          )
          params.node.data.apiDataCache = filteredData
          return filteredData
        },
        title: 'transactionPartner',
        api: params.api,
        // The search endpoint rejects queries shorter than 3 characters
        minWords: 3
      }),
      cellRenderer: (params: ICellRendererParams) =>
        params.value ||
        (!params.value && (
          <BCTypography variant="body4">Enter or search a name</BCTypography>
        )),
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      suppressKeyboardEvent,
      minWidth: 310,
      editable: true,
      valueSetter: (params) => {
        const { newValue: selectedName, data } = params

        if (typeof selectedName === 'object') {
          // Only update related fields if a match is found in the API data
          data.transactionPartner = selectedName.name
          data.postalAddress = selectedName.address || data.postalAddress
          data.transactionPartnerEmail =
            selectedName.email || data.transactionPartnerEmail
          data.transactionPartnerPhone =
            selectedName.phone || data.transactionPartnerPhone
        } else {
          // If no match, only update the transactionPartner field, leave others unchanged
          data.transactionPartner = selectedName
        }

        return true
      },
      tooltipValueGetter: () =>
        'Enter or select the legal name of the trading partner'
    },
    {
      field: 'postalAddress',
      headerComponent: RequiredHeader,
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.postalAddress'
      ),
      cellEditor: 'agTextCellEditor',
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      editable: true,
      minWidth: 350
    },
    {
      field: 'transactionPartnerEmail',
      headerComponent: RequiredHeader,
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.transactionPartnerEmail'
      ),
      cellEditor: 'agTextCellEditor',
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      editable: true,
      minWidth: 200
    },
    {
      field: 'transactionPartnerPhone',
      headerComponent: RequiredHeader,
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.transactionPartnerPhone'
      ),
      cellEditor: 'agTextCellEditor',
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      editable: true,
      minWidth: 200
    },
    {
      field: 'fuelType',
      headerComponent: RequiredHeader,
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelType'
      ),
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: {
        options: optionsData?.fuelTypes?.map((obj) => obj.fuelType).sort(),
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      },
      cellRenderer: SelectRenderer,
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      suppressKeyboardEvent,
      minWidth: 200,
      editable: true,
      valueGetter: (params) => params.data.fuelType,
      valueSetter: (params) => {
        if (params.newValue) {
          const fuelType = optionsData?.fuelTypes?.find(
            (obj) => obj.fuelType === params.newValue
          )
          params.data.fuelType = params.newValue
          params.data.fuelTypeId = fuelType?.fuelTypeId
          params.data.fuelTypeOther = undefined
          params.data.fuelCategory =
            fuelType!.fuelCategories?.[0]?.category ?? null
          params.data.units = fuelType?.unit
          params.data.unrecognized = fuelType?.unrecognized
          params.data.provisionOfTheAct = null
          params.data.fuelCode = undefined
        }
        return true
      },
      tooltipValueGetter: () => 'Select the fuel type from the list'
    },
    {
      field: 'fuelTypeOther',
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelTypeOther'
      ),
      cellEditor: AsyncSuggestionEditor,
      cellEditorParams: (params: ICellEditorParams) => ({
        queryKey: 'fuel-type-others',
        queryFn: async ({ client }: { client: ApiServiceInstance }) => {
          const path = apiRoutes.getFuelTypeOthers

          const response = await client.get(path)

          params.node.data.apiDataCache = response.data
          return response.data
        },
        title: 'transactionPartner',
        api: params.api,
        minWords: 1
      }),
      cellStyle: (params) =>
        StandardCellStyle(
          params,
          errors,
          warnings,
          fuelTypeOtherConditionalStyle
        ),
      valueSetter: (params) => {
        const { newValue: selectedFuelTypeOther, data } = params
        data.fuelTypeOther = selectedFuelTypeOther
        return true
      },
      editable: (params) => isFuelTypeOther(params),
      minWidth: 250
    },
    {
      field: 'fuelCategory',
      headerComponent: RequiredHeader,
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelCategory'
      ),
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: (params: ICellEditorParams) => ({
        options:
          optionsData?.fuelTypes
            ?.find((obj) => params.data.fuelType === obj.fuelType)
            ?.fuelCategories.map((item) => item.fuelCategory)
            .sort() || [],
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      }),
      suppressKeyboardEvent,
      cellRenderer: SelectRenderer,
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      minWidth: 150,
      valueSetter: (params) => {
        if (params.newValue) {
          params.data.fuelCategory = params.newValue
          params.data.fuelCategoryId = optionsData?.fuelTypes
            ?.find((obj) => params.data.fuelType === obj.fuelType)
            ?.fuelCategories?.find(
              (obj) => params.newValue === obj.fuelCategory
            )?.fuelCategoryId
          params.data.provisionOfTheAct = null
          params.data.provisionOfTheActId = null
        }
        return true
      },
      valueGetter: (params) => params.data.fuelCategory,
      editable: (params) =>
        (optionsData?.fuelTypes?.find(
          (obj) => params.data.fuelType === obj.fuelType
        )?.fuelCategories.length as number) > 1 && params.data.fuelType != null
    },
    {
      field: 'provisionOfTheAct',
      headerComponent: RequiredHeader,
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.provisionOfTheAct'
      ),
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: (params: ICellEditorParams) => ({
        options: optionsData?.fuelTypes
          ?.find((obj) => params.data.fuelType === obj.fuelType)
          ?.provisions.map((item) => item.name)
          .sort(),
        multiple: false,
        disableCloseOnSelect: false,
        freeSolo: false,
        openOnFocus: true
      }),
      cellRenderer: SelectRenderer,
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      suppressKeyboardEvent,
      minWidth: 300,
      valueGetter: (params) =>
        params.data.provisionOfTheAct?.name || params.data.provisionOfTheAct,
      valueSetter: (params) => {
        if (params.newValue) {
          params.data.provisionOfTheAct = params.newValue
          params.data.provisionOfTheActId = optionsData?.fuelTypes
            ?.find((obj) => params.data.fuelType === obj.fuelType)
            ?.provisions.find(
              (item) => item.name === params.newValue
            )?.provisionOfTheActId
          params.data.fuelCode = null
          params.data.fuelCodeId = null
        }
        return true
      },
      editable: true,
      tooltipValueGetter: () =>
        'Select the method for determining carbon intensity'
    },
    {
      field: 'fuelCode',
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelCode'
      ),
      cellEditor: AutocompleteCellEditor,
      cellEditorParams: (params: ICellEditorParams) => {
        const fuelTypes = optionsData?.fuelTypes?.find(
          (obj) => params.data.fuelType === obj.fuelType
        )
        return {
          options:
            fuelTypes?.fuelCodes?.map(
              (item) => item.fuelCode || item.fuel_code
            ) || [],
          multiple: false,
          disableCloseOnSelect: false,
          freeSolo: false,
          openOnFocus: true
        }
      },
      cellRenderer: SelectRenderer,
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      suppressKeyboardEvent,
      minWidth: 175,
      editable: (params) =>
        params.data.provisionOfTheAct === PROVISION_APPROVED_FUEL_CODE &&
        (optionsData?.fuelTypes?.find(
          (obj) => params.data.fuelType === obj.fuelType
        )?.fuelCodes?.length ?? 0) > 0,
      valueGetter: (params) => {
        const fuelTypeObj = optionsData?.fuelTypes?.find(
          (obj) => params.data.fuelType === obj.fuelType
        )
        if (!fuelTypeObj) {
          return params.data.fuelCode
        }

        const isFuelCodeScenario =
          params.data.provisionOfTheAct === PROVISION_APPROVED_FUEL_CODE
        const fuelCodes =
          fuelTypeObj.fuelCodes?.map(
            (item) => item.fuelCode || item.fuel_code
          ) || []

        if (isFuelCodeScenario && !params.data.fuelCode) {
          // Auto-populate if only one fuel code is available
          if (fuelCodes.length === 1) {
            const singleFuelCode = fuelTypeObj.fuelCodes[0]
            params.data.fuelCode =
              singleFuelCode.fuelCode || singleFuelCode.fuel_code
            params.data.fuelCodeId =
              singleFuelCode.fuelCodeId || singleFuelCode.fuel_code_id
          }
        }

        return params.data.fuelCode
      },
      valueSetter: (params) => {
        if (params.newValue) {
          // Extract the original fuel code from the formatted display value
          const originalFuelCode = params.newValue
          params.data.fuelCode = originalFuelCode

          const fuelType = optionsData?.fuelTypes?.find(
            (obj) => params.data.fuelType === obj.fuelType
          )
          if (params.data.provisionOfTheAct === PROVISION_APPROVED_FUEL_CODE) {
            const matchingFuelCode = fuelType?.fuelCodes?.find(
              (fuelCode) =>
                originalFuelCode === (fuelCode.fuelCode || fuelCode.fuel_code)
            )
            if (matchingFuelCode) {
              params.data.fuelCodeId =
                matchingFuelCode.fuelCodeId || matchingFuelCode.fuel_code_id
            }
          }
        } else {
          // If user clears the value
          params.data.fuelCode = undefined
          params.data.fuelCodeId = undefined
        }
        return true
      },
      tooltipValueGetter: () => 'Select the approved fuel code'
    },
    {
      field: 'ciOfFuel',
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.ciOfFuel'
      ),
      valueFormatter: (params) => {
        return params.value != null ? parseFloat(params.value).toFixed(2) : ''
      },
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      editable: false,
      minWidth: 100
    },
    {
      field: 'quantity',
      headerComponent: RequiredHeader,
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.quantity'
      ),
      valueFormatter: (params) =>
        valueFormatter({ value: params.value }) as string,
      cellEditor: NumberEditor,
      cellEditorParams: {
        precision: 0,
        min: 0,
        showStepperButtons: false
      },
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      minWidth: 100,
      editable: true
    },
    {
      field: 'units',
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.units'
      ),
      cellStyle: (params) =>
        StandardCellWarningAndErrors(params, errors, warnings),
      editable: false,
      minWidth: 200
    }
  ]

  // Swap in Quarterly Columns if it's an early issuance report
  if (isEarlyIssuance) {
    return baseColumns.flatMap<ColDef>((item): ColDef[] => {
      if (item.field === 'quantity') {
        return [
          {
            field: 'q1Quantity',
            headerComponent: RequiredHeader,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q1Quantity'
            ),
            valueFormatter: (params) =>
              valueFormatter({ value: params.value }) as string,
            cellEditor: NumberEditor,
            cellEditorParams: {
              precision: 0,
              min: 0,
              showStepperButtons: false
            },
            cellStyle: (params) =>
              StandardCellWarningAndErrors(params, errors, warnings),
            minWidth: 175,
            editable: () => {
              return isQuarterEditable(1, compliancePeriod)
            }
          },
          {
            field: 'q2Quantity',
            headerComponent: RequiredHeader,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q2Quantity'
            ),
            valueFormatter: (params) =>
              valueFormatter({ value: params.value }) as string,
            cellEditor: NumberEditor,
            cellEditorParams: {
              precision: 0,
              min: 0,
              showStepperButtons: false
            },
            cellStyle: (params) =>
              StandardCellWarningAndErrors(params, errors, warnings),
            minWidth: 175,
            editable: () => {
              return isQuarterEditable(2, compliancePeriod)
            }
          },
          {
            field: 'q3Quantity',
            headerComponent: RequiredHeader,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q3Quantity'
            ),
            valueFormatter: (params) =>
              valueFormatter({ value: params.value }) as string,
            cellEditor: NumberEditor,
            cellEditorParams: {
              precision: 0,
              min: 0,
              showStepperButtons: false
            },
            cellStyle: (params) =>
              StandardCellWarningAndErrors(params, errors, warnings),
            minWidth: 175,
            editable: () => {
              return isQuarterEditable(3, compliancePeriod)
            }
          },
          {
            field: 'q4Quantity',
            headerComponent: RequiredHeader,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q4Quantity'
            ),
            valueFormatter: (params) =>
              valueFormatter({ value: params.value }) as string,
            cellEditor: NumberEditor,
            cellEditorParams: {
              precision: 0,
              min: 0,
              showStepperButtons: false
            },
            cellStyle: (params) =>
              StandardCellWarningAndErrors(params, errors, warnings),
            minWidth: 175,
            editable: () => {
              return isQuarterEditable(4, compliancePeriod)
            }
          },
          {
            field: 'totalQuantity',
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.totalQuantity'
            ),
            valueFormatter: (params) =>
              valueFormatter({ value: params.value }) as string,
            cellStyle: (params) =>
              StandardCellWarningAndErrors(params, errors, warnings),
            minWidth: 175,
            valueGetter: (params) => {
              const data = params.data
              return (
                (data.q1Quantity || 0) +
                (data.q2Quantity || 0) +
                (data.q3Quantity || 0) +
                (data.q4Quantity || 0)
              )
            },
            editable: false
          }
        ]
      }

      return [item]
    })
  }

  return baseColumns
}

export const allocationAgreementSummaryColDef = (
  isEarlyIssuance: boolean
): ColDef[] => {
  const baseColumns: ColDef[] = [
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.allocationTransactionType'
      ),
      minWidth: 160,
      field: 'allocationTransactionType'
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.transactionPartner'
      ),
      minWidth: 320,
      field: 'transactionPartner'
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.postalAddress'
      ),
      minWidth: 400,
      field: 'postalAddress'
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.transactionPartnerEmail'
      ),
      minWidth: 200,
      field: 'transactionPartnerEmail'
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.transactionPartnerPhone'
      ),
      minWidth: 150,
      field: 'transactionPartnerPhone'
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelType'
      ),
      minWidth: 200,
      field: 'fuelType'
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelCategory'
      ),
      minWidth: 150,
      field: 'fuelCategory'
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.provisionOfTheAct'
      ),
      minWidth: 370,
      field: 'provisionOfTheAct',
      valueGetter: (params) =>
        params.data.provisionOfTheAct?.name || params.data.provisionOfTheAct
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelCode'
      ),
      minWidth: 175,
      field: 'fuelCode'
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.ciOfFuel'
      ),
      minWidth: 90,
      field: 'ciOfFuel'
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.quantity'
      ),
      minWidth: 185,
      field: 'quantity',
      valueFormatter: valueFormatter as ColDef['valueFormatter']
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.units'
      ),
      minWidth: 200,
      field: 'units'
    }
  ]

  if (isEarlyIssuance) {
    return baseColumns.flatMap<ColDef>((item): ColDef[] => {
      if (item.field === 'quantity') {
        return [
          {
            field: 'q1Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q1Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter']
          },
          {
            field: 'q2Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q2Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter']
          },
          {
            field: 'q3Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q3Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter']
          },
          {
            field: 'q4Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q4Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter']
          },
          {
            field: 'totalQuantity',
            minWidth: 160,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.totalQuantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter'],
            valueGetter: (params) => {
              const data = params.data
              return (
                (data.q1Quantity || 0) +
                (data.q2Quantity || 0) +
                (data.q3Quantity || 0) +
                (data.q4Quantity || 0)
              )
            }
          }
        ]
      }

      return [item]
    })
  }

  return baseColumns
}

export const defaultColDef = {
  editable: true,
  resizable: true,
  filter: false,
  floatingFilter: false,
  sortable: false,
  singleClickEdit: true,
  flex: 1
}

export const changelogCommonColDefs = (
  highlight: boolean = true,
  isEarlyIssuance: boolean = false
): ColDef[] => {
  const baseColumns: ColDef[] = [
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.allocationTransactionType'
      ),
      field: 'allocationTransactionType.type',
      minWidth: 160,
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(
            params,
            'allocationTransactionType'
          )) as unknown as ReturnType<typeof changelogCellStyle>
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.transactionPartner'
      ),
      minWidth: 320,
      field: 'transactionPartner',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(
            params,
            'transactionPartner'
          )) as unknown as ReturnType<typeof changelogCellStyle>
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.postalAddress'
      ),
      minWidth: 400,
      field: 'postalAddress',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(params, 'postalAddress')) as unknown as ReturnType<
          typeof changelogCellStyle
        >
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.transactionPartnerEmail'
      ),
      minWidth: 200,
      field: 'transactionPartnerEmail',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(
            params,
            'transactionPartnerEmail'
          )) as unknown as ReturnType<typeof changelogCellStyle>
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.transactionPartnerPhone'
      ),
      minWidth: 150,
      field: 'transactionPartnerPhone',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(
            params,
            'transactionPartnerPhone'
          )) as unknown as ReturnType<typeof changelogCellStyle>
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelType'
      ),
      minWidth: 200,
      field: 'fuelType.fuelType',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(params, 'fuelType')) as unknown as ReturnType<
          typeof changelogCellStyle
        >
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelTypeOther'
      ),
      minWidth: 250,
      field: 'fuelTypeOther',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(params, 'fuelTypeOther')) as unknown as ReturnType<
          typeof changelogCellStyle
        >
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelCategory'
      ),
      minWidth: 150,
      field: 'fuelCategory.category',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(params, 'fuelCategory')) as unknown as ReturnType<
          typeof changelogCellStyle
        >
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.provisionOfTheAct'
      ),
      minWidth: 370,
      field: 'provisionOfTheAct.name',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(
            params,
            'provisionOfTheAct'
          )) as unknown as ReturnType<typeof changelogCellStyle>
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.fuelCode'
      ),
      minWidth: 175,
      field: 'fuelCode.fuelCode',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(params, 'fuelCode')) as unknown as ReturnType<
          typeof changelogCellStyle
        >
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.ciOfFuel'
      ),
      minWidth: 90,
      field: 'ciOfFuel',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(params, 'ciOfFuel')) as unknown as ReturnType<
          typeof changelogCellStyle
        >
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.quantity'
      ),
      minWidth: 185,
      field: 'quantity',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(params, 'quantity')) as unknown as ReturnType<
          typeof changelogCellStyle
        >
    },
    {
      headerName: i18n.t(
        'allocationAgreement:allocationAgreementColLabels.units'
      ),
      minWidth: 200,
      field: 'units',
      cellStyle: (params) =>
        (highlight &&
          changelogCellStyle(params, 'units')) as unknown as ReturnType<
          typeof changelogCellStyle
        >
    }
  ]
  if (isEarlyIssuance) {
    return baseColumns.flatMap<ColDef>((item): ColDef[] => {
      if (item.field === 'quantity') {
        return [
          {
            field: 'q1Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q1Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter'],
            cellStyle: (params) =>
              (highlight &&
                changelogCellStyle(
                  params,
                  'q1Quantity'
                )) as unknown as ReturnType<typeof changelogCellStyle>
          },
          {
            field: 'q2Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q2Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter'],
            cellStyle: (params) =>
              (highlight &&
                changelogCellStyle(
                  params,
                  'q2Quantity'
                )) as unknown as ReturnType<typeof changelogCellStyle>
          },
          {
            field: 'q3Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q3Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter'],
            cellStyle: (params) =>
              (highlight &&
                changelogCellStyle(
                  params,
                  'q3Quantity'
                )) as unknown as ReturnType<typeof changelogCellStyle>
          },
          {
            field: 'q4Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q4Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter'],
            cellStyle: (params) =>
              (highlight &&
                changelogCellStyle(
                  params,
                  'q4Quantity'
                )) as unknown as ReturnType<typeof changelogCellStyle>
          },
          {
            field: 'totalQuantity',
            minWidth: 160,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.totalQuantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter'],
            cellStyle: (params) =>
              (highlight &&
                changelogCellStyle(
                  params,
                  'totalQuantity'
                )) as unknown as ReturnType<typeof changelogCellStyle>,
            valueGetter: (params) => {
              const data = params.data
              return (
                (data.q1Quantity || 0) +
                (data.q2Quantity || 0) +
                (data.q3Quantity || 0) +
                (data.q4Quantity || 0)
              )
            }
          }
        ]
      }
      return [item]
    })
  }
  return baseColumns
}

export const changelogColDefs = (
  highlight: boolean = true,
  isEarlyIssuance: boolean = false
): ColDef[] => {
  const baseColumns: ColDef[] = [
    {
      field: 'groupUuid',
      hide: true,
      sort: 'desc',
      sortIndex: 3
    },
    { field: 'createDate', hide: true, sort: 'asc', sortIndex: 1 },
    { field: 'version', hide: true, sort: 'desc', sortIndex: 2 },
    {
      field: 'actionType',
      minWidth: 140,
      valueGetter: (params) => {
        if (params.data.actionType === 'UPDATE') {
          if (params.data.updated) {
            return 'Edited old'
          } else {
            return 'Edited new'
          }
        }
        if (params.data.actionType === 'DELETE') {
          return 'Deleted'
        }
        if (params.data.actionType === 'CREATE') {
          return 'Added'
        }
      },
      cellStyle: (params) => {
        if (highlight && params.data.actionType === 'UPDATE') {
          return { backgroundColor: colors.alerts.warning.background }
        }
      }
    },
    ...changelogCommonColDefs(highlight)
  ]
  if (isEarlyIssuance) {
    return baseColumns.flatMap<ColDef>((item): ColDef[] => {
      if (item.field === 'quantity') {
        return [
          {
            field: 'q1Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q1Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter']
          },
          {
            field: 'q2Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q2Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter']
          },
          {
            field: 'q3Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q3Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter']
          },
          {
            field: 'q4Quantity',
            minWidth: 150,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.q4Quantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter']
          },
          {
            field: 'totalQuantity',
            minWidth: 160,
            headerName: i18n.t(
              'allocationAgreement:allocationAgreementColLabels.totalQuantity'
            ),
            valueFormatter: valueFormatter as ColDef['valueFormatter'],
            valueGetter: (params) => {
              const data = params.data
              return (
                (data.q1Quantity || 0) +
                (data.q2Quantity || 0) +
                (data.q3Quantity || 0) +
                (data.q4Quantity || 0)
              )
            }
          }
        ]
      }
      return [item]
    })
  }
  return baseColumns
}

export const changelogDefaultColDefs = {
  floatingFilter: false,
  filter: false
}

export const changelogCommonGridOptions = {
  overlayNoRowsTemplate: i18n.t(
    'allocationAgreement:noAllocationAgreementsFound'
  ),
  autoSizeStrategy: {
    type: 'fitCellContents',
    defaultMinWidth: 50,
    defaultMaxWidth: 600
  },
  enableCellTextSelection: true,
  ensureDomOrder: true
}

export const changelogGridOptions = {
  ...changelogCommonGridOptions,
  getRowStyle: (params: RowClassParams) => {
    if (params.data.actionType === 'DELETE') {
      return {
        backgroundColor: colors.alerts.error.background
      }
    }
    if (params.data.actionType === 'CREATE') {
      return {
        backgroundColor: colors.alerts.success.background
      }
    }
  }
}

export const allocAgrmtSummaryColDefs = (
  t: (key: string) => string
): ColDef[] => [
  {
    headerName: t(
      'allocationAgreement:allocationAgreementColLabels.allocationTransactionType'
    ),
    field: 'allocationTransactionType'
  },
  {
    headerName: t(
      'allocationAgreement:allocationAgreementColLabels.transactionPartner'
    ),
    field: 'transactionPartner'
  },
  {
    headerName: t(
      'allocationAgreement:allocationAgreementColLabels.postalAddress'
    ),
    field: 'postalAddress'
  },
  {
    headerName: t(
      'allocationAgreement:allocationAgreementColLabels.transactionPartnerEmail'
    ),
    field: 'transactionPartnerEmail'
  },
  {
    headerName: t(
      'allocationAgreement:allocationAgreementColLabels.transactionPartnerPhone'
    ),
    field: 'transactionPartnerPhone'
  },
  {
    headerName: t('allocationAgreement:allocationAgreementColLabels.fuelType'),
    field: 'fuelType'
  },
  {
    headerName: t(
      'allocationAgreement:allocationAgreementColLabels.fuelCategory'
    ),
    field: 'fuelCategory'
  },
  {
    headerName: t(
      'allocationAgreement:allocationAgreementColLabels.carbonIntensity'
    ),
    field: 'provisionOfTheAct',
    valueGetter: (params) =>
      params.data?.provisionOfTheAct?.name || params.data?.provisionOfTheAct
  },
  {
    headerName: t('allocationAgreement:allocationAgreementColLabels.fuelCode'),
    field: 'fuelCode'
  },
  {
    headerName: t('allocationAgreement:allocationAgreementColLabels.ciOfFuel'),
    field: 'ciOfFuel'
  },
  {
    headerName: t('allocationAgreement:allocationAgreementColLabels.quantity'),
    field: 'quantity',
    valueFormatter: valueFormatter as ColDef['valueFormatter']
  },
  {
    headerName: t('allocationAgreement:allocationAgreementColLabels.units'),
    field: 'units',
    minWidth: 200
  }
]
