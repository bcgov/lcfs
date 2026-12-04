import type {
  CSSProperties,
  HTMLAttributes,
  MouseEventHandler,
  ReactNode
} from 'react'
import { screen, fireEvent } from '@testing-library/react'
import { vi, describe, expect, beforeEach } from 'vite-plus/test'
import { useNavigate } from 'react-router-dom'
import { ROUTES } from '@/routes/routes'
import { roles } from '@/constants/roles'
import { CONFIG } from '@/constants/config'
import { test } from '@/tests/utils/fixtures'
import AdminLinksCard from '../AdminLinksCard'

const translationMock = vi.hoisted(() => ({
  t: vi.fn<(key: string) => string>(),
  useTranslation: vi.fn<() => { t: (key: string) => string }>()
}))

type MockComponentProps = Omit<
  HTMLAttributes<HTMLDivElement>,
  'title' | 'color'
> & {
  title?: ReactNode
  content?: ReactNode
  children?: ReactNode
  component?: string
  color?: string
  icon?: string
  variant?: string
  sx?: CSSProperties
  alignItems?: string
  message?: ReactNode
  onClick?: MouseEventHandler<HTMLButtonElement>
  style?: CSSProperties
  'aria-hidden'?: boolean | 'true' | 'false'
}

// Import after mocks are set up

// Mock dependencies
vi.mock('react-router-dom', () => ({
  ...vi.importActual('react-router-dom'),
  useNavigate: vi.fn()
}))

vi.mock('react-i18next', () => ({
  useTranslation: translationMock.useTranslation
}))

vi.mock('@/utils/withRole', () => ({
  __esModule: true,
  default: vi.fn((Component: React.ComponentType) => Component)
}))

const mockHasRoles = vi.fn<(role: string) => boolean>()
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    hasRoles: mockHasRoles
  })
}))

// Mock components
vi.mock('@/components/BCWidgetCard/BCWidgetCard', () => ({
  __esModule: true,
  default: ({ component, color, icon, title, content }: MockComponentProps) => (
    <div
      data-test="bc-widget-card"
      data-component={component}
      data-color={color}
      data-icon={icon}
    >
      <div data-test="widget-title">{title}</div>
      <div data-test="widget-content">{content}</div>
    </div>
  )
}))

vi.mock('@/components/BCTypography', () => ({
  __esModule: true,
  default: ({
    variant,
    component,
    color,
    sx,
    children
  }: MockComponentProps) => (
    <span
      data-test="bc-typography"
      data-variant={variant}
      data-component={component}
      data-color={color}
      style={sx}
    >
      {children}
    </span>
  )
}))

vi.mock('@mui/material/List', () => ({
  default: ({ component, sx, children }: MockComponentProps) => (
    <div data-test="mui-list" data-component={component} style={sx}>
      {children}
    </div>
  )
}))

vi.mock('@mui/material/ListItemButton', () => ({
  default: ({
    component,
    alignItems,
    onClick,
    children
  }: MockComponentProps) => (
    <button
      data-test="mui-list-item-button"
      data-component={component}
      data-align-items={alignItems}
      onClick={onClick}
    >
      {children}
    </button>
  )
}))

describe('AdminLinksCard Component', () => {
  const mockNavigate = vi.fn()
  const mockT = translationMock.t
  mockT.mockImplementation((key: string): string => {
    const translations: Record<string, string> = {
      'dashboard:adminLinks.administration': 'Administration',
      'dashboard:adminLinks.mngGovUsrsLabel': 'Manage Government Users',
      'dashboard:adminLinks.addEditOrgsLabel': 'Add/Edit Organizations',
      'dashboard:adminLinks.usrActivity': 'User Activity',
      'dashboard:adminLinks.loginScreenBackground': 'Login Screen Background'
    }
    return translations[key] || key
  })

  beforeEach(() => {
    vi.resetAllMocks()
    mockT.mockImplementation((key: string): string => {
      const translations: Record<string, string> = {
        'dashboard:adminLinks.administration': 'Administration',
        'dashboard:adminLinks.mngGovUsrsLabel': 'Manage Government Users',
        'dashboard:adminLinks.addEditOrgsLabel': 'Add/Edit Organizations',
        'dashboard:adminLinks.usrActivity': 'User Activity',
        'dashboard:adminLinks.loginScreenBackground': 'Login Screen Background'
      }
      return translations[key] || key
    })
    vi.mocked(useNavigate).mockReturnValue(mockNavigate)
    translationMock.useTranslation.mockReturnValue({ t: translationMock.t })
    CONFIG.feature_flags.publicMarketData = false
    // Default: user has both Administrator and System Admin roles so all
    // admin links (including the System Admin-only login background) show.
    mockHasRoles.mockImplementation(
      (role) => role === roles.administrator || role === roles.system_admin
    )
  })

  test('renders the component with correct structure', ({ render, query }) => {
    render(<AdminLinksCard />, [query])

    expect(screen.getByTestId('bc-widget-card')).toBeInTheDocument()
    expect(screen.getByTestId('widget-title')).toHaveTextContent(
      'Administration'
    )
    expect(screen.getByTestId('mui-list')).toBeInTheDocument()
  })

  test('renders all admin links correctly', ({ render, query }) => {
    render(<AdminLinksCard />, [query])

    expect(screen.getByText('Manage Government Users')).toBeInTheDocument()
    expect(screen.getByText('Add/Edit Organizations')).toBeInTheDocument()
    expect(screen.getByText('User Activity')).toBeInTheDocument()
    expect(screen.getByText('Credit market data')).toBeInTheDocument()
    expect(screen.getByText('Login Screen Background')).toBeInTheDocument()

    const listItemButtons = screen.getAllByTestId('mui-list-item-button')
    expect(listItemButtons).toHaveLength(5)
  })

  test('uses correct translation keys', ({ render, query }) => {
    render(<AdminLinksCard />, [query])

    expect(mockT).toHaveBeenCalledWith('dashboard:adminLinks.administration')
    expect(mockT).toHaveBeenCalledWith('dashboard:adminLinks.mngGovUsrsLabel')
    expect(mockT).toHaveBeenCalledWith('dashboard:adminLinks.addEditOrgsLabel')
    expect(mockT).toHaveBeenCalledWith('dashboard:adminLinks.usrActivity')
    expect(mockT).toHaveBeenCalledWith(
      'dashboard:adminLinks.loginScreenBackground'
    )
  })

  test('navigates to admin users list when first link is clicked', ({
    render,
    query
  }) => {
    render(<AdminLinksCard />, [query])

    const manageUsersButton = screen
      .getByText('Manage Government Users')
      .closest('button')
    if (!manageUsersButton) throw new Error('Manage users button was not found')
    fireEvent.click(manageUsersButton)

    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.ADMIN.USERS.LIST)
  })

  test('navigates to organizations list when second link is clicked', ({
    render,
    query
  }) => {
    render(<AdminLinksCard />, [query])

    const organizationsButton = screen
      .getByText('Add/Edit Organizations')
      .closest('button')
    if (!organizationsButton)
      throw new Error('Organizations button was not found')
    fireEvent.click(organizationsButton)

    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.ORGANIZATIONS.LIST)
  })

  test('navigates to user activity when third link is clicked', ({
    render,
    query
  }) => {
    render(<AdminLinksCard />, [query])

    const userActivityButton = screen
      .getByText('User Activity')
      .closest('button')
    if (!userActivityButton)
      throw new Error('User activity button was not found')
    fireEvent.click(userActivityButton)

    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.ADMIN.USER_ACTIVITY)
  })

  test('renders BCWidgetCard with correct props', ({ render, query }) => {
    render(<AdminLinksCard />, [query])

    const widgetCard = screen.getByTestId('bc-widget-card')
    expect(widgetCard).toHaveAttribute('data-component', 'div')
    expect(widgetCard).toHaveAttribute('data-color', 'nav')
    expect(widgetCard).toHaveAttribute('data-icon', 'admin')
  })

  test('renders List component with correct props', ({ render, query }) => {
    render(<AdminLinksCard />, [query])

    const list = screen.getByTestId('mui-list')
    expect(list).toHaveAttribute('data-component', 'div')
    expect(list).toHaveStyle({ maxWidth: '100%' })
  })

  test('renders ListItemButton components with correct props', ({
    render,
    query
  }) => {
    render(<AdminLinksCard />, [query])

    const listItemButtons = screen.getAllByTestId('mui-list-item-button')

    listItemButtons.forEach((button) => {
      expect(button).toHaveAttribute('data-component', 'a')
      expect(button).toHaveAttribute('data-align-items', 'flex-start')
    })
  })

  test('renders BCTypography components with correct props', ({
    render,
    query
  }) => {
    render(<AdminLinksCard />, [query])

    const typographyElements = screen.getAllByTestId('bc-typography')

    typographyElements.forEach((element) => {
      expect(element).toHaveAttribute('data-variant', 'subtitle2')
      expect(element).toHaveAttribute('data-component', 'p')
      expect(element).toHaveAttribute('data-color', 'link')
    })
  })

  test('applies withRole HOC during component initialization', ({
    render,
    query
  }) => {
    render(<AdminLinksCard />, [query])

    // Component should render successfully, indicating withRole mock worked
    expect(screen.getByTestId('bc-widget-card')).toBeInTheDocument()
  })

  test('creates adminLinks array with useMemo hook', ({ render, query }) => {
    render(<AdminLinksCard />, [query])

    // Verify that all expected links are present by checking navigation calls
    const buttons = screen.getAllByTestId('mui-list-item-button')

    // Click each button to verify the routes are set up correctly
    fireEvent.click(buttons[0])
    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.ADMIN.USERS.LIST)

    fireEvent.click(buttons[1])
    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.ORGANIZATIONS.LIST)

    fireEvent.click(buttons[2])
    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.ADMIN.USER_ACTIVITY)

    fireEvent.click(buttons[3])
    expect(mockNavigate).toHaveBeenCalledWith(ROUTES.PUBLIC_MARKET_DATA)

    fireEvent.click(buttons[4])
    expect(mockNavigate).toHaveBeenCalledWith(
      ROUTES.ADMIN.LOGIN_SCREEN_BACKGROUND
    )
  })

  test('uses useTranslation hook with correct namespace', ({
    render,
    query
  }) => {
    render(<AdminLinksCard />, [query])

    expect(translationMock.useTranslation).toHaveBeenCalledWith(['dashboard'])
  })

  test('memoizes adminLinks based on translation function', ({
    render,
    query
  }) => {
    const { rerender } = render(<AdminLinksCard />, [query])

    // Reset mock to track calls from rerender
    mockT.mockClear()

    // Rerender with same translation function
    rerender(<AdminLinksCard />)

    // Translation should be called again since component re-rendered
    expect(mockT).toHaveBeenCalled()
  })

  describe('Role-based link visibility', () => {
    test('hides the login screen background link from administrators without system admin', ({
      render,
      query
    }) => {
      mockHasRoles.mockImplementation((role) => role === roles.administrator)

      render(<AdminLinksCard />, [query])

      expect(screen.getByText('Manage Government Users')).toBeInTheDocument()
      expect(screen.getByText('Add/Edit Organizations')).toBeInTheDocument()
      expect(screen.getByText('User Activity')).toBeInTheDocument()
      expect(screen.getByText('Credit market data')).toBeInTheDocument()
      expect(
        screen.queryByText('Login Screen Background')
      ).not.toBeInTheDocument()

      const listItemButtons = screen.getAllByTestId('mui-list-item-button')
      expect(listItemButtons).toHaveLength(4)
    })

    test('shows only the login screen background link for system admins', ({
      render,
      query
    }) => {
      mockHasRoles.mockImplementation((role) => role === roles.system_admin)

      render(<AdminLinksCard />, [query])

      expect(
        screen.queryByText('Manage Government Users')
      ).not.toBeInTheDocument()
      expect(
        screen.queryByText('Add/Edit Organizations')
      ).not.toBeInTheDocument()
      expect(screen.queryByText('User Activity')).not.toBeInTheDocument()
      expect(screen.queryByText('Credit market data')).not.toBeInTheDocument()
      expect(screen.getByText('Login Screen Background')).toBeInTheDocument()

      const listItemButtons = screen.getAllByTestId('mui-list-item-button')
      expect(listItemButtons).toHaveLength(1)
    })

    test('renders nothing for government users without admin privileges', ({
      render,
      query
    }) => {
      mockHasRoles.mockReturnValue(false)

      const { container } = render(<AdminLinksCard />, [query])

      expect(container).toBeEmptyDOMElement()
    })

    test('shows the credit market data link when the public market data flag is enabled', ({
      render,
      query
    }) => {
      CONFIG.feature_flags.publicMarketData = true
      mockHasRoles.mockReturnValue(false)

      render(<AdminLinksCard />, [query])

      expect(screen.getByText('Credit market data')).toBeInTheDocument()
      const linkButton = screen
        .getByText('Credit market data')
        .closest('button')
      if (!linkButton)
        throw new Error('Credit market data button was not found')
      fireEvent.click(linkButton)
      expect(mockNavigate).toHaveBeenCalledWith(ROUTES.PUBLIC_MARKET_DATA)
    })
  })
})
