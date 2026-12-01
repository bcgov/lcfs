import { render, screen } from '@testing-library/react'
import type { ComponentProps, HTMLAttributes, ReactNode } from 'react'
import { describe, it, expect, vi } from 'vite-plus/test'
import ThemeProvider from '@mui/material/styles/ThemeProvider'
import type { ToolbarProps } from '@mui/material/Toolbar'
import type { IconProps } from '@mui/material/Icon'
import type { PopupState } from 'material-ui-popup-state/hooks'
import theme from '@/themes'
import HeaderBar from '@/components/BCNavbar/components/HeaderBar'
import type { NavbarContextData } from '@/components/BCNavbar/types'

// Mock heavy image assets so they don't cause import errors
vi.mock('@/assets/images/logo-banner.svg', () => ({
  default: 'logo-banner.svg'
}))

// Mock MUI components used inside HeaderBar so the test does not require a
// full theme setup for Toolbar / Icon internals.
vi.mock('@mui/material/Toolbar', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@mui/material/Toolbar')>()
  return {
    ...actual,
    default: ({ children, ...props }: ToolbarProps) => {
      delete props.sx
      return (
        <div data-test="toolbar" {...props}>
          {children}
        </div>
      )
    }
  }
})

vi.mock('@mui/material/Icon', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@mui/material/Icon')>()
  return {
    ...actual,
    default: ({ children, fontSize }: IconProps) => (
      <span data-test="menu-icon" data-fontsize={fontSize}>
        {children}
      </span>
    )
  }
})

vi.mock('@/components/BCBox', () => ({
  __esModule: true,
  default: ({
    children,
    className,
    ...props
  }: HTMLAttributes<HTMLDivElement> & {
    children?: ReactNode
    component?: unknown
    sx?: unknown
    display?: unknown
  }) => {
    delete props.component
    delete props.sx
    delete props.display
    return (
      <div className={className} {...props}>
        {children}
      </div>
    )
  }
}))

vi.mock('@/components/BCTypography', () => ({
  __esModule: true,
  default: ({
    children,
    variant,
    className,
    ...props
  }: HTMLAttributes<HTMLSpanElement> & {
    children?: ReactNode
    variant?: string
    component?: unknown
    color?: unknown
    sx?: unknown
  }) => {
    delete props.component
    delete props.color
    delete props.sx
    return (
      <span className={className} data-variant={variant} {...props}>
        {children}
      </span>
    )
  }
}))

// Minimal popup-state stub; HeaderBar calls bindTrigger(popupState) to attach
// open/close handlers to the mobile hamburger icon container.
const makePopupState = (isOpen = false): PopupState => ({
  isOpen,
  open: vi.fn(),
  close: vi.fn(),
  toggle: vi.fn(),
  setOpen: vi.fn(),
  onBlur: vi.fn(),
  onMouseLeave: vi.fn(),
  anchorEl: undefined,
  anchorPosition: undefined,
  setAnchorEl: vi.fn(),
  setAnchorElUsed: false,
  disableAutoFocus: false,
  popupId: 'test-popup',
  variant: 'popover',
  _openEventType: undefined,
  _childPopupState: undefined,
  _setChildPopupState: vi.fn()
})

const baseData: NavbarContextData = {
  title: 'Low Carbon Fuel Standard',
  beta: false,
  routes: [],
  headerRightPart: null,
  menuRightPart: null
}

const renderHeader = (
  overrides: Partial<ComponentProps<typeof HeaderBar>> = {}
) => {
  const props = {
    data: baseData,
    popupState: makePopupState(),
    isMobileView: false,
    ...overrides
  }
  return render(
    <ThemeProvider theme={theme}>
      <HeaderBar {...props} />
    </ThemeProvider>
  )
}

describe('HeaderBar', () => {
  it('renders the BC Government logo image', () => {
    renderHeader()
    const logo = screen.getByAltText('BC Government')
    expect(logo).toBeInTheDocument()
    expect(logo).toHaveAttribute('src', 'logo-banner.svg')
  })

  it('renders the application title', () => {
    renderHeader()
    expect(screen.getByText('Low Carbon Fuel Standard')).toBeInTheDocument()
  })

  it('renders a "Beta" label when beta is true', () => {
    renderHeader({ data: { ...baseData, beta: true } })
    expect(screen.getByText('Beta')).toBeInTheDocument()
  })

  it('does not render a "Beta" label when beta is false', () => {
    renderHeader({ data: { ...baseData, beta: false } })
    expect(screen.queryByText('Beta')).not.toBeInTheDocument()
  })

  it('renders the headerRightPart content when provided', () => {
    const rightPart = <span data-test="right-part">User Info</span>
    renderHeader({ data: { ...baseData, headerRightPart: rightPart } })
    expect(screen.getByTestId('right-part')).toBeInTheDocument()
  })

  it('renders a menu icon for mobile navigation toggle', () => {
    renderHeader({ isMobileView: true })
    expect(screen.getByTestId('menu-icon')).toBeInTheDocument()
  })

  it('shows a "menu" icon when the popup is closed', () => {
    renderHeader({ popupState: makePopupState(false) })
    expect(screen.getByTestId('menu-icon')).toHaveTextContent('menu')
  })

  it('shows a "close" icon when the popup is open', () => {
    renderHeader({ popupState: makePopupState(true) })
    expect(screen.getByTestId('menu-icon')).toHaveTextContent('close')
  })

  it('renders within a Toolbar container', () => {
    renderHeader()
    expect(screen.getByTestId('toolbar')).toBeInTheDocument()
  })
})
