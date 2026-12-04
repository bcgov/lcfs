import 'react'
import { screen, act } from '@testing-library/react'
import { vi, describe, expect, beforeEach, afterEach } from 'vite-plus/test'
import { UserActivity } from '../UserActivity'
import { test } from '@/tests/utils/fixtures'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import type { GetRowIdParams, GridApi } from 'ag-grid-community'
import type { BCGridRow } from '@/components/BCDataGrid/types'

const makeRowIdParams = (data: BCGridRow): GetRowIdParams<BCGridRow> => ({
  data,
  level: 0,
  api: {} as GridApi<BCGridRow>,
  context: {}
})

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key
  })
}))

const mockUseNavigate = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockUseNavigate
  }
})

vi.mock(
  '@/views/Admin/AdminMenu/components/_schema',
  async (importOriginal) => {
    const actual = await importOriginal<typeof import('../_schema')>()
    return {
      ...actual,
      userActivityColDefs: [
        { headerName: 'Column 1', field: 'col1' },
        { headerName: 'Column 2', field: 'col2' }
      ]
    }
  }
)

// -- Mock BCGridViewer so we can inspect its props --
vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: vi.fn(() => <div data-test="bc-grid-viewer">BCGridViewer</div>)
}))

const mockUseGetUserActivities = vi.hoisted(() => vi.fn())
vi.mock('@/hooks/useUser', () => ({
  useGetUserActivities: mockUseGetUserActivities
}))

describe('UserActivity', () => {
  beforeEach(() => {
    vi.clearAllMocks()

    // Setup default mock return values
    mockUseGetUserActivities.mockReturnValue({
      data: { activities: [] },
      isLoading: false,
      isError: false
    })
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('renders the heading and the grid', ({ render }) => {
    render(<UserActivity />)

    // 1. Heading check
    expect(screen.getByText('admin:UserActivity')).toBeInTheDocument()

    // 2. BCGridViewer check
    expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
  })

  test('passes the correct props to BCGridViewer', ({ render }) => {
    render(<UserActivity />)

    // BCGridViewer has been mocked, so we can inspect its calls
    expect(BCGridViewer).toHaveBeenCalledTimes(1)
    const gridProps = vi.mocked(BCGridViewer).mock.calls[0][0]

    // 1) gridKey
    expect(gridProps.gridKey).toBe('all-user-activities-grid')

    // 2) columnDefs
    expect(gridProps.columnDefs).toEqual([
      { headerName: 'Column 1', field: 'col1' },
      { headerName: 'Column 2', field: 'col2' }
    ])

    // 3) dataKey
    expect(gridProps.dataKey).toBe('activities')

    // 4) getRowId
    const getRowId = gridProps.getRowId
    if (!getRowId) throw new Error('Expected grid row ID callback')
    // Optionally check the logic of getRowId
    // This is a unit-style check; you can do something like:
    const mockParams = {
      data: {
        transactionType: 'AdminAdjustment',
        transactionId: '123',
        actionTaken: 'CREATE'
      }
    }
    expect(getRowId(makeRowIdParams(mockParams.data))).toBe(
      'CREATE-AdminAdjustment-123'
    )

    // 5) defaultColDef
    const defaultColDef = gridProps.defaultColDef
    if (!defaultColDef) throw new Error('Expected default column definition')
    expect(typeof defaultColDef.cellRendererParams?.url).toBe('function')
  })

  test('generates correct URLs for each transaction type', ({ render }) => {
    render(<UserActivity />)

    // Extract the defaultColDef from BCGridViewer props
    const gridProps = vi.mocked(BCGridViewer).mock.calls[0][0]
    const defaultColDef = gridProps.defaultColDef
    if (!defaultColDef) throw new Error('Expected default column definition')
    const url = defaultColDef.cellRendererParams?.url
    if (typeof url !== 'function') throw new Error('Expected URL renderer')

    // Test different transaction types
    const mockData = (transactionType: string, transactionId: string) => ({
      data: { transactionType, transactionId }
    })

    // Transfer
    expect(url(mockData('Transfer', 'ABC123'))).toBe('/transfers/ABC123')

    // AdminAdjustment
    expect(url(mockData('AdminAdjustment', 'XYZ789'))).toBe(
      '/admin-adjustment/XYZ789'
    )

    // InitiativeAgreement
    expect(url(mockData('InitiativeAgreement', 'IA555'))).toBe(
      '/initiative-agreement/IA555'
    )
  })

  // If you want to verify that no rows found message is shown if data is empty
  test('shows the overlayNoRowsTemplate when there are no activities', ({
    render
  }) => {
    render(<UserActivity />)

    // BCGridViewer props
    const gridProps = vi.mocked(BCGridViewer).mock.calls[0][0]
    // Because data is mocked to []
    expect(gridProps.overlayNoRowsTemplate).toBe('admin:activitiesNotFound')
  })

  test('handles URL generation for undefined transaction type', ({
    render
  }) => {
    render(<UserActivity />)

    // Extract the defaultColDef from BCGridViewer props
    const gridProps = vi.mocked(BCGridViewer).mock.calls[0][0]
    const defaultColDef = gridProps.defaultColDef
    if (!defaultColDef) throw new Error('Expected default column definition')
    const url = defaultColDef.cellRendererParams?.url
    if (typeof url !== 'function') throw new Error('Expected URL renderer')

    // Test undefined transaction type
    const mockData = {
      data: { transactionType: undefined, transactionId: 'TEST123' }
    }

    // Should return undefined for unknown transaction types
    expect(url(mockData)).toBeUndefined()

    // Test unknown transaction type
    const mockDataUnknown = {
      data: { transactionType: 'UnknownType', transactionId: 'TEST123' }
    }
    expect(url(mockDataUnknown)).toBeUndefined()
  })

  test('calls useGetUserActivities with correct initial pagination options', ({
    render
  }) => {
    render(<UserActivity />)

    // Verify hook is called with initial pagination options
    expect(mockUseGetUserActivities).toHaveBeenCalledWith(
      {
        page: 1,
        size: 10,
        sortOrders: expect.any(Array), // defaultSortModel from _schema
        filters: []
      },
      {
        cacheTime: 0,
        staleTime: 0
      }
    )
  })

  test('has onPaginationChange callback defined', ({ render }) => {
    render(<UserActivity />)

    // Get the onPaginationChange callback from BCGridViewer props
    const gridProps = vi.mocked(BCGridViewer).mock.calls[0][0]
    const onPaginationChange = gridProps.onPaginationChange
    if (typeof onPaginationChange !== 'function') {
      throw new Error('Expected pagination change callback')
    }

    // Verify callback exists and is a function
    expect(onPaginationChange).toBeDefined()
    expect(typeof onPaginationChange).toBe('function')
  })

  test('has onClearFilters callback defined in BCGridViewer', ({ render }) => {
    render(<UserActivity />)

    // Get the onClearFilters callback from BCGridViewer props
    const gridProps = vi.mocked(BCGridViewer).mock.calls[0][0]
    const { onClearFilters } = gridProps

    // Verify callback exists and is a function
    expect(onClearFilters).toBeDefined()
    expect(typeof onClearFilters).toBe('function')
  })

  test('tests onPaginationChange callback functionality', ({ render }) => {
    render(<UserActivity />)

    // Get the onPaginationChange callback from BCGridViewer props
    const gridProps = vi.mocked(BCGridViewer).mock.calls[0][0]
    const onPaginationChange = gridProps.onPaginationChange
    if (typeof onPaginationChange !== 'function') {
      throw new Error('Expected pagination change callback')
    }

    // Test the callback with new pagination data
    const newPagination = {
      page: 2,
      size: 20,
      sortOrders: [{ field: 'actionTaken', direction: 'desc' }],
      filters: [{ field: 'transactionType', value: 'Transfer' }]
    }

    // Call the onPaginationChange function to test lines 99-102
    act(() => {
      onPaginationChange(newPagination)
    })

    // Verify the hook was called again with updated pagination
    // The component should re-render and call useGetUserActivities again
    expect(mockUseGetUserActivities).toHaveBeenCalledWith(
      expect.objectContaining({
        page: 2,
        size: 20,
        sortOrders: [{ field: 'actionTaken', direction: 'desc' }],
        filters: [{ field: 'transactionType', value: 'Transfer' }]
      }),
      {
        cacheTime: 0,
        staleTime: 0
      }
    )
  })

  test('renders BCBox components with correct props', ({ render }) => {
    render(<UserActivity />)

    // Verify main container is rendered
    const container = screen.getByTestId('bc-grid-viewer').closest('div')
    expect(container).toBeInTheDocument()

    // Verify typography heading is rendered
    expect(screen.getByText('admin:UserActivity')).toBeInTheDocument()
  })
})
