import { describe, expect, vi, beforeEach } from 'vite-plus/test'
import { screen } from '@testing-library/react'
import { test } from '@/tests/utils/fixtures'
import { OrganizationsMissingReports } from '../OrganizationsMissingReports'

const { mockGet } = vi.hoisted(() => ({ mockGet: vi.fn() }))

vi.mock('@/services/useApiService', () => ({
  useApiService: () => ({ get: mockGet })
}))

describe('OrganizationsMissingReports', () => {
  beforeEach(() => {
    mockGet.mockReset()
    mockGet.mockResolvedValue({
      data: {
        previousPeriod: { compliancePeriodId: 1, description: '2024' },
        currentPeriod: { compliancePeriodId: 2, description: '2025' },
        organizations: [
          {
            organizationId: 10,
            organizationCode: 'EX10',
            name: 'Example Fuel Co'
          }
        ]
      }
    })
  })

  test('renders organization identity and both reporting periods', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<OrganizationsMissingReports />, [
      query,
      theme,
      localization,
      router
    ])

    expect(
      await screen.findByRole('link', { name: 'Example Fuel Co' })
    ).toHaveAttribute('href', '/organizations/10')
    expect(screen.getByText('EX10')).toBeInTheDocument()
    expect(screen.getByText('2024')).toBeInTheDocument()
    expect(screen.getByText('2025')).toBeInTheDocument()
  })
})
