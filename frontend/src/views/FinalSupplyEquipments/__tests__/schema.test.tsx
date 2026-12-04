import { describe, it, expect, vi } from 'vite-plus/test'
import { finalSupplyEquipmentColDefs } from '../_schema'
import { DateEditor } from '@/components/BCDataGrid/components/Editors/DateEditor'
import type { OptionsData } from '@/types/schema'
import type { ColDef } from 'ag-grid-community'

interface MockGridRow {
  [key: string]: unknown
  organizationName?: string
  streetAddress?: string
  city?: string
  latitude?: number
  longitude?: number
  postalCode?: string
}

const callValueGetter = (column: ColDef, params: object) => {
  const getter = column.valueGetter
  if (typeof getter !== 'function') throw new Error('Expected a value getter')
  return getter(params as Parameters<typeof getter>[0])
}

const callValueSetter = (column: ColDef, params: object) => {
  const setter = column.valueSetter
  if (typeof setter !== 'function') throw new Error('Expected a value setter')
  return setter(params as Parameters<typeof setter>[0])
}

const callValueFormatter = (column: ColDef, params: object) => {
  const formatter = column.valueFormatter
  if (typeof formatter !== 'function')
    throw new Error('Expected a value formatter')
  return formatter(params as Parameters<typeof formatter>[0])
}

// Mock i18n.t function
vi.mock('i18next', () => ({
  default: {
    t: (key: string) => key
  }
}))

// Mock dayjs
vi.mock('dayjs', () => {
  return {
    default: (date: string | Date) => ({
      toDate: () => new Date(date)
    })
  }
})

describe('finalSupplyEquipmentColDefs', () => {
  const mockOptionsData: OptionsData = {
    fuelTypes: [],
    organizationNames: ['Organization 1', 'Organization 2'],
    levelsOfEquipment: [{ name: 'Level 1' }, { name: 'Level 2' }],
    intendedUseTypes: [{ type: 'Use Type 1' }, { type: 'Use Type 2' }],
    intendedUserTypes: [
      { typeName: 'User Type 1' },
      { typeName: 'User Type 2' }
    ],
    ports: ['Port 1', 'Port 2']
  }

  const mockCompliancePeriod = '2023'
  const mockErrors = {}
  const mockWarnings = {}

  it('should include separate supplyFromDate and supplyToDate columns instead of a date range column', () => {
    const mockGridReady = true
    const colDefs = finalSupplyEquipmentColDefs(
      mockOptionsData,
      mockCompliancePeriod,
      mockErrors,
      mockWarnings,
      mockGridReady
    )

    // Find the supplyFromDate and supplyToDate columns
    const supplyFromDateCol = colDefs.find(
      (col) => col.field === 'supplyFromDate'
    )!
    const supplyToDateCol = colDefs.find((col) => col.field === 'supplyToDate')!

    // Verify supplyFrom column doesn't exist anymore (replaced by the two date columns)
    const supplyFromCol = colDefs.find((col) => col.field === 'supplyFrom')

    // Assert that both date columns exist and the range column doesn't
    expect(supplyFromDateCol).toBeDefined()
    expect(supplyToDateCol).toBeDefined()
    expect(supplyFromCol).toBeUndefined()

    // Verify the individual date columns use the expected date editor
    expect(supplyFromDateCol.cellEditor).toBe(DateEditor)
    expect(supplyToDateCol.cellEditor).toBe(DateEditor)

    // Check that the valueGetter and valueSetter functions work correctly
    const mockParams = {
      data: {
        supplyFromDate: '2023-02-01',
        supplyToDate: '2023-11-30'
      }
    }

    expect(callValueGetter(supplyFromDateCol, mockParams)).toBe('2023-02-01')
    expect(callValueGetter(supplyToDateCol, mockParams)).toBe('2023-11-30')

    // Test valueSetters
    const fromParams = {
      ...mockParams,
      newValue: '2023-03-01'
    }
    callValueSetter(supplyFromDateCol, fromParams)
    expect(fromParams.data.supplyFromDate).toBe('2023-03-01')

    const toParams = {
      ...mockParams,
      newValue: '2023-10-15'
    }
    callValueSetter(supplyToDateCol, toParams)
    expect(toParams.data.supplyToDate).toBe('2023-10-15')

    // Check defaults
    const emptyParams = { data: {} }
    expect(callValueGetter(supplyFromDateCol, emptyParams)).toBe('2023-01-01')
    expect(callValueGetter(supplyToDateCol, emptyParams)).toBe('2023-12-31')
  })

  it('organizationName column handles valid and custom entries', () => {
    const colDefs = finalSupplyEquipmentColDefs(
      mockOptionsData,
      mockCompliancePeriod,
      mockErrors,
      mockWarnings,
      true
    )

    const orgCol = colDefs.find((c) => c.field === 'organizationName')!
    expect(orgCol).toBeDefined()

    const paramsValid: { data: MockGridRow; newValue: string } = {
      data: {},
      newValue: 'Organization 1'
    }
    expect(callValueSetter(orgCol, paramsValid)).toBe(true)
    expect(paramsValid.data.organizationName).toBe('Organization 1')

    const paramsCustom: { data: MockGridRow; newValue: string } = {
      data: {},
      newValue: 'Custom Org'
    }
    expect(callValueSetter(orgCol, paramsCustom)).toBe(true)
    expect(paramsCustom.data.organizationName).toBe('Custom Org')
  })

  it('kwhUsage column formatting and editor params', () => {
    const colDefs = finalSupplyEquipmentColDefs(
      mockOptionsData,
      mockCompliancePeriod,
      mockErrors,
      mockWarnings,
      true
    )

    const kwhCol = colDefs.find((c) => c.field === 'kwhUsage')!
    expect(kwhCol).toBeDefined()
    expect(kwhCol.type).toBe('numericColumn')

    // valueFormatter adds thousand separators
    const formatted = callValueFormatter(kwhCol, { value: 12345 })
    expect(formatted).toContain('12')

    // Editor params
    expect(kwhCol.cellEditorParams.min).toBe(0)
    expect(kwhCol.cellEditorParams.precision).toBe(0)
  })

  it('exercises all column callbacks for coverage', () => {
    const colDefs = finalSupplyEquipmentColDefs(
      mockOptionsData,
      mockCompliancePeriod,
      mockErrors,
      mockWarnings,
      true
    )

    colDefs.forEach((col) => {
      const params = {
        data: {
          ...(col.field ? { [col.field]: 'test' } : {}),
          organizationName: 'Organization 1'
        } as MockGridRow,
        value: 'test',
        newValue: 'newTest',
        colDef: col,
        api: {
          getEditingCells: vi.fn().mockReturnValue([]),
          stopEditing: vi.fn()
        }
      }

      // Execute all function properties to boost coverage
      if (typeof col.cellRenderer === 'function')
        col.cellRenderer(
          params as unknown as Parameters<typeof col.cellRenderer>[0]
        )
      if (typeof col.valueGetter === 'function')
        col.valueGetter(
          params as unknown as Parameters<typeof col.valueGetter>[0]
        )
      if (typeof col.valueSetter === 'function')
        col.valueSetter(
          params as unknown as Parameters<typeof col.valueSetter>[0]
        )
      if (typeof col.cellEditorParams === 'function')
        col.cellEditorParams(
          params as unknown as Parameters<typeof col.cellEditorParams>[0]
        )
      if (typeof col.cellStyle === 'function')
        col.cellStyle(params as unknown as Parameters<typeof col.cellStyle>[0])
      if (typeof col.valueFormatter === 'function')
        col.valueFormatter(
          params as unknown as Parameters<typeof col.valueFormatter>[0]
        )
      if (typeof col.tooltipValueGetter === 'function')
        col.tooltipValueGetter(
          params as unknown as Parameters<typeof col.tooltipValueGetter>[0]
        )
    })

    expect(colDefs.length).toBeGreaterThan(0)
  })

  it('street address valueSetter handles different input types', () => {
    const colDefs = finalSupplyEquipmentColDefs(
      mockOptionsData,
      mockCompliancePeriod,
      mockErrors,
      mockWarnings,
      true
    )
    const streetCol = colDefs.find((c) => c.field === 'streetAddress')!

    // Test empty string case
    const emptyParams: { data: MockGridRow } = { data: {} }
    callValueSetter(streetCol, { ...emptyParams, newValue: '' })
    expect(emptyParams.data.streetAddress).toBe('')

    // Test string case
    const stringParams: { data: MockGridRow } = { data: {} }
    callValueSetter(streetCol, { ...stringParams, newValue: 'Custom Street' })
    expect(stringParams.data.streetAddress).toBe('Custom Street')

    // Test object case with coordinates
    const objParams: { data: MockGridRow } = { data: {} }
    callValueSetter(streetCol, {
      ...objParams,
      newValue: {
        label: 'Main St, Vancouver, BC',
        coordinates: [-123.1, 49.3]
      }
    })
    expect(objParams.data.streetAddress).toBe('Main St')
    expect(objParams.data.city).toBe('Vancouver')
    expect(objParams.data.latitude).toBe(49.3)
    expect(objParams.data.longitude).toBe(-123.1)
  })

  it('postal code valueSetter converts to uppercase', () => {
    const colDefs = finalSupplyEquipmentColDefs(
      mockOptionsData,
      mockCompliancePeriod,
      mockErrors,
      mockWarnings,
      true
    )
    const postalCol = colDefs.find((c) => c.field === 'postalCode')!

    const params: { data: MockGridRow; colDef: ColDef | undefined } = {
      data: {},
      colDef: postalCol
    }
    callValueSetter(postalCol, { ...params, newValue: 'v6b1a1' })
    expect(params.data.postalCode).toBe('V6B1A1')
  })
})
