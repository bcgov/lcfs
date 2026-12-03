import { describe, expect, vi, beforeEach } from 'vite-plus/test'
import { fireEvent, screen, within } from '@testing-library/react'
import { test } from '@/tests/utils/fixtures'
import { OrganizationsMissingReports } from '../OrganizationsMissingReports'

const { mockGet } = vi.hoisted(() => ({ mockGet: vi.fn() }))

vi.mock('@/services/useApiService', () => ({
  useApiService: () => ({ get: mockGet })
}))

describe('OrganizationsMissingReports', () => {
  beforeEach(() => {
    mockGet.mockReset()
    const periods = [
      { compliancePeriodId: 3, description: '2026' },
      { compliancePeriodId: 2, description: '2025' },
      { compliancePeriodId: 1, description: '2024' }
    ]
    mockGet.mockImplementation((_url, config) => {
      const selectedId = config.params.selected_period_id
      return Promise.resolve({
        data: {
          periods,
          selectedPeriod:
            periods.find(
              (period) => period.compliancePeriodId === selectedId
            ) ?? null,
          organizations:
            selectedId === 2
              ? [
                  {
                    organizationId: 10,
                    organizationCode: 'EX10',
                    name: 'Example Fuel Co',
                    submittedPeriods: [periods[2], periods[0]]
                  }
                ]
              : []
        }
      })
    })
  })

  test('selects a period and shows prior and later submitted periods as chips', async ({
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

    const select = await screen.findByLabelText(
      'missingReportOrganizations.selectPeriod'
    )
    expect(
      screen.queryByRole('link', { name: 'Example Fuel Co' })
    ).not.toBeInTheDocument()
    fireEvent.change(select, { target: { value: '2' } })
    const link = await screen.findByRole('link', { name: 'Example Fuel Co' })
    expect(link).toHaveAttribute('href', '/organizations/10')
    expect(screen.getByText('EX10')).toBeInTheDocument()
    const row = link.closest('tr')!
    expect(
      within(row).getByText('2024').closest('.MuiChip-root')
    ).toBeInTheDocument()
    expect(
      within(row).getByText('2026').closest('.MuiChip-root')
    ).toBeInTheDocument()
    expect(within(row).queryByText('2025')).not.toBeInTheDocument()
    expect(mockGet).toHaveBeenCalledWith(
      '/reports/organizations-missing-reports',
      { params: { selected_period_id: 2 } }
    )

    fireEvent.change(select, { target: { value: '1' } })
    expect(
      await screen.findByText('missingReportOrganizations.noResults')
    ).toBeInTheDocument()
    expect(
      screen.queryByRole('link', { name: 'Example Fuel Co' })
    ).not.toBeInTheDocument()
  })
})
