import 'react'
import { screen } from '@testing-library/react'

import { describe, expect, vi, beforeEach } from 'vite-plus/test'

import { DesignatedActionsGrid } from '../DesignatedActionsGrid'
import { test } from '@/tests/utils/fixtures'
import type {
  BCPaginationOptions,
  BCGridViewerProps
} from '@/components/BCDataGrid/types'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const mockActions =
  vi.fn<
    (
      initiativeAgreementId: number | string,
      pagination: BCPaginationOptions
    ) => unknown
  >()
vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useDesignatedActions: (...args: [number | string, BCPaginationOptions]) =>
    mockActions(...args),
  useInitiativeAgreementAnalysts: () => ({ data: [] }),
  useAssignDesignatedActionAnalyst: () => ({ mutate: vi.fn() })
}))

vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({ hasRoles: () => false })
}))

// The wrapped BCGridViewer needs a heavy AG Grid environment; assert on the
// props contract instead.
const gridProps = vi.fn<(props: BCGridViewerProps) => void>()
vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: (props: BCGridViewerProps) => {
    gridProps(props)
    return <div data-test="bc-grid-viewer" />
  }
}))

const getGridProps = (): BCGridViewerProps => {
  const props = gridProps.mock.calls[0]?.[0]
  if (!props) throw new Error('Expected BCGridViewer props')
  return props
}

describe('DesignatedActionsGrid', () => {
  beforeEach(() => {
    sessionStorage.clear()
    localStorage.clear()
    vi.clearAllMocks()
    mockActions.mockReturnValue({
      data: {
        designatedActions: [
          {
            designatedActionId: 9,
            actionNumber: 1,
            name: 'Commission station',
            creditAllocation: 1850
          }
        ],
        pagination: { total: 1, page: 1, size: 10, totalPages: 1 }
      },
      isLoading: false,
      isError: false
    })
  })

  test('feeds the grid the paginated designated actions', ({ render, app }) => {
    render(<DesignatedActionsGrid initiativeAgreementId="5" />, app)

    expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    expect(mockActions).toHaveBeenCalledWith(
      '5',
      expect.objectContaining({ page: 1, size: 10 })
    )
    const props = getGridProps()
    expect(props.dataKey).toBe('designatedActions')
    expect(props.gridKey).toBe('designated-actions-grid')
    expect(props.persistForLoginSession).toBe(true)
  })

  test('builds the wireframe ID and credits formats into the column defs', ({
    render,
    app
  }) => {
    render(<DesignatedActionsGrid initiativeAgreementId="5" />, app)

    const props = getGridProps()
    const cols = props.columnDefs ?? []
    const idCol = cols.find((c) => c.colId === 'actionNumber')
    const valueGetter = idCol?.valueGetter
    if (typeof valueGetter !== 'function') {
      throw new Error('Expected action number value getter')
    }
    expect(
      valueGetter({ data: { actionNumber: 2 } } as unknown as Parameters<
        typeof valueGetter
      >[0])
    ).toBe('DA2-IA5')

    const creditsCol = cols.find((c) => c.field === 'creditAllocation')
    const valueFormatter = creditsCol?.valueFormatter
    if (typeof valueFormatter !== 'function') {
      throw new Error('Expected credit allocation value formatter')
    }
    expect(
      valueFormatter({ value: 1850 } as unknown as Parameters<
        typeof valueFormatter
      >[0])
    ).toBe('initiativeAgreement:actions.upToCredits')

    const defaultColDef = props.defaultColDef
    if (!defaultColDef) throw new Error('Expected default column definition')
    const cellRendererParams = defaultColDef.cellRendererParams as {
      url: (params: { data: { designatedActionId: number } }) => string
    }
    const rowUrl = cellRendererParams.url({
      data: { designatedActionId: 9 }
    })
    expect(rowUrl).toBe('designated-actions/9')
  })

  test('hydrates pagination from localStorage so prefs survive closing the window (#5032)', ({
    render,
    app
  }) => {
    localStorage.setItem(
      'designated-actions-grid-pagination',
      JSON.stringify({
        page: 2,
        size: 20,
        sortOrders: [{ field: 'actionNumber', direction: 'asc' }],
        filters: []
      })
    )

    render(<DesignatedActionsGrid initiativeAgreementId="5" />, app)

    expect(mockActions).toHaveBeenCalledWith(
      '5',
      expect.objectContaining({
        page: 2,
        size: 20,
        sortOrders: [{ field: 'actionNumber', direction: 'asc' }]
      })
    )
  })
})
