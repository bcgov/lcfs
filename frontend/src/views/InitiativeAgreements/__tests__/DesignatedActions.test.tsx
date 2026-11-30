import 'react'
import { describe, expect, vi, beforeEach } from 'vite-plus/test'
import { screen } from '@testing-library/react'
import type { ComponentProps } from 'react'
import { roles, type RoleName } from '@/constants/roles'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { DesignatedActions } from '../DesignatedActions'
import { defaultActionsSortModel } from '../designatedActionsConfig'
import { DAAssignedAnalystCell } from '../components/DAAssignedAnalystCell'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

vi.mock('@react-keycloak/web', () => ({
  useKeycloak: () => ({
    keycloak: { token: 'mock-token', authenticated: true, initialized: true }
  })
}))

let mockRoles: RoleName[] = [roles.ia_analyst]
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    data: { roles: mockRoles.map((name) => ({ name })) },
    hasRoles: (...names: RoleName[]) =>
      names.some((n) => mockRoles.includes(n)),
    hasAnyRole: (...names: RoleName[]) =>
      names.some((n) => mockRoles.includes(n))
  })
}))

const mockUseAllDesignatedActions = vi.fn()
vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useAllDesignatedActions: (...args: unknown[]) =>
    mockUseAllDesignatedActions(...args),
  // Consumed by the status column's floating filter.
  useInitiativeAgreementAnalysts: () => ({ data: [], isLoading: false }),
  useInitiativeAgreementStatuses: () => ({ data: [], isLoading: false })
}))

vi.mock('../components/InitiativeAgreementTabs', () => ({
  default: () => <div data-test="initiative-agreement-tabs" />
}))

type GridViewerProps = ComponentProps<typeof BCGridViewer>
const mockBCGridViewer = vi.fn<(props: GridViewerProps) => void>()
vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: (props: GridViewerProps) => {
    mockBCGridViewer(props)
    return <div data-test="bc-grid-viewer" />
  }
}))

describe('DesignatedActions (module tab)', () => {
  beforeEach(() => {
    sessionStorage.clear()
    localStorage.clear()
    vi.clearAllMocks()
    mockRoles = [roles.ia_analyst]
    mockUseAllDesignatedActions.mockReturnValue({
      data: { designatedActions: [], pagination: { total: 0 } },
      isLoading: false,
      isError: false
    })
  })

  test('renders the tab bar, title and grid wired to the module-wide query', ({
    render,
    app
  }) => {
    render(<DesignatedActions />, app)

    expect(screen.getByTestId('initiative-agreement-tabs')).toBeInTheDocument()
    expect(screen.getByTestId('designated-actions-title')).toHaveTextContent(
      'initiativeAgreement:actions.tabTitle'
    )
    expect(screen.getByTestId('bc-grid-viewer')).toBeInTheDocument()
    expect(mockBCGridViewer).toHaveBeenCalledWith(
      expect.objectContaining({
        gridKey: 'all-designated-actions-grid',
        dataKey: 'designatedActions',
        persistForLoginSession: true
      })
    )
  })

  test('asks for newest activity first by default', ({ render, app }) => {
    render(<DesignatedActions />, app)

    expect(defaultActionsSortModel).toEqual([
      { field: 'updateDate', direction: 'desc' }
    ])
    expect(mockUseAllDesignatedActions).toHaveBeenCalledWith(
      expect.objectContaining({ sortOrders: defaultActionsSortModel })
    )
  })

  test('links each row to the action under its own agreement', ({
    render,
    app
  }) => {
    render(<DesignatedActions />, app)

    const { defaultColDef } = mockBCGridViewer.mock.calls[0]![0]
    const defaultDefinition = defaultColDef!
    expect(
      defaultDefinition.cellRendererParams?.url?.({
        data: { initiativeAgreementId: 5, designatedActionId: 12 }
      })
    ).toBe('/initiative-agreements/5/designated-actions/12')
    // The renderer prefixes the current route unless told the URL is
    // absolute; without this the link reads
    // /initiative-agreements/designated-actions/initiative-agreements/5/...
    expect(defaultDefinition.cellRendererParams?.isAbsolute).toBe(true)
  })

  test('offers the assigned analyst column, assignable and filterable (#5197)', ({
    render,
    app
  }) => {
    render(<DesignatedActions />, app)

    const { columnDefs } = mockBCGridViewer.mock.calls[0]![0]
    const analystColumn = columnDefs!.find(
      (colDef) => colDef.colId === 'assignedAnalyst'
    )!
    expect(analystColumn.cellRenderer).toBe(DAAssignedAnalystCell)
    expect(analystColumn.headerName).toBe(
      'initiativeAgreement:actions.columns.assignedAnalyst'
    )
    // The floating filter sends the analyst's id, which the endpoint
    // already filters on.
    expect(analystColumn.floatingFilterComponentParams.valueKey).toBe(
      'userProfileId'
    )
  })

  test('surfaces a load failure in the alert box', ({ render, app }) => {
    mockUseAllDesignatedActions.mockReturnValue({
      data: undefined,
      isLoading: false,
      isError: true,
      error: new Error('Boom')
    })
    render(<DesignatedActions />, app)

    expect(screen.getByTestId('alert-box')).toHaveTextContent('Boom')
  })

  test('hydrates pagination from localStorage so prefs survive closing the window (#5032)', ({
    render,
    app
  }) => {
    localStorage.setItem(
      'all-designated-actions-grid-pagination',
      JSON.stringify({
        page: 4,
        size: 50,
        sortOrders: [{ field: 'name', direction: 'asc' }],
        filters: []
      })
    )

    render(<DesignatedActions />, app)

    expect(mockUseAllDesignatedActions).toHaveBeenCalledWith(
      expect.objectContaining({
        page: 4,
        size: 50,
        sortOrders: [{ field: 'name', direction: 'asc' }]
      })
    )
  })

  test('is not offered to a proponent', ({ render, app }) => {
    mockRoles = [roles.ia_proponent]
    render(<DesignatedActions />, app)

    expect(screen.queryByTestId('designated-actions-title')).toBeNull()
  })
})
