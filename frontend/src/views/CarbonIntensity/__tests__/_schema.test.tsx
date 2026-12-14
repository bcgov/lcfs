import { test } from '@/tests/utils/fixtures'
import { describe, expect, it, vi } from 'vite-plus/test'
import { screen } from '@testing-library/react'
import type { ReactNode } from 'react'

import {
  ciApplicationsColDefs,
  defaultSortModel,
  getVerificationColumnValue,
  getResumeStep
} from '@/views/CarbonIntensity/_schema'
vi.mock('@/hooks/useCIApplication', () => ({
  useCIApplicationStatuses: () => ({
    data: [
      { status: 'Draft' },
      { status: 'Submitted' },
      { status: 'Recommended' },
      { status: 'Completed' }
    ]
  }),
  useGetCIApplicationAnalysts: () => ({ data: [] })
}))

vi.mock('@/components/BCDataGrid/components', () => ({
  BCDateFloatingFilter: () => null,
  BCSelectFloatingFilter: () => null
}))

const t = (key: string): string => key

const getColumn = (
  cols: ReturnType<typeof ciApplicationsColDefs>,
  field: string
) => {
  const col = cols.find((candidate) => candidate.field === field)
  if (!col) throw new Error(`Missing column: ${field}`)
  return col
}

const invokeGetter = (col: ReturnType<typeof getColumn>, data?: object) => {
  const getter = col.valueGetter
  if (typeof getter !== 'function')
    throw new Error('Column has no value getter')
  return Reflect.apply(getter, undefined, [{ data }])
}

const invokeRenderer = (
  col: ReturnType<typeof getColumn>,
  data: object
): ReactNode => {
  const renderer = col.cellRenderer
  if (typeof renderer !== 'function') throw new Error('Column has no renderer')
  return Reflect.apply(renderer, undefined, [{ data }])
}

describe('ciApplicationsColDefs (BCeID)', () => {
  it('returns exactly five columns in the wireframe order', () => {
    const cols = ciApplicationsColDefs(t, { isGovernment: false })
    expect(cols.map((c) => c.field)).toEqual([
      'status.status',
      'ciApplicationId',
      'proposedFuelCodeEffectiveDate',
      'productionFacilityLocation',
      'updateDate'
    ])
  })

  it('drops IDIR-only triage columns', () => {
    const cols = ciApplicationsColDefs(t, { isGovernment: false })
    const fields = cols.map((c) => c.field)
    for (const idirField of [
      'organization.name',
      'priorityScore',
      'verificationLevel',
      'assignedAnalyst',
      'lastComment'
    ]) {
      expect(fields).not.toContain(idirField)
    }
  })

  it('omitting the options object defaults to the BCeID layout', () => {
    expect(ciApplicationsColDefs(t)).toHaveLength(5)
  })
})

describe('ciApplicationsColDefs (IDIR)', () => {
  it('returns the full ten-column inbox in wireframe order', () => {
    const cols = ciApplicationsColDefs(t, { isGovernment: true })
    expect(cols.map((c) => c.field)).toEqual([
      'status.status',
      'ciApplicationId',
      'organization.name',
      'priorityScore',
      'verificationLevel',
      'assignedAnalyst',
      'lastComment',
      'proposedFuelCodeEffectiveDate',
      'productionFacilityLocation',
      'updateDate'
    ])
  })

  it('renders the Status column with a select-based floating filter', () => {
    const cols = ciApplicationsColDefs(t, { isGovernment: true })
    const status = getColumn(cols, 'status.status')
    expect(status).toBeDefined()
    expect(status.floatingFilterComponent).toBeDefined()
    expect(status.floatingFilterComponentParams).toMatchObject({
      valueKey: 'status',
      labelKey: 'status'
    })
    expect(status.sortable).toBe(false)
  })

  it('excludes Recommended from BCeID status filter options', () => {
    const cols = ciApplicationsColDefs(t, { isGovernment: false })
    const status = getColumn(cols, 'status.status')
    const optionsQuery = status.floatingFilterComponentParams?.optionsQuery

    expect(typeof optionsQuery).toBe('function')
    const options = (optionsQuery as () => { data?: unknown[] })()
    expect(options.data).toEqual([
      { status: 'Draft' },
      { status: 'Submitted' },
      { status: 'Completed' }
    ])
  })

  it('keeps Recommended in IDIR status filter options', () => {
    const cols = ciApplicationsColDefs(t, { isGovernment: true })
    const status = getColumn(cols, 'status.status')
    const optionsQuery = status.floatingFilterComponentParams?.optionsQuery

    expect(typeof optionsQuery).toBe('function')
    const options = (optionsQuery as () => { data?: unknown[] })()
    expect(options.data).toContainEqual({ status: 'Recommended' })
  })

  test('displays sentence-case copy when supplemental pathway edits are enabled', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const cols = ciApplicationsColDefs(t, { isGovernment: true })
    const status = getColumn(cols, 'status.status')
    const rendererElement = invokeRenderer(status, {
      status: { status: 'Submitted' },
      pathwaySupplementalEditEnabled: true
    })

    render(rendererElement, [query, theme, localization, router])
    expect(screen.getByText('Changes requested')).toBeInTheDocument()
  })

  test('displays Changes requested while additional documents are requested', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const cols = ciApplicationsColDefs(t, { isGovernment: true })
    const status = getColumn(cols, 'status.status')
    const rendererElement = invokeRenderer(status, {
      status: { status: 'Submitted' },
      documentUploadEnabled: true
    })

    render(rendererElement, [query, theme, localization, router])
    expect(screen.getByText('Changes requested')).toBeInTheDocument()
  })

  it('Assigned analyst / Last comment columns are non-sortable display pills', () => {
    const cols = ciApplicationsColDefs(t, { isGovernment: true })
    const analyst = getColumn(cols, 'assignedAnalyst')
    const comment = getColumn(cols, 'lastComment')
    expect(analyst.sortable).toBe(false)
    expect(comment.sortable).toBe(false)
    expect(typeof analyst.cellRenderer).toBe('function')
    expect(typeof comment.cellRenderer).toBe('function')
  })

  it('uses AG Grid date filters for date columns', () => {
    const cols = ciApplicationsColDefs(t, { isGovernment: true })
    const effectiveDate = getColumn(cols, 'proposedFuelCodeEffectiveDate')
    const lastUpdated = getColumn(cols, 'updateDate')

    expect(effectiveDate.filter).toBe('agDateColumnFilter')
    expect(lastUpdated.filter).toBe('agDateColumnFilter')
    expect(effectiveDate.floatingFilterComponent).toBeDefined()
    expect(lastUpdated.floatingFilterComponent).toBeDefined()
    expect(effectiveDate.floatingFilterComponentParams).toMatchObject({
      initialFilterType: 'equals'
    })
    expect(lastUpdated.floatingFilterComponentParams).toMatchObject({
      initialFilterType: 'equals'
    })
  })

  it('passes onRefresh through to the assigned analyst cell renderer', () => {
    const onRefresh = vi.fn()
    const cols = ciApplicationsColDefs(t, { isGovernment: true, onRefresh })
    const analyst = getColumn(cols, 'assignedAnalyst')

    expect(analyst.cellRendererParams).toMatchObject({ onRefresh })
  })

  it('derives the Verification column from verification progress', () => {
    const cols = ciApplicationsColDefs(t, { isGovernment: true })
    const verification = getColumn(cols, 'verificationLevel')

    expect(invokeGetter(verification, {})).toBeNull()
    expect(
      invokeGetter(verification, { verification1Date: '2026-05-19T00:00:00Z' })
    ).toBe('VX1')
    expect(
      invokeGetter(verification, {
        verification1Date: '2026-05-19T00:00:00Z',
        verification2Date: '2026-05-20T00:00:00Z'
      })
    ).toBe('VX2')
    expect(
      invokeGetter(verification, { verificationLevel: 'VX2 - High' })
    ).toBeNull()
  })
})

describe('getVerificationColumnValue', () => {
  it('uses completed verification stages before the API fallback value', () => {
    expect(
      getVerificationColumnValue({
        verificationLevel: 'VX1',
        verification2Date: '2026-05-20T00:00:00Z'
      })
    ).toBe('VX2')
  })
})

describe('productionFacilityLocation column', () => {
  const getter = getColumn(
    ciApplicationsColDefs(t, { isGovernment: false }),
    'productionFacilityLocation'
  )

  const call = (data?: object) => invokeGetter(getter, data)

  it('joins city, province/state, and country in the expected layout', () => {
    expect(
      call({
        facilityCity: 'San Martin',
        facilityProvinceState: 'Santa Fe',
        facilityCountry: 'Argentina'
      })
    ).toBe('San Martin Santa Fe, Argentina')
  })

  it('drops the province segment when not provided', () => {
    expect(
      call({
        facilityCity: 'Vancouver',
        facilityProvinceState: null,
        facilityCountry: 'Canada'
      })
    ).toBe('Vancouver, Canada')
  })

  it('handles a country-only row without a leading comma', () => {
    expect(
      call({
        facilityCity: null,
        facilityProvinceState: null,
        facilityCountry: 'Argentina'
      })
    ).toBe('Argentina')
  })

  it('returns empty string for an empty row', () => {
    expect(call(undefined)).toBe('')
    expect(call({})).toBe('')
  })
})

describe('defaultSortModel', () => {
  it('sorts by update date descending so the inbox is newest-first', () => {
    expect(defaultSortModel).toEqual([
      { field: 'updateDate', direction: 'desc' }
    ])
  })
})

describe('getResumeStep', () => {
  it('routes drafts to the Step 2 fuel-pathways editor', () => {
    expect(getResumeStep({ status: { status: 'Draft' } })).toBe(2)
  })

  it.each(['Submitted', 'Recommended', 'Completed', 'Withdrawn'])(
    'routes %s applications to the Step 5 decision panel',
    (status) => {
      expect(getResumeStep({ status: { status } })).toBe(5)
    }
  )

  it('falls back to Step 1 for unknown / missing status', () => {
    expect(getResumeStep({})).toBe(1)
    expect(getResumeStep({ status: { status: 'Unknown' } })).toBe(1)
    expect(getResumeStep(null)).toBe(1)
  })
})
