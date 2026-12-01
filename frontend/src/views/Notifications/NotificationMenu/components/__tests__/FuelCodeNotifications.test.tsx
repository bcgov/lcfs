import 'react'
import '@testing-library/react'
import { vi } from 'vite-plus/test'
import '@tanstack/react-query'
import '@mui/material/styles/ThemeProvider'
import '@/themes'
import '../Notifications'
import type { ReactNode, ButtonHTMLAttributes } from 'react'

// Import actual routes mapping
import { routesMapping } from '../_schema'
import { ROUTES } from '@/routes/routes'

// Mock dependencies

// Mock dependencies
const navigateMock = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual =
    await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return { ...actual, useNavigate: () => navigateMock }
})

vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    data: {
      isGovernmentUser: true,
      roles: [{ name: 'Analyst' }]
    }
  })
}))

const refetchMock = vi.fn()
const markAsReadMutateMock = vi.fn()
const deleteMutateMock = vi.fn()

vi.mock('@/hooks/useNotifications', () => ({
  useGetNotificationMessages: () => ({ refetch: refetchMock }),
  useMarkNotificationAsRead: () => ({ mutate: markAsReadMutateMock }),
  useDeleteNotificationMessages: () => ({ mutate: deleteMutateMock })
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key
  })
}))

vi.mock('@/components/BCButton', () => ({
  default: ({
    children,
    ...props
  }: ButtonHTMLAttributes<HTMLButtonElement> & {
    children?: ReactNode
    'data-test'?: string
  }) => (
    <button
      data-test={props['data-test']}
      data-testid={props['data-test']}
      {...props}
    >
      {children}
    </button>
  )
}))

vi.mock('@/components/ClearFiltersButton', () => ({
  ClearFiltersButton: ({ onClick }: { onClick?: () => void }) => (
    <button onClick={onClick}>Clear Filters</button>
  )
}))

vi.mock('../_schema', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../_schema')>()
  return {
    ...actual,
    columnDefs: () => [],
    // Use the actual routesMapping function
    routesMapping: actual.routesMapping
  }
})

// Helper to create wrapper with QueryClient and Theme

describe('Fuel Code Notifications', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('Routing Logic', () => {
    it('correctly maps fuel code notification types to routes', () => {
      const currentUser = { isGovernmentUser: true }
      const mapping = routesMapping(currentUser)

      expect(mapping['Fuel Code Recommended']).toBe(ROUTES.FUEL_CODES.EDIT)
      expect(mapping['Fuel Code Approved']).toBe(ROUTES.FUEL_CODES.EDIT)
      expect(mapping['Fuel Code Returned']).toBe(ROUTES.FUEL_CODES.EDIT)
      expect(mapping['Fuel Code Draft']).toBe(ROUTES.FUEL_CODES.EDIT)
      expect(mapping['Fuel Code Status Update']).toBe(ROUTES.FUEL_CODES.EDIT)
    })
  })

  describe('Notification Type Display', () => {
    it('displays correct notification type for fuel code statuses', () => {
      const fuelCodeTypes = [
        'Fuel Code Recommended',
        'Fuel Code Approved',
        'Fuel Code Returned'
      ]

      fuelCodeTypes.forEach((type) => {
        const currentUser = { isGovernmentUser: true }
        const mapping = routesMapping(currentUser)
        expect(mapping[type]).toBeDefined()
        expect(mapping[type]).toBe(ROUTES.FUEL_CODES.EDIT)
      })
    })
  })
})
