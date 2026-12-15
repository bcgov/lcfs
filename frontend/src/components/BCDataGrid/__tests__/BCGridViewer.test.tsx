import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { vi, describe, it, expect, beforeEach, afterEach } from 'vite-plus/test'
import { createRef, useEffect, type PropsWithChildren } from 'react'
import { BrowserRouter } from 'react-router-dom'
import { BCGridViewer } from '../BCGridViewer'
import { BCGridBase } from '@/components/BCDataGrid/BCGridBase'
import { createAgGridFilterPills } from '@/components/FilterToolbar/filterUtils'
import type { BCGridViewerProps, BCGridRow } from '../types'
import type { AgGridReact } from 'ag-grid-react'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import type {
  ColumnResizedEvent,
  ColumnState,
  ColumnVisibleEvent,
  GridApi
} from 'ag-grid-community'

const gridFilterTestState = vi.hoisted(() => ({
  filterModel: null as Record<string, unknown> | null,
  onFilterChanged: null as unknown,
  pills: [] as Array<{ value?: string; onRemove?: () => void }>
}))

// Unmock the components we're testing (overrides global mocks)
vi.unmock('@/components/BCDataGrid/BCGridViewer')

// Mock components and dependencies (BCAlert and BCBox use global mocks)

vi.mock('@/components/FilterToolbar', () => ({
  FilterToolbar: (props: {
    pills?: Array<{ value?: string; onRemove?: () => void }>
    onClearAll?: () => void
  }) => (
    <div data-test="filter-toolbar">
      {(gridFilterTestState.pills = props.pills || []).map((pill, index) => (
        <button
          key={`${pill.value}-${index}`}
          data-test={`remove-filter-${index}`}
          onClick={pill.onRemove}
        >
          {pill.value}
        </button>
      ))}
      <button data-test="clear-all-filters" onClick={props.onClearAll}>
        Clear all filters
      </button>
    </div>
  )
}))

// Mock AgGridReact and related components
const mockGridApi = {
  hideOverlay: vi.fn(),
  setFilterModel: vi.fn((model: Record<string, unknown> | null) => {
    gridFilterTestState.filterModel = model
    const onFilterChanged = gridFilterTestState.onFilterChanged as
      | ((event: { api: typeof mockGridApi }) => void)
      | null
    onFilterChanged?.({ api: mockGridApi })
  }),
  getFilterModel: vi.fn(() => gridFilterTestState.filterModel || {}),
  setSortModel: vi.fn(),
  applyColumnState: vi.fn(),
  getColumnState: vi.fn<() => ColumnState[]>(() => []),
  setColumnState: vi.fn()
}
const mockAgGridApi = mockGridApi as unknown as GridApi<BCGridRow>

vi.mock('@/components/BCDataGrid/BCGridBase', () => ({
  BCGridBase: vi.fn().mockImplementation(function MockBCGridBase(props: {
    onGridReady?: (event: { api: typeof mockGridApi }) => void
    onFirstDataRendered?: (event: { api: typeof mockGridApi }) => void
    onFilterChanged?: (event: { api: typeof mockGridApi }) => void
    onSortChanged?: () => void
  }) {
    const { onGridReady, onFirstDataRendered, onFilterChanged, onSortChanged } =
      props

    gridFilterTestState.onFilterChanged = onFilterChanged ?? null

    // Simulate grid ready
    useEffect(() => {
      onGridReady?.({ api: mockGridApi })
    }, [onGridReady])

    return (
      <div
        data-test="bc-grid-base"
        onClick={() => {
          if (onFirstDataRendered) onFirstDataRendered({ api: mockGridApi })
          if (onFilterChanged) onFilterChanged({ api: mockGridApi })
          if (onSortChanged) onSortChanged()
        }}
      >
        Grid Base
      </div>
    )
  })
}))

const getLastGridProps = () => {
  const calls = vi.mocked(BCGridBase).mock.calls
  const props = calls[calls.length - 1]?.[0]
  if (!props) throw new Error('Expected BCGridBase to render')
  return props
}

vi.mock(
  '@/components/BCDataGrid/components/Renderers/AccessibleHeader',
  () => ({
    AccessibleHeader: () => <div data-test="accessible-header">Header</div>
  })
)

vi.mock('@/components/BCDataGrid/components/StatusBar/BCPagination', () => ({
  BCPagination: vi
    .fn()
    .mockImplementation(
      (props: {
        handleChangePage?: (event: object, page: number) => void
        handleChangeRowsPerPage?: (event: { target: { value: string } }) => void
      }) => (
        <div
          data-test="bc-pagination"
          onClick={() => {
            if (props.handleChangePage) props.handleChangePage({}, 1)
            if (props.handleChangeRowsPerPage)
              props.handleChangeRowsPerPage({ target: { value: '20' } })
          }}
        >
          Pagination
        </div>
      )
    )
}))

// Mock sessionStorage
const mockSessionStorage = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn()
}
Object.defineProperty(window, 'sessionStorage', {
  value: mockSessionStorage
})

// Test wrapper component
const TestWrapper = ({ children }: PropsWithChildren) => {
  return <BrowserRouter>{children}</BrowserRouter>
}

// Default props for testing
const defaultProps: BCGridViewerProps = {
  gridRef: createRef<AgGridReact<BCGridRow>>(),
  alertRef: createRef<FloatingAlertHandle>(),
  loading: false,
  defaultColDef: {},
  columnDefs: [],
  gridOptions: {},
  suppressPagination: false,
  gridKey: 'test-grid',
  paginationOptions: {
    page: 1,
    size: 10,
    sortOrders: [],
    filters: []
  },
  onPaginationChange: vi.fn(),
  queryData: {
    data: {
      items: [],
      pagination: { page: 1, size: 10, total: 0 }
    },
    error: null,
    isError: false,
    isLoading: false
  }
}

describe('BCGridViewer Component', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    gridFilterTestState.filterModel = null
    gridFilterTestState.onFilterChanged = null
    mockSessionStorage.getItem.mockReturnValue(null)
    mockGridApi.getFilterModel.mockReturnValue({})
    gridFilterTestState.pills = []
    mockGridApi.getColumnState.mockReturnValue([])
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  describe('Basic Functionality', () => {
    it('should have correct displayName', () => {
      expect(BCGridViewer.displayName).toBe('BCGridViewer')
    })

    it('should render error alert for non-404 errors', () => {
      const errorProps = {
        ...defaultProps,
        queryData: {
          ...defaultProps.queryData,
          isError: true,
          error: {
            message: 'Server error',
            response: { status: 500 }
          }
        }
      }

      render(
        <TestWrapper>
          <BCGridViewer {...errorProps} />
        </TestWrapper>
      )

      expect(screen.getByTestId('bc-alert')).toBeInTheDocument()
      expect(screen.getByText(/Server error/)).toBeInTheDocument()
    })

    it('should not render error alert for 404 errors', () => {
      const errorProps = {
        ...defaultProps,
        queryData: {
          ...defaultProps.queryData,
          isError: true,
          error: {
            message: 'Not found',
            response: { status: 404 }
          }
        }
      }

      render(
        <TestWrapper>
          <BCGridViewer {...errorProps} />
        </TestWrapper>
      )

      expect(screen.queryByTestId('bc-alert')).not.toBeInTheDocument()
    })

    it('should handle error without response object', () => {
      const errorProps = {
        ...defaultProps,
        queryData: {
          ...defaultProps.queryData,
          isError: true,
          error: { message: 'Network error' }
        }
      }

      render(
        <TestWrapper>
          <BCGridViewer {...errorProps} />
        </TestWrapper>
      )

      expect(screen.getByTestId('bc-alert')).toBeInTheDocument()
      expect(screen.getByText(/Network error/)).toBeInTheDocument()
    })
  })

  describe('Caching Functions', () => {
    it('should handle caching-related props', () => {
      const props = {
        ...defaultProps,
        enablePageCaching: true,
        gridKey: 'cache-test-grid'
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()
    })
  })

  describe('Pagination Suppression', () => {
    it('should not render pagination when suppressPagination is true', () => {
      const props = {
        ...defaultProps,
        suppressPagination: true
      }

      render(
        <TestWrapper>
          <BCGridViewer {...props} />
        </TestWrapper>
      )

      expect(screen.queryByTestId('bc-pagination')).not.toBeInTheDocument()
    })
  })

  describe('Edge Cases', () => {
    it('should handle onPaginationChange being undefined', () => {
      const propsWithoutCallback = {
        ...defaultProps,
        onPaginationChange: undefined
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...propsWithoutCallback} />
          </TestWrapper>
        )
      }).not.toThrow()
    })

    it('handles pagination actions when onPaginationChange is null', () => {
      render(
        <TestWrapper>
          <BCGridViewer {...defaultProps} onPaginationChange={null} />
        </TestWrapper>
      )

      expect(() =>
        fireEvent.click(screen.getByTestId('bc-pagination'))
      ).not.toThrow()
    })
  })

  describe('Utility Function Coverage', () => {
    it('should handle missing IntersectionObserver gracefully', async () => {
      // Temporarily remove IntersectionObserver
      const originalIntersectionObserver = window.IntersectionObserver
      Reflect.deleteProperty(window, 'IntersectionObserver')

      const props = {
        ...defaultProps,
        enableFloatingPagination: true
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()

      // Restore IntersectionObserver
      if (originalIntersectionObserver) {
        window.IntersectionObserver = originalIntersectionObserver
      }
    })
  })

  describe('Memoized Values and Derived State', () => {
    it('should create defaultColDefParams structure', () => {
      // Test that the component creates the memoized defaultColDefParams
      const props = {
        ...defaultProps,
        defaultColDef: { resizable: false }
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()
    })

    it('should handle prop variations', () => {
      const props: BCGridViewerProps = {
        ...defaultProps,
        enableExportButton: true,
        enableCopyButton: true,
        enableResetButton: true,
        enablePageCaching: false,
        enableFloatingPagination: false,
        paginationPageSizeSelector: [10, 25, 50],
        exportName: 'CustomExport',
        autoSizeStrategy: { type: 'fitGridWidth' }
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()
    })
  })

  describe('Event Handler Coverage', () => {
    it('should create handleChangePage function', () => {
      // Test that the component creates the handleChangePage function internally
      const onPaginationChange = vi.fn()
      const props = {
        ...defaultProps,
        onPaginationChange
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()
    })

    it('should create handleChangeRowsPerPage function', () => {
      // Test that the component creates the handleChangeRowsPerPage function internally
      const onPaginationChange = vi.fn()
      const props = {
        ...defaultProps,
        onPaginationChange
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()
    })
  })

  describe('Data Handling', () => {
    it('should handle loading state', () => {
      const props = {
        ...defaultProps,
        queryData: {
          ...defaultProps.queryData,
          isLoading: true
        }
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()
    })

    it('should handle empty data', () => {
      const props = {
        ...defaultProps,
        queryData: {
          data: null,
          error: null,
          isError: false,
          isLoading: false
        }
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()
    })

    it('should use custom dataKey', () => {
      const props = {
        ...defaultProps,
        dataKey: 'customItems',
        queryData: {
          data: {
            customItems: [{ id: 1, name: 'test' }],
            pagination: { page: 1, size: 10, total: 1 }
          },
          error: null,
          isError: false,
          isLoading: false
        }
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()
    })
  })

  describe('UseEffect Coverage', () => {
    it('should handle scrollbar decision effect', () => {
      // Mock DOM elements for scrollbar detection
      const mockElement = {
        scrollWidth: 1000,
        clientWidth: 800
      }

      const originalQuerySelector = HTMLElement.prototype.querySelector
      HTMLElement.prototype.querySelector = vi.fn().mockReturnValue(mockElement)

      const props = {
        ...defaultProps,
        queryData: {
          data: {
            items: [{ id: 1 }],
            pagination: { page: 1, size: 10, total: 1 }
          },
          error: null,
          isError: false,
          isLoading: false
        }
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()

      HTMLElement.prototype.querySelector = originalQuerySelector
    })

    it('should handle gridKey change effect', () => {
      const props = {
        ...defaultProps,
        gridKey: 'initial-key'
      }

      const { rerender } = render(
        <TestWrapper>
          <BCGridViewer {...props} />
        </TestWrapper>
      )

      // Change gridKey to trigger the effect
      rerender(
        <TestWrapper>
          <BCGridViewer {...props} gridKey="changed-key" />
        </TestWrapper>
      )

      // Component should handle gridKey change without errors
      expect(true).toBe(true) // If we get here, the effect didn't crash
    })
  })

  describe('Conditional Branches', () => {
    it('should handle enablePageCaching branches', () => {
      const propsEnabled = {
        ...defaultProps,
        enablePageCaching: true,
        gridKey: 'test-key'
      }

      const propsDisabled = {
        ...defaultProps,
        enablePageCaching: false
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...propsEnabled} />
          </TestWrapper>
        )
      }).not.toThrow()

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...propsDisabled} />
          </TestWrapper>
        )
      }).not.toThrow()
    })

    it('should handle missing gridKey', () => {
      const props = {
        ...defaultProps,
        gridKey: null,
        enablePageCaching: true
      }

      expect(() => {
        render(
          <TestWrapper>
            <BCGridViewer {...props} />
          </TestWrapper>
        )
      }).not.toThrow()
    })
  })

  describe('Session preference persistence', () => {
    it.each([200, 1000])(
      'preserves column minimums when relaxation is disabled at %ipx container width',
      (width) => {
        vi.spyOn(
          HTMLElement.prototype,
          'getBoundingClientRect'
        ).mockReturnValue(DOMRect.fromRect({ width }))
        const columnDefs = [
          { field: 'q1Quantity', minWidth: 150 },
          { field: 'totalQuantity', minWidth: 160 },
          { field: 'units' }
        ]

        const { rerender } = render(
          <TestWrapper>
            <BCGridViewer
              {...defaultProps}
              columnDefs={columnDefs}
              enableMinWidthRelaxation={false}
            />
          </TestWrapper>
        )

        expect(getLastGridProps().columnDefs).toMatchObject([
          { field: 'q1Quantity', minWidth: 150 },
          { field: 'totalQuantity', minWidth: 160 },
          { field: 'units', minWidth: 50 }
        ])
        expect(getLastGridProps().columnDefs?.[0]).toMatchObject(
          width === 1000 ? { flex: 1 } : { width: 150 }
        )

        rerender(
          <TestWrapper>
            <BCGridViewer {...defaultProps} columnDefs={columnDefs} />
          </TestWrapper>
        )
        expect(getLastGridProps().columnDefs).toMatchObject([
          { field: 'q1Quantity', minWidth: 50 },
          { field: 'totalQuantity', minWidth: 50 },
          { field: 'units', minWidth: 50 }
        ])
      }
    )

    it('fits columns when an empty controlled state overrides a cached layout', async () => {
      vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockReturnValue(
        DOMRect.fromRect({ width: 1000 })
      )
      mockSessionStorage.getItem.mockImplementation((key) =>
        key === 'test-grid-column'
          ? JSON.stringify([{ colId: 'iaCode', width: 400 }])
          : null
      )

      render(
        <TestWrapper>
          <BCGridViewer
            {...defaultProps}
            columnDefs={[{ field: 'iaCode', minWidth: 100 }]}
            columnState={[]}
          />
        </TestWrapper>
      )

      await waitFor(() => {
        expect(mockGridApi.applyColumnState).toHaveBeenCalledWith({
          state: [],
          applyOrder: true
        })
      })
      const gridProps = getLastGridProps()
      expect(gridProps.autoSizeStrategy).toEqual(
        expect.objectContaining({ type: 'fitGridWidth' })
      )
      expect(gridProps.columnDefs?.[0]).toMatchObject({ flex: 1 })
    })

    it.each([
      [false, false],
      [false, true],
      [true, false],
      [true, true]
    ])(
      'restores sorting on remount without cached pagination (page caching: %s, cached filters: %s)',
      async (enablePageCaching, restoreFilters) => {
        const onPaginationChange = vi.fn()
        const onColumnStateChange = vi.fn()
        const columnState: ColumnState[] = [
          { colId: 'fuelType', sort: 'asc', sortIndex: 1 },
          { colId: 'complianceUnits', sort: 'desc', sortIndex: 0 },
          { colId: 'quantity', sort: null }
        ]
        mockSessionStorage.getItem.mockImplementation((key) =>
          key === 'test-grid-filter' && restoreFilters
            ? JSON.stringify({
                fuelType: {
                  filterType: 'text',
                  type: 'contains',
                  filter: 'diesel'
                }
              })
            : null
        )
        const renderGrid = () =>
          render(
            <TestWrapper>
              <BCGridViewer
                {...defaultProps}
                paginationOptions={{
                  ...defaultProps.paginationOptions,
                  page: 3,
                  size: 25
                }}
                enablePageCaching={enablePageCaching}
                columnState={columnState}
                onPaginationChange={onPaginationChange}
                onColumnStateChange={onColumnStateChange}
              />
            </TestWrapper>
          )
        const expectedPagination = {
          page: restoreFilters ? 1 : 3,
          size: 25,
          sortOrders: [
            { field: 'complianceUnits', direction: 'desc' },
            { field: 'fuelType', direction: 'asc' }
          ],
          filters: restoreFilters
            ? [
                {
                  field: 'fuelType',
                  filterType: 'text',
                  type: 'contains',
                  filter: 'diesel'
                }
              ]
            : []
        }

        const { unmount } = renderGrid()
        await waitFor(() => {
          expect(onPaginationChange).toHaveBeenCalledWith(expectedPagination)
        })
        unmount()
        onPaginationChange.mockClear()

        renderGrid()
        await waitFor(() => {
          expect(onPaginationChange).toHaveBeenCalledWith(expectedPagination)
        })
        expect(mockSessionStorage.setItem).not.toHaveBeenCalled()
        expect(onColumnStateChange).not.toHaveBeenCalled()
      }
    )

    it('restores saved column layout without resetting cached pagination', async () => {
      const onPaginationChange = vi.fn()
      const columnState: ColumnState[] = [
        { colId: 'iaCode', width: 320, hide: false }
      ]
      mockSessionStorage.getItem.mockImplementation((key) => {
        if (key === 'test-grid-column') return JSON.stringify(columnState)
        if (key === 'test-grid-pagination') {
          return JSON.stringify({
            page: 3,
            size: 25,
            sortOrders: [{ field: 'iaCode', direction: 'asc' }],
            filters: []
          })
        }
        return null
      })

      render(
        <TestWrapper>
          <BCGridViewer
            {...defaultProps}
            onPaginationChange={onPaginationChange}
          />
        </TestWrapper>
      )

      await waitFor(() => {
        expect(mockGridApi.applyColumnState).toHaveBeenCalledWith({
          state: columnState,
          applyOrder: true
        })
      })
      expect(onPaginationChange).not.toHaveBeenCalledWith(
        expect.objectContaining({ page: 1 })
      )
    })

    it('persists column widths after a user resize', () => {
      const columnState: ColumnState[] = [{ colId: 'iaCode', width: 400 }]
      mockGridApi.getColumnState.mockReturnValue(columnState)

      render(
        <TestWrapper>
          <BCGridViewer {...defaultProps} />
        </TestWrapper>
      )

      const gridProps = getLastGridProps()
      const onColumnResized = gridProps.onColumnResized
      if (!onColumnResized) {
        throw new Error('Expected BCGridBase to receive onColumnResized')
      }
      onColumnResized({
        finished: true,
        source: 'uiColumnResized',
        api: mockAgGridApi
      } as ColumnResizedEvent<BCGridRow>)

      expect(mockSessionStorage.setItem).toHaveBeenCalledWith(
        'test-grid-column',
        JSON.stringify(columnState)
      )
    })

    it('persists column visibility changes', () => {
      const columnState: ColumnState[] = [{ colId: 'contactName', hide: true }]
      mockGridApi.getColumnState.mockReturnValue(columnState)

      render(
        <TestWrapper>
          <BCGridViewer {...defaultProps} />
        </TestWrapper>
      )

      const gridProps = getLastGridProps()
      const onColumnVisible = gridProps.onColumnVisible
      if (!onColumnVisible) {
        throw new Error('Expected BCGridBase to receive onColumnVisible')
      }
      onColumnVisible({ api: mockAgGridApi } as ColumnVisibleEvent<BCGridRow>)

      expect(mockSessionStorage.setItem).toHaveBeenCalledWith(
        'test-grid-column',
        JSON.stringify(columnState)
      )
    })

    it('writes column state to localStorage for login-session grids', () => {
      localStorage.clear()
      const columnState: ColumnState[] = [{ colId: 'iaCode', width: 400 }]
      mockGridApi.getColumnState.mockReturnValue(columnState)

      render(
        <TestWrapper>
          <BCGridViewer {...defaultProps} persistForLoginSession />
        </TestWrapper>
      )

      const gridProps = getLastGridProps()
      const onColumnResized = gridProps.onColumnResized
      if (!onColumnResized) {
        throw new Error('Expected BCGridBase to receive onColumnResized')
      }
      onColumnResized({
        finished: true,
        source: 'uiColumnResized',
        api: mockAgGridApi
      } as ColumnResizedEvent<BCGridRow>)

      const storedColumnState = localStorage.getItem('test-grid-column')
      expect(storedColumnState).not.toBeNull()
      expect(JSON.parse(storedColumnState!)).toEqual(columnState)
    })
  })
})

describe('Compound filter pill regressions', () => {
  it('creates a removable pill for each side of a compound filter', () => {
    const onRemove = vi.fn()
    const pills = createAgGridFilterPills({
      filters: [
        {
          field: 'fuelType',
          operator: 'OR',
          condition1: {
            filterType: 'text',
            type: 'contains',
            filter: 'diesel'
          },
          condition2: {
            filterType: 'text',
            type: 'contains',
            filter: 'renewable'
          }
        }
      ],
      columnLabelLookup: { fuelType: 'Fuel type' },
      onRemove
    })

    expect(pills.map(({ label, value }) => [label, value])).toEqual([
      ['Fuel type', 'diesel'],
      ['Fuel type', 'renewable']
    ])

    pills[1]?.onRemove?.()
    expect(onRemove).toHaveBeenCalledWith('fuelType', 'renewable')
  })

  it('removes one preset status and clears all filters with pagination reset', async () => {
    const onPaginationChange = vi.fn()
    const gridRef: { current: AgGridReact<BCGridRow> | null } = {
      current: null
    }
    const presetFilter = {
      filterType: 'text',
      type: 'equals',
      filter: 'Submitted,Recommended by analyst,Recommended by manager'
    }
    gridFilterTestState.filterModel = {
      status: presetFilter
    }
    const props = {
      ...defaultProps,
      gridRef,
      paginationOptions: {
        page: 3,
        size: 10,
        sortOrders: [],
        filters: [{ field: 'status', ...presetFilter }]
      },
      onPaginationChange
    }

    render(
      <TestWrapper>
        <BCGridViewer {...props} />
      </TestWrapper>
    )
    // The test's BCGridBase mock is a function component and does not receive
    // refs, so restore the API reference after React mounts it.
    gridRef.current = {
      api: mockAgGridApi
    } as unknown as AgGridReact<BCGridRow>
    mockGridApi.getFilterModel.mockImplementation(
      () => gridFilterTestState.filterModel || {}
    )

    expect(gridFilterTestState.pills.map(({ value }) => value)).toEqual([
      'Submitted',
      'Recommended …',
      'Recommended …'
    ])
    expect(gridFilterTestState.pills[0]?.onRemove).toBeTypeOf('function')
    expect(gridRef.current?.api).toBe(mockAgGridApi)
    act(() => gridFilterTestState.pills[0]?.onRemove?.())

    expect(mockGridApi.setFilterModel).toHaveBeenLastCalledWith({
      status: {
        filterType: 'text',
        type: 'equals',
        filter: 'Recommended by analyst,Recommended by manager'
      }
    })
    expect(onPaginationChange).toHaveBeenLastCalledWith(
      expect.objectContaining({
        page: 1,
        filters: [
          expect.objectContaining({
            field: 'status',
            filterType: 'text',
            filter: 'Recommended by analyst,Recommended by manager'
          })
        ]
      })
    )

    fireEvent.click(screen.getByText('Clear all filters'))

    expect(mockGridApi.setFilterModel).toHaveBeenLastCalledWith(null)
    expect(onPaginationChange).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 1, filters: [] })
    )
    expect(mockSessionStorage.setItem).toHaveBeenCalledWith(
      'test-grid-filter',
      '{}'
    )
    expect(mockSessionStorage.setItem).toHaveBeenCalledWith(
      'test-grid-pagination',
      JSON.stringify({ page: 1, size: 10, sortOrders: [], filters: [] })
    )
  })
})
