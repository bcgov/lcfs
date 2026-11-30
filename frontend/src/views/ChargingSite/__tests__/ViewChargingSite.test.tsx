import React, { useImperativeHandle, useState } from 'react'
import { describe, expect, vi, beforeEach } from 'vite-plus/test'
import { screen } from '@testing-library/react'
import { ViewChargingSite } from '../ViewChargingSite'
import { test } from '@/tests/utils/fixtures'

import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useGetChargingSiteById } from '@/hooks/useChargingSite'

interface AlertMockHandle {
  triggerAlert: (payload: { message: string; severity: string }) => void
  clearAlert: () => void
}

const asMock = (fn: unknown) =>
  fn as { mockReturnValue: (value: unknown) => void }

const mockNavigate = vi.fn()

vi.mock('react-router-dom', async () => {
  const actual =
    await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return {
    ...actual,
    useParams: () => ({ siteId: '123' }),
    useNavigate: () => mockNavigate
  }
})

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key
  })
}))

vi.mock('@/components/BCAlert', () => ({
  BCAlert2: React.forwardRef<AlertMockHandle, object>(
    function BCAlert2Mock(_props, ref) {
      const [message, setMessage] = useState('')
      useImperativeHandle(ref, () => ({
        triggerAlert: ({ message: nextMessage }) => setMessage(nextMessage),
        clearAlert: () => setMessage('')
      }))
      return <div data-testid="bc-alert">{message}</div>
    }
  )
}))

vi.mock('@/hooks/useCurrentUser')
vi.mock('@/hooks/useChargingSite')
vi.mock('../components/ChargingSiteCard', () => ({
  ChargingSiteCard: () => <div data-testid="charging-site-card">Card</div>
}))
vi.mock('../components/ChargingSiteDocument', () => ({
  ChargingSiteDocument: () => (
    <div data-testid="charging-site-document">Document</div>
  )
}))
vi.mock('../components/ChargingSiteFSEGrid', () => ({
  ChargingSiteFSEGrid: () => (
    <div data-testid="charging-site-fse-grid">FSE Grid</div>
  )
}))

vi.mock('@/components/Loading', () => ({
  default: () => <div data-testid="loading">Loading...</div>
}))

describe('ViewChargingSite', () => {
  const mockChargingSiteData = {
    chargingSiteId: 123,
    siteName: 'Test Site',
    documents: []
  }

  beforeEach(() => {
    vi.clearAllMocks()
    asMock(useCurrentUser).mockReturnValue({
      data: { organization: { organizationId: 1 } },
      isLoading: false,
      hasRoles: vi.fn(),
      hasAnyRole: vi.fn(() => false)
    })
    asMock(useGetChargingSiteById).mockReturnValue({
      data: mockChargingSiteData,
      isLoading: false,
      isError: false,
      refetch: vi.fn()
    })
  })

  test('renders loading state', ({ render, theme, router }) => {
    asMock(useGetChargingSiteById).mockReturnValue({
      data: null,
      isLoading: true,
      isError: false,
      refetch: vi.fn()
    })

    render(<ViewChargingSite />, [theme, router])
    expect(screen.getByText('Loading...')).toBeInTheDocument()
  })

  test('renders error state', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    asMock(useGetChargingSiteById).mockReturnValue({
      data: null,
      isLoading: false,
      isError: true,
      refetch: vi.fn()
    })

    render(<ViewChargingSite />, [query, theme, localization, router])
    expect(screen.getByText('error')).toBeInTheDocument()
  })

  test('renders view charging site with all components for BCeID user', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<ViewChargingSite />, [query, theme, localization, router])

    expect(screen.getByText('viewTitle')).toBeInTheDocument()
    expect(screen.getByText('Card')).toBeInTheDocument()
    expect(screen.getByText('Document')).toBeInTheDocument()
    expect(screen.getByText('FSE Grid')).toBeInTheDocument()
  })

  test('renders IDIR title for government users', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    asMock(useCurrentUser).mockReturnValue({
      data: { organization: { organizationId: 1 } },
      isLoading: false,
      hasRoles: vi.fn(),
      hasAnyRole: vi.fn(() => true)
    })

    render(<ViewChargingSite />, [query, theme, localization, router])
    expect(screen.getByText('idirSitetitle')).toBeInTheDocument()
  })
})
