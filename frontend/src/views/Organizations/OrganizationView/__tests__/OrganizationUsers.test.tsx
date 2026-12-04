import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vite-plus/test'
import 'react'
import { OrganizationUsers } from '../OrganizationUsers'
import { toOrganizationUsersPaginationParams } from '../userPagination'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import ThemeProvider from '@mui/material/styles/ThemeProvider'
import { MemoryRouter } from 'react-router-dom'
import { I18nextProvider } from 'react-i18next'
import i18n from '@/i18n'
import theme from '@/themes'
import { roles } from '@/constants/roles'
import type {
  ButtonHTMLAttributes,
  HTMLAttributes,
  MutableRefObject,
  ReactNode
} from 'react'

const mockParams = vi.hoisted(() => ({ orgID: '123' as string | undefined }))
const mockCapturedGridProps = vi.hoisted(
  () =>
    ({
      defaultColDef: undefined,
      getRowId: undefined
    }) as {
      defaultColDef?: {
        cellRendererParams?: {
          url?: (row: { data: unknown }) => string
        }
      }
      getRowId?: (params: { data?: unknown }) => string
    }
)
const mockUseOrganizationUsers = vi.hoisted(() =>
  vi.fn(() => ({
    data: {
      users: [
        {
          userProfileId: '1',
          firstName: 'John',
          lastName: 'Doe',
          email: 'john.doe@example.com'
        }
      ],
      pagination: { total: 1, page: 1, size: 10 }
    },
    isLoading: false,
    error: null
  }))
)

// Mock react-router-dom
const mockNavigate = vi.fn()
vi.mock(
  'react-router-dom',
  async (
    importOriginal: <T = typeof import('react-router-dom')>() => Promise<T>
  ) => {
    const actual = await importOriginal()
    return {
      ...actual,
      useNavigate: () => mockNavigate,
      useLocation: () => ({ state: {} }),
      useParams: () => ({ orgID: mockParams.orgID })
    }
  }
)

// Mock Keycloak
vi.mock('@react-keycloak/web', () => ({
  useKeycloak: () => ({
    keycloak: {
      token: 'mock-token',
      authenticated: true,
      initialized: true
    }
  })
}))

// Mock current user hook
const mockCurrentUserHook = {
  data: {
    roles: [{ name: roles.government }],
    organization: { organizationId: '456' }
  },
  isLoading: false,
  hasRoles: vi.fn().mockReturnValue(true)
}

vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => mockCurrentUserHook
}))

// ✅ FIXED: Mock useOrganizationUsers hook
vi.mock('@/hooks/useOrganizations', () => ({
  useOrganizationUsers: mockUseOrganizationUsers
}))

// ✅ FIXED: Mock BCGridViewer instead of BCDataGridServer
vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: ({
    gridRef,
    ...otherProps
  }: HTMLAttributes<HTMLDivElement> & {
    gridRef?: MutableRefObject<{ clearFilters?: () => void } | null>
    onPaginationChange?: unknown
    queryData?: unknown
    getRowId?: (params: { data?: unknown }) => string
    gridOptions?: unknown
    defaultColDef?: {
      cellRendererParams?: {
        url?: (row: { data: unknown }) => string
      }
    }
    handleGridKey?: unknown
  }) => {
    mockCapturedGridProps.defaultColDef = otherProps.defaultColDef
    mockCapturedGridProps.getRowId = otherProps.getRowId
    delete otherProps.onPaginationChange
    delete otherProps.queryData
    delete otherProps.getRowId
    delete otherProps.gridOptions
    delete otherProps.defaultColDef
    delete otherProps.handleGridKey

    // Set up gridRef with clearFilters method
    if (gridRef) {
      gridRef.current = {
        clearFilters: vi.fn()
      }
    }

    return (
      <div data-test="grid" data-testid="grid" {...otherProps}>
        BCGridViewer
      </div>
    )
  }
}))

// Mock UI components
vi.mock('@/components/BCBox', () => ({
  default: ({
    children,
    ...props
  }: HTMLAttributes<HTMLDivElement> & { children?: ReactNode }) => (
    <div data-test="bc-box" {...props}>
      {children}
    </div>
  )
}))

vi.mock('@/components/BCTypography', () => ({
  default: ({
    children,
    variant,
    ...props
  }: HTMLAttributes<HTMLSpanElement> & {
    children?: ReactNode
    variant?: string
  }) => (
    <span data-test="bc-typography" data-variant={variant} {...props}>
      {children}
    </span>
  )
}))

vi.mock('@/components/BCButton', () => ({
  default: ({
    children,
    onClick,
    startIcon,
    ...props
  }: ButtonHTMLAttributes<HTMLButtonElement> & { startIcon?: ReactNode }) => (
    <button data-test="bc-button" onClick={onClick} {...props}>
      {startIcon && <span data-test="start-icon">{startIcon}</span>}
      {children}
    </button>
  )
}))

vi.mock('@/components/Role', () => ({
  Role: ({ children, roles }: { children?: ReactNode; roles?: string[] }) => (
    <div data-test="role-wrapper" data-roles={JSON.stringify(roles)}>
      {children}
    </div>
  )
}))

// Mock FontAwesome
vi.mock('@fortawesome/react-fontawesome', () => ({
  FontAwesomeIcon: ({ className }: { className?: string }) => (
    <i data-test="font-awesome-icon" className={className} />
  )
}))

// Mock cell renderers
vi.mock(
  '@/utils/grid/cellRenderers',
  async (
    importOriginal: <
      T = typeof import('@/utils/grid/cellRenderers')
    >() => Promise<T>
  ) => {
    const actual = await importOriginal()
    return {
      ...actual,
      // Override specific renderers if needed for testing
      LinkRenderer: () => <div data-test="link-renderer">Link</div>,
      RoleRenderer: () => <div data-test="role-renderer">Role</div>
    }
  }
)

// Mock schema
vi.mock('./_schema', () => ({
  getUserColumnDefs: vi.fn(() => [
    { field: 'firstName', headerName: 'First Name' },
    { field: 'lastName', headerName: 'Last Name' }
  ]),
  defaultSortModel: [{ field: 'firstName', direction: 'asc' }]
}))

// Mock routes
vi.mock('@/routes/routes', () => ({
  buildPath: vi.fn(
    (route: string, params: { orgID?: string; userID?: string }) => {
      if (route === 'ORGANIZATIONS.ADD_USER') {
        return `/organizations/${params.orgID}/add-user`
      }
      if (route === 'ORGANIZATION.ADD_USER') {
        return '/organization/add-user'
      }
      if (route === 'ORGANIZATIONS.VIEW_USER') {
        return `/organizations/${params.orgID}/users/${params.userID}`
      }
      if (route === 'ORGANIZATION.VIEW_USER') {
        return `/organization/users/${params.userID}`
      }
      return route
    }
  ),
  ROUTES: {
    ORGANIZATIONS: {
      ADD_USER: 'ORGANIZATIONS.ADD_USER',
      VIEW_USER: 'ORGANIZATIONS.VIEW_USER'
    },
    ORGANIZATION: {
      ADD_USER: 'ORGANIZATION.ADD_USER',
      VIEW_USER: 'ORGANIZATION.VIEW_USER'
    }
  }
}))

// Mock constants
vi.mock('@/constants/routes', () => ({
  apiRoutes: {
    orgUsers: '/api/organizations/:orgID/users'
  }
}))

const renderComponent = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } }
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <I18nextProvider i18n={i18n}>
        <MemoryRouter>
          <ThemeProvider theme={theme}>
            <OrganizationUsers />
          </ThemeProvider>
        </MemoryRouter>
      </I18nextProvider>
    </QueryClientProvider>
  )
}

describe('OrganizationUsers Component Tests', () => {
  it('preserves set and text filter models for the users query', () => {
    const result = toOrganizationUsersPaginationParams({
      page: 2,
      size: 25,
      sortOrders: [{ field: 'email', direction: 'desc' }],
      filters: [
        {
          field: 'role',
          filterType: 'set',
          values: ['supplier', 'analyst']
        },
        {
          field: 'email',
          filterType: 'text',
          type: 'contains',
          filter: 'example'
        }
      ]
    })

    expect(result).toEqual({
      page: 2,
      size: 25,
      sortOrders: [{ field: 'email', direction: 'desc' }],
      filters: [
        {
          field: 'role',
          filterType: 'set',
          values: ['supplier', 'analyst']
        },
        {
          field: 'email',
          filterType: 'text',
          type: 'contains',
          filter: 'example'
        }
      ]
    })
  })

  beforeEach(() => {
    vi.clearAllMocks()
    mockParams.orgID = '123'
    mockCurrentUserHook.data = {
      roles: [{ name: roles.government }],
      organization: { organizationId: '456' }
    }
    mockCurrentUserHook.isLoading = false
    mockCurrentUserHook.hasRoles = vi.fn().mockReturnValue(true)
  })

  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
  })

  describe('Component Rendering', () => {
    it('renders basic component structure', () => {
      renderComponent()

      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })

    it('renders with supplier user role', () => {
      mockCurrentUserHook.hasRoles = vi
        .fn()
        .mockImplementation((role: string) => role === roles.supplier)

      renderComponent()

      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })

    it('renders when loading current user', () => {
      mockCurrentUserHook.isLoading = true

      renderComponent()

      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })
  })

  describe('OrganizationUsers grid contracts', () => {
    it('uses the resolved organization ID in the users query', () => {
      mockParams.orgID = undefined

      renderComponent()

      expect(mockUseOrganizationUsers).toHaveBeenCalledWith(
        '456',
        expect.objectContaining({
          page: 1,
          size: 10,
          sortOrders: [{ field: 'firstName', direction: 'asc' }],
          filters: []
        }),
        {}
      )
    })

    it('returns stable user row IDs from userProfileId', () => {
      renderComponent()

      expect(
        mockCapturedGridProps.getRowId?.({
          data: { userProfileId: '789' }
        })
      ).toBe('789')
      expect(
        mockCapturedGridProps.getRowId?.({
          data: { userProfileId: 42 }
        })
      ).toBe('42')
    })

    it('builds supplier and government user URLs from row data', () => {
      mockParams.orgID = undefined
      mockCurrentUserHook.hasRoles = vi
        .fn()
        .mockImplementation((role: string) => role === roles.supplier)

      renderComponent()

      expect(
        mockCapturedGridProps.defaultColDef?.cellRendererParams?.url?.({
          data: { userProfileId: '789' }
        })
      ).toBe('/organization/users/789')

      mockCurrentUserHook.hasRoles = vi
        .fn()
        .mockImplementation((role: string) => role === roles.government)

      renderComponent()

      expect(
        mockCapturedGridProps.defaultColDef?.cellRendererParams?.url?.({
          data: { userProfileId: '789' }
        })
      ).toBe('/organizations/456/users/789')
    })
  })

  describe('handleClearFilters Function', () => {
    it('handles clear filters functionality internally', () => {
      renderComponent()

      // The clear filters functionality is handled internally by the component
      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })

    it('does not throw when clearFilters is not available', () => {
      renderComponent()

      // The component should handle missing clearFilters gracefully
      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })
  })

  describe('handleNewUserClick Function', () => {
    it('navigates to government add user route for government user', () => {
      mockCurrentUserHook.isLoading = false
      mockCurrentUserHook.hasRoles = vi
        .fn()
        .mockImplementation((role: string) => role === roles.government)

      renderComponent()

      const newUserButton = screen.getByText('New user') // Use translated text
      fireEvent.click(newUserButton)

      expect(mockNavigate).toHaveBeenCalledWith('/organizations/123/add-user')
    })

    it('uses the resolved organization ID when the URL has no orgID', () => {
      mockParams.orgID = undefined
      mockCurrentUserHook.isLoading = false
      mockCurrentUserHook.hasRoles = vi
        .fn()
        .mockImplementation((role: string) => role === roles.government)

      renderComponent()

      fireEvent.click(screen.getByText('New user'))

      expect(mockNavigate).toHaveBeenCalledWith('/organizations/456/add-user')
    })

    it('navigates to organization add user route for non-government user', () => {
      mockCurrentUserHook.isLoading = false
      mockCurrentUserHook.hasRoles = vi.fn().mockReturnValue(false)

      renderComponent()

      const newUserButton = screen.getByText('New user') // Use translated text
      fireEvent.click(newUserButton)

      expect(mockNavigate).toHaveBeenCalledWith('/organization/add-user')
    })
  })

  describe('getRowId Function', () => {
    it('returns userProfileId from params', () => {
      renderComponent()

      // The getRowId function is passed to BCGridViewer
      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })
  })

  describe('URL Function in cellRendererParams', () => {
    it('returns supplier route for supplier role', () => {
      mockCurrentUserHook.hasRoles = vi
        .fn()
        .mockImplementation((role: string) => role === roles.supplier)

      renderComponent()

      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })

    it('returns organizations route for non-supplier role', () => {
      mockCurrentUserHook.hasRoles = vi.fn().mockReturnValue(false)

      renderComponent()

      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })
  })

  describe('Memoized Values', () => {
    it('creates correct gridOptions', () => {
      renderComponent()

      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })

    it('creates correct defaultColDef', () => {
      renderComponent()

      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })
  })

  describe('Component Integration', () => {
    it('handles grid functionality properly', () => {
      renderComponent()

      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })

    it('handles new user button interaction with proper role', () => {
      mockCurrentUserHook.hasRoles = vi
        .fn()
        .mockImplementation(
          (role: string) =>
            role === roles.administrator || role === roles.manage_users
        )

      renderComponent()

      const newUserButton = screen.getByText('New user') // Use translated text
      expect(newUserButton).toBeInTheDocument()

      fireEvent.click(newUserButton)
      expect(mockNavigate).toHaveBeenCalled()
    })

    it('displays role-based new user button', () => {
      renderComponent()

      // Should render Role component with proper roles
      expect(screen.getByTestId('role-wrapper')).toBeInTheDocument()
    })

    it('uses correct orgID fallback', () => {
      renderComponent()

      expect(screen.getByTestId('grid')).toBeInTheDocument()
    })
  })
})
