import { describe, expect, it, vi } from 'vite-plus/test'

import {
  apiToRow,
  buildPathwayColDefs,
  ciApplicationPathwaySummaryColDefs,
  isRenewalRow,
  normalizeDataTypes,
  normalizeTransportModeDistances,
  operatingDatesCoverFullYear,
  rowToApiPayload,
  validatePathwayRow
} from '@/views/CarbonIntensity/components/_step2Schema'

const APPLICATION_TYPES = [
  { pathwayApplicationTypeId: 1, type: 'New' },
  { pathwayApplicationTypeId: 2, type: 'Renewal' }
]

const FUEL_CODE_TYPES = [
  { pathwayFuelCodeTypeId: 1, type: '1-year provisional' },
  { pathwayFuelCodeTypeId: 2, type: '3-year' }
]

const validRow = {
  id: 'r1',
  pathwayId: null,
  applicationTypeId: 1,
  fuelCodeTypeId: 1,
  dataTypes: ['Operational'],
  operatingDataFrom: '2025-01-01',
  operatingDataTo: '2025-12-31',
  fuelCodeId: null,
  proposedCi: 5.61,
  fuelTypeId: 1,
  feedstock: 'Canola',
  feedstockRegion: 'Saskatchewan',
  feedstockTransportMode: [{ transportMode: 'Truck', distance: 100 }],
  coproducts: '',
  coProcessed: 'No',
  finishedFuelTransportMode: [{ transportMode: 'Rail', distance: 200 }]
}

const getColumn = (
  columns: ReturnType<typeof buildPathwayColDefs>,
  field: string
) => {
  const column = columns.find((candidate) => candidate.field === field)
  if (!column) throw new Error(`Missing column: ${field}`)
  return column
}

const invoke = (callback: unknown, params: object): unknown => {
  if (typeof callback !== 'function')
    throw new Error('Column callback is missing')
  return Reflect.apply(callback, undefined, [params])
}

const invokeEditorParams = (column: ReturnType<typeof getColumn>) => {
  const editorParams = column.cellEditorParams
  if (typeof editorParams !== 'function')
    throw new Error('Editor params callback is missing')
  const result: unknown = Reflect.apply(editorParams, undefined, [{ api: {} }])
  if (!isAsyncSuggestionParams(result)) throw new Error('Invalid editor params')
  return result
}

type AsyncSuggestionParams = {
  queryKey: string
  queryFn: (context: {
    client: { get: (path: string) => Promise<{ data: string[] }> }
    queryKey: [string, string]
  }) => Promise<string[]>
}

const isAsyncSuggestionParams = (
  value: unknown
): value is AsyncSuggestionParams =>
  typeof value === 'object' &&
  value !== null &&
  'queryKey' in value &&
  typeof value.queryKey === 'string' &&
  'queryFn' in value &&
  typeof value.queryFn === 'function'

describe('isRenewalRow', () => {
  it('returns true when application type matches Renewal', () => {
    expect(isRenewalRow({ applicationTypeId: 2 }, APPLICATION_TYPES)).toBe(true)
  })
  it('returns false for New rows', () => {
    expect(isRenewalRow({ applicationTypeId: 1 }, APPLICATION_TYPES)).toBe(
      false
    )
  })
  it('returns false for unset rows', () => {
    expect(isRenewalRow({}, APPLICATION_TYPES)).toBe(false)
  })
})

describe('validatePathwayRow', () => {
  it('returns no errors for a complete New row', () => {
    expect(validatePathwayRow(validRow, APPLICATION_TYPES)).toEqual([])
  })

  it('allows negative proposed CI values', () => {
    expect(
      validatePathwayRow({ ...validRow, proposedCi: -5.61 }, APPLICATION_TYPES)
    ).toEqual([])
  })

  it('flags every required field on an empty row', () => {
    const errs = validatePathwayRow(
      { id: 'x', applicationTypeId: 1 },
      APPLICATION_TYPES
    )
    expect(errs).toContain('fuelCodeTypeId')
    expect(errs).toContain('dataTypes')
    expect(errs).not.toContain('operatingDataFrom')
    expect(errs).not.toContain('operatingDataTo')
    expect(errs).toContain('proposedCi')
    expect(errs).toContain('fuelTypeId')
    expect(errs).toContain('feedstock')
    expect(errs).toContain('feedstockRegion')
    expect(errs).toContain('feedstockTransportMode')
    expect(errs).toContain('finishedFuelTransportMode')
  })

  it('requires fuelCodeId on Renewal rows', () => {
    const renewal = { ...validRow, applicationTypeId: 2, fuelCodeId: null }
    expect(validatePathwayRow(renewal, APPLICATION_TYPES)).toContain(
      'fuelCodeId'
    )
  })

  it('does not require fuelCodeId on New rows', () => {
    expect(validatePathwayRow(validRow, APPLICATION_TYPES)).not.toContain(
      'fuelCodeId'
    )
  })

  it('flags inverted operating dates', () => {
    const inverted = {
      ...validRow,
      operatingDataFrom: '2025-12-31',
      operatingDataTo: '2025-01-01'
    }
    expect(validatePathwayRow(inverted, APPLICATION_TYPES)).toContain(
      'operatingDataTo'
    )
  })

  it('does not require operating dates when Design is the only data type', () => {
    expect(
      validatePathwayRow(
        {
          ...validRow,
          dataTypes: ['Design'],
          operatingDataFrom: '',
          operatingDataTo: ''
        },
        APPLICATION_TYPES
      )
    ).toEqual([])
  })

  it.each([
    [['Operational']],
    [['Trial']],
    [['Design', 'Operational']],
    [['Design', 'Trial']],
    [['Operational', 'Design', 'Trial']]
  ])('requires operating dates for data types %j', (dataTypes) => {
    const errs = validatePathwayRow(
      {
        ...validRow,
        dataTypes,
        operatingDataFrom: '',
        operatingDataTo: ''
      },
      APPLICATION_TYPES
    )
    expect(errs).toContain('operatingDataFrom')
    expect(errs).toContain('operatingDataTo')
  })

  it('flags an empty data type selection', () => {
    expect(
      validatePathwayRow({ ...validRow, dataTypes: [] }, APPLICATION_TYPES)
    ).toContain('dataTypes')
  })

  it.each([
    [['Operational']],
    [['Operational', 'Design']],
    [['Operational', 'Trial']]
  ])(
    'requires a full year of dates for %j on a 3-year fuel code',
    (dataTypes) => {
      const errs = validatePathwayRow(
        {
          ...validRow,
          fuelCodeTypeId: 2,
          dataTypes,
          operatingDataFrom: '2025-01-01',
          operatingDataTo: '2025-06-30'
        },
        APPLICATION_TYPES,
        FUEL_CODE_TYPES
      )
      expect(errs).toContain('operatingDataFrom')
      expect(errs).toContain('operatingDataTo')
    }
  )

  it('accepts a full year of Operational dates on a 3-year fuel code', () => {
    expect(
      validatePathwayRow(
        { ...validRow, fuelCodeTypeId: 2 },
        APPLICATION_TYPES,
        FUEL_CODE_TYPES
      )
    ).toEqual([])
  })

  it.each([
    ['Trial on a 3-year fuel code', 2, ['Trial']],
    ['Operational on a 1-year fuel code', 1, ['Operational']]
  ])(
    'does not require a full year for %s',
    (_label, fuelCodeTypeId, dataTypes) => {
      expect(
        validatePathwayRow(
          {
            ...validRow,
            fuelCodeTypeId,
            dataTypes,
            operatingDataFrom: '2025-01-01',
            operatingDataTo: '2025-06-30'
          },
          APPLICATION_TYPES,
          FUEL_CODE_TYPES
        )
      ).toEqual([])
    }
  )

  it('accepts Adjacent transport modes because their distance defaults to zero', () => {
    const errs = validatePathwayRow(
      {
        ...validRow,
        feedstockTransportMode: [{ transportMode: 'Adjacent', distance: '' }],
        finishedFuelTransportMode: [{ transportMode: 'Adjacent' }]
      },
      APPLICATION_TYPES
    )

    expect(errs).not.toContain('feedstockTransportModeDistance')
    expect(errs).not.toContain('finishedFuelTransportModeDistance')
  })
})

describe('normalizeTransportModeDistances', () => {
  it('defaults Adjacent transport distance to zero', () => {
    expect(
      normalizeTransportModeDistances([
        { transportMode: 'Adjacent', distance: 125 },
        { transportMode: 'Truck', distance: 50 }
      ])
    ).toEqual([
      { transportMode: 'Adjacent', distance: 0 },
      { transportMode: 'Truck', distance: 50 }
    ])
  })
})

describe('rowToApiPayload', () => {
  it('coerces numeric fields and strips empty coproducts', () => {
    const payload = rowToApiPayload({
      ...validRow,
      proposedCi: '5.61',
      feedstockTransportMode: [{ transportMode: 'Truck', distance: '100' }],
      finishedFuelTransportMode: [{ transportMode: 'Rail', distance: '200' }],
      coproducts: '   '
    })
    expect(payload.proposedCi).toBe(5.61)
    expect(payload.dataTypes).toEqual(['Operational'])
    expect(payload.feedstockTransportMode).toEqual([
      { transportMode: 'Truck', distance: '100' }
    ])
    expect(payload.finishedFuelTransportMode).toEqual([
      { transportMode: 'Rail', distance: '200' }
    ])
    expect(payload.coproducts).toBeNull()
  })

  it('preserves negative proposed CI values', () => {
    const payload = rowToApiPayload({ ...validRow, proposedCi: '-5.61' })
    expect(payload.proposedCi).toBe(-5.61)
  })

  it('passes through fuelCodeId for renewals', () => {
    const payload = rowToApiPayload({ ...validRow, fuelCodeId: 99 })
    expect(payload.fuelCodeId).toBe(99)
  })

  it('saves Adjacent transport modes with zero distance', () => {
    const payload = rowToApiPayload({
      ...validRow,
      feedstockTransportMode: 'Adjacent',
      finishedFuelTransportMode: [{ transportMode: 'Adjacent', distance: 300 }]
    })

    expect(payload.feedstockTransportMode).toEqual([
      { transportMode: 'Adjacent', distance: 0 }
    ])
    expect(payload.finishedFuelTransportMode).toEqual([
      { transportMode: 'Adjacent', distance: 0 }
    ])
  })
})

describe('apiToRow', () => {
  it('maps a server pathway back to grid shape', () => {
    const row = apiToRow({
      pathwayId: 7,
      applicationTypeId: 2,
      fuelCodeTypeId: 1,
      dataTypes: ['Trial', 'Design'],
      operatingDataFrom: '2025-01-01',
      operatingDataTo: '2025-12-31',
      fuelCodeId: 42,
      proposedCi: '23.23',
      fuelTypeId: 1,
      feedstock: 'Corn',
      feedstockRegion: 'Ontario',
      feedstockTransportMode: 'Truck',
      feedstockTransportDistance: 50,
      coproducts: null,
      finishedFuelTransportMode: 'Rail',
      finishedFuelTransportDistance: 75
    })
    expect(row.pathwayId).toBe(7)
    expect(row.dataTypes).toEqual(['Design', 'Trial'])
    expect(row.proposedCi).toBe(23.23)
    expect(row.id).toBe('pathway-7')
  })
})

describe('normalizeDataTypes', () => {
  it('orders, de-duplicates and drops unknown values', () => {
    expect(
      normalizeDataTypes(['Trial', 'Operational', 'Trial', 'Bogus'])
    ).toEqual(['Operational', 'Trial'])
    expect(normalizeDataTypes('Design, Trial')).toEqual(['Design', 'Trial'])
    expect(normalizeDataTypes(null)).toEqual([])
  })
})

describe('operatingDatesCoverFullYear', () => {
  it.each([
    ['2025-01-01', '2025-12-31', true],
    ['2025-01-01', '2025-12-30', false],
    ['2025-03-15', '2026-03-14', true],
    ['2025-01-01', '2026-06-30', true],
    ['2024-02-29', '2025-02-28', true],
    ['2024-02-29', '2025-02-27', false],
    ['', '2025-12-31', false]
  ])('%s to %s -> %s', (from, to, expected) => {
    expect(operatingDatesCoverFullYear(from, to)).toBe(expected)
  })
})

describe('buildPathwayColDefs — data type column', () => {
  it('places Data type immediately after Proposed fuel code type', () => {
    const cols = buildPathwayColDefs({
      optionsData: {},
      canEdit: true
    })
    const fuelCodeTypeIndex = cols.findIndex(
      (c) => c.field === 'fuelCodeTypeId'
    )
    expect(cols[fuelCodeTypeIndex + 1].field).toBe('dataTypes')
    expect(cols[fuelCodeTypeIndex + 1].headerName).toBe('Data type')
  })

  it('is a multi-select of Operational, Design and Trial', () => {
    const column = getColumn(
      buildPathwayColDefs({ optionsData: {}, canEdit: true }),
      'dataTypes'
    )
    expect(column.cellEditorParams).toMatchObject({
      options: ['Operational', 'Design', 'Trial'],
      multiple: true
    })
    const data = { dataTypes: [] as string[] }
    invoke(column.valueSetter, { data, newValue: ['Trial', 'Design'] })
    expect(data.dataTypes).toEqual(['Design', 'Trial'])
  })
})

describe('buildPathwayColDefs — co-processed column', () => {
  it('provides the four supported co-processing selections', () => {
    const cols = buildPathwayColDefs({
      optionsData: {},
      canEdit: true
    })
    const column = getColumn(cols, 'coProcessed')
    expect(column.editable).toBe(true)
    expect(column.cellEditorParams).toMatchObject({
      options: ['No', 'Yes - FCC', 'Yes - DHT', 'Yes - Other'],
      multiple: false
    })
  })
})

describe('ciApplicationPathwaySummaryColDefs — additional attributes', () => {
  const column = ciApplicationPathwaySummaryColDefs({}).find(
    (candidate) => candidate.field === 'additionalAttributes'
  )

  it('lists attribute names from pathways and from change-log snapshots', () => {
    expect(
      column?.valueGetter?.({
        data: {
          additionalAttributes: [
            {
              additionalAttributeId: 1,
              key: 'carbon_capture_and_storage',
              name: 'Carbon Capture and Storage (CCS)'
            }
          ]
        }
      })
    ).toEqual(['Carbon Capture and Storage (CCS)'])
    expect(
      column?.valueGetter?.({
        data: { additionalAttributes: ['Winter mode'] }
      })
    ).toEqual(['Winter mode'])
  })
})

describe('buildPathwayColDefs — predictive text options', () => {
  it('uses FuelCode-backed async suggestions for feedstock', async () => {
    const cols = buildPathwayColDefs({
      optionsData: {},
      canEdit: true
    })

    const params = invokeEditorParams(getColumn(cols, 'feedstock'))
    const client = { get: vi.fn().mockResolvedValue({ data: ['Canola'] }) }

    expect(params.queryKey).toBe('ci-feedstock-search')
    await expect(
      params.queryFn({ client, queryKey: [params.queryKey, 'Can'] })
    ).resolves.toEqual(['Canola'])
    expect(client.get).toHaveBeenCalledWith(
      '/ci-applications/fuel-code-field-search?field=feedstock&query=Can'
    )
  })

  it('uses FuelCode feedstock location async suggestions for feedstock region', async () => {
    const cols = buildPathwayColDefs({
      optionsData: {},
      canEdit: true
    })

    const params = invokeEditorParams(getColumn(cols, 'feedstockRegion'))
    const client = {
      get: vi.fn().mockResolvedValue({ data: ['Saskatchewan'] })
    }

    expect(params.queryKey).toBe('ci-feedstock-location-search')
    await expect(
      params.queryFn({ client, queryKey: [params.queryKey, 'Sas'] })
    ).resolves.toEqual(['Saskatchewan'])
    expect(client.get).toHaveBeenCalledWith(
      '/ci-applications/fuel-code-field-search?field=feedstockLocation&query=Sas'
    )
  })
})

describe('buildPathwayColDefs — fuel code iteration empty state', () => {
  const fuelCodeCol = (fuelCodes: { fuelCodeId: number; fuelCode: string }[]) =>
    getColumn(
      buildPathwayColDefs({
        optionsData: { pathwayApplicationTypes: APPLICATION_TYPES, fuelCodes },
        canEdit: true
      }),
      'fuelCodeId'
    )

  const renewalRow = { data: { applicationTypeId: 2 } }
  const newRow = { data: { applicationTypeId: 1 } }

  it('gives renewal rows an explanatory tooltip when no iterations are available', () => {
    const tip = invoke(fuelCodeCol([]).tooltipValueGetter, renewalRow)
    expect(typeof tip).toBe('string')
    expect(String(tip).length).toBeGreaterThan(0)
  })

  it('shows no tooltip when the org owns renewable iterations', () => {
    const col = fuelCodeCol([{ fuelCodeId: 1, fuelCode: 'BCLCF101.4' }])
    expect(invoke(col.tooltipValueGetter, renewalRow)).toBeNull()
  })

  it('shows no tooltip on New rows even with an empty iteration list', () => {
    expect(invoke(fuelCodeCol([]).tooltipValueGetter, newRow)).toBeNull()
  })
})

describe('buildPathwayColDefs — transport mode value setters', () => {
  it('updates the grid row to zero distance when Adjacent is selected', () => {
    const colDefs = buildPathwayColDefs({
      optionsData: { transportModes: ['Adjacent', 'Truck'] },
      canEdit: true
    })
    const feedstockTransportModeCol = getColumn(
      colDefs,
      'feedstockTransportMode'
    )
    const data = {
      feedstockTransportMode: [{ transportMode: 'Truck', distance: 100 }]
    }

    invoke(feedstockTransportModeCol.valueSetter, {
      data,
      colDef: feedstockTransportModeCol,
      newValue: [{ transportMode: 'Adjacent', distance: '' }]
    })

    expect(data.feedstockTransportMode).toEqual([
      { transportMode: 'Adjacent', distance: 0 }
    ])
  })
})

describe('buildPathwayColDefs — Renewal CI carry-over prevention', () => {
  const fuelCodes = [
    {
      fuelCodeId: 42,
      fuelCode: 'C-BCLCF100.4',
      carbonIntensity: 23.23,
      fuelTypeId: 1,
      feedstock: 'Corn',
      feedstockLocation: 'Ontario'
    }
  ]

  const colDefs = buildPathwayColDefs({
    optionsData: { pathwayApplicationTypes: APPLICATION_TYPES, fuelCodes },
    canEdit: true
  })
  const applicationTypeCol = getColumn(colDefs, 'applicationTypeId')
  const fuelCodeCol = getColumn(colDefs, 'fuelCodeId')

  it('blanks proposedCi when the applicant selects Renewal', () => {
    const data = { applicationTypeId: 1, proposedCi: 5.61 }
    invoke(applicationTypeCol.valueSetter, { data, newValue: 'Renewal' })
    expect(data.proposedCi).toBeNull()
  })

  it('leaves proposedCi untouched when switching between non-Renewal types', () => {
    const data = { applicationTypeId: 1, proposedCi: 5.61 }
    invoke(applicationTypeCol.valueSetter, { data, newValue: 'New' })
    expect(data.proposedCi).toBe(5.61)
  })

  it('does not populate proposedCi from the selected fuel code iteration', () => {
    const data: {
      applicationTypeId: number
      proposedCi: number | null
      fuelCodeId?: number | null
    } = { applicationTypeId: 2, proposedCi: null }
    invoke(fuelCodeCol.valueSetter, { data, newValue: 'C-BCLCF100.4' })
    expect(data.fuelCodeId).toBe(42)
    expect(data.proposedCi).toBeNull()
  })
})
