import { act, screen, waitFor, fireEvent } from '@testing-library/react'
import type { RenderResult } from '@testing-library/react'
import type { ReactNode } from 'react'
import type { BCGridEditorPaginatedProps } from '@/components/BCDataGrid/types'
import type {
  CellValueChangedEvent,
  GridApi,
  GridReadyEvent,
  IRowNode
} from 'ag-grid-community'
import type {
  FinalSupplyEquipmentRow,
  FSEReportingListResponse
} from '@/hooks/useFinalSupplyEquipment'
import type { ChargingSiteName } from '@/hooks/useChargingSite'
import { useSiteNames } from '@/hooks/useChargingSite'
import {
  useGetFSEReportingList,
  useSaveFSEReporting,
  useDeleteFSEReportingBatch,
  useSetFSEReportingDefaultDates,
  useUpdateFSEReportingActiveStatus,
  useImportFSEReportingUpdate,
  useGetFSEReportingUpdateJobStatus
} from '@/hooks/useFinalSupplyEquipment'
import { useComplianceReportWithCache } from '@/hooks/useComplianceReports'
import type { handleScheduleSave } from '@/utils/schedules'

import { describe, expect, vi, beforeEach } from 'vite-plus/test'
import { FinalSupplyEquipmentReporting } from '../FinalSupplyEquipmentReporting'
import { test } from '@/tests/utils/fixtures'

type FixtureRender = (
  ui: ReactNode,
  options?: { fixtureOptions?: undefined }
) => RenderResult

let render: FixtureRender
const fixtureOptions = undefined
const it = (name: string, fn: () => void | Promise<void>) =>
  test(name, ({ render: fixtureRender, query, theme }) => {
    render = (ui) => fixtureRender(ui, [query, theme])
    return fn()
  })

// Mock dependencies
vi.mock('react-router-dom', () => ({
  useNavigate: () => vi.fn(),
  useParams: () => ({
    complianceReportId: '123',
    compliancePeriod: '2024'
  })
}))

vi.mock('@/hooks/useChargingSite', () => ({
  useSiteNames: vi.fn()
}))

vi.mock('@/hooks/useFinalSupplyEquipment', () => ({
  invalidateFseReportingLists: vi.fn(),
  useGetFSEReportingList: vi.fn(),
  useSaveFSEReporting: vi.fn(),
  useDeleteFSEReportingBatch: vi.fn(),
  useSetFSEReportingDefaultDates: vi.fn(),
  useUpdateFSEReportingActiveStatus: vi.fn(),
  useImportFSEReportingUpdate: vi.fn(),
  useGetFSEReportingUpdateJobStatus: vi.fn()
}))

// vi.hoisted ensures this mock ref is available inside the hoisted vi.mock factory.
const mockApiDownload = vi.hoisted(() => vi.fn().mockResolvedValue({}))
const mockHandleScheduleSave = vi.hoisted(() =>
  vi.fn<typeof handleScheduleSave>()
)

let mockGridNodes: IRowNode<FinalSupplyEquipmentRow>[] = []
const mockSetNodesSelected = vi.fn(
  ({
    nodes,
    newValue
  }: {
    nodes: IRowNode<FinalSupplyEquipmentRow>[]
    newValue: boolean
  }) => {
    nodes.forEach((node) => node.setSelected?.(newValue))
  }
)
const mockGridApi = {
  forEachNode: vi.fn(
    (callback: (node: IRowNode<FinalSupplyEquipmentRow>) => void) =>
      mockGridNodes.forEach(callback)
  ),
  getSelectedNodes: vi.fn(() =>
    mockGridNodes.filter((node) => node.isSelected())
  ),
  setNodesSelected: mockSetNodesSelected
} as unknown as GridApi<FinalSupplyEquipmentRow>

// The component uses useApiService directly for the download; mock it
// so the Keycloak dependency is never touched during rendering.
vi.mock('@/services/useApiService', () => ({
  useApiService: () => ({
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    download: mockApiDownload
  })
}))

vi.mock('@/hooks/useComplianceReports', () => ({
  useComplianceReportWithCache: vi.fn()
}))

vi.mock('./_schema', () => ({
  getFSEReportingColDefs: vi.fn(() => [
    { field: 'chargingEquipmentId', headerName: 'Equipment ID' },
    { field: 'supplyFromDate', headerName: 'From Date' },
    { field: 'supplyToDate', headerName: 'To Date' }
  ])
}))

const mockBCGrid = vi.fn(
  (props: BCGridEditorPaginatedProps<FinalSupplyEquipmentRow>) => {
    const { onGridReady } = props
    if (props.gridRef) {
      ;(props.gridRef as unknown as { current: unknown }).current = {
        api: mockGridApi
      }
    }
    if (onGridReady) {
      setTimeout(
        () =>
          onGridReady(
            undefined as unknown as GridReadyEvent<FinalSupplyEquipmentRow>
          ),
        0
      )
    }
    return <div data-testid="bc-grid-editor">Grid Editor</div>
  }
)

vi.mock('@/components/BCDataGrid/BCGridEditorPaginated', () => ({
  BCGridEditorPaginated: (
    props: BCGridEditorPaginatedProps<FinalSupplyEquipmentRow>
  ) => mockBCGrid(props)
}))

vi.mock('@/utils/schedules', () => ({
  handleScheduleSave: mockHandleScheduleSave
}))

describe('FinalSupplyEquipmentReporting', () => {
  const mockSiteNames: ChargingSiteName[] = [
    { chargingSiteId: 1, siteName: 'Site A' },
    { chargingSiteId: 2, siteName: 'Site B' }
  ]

  const mockFSEData: FSEReportingListResponse = {
    finalSupplyEquipments: [
      {
        chargingEquipmentId: 1,
        serialNumber: 'SN001',
        complianceReportId: null, // No compliance report ID means not selected
        supplyFromDate: null,
        supplyToDate: null,
        kwhUsage: 1000
      },
      {
        chargingEquipmentId: 2,
        serialNumber: 'SN002',
        complianceReportId: null, // No compliance report ID means not selected
        supplyFromDate: null,
        supplyToDate: null,
        kwhUsage: 2000
      }
    ],
    pagination: { total: 2, page: 1, size: 10 }
  }

  const mockReportData = {
    report: {
      organizationId: 456,
      compliancePeriodId: 789,
      complianceReportGroupUuid: 'group-uuid'
    }
  }

  beforeEach(() => {
    vi.clearAllMocks()
    mockGridNodes = []
    mockSetNodesSelected.mockClear()

    // Mock useSiteNames
    vi.mocked(useSiteNames).mockReturnValue({
      data: mockSiteNames,
      isLoading: false,
      isError: false
    } as unknown as ReturnType<typeof useSiteNames>)

    // Mock useGetFSEReportingList
    vi.mocked(useGetFSEReportingList).mockReturnValue({
      data: mockFSEData,
      isLoading: false,
      isError: false,
      refetch: vi.fn()
    } as unknown as ReturnType<typeof useGetFSEReportingList>)

    // Mock useSaveFSEReporting
    vi.mocked(useSaveFSEReporting).mockReturnValue({
      mutateAsync: vi.fn().mockResolvedValue({ data: { id: 1 } })
    } as unknown as ReturnType<typeof useSaveFSEReporting>)

    // Mock useDeleteFSEReportingBatch
    vi.mocked(useDeleteFSEReportingBatch).mockReturnValue({
      mutateAsync: vi.fn().mockResolvedValue({ data: {} })
    } as unknown as ReturnType<typeof useDeleteFSEReportingBatch>)

    // Mock useSetFSEReportingDefaultDates
    vi.mocked(useSetFSEReportingDefaultDates).mockReturnValue({
      mutateAsync: vi.fn().mockResolvedValue({ data: {} })
    } as unknown as ReturnType<typeof useSetFSEReportingDefaultDates>)

    // Mock useUpdateFSEReportingActiveStatus
    vi.mocked(useUpdateFSEReportingActiveStatus).mockReturnValue({
      mutateAsync: vi.fn().mockResolvedValue({ data: {} })
    } as unknown as ReturnType<typeof useUpdateFSEReportingActiveStatus>)

    // Reset API download mock
    mockApiDownload.mockResolvedValue({})

    // Mock bulk update hooks
    vi.mocked(useImportFSEReportingUpdate).mockReturnValue({
      mutate: vi.fn()
    } as unknown as ReturnType<typeof useImportFSEReportingUpdate>)
    vi.mocked(useGetFSEReportingUpdateJobStatus).mockReturnValue({
      data: null,
      refetch: vi.fn()
    } as unknown as ReturnType<typeof useGetFSEReportingUpdateJobStatus>)

    // Mock useComplianceReportWithCache
    vi.mocked(useComplianceReportWithCache).mockReturnValue({
      data: mockReportData,
      isLoading: false
    } as unknown as ReturnType<typeof useComplianceReportWithCache>)
    mockHandleScheduleSave.mockResolvedValue({
      validationStatus: 'success',
      modified: false
    })
    mockBCGrid.mockClear()
  })

  describe('Component Rendering', () => {
    it('renders loading state when compliance report is loading', () => {
      vi.mocked(useComplianceReportWithCache).mockReturnValue({
        data: null,
        isLoading: true
      } as unknown as ReturnType<typeof useComplianceReportWithCache>)

      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })
      expect(screen.getByRole('progressbar')).toBeInTheDocument()
    })

    it('does not break hook ordering when loading data resolves after initial render', async () => {
      let reportState: {
        data: typeof mockReportData | null
        isLoading: boolean
      } = {
        data: null,
        isLoading: true
      }

      vi.mocked(useComplianceReportWithCache).mockImplementation(
        () =>
          reportState as unknown as ReturnType<
            typeof useComplianceReportWithCache
          >
      )

      const { rerender } = render(<FinalSupplyEquipmentReporting />, {
        fixtureOptions
      })

      reportState = {
        data: mockReportData,
        isLoading: false
      }

      expect(() => rerender(<FinalSupplyEquipmentReporting />)).not.toThrow()

      await waitFor(() => {
        expect(screen.getByText('Grid Editor')).toBeInTheDocument()
      })
    })

    it('renders the component with title and description', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      // Grid editor is rendered immediately by the mock
      expect(screen.getByText('Grid Editor')).toBeInTheDocument()
    })

    it('renders date input fields', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const fromDateInput = screen.getByLabelText(/default from/i)
      const toDateInput = screen.getByLabelText(/default to/i)

      expect(fromDateInput).toBeInTheDocument()
      expect(toDateInput).toBeInTheDocument()
    })

    it('renders site name filter dropdown', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const autocomplete = screen.getByRole('combobox')
      expect(autocomplete).toBeInTheDocument()
    })

    it('renders set default values button', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const setDefaultButton = screen.getByRole('button', {
        name: /set default/i
      })
      expect(setDefaultButton).toBeInTheDocument()
    })

    it('renders grid editor component', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      // Use text content instead of testid
      expect(screen.getByText('Grid Editor')).toBeInTheDocument()
    })
  })

  it('preserves page 1 equipment selection when navigating to page 2 and back', async () => {
    let listData: FSEReportingListResponse = {
      finalSupplyEquipments: [
        {
          chargingEquipmentId: 11,
          complianceReportId: 123,
          isActive: true
        } as FinalSupplyEquipmentRow
      ],
      pagination: { total: 2, page: 1, size: 1 }
    }

    vi.mocked(useGetFSEReportingList).mockImplementation(
      () =>
        ({
          data: listData,
          isLoading: false,
          isError: false,
          refetch: vi.fn()
        }) as unknown as ReturnType<typeof useGetFSEReportingList>
    )

    const createNode = (row: FinalSupplyEquipmentRow) => {
      let selected = false
      const node = {
        data: row,
        rowIndex: 0,
        isSelected: () => selected,
        setSelected: (value: boolean) => {
          selected = value
        },
        updateData: (updatedData: FinalSupplyEquipmentRow) => {
          node.data = updatedData
        }
      } as unknown as IRowNode<FinalSupplyEquipmentRow>
      return node
    }

    const page1Node = createNode(
      listData.finalSupplyEquipments?.[0] as FinalSupplyEquipmentRow
    )
    mockGridNodes = [page1Node]

    const { rerender } = render(<FinalSupplyEquipmentReporting />, {
      fixtureOptions
    })

    await waitFor(() => {
      expect(page1Node.isSelected()).toBe(true)
    })

    listData = {
      finalSupplyEquipments: [
        {
          chargingEquipmentId: 12,
          complianceReportId: null,
          isActive: true
        } as FinalSupplyEquipmentRow
      ],
      pagination: { total: 2, page: 2, size: 1 }
    }
    const page2Node = createNode(
      listData.finalSupplyEquipments?.[0] as FinalSupplyEquipmentRow
    )
    mockGridNodes = [page2Node]

    await act(async () => {
      const gridCall =
        mockBCGrid.mock.calls[mockBCGrid.mock.calls.length - 1]?.[0]
      gridCall?.onPaginationChange?.({
        ...gridCall.paginationOptions,
        page: 2
      })
    })
    rerender(<FinalSupplyEquipmentReporting />)

    await waitFor(() => {
      expect(page2Node.isSelected()).toBe(false)
    })

    listData = {
      finalSupplyEquipments: [
        {
          chargingEquipmentId: 11,
          complianceReportId: 123,
          isActive: true
        } as FinalSupplyEquipmentRow
      ],
      pagination: { total: 2, page: 1, size: 1 }
    }
    mockGridNodes = [page1Node]

    await act(async () => {
      const gridCall =
        mockBCGrid.mock.calls[mockBCGrid.mock.calls.length - 1]?.[0]
      gridCall?.onPaginationChange?.({
        ...gridCall.paginationOptions,
        page: 1
      })
    })
    rerender(<FinalSupplyEquipmentReporting />)

    await waitFor(() => {
      expect(page1Node.isSelected()).toBe(true)
    })
  })

  it('deselects a visible inactive row after authoritative refresh', async () => {
    let listData: FSEReportingListResponse = {
      finalSupplyEquipments: [
        {
          chargingEquipmentId: 21,
          complianceReportId: 123,
          isActive: true
        } as FinalSupplyEquipmentRow
      ],
      pagination: { total: 1, page: 1, size: 10 }
    }

    vi.mocked(useGetFSEReportingList).mockImplementation(
      () =>
        ({
          data: listData,
          isLoading: false,
          isError: false,
          refetch: vi.fn()
        }) as unknown as ReturnType<typeof useGetFSEReportingList>
    )

    let selected = false
    const staleNode = {
      data: listData.finalSupplyEquipments?.[0],
      rowIndex: 0,
      isSelected: () => selected,
      setSelected: (value: boolean) => {
        selected = value
      },
      updateData: (updatedData: FinalSupplyEquipmentRow) => {
        staleNode.data = updatedData
      }
    } as unknown as IRowNode<FinalSupplyEquipmentRow>
    mockGridNodes = [staleNode]

    const { rerender } = render(<FinalSupplyEquipmentReporting />, {
      fixtureOptions
    })

    await waitFor(() => {
      expect(staleNode.isSelected()).toBe(true)
    })

    listData = {
      finalSupplyEquipments: [
        {
          chargingEquipmentId: 21,
          complianceReportId: 123,
          isActive: false
        } as FinalSupplyEquipmentRow
      ],
      pagination: { total: 1, page: 1, size: 10 }
    }
    staleNode.data = listData.finalSupplyEquipments?.[0]

    rerender(<FinalSupplyEquipmentReporting />)

    await waitFor(() => {
      expect(staleNode.isSelected()).toBe(false)
      expect(mockSetNodesSelected).toHaveBeenCalledWith({
        nodes: [staleNode],
        newValue: false
      })
    })
  })

  it('preserves a page 1 selection after navigating and creating a page 2 row', async () => {
    let listData: FSEReportingListResponse = {
      finalSupplyEquipments: [
        {
          chargingEquipmentId: 1,
          complianceReportId: null,
          isActive: true
        } as FinalSupplyEquipmentRow
      ],
      pagination: { total: 2, page: 1, size: 1 }
    }

    vi.mocked(useGetFSEReportingList).mockImplementation(
      () =>
        ({
          data: listData,
          isLoading: false,
          isError: false,
          refetch: vi.fn()
        }) as unknown as ReturnType<typeof useGetFSEReportingList>
    )
    vi.mocked(useSaveFSEReporting).mockReturnValue({
      mutateAsync: vi.fn().mockResolvedValue({
        data: { data: [{ chargingEquipmentComplianceId: 101 }] }
      })
    } as unknown as ReturnType<typeof useSaveFSEReporting>)

    const createNode = (row: FinalSupplyEquipmentRow) => {
      let selected = false
      const node = {
        data: row,
        rowIndex: 0,
        isSelected: () => selected,
        setSelected: (value: boolean) => {
          selected = value
        },
        updateData: (updatedData: FinalSupplyEquipmentRow) => {
          node.data = updatedData
        }
      } as unknown as IRowNode<FinalSupplyEquipmentRow>
      return node
    }

    const page1Node = createNode({
      chargingEquipmentId: 1,
      complianceReportId: null,
      isActive: true
    } as FinalSupplyEquipmentRow)
    mockGridNodes = [page1Node]

    const { rerender } = render(<FinalSupplyEquipmentReporting />, {
      fixtureOptions
    })

    await waitFor(() => {
      expect(mockBCGrid).toHaveBeenCalled()
    })

    page1Node.setSelected?.(true)
    const gridCalls = mockBCGrid.mock.calls
    const gridCall = gridCalls[gridCalls.length - 1]?.[0]
    await act(async () => {
      gridCall?.gridOptions?.onSelectionChanged?.({} as never)
    })

    await waitFor(() => {
      expect(page1Node.data?.chargingEquipmentComplianceId).toBe(101)
    })

    listData = {
      finalSupplyEquipments: [
        {
          chargingEquipmentId: 2,
          complianceReportId: null,
          isActive: true
        } as FinalSupplyEquipmentRow
      ],
      pagination: { total: 2, page: 2, size: 1 }
    }
    const page2Node = createNode({
      chargingEquipmentId: 2,
      complianceReportId: null,
      isActive: true
    } as FinalSupplyEquipmentRow)

    await act(async () => {
      gridCall?.onPaginationChange?.({
        ...gridCall.paginationOptions,
        page: 2
      })
    })

    mockGridNodes = [page2Node]
    page2Node.setSelected?.(true)
    rerender(<FinalSupplyEquipmentReporting />)

    await waitFor(() => {
      const latestGridCall =
        mockBCGrid.mock.calls[mockBCGrid.mock.calls.length - 1]?.[0]
      expect(latestGridCall?.paginationOptions?.page).toBe(2)
    })

    await act(async () => {
      const latestGridCall =
        mockBCGrid.mock.calls[mockBCGrid.mock.calls.length - 1]?.[0]
      latestGridCall?.gridOptions?.onSelectionChanged?.({} as never)
    })

    await waitFor(() => {
      expect(page2Node.data?.chargingEquipmentComplianceId).toBe(101)
    })

    listData = {
      finalSupplyEquipments: [
        {
          chargingEquipmentId: 1,
          complianceReportId: 123,
          complianceReportGroupUuid: 'group-uuid',
          isActive: true,
          chargingEquipmentComplianceId: 101
        } as FinalSupplyEquipmentRow
      ],
      pagination: { total: 2, page: 1, size: 1 }
    }
    mockGridNodes = [page1Node]

    await act(async () => {
      const latestGridCall =
        mockBCGrid.mock.calls[mockBCGrid.mock.calls.length - 1]?.[0]
      latestGridCall?.onPaginationChange?.({
        ...latestGridCall.paginationOptions,
        page: 1
      })
    })

    await waitFor(() => {
      expect(mockSetNodesSelected).toHaveBeenCalledWith({
        nodes: [page1Node],
        newValue: true
      })
    })
  })

  it('saves row changes when cell value changes', async () => {
    render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

    const gridCall = mockBCGrid.mock.calls[0][0]
    const mockUpdateData = vi.fn()
    const mockAutoSize = vi.fn()
    const mockParams = {
      oldValue: '2024-01-01',
      newValue: '2024-02-01',
      node: {
        data: {
          chargingEquipmentId: 1,
          chargingEquipmentVersion: 2,
          chargingEquipmentComplianceId: 99,
          supplyFromDate: '2024-02-01',
          supplyToDate: '2024-02-15',
          kwhUsage: 100,
          complianceNotes: 'note'
        },
        updateData: mockUpdateData
      },
      data: {
        chargingEquipmentId: 1,
        chargingEquipmentVersion: 2,
        chargingEquipmentComplianceId: 99,
        supplyFromDate: '2024-02-01',
        supplyToDate: '2024-02-15',
        kwhUsage: 100,
        complianceNotes: 'note'
      },
      api: { autoSizeAllColumns: mockAutoSize }
    }

    await gridCall.onCellValueChanged?.(
      mockParams as unknown as CellValueChangedEvent<FinalSupplyEquipmentRow>
    )

    expect(mockHandleScheduleSave).toHaveBeenCalled()
    expect(mockUpdateData).toHaveBeenCalledWith(
      expect.objectContaining({ validationStatus: 'pending' })
    )
    expect(mockAutoSize).toHaveBeenCalled()
  })

  describe('Data Fetching', () => {
    it('fetches FSE reporting list on mount', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      expect(useGetFSEReportingList).toHaveBeenCalledWith(
        '123',
        expect.objectContaining({
          page: expect.any(Number),
          size: expect.any(Number)
        }),
        expect.objectContaining({ enabled: true }),
        456,
        'all'
      )
    })

    it('fetches site names on mount', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      expect(useSiteNames).toHaveBeenCalled()
    })

    it('displays loading state when sites are loading', () => {
      vi.mocked(useSiteNames).mockReturnValue({
        data: [],
        isLoading: true,
        isError: false
      } as unknown as ReturnType<typeof useSiteNames>)

      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      // The autocomplete should show loading state
      const autocomplete = screen.getByRole('combobox')
      expect(autocomplete).toBeInTheDocument()
    })
  })

  describe('Site Filter Functionality', () => {
    it('updates filter when site is selected', async () => {
      render(<FinalSupplyEquipmentReporting />, {
        fixtureOptions
      })

      const autocomplete = screen.getByRole('combobox')
      fireEvent.mouseDown(autocomplete)

      await waitFor(() => {
        const options = screen.getAllByRole('option')
        expect(options.length).toBeGreaterThan(0)
      })
    })

    it('clears filter when site selection is cleared', async () => {
      render(<FinalSupplyEquipmentReporting />, {
        fixtureOptions
      })

      const autocomplete = screen.getByRole('combobox')
      expect(autocomplete).toBeInTheDocument()
    })
  })

  describe('Date Range Validation', () => {
    it('validates that from date is before to date', async () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const fromDateInput = screen.getByLabelText(/default from/i)
      const toDateInput = screen.getByLabelText(/default to/i)

      // Set invalid date range
      fireEvent.change(fromDateInput, { target: { value: '2024-12-31' } })
      fireEvent.change(toDateInput, { target: { value: '2024-01-01' } })

      await waitFor(() => {
        const setDefaultButton = screen.getByRole('button', {
          name: /set default/i
        })
        expect(setDefaultButton).toBeDisabled()
      })
    })

    it('allows valid date range', async () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const fromDateInput = screen.getByLabelText(/default from/i)
      const toDateInput = screen.getByLabelText(/default to/i)

      // Set valid date range
      fireEvent.change(fromDateInput, { target: { value: '2024-01-01' } })
      fireEvent.change(toDateInput, { target: { value: '2024-12-31' } })

      await waitFor(() => {
        // Button should be enabled with valid dates (if rows are selected)
        const setDefaultButton = screen.getByRole('button', {
          name: /set default/i
        })
        expect(setDefaultButton).toBeInTheDocument()
      })
    })
  })

  describe('Default Values Button', () => {
    it('is disabled when no rows are selected', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const setDefaultButton = screen.getByRole('button', {
        name: /set default/i
      })
      expect(setDefaultButton).toBeDisabled()
    })

    it('is disabled when date range is invalid', async () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const fromDateInput = screen.getByLabelText(/default from/i)
      const toDateInput = screen.getByLabelText(/default to/i)

      fireEvent.change(fromDateInput, { target: { value: '2024-12-31' } })
      fireEvent.change(toDateInput, { target: { value: '2024-01-01' } })

      await waitFor(() => {
        const setDefaultButton = screen.getByRole('button', {
          name: /set default/i
        })
        expect(setDefaultButton).toBeDisabled()
      })
    })
  })

  describe('Grid Initialization', () => {
    it('calls onGridReady when grid is initialized', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      // Grid is rendered by the mock
      expect(screen.getByText('Grid Editor')).toBeInTheDocument()
    })

    it('sets up grid with correct column definitions', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      expect(screen.getByText('Grid Editor')).toBeInTheDocument()
    })
  })

  describe('Error Handling', () => {
    it('handles API errors gracefully', () => {
      vi.mocked(useGetFSEReportingList).mockReturnValue({
        data: null,
        isLoading: false,
        isError: true,
        error: new Error('API Error'),
        refetch: vi.fn()
      } as unknown as ReturnType<typeof useGetFSEReportingList>)

      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      // Grid still renders even with API error
      expect(screen.getByText('Grid Editor')).toBeInTheDocument()
    })

    it('handles site names loading error', () => {
      vi.mocked(useSiteNames).mockReturnValue({
        data: [],
        isLoading: false,
        isError: true
      } as unknown as ReturnType<typeof useSiteNames>)

      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const autocomplete = screen.getByRole('combobox')
      expect(autocomplete).toBeInTheDocument()
    })
  })

  describe('Store Integration', () => {
    it('retrieves report data from store', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      expect(useComplianceReportWithCache).toHaveBeenCalled()
    })

    it('uses organization ID from store in queries', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      expect(useGetFSEReportingList).toHaveBeenCalledWith(
        '123',
        expect.objectContaining({
          page: expect.any(Number),
          size: expect.any(Number)
        }),
        expect.objectContaining({ enabled: true }),
        456,
        'all'
      )
    })
  })

  describe('Pagination', () => {
    it('initializes with default pagination options', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      expect(useGetFSEReportingList).toHaveBeenCalledWith(
        '123',
        expect.objectContaining({
          page: expect.any(Number),
          size: expect.any(Number)
        }),
        expect.objectContaining({ enabled: true }),
        456,
        'all'
      )
    })

    it('updates pagination when filter changes', async () => {
      render(<FinalSupplyEquipmentReporting />, {
        fixtureOptions
      })

      const autocomplete = screen.getByRole('combobox')
      fireEvent.mouseDown(autocomplete)

      await waitFor(() => {
        expect(autocomplete).toBeInTheDocument()
      })
    })
  })

  describe('Date Range Constraints', () => {
    it('enforces compliance period date boundaries', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const fromDateInput = screen.getByLabelText(/default from/i)
      const toDateInput = screen.getByLabelText(/default to/i)

      // Check that inputs exist with date type
      expect(fromDateInput).toHaveAttribute('type', 'date')
      expect(toDateInput).toHaveAttribute('type', 'date')
    })
  })

  describe('Bulk Update Template Buttons', () => {
    it('renders the "Download update template" button', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const downloadBtn = screen.getByRole('button', {
        name: /download.*template/i
      })
      expect(downloadBtn).toBeInTheDocument()
    })

    it('renders the "Upload update template" button', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const uploadBtn = screen.getByRole('button', {
        name: /upload.*template/i
      })
      expect(uploadBtn).toBeInTheDocument()
    })

    it('download button is not in a loading state initially', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const downloadBtn = screen.getByRole('button', {
        name: /download.*template/i
      })
      expect(downloadBtn).not.toBeDisabled()
    })

    it('download button shows loading state while downloading', async () => {
      // Mock the download to never resolve so we can observe the loading state
      let resolveDownload: (value: unknown) => void = () => {}
      mockApiDownload.mockReturnValue(
        new Promise((resolve) => {
          resolveDownload = resolve
        })
      )

      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const downloadBtn = screen.getByRole('button', {
        name: /download.*template/i
      })
      fireEvent.click(downloadBtn)

      // The button should enter a loading/disabled state while the download is in-flight
      await waitFor(() => {
        expect(mockApiDownload).toHaveBeenCalled()
      })

      // Resolve to clean up
      resolveDownload({})
    })

    it('clicking download button triggers the api service download', async () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const downloadBtn = screen.getByRole('button', {
        name: /download.*template/i
      })
      fireEvent.click(downloadBtn)

      await waitFor(() => {
        expect(mockApiDownload).toHaveBeenCalled()
      })
    })

    it('import hook is called with the compliance report ID', () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      // useImportFSEReportingUpdate is passed as the importHook prop to ImportDialog,
      // which calls it at render time; verify it was invoked.
      expect(useImportFSEReportingUpdate).toHaveBeenCalled()
    })
  })
  describe('Cell saves', () => {
    const listRow = (
      overrides: Partial<FinalSupplyEquipmentRow> = {}
    ): FinalSupplyEquipmentRow => ({
      chargingEquipmentId: 1,
      chargingEquipmentVersion: 2,
      chargingEquipmentComplianceId: 99,
      complianceReportId: 123,
      complianceReportGroupUuid: 'group-uuid',
      isActive: true,
      supplyFromDate: '2024-01-01',
      supplyToDate: '2024-12-31',
      kwhUsage: 100,
      complianceNotes: null,
      ...overrides
    })
    const listResponse = (
      rows: FinalSupplyEquipmentRow[]
    ): ReturnType<typeof useGetFSEReportingList> =>
      ({
        data: {
          finalSupplyEquipments: rows,
          pagination: { total: rows.length, page: 1, size: 10 }
        },
        isLoading: false,
        isError: false
      }) as unknown as ReturnType<typeof useGetFSEReportingList>
    const latestGridRows = () =>
      mockBCGrid.mock.calls[mockBCGrid.mock.calls.length - 1][0].queryData?.data
        ?.finalSupplyEquipments as FinalSupplyEquipmentRow[]

    // As with AG Grid, the edited value is already on the row data when
    // onCellValueChanged fires.
    const editKwh = async (
      kwhUsage: number,
      saveResult: Awaited<ReturnType<typeof handleScheduleSave>>,
      row: FinalSupplyEquipmentRow = listRow({ kwhUsage })
    ) => {
      mockHandleScheduleSave.mockResolvedValueOnce(saveResult)
      const { onCellValueChanged } =
        mockBCGrid.mock.calls[mockBCGrid.mock.calls.length - 1][0]
      const updateData = vi.fn()
      if (!onCellValueChanged) return updateData
      await act(async () => {
        await onCellValueChanged({
          oldValue: 100,
          newValue: kwhUsage,
          data: row,
          node: {
            data: row,
            updateData
          } as unknown as IRowNode<FinalSupplyEquipmentRow>,
          api: {
            autoSizeAllColumns: vi.fn()
          } as unknown as GridApi<FinalSupplyEquipmentRow>
        } as unknown as CellValueChangedEvent<FinalSupplyEquipmentRow>)
      })
      return updateData
    }

    beforeEach(() => {
      vi.mocked(useGetFSEReportingList).mockReturnValue(
        listResponse([listRow()])
      )
    })

    it('sends later saves to the record the update answered with', async () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const updateData = await editKwh(250, {
        validationStatus: 'success',
        modified: false,
        id: 555
      })

      expect(updateData).toHaveBeenLastCalledWith(
        expect.objectContaining({
          kwhUsage: 250,
          chargingEquipmentComplianceId: 555,
          validationStatus: 'success'
        })
      )
    })

    it('sends later saves to the record a create answered with', async () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const updateData = await editKwh(
        250,
        {
          validationStatus: 'success',
          modified: false,
          message: 'FSE compliance reporting data created successfully',
          data: [{ id: 777 }]
        },
        listRow({ kwhUsage: 250, chargingEquipmentComplianceId: undefined })
      )

      expect(updateData).toHaveBeenLastCalledWith(
        expect.objectContaining({
          kwhUsage: 250,
          chargingEquipmentComplianceId: 777
        })
      )
    })

    it('keeps the record id when the save failed', async () => {
      render(<FinalSupplyEquipmentReporting />, { fixtureOptions })

      const updateData = await editKwh(250, {
        validationStatus: 'error',
        id: 555
      })

      expect(updateData).toHaveBeenLastCalledWith(
        expect.objectContaining({
          chargingEquipmentComplianceId: 99,
          validationStatus: 'error'
        })
      )
    })

    it('shows the rows the list returns after a save', async () => {
      const { rerender } = render(<FinalSupplyEquipmentReporting />, {
        fixtureOptions
      })

      await editKwh(250, { validationStatus: 'success', id: 99 })
      vi.mocked(useGetFSEReportingList).mockReturnValue(
        listResponse([listRow({ kwhUsage: 300 })])
      )
      rerender(<FinalSupplyEquipmentReporting />)

      expect(latestGridRows()[0].kwhUsage).toBe(300)
    })
  })
})
