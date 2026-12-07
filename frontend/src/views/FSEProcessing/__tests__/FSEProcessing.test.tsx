import React from 'react'
import type { RenderOptions, RenderResult } from '@testing-library/react'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'
import { screen } from '@testing-library/react'
import { FSEProcessing } from '../FSEProcessing'
import { test } from '@/tests/utils/fixtures'

const mocks = vi.hoisted(() => ({
  useCurrentUser: vi.fn(),
  useFSEProcessing: vi.fn()
}))

let render: (
  ui: React.ReactNode,
  options?: Omit<RenderOptions, 'wrapper'>
) => RenderResult
const it = (name: string, fn: () => void) =>
  test(name, ({ render: fixtureRender, theme }) => {
    render = (ui, options) => fixtureRender(ui, [theme], options)
    return fn()
  })

const mockNavigate = vi.fn()

vi.mock('react-router-dom', () => ({
  useNavigate: () => mockNavigate,
  useLocation: () => ({ pathname: '/compliance-reporting/fse-processing/123' }),
  useParams: () => ({ siteId: '123' })
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key
  })
}))

vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: mocks.useCurrentUser
}))

vi.mock('@/hooks/useFSEProcessing', () => ({
  useFSEProcessing: mocks.useFSEProcessing
}))

vi.mock('@/components/BCButton', () => ({
  __esModule: true,
  default: ({
    children,
    onClick,
    startIcon,
    endIcon,
    ...props
  }: React.ComponentProps<'button'> & {
    startIcon?: React.ReactNode
    endIcon?: React.ReactNode
  }) => (
    <button type="button" onClick={onClick} {...props}>
      {startIcon}
      {children}
      {endIcon}
    </button>
  )
}))

vi.mock('@/components/BCAlert', () => ({
  __esModule: true,
  default: ({ children }: { children: React.ReactNode }) => (
    <div>{children}</div>
  ),
  BCAlert2: React.forwardRef(function BCAlert2Mock() {
    return <div data-testid="alert-box" />
  })
}))

vi.mock('@/components/Loading', () => ({
  __esModule: true,
  default: () => <div>Loading...</div>
}))

vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: () => <div data-testid="bc-grid-viewer" />
}))

vi.mock('../components/BulkProcessingModals', () => ({
  BulkProcessingModals: () => <div data-testid="bulk-processing-modals" />
}))

describe('FSEProcessing', () => {
  beforeEach(() => {
    vi.clearAllMocks()

    mocks.useFSEProcessing.mockImplementation((siteId: string | undefined) => {
      if (siteId) {
        return {
          data: {
            site: {
              site_name: 'Test Site',
              status: 'Submitted',
              version: 1,
              site_code: 'SITE-001',
              organization: 'Test Org',
              site_address: '123 Main St',
              city: 'Victoria',
              postal_code: 'V8V 1A1',
              intended_uses: []
            },
            equipment: {
              items: [
                {
                  charging_equipment_id: 1,
                  status: 'Submitted',
                  registration_number: 'REG-001'
                }
              ],
              total_count: 1
            }
          },
          isPending: false,
          isLoading: false,
          isError: false,
          error: null,
          refetch: vi.fn()
        }
      }

      return {
        validateEquipment: vi.fn(),
        returnToDraft: vi.fn(),
        data: undefined,
        isPending: false,
        isLoading: false,
        isError: false,
        error: null,
        refetch: vi.fn(),
        isValidating: false,
        isReturningToDraft: false
      }
    })
  })

  it('hides return-to-draft action for BCeID users', () => {
    mocks.useCurrentUser.mockReturnValue({
      hasAnyRole: vi.fn(() => false)
    })

    render(<FSEProcessing />)

    expect(
      screen.queryByRole('button', { name: 'Return selected to draft' })
    ).not.toBeInTheDocument()
  })

  it('shows return-to-draft action for IDIR users', () => {
    mocks.useCurrentUser.mockReturnValue({
      hasAnyRole: vi.fn(() => true)
    })

    render(<FSEProcessing />)

    expect(
      screen.getByRole('button', { name: 'Return selected to draft' })
    ).toBeInTheDocument()
  })
})
