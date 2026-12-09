import { describe, it, expect, vi } from 'vite-plus/test'
import { lookupTableColumnDefs, DEFAULT_QUANTITY } from '../_schema'

const getColumn = (field: string) =>
  lookupTableColumnDefs.find((column) => column.field === field)!

const invoke = (
  callback: string | ((...args: never[]) => unknown) | undefined,
  params: object
) => {
  if (typeof callback !== 'function') {
    throw new Error('Expected a callback')
  }
  return Reflect.apply(callback, undefined, [params])
}

vi.mock(
  '@/components/BCDataGrid/components/Filters/BCSelectFloatingFilter',
  () => ({
    BCSelectFloatingFilter: { displayName: 'BCSelectFloatingFilter' }
  })
)

describe('LookupTable schema', () => {
  it('defines expected columns in order', () => {
    const fields = lookupTableColumnDefs.map((col) => col.field)
    expect(fields).toEqual([
      'compliance_units',
      'quantity_supplied',
      'units',
      'fuelType',
      'fuelCategory',
      'endUse',
      'determiningCarbonIntensity',
      'targetCi',
      'ciOfFuel',
      'uci',
      'energyDensity',
      'eer',
      'energy_content'
    ])
  })

  it('computes compliance units', () => {
    const column = getColumn('compliance_units')
    const params = {
      data: {
        targetCi: 79.28,
        eer: 1.0,
        ciOfFuel: 94.38,
        uci: 0,
        energyDensity: 38.65
      }
    }
    const expected = Math.round(
      ((params.data.targetCi * params.data.eer -
        (params.data.ciOfFuel + params.data.uci)) *
        (DEFAULT_QUANTITY * params.data.energyDensity)) /
        1000000
    )
    expect(invoke(column.valueGetter, params)).toBe(expected)
  })

  it('returns N/A when compliance unit inputs are missing', () => {
    const column = getColumn('compliance_units')
    const params = {
      data: {
        targetCi: null,
        eer: 1.0,
        ciOfFuel: 94.38,
        uci: 0,
        energyDensity: 38.65
      }
    }
    expect(invoke(column.valueGetter, params)).toBe('N/A')
  })

  it('formats units and energy content', () => {
    const unitsColumn = getColumn('units')
    const energyContentColumn = getColumn('energy_content')
    const params = {
      data: {
        energyDensityUnit: 'MJ/L',
        energyDensity: 34.69
      }
    }
    expect(invoke(unitsColumn.valueGetter, params)).toBe('L')
    expect(invoke(energyContentColumn.valueGetter, params)).toBe(
      DEFAULT_QUANTITY * 34.69
    )
  })

  it('formats Hydrogen energy density in kilograms', () => {
    const unitsColumn = getColumn('units')

    expect(
      invoke(unitsColumn.valueGetter, {
        data: { energyDensityUnit: 'MJ/kg' }
      })
    ).toBe('kg')
  })

  it('returns N/A for missing energy density', () => {
    const energyContentColumn = getColumn('energy_content')
    const unitsColumn = getColumn('units')
    const params = { data: {} }
    expect(invoke(unitsColumn.valueGetter, params)).toBe('N/A')
    expect(invoke(energyContentColumn.valueGetter, params)).toBe('N/A')
  })

  it('formats numeric columns with two decimals', () => {
    const targetCiColumn = getColumn('targetCi')
    const ciOfFuelColumn = getColumn('ciOfFuel')
    const uciColumn = getColumn('uci')
    const energyDensityColumn = getColumn('energyDensity')
    const eerColumn = getColumn('eer')

    expect(invoke(targetCiColumn.valueFormatter, { value: 78.681 })).toBe(
      '78.68'
    )
    expect(invoke(ciOfFuelColumn.valueFormatter, { value: 93.671 })).toBe(
      '93.67'
    )
    expect(invoke(uciColumn.valueFormatter, { value: 10.555 })).toBe('10.55')
    expect(
      invoke(energyDensityColumn.valueFormatter, {
        data: { energyDensity: 38.654 }
      })
    ).toBe('38.65')
    expect(invoke(eerColumn.valueFormatter, { value: 1 })).toBe('1.00')
  })

  it('uses the controlled select floating filter for categorical columns', () => {
    const columnSetFilterFields = [
      'fuelType',
      'fuelCategory',
      'endUse',
      'determiningCarbonIntensity'
    ]

    columnSetFilterFields.forEach((field) => {
      const column = getColumn(field)
      expect(column.filter).toBe('agTextColumnFilter')
      expect(column.floatingFilter).toBe(true)
      expect(column.floatingFilterComponent?.displayName).toBe(
        'BCSelectFloatingFilter'
      )
      expect(column.floatingFilterComponentParams.initialFilterType).toBe(
        'equals'
      )
      expect(column.floatingFilterComponentParams.valueKey).toBe('name')
      expect(column.floatingFilterComponentParams.labelKey).toBe('name')
      expect(column.filterParams.filterOptions).toEqual(['equals'])
    })
  })
})
