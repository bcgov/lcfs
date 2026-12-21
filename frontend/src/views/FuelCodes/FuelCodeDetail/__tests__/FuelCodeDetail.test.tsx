import 'react'
import { screen } from '@testing-library/react'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'
import { FuelCodeDetail } from '../FuelCodeDetail'
import { test } from '@/tests/utils/fixtures'
import type { BCGridViewerProps } from '@/components/BCDataGrid/types'
import type { useFuelCodePageStore } from '@/stores/useFuelCodePageStore'

const mockGridViewer = vi.fn((_props: BCGridViewerProps) => (
  <div data-test="iterations-grid">Grid</div>
))

vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: (props: BCGridViewerProps) => mockGridViewer(props)
}))

interface ChartMockProps {
  option?: {
    series?: Array<{ name?: string; data?: number[] }>
  }
}

vi.mock('echarts-for-react', () => ({
  default: ({ option }: ChartMockProps) => {
    const seriesName = option?.series?.[0]?.name ?? ''
    const testId = /compliance/i.test(seriesName)
      ? 'compliance-units-chart'
      : 'volume-chart'
    return <div data-test={testId}>{option?.series?.[0]?.data?.join(',')}</div>
  }
}))

vi.mock('@/utils/withRole', () => ({
  default: <Component,>(component: Component) => component
}))

vi.mock('@/views/CarbonIntensity/components/FuelCodesTabs', () => ({
  FuelCodesTabs: () => <div data-test="fuel-code-tabs" />
}))

vi.mock('react-router-dom', async () => ({
  ...(await vi.importActual('react-router-dom')),
  useParams: () => ({ fuelCodeID: '100' })
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const translations: Record<string, string> = {
        'fuelCode:detail.iteration': 'Iteration',
        'fuelCode:detail.iterationsSuffix': 'Iterations',
        'fuelCode:detail.allIterationsTitle': 'All iterations',
        'fuelCode:detail.latestIterationTitle': 'Latest iteration',
        'fuelCode:detail.defaultNotes': 'No notes provided',
        'fuelCode:detail.noVolumeData': 'No volume data',
        'fuelCode:detail.noComplianceUnitsData': 'No compliance unit data',
        'fuelCode:detail.chartAriaDescription': 'Volume over time',
        'fuelCode:detail.complianceUnitsChartAriaDescription':
          'Compliance units over time',
        'fuelCode:detail.totalVolume': 'Total volume',
        'fuelCode:detail.totalComplianceUnits': 'Compliance units',
        'fuelCode:detail.year': 'Year',
        'fuelCode:detail.volumeOverTimeTitle': 'Volume over time',
        'fuelCode:detail.complianceUnitsOverTimeTitle':
          'Compliance units over time',
        'fuelCode:fuelCodeColLabels.status': 'Status',
        'fuelCode:fuelCodeColLabels.prefix': 'Prefix',
        'fuelCode:fuelCodeColLabels.applicationDate': 'Application date',
        'fuelCode:fuelCodeColLabels.approvalDate': 'Approval date',
        'fuelCode:fuelCodeColLabels.effectiveDate': 'Effective date',
        'fuelCode:fuelCodeColLabels.expirationDate': 'Expiry date',
        'fuelCode:noFuelCodesFound': 'No fuel codes found'
      }
      return translations[key] || key
    }
  })
}))

type FuelCodeQueryArgs = [
  fuelCodeId: string | undefined,
  options: { enabled: boolean }
]
const mockUseGetFuelCodeGroup = vi.fn<(...args: FuelCodeQueryArgs) => unknown>()
const mockUseGetFuelCode = vi.fn<(...args: FuelCodeQueryArgs) => unknown>()
const mockUseCurrentUser = vi.fn()

vi.mock('@/hooks/useFuelCode', () => ({
  useGetFuelCodeGroup: (...args: FuelCodeQueryArgs) =>
    mockUseGetFuelCodeGroup(...args),
  useGetFuelCode: (...args: FuelCodeQueryArgs) => mockUseGetFuelCode(...args),
  useFuelCodeStatuses: vi.fn(() => ({
    data: [{ status: 'Approved' }, { status: 'Draft' }]
  }))
}))

vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => mockUseCurrentUser()
}))

type FuelCodeTitleState = Pick<
  ReturnType<typeof useFuelCodePageStore.getState>,
  'setFuelCodeTitle'
>

vi.mock('@/stores/useFuelCodePageStore', () => ({
  useFuelCodePageStore: (selector: (state: FuelCodeTitleState) => unknown) =>
    selector({
      setFuelCodeTitle: vi.fn()
    })
}))

const latestIteration = {
  fuelCodeId: 100,
  fuelCodePrefix: { prefix: 'C-BCLCF-' },
  prefix: 'C-BCLCF-',
  fuelSuffix: '100.2',
  fuelCodeStatus: { status: 'Approved' },
  fuelType: { fuelType: 'Diesel' },
  carbonIntensity: 47.12,
  company: 'Fuel Producer Ltd.',
  applicationDate: '2026-01-10',
  approvalDate: '2026-02-10',
  effectiveDate: '2026-03-01',
  expirationDate: null,
  feedstock: 'Canola oil',
  feedstockLocation: 'Saskatchewan, Canada',
  feedstockFuelTransportModes: [],
  finishedFuelTransportModes: [],
  fuelProductionFacilityCity: 'Victoria',
  fuelProductionFacilityProvinceState: 'BC',
  fuelProductionFacilityCountry: 'Canada',
  facilityNameplateCapacity: 1000000,
  facilityNameplateCapacityUnit: 'Litres',
  coProcessed: 'No',
  notes: 'Approved pathway'
}

const groupData = {
  latestIteration,
  iterations: [
    {
      fuelCodeId: 100,
      prefix: 'C-BCLCF-',
      fuelSuffix: '100.2',
      status: 'Approved',
      carbonIntensity: 47.12,
      applicationDate: '2026-01-10',
      approvalDate: '2026-02-10',
      effectiveDate: '2026-03-01',
      expirationDate: null
    },
    {
      fuelCodeId: 99,
      prefix: 'C-BCLCF-',
      fuelSuffix: '100.1',
      status: 'Approved',
      carbonIntensity: 48.55,
      applicationDate: '2025-01-10',
      approvalDate: '2025-02-10',
      effectiveDate: '2025-03-01',
      expirationDate: null
    }
  ],
  volumeOverTime: [
    { year: '2025', totalVolume: 1234 },
    { year: '2026', totalVolume: 2345 }
  ],
  complianceUnitsOverTime: [
    { year: '2025', totalComplianceUnits: 100 },
    { year: '2026', totalComplianceUnits: 250 }
  ]
}

describe('FuelCodeDetail', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockUseCurrentUser.mockReturnValue({
      data: { isGovernmentUser: true }
    })
    mockUseGetFuelCodeGroup.mockReturnValue({
      data: groupData,
      isLoading: false,
      isError: false,
      error: null
    })
    mockUseGetFuelCode.mockReturnValue({
      data: latestIteration,
      isLoading: false,
      isError: false,
      error: null
    })
  })

  test('renders the detail title, iterations grid, and chart', ({
    render,
    router
  }) => {
    render(<FuelCodeDetail />, [router])
    expect(screen.getByTestId('fuel-code-tabs')).toBeInTheDocument()
    expect(screen.getByTestId('iterations-grid')).toBeInTheDocument()
    expect(screen.getByText('C-BCLCF-100')).toBeInTheDocument()
    expect(screen.getByText('C-BCLCF-100 Iterations')).toBeInTheDocument()
    expect(screen.getByTestId('volume-chart')).toHaveTextContent('1234,2345')
    expect(screen.getByTestId('compliance-units-chart')).toHaveTextContent(
      '100,250'
    )
  })

  test('passes pagination and stable filter props to the iterations grid', ({
    render,
    router
  }) => {
    render(<FuelCodeDetail />, [router])
    expect(mockGridViewer).toHaveBeenCalled()
    const gridProps = mockGridViewer.mock.calls[0][0]

    expect(gridProps.enablePageCaching).toBe(false)
    expect(gridProps.suppressPagination).toBeUndefined()
    expect(gridProps.paginationOptions).toMatchObject({
      page: 1,
      size: 10,
      filters: []
    })
    expect(gridProps.gridOptions).toMatchObject({
      pagination: true,
      paginationPageSize: 10
    })
    expect(gridProps.queryData?.data?.pagination).toEqual({
      page: 1,
      size: 10,
      total: 2
    })
  })

  test('shows skeleton loading state instead of rendering the grid while loading', ({
    render,
    router
  }) => {
    mockUseGetFuelCodeGroup.mockReturnValue({
      data: undefined,
      isLoading: true,
      isError: false,
      error: null
    })

    render(<FuelCodeDetail />, [router])
    expect(screen.queryByTestId('iterations-grid')).not.toBeInTheDocument()
    expect(screen.getByText('All iterations')).toBeInTheDocument()
  })

  test('does not render placeholder company contact details when data is missing', ({
    render,
    router
  }) => {
    mockUseGetFuelCodeGroup.mockReturnValue({
      data: {
        ...groupData,
        latestIteration: {
          ...latestIteration,
          companyAddress: undefined,
          contactPhone: undefined,
          contactEmail: undefined
        }
      },
      isLoading: false,
      isError: false,
      error: null
    })

    render(<FuelCodeDetail />, [router])
    expect(screen.queryByText('697 Sarmiento')).not.toBeInTheDocument()
    expect(screen.queryByText('+54 9 11 1234-5678')).not.toBeInTheDocument()
    expect(
      screen.queryByText('Zimmerman@fuelproducerltd.ar')
    ).not.toBeInTheDocument()
  })

  test('uses the single-record endpoint and renders a read-only view for BCeID', ({
    render,
    router
  }) => {
    mockUseCurrentUser.mockReturnValue({
      data: { isGovernmentUser: false }
    })

    render(<FuelCodeDetail />, [router])

    expect(mockUseGetFuelCode).toHaveBeenCalledWith('100', { enabled: true })
    expect(mockUseGetFuelCodeGroup).toHaveBeenCalledWith('100', {
      enabled: false
    })
    expect(screen.getByText('C-BCLCF-100')).toBeInTheDocument()
    expect(screen.getByText('Fuel Producer Ltd.')).toBeInTheDocument()
    expect(screen.queryByTestId('iterations-grid')).not.toBeInTheDocument()
    expect(screen.queryByTestId('volume-chart')).not.toBeInTheDocument()
    expect(
      screen.queryByTestId('compliance-units-chart')
    ).not.toBeInTheDocument()
  })

  test('shows the saved additional attributes of the fuel code', ({
    render,
    router
  }) => {
    mockUseGetFuelCodeGroup.mockReturnValue({
      data: {
        ...groupData,
        latestIteration: {
          ...latestIteration,
          additionalAttributes: [
            { additionalAttributeId: 1, name: 'Carbon Capture and Storage' },
            { additionalAttributeId: 10, name: 'Winter mode' }
          ]
        }
      },
      isLoading: false,
      isError: false,
      error: null
    })

    render(<FuelCodeDetail />, [router])

    expect(screen.getByText('Additional attributes:')).toBeInTheDocument()
    expect(
      screen.getByText('Carbon Capture and Storage, Winter mode')
    ).toBeInTheDocument()
  })

  test('uses the group endpoint for IDIR users', ({ render, router }) => {
    render(<FuelCodeDetail />, [router])

    expect(mockUseGetFuelCodeGroup).toHaveBeenCalledWith('100', {
      enabled: true
    })
    expect(mockUseGetFuelCode).toHaveBeenCalledWith('100', { enabled: false })
  })
})
