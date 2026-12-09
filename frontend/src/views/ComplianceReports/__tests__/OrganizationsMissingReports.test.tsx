import {
  describe,
  expect,
  vi,
  beforeEach,
  afterEach,
  onTestFinished
} from 'vite-plus/test'
import { fireEvent, screen, waitFor } from '@testing-library/react'
import { createElement } from 'react'
import { test } from '@/tests/utils/fixtures'
import { OrganizationsMissingReports } from '../OrganizationsMissingReports'
import type { BCGridViewerProps } from '@/components/BCDataGrid/types'
import { OrgTypeRenderer } from '@/utils/grid/cellRenderers'
import reportTranslations from '@/assets/locales/en/reports.json'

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
      <div data-test="results-grid">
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
        <button onClick={props.onClearFilters}>Clear filters</button>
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
      { compliancePeriodId: 2, description: '2025' },
      { compliancePeriodId: 1, description: '2024' },
      { compliancePeriodId: 3, description: '2018' }
    ]
    mockGet.mockImplementation((url) =>
      Promise.resolve({
        data:
          url === '/organizations/names/all'
            ? [
                { organizationId: 10, name: 'Example Fuel Co' },
                { organizationId: 11, name: 'Example Fuel Co North' }
              ]
            : periods
      })
    )
    mockPost.mockImplementation((_url, pagination, config) =>
      Promise.resolve({
        data: {
          periods,
          selectedPeriod:
            periods.find(
              (period) =>
                period.compliancePeriodId === config.params.selected_period_id
            ) ?? null,
          previousPeriod:
            config.params.selected_period_id === 2
              ? { compliancePeriodId: 4, description: '2023' }
              : config.params.selected_period_id === 1
                ? { compliancePeriodId: 3, description: '2018' }
                : null,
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

  test('highlights the selected year comparison and hides it for all periods', async ({
    render,
    query,
    theme,
    localization,
    router,
    i18n
  }) => {
    i18n.instance.addResourceBundle(
      'en',
      'report',
      reportTranslations,
      true,
      true
    )
    onTestFinished(() => {
      i18n.instance.removeResourceBundle('en', 'report')
    })
    render(<OrganizationsMissingReports />, [
      query,
      theme,
      localization,
      router,
      i18n
    ])
    expect(
      screen.getByRole('heading', {
        name: 'Compliance report submission history'
      })
    ).toBeInTheDocument()
    expect(reportTranslations.tabs.organizationsMissingReports).toBe(
      'Compliance report submission history'
    )
    const select = await screen.findByLabelText('Compliance period')
    expect(select.closest('.MuiFormControl-root')?.parentElement).toHaveStyle({
      paddingTop: '24px'
    })
    expect(select.closest('.MuiOutlinedInput-root')).toHaveStyle({
      height: '48px'
    })
    const orgInput = screen.getByLabelText('Organization name')
    expect(orgInput.closest('.MuiOutlinedInput-root')).toHaveStyle({
      height: '48px'
    })
    expect(orgInput.closest('.MuiAutocomplete-root')).toHaveStyle({
      width: '320px'
    })
    fireEvent.change(select, { target: { value: '2' } })
    expect(
      await screen.findByText(
        'The organizations below did not submit for 2025, but submitted for 2023.'
      )
    ).toBeInTheDocument()
    fireEvent.change(select, { target: { value: '1' } })
    expect(
      await screen.findByText(
        'The organizations below did not submit for 2024, but submitted for 2018.'
      )
    ).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Organization name'), {
      target: { value: 'Example Fuel Co' }
    })
    fireEvent.click(
      await screen.findByRole('option', { name: 'Example Fuel Co' })
    )
    fireEvent.change(select, { target: { value: '' } })
    expect(screen.getByTestId('results-grid')).toBeInTheDocument()
    expect(
      screen.queryByText(/The organizations below did not submit/)
    ).not.toBeInTheDocument()
  })

  test('shows submission history for an organization without a period', async ({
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
    const orgInput = await screen.findByLabelText(
      'missingReportOrganizations.filterOrganization'
    )
    const select = await screen.findByLabelText(
      'missingReportOrganizations.selectPeriod'
    )
    expect(select).toHaveValue('')
    expect(
      screen.getByText('missingReportOrganizations.selectPeriod', {
        selector: 'label'
      })
    ).toHaveAttribute('data-shrink', 'true')
    fireEvent.change(orgInput, { target: { value: 'Example Fuel Co' } })
    fireEvent.click(
      await screen.findByRole('option', { name: 'Example Fuel Co' })
    )
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith(
        '/reports/organizations-missing-reports',
        expect.objectContaining({ page: 1 }),
        { params: { selected_period_id: undefined, organization_id: 10 } }
      )
    )
    expect(
      await screen.findByRole('link', { name: 'Example Fuel Co' })
    ).toBeInTheDocument()
    for (const year of ['2017-2019', '2021', '2023-2024', '2026']) {
      expect(screen.getByText(year)).toBeInTheDocument()
    }
    fireEvent.change(select, { target: { value: '2' } })
    fireEvent.change(select, { target: { value: '' } })
    expect(select).toHaveValue('')
    expect(
      screen.getByText('missingReportOrganizations.selectPeriod', {
        selector: 'label'
      })
    ).toHaveAttribute('data-shrink', 'true')
    fireEvent.click(screen.getByText('Clear filters'))
    await waitFor(() =>
      expect(screen.queryByTestId('results-grid')).not.toBeInTheDocument()
    )
  })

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
    expect(mockGet).toHaveBeenCalledWith('/reports/compliance-periods', {
      params: { overdue_for_missing_reports: true }
    })
    expect(screen.getByRole('option', { name: '2025' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '2018' })).toBeInTheDocument()
    const orgInput = screen.getByLabelText(
      'missingReportOrganizations.filterOrganization'
    )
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
      { params: { selected_period_id: 2, organization_id: undefined } }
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
    fireEvent.change(orgInput, { target: { value: 'Example Fuel Co' } })
    fireEvent.click(
      await screen.findByRole('option', { name: 'Example Fuel Co' })
    )
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith(
        '/reports/organizations-missing-reports',
        expect.objectContaining({ page: 1, size: 10 }),
        { params: { selected_period_id: 2, organization_id: 10 } }
      )
    )
    expect(mockGet).toHaveBeenCalledWith('/organizations/names/all')
    expect(
      mockGrid.mock.lastCall?.[0].filterToolbarConfig.additionalPills
    ).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ value: 'Example Fuel Co' })
      ])
    )
    fireEvent.change(select, { target: { value: '1' } })
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith(
        '/reports/organizations-missing-reports',
        expect.objectContaining({ page: 1, size: 10 }),
        { params: { selected_period_id: 1, organization_id: 10 } }
      )
    )
    fireEvent.click(screen.getByText('Clear filters'))
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith(
        '/reports/organizations-missing-reports',
        expect.objectContaining({ page: 1, filters: [] }),
        { params: { selected_period_id: 1, organization_id: undefined } }
      )
    )
    expect(orgInput).toHaveValue('')
  })
})
