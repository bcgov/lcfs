import { beforeAll, describe, expect, it, vi } from 'vite-plus/test'
import { createInstance } from 'i18next'

import {
  allDesignatedActionColDefs,
  defaultSortModel,
  designatedActionColDefs,
  initiativeAgreementColDefs
} from '../_schema'

vi.mock('@/constants/config', () => ({
  CONFIG: { API_BASE: '', ENVIRONMENT: 'test' },
  FEATURE_FLAGS: { INITIATIVE_AGREEMENTS: 'initiativeAgreements' },
  isFeatureEnabled: vi.fn(() => false)
}))

const required = <T>(value: T | undefined): T => {
  if (value === undefined) throw new Error('Expected matching grid column')
  return value
}

const invokeGridCallback = (callback: unknown, params: object): unknown => {
  if (typeof callback !== 'function') {
    throw new Error('Expected grid callback')
  }
  return Reflect.apply(callback, undefined, [params])
}

const i18n = createInstance()
const t = i18n.getFixedT('en')

beforeAll(async () => {
  await i18n.init({
    lng: 'en',
    resources: { en: { translation: {} } },
    keySeparator: false,
    nsSeparator: false
  })
})

describe('initiativeAgreementColDefs', () => {
  it('defines the wireframe columns in order', () => {
    const fields = initiativeAgreementColDefs(t).map((colDef) => colDef.field)
    expect(fields).toEqual([
      'lifecycleStatus.status',
      'organization.name',
      'iaCode',
      'lastComment',
      'awardedCredits',
      'totalCredits',
      'agreementStartDate',
      'agreementEndDate'
    ])
  })

  it('no longer shows the contact or last updated columns (#5339)', () => {
    const fields = initiativeAgreementColDefs(t).map((colDef) => colDef.field)
    expect(fields).not.toContain('contactName')
    expect(fields).not.toContain('updateDate')
  })

  it('formats credits as right-aligned whole numbers and filters them as numbers (#5339)', () => {
    const columns = initiativeAgreementColDefs(t)
    for (const field of ['awardedCredits', 'totalCredits']) {
      const column = required(columns.find((colDef) => colDef.field === field))
      expect(column.type).toBe('numericColumn')
      expect(column.filter).toBe('agNumberColumnFilter')
      expect(required(column.filterParams).filterOptions).not.toContain(
        'inRange'
      )
      expect(column.sortable).not.toBe(false)
      expect(
        invokeGridCallback(column.valueFormatter, { value: 1234567 })
      ).toBe('1,234,567')
      expect(invokeGridCallback(column.valueFormatter, { value: 0 })).toBe('0')
    }
  })

  it('uses translation keys for every header', () => {
    const headers = initiativeAgreementColDefs(t).map(
      (colDef) => colDef.headerName
    )
    headers.forEach((header) => {
      expect(header).toMatch(/^initiativeAgreement:columns\./)
    })
  })

  it('leaves the default order to the server, newest update first', () => {
    expect(defaultSortModel).toEqual([])
  })
})

describe('designatedActionColDefs', () => {
  it('places Current status right after the DA name (#4926)', () => {
    const ids = designatedActionColDefs(t, 7).map(
      (colDef) => colDef.colId ?? colDef.field
    )
    expect(ids).toEqual([
      'actionNumber',
      'name',
      'currentStatus',
      'assignedAnalyst',
      'lastComment',
      'creditAllocation',
      'specifiedDate',
      'updateDate'
    ])
  })

  it('shows the date for completion just before Last updated (#5203)', () => {
    const column = required(
      designatedActionColDefs(t, 7).find(
        (colDef) => colDef.field === 'specifiedDate'
      )
    )
    expect(column.headerName).toBe(
      'initiativeAgreement:actions.columns.dateForCompletion'
    )
    // Filtered and sorted server-side like Last updated.
    expect(column.filter).toBe('agDateColumnFilter')
    expect(column.sortable).not.toBe(false)
  })

  it('reads the status off the same field the detail page renders', () => {
    const column = required(
      designatedActionColDefs(t, 7).find(
        (colDef) => colDef.colId === 'currentStatus'
      )
    )
    // Same source as the detail page's chip, so the grid and the record
    // can never disagree about what state an action is in.
    expect(
      invokeGridCallback(column.valueGetter, {
        data: { currentStatus: { status: 'Underway' } }
      })
    ).toBe('Underway')
    expect(invokeGridCallback(column.valueGetter, { data: undefined })).toBe('')
    // Canceled before a decision (#5758): the action's own status.
    expect(
      invokeGridCallback(column.valueGetter, {
        data: {
          currentStatus: { status: 'Cancelled' },
          submissionStatus: 'Recommended by manager'
        }
      })
    ).toBe('Cancelled')
    // Sorting stays on (server-side, by workflow order).
    expect(column.sortable).not.toBe(false)
  })
})

describe('allDesignatedActionColDefs (module tab, #5078)', () => {
  it('adds the organization and IA name after the ID and keeps the agreement grid columns (#5197, #5203)', () => {
    const ids = allDesignatedActionColDefs(t).map(
      (colDef) => colDef.colId ?? colDef.field
    )
    expect(ids).toEqual([
      'actionNumber',
      'organization.name',
      'iaCode',
      'name',
      'currentStatus',
      'assignedAnalyst',
      'lastComment',
      'creditAllocation',
      'specifiedDate',
      'updateDate'
    ])
  })

  it("reads the organization off the row's agreement", () => {
    const column = required(
      allDesignatedActionColDefs(t).find(
        (colDef) => colDef.field === 'organization.name'
      )
    )
    expect(
      invokeGridCallback(column.valueGetter, {
        data: { organization: { name: 'Org A' } }
      })
    ).toBe('Org A')
    // An agreement saved before its organization is known (#5186).
    expect(
      invokeGridCallback(column.valueGetter, { data: { organization: null } })
    ).toBe(undefined)
    expect(column.filter).toBe('agTextColumnFilter')
  })

  it('shares the analyst column with the agreement grid', () => {
    const tab = required(
      allDesignatedActionColDefs(t).find(
        (colDef) => colDef.colId === 'assignedAnalyst'
      )
    )
    const grid = required(
      designatedActionColDefs(t, 7).find(
        (colDef) => colDef.colId === 'assignedAnalyst'
      )
    )
    expect(tab.cellRenderer).toBe(grid.cellRenderer)
    expect(tab.floatingFilterComponentParams).toEqual(
      grid.floatingFilterComponentParams
    )
  })

  it("builds the ID from each row's own agreement", () => {
    const idColumn = required(
      allDesignatedActionColDefs(t).find(
        (colDef) => colDef.colId === 'actionNumber'
      )
    )
    expect(
      invokeGridCallback(idColumn.valueGetter, {
        data: { actionNumber: 2, initiativeAgreementId: 5 }
      })
    ).toBe('DA2-IA5')
  })

  it('the agreement grid still pins its own agreement in the ID', () => {
    const idColumn = required(
      designatedActionColDefs(t, 9).find(
        (colDef) => colDef.colId === 'actionNumber'
      )
    )
    expect(
      invokeGridCallback(idColumn.valueGetter, {
        data: { actionNumber: 1, initiativeAgreementId: 5 }
      })
    ).toBe('DA1-IA9')
  })
})
