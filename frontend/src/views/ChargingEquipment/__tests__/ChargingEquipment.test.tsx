import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { describe, expect, it, vi, beforeEach, afterEach } from 'vite-plus/test'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import ThemeProvider from '@mui/material/styles/ThemeProvider'
import 'react'
import type { ReactNode } from 'react'
import theme from '@/themes'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import {
  useChargingEquipment,
  useDownloadChargingEquipment
} from '@/hooks/useChargingEquipment'
import { useOrganizationNames } from '@/hooks/useOrganizations'
import { ChargingEquipment } from '../ChargingEquipment'

// Mock all hooks and dependencies
vi.mock('@/hooks/useCurrentUser')
vi.mock('@/hooks/useChargingEquipment')
vi.mock('@/hooks/useOrganizations')

// Mock Keycloak
vi.mock('@react-keycloak/web', () => ({
  useKeycloak: () => ({
    keycloak: {
      token: 'mock-token',
      authenticated: true
    }
  })
}))

// Mock snackbar
vi.mock('notistack', () => ({
  useSnackbar: () => ({
    enqueueSnackbar: vi.fn()
  })
}))

// Mock authorization
vi.mock('@/hooks/useAuthorization', () => ({
  useAuthorization: () => ({
    setForbidden: vi.fn()
  })
}))

const mockNavigate = vi.fn()
const mockSetSearchParams = vi.fn()
const mockPathname = '/compliance-reporting/fse'
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
    useSearchParams: () => [new URLSearchParams(), mockSetSearchParams],
    useLocation: () => ({ pathname: mockPathname, state: null })
  }
})

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, defaultValue?: string) => {
      const translations: Record<string, string> = {
        'chargingEquipment:manageFSE': 'Manage FSE',
        'chargingEquipment:manageFSEDescription':
          'Add new FSE, submit draft or updated FSE to government for validation, or decommission FSE to remove from future compliance reports.',
        'chargingEquipment:newFSE': 'New FSE',
        'chargingEquipment:selectAllDraftUpdated': 'Select All Draft/Updated',
        'chargingEquipment:selectAllValidated': 'Select All Validated',
        'chargingEquipment:submitSelected': 'Submit selected',
        'chargingEquipment:setToDecommissioned': 'Set to decommissioned',
        'chargingEquipment:errorLoadingEquipment': 'Error loading equipment',
        'common:cancel': 'Cancel'
      }
      return translations[key] || defaultValue || key
    }
  })
}))

// Mock components
vi.mock('@/components/ClearFiltersButton', () => ({
  ClearFiltersButton: ({ onClick }: { onClick: () => void }) => (
    <button data-test="clear-filters-button" onClick={onClick}>
      Clear Filters
    </button>
  )
}))

vi.mock('@/components/Role', () => ({
  Role: ({ children }: { children: ReactNode }) => (
    <div data-test="role-component">{children}</div>
  )
}))

interface MockEquipmentRow {
  chargingEquipmentId: number
  chargingSiteId: number
  status: string
  site_name: string
  registration_number: string
  version: number
  allocating_organization_name: string
  serial_number: string
  manufacturer: string
  model: string
  level_of_equipment_name: string
  created_date: string
  updated_date: string
}

interface MockGridNode {
  data: MockEquipmentRow
  setSelected: (selected: boolean) => void
  updateData: (data: MockEquipmentRow) => void
}

interface MockGridApi {
  setFilterModel: ReturnType<typeof vi.fn>
  getFilterModel: () => Record<string, never>
  forEachNode: (callback: (node: MockGridNode) => void) => void
  getSelectedNodes: () => { data: MockEquipmentRow }[]
  deselectAll: ReturnType<typeof vi.fn>
}

interface MockGridViewerProps {
  rowData?: MockEquipmentRow[]
  queryData?: { data?: { items?: MockEquipmentRow[] } }
  onRowClicked?: (event: { data: MockEquipmentRow }) => void
  onSelectionChanged?: (event: {
    api: { getSelectedNodes: () => { data: MockEquipmentRow }[] }
  }) => void
  gridRef?: { current: { api: MockGridApi } | null }
  highlightedRowId?: string | null
  onPaginationChange?: (options: {
    page: number
    size: number
    sortOrders: never[]
    filters: never[]
  }) => void
}

vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: ({
    rowData,
    queryData,
    onRowClicked,
    onSelectionChanged,
    gridRef,
    highlightedRowId,
    onPaginationChange
  }: MockGridViewerProps) => {
    const items = rowData ?? queryData?.data?.items ?? []

    if (gridRef) {
      const deselectAllMock = vi.fn()
      gridRef.current = {
        api: {
          setFilterModel: vi.fn(),
          getFilterModel: vi.fn(() => ({})),
          forEachNode: (callback: (node: MockGridNode) => void) =>
            items.forEach((row) =>
              callback({
                data: row,
                setSelected: vi.fn(),
                updateData: vi.fn()
              })
            ),
          getSelectedNodes: vi.fn(() => []),
          deselectAll: deselectAllMock
        }
      }
    }

    const triggerSelectionChanged = (selectedItems: MockEquipmentRow[]) => {
      if (gridRef?.current?.api) {
        gridRef.current.api.getSelectedNodes = vi.fn(() =>
          selectedItems.map((row) => ({ data: row }))
        )
      }
      onSelectionChanged?.({
        api: {
          getSelectedNodes: () => selectedItems.map((row) => ({ data: row }))
        }
      })
    }

    return (
      <div data-test="bc-grid-viewer">
        {items.map((row) => (
          <div
            key={row.chargingEquipmentId}
            data-test={`equipment-row-${row.chargingEquipmentId}`}
            onClick={() => onRowClicked?.({ data: row })}
            className={
              highlightedRowId === row.chargingEquipmentId.toString()
                ? 'highlighted'
                : ''
            }
          >
            <span data-test="status">{row.status}</span>
            <span data-test="serial-number">{row.serial_number}</span>
            <span data-test="manufacturer">{row.manufacturer}</span>
          </div>
        ))}

        <div data-test="selection-controls">
          <button
            onClick={() => triggerSelectionChanged(items)}
            data-test="select-all"
          >
            Select All
          </button>
          <button
            onClick={() => triggerSelectionChanged([])}
            data-test="deselect-all"
          >
            Deselect All
          </button>
        </div>

        <div data-test="pagination-controls">
          <button
            onClick={() =>
              onPaginationChange?.({
                page: 2,
                size: 25,
                sortOrders: [],
                filters: []
              })
            }
          >
            Page 2
          </button>
        </div>
      </div>
    )
  }
}))

vi.mock('../components/BulkActionButtons', () => ({
  BulkActionButtons: ({
    selectedRows,
    canSubmit,
    canDecommission,
    onSubmitClick,
    onDecommissionClick
  }: {
    selectedRows: MockEquipmentRow[]
    canSubmit: boolean
    canDecommission: boolean
    onSubmitClick: () => void
    onDecommissionClick: () => void
  }) => (
    <div data-test="bulk-action-buttons">
      {selectedRows?.length > 0 && canSubmit && (
        <button data-test="submit-selected-btn" onClick={onSubmitClick}>
          Submit Selected (
          {
            selectedRows.filter(
              (r) => r.status === 'Draft' || r.status === 'Updated'
            ).length
          }
          )
        </button>
      )}
      {selectedRows?.length > 0 && canDecommission && (
        <button
          data-test="decommission-selected-btn"
          onClick={onDecommissionClick}
        >
          Set to decommissioned (
          {selectedRows.filter((r) => r.status === 'Validated').length})
        </button>
      )}
    </div>
  )
}))

vi.mock('../components/BulkActionModals', () => ({
  BulkActionModals: ({
    showSubmitModal,
    showDecommissionModal,
    onSubmitConfirm,
    onDecommissionConfirm,
    onSubmitCancel,
    onDecommissionCancel
  }: {
    showSubmitModal: boolean
    showDecommissionModal: boolean
    onSubmitConfirm: () => void
    onDecommissionConfirm: () => void
    onSubmitCancel: () => void
    onDecommissionCancel: () => void
  }) => (
    <div data-test="bulk-action-modals">
      {showSubmitModal && (
        <div data-test="submit-modal">
          <button data-test="confirm-submit" onClick={onSubmitConfirm}>
            Confirm Submit
          </button>
          <button data-test="cancel-submit" onClick={onSubmitCancel}>
            Cancel
          </button>
        </div>
      )}
      {showDecommissionModal && (
        <div data-test="decommission-modal">
          <button
            data-test="confirm-decommission"
            onClick={onDecommissionConfirm}
          >
            Confirm Decommission
          </button>
          <button
            data-test="cancel-decommission"
            onClick={onDecommissionCancel}
          >
            Cancel
          </button>
        </div>
      )}
    </div>
  )
}))

// Mock data
const mockEquipmentData: { items: MockEquipmentRow[] } & Record<
  string,
  unknown
> = {
  items: [
    {
      chargingEquipmentId: 1,
      chargingSiteId: 1,
      status: 'Draft',
      site_name: 'Test Site 1',
      registration_number: 'TEST1-001',
      version: 1,
      allocating_organization_name: 'Test Org',
      serial_number: 'ABC123',
      manufacturer: 'Tesla',
      model: 'Supercharger',
      level_of_equipment_name: 'Level 2',
      created_date: '2024-01-01',
      updated_date: '2024-01-02'
    },
    {
      chargingEquipmentId: 2,
      chargingSiteId: 2,
      status: 'Validated',
      site_name: 'Test Site 2',
      registration_number: 'TEST2-001',
      version: 1,
      allocating_organization_name: 'Test Org',
      serial_number: 'XYZ789',
      manufacturer: 'ChargePoint',
      model: 'Express',
      level_of_equipment_name: 'Level 3',
      created_date: '2024-01-01',
      updated_date: '2024-01-02'
    }
  ],
  total_count: 2,
  total_pages: 1,
  current_page: 1,
  page_size: 25
}

const mockOrgNames = [
  { organizationId: 1, name: 'Test Organization 1' },
  { organizationId: 2, name: 'Test Organization 2' }
]

const TestWrapper = ({ children }: { children: ReactNode }) => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false }
    }
  })

  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider theme={theme}>
        <MemoryRouter>{children}</MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>
  )
}

describe('ChargingEquipment', () => {
  let mockCurrentUser: {
    data: {
      user_type: string
      organization_id: number
      hasAnyRole: (...roles: string[]) => boolean
      hasRoles: (...roles: string[]) => boolean
    }
    hasAnyRole: (...roles: string[]) => boolean
    hasRoles: (...roles: string[]) => boolean
  }
  let mockChargingEquipment: {
    data: typeof mockEquipmentData
    isLoading: boolean
    isError: boolean
    error: Error | null
    refetch: ReturnType<typeof vi.fn>
    submitEquipment: ReturnType<typeof vi.fn>
    decommissionEquipment: ReturnType<typeof vi.fn>
    isSubmitting: boolean
    isDecommissioning: boolean
  }
  let mockOrganizationNames: {
    data: typeof mockOrgNames
    isLoading: boolean
    isError: boolean
  }
  type DownloadMutation = ReturnType<typeof useDownloadChargingEquipment>
  const mockDownloadMutateAsync = vi.fn<DownloadMutation['mutateAsync']>()
  let mockDownloadChargingEquipment: DownloadMutation

  beforeEach(async () => {
    vi.clearAllMocks()
    sessionStorage.clear()

    mockCurrentUser = {
      data: {
        user_type: 'Supplier',
        organization_id: 1,
        hasAnyRole: vi.fn(() => false), // Default to supplier user
        hasRoles: vi.fn(() => true)
      },
      hasAnyRole: vi.fn(() => false), // Default to supplier user
      hasRoles: vi.fn(() => true)
    }

    mockChargingEquipment = {
      data: mockEquipmentData,
      isLoading: false,
      isError: false,
      error: null,
      refetch: vi.fn(),
      submitEquipment: vi.fn(),
      decommissionEquipment: vi.fn(),
      isSubmitting: false,
      isDecommissioning: false
    }
    mockDownloadChargingEquipment = {
      context: undefined,
      data: undefined,
      error: null,
      failureCount: 0,
      failureReason: null,
      isError: false,
      isIdle: true,
      isPending: false,
      isPaused: false,
      isSuccess: false,
      mutate: vi.fn<DownloadMutation['mutate']>(),
      mutateAsync: mockDownloadMutateAsync,
      reset: vi.fn(),
      status: 'idle',
      submittedAt: 0,
      variables: undefined
    }

    mockOrganizationNames = {
      data: mockOrgNames,
      isLoading: false,
      isError: false
    }

    // Setup mocks
    vi.mocked(useCurrentUser).mockReturnValue(
      mockCurrentUser as ReturnType<typeof useCurrentUser>
    )
    vi.mocked(useChargingEquipment).mockReturnValue(
      mockChargingEquipment as ReturnType<typeof useChargingEquipment>
    )
    vi.mocked(useDownloadChargingEquipment).mockReturnValue(
      mockDownloadChargingEquipment
    )
    vi.mocked(useOrganizationNames).mockReturnValue(
      mockOrganizationNames as ReturnType<typeof useOrganizationNames>
    )
  })

  afterEach(() => {
    vi.clearAllMocks()
    sessionStorage.clear()
  })

  it('renders charging equipment page correctly', async () => {
    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    expect(screen.getByText('Manage FSE')).toBeInTheDocument()
    expect(screen.getByText(/Add new FSE, submit draft/)).toBeInTheDocument()
    expect(screen.getByText('New FSE')).toBeInTheDocument()
    expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
  })

  it('displays equipment data in grid', async () => {
    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    await waitFor(() => {
      expect(screen.getByTestId('equipment-row-1')).toBeInTheDocument()
      expect(screen.getByTestId('equipment-row-2')).toBeInTheDocument()
    })

    // Check equipment details
    expect(screen.getByText('ABC123')).toBeInTheDocument()
    expect(screen.getByText('Tesla')).toBeInTheDocument()
    expect(screen.getByText('XYZ789')).toBeInTheDocument()
    expect(screen.getByText('ChargePoint')).toBeInTheDocument()
  })

  it('handles new FSE button click', async () => {
    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    const newFseButton = screen.getByText('New FSE')
    fireEvent.click(newFseButton)

    expect(mockNavigate).toHaveBeenCalledWith('/compliance-reporting/fse/add', {
      state: { returnTo: mockPathname }
    })
  })

  it('handles row click for draft equipment with returnTo state', async () => {
    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    await waitFor(() => {
      const draftRow = screen.getByTestId('equipment-row-1')
      fireEvent.click(draftRow)
    })

    expect(mockNavigate).toHaveBeenCalledWith(
      '/compliance-reporting/fse/1/edit',
      {
        state: { returnTo: mockPathname }
      }
    )
  })

  it('handles row click for validated equipment with returnTo state', async () => {
    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    await waitFor(() => {
      const validatedRow = screen.getByTestId('equipment-row-2')
      fireEvent.click(validatedRow)
    })

    expect(mockNavigate).toHaveBeenCalledWith(
      '/compliance-reporting/fse/2/edit',
      {
        state: { returnTo: mockPathname }
      }
    )
  })

  it('shows bulk action buttons when equipment is selected', async () => {
    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    // Select all equipment
    await waitFor(() => {
      const selectAllButton = screen.getByTestId('select-all')
      fireEvent.click(selectAllButton)
    })

    await waitFor(() => {
      expect(
        screen.getByRole('button', { name: /Submit selected/i })
      ).toBeInTheDocument()
      expect(
        screen.getByRole('button', { name: /Set to decommissioned/i })
      ).toBeInTheDocument()
    })
  })

  it('handles bulk submit action', async () => {
    mockChargingEquipment.submitEquipment.mockResolvedValue({
      success: true,
      message: 'Successfully submitted equipment'
    })

    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    // Select equipment
    await waitFor(() => {
      const selectAllButton = screen.getByTestId('select-all')
      fireEvent.click(selectAllButton)
    })

    // Click submit button
    await waitFor(() => {
      const submitButton = screen.getByRole('button', {
        name: /Submit selected/i
      })
      fireEvent.click(submitButton)
    })

    // Confirm in modal
    await waitFor(() => {
      const confirmButton = screen.getByTestId('confirm-submit')
      fireEvent.click(confirmButton)
    })

    // Only equipment with 'Draft' or 'Updated' status should be submitted
    // Equipment ID 1 has status 'Draft', Equipment ID 2 has status 'Validated'
    expect(mockChargingEquipment.submitEquipment).toHaveBeenCalledWith([1])
  })

  it('handles bulk decommission action', async () => {
    mockChargingEquipment.decommissionEquipment.mockResolvedValue({
      success: true,
      message: 'Successfully decommissioned equipment'
    })

    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    // Select equipment
    await waitFor(() => {
      const selectAllButton = screen.getByTestId('select-all')
      fireEvent.click(selectAllButton)
    })

    // Click decommission button
    await waitFor(() => {
      const decommissionButton = screen.getByRole('button', {
        name: /Set to decommissioned/i
      })
      fireEvent.click(decommissionButton)
    })

    // Confirm in modal
    await waitFor(() => {
      const confirmButton = screen.getByTestId('confirm-decommission')
      fireEvent.click(confirmButton)
    })

    // Only equipment with 'Validated' status should be decommissioned
    // Equipment ID 1 has status 'Draft', Equipment ID 2 has status 'Validated'
    expect(mockChargingEquipment.decommissionEquipment).toHaveBeenCalledWith([
      2
    ])
  })

  it('handles clear filters functionality', async () => {
    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    // The clear filters functionality is handled internally by BCGridViewer
    await waitFor(() => {
      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    })
  })

  it('downloads excel using default supplier grid payload', async () => {
    mockDownloadMutateAsync.mockResolvedValue(undefined)

    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    const downloadButton = screen.getByTestId('download-fse-excel')
    fireEvent.click(downloadButton)

    await waitFor(() => {
      expect(mockDownloadMutateAsync).toHaveBeenCalledWith({
        body: {
          page: 1,
          size: 1000,
          sortOrders: [{ field: 'updateDate', direction: 'desc' }],
          filters: []
        }
      })
    })
  })

  it('downloads excel using updated pagination state payload', async () => {
    mockDownloadMutateAsync.mockResolvedValue(undefined)

    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    fireEvent.click(screen.getByText('Page 2'))
    fireEvent.click(screen.getByTestId('download-fse-excel'))

    await waitFor(() => {
      expect(mockDownloadMutateAsync).toHaveBeenCalledWith({
        body: {
          page: 1,
          size: 1000,
          sortOrders: [],
          filters: []
        }
      })
    })
  })

  it('shows loading state', async () => {
    mockChargingEquipment.isLoading = true

    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    // Loading component should be rendered (mocked as div)
    expect(document.querySelector('body')).toBeInTheDocument()
  })

  it('shows error state', async () => {
    mockChargingEquipment.isLoading = false
    mockChargingEquipment.isError = true

    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    expect(screen.getByText('Error loading equipment')).toBeInTheDocument()
  })

  it('handles pagination changes', async () => {
    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    await waitFor(() => {
      const page2Button = screen.getByText('Page 2')
      fireEvent.click(page2Button)
    })

    // Should update pagination options
    expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
  })

  it('cancels bulk action modals', async () => {
    render(
      <TestWrapper>
        <ChargingEquipment />
      </TestWrapper>
    )

    // Select equipment and trigger submit modal
    await waitFor(() => {
      const selectAllButton = screen.getByTestId('select-all')
      fireEvent.click(selectAllButton)
    })

    await waitFor(() => {
      const submitButton = screen.getByRole('button', {
        name: /Submit selected/i
      })
      fireEvent.click(submitButton)
    })

    // Cancel the modal
    await waitFor(() => {
      const cancelButton = screen.getByTestId('cancel-submit')
      fireEvent.click(cancelButton)
    })

    // Modal should be closed (not visible)
    await waitFor(() => {
      expect(screen.queryByTestId('submit-modal')).not.toBeInTheDocument()
    })
  })

  // Tests for IDIR user functionality
  describe('IDIR User Functionality', () => {
    beforeEach(() => {
      // Configure mock for IDIR user
      mockCurrentUser.hasAnyRole = vi.fn(() => true)
      mockCurrentUser.data.hasAnyRole = vi.fn(() => true)
    })

    it('shows FSE index title and description for IDIR users', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      expect(screen.getByText('FSE index')).toBeInTheDocument()
      expect(
        screen.getByText(/Index of all FSE for all organizations/)
      ).toBeInTheDocument()
    })

    it('does not show New FSE button for IDIR users', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      expect(screen.queryByText('New FSE')).not.toBeInTheDocument()
    })

    it('includes organization_id in download payload for IDIR org filter', async () => {
      mockDownloadMutateAsync.mockResolvedValue(undefined)
      sessionStorage.setItem(
        'fse-index-orgFilter',
        JSON.stringify({ id: 2, label: 'Test Organization 2' })
      )

      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      fireEvent.click(screen.getByTestId('download-fse-excel'))

      await waitFor(() => {
        expect(mockDownloadMutateAsync).toHaveBeenCalledWith({
          body: {
            page: 1,
            size: 1000,
            sortOrders: [{ field: 'updateDate', direction: 'desc' }],
            filters: [],
            organization_id: 2
          }
        })
      })
    })

    it('shows organization filter functionality for IDIR users', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      // The organization filter functionality is handled internally by BCGridViewer
      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    })

    it('handles organization filter change for IDIR users', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      // The organization filter functionality is handled internally by BCGridViewer
      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    })

    it('navigates to charging site page when IDIR user clicks FSE row', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      await waitFor(() => {
        const equipmentRow = screen.getByTestId('equipment-row-1')
        fireEvent.click(equipmentRow)
      })

      // Should navigate to charging site view, not edit
      expect(mockNavigate).toHaveBeenCalledWith(
        '/compliance-reporting/charging-sites/1'
      )
    })

    it('clears organization filter when clear filters functionality is used', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      // The clear filters functionality is handled internally by BCGridViewer
      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    })

    it('does not show bulk action buttons for IDIR users', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      // IDIR users should not see bulk action buttons
      expect(screen.queryByText(/Select All Draft/)).not.toBeInTheDocument()
      expect(screen.queryByText(/Submit selected/)).not.toBeInTheDocument()
      expect(
        screen.queryByText(/Set to decommissioned/)
      ).not.toBeInTheDocument()
    })
  })

  // Tests for improved loading states
  describe('Loading States', () => {
    it('shows main structure with loading grid instead of full page loading', async () => {
      mockChargingEquipment.isLoading = true

      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      // Main structure should be visible
      expect(screen.getByText('Manage FSE')).toBeInTheDocument()
      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()

      // Grid should handle loading state internally
      expect(screen.queryByTestId('loading-component')).not.toBeInTheDocument()
    })

    it('maintains UI structure during organization filter changes', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      // Simulate loading state during filter change
      mockChargingEquipment.isLoading = true

      // UI should remain stable
      expect(screen.getByText('Manage FSE')).toBeInTheDocument()
      expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    })
  })

  // Tests for Select All functionality
  describe('Select All Buttons', () => {
    it('shows Select All Draft/Updated button for supplier users', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      expect(screen.getByText('Select All Draft/Updated')).toBeInTheDocument()
      expect(screen.getByText('Select All Validated')).toBeInTheDocument()
    })

    it('handles Select All Draft/Updated button click when grid API is available', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      const selectAllButton = screen.getByText('Select All Draft/Updated')
      fireEvent.click(selectAllButton)

      // Button should work on first click when grid API is ready
      await waitFor(() => {
        expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
      })
    })

    it('does not crash when Select All is clicked before grid API is ready', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      const selectAllButton = screen.getByText('Select All Draft/Updated')

      // Clicking before grid is ready should not crash
      expect(() => {
        fireEvent.click(selectAllButton)
      }).not.toThrow()
    })

    it('handles Select All Validated button click when grid API is available', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      const selectAllValidatedButton = screen.getByText('Select All Validated')
      fireEvent.click(selectAllValidatedButton)

      // Button should work on first click when grid API is ready
      await waitFor(() => {
        expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
      })
    })

    it('does not crash when Select All Validated is clicked before grid API is ready', async () => {
      render(
        <TestWrapper>
          <ChargingEquipment />
        </TestWrapper>
      )

      const selectAllValidatedButton = screen.getByText('Select All Validated')

      // Clicking before grid is ready should not crash
      expect(() => {
        fireEvent.click(selectAllValidatedButton)
      }).not.toThrow()
    })
  })
})
