import { describe, expect, vi, beforeEach, afterEach } from 'vite-plus/test'
import { fireEvent, screen, waitFor } from '@testing-library/react'
import { createElement } from 'react'
import { test } from '@/tests/utils/fixtures'
import { OrganizationsMissingReports } from '../OrganizationsMissingReports'
import { overdueCompliancePeriods } from '@/hooks/useComplianceReports'
import type { BCGridViewerProps } from '@/components/BCDataGrid/types'
import { OrgTypeRenderer } from '@/utils/grid/cellRenderers'

const { mockGet, mockPost, mockGrid } = vi.hoisted(() => ({
  mockGet: vi.fn(),
  mockPost: vi.fn(),
  mockGrid: vi.fn()
}))

vi.mock('@/services/useApiService', () => ({
  useApiService: () => ({ get: mockGet, post: mockPost })
}))

vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: (props: BCGridViewerProps) => {
    mockGrid(props)
    const rows = props.queryData?.data?.organizations
    const row = Array.isArray(rows) ? rows[0] : undefined
    const nameRenderer = props.columnDefs?.find(
      (col) => col.field === 'name'
    )?.cellRenderer
    const periodsRenderer = props.columnDefs?.find(
      (col) => col.field === 'submittedPeriods'
    )?.cellRenderer
    const typeCol = props.columnDefs?.find((col) => col.field === 'orgType')
    return (
      <div data-testid="results-grid">
        {row && createElement(nameRenderer, { data: row })}
        {row &&
          createElement(typeCol?.cellRenderer, {
            ...typeCol?.cellRendererParams,
            data: row,
            node: { id: String(row.organizationId) },
            colDef: {}
          })}
        {row && createElement(periodsRenderer, { value: row.submittedPeriods })}
        <button
          onClick={() =>
            props.onPaginationChange?.({
              ...props.paginationOptions,
              page: 2,
              sortOrders: [{ field: 'name', direction: 'desc' }],
              filters: [
                {
                  field: 'orgType',
                  filterType: 'text',
                  type: 'equals',
                  filter: 'aggregator'
                }
              ]
            })
          }
        >
          Next page
        </button>
      </div>
    )
  }
}))

describe('OrganizationsMissingReports', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'ResizeObserver',
      class {
        observe() {}
        unobserve() {}
        disconnect() {}
      }
    )
    mockGet.mockReset()
    mockPost.mockReset()
    mockGrid.mockReset()
    const periods = [
      { compliancePeriodId: 99, description: '2099' },
      { compliancePeriodId: 2, description: '2025' },
      { compliancePeriodId: 1, description: '2024' }
    ]
    mockGet.mockResolvedValue({ data: periods })
    mockPost.mockImplementation((_url, pagination) =>
      Promise.resolve({
        data: {
          periods,
          pagination: { ...pagination, total: 11 },
          organizations:
            pagination.page === 1
              ? [
                  {
                    organizationId: 10,
                    organizationCode: 'EX10',
                    name: 'Example Fuel Co',
                    orgType: { orgType: 'fuel_supplier' },
                    orgTypes: [
                      { orgType: 'fuel_supplier' },
                      { orgType: 'aggregator' }
                    ],
                    submittedPeriods: [
                      { compliancePeriodId: 1, description: '2017' },
                      { compliancePeriodId: 2, description: '2018' },
                      { compliancePeriodId: 3, description: '2019' },
                      { compliancePeriodId: 4, description: '2021' },
                      { compliancePeriodId: 5, description: '2023' },
                      { compliancePeriodId: 6, description: '2024' },
                      { compliancePeriodId: 7, description: '2026' }
                    ]
                  }
                ]
              : []
        }
      })
    )
  })
  afterEach(() => vi.unstubAllGlobals())

  test('sends selection, name, grid pagination, sorting and filters to the server', async ({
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
    expect(mockGet).toHaveBeenCalledWith('/reports/compliance-periods')
    expect(
      screen.queryByRole('option', { name: '2099' })
    ).not.toBeInTheDocument()
    expect(screen.getByRole('option', { name: '2025' })).toBeInTheDocument()
    expect(select.closest('.MuiFormControl-root')?.parentElement).toHaveStyle({
      paddingTop: '24px'
    })
    expect(screen.queryByTestId('results-grid')).not.toBeInTheDocument()
    fireEvent.change(select, { target: { value: '2' } })
    const link = await screen.findByRole('link', { name: 'Example Fuel Co' })
    expect(link).toHaveAttribute('href', '/organizations/10')
    expect(await screen.findByText('Supplier')).toBeInTheDocument()
    expect(screen.getByText('+1')).toBeInTheDocument()
    expect(screen.getByText('Supplier').closest('a')).toHaveAttribute(
      'href',
      '/organizations/10'
    )
    const gridProps = mockGrid.mock.lastCall?.[0] as BCGridViewerProps
    expect(
      gridProps.columnDefs?.find((col) => col.field === 'orgType')?.cellRenderer
    ).toBe(OrgTypeRenderer)
    expect(
      gridProps.columnDefs?.some((col) => col.field === 'organizationCode')
    ).toBe(false)
    for (const label of ['2017-2019', '2021', '2023-2024', '2026']) {
      expect(
        screen.getByText(label).closest('.MuiChip-root')
      ).toBeInTheDocument()
    }
    expect(mockPost).toHaveBeenCalledWith(
      '/reports/organizations-missing-reports',
      expect.objectContaining({ page: 1, size: 10 }),
      { params: { selected_period_id: 2, organization_name: '' } }
    )
    fireEvent.click(screen.getByText('Next page'))
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith(
        '/reports/organizations-missing-reports',
        expect.objectContaining({
          page: 2,
          sortOrders: [{ field: 'name', direction: 'desc' }],
          filters: [
            {
              field: 'orgType',
              filterType: 'text',
              type: 'equals',
              filter: 'aggregator'
            }
          ]
        }),
        expect.anything()
      )
    )
    fireEvent.change(
      screen.getByLabelText('missingReportOrganizations.filterOrganization'),
      {
        target: { value: 'Example' }
      }
    )
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith(
        '/reports/organizations-missing-reports',
        expect.objectContaining({ page: 1, size: 10 }),
        { params: { selected_period_id: 2, organization_name: 'Example' } }
      )
    )
    fireEvent.change(select, { target: { value: '1' } })
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith(
        '/reports/organizations-missing-reports',
        expect.objectContaining({ page: 1, size: 10 }),
        { params: { selected_period_id: 1, organization_name: 'Example' } }
      )
    )
  })

  test('only shows periods past the Vancouver March 31 deadline', () => {
    const periods = [
      { compliancePeriodId: 3, description: '2026' },
      { compliancePeriodId: 2, description: '2025' },
      { compliancePeriodId: 1, description: '2024 Compliance Period' },
      { compliancePeriodId: 4, description: 'Unknown' }
    ]
    expect(
      overdueCompliancePeriods(periods, new Date('2027-04-01T06:59:59Z')).map(
        (period) => period.compliancePeriodId
      )
    ).toEqual([2, 1])
    expect(
      overdueCompliancePeriods(periods, new Date('2027-04-01T07:00:00Z')).map(
        (period) => period.compliancePeriodId
      )
    ).toEqual([3, 2, 1])
  })
})
