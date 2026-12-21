import { describe, it, expect, vi, beforeEach } from 'vite-plus/test'
import type { ColDef } from 'ag-grid-community'
import type { OptionsData } from '@/types/schema'
import {
  fuelCodeColDefs,
  normalizeTransportModeDistances,
  normalizeTransportModeDistancesForSave
} from '../_schema'
import { getAdditionalAttributeIds } from '../additionalAttributes'

type FuelCodeTestRow = Record<string, unknown> & {
  prefix?: string
  prefixId?: number
  fuelCodePrefixId?: number
  fuelSuffix?: string
  fuelProductionFacilityCountry?: string
  fuelTypeId?: number
  fuelType?: string
  coProcessed?: string
}

type FuelCodeTestColumn = Omit<
  ColDef<FuelCodeTestRow>,
  | 'cellEditorParams'
  | 'valueGetter'
  | 'valueSetter'
  | 'editable'
  | 'tooltipValueGetter'
> & {
  cellEditorParams?:
    | Record<string, unknown>
    | ((params: { api: unknown }) => Record<string, unknown>)
  valueGetter?: (params: { data?: FuelCodeTestRow }) => unknown
  valueSetter?: (params: {
    newValue?: string | null
    oldValue?: string
    data: FuelCodeTestRow
  }) => boolean
  editable?: (params: { data?: FuelCodeTestRow }) => boolean
  tooltipValueGetter?: (params: { data?: FuelCodeTestRow }) => string
}

type FuelCodeTestSetterParams = {
  newValue?: string | null
  oldValue?: string
  data: FuelCodeTestRow
}

const getColumn = (
  columns: FuelCodeTestColumn[],
  field: string
): FuelCodeTestColumn => {
  const column = columns.find((item) => item.field === field)
  if (!column) throw new Error(`Expected column "${field}" to exist`)
  return column
}

const getEditorParams = (
  column: FuelCodeTestColumn,
  params: { api: unknown }
): Record<string, unknown> => {
  const editorParams = column.cellEditorParams
  return typeof editorParams === 'function'
    ? editorParams(params)
    : (editorParams ?? {})
}

// Mock dependencies
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

vi.mock('@/i18n', () => ({
  default: { t: (key: string) => key }
}))

vi.mock('@/constants/routes', () => ({
  apiRoutes: { fuelCodeSearch: '/api/fuel-codes/search?' }
}))

vi.mock(
  '@/components/BCDataGrid/components/Editors/AsyncSuggestionEditor',
  () => ({
    AsyncSuggestionEditor: () => null
  })
)

vi.mock(
  '@/components/BCDataGrid/components/Editors/AutocompleteCellEditor',
  () => ({
    AutocompleteCellEditor: () => null
  })
)

vi.mock('@/components/BCDataGrid/components/Editors/DateEditor', () => ({
  DateEditor: () => null
}))

vi.mock('@/components/BCDataGrid/components/Editors/NumberEditor', () => ({
  NumberEditor: () => null
}))

vi.mock('@/components/BCDataGrid/components/Renderers/RequiredHeader', () => ({
  RequiredHeader: () => null
}))

vi.mock(
  '@/components/BCDataGrid/components/Editors/TransportModeDistanceCellEditor',
  () => ({
    TransportModeDistanceCellEditor: () => null
  })
)

vi.mock('@/utils/grid/eventHandlers', () => ({
  suppressKeyboardEvent: vi.fn()
}))

vi.mock('@/utils/grid/cellRenderers', () => ({
  CommonArrayRenderer: () => null
}))

vi.mock('@/components/BCTypography', () => ({
  default: ({ children }: { children: unknown }) => children
}))

vi.mock('@/components/BCDataGrid/columns', () => ({
  actions: () => ({}),
  validation: {}
}))

vi.mock('@/utils/formatters', () => ({
  numberFormatter: (params: { value: unknown }) => params.value
}))

describe('fuelCodeColDefs', () => {
  const mockOptionsData: OptionsData = {
    fuelCodePrefixes: [
      { fuelCodePrefixId: 1, prefix: 'BCLCF', nextFuelCode: '100.0' },
      { fuelCodePrefixId: 2, prefix: 'PROXY', nextFuelCode: '200.0' },
      { fuelCodePrefixId: 3, prefix: 'C-BCLCF', nextFuelCode: '300.0' },
      { fuelCodePrefixId: 4, prefix: 'C-PROXY', nextFuelCode: '400.0' }
    ],
    fuelTypes: [
      {
        fuelTypeId: 1,
        fuelType: 'Diesel',
        unit: 'L',
        defaultCarbonIntensity: 0,
        fuelCategories: [],
        fuelCodes: [],
        provisions: [],
        eerRatios: []
      }
    ],
    transportModes: [{ transportMode: 'Truck' }],
    additionalAttributes: [
      {
        additionalAttributeId: 1,
        key: 'carbon_capture_and_storage',
        name: 'Carbon Capture and Storage (CCS)'
      },
      {
        additionalAttributeId: 2,
        key: 'enhanced_oil_recovery',
        name: 'Enhanced Oil Recovery (EOR)'
      }
    ],
    fieldOptions: {
      feedstock: ['Corn', 'Soy'],
      feedstockLocation: ['BC', 'AB'],
      feedstockMisc: ['Misc1'],
      formerCompany: ['Old Company']
    },
    facilityNameplateCapacityUnits: ['L/year', 'kg/year']
  }

  let columnDefs: FuelCodeTestColumn[]

  beforeEach(() => {
    columnDefs = fuelCodeColDefs(
      mockOptionsData,
      {},
      true,
      true,
      false,
      true
    ) as FuelCodeTestColumn[]
  })

  it('adds the rightmost Additional attributes multi-select column', () => {
    const column = columnDefs[columnDefs.length - 1]
    expect(column.field).toBe('additionalAttributeIds')
    expect(column.headerName).toBe(
      'fuelCode:fuelCodeColLabels.additionalAttributes'
    )
    expect((column.cellEditorParams as { multiple?: boolean }).multiple).toBe(
      true
    )
  })

  describe('additionalAttributeIds field', () => {
    const savedAttributes = [
      { additionalAttributeId: 1, name: 'Carbon Capture and Storage (CCS)' },
      { additionalAttributeId: 2, name: 'Enhanced Oil Recovery (EOR)' }
    ]

    it('shows the saved attributes of a row loaded from the API', () => {
      const column = getColumn(columnDefs, 'additionalAttributeIds')
      expect(
        column.valueGetter?.({
          data: { additionalAttributes: savedAttributes }
        })
      ).toEqual([
        'Carbon Capture and Storage (CCS)',
        'Enhanced Oil Recovery (EOR)'
      ])
    })

    it('keeps a cleared selection cleared instead of restoring saved values', () => {
      const column = getColumn(columnDefs, 'additionalAttributeIds')
      const data: FuelCodeTestRow = { additionalAttributes: savedAttributes }

      expect(column.valueSetter?.({ newValue: null, data })).toBe(true)
      expect(data.additionalAttributeIds).toEqual([])
      expect(column.valueGetter?.({ data })).toEqual([])
    })
  })

  it('should handle option data that has not loaded yet', () => {
    expect(() =>
      fuelCodeColDefs(undefined, {}, false, true, false, true)
    ).not.toThrow()

    const loadingColumnDefs = fuelCodeColDefs(
      undefined,
      {},
      false,
      true,
      false,
      true
    ) as FuelCodeTestColumn[]

    expect(
      getEditorParams(getColumn(loadingColumnDefs, 'feedstock'), { api: {} })
        .options
    ).toEqual([])
    const formerCompanyCol = getColumn(loadingColumnDefs, 'formerCompany')
    expect(getEditorParams(formerCompanyCol, { api: {} }).queryKey).toBe(
      'former-company-search'
    )
    expect(getEditorParams(formerCompanyCol, { api: {} }).optionLabel).toBe(
      'label'
    )
    expect(getEditorParams(formerCompanyCol, { api: {} }).valueKey).toBe(
      'value'
    )
    expect(
      (
        getEditorParams(formerCompanyCol, { api: {} }).groupBy as (value: {
          source: string
        }) => string
      )({
        source: 'organization'
      })
    ).toBe('Organizations')
    expect(
      getColumn(loadingColumnDefs, 'prefix').valueGetter?.({
        data: { prefixId: 1, prefix: 'BCLCF' }
      })
    ).toBe('BCLCF')
    expect(
      getColumn(loadingColumnDefs, 'fuelType').valueGetter?.({
        data: { fuelTypeId: 1, fuelType: 'Diesel' }
      })
    ).toBe('Diesel')
  })

  describe('fuelProductionFacilityCountry field', () => {
    let countryColumn: FuelCodeTestColumn

    beforeEach(() => {
      countryColumn = getColumn(columnDefs, 'fuelProductionFacilityCountry')
    })

    it('should have a valueSetter defined', () => {
      expect(countryColumn).toBeDefined()
      expect(countryColumn.valueSetter).toBeDefined()
      expect(typeof countryColumn.valueSetter).toBe('function')
    })

    describe('valueSetter - BCLCF prefix behavior', () => {
      it('should change BCLCF to C-BCLCF when country is set to Canada', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: 'Canada',
          data: {
            prefix: 'BCLCF',
            prefixId: 1,
            fuelSuffix: '100.0'
          }
        }

        const result = countryColumn.valueSetter?.(params)

        expect(result).toBe(true)
        expect(params.data.fuelProductionFacilityCountry).toBe('Canada')
        expect(params.data.prefix).toBe('C-BCLCF')
        expect(params.data.prefixId).toBe(3)
        expect(params.data.fuelCodePrefixId).toBe(3)
        expect(params.data.fuelSuffix).toBe('300.0')
      })

      it('should change BCLCF to C-BCLCF with case-insensitive Canada match', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: 'CANADA',
          data: {
            prefix: 'BCLCF',
            prefixId: 1,
            fuelSuffix: '100.0'
          }
        }

        countryColumn.valueSetter?.(params)

        expect(params.data.prefix).toBe('C-BCLCF')
      })

      it('should change BCLCF to C-BCLCF with trimmed Canada value', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: '  Canada  ',
          data: {
            prefix: 'BCLCF',
            prefixId: 1,
            fuelSuffix: '100.0'
          }
        }

        countryColumn.valueSetter?.(params)

        expect(params.data.fuelProductionFacilityCountry).toBe('Canada')
        expect(params.data.prefix).toBe('C-BCLCF')
      })
    })

    describe('valueSetter - C-BCLCF prefix behavior', () => {
      it('should change C-BCLCF back to BCLCF when country is not Canada', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: 'United States',
          data: {
            prefix: 'C-BCLCF',
            prefixId: 3,
            fuelSuffix: '300.0'
          }
        }

        const result = countryColumn.valueSetter?.(params)

        expect(result).toBe(true)
        expect(params.data.fuelProductionFacilityCountry).toBe('United States')
        expect(params.data.prefix).toBe('BCLCF')
        expect(params.data.prefixId).toBe(1)
        expect(params.data.fuelCodePrefixId).toBe(1)
        expect(params.data.fuelSuffix).toBe('100.0')
      })

      it('should change C-BCLCF back to BCLCF when country is cleared', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: '',
          data: {
            prefix: 'C-BCLCF',
            prefixId: 3,
            fuelSuffix: '300.0'
          }
        }

        countryColumn.valueSetter?.(params)

        expect(params.data.prefix).toBe('BCLCF')
        expect(params.data.prefixId).toBe(1)
      })

      it('should keep C-BCLCF when country remains Canada', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: 'Canada',
          data: {
            prefix: 'C-BCLCF',
            prefixId: 3,
            fuelSuffix: '300.0'
          }
        }

        countryColumn.valueSetter?.(params)

        expect(params.data.prefix).toBe('C-BCLCF')
        expect(params.data.prefixId).toBe(3)
      })
    })

    describe('valueSetter - PROXY prefix behavior (should never change)', () => {
      it('should NOT change PROXY prefix when country is set to Canada', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: 'Canada',
          data: {
            prefix: 'PROXY',
            prefixId: 2,
            fuelSuffix: '200.0'
          }
        }

        const result = countryColumn.valueSetter?.(params)

        expect(result).toBe(true)
        expect(params.data.fuelProductionFacilityCountry).toBe('Canada')
        expect(params.data.prefix).toBe('PROXY')
        expect(params.data.prefixId).toBe(2)
        expect(params.data.fuelSuffix).toBe('200.0')
      })

      it('should NOT change PROXY prefix when country is set to any value', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: 'United States',
          data: {
            prefix: 'PROXY',
            prefixId: 2,
            fuelSuffix: '200.0'
          }
        }

        countryColumn.valueSetter?.(params)

        expect(params.data.prefix).toBe('PROXY')
        expect(params.data.prefixId).toBe(2)
      })
    })

    describe('valueSetter - C-PROXY prefix behavior (should never change)', () => {
      it('should NOT change C-PROXY prefix when country is set to Canada', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: 'Canada',
          data: {
            prefix: 'C-PROXY',
            prefixId: 4,
            fuelSuffix: '400.0'
          }
        }

        const result = countryColumn.valueSetter?.(params)

        expect(result).toBe(true)
        expect(params.data.fuelProductionFacilityCountry).toBe('Canada')
        expect(params.data.prefix).toBe('C-PROXY')
        expect(params.data.prefixId).toBe(4)
      })

      it('should NOT change C-PROXY prefix when country is not Canada', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: 'Mexico',
          data: {
            prefix: 'C-PROXY',
            prefixId: 4,
            fuelSuffix: '400.0'
          }
        }

        countryColumn.valueSetter?.(params)

        expect(params.data.prefix).toBe('C-PROXY')
        expect(params.data.prefixId).toBe(4)
      })
    })

    describe('valueSetter - edge cases', () => {
      it('should handle null newValue', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: null,
          data: {
            prefix: 'BCLCF',
            prefixId: 1,
            fuelSuffix: '100.0'
          }
        }

        const result = countryColumn.valueSetter?.(params)

        expect(result).toBe(true)
        expect(params.data.fuelProductionFacilityCountry).toBe('')
        expect(params.data.prefix).toBe('BCLCF')
      })

      it('should handle undefined newValue', () => {
        const params: FuelCodeTestSetterParams = {
          newValue: undefined,
          data: {
            prefix: 'BCLCF',
            prefixId: 1,
            fuelSuffix: '100.0'
          }
        }

        const result = countryColumn.valueSetter?.(params)

        expect(result).toBe(true)
        expect(params.data.fuelProductionFacilityCountry).toBe('')
      })

      it('should not change prefix if C-BCLCF prefix not found in options', () => {
        // Create columnDefs without C-BCLCF in options
        const limitedOptions = {
          ...mockOptionsData,
          fuelCodePrefixes: [
            { fuelCodePrefixId: 1, prefix: 'BCLCF', nextFuelCode: '100.0' },
            { fuelCodePrefixId: 2, prefix: 'PROXY', nextFuelCode: '200.0' }
          ]
        }
        const limitedColumnDefs = fuelCodeColDefs(
          limitedOptions,
          {},
          true,
          true,
          false,
          true
        ) as FuelCodeTestColumn[]
        const limitedCountryColumn = getColumn(
          limitedColumnDefs,
          'fuelProductionFacilityCountry'
        )

        const params: FuelCodeTestSetterParams = {
          newValue: 'Canada',
          data: {
            prefix: 'BCLCF',
            prefixId: 1,
            fuelSuffix: '100.0'
          }
        }

        limitedCountryColumn.valueSetter?.(params)

        // Prefix should remain unchanged since C-BCLCF wasn't found
        expect(params.data.prefix).toBe('BCLCF')
      })
    })
  })

  describe('coProcessed field', () => {
    it('is a closed dropdown of the four approved values', () => {
      const col = getColumn(columnDefs, 'coProcessed')

      expect(getEditorParams(col, { api: {} }).options).toEqual([
        'No',
        'Yes - DHT',
        'Yes - FCC',
        'Yes - Other'
      ])
      expect(getEditorParams(col, { api: {} }).freeSolo).toBe(false)
      expect(getEditorParams(col, { api: {} }).multiple).toBe(false)
    })
  })

  describe('prefix field', () => {
    let prefixColumn: FuelCodeTestColumn

    beforeEach(() => {
      prefixColumn = getColumn(columnDefs, 'prefix')
    })

    it('should have a valueSetter that sets country to Canada for C-BCLCF', () => {
      const params: FuelCodeTestSetterParams = {
        newValue: 'C-BCLCF',
        oldValue: 'BCLCF',
        data: {
          prefix: 'BCLCF',
          prefixId: 1
        }
      }

      prefixColumn.valueSetter?.(params)

      expect(params.data.prefix).toBe('C-BCLCF')
      expect(params.data.fuelProductionFacilityCountry).toBe('Canada')
    })

    it('should NOT set country for PROXY prefix', () => {
      const params: FuelCodeTestSetterParams = {
        newValue: 'PROXY',
        oldValue: 'BCLCF',
        data: {
          prefix: 'BCLCF',
          prefixId: 1,
          fuelProductionFacilityCountry: 'United States'
        }
      }

      prefixColumn.valueSetter?.(params)

      expect(params.data.prefix).toBe('PROXY')
      // Country should remain unchanged
      expect(params.data.fuelProductionFacilityCountry).toBe('United States')
    })
  })

  describe('country field editability', () => {
    let countryColumn: FuelCodeTestColumn

    beforeEach(() => {
      countryColumn = getColumn(columnDefs, 'fuelProductionFacilityCountry')
    })

    it('should not be editable when prefix is C-BCLCF', () => {
      const params = {
        data: { prefix: 'C-BCLCF' }
      }

      expect(countryColumn.editable?.(params)).toBe(false)
    })

    it('should be editable when prefix is BCLCF', () => {
      const params = {
        data: { prefix: 'BCLCF' }
      }

      expect(countryColumn.editable?.(params)).toBe(true)
    })

    it('should be editable when prefix is PROXY', () => {
      const params = {
        data: { prefix: 'PROXY' }
      }

      expect(countryColumn.editable?.(params)).toBe(true)
    })

    it('should be editable when prefix is C-PROXY', () => {
      const params = {
        data: { prefix: 'C-PROXY' }
      }

      expect(countryColumn.editable?.(params)).toBe(true)
    })
  })

  describe('country field tooltip', () => {
    let countryColumn: FuelCodeTestColumn

    beforeEach(() => {
      countryColumn = getColumn(columnDefs, 'fuelProductionFacilityCountry')
    })

    it('should show tooltip for C-BCLCF prefix', () => {
      const params = {
        data: { prefix: 'C-BCLCF' }
      }

      expect(countryColumn.tooltipValueGetter?.(params)).toBe(
        'Cannot change country for C-BCLCF fuel codes'
      )
    })

    it('should not show tooltip for other prefixes', () => {
      const params = {
        data: { prefix: 'PROXY' }
      }

      expect(countryColumn.tooltipValueGetter?.(params)).toBe('')
    })
  })
})

describe('normalizeTransportModeDistances', () => {
  it('flattens nested transport mode option objects before save', () => {
    expect(
      normalizeTransportModeDistances([
        { transportMode: { transportMode: 'Truck' }, distance: 125 },
        {
          feedstockFuelTransportMode: { transportMode: 'Rail' },
          distance: 320
        },
        'Ship'
      ])
    ).toEqual([
      { transportMode: 'Truck', distance: 125 },
      { transportMode: 'Rail', distance: 320 },
      { transportMode: 'Ship', distance: '' }
    ])
  })

  it('uses backend transport_mode keys for save payloads', () => {
    expect(
      normalizeTransportModeDistancesForSave([
        { transportMode: { transportMode: 'Truck' }, distance: 125 }
      ])
    ).toEqual([{ transport_mode: 'Truck', distance: 125 }])
  })

  it('sends a null distance when none was entered', () => {
    expect(
      normalizeTransportModeDistancesForSave([
        { transportMode: 'Rail', distance: '' },
        { transportMode: 'Truck', distance: null },
        { transportMode: 'Adjacent', distance: 0 },
        'Pipeline'
      ])
    ).toEqual([
      { transport_mode: 'Rail', distance: null },
      { transport_mode: 'Truck', distance: null },
      { transport_mode: 'Adjacent', distance: 0 },
      { transport_mode: 'Pipeline', distance: null }
    ])
  })
})

describe('getAdditionalAttributeIds', () => {
  const additionalAttributes = [
    { additionalAttributeId: 1, name: 'Attribute A' },
    { additionalAttributeId: 3, name: 'Attribute C' }
  ]

  it('reads the IDs of saved attributes when the row has no ID list', () => {
    expect(getAdditionalAttributeIds({ additionalAttributes })).toEqual([1, 3])
  })

  it('prefers an explicit ID list, including an empty one', () => {
    expect(
      getAdditionalAttributeIds({
        additionalAttributeIds: [3],
        additionalAttributes
      })
    ).toEqual([3])
    expect(
      getAdditionalAttributeIds({
        additionalAttributeIds: [],
        additionalAttributes
      })
    ).toEqual([])
  })

  it('returns no IDs for a row without attributes', () => {
    expect(getAdditionalAttributeIds(undefined)).toEqual([])
    expect(getAdditionalAttributeIds({})).toEqual([])
  })
})
