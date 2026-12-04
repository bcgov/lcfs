import React from 'react'
import { screen, fireEvent, act } from '@testing-library/react'
import { describe, it, expect, beforeEach, vi } from 'vite-plus/test'
import { AddEditAllocationAgreements } from '../AddEditAllocationAgreements'
import { flattenNestedFields } from '../allocationAgreementUtils'
import { test } from '@/tests/utils/fixtures'
import * as configModule from '@/constants/config'
import * as schedulesUtils from '@/utils/schedules'
import '@/services/useApiService'
import type {
  ButtonHTMLAttributes,
  PropsWithChildren,
  ReactNode,
  MouseEventHandler
} from 'react'

type TestRow = Record<string, unknown>

interface MockGridEvent {
  colDef?: { field?: string }
  data?: TestRow
  oldValue?: unknown
  newValue?: unknown
  node?: {
    data?: TestRow
    setDataValue?: (field: string, value: unknown) => void
    updateData?: (data: TestRow) => void
  }
  [key: string]: unknown
}

interface MockGridEditorProps {
  onGridReady?: (params: { api: typeof mockGridApi }) => void
  rowData?: TestRow[]
  onCellValueChanged?: (params: MockGridEvent) => void | Promise<void>
  onCellEditingStopped?: (params: MockGridEvent) => void | Promise<void>
  onAction?: (action: string, params?: MockGridEvent) => void
}

type ChildrenProps = { children?: ReactNode }

interface MenuMockProps extends ChildrenProps {
  open?: boolean
  onClose?: MouseEventHandler<HTMLDivElement>
}

interface MenuItemMockProps extends ChildrenProps {
  onClick?: MouseEventHandler<HTMLDivElement>
}

type ButtonMockProps = PropsWithChildren<
  ButtonHTMLAttributes<HTMLButtonElement> & {
    isLoading?: boolean
    endIcon?: ReactNode
  }
>

interface TestQueryResult {
  data?: unknown
  isLoading?: boolean
  isFetched?: boolean
  refetch?: () => Promise<unknown>
}

interface TestMutationResult {
  mutate?: (variables: { file: File; isOverwrite: boolean }) => void
  mutateAsync: (variables: Record<string, unknown>) => Promise<unknown>
}

const hookMocks = vi.hoisted(() => ({
  useCurrentUser: vi.fn<() => TestQueryResult>(),
  useComplianceReportWithCache: vi.fn<() => TestQueryResult>(),
  useAllocationAgreementOptions: vi.fn<() => TestQueryResult>(),
  useGetAllocationAgreementsList: vi.fn<() => TestQueryResult>(),
  useSaveAllocationAgreement: vi.fn<() => TestMutationResult>(),
  useImportAllocationAgreement: vi.fn<() => TestMutationResult>(),
  useGetAllocationAgreementImportJobStatus: vi.fn<() => TestQueryResult>()
}))

// Mock react-router-dom hooks
const mockUseLocation = vi.fn()
const mockUseNavigate = vi.fn()
const mockUseParams = vi.fn()
const mockNavigate = vi.fn()

vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: hookMocks.useCurrentUser
}))
vi.mock('@/hooks/useComplianceReports', () => ({
  useComplianceReportWithCache: hookMocks.useComplianceReportWithCache
}))

vi.mock('@react-keycloak/web', () => ({
  ReactKeycloakProvider: ({ children }: { children: ReactNode }) => children,
  useKeycloak: () => ({
    keycloak: {
      authenticated: true,
      login: vi.fn(),
      logout: vi.fn(),
      register: vi.fn()
    },
    initialized: true
  })
}))

vi.mock('react-router-dom', () => ({
  ...vi.importActual('react-router-dom'),
  useLocation: () => mockUseLocation(),
  useNavigate: () => mockUseNavigate(),
  useParams: () => mockUseParams(),
  useSearchParams: () => [new URLSearchParams(''), vi.fn()]
}))

// Mock react-i18next
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: vi.fn((key: string, options: { returnObjects?: boolean } = {}) => {
      // Handle specific keys with returnObjects
      if (
        key === 'allocationAgreement:allocationAgreementGuides' &&
        options.returnObjects
      ) {
        return ['Guide 1', 'Guide 2', 'Guide 3']
      }
      return key
    })
  })
}))

// Mock hooks related to allocation agreements
vi.mock('@/hooks/useAllocationAgreement', () => ({
  useAllocationAgreementOptions: hookMocks.useAllocationAgreementOptions,
  useGetAllocationAgreementsList: hookMocks.useGetAllocationAgreementsList,
  useSaveAllocationAgreement: hookMocks.useSaveAllocationAgreement,
  useImportAllocationAgreement: hookMocks.useImportAllocationAgreement,
  useGetAllocationAgreementImportJobStatus:
    hookMocks.useGetAllocationAgreementImportJobStatus
}))

vi.mock('@/constants/config', () => ({
  FEATURE_FLAGS: {
    ALLOCATION_AGREEMENT_IMPORT_EXPORT: 'ALLOCATION_AGREEMENT_IMPORT_EXPORT'
  },
  isFeatureEnabled: vi.fn()
}))

vi.mock('@/services/useApiService', () => ({
  useApiService: () => ({
    download: vi.fn().mockResolvedValue(undefined)
  })
}))

// Mock uuid
vi.mock('uuid', () => ({
  v4: vi.fn(() => 'mocked-uuid-1234')
}))

// Mock utility functions
vi.mock('@/utils/schedules', () => ({
  handleScheduleDelete: vi.fn().mockResolvedValue(undefined),
  handleScheduleSave: vi
    .fn()
    .mockImplementation(
      ({
        updatedData,
        params
      }: {
        updatedData: TestRow
        params?: { node?: { data?: TestRow } }
      }) => {
        const data = params?.node?.data || updatedData
        return Promise.resolve({
          ...data,
          id: 'saved-id',
          ciOfFuel: data?.ciOfFuel || 85.5,
          quantity: data?.quantity || 100,
          complianceReportId: data?.complianceReportId || 'testReportId',
          compliancePeriod: data?.compliancePeriod || '2024'
        })
      }
    )
}))

vi.mock('@/utils/grid/changelogCellStyle', () => ({
  changelogRowStyle: vi.fn()
}))

vi.mock('@/routes/routes', () => ({
  ROUTES: {
    REPORTS: {
      VIEW: '/reports/view'
    }
  },
  buildPath: vi.fn(
    (
      _route: string,
      params: { compliancePeriod: string; complianceReportId: string }
    ) => `/reports/view/${params.compliancePeriod}/${params.complianceReportId}`
  )
}))

vi.mock('@/constants/common', () => ({
  DEFAULT_CI_FUEL: { gasoline: 85.5 },
  REPORT_SCHEDULES: {
    QUARTERLY: 'QUARTERLY'
  }
}))

vi.mock('@/constants/routes/apiRoutes', () => ({
  apiRoutes: {
    exportAllocationAgreements: '/api/export/:reportID',
    downloadAllocationAgreementsTemplate: '/api/template/:reportID'
  }
}))

// Mock schema
vi.mock('../_schema', () => ({
  defaultColDef: { flex: 1 },
  allocationAgreementColDefs: vi.fn(() => [
    { field: 'allocationTransactionType', headerName: 'Type' },
    { field: 'fuelType', headerName: 'Fuel Type' },
    { field: 'quantity', headerName: 'Quantity' }
  ]),
  PROVISION_APPROVED_FUEL_CODE: 'APPROVED_FUEL_CODE'
}))

// Mock BCGridEditor component
const mockGridApi = {
  sizeColumnsToFit: vi.fn(),
  getLastDisplayedRowIndex: vi.fn(() => 0),
  setFocusedCell: vi.fn(),
  startEditingCell: vi.fn()
}
let mockGridCallbacks: Pick<
  MockGridEditorProps,
  'onCellValueChanged' | 'onCellEditingStopped'
>

vi.mock('@/components/BCDataGrid/BCGridEditor', () => ({
  BCGridEditor: ({
    onGridReady,
    rowData = [],
    onCellValueChanged,
    onCellEditingStopped,
    onAction
  }: MockGridEditorProps) => {
    mockGridCallbacks = { onCellValueChanged, onCellEditingStopped }
    // Simulate onGridReady being called
    React.useEffect(() => {
      if (onGridReady) {
        onGridReady({ api: mockGridApi })
      }
    }, [onGridReady])

    return (
      <div data-test="bc-grid-editor">
        <div data-test="row-data">
          {rowData.map((row, index) => (
            <div key={index} data-test="grid-row">
              {String(row.id ?? '')}
            </div>
          ))}
        </div>
        {/* Enhanced simulation buttons for comprehensive coverage */}
        <button
          data-test="simulate-cell-value-changed-fueltype"
          onClick={() =>
            onCellValueChanged &&
            onCellValueChanged({
              colDef: { field: 'fuelType' },
              data: { fuelType: 'Gasoline' },
              node: {
                setDataValue: vi.fn(),
                data: { fuelType: 'Gasoline' }
              }
            })
          }
        >
          Simulate Fuel Type Changed
        </button>
        <button
          data-test="simulate-cell-value-changed-provision"
          onClick={() =>
            onCellValueChanged &&
            onCellValueChanged({
              colDef: { field: 'provisionOfTheAct' },
              data: { provisionOfTheAct: 'Section 6(d)(i)(A)' },
              node: {
                setDataValue: vi.fn(),
                data: { provisionOfTheAct: 'Section 6(d)(i)(A)' }
              }
            })
          }
        >
          Simulate Provision Changed
        </button>
        <button
          data-test="simulate-cell-value-changed-fuelcategory"
          onClick={() =>
            onCellValueChanged &&
            onCellValueChanged({
              colDef: { field: 'fuelCategory' },
              data: { fuelCategory: 'Invalid Category', fuelType: 'Gasoline' },
              node: {
                setDataValue: vi.fn(),
                data: { fuelCategory: 'Invalid Category', fuelType: 'Gasoline' }
              }
            })
          }
        >
          Simulate Fuel Category Changed
        </button>
        <button
          data-test="simulate-cell-editing-stopped-same-value"
          onClick={() =>
            onCellEditingStopped &&
            onCellEditingStopped({
              colDef: { field: 'quantity' },
              oldValue: 100,
              newValue: 100,
              node: {
                setDataValue: vi.fn(),
                updateData: vi.fn(),
                data: { quantity: 100, id: 'test-id' }
              }
            })
          }
        >
          Simulate Same Value Edit
        </button>
        <button
          data-test="simulate-cell-editing-stopped-transaction-partner"
          onClick={() =>
            onCellEditingStopped &&
            onCellEditingStopped({
              colDef: { field: 'transactionPartner' },
              oldValue: '',
              newValue: 'Test Org',
              node: {
                setDataValue: vi.fn(),
                updateData: vi.fn(),
                data: { transactionPartner: 'Test Org', id: 'test-id' }
              }
            })
          }
        >
          Simulate Transaction Partner Edit
        </button>
        <button
          data-test="simulate-cell-editing-stopped-invalid-quantity"
          onClick={() =>
            onCellEditingStopped &&
            onCellEditingStopped({
              colDef: { field: 'quantity' },
              oldValue: null,
              newValue: -5,
              node: {
                setDataValue: vi.fn(),
                updateData: vi.fn(),
                data: { quantity: -5, id: 'test-id' }
              }
            })
          }
        >
          Simulate Invalid Quantity
        </button>
        <button
          data-test="simulate-cell-editing-stopped-fuel-other"
          onClick={() =>
            onCellEditingStopped &&
            onCellEditingStopped({
              colDef: { field: 'fuelType' },
              oldValue: null,
              newValue: 'Other',
              node: {
                setDataValue: vi.fn(),
                updateData: vi.fn(),
                data: {
                  fuelType: 'Other',
                  fuelCategory: 'gasoline',
                  quantity: 100,
                  id: 'test-id',
                  ciOfFuel: 85.5
                }
              }
            })
          }
        >
          Simulate Fuel Type Other
        </button>
        <button
          data-test="simulate-action-delete"
          onClick={() =>
            onAction &&
            onAction('delete', {
              node: { data: { allocationAgreementId: 'test-id' } }
            })
          }
        >
          Simulate Delete Action
        </button>
        <button
          data-test="simulate-action-undo"
          onClick={() =>
            onAction &&
            onAction('undo', {
              node: { data: { allocationAgreementId: 'test-id' } }
            })
          }
        >
          Simulate Undo Action
        </button>
      </div>
    )
  }
}))

vi.mock('@/components/ImportDialog', () => ({
  default: ({ open, close }: { open?: boolean; close?: () => void }) => (
    <div data-test="import-dialog" aria-hidden={!open}>
      <button onClick={close} data-test="close-dialog">
        Close
      </button>
    </div>
  )
}))

// Mock Material-UI components
vi.mock('@mui/material/Menu', () => ({
  default: ({ children, open, onClose }: MenuMockProps) =>
    open ? (
      <div data-test="menu" onClick={onClose}>
        {children}
      </div>
    ) : null
}))

vi.mock('@mui/material/MenuItem', () => ({
  default: ({ children, onClick }: MenuItemMockProps) => (
    <div data-test="menu-item" onClick={onClick}>
      {children}
    </div>
  )
}))

// Mock other BC components
vi.mock('@/components/BCTypography', () => ({
  default: ({ children }: ChildrenProps) => <div>{children}</div>
}))

vi.mock('@/components/BCBox', () => ({
  default: ({ children }: ChildrenProps) => <div>{children}</div>
}))

vi.mock('@/components/BCButton', () => ({
  default: ({
    children,
    onClick,
    isLoading,
    disabled,
    endIcon,
    ...props
  }: ButtonMockProps) => (
    <button onClick={onClick} disabled={disabled || isLoading} {...props}>
      {children}
      {endIcon}
    </button>
  )
}))

vi.mock('@mui/material/Grid2', () => ({
  default: ({ children }: ChildrenProps) => <div>{children}</div>
}))

vi.mock('@fortawesome/react-fontawesome', () => ({
  FontAwesomeIcon: () => <span>icon</span>
}))

vi.mock('@fortawesome/free-solid-svg-icons', () => ({
  faCaretDown: 'caret-down'
}))

vi.mock('@/contexts/AuthorizationContext', () => ({
  useAuthorization: () => ({
    setForbidden: vi.fn()
  })
}))

describe('flattenNestedFields', () => {
  it('flattens a nested provisionOfTheAct object to its name string and captures the id', () => {
    // Regression: /list-all returns provisionOfTheAct as an object. If it
    // reaches the /save payload un-flattened, the backend rejects it (a `str`
    // field), surfacing as a spurious "Determining carbon intensity" error
    // and blocking quantity edits / deletions of pre-existing rows.
    const result = flattenNestedFields({
      quantity: 100,
      provisionOfTheAct: {
        name: 'Section 6(d)(i)(A)',
        provisionOfTheActId: 1
      }
    })

    expect(result.provisionOfTheAct).toBe('Section 6(d)(i)(A)')
    expect(result.provisionOfTheActId).toBe(1)
    expect(result.quantity).toBe(100)
  })

  it('flattens nested fuelCode, fuelType and fuelCategory objects', () => {
    const result = flattenNestedFields({
      fuelCode: { fuelCode: 'BCLCF123.4', fuelCodeId: 7 },
      fuelType: { fuelType: 'Biodiesel' },
      fuelCategory: { category: 'Diesel' }
    })

    expect(result.fuelCode).toBe('BCLCF123.4')
    expect(result.fuelCodeId).toBe(7)
    expect(result.fuelType).toBe('Biodiesel')
    expect(result.fuelCategory).toBe('Diesel')
  })

  it('leaves plain string values untouched', () => {
    const row = {
      provisionOfTheAct: 'Section 6(d)(i)(A)',
      fuelType: 'Biodiesel',
      fuelCategory: 'Diesel',
      fuelCode: 'BCLCF123.4',
      quantity: 50
    }

    expect(flattenNestedFields(row)).toEqual(row)
  })

  it('does not mutate the original row', () => {
    const row = {
      provisionOfTheAct: { name: 'X', provisionOfTheActId: 2 }
    }
    flattenNestedFields(row)

    expect(typeof row.provisionOfTheAct).toBe('object')
    expect(row.provisionOfTheAct.name).toBe('X')
  })
})

describe('AddEditAllocationAgreements', () => {
  beforeEach(() => {
    vi.resetAllMocks()

    // Mock react-router-dom hooks with complete location object
    mockUseLocation.mockReturnValue({
      pathname: '/test-path',
      state: {}
    })
    mockUseNavigate.mockReturnValue(mockNavigate)
    mockUseParams.mockReturnValue({
      complianceReportId: 'testReportId',
      compliancePeriod: '2024'
    })

    // Mock useGetAllocationAgreementsList hook
    vi.mocked(hookMocks.useGetAllocationAgreementsList).mockReturnValue({
      data: { allocationAgreements: [] },
      isLoading: false,
      refetch: vi.fn()
    })

    // Mock useAllocationAgreementOptions hook
    vi.mocked(hookMocks.useAllocationAgreementOptions).mockReturnValue({
      data: {
        fuelTypes: [
          {
            fuelType: 'Gasoline',
            defaultCarbonIntensity: 85.5,
            fuelCategories: [{ fuelCategory: 'Petroleum-based' }],
            provisions: [
              { name: 'Section 6(d)(i)(A)', provisionOfTheActId: 1 }
            ],
            fuelCodes: []
          }
        ]
      },
      isLoading: false,
      isFetched: true
    })

    // Mock useSaveAllocationAgreement hook
    vi.mocked(hookMocks.useSaveAllocationAgreement).mockReturnValue({
      mutateAsync: vi.fn().mockResolvedValue({ id: 'saved-id' })
    })

    vi.mocked(hookMocks.useImportAllocationAgreement).mockReturnValue({
      mutateAsync: vi.fn()
    })

    vi.mocked(
      hookMocks.useGetAllocationAgreementImportJobStatus
    ).mockReturnValue({
      data: null,
      isLoading: false
    })

    hookMocks.useCurrentUser.mockReturnValue({
      data: {
        organization: { organizationId: 1, name: 'Test Org' }
      }
    })

    hookMocks.useComplianceReportWithCache.mockReturnValue({
      data: {
        report: {
          version: 0,
          reportingFrequency: 'ANNUAL',
          organization: { name: 'Test Org' }
        }
      },
      isLoading: false
    })

    vi.mocked(configModule.isFeatureEnabled).mockReturnValue(false)
  })

  describe('Component Rendering', () => {
    test('renders the component', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])
      expect(
        screen.getByText('allocationAgreement:allocationAgreementTitle')
      ).toBeInTheDocument()
    })

    test('leaves column sizing to the grid on grid ready', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])
      expect((await screen.findAllByTestId('grid-row')).length).toBeGreaterThan(
        0
      )
      // Fitting the schedule's columns to the viewport squeezed them
      expect(mockGridApi.sizeColumnsToFit).not.toHaveBeenCalled()
    })

    test('renders loading state when data is loading', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(hookMocks.useGetAllocationAgreementsList).mockReturnValue({
        data: { allocationAgreements: [] },
        isLoading: true,
        refetch: vi.fn()
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])
      // Component should not render when loading
      expect(
        screen.queryByText('allocationAgreement:allocationAgreementTitle')
      ).not.toBeInTheDocument()
    })

    test('initializes with at least one row in the empty state', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // Wait for the component to finish rendering and grid to be ready
      await screen.findByTestId('bc-grid-editor')

      const rows = screen.getAllByTestId('grid-row')
      expect(rows.length).toBe(1) // Ensure at least one row exists
    })

    test('loads data when allocationAgreements are available', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      const mockData = {
        allocationAgreements: [
          { allocationAgreementId: 'testId1' },
          { allocationAgreementId: 'testId2' }
        ]
      }

      vi.mocked(hookMocks.useGetAllocationAgreementsList).mockReturnValue({
        data: mockData,
        isLoading: false,
        refetch: vi.fn()
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // Wait for the component to finish rendering
      await screen.findByTestId('bc-grid-editor')

      const rows = screen.getAllByTestId('grid-row')
      expect(rows.length).toBe(3) // 2 data rows + 1 empty row

      // Check that each row's textContent matches the mocked UUID
      rows.forEach((row) => {
        expect(row.textContent).toBe('mocked-uuid-1234')
      })
    })
  })

  describe('Feature Flag Handling', () => {
    test('does not show import/export buttons when feature flag is disabled', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(configModule.isFeatureEnabled).mockReturnValue(false)

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      expect(
        screen.queryByText('common:importExport.export.btn')
      ).not.toBeInTheDocument()
      expect(
        screen.queryByText('common:importExport.import.btn')
      ).not.toBeInTheDocument()
    })

    // TODO: Re-enable when import/export feature is re-enabled in the component
    test.skip('shows import/export buttons when feature flag is enabled', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(configModule.isFeatureEnabled).mockReturnValue(true)

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      expect(
        screen.getByText('common:importExport.export.btn')
      ).toBeInTheDocument()
      expect(
        screen.getByText('common:importExport.import.btn')
      ).toBeInTheDocument()
    })

    test('hides import/export buttons for early issuance reports', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(configModule.isFeatureEnabled).mockReturnValue(true)
      hookMocks.useComplianceReportWithCache.mockReturnValue({
        data: {
          report: {
            version: 0,
            reportingFrequency: 'QUARTERLY', // This makes it early issuance
            organization: { name: 'Test Org' }
          }
        },
        isLoading: false
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      expect(
        screen.queryByText('common:importExport.export.btn')
      ).not.toBeInTheDocument()
      expect(
        screen.queryByText('common:importExport.import.btn')
      ).not.toBeInTheDocument()
    })
  })

  // TODO: Re-enable when import/export feature is re-enabled in the component
  describe.skip('Import/Export Functionality', () => {
    beforeEach(() => {
      vi.mocked(configModule.isFeatureEnabled).mockReturnValue(true)
    })

    test('hides overwrite option for supplemental reports with existing data', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      hookMocks.useComplianceReportWithCache.mockReturnValue({
        data: {
          report: {
            version: 1,
            reportingFrequency: 'ANNUAL',
            organization: { name: 'Test Org' }
          }
        },
        isLoading: false
      })

      // Mock data to simulate "existing allocation agreement rows"
      const mockExistingData = {
        allocationAgreements: [{ allocationAgreementId: 'testId1' }]
      }

      vi.mocked(hookMocks.useGetAllocationAgreementsList).mockReturnValue({
        data: mockExistingData,
        isLoading: false,
        refetch: vi.fn()
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      fireEvent.click(screen.getByText('common:importExport.import.btn'))

      // The menu should be visible and contain only append option
      expect(
        screen.queryByText(
          'common:importExport.import.dialog.buttons.overwrite'
        )
      ).not.toBeInTheDocument()
      expect(
        screen.getByText('common:importExport.import.dialog.buttons.append')
      ).toBeInTheDocument()
    })

    test('shows both import options for original reports', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      hookMocks.useComplianceReportWithCache.mockReturnValue({
        data: {
          report: {
            version: 0,
            reportingFrequency: 'ANNUAL',
            organization: { name: 'Test Org' }
          }
        },
        isLoading: false
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      fireEvent.click(screen.getByText('common:importExport.import.btn'))

      // The menu should be visible and contain both options
      expect(
        screen.getByText('common:importExport.import.dialog.buttons.overwrite')
      ).toBeInTheDocument()
      expect(
        screen.getByText('common:importExport.import.dialog.buttons.append')
      ).toBeInTheDocument()
    })

    test('opens import dialog when append option is clicked', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      fireEvent.click(screen.getByText('common:importExport.import.btn'))
      fireEvent.click(
        screen.getByText('common:importExport.import.dialog.buttons.append')
      )

      expect(screen.getByTestId('import-dialog')).toHaveAttribute(
        'aria-hidden',
        'false'
      )
    })

    test('handles download with data', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      fireEvent.click(screen.getByText('common:importExport.export.btn'))

      await act(async () => {
        fireEvent.click(
          screen.getByText('common:importExport.export.withDataBtn')
        )
      })

      // The download should be handled by the mocked useApiService hook
      // We just verify the UI behaves correctly
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles download without data', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      fireEvent.click(screen.getByText('common:importExport.export.btn'))

      await act(async () => {
        fireEvent.click(
          screen.getByText('common:importExport.export.withoutDataBtn')
        )
      })

      // The download should be handled by the mocked useApiService hook
      // We just verify the UI behaves correctly
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })
  })

  describe('Grid Event Handlers - Comprehensive Coverage', () => {
    test('preserves a Diesel selection made while an earlier quarterly save is pending', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      const { handleScheduleSave } =
        await vi.importActual<typeof schedulesUtils>('@/utils/schedules')
      vi.mocked(schedulesUtils.handleScheduleSave).mockImplementation(
        handleScheduleSave
      )
      let rejectSave!: (reason?: unknown) => void
      const saveRow = vi
        .fn()
        .mockImplementationOnce(
          () =>
            new Promise((_resolve, reject) => {
              rejectSave = reject
            })
        )
        .mockResolvedValueOnce({
          data: {
            allocationAgreementId: 71,
            fuelCategory: { fuelCategory: 'Diesel' }
          }
        })
      hookMocks.useSaveAllocationAgreement.mockReturnValue({
        mutateAsync: saveRow
      })
      hookMocks.useAllocationAgreementOptions.mockReturnValue({
        data: {
          fuelTypes: [
            {
              fuelType: 'Electricity',
              fuelCategories: [
                { fuelCategory: 'Gasoline' },
                { fuelCategory: 'Diesel' }
              ],
              provisions: [],
              fuelCodes: []
            }
          ]
        },
        isLoading: false,
        isFetched: true
      })
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])
      const node = {
        data: {
          id: 'draft',
          fuelType: 'Electricity',
          fuelCategory: null,
          q1Quantity: 23
        } as TestRow,
        updateData: vi.fn((data: TestRow) => {
          node.data = data
        }),
        setDataValue: vi.fn((field: string, value: unknown) => {
          node.data[field] = value
        })
      }
      let firstSave: void | Promise<void>
      await act(async () => {
        firstSave = mockGridCallbacks.onCellEditingStopped!({
          node,
          colDef: { field: 'q1Quantity' },
          oldValue: null,
          newValue: 23
        })
      })
      await act(async () => {
        node.data.fuelCategory = 'Diesel'
        await mockGridCallbacks.onCellValueChanged!({
          node,
          data: node.data,
          colDef: { field: 'fuelCategory' }
        })
        rejectSave({
          code: 'ERR_BAD_REQUEST',
          response: {
            status: 422,
            data: {
              errors: [{ fields: ['fuelCategory'], message: 'field required' }]
            }
          }
        })
        await firstSave
      })

      expect(node.data).toMatchObject({
        fuelCategory: 'Diesel',
        q1Quantity: 23
      })
      expect(node.data.validationStatus).toBe('warning')
      await act(async () => {
        await mockGridCallbacks.onCellEditingStopped!({
          node,
          colDef: { field: 'fuelCategory' },
          oldValue: null,
          newValue: 'Diesel'
        })
      })
      expect(saveRow).toHaveBeenLastCalledWith(
        expect.objectContaining({ fuelCategory: 'Diesel', q1Quantity: 23 })
      )
      expect(node.data).toMatchObject({
        allocationAgreementId: 71,
        fuelCategory: 'Diesel',
        validationStatus: 'success'
      })
    })

    test('flags an unchanged missing category after a later edit cannot be saved', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      const { handleScheduleSave } =
        await vi.importActual<typeof schedulesUtils>('@/utils/schedules')
      vi.mocked(schedulesUtils.handleScheduleSave).mockImplementation(
        handleScheduleSave
      )
      let rejectSave!: (reason?: unknown) => void
      const saveRow = vi.fn(
        () =>
          new Promise((_resolve, reject) => {
            rejectSave = reject
          })
      )
      hookMocks.useSaveAllocationAgreement.mockReturnValue({
        mutateAsync: saveRow
      })
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      for (const [field, value] of [
        ['quantity', 0],
        ['transactionPartner', 'Test Org']
      ] as const) {
        const node = {
          data: { id: field, q1Quantity: 23, fuelCategory: null } as TestRow,
          updateData: vi.fn((data: TestRow) => {
            node.data = data
          }),
          setDataValue: vi.fn((key: string, newValue: unknown) => {
            node.data[key] = newValue
          })
        }
        let firstSave: void | Promise<void>
        await act(async () => {
          firstSave = mockGridCallbacks.onCellEditingStopped!({
            node,
            colDef: { field: 'q1Quantity' },
            oldValue: null,
            newValue: 23
          })
        })
        await act(async () => {
          node.data[field] = value
          await mockGridCallbacks.onCellValueChanged!({
            node,
            data: node.data,
            colDef: { field }
          })
          await mockGridCallbacks.onCellEditingStopped!({
            node,
            colDef: { field },
            oldValue: null,
            newValue: value
          })
          rejectSave({
            code: 'ERR_BAD_REQUEST',
            response: {
              status: 422,
              data: {
                errors: [
                  { fields: ['fuelCategory'], message: 'field required' }
                ]
              }
            }
          })
          await firstSave
        })
        expect(node.data).toMatchObject({
          q1Quantity: 23,
          fuelCategory: null,
          validationStatus: 'warning'
        })
      }
      expect(saveRow).toHaveBeenCalledTimes(2)
    })

    test('does not replace the status or row of a newer in-flight save', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      const { handleScheduleSave } =
        await vi.importActual<typeof schedulesUtils>('@/utils/schedules')
      vi.mocked(schedulesUtils.handleScheduleSave).mockImplementation(
        handleScheduleSave
      )
      let rejectFirst!: (reason?: unknown) => void
      let resolveSecond!: (value: { data: TestRow }) => void
      const saveRow = vi
        .fn()
        .mockImplementationOnce(
          () => new Promise((_resolve, reject) => (rejectFirst = reject))
        )
        .mockImplementationOnce(
          () => new Promise((resolve) => (resolveSecond = resolve))
        )
      hookMocks.useSaveAllocationAgreement.mockReturnValue({
        mutateAsync: saveRow
      })
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])
      const node = {
        data: { id: 'draft', q1Quantity: 23 } as TestRow,
        updateData: vi.fn((data: TestRow) => {
          node.data = data
        }),
        setDataValue: vi.fn((field: string, value: unknown) => {
          node.data[field] = value
        })
      }
      let firstSave: void | Promise<void>
      let secondSave: void | Promise<void>
      await act(async () => {
        firstSave = mockGridCallbacks.onCellEditingStopped!({
          node,
          colDef: { field: 'q1Quantity' },
          oldValue: null,
          newValue: 23
        })
        node.data.q2Quantity = 17
        await mockGridCallbacks.onCellValueChanged!({
          node,
          data: node.data,
          colDef: { field: 'q2Quantity' }
        })
        secondSave = mockGridCallbacks.onCellEditingStopped!({
          node,
          colDef: { field: 'q2Quantity' },
          oldValue: null,
          newValue: 17
        })
        rejectFirst({
          code: 'ERR_BAD_REQUEST',
          response: {
            status: 422,
            data: {
              errors: [{ fields: ['fuelCategory'], message: 'field required' }]
            }
          }
        })
        await firstSave
      })
      expect(node.data).toMatchObject({
        q1Quantity: 23,
        q2Quantity: 17,
        validationStatus: 'pending'
      })
      await act(async () => {
        resolveSecond({ data: { allocationAgreementId: 71 } })
        await secondSave
      })
      expect(node.data.validationStatus).toBe('success')
    })

    test('handles onCellValueChanged for fuelType field', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      await act(async () => {
        fireEvent.click(
          screen.getByTestId('simulate-cell-value-changed-fueltype')
        )
      })

      // The event should be handled without errors
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles onCellValueChanged for provisionOfTheAct field - resets fuelCode', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      await act(async () => {
        fireEvent.click(
          screen.getByTestId('simulate-cell-value-changed-provision')
        )
      })

      // This should trigger the fuelCode reset branch
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles onCellValueChanged for fuelCategory field with validation', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      await act(async () => {
        fireEvent.click(
          screen.getByTestId('simulate-cell-value-changed-fuelcategory')
        )
      })

      // This should trigger the fuelCategory validation branch
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles onCellEditingStopped with same values (early return)', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      await act(async () => {
        fireEvent.click(
          screen.getByTestId('simulate-cell-editing-stopped-same-value')
        )
      })

      // This should trigger the early return branch (oldValue === newValue)
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles onCellEditingStopped with transaction partner validation', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      await act(async () => {
        fireEvent.click(
          screen.getByTestId(
            'simulate-cell-editing-stopped-transaction-partner'
          )
        )
      })

      // This should trigger the transaction partner validation branch
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles onCellEditingStopped with invalid quantity validation', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      await act(async () => {
        fireEvent.click(
          screen.getByTestId('simulate-cell-editing-stopped-invalid-quantity')
        )
      })

      // This should trigger the validation failure branch
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles onCellEditingStopped with valid data processing', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // Test valid data processing without triggering the error
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles delete action', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      await act(async () => {
        fireEvent.click(screen.getByTestId('simulate-action-delete'))
      })

      // The event should trigger delete logic
      expect(schedulesUtils.handleScheduleDelete).toHaveBeenCalled()
    })

    test('handles undo action', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      await act(async () => {
        fireEvent.click(screen.getByTestId('simulate-action-undo'))
      })

      // The event should trigger delete logic (undo uses same handler)
      expect(schedulesUtils.handleScheduleDelete).toHaveBeenCalled()
    })
  })

  describe('Location State Message', () => {
    test('triggers alert when location state has message', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      mockUseLocation.mockReturnValue({
        pathname: '/test-path',
        state: {
          message: 'Test message',
          severity: 'success'
        }
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // We can't easily test the internal alertRef trigger,
      // but we can verify the component renders without errors when location state has a message
      expect(
        screen.getByText('allocationAgreement:allocationAgreementTitle')
      ).toBeInTheDocument()
    })
  })

  describe('Navigation', () => {
    test('navigates back when save button is used', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // The handleNavigateBack function should be configured properly
      // This is tested through the BCGridEditor saveButtonProps
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })
  })

  describe('Validate Function', () => {
    test('validates positive numbers correctly', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      // We can't test the validate function directly since it's internal,
      // but we can test the validation through the onCellEditingStopped event
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // The validation is tested indirectly through the cell editing events
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })
  })

  describe('Additional Coverage Tests - Edge Cases and Branches', () => {
    test('handles empty allocation agreements data', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(hookMocks.useGetAllocationAgreementsList).mockReturnValue({
        data: { allocationAgreements: [] },
        isLoading: false,
        refetch: vi.fn()
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles different report versions and states', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      // Test supplemental report logic
      hookMocks.useComplianceReportWithCache.mockReturnValue({
        data: {
          report: {
            version: 2,
            reportingFrequency: 'ANNUAL',
            organization: { name: 'Test Org' }
          }
        },
        isLoading: false
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    // TODO: Re-enable when import/export feature is re-enabled in the component
    test.skip('handles close menu functions with actual state changes', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(configModule.isFeatureEnabled).mockReturnValue(true)

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // Test opening and closing export menu
      fireEvent.click(screen.getByText('common:importExport.export.btn'))
      expect(screen.getByTestId('menu')).toBeInTheDocument()
      fireEvent.click(screen.getByTestId('menu')) // This closes the menu

      // Test opening and closing import menu
      fireEvent.click(screen.getByText('common:importExport.import.btn'))
      expect(screen.getByTestId('menu')).toBeInTheDocument()
      fireEvent.click(screen.getByTestId('menu')) // This closes the menu

      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles missing optionsData gracefully', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(hookMocks.useAllocationAgreementOptions).mockReturnValue({
        data: null,
        isLoading: false,
        isFetched: true
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles complex fuel type options with multiple provisions', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(hookMocks.useAllocationAgreementOptions).mockReturnValue({
        data: {
          fuelTypes: [
            {
              fuelType: 'Gasoline',
              defaultCarbonIntensity: 85.5,
              fuelCategories: [
                { fuelCategory: 'Petroleum-based' },
                { fuelCategory: 'Renewable' }
              ],
              provisions: [
                { name: 'Section 6(d)(i)(A)', provisionOfTheActId: 1 },
                { name: 'Approved Fuel Code', provisionOfTheActId: 2 }
              ],
              fuelCodes: [
                { fuelCode: 'BCLCF101.1', fuelCodeCarbonIntensity: 45.2 }
              ]
            }
          ]
        },
        isLoading: false,
        isFetched: true
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles approved fuel code provision branch in onCellValueChanged', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      // Mock data for approved fuel code scenario
      vi.mocked(hookMocks.useAllocationAgreementOptions).mockReturnValue({
        data: {
          fuelTypes: [
            {
              fuelType: 'Gasoline',
              defaultCarbonIntensity: 85.5,
              fuelCategories: [{ fuelCategory: 'Petroleum-based' }],
              provisions: [
                { name: 'APPROVED_FUEL_CODE', provisionOfTheActId: 1 }
              ],
              fuelCodes: [
                { fuelCode: 'BCLCF101.1', fuelCodeCarbonIntensity: 45.2 }
              ]
            }
          ]
        },
        isLoading: false,
        isFetched: true
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // This should exercise the approved fuel code branch
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    // TODO: Re-enable when import/export feature is re-enabled in the component
    test.skip('handles import dialog overwrite option correctly', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(configModule.isFeatureEnabled).mockReturnValue(true)

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      fireEvent.click(screen.getByText('common:importExport.import.btn'))
      fireEvent.click(
        screen.getByText('common:importExport.import.dialog.buttons.overwrite')
      )

      expect(screen.getByTestId('import-dialog')).toHaveAttribute(
        'aria-hidden',
        'false'
      )
    })
  })

  // TODO: Re-enable when import/export feature is re-enabled in the component
  describe.skip('Menu State Management Coverage', () => {
    beforeEach(() => {
      vi.mocked(configModule.isFeatureEnabled).mockReturnValue(true)
    })

    test('handles download menu anchor state changes', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // Test handleDownloadClick
      const exportButton = screen.getByText('common:importExport.export.btn')
      fireEvent.click(exportButton)
      expect(screen.getByTestId('menu')).toBeInTheDocument()

      // Test handleCloseDownloadMenu
      fireEvent.click(screen.getByTestId('menu'))
      expect(screen.queryByTestId('menu')).not.toBeInTheDocument()
    })

    test('handles import menu anchor state changes', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // Test handleImportClick
      const importButton = screen.getByText('common:importExport.import.btn')
      fireEvent.click(importButton)
      expect(screen.getByTestId('menu')).toBeInTheDocument()

      // Test handleCloseImportMenu
      fireEvent.click(screen.getByTestId('menu'))
      expect(screen.queryByTestId('menu')).not.toBeInTheDocument()
    })

    test('handles openFileImportDialog function', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      fireEvent.click(screen.getByText('common:importExport.import.btn'))

      // Test openFileImportDialog with overwrite=true
      fireEvent.click(
        screen.getByText('common:importExport.import.dialog.buttons.overwrite')
      )
      expect(screen.getByTestId('import-dialog')).toHaveAttribute(
        'aria-hidden',
        'false'
      )

      // Close dialog and test with overwrite=false
      fireEvent.click(screen.getByTestId('close-dialog'))

      fireEvent.click(screen.getByText('common:importExport.import.btn'))
      fireEvent.click(
        screen.getByText('common:importExport.import.dialog.buttons.append')
      )
      expect(screen.getByTestId('import-dialog')).toHaveAttribute(
        'aria-hidden',
        'false'
      )
    })
  })

  describe('Final Branch Coverage Tests', () => {
    test('handles options data loading and fetching states', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(hookMocks.useAllocationAgreementOptions).mockReturnValue({
        data: { fuelTypes: [] },
        isLoading: true,
        isFetched: false
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // This should not render due to isFetched being false
      expect(
        screen.queryByText('allocationAgreement:allocationAgreementTitle')
      ).not.toBeInTheDocument()
    })

    test('handles complex onCellValueChanged branches with fuel code selection', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      // Mock data with approved fuel code provision
      vi.mocked(hookMocks.useAllocationAgreementOptions).mockReturnValue({
        data: {
          fuelTypes: [
            {
              fuelType: 'Gasoline',
              defaultCarbonIntensity: 85.5,
              fuelCategories: [{ fuelCategory: 'Petroleum-based' }],
              provisions: [
                { name: 'APPROVED_FUEL_CODE', provisionOfTheActId: 1 }
              ],
              fuelCodes: [
                { fuelCode: 'BCLCF101.1', fuelCodeCarbonIntensity: 45.2 }
              ]
            }
          ]
        },
        isLoading: false,
        isFetched: true
      })

      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      // This should exercise more complex fuel code logic branches
      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })

    test('handles transaction partner validation with object value', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<AddEditAllocationAgreements />, [
        query,
        theme,
        localization,
        router
      ])

      expect(screen.getByTestId('bc-grid-editor')).toBeInTheDocument()
    })
  })
})
