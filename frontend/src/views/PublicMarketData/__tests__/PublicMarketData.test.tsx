import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, vi } from 'vite-plus/test'
import html2canvas from 'html2canvas'
import { jsPDF as JsPdf } from 'jspdf'
import * as XLSX from 'xlsx'
import { test } from '@/tests/utils/fixtures'
import { PublicMarketData } from '../PublicMarketData'
import {
  groupStatisticsAndTrendsForPdf,
  pdfFitBlockEnd,
  reorderReportTablesForPdf
} from '../pdfPagination'

vi.mock('echarts-for-react', () => ({
  default: ({ option }: { option: unknown }) => (
    <div
      data-test="echarts-chart"
      data-chart-option={JSON.stringify(option) ?? ''}
    />
  )
}))
vi.mock('html2canvas', () => ({ default: vi.fn() }))
vi.mock('jspdf', () => ({
  jsPDF: vi.fn(function () {
    return {
      internal: { pageSize: { getWidth: () => 210, getHeight: () => 297 } },
      addPage: vi.fn(),
      addImage: vi.fn(),
      save: vi.fn()
    }
  })
}))
vi.mock('xlsx', () => ({
  utils: {
    json_to_sheet: vi.fn(() => ({
      '!ref': 'A1:B2',
      A1: { v: 'Period' },
      B1: { v: 'Transfers' },
      A2: { v: 'June 2026' },
      B2: { v: 6 },
      G2: { v: 129371924 }
    })),
    book_new: vi.fn(() => ({})),
    book_append_sheet: vi.fn(),
    decode_range: vi.fn(() => ({ s: { r: 0, c: 0 }, e: { r: 1, c: 1 } })),
    encode_cell: vi.fn(({ r, c }) => `${String.fromCharCode(65 + c)}${r + 1}`)
  },
  writeFile: vi.fn()
}))

const mockReport = {
  currentMonth: '2026-06',
  monthly: [
    {
      period: '2026-06',
      transfers: 6,
      volume: 75491,
      weightedAvgPrice: 143.32,
      minPrice: 120,
      maxPrice: 160,
      transferValue: 10000000
    }
  ],
  agreementMonthly: Array.from({ length: 15 }, (_, index) => {
    const date = new Date(Date.UTC(2025, 3 + index, 1))
    return {
      period: `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, '0')}`,
      transfers: 5,
      volume: 30000,
      weightedAvgPrice: 141.75 + index,
      minPrice: 120.3,
      maxPrice: 155,
      transferValue: (141.75 + index) * 30000
    }
  }),
  quarterly: [
    {
      period: '2026-Q2',
      transfers: 25,
      volume: 302359,
      weightedAvgPrice: 139.86,
      minPrice: 110,
      maxPrice: 170,
      transferValue: 40000000
    }
  ],
  annual: [
    {
      period: '2026',
      transfers: 94,
      volume: 845918,
      weightedAvgPrice: 152.94,
      minPrice: 100,
      maxPrice: 180,
      transferValue: 129371924
    }
  ],
  allTime: {
    transfers: 863,
    volume: 7825651,
    weightedAvgPrice: 335.59,
    minPrice: 20,
    maxPrice: 519.19,
    transferValue: 2626213370
  },
  kpis: {
    labelPeriod: '2026-06' as string | null,
    transfers: { current: 6, prior: null, deltaPct: null },
    volume: {
      current: 75491 as number | null,
      prior: null as number | null,
      deltaPct: null
    },
    weightedAvgPrice: {
      current: 143.32,
      prior: null as number | null,
      deltaPct: null as number | null
    }
  },
  ytdKpis: {
    labelPeriod: '2026-06',
    transfers: { current: 102, prior: 75, deltaPct: 36 },
    volume: { current: 896636, prior: 915869, deltaPct: -2.1 },
    weightedAvgPrice: { current: 143.32, prior: 152.94, deltaPct: -6.28 }
  },
  a1Kpis: {
    labelPeriod: '2026-06',
    transfers: { current: 5, prior: null, deltaPct: null },
    volume: { current: 30000, prior: null, deltaPct: null },
    weightedAvgPrice: { current: 141.75, prior: 120.3, deltaPct: 17.83 }
  },
  minTransfers: 5,
  minParticipants: 3
}

vi.mock('@/hooks/useCreditMarket', () => ({
  useCreditMarketPublicReport: () => ({ data: mockReport, isLoading: false }),
  useCreditMarketPublicOverview: () => ({
    data: { totalCreditsIssued: 20000000 }
  })
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, values?: Record<string, string>) => {
      if (key === 'publicDashboard.marketData.tables.transferValue') {
        return 'Total Value'
      }
      if (
        (key === 'publicDashboard.marketData.snapshot.allDetails' ||
          key === 'publicDashboard.marketData.titleWithMonth') &&
        values
      ) {
        return `${key}: ${values.month}`
      }
      return values ? Object.values(values).join(' ') : key
    }
  })
}))

type ChartOption = {
  aria?: { enabled?: boolean }
  legend?: { show?: boolean; data?: string[] }
  xAxis?: { data?: string[]; axisLabel?: { interval?: number } }
  yAxis?: Array<{ name?: string; axisLabel?: { show?: boolean } }>
  series?: Array<{ name?: string; data?: unknown[]; yAxisIndex?: number }>
}

const getChartOptions = () =>
  screen
    .getAllByTestId('echarts-chart')
    .map(
      (chart) =>
        JSON.parse(
          chart.getAttribute('data-chart-option') ?? '{}'
        ) as ChartOption
    )

describe('PublicMarketData', () => {
  beforeEach(() => {
    vi.setSystemTime(new Date('2026-06-15T12:00:00Z'))
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  test('renders the title and KPI cards', ({ render, theme }) => {
    render(<PublicMarketData />, [theme])
    expect(
      screen.getByText('publicDashboard.marketData.titleWithMonth: May 2026')
    ).toBeInTheDocument()
    expect(screen.getByTestId('kpi-transfers')).toBeInTheDocument()
    expect(screen.getByTestId('kpi-volume')).toBeInTheDocument()
    expect(screen.queryByTestId('kpi-avgPrice')).not.toBeInTheDocument()
  })

  test('renders the data disclaimer instead of the aggregated/anonymized pill', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])
    expect(screen.getByTestId('market-data-disclaimer')).toHaveTextContent(
      'publicDashboard.marketData.disclaimer'
    )
    expect(
      screen.queryByText('publicDashboard.marketData.aggregatedNote')
    ).not.toBeInTheDocument()
  })

  test('shows the latest reported month volume in the average price card', ({
    render,
    theme
  }) => {
    const originalVolume = mockReport.kpis.volume
    try {
      for (const [volume, expected] of [
        [75491, '75,491'],
        [0, '0'],
        [null, '—']
      ] as const) {
        mockReport.kpis.volume = { ...originalVolume, current: volume }
        const { unmount } = render(<PublicMarketData />, [theme])
        const card = screen.getByTestId('average-price-all')
        expect(within(card).getByText('Jun 2026')).toBeInTheDocument()
        expect(within(card).getByText(expected)).toBeInTheDocument()
        unmount()
      }
    } finally {
      mockReport.kpis.volume = originalVolume
    }
  })

  test('combines the latest recorded month price and transfer details', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])
    const card = screen.getByTestId('average-price-all')
    expect(card).toHaveTextContent('$143.32')
    expect(card).toHaveTextContent('75,491')
    expect(within(card).getByText('6')).toBeInTheDocument()
    expect(within(card).getByText('$120.00')).toBeInTheDocument()
    expect(within(card).getByText('$160.00')).toBeInTheDocument()
    expect(
      within(card).getByText(
        'publicDashboard.marketData.tables.weightedAveragePrice'
      )
    ).toBeInTheDocument()
    expect(screen.queryByTestId('average-price-change')).not.toBeInTheDocument()
    expect(
      screen.queryByTestId('average-price-year-change')
    ).not.toBeInTheDocument()
    expect(card).toHaveTextContent(
      'publicDashboard.marketData.snapshot.allDetails: June 2026'
    )
  })

  test('uses the recorded month in the all-transfer title and handles missing periods', ({
    render,
    theme
  }) => {
    const original = mockReport.kpis.labelPeriod
    try {
      mockReport.kpis.labelPeriod = '2026-10'
      const { unmount } = render(<PublicMarketData />, [theme])
      expect(screen.getByTestId('average-price-all')).toHaveTextContent(
        'publicDashboard.marketData.snapshot.allDetails: October 2026'
      )
      unmount()
      mockReport.kpis.labelPeriod = null
      render(<PublicMarketData />, [theme])
      expect(screen.getByTestId('average-price-all')).toHaveTextContent(
        'publicDashboard.marketData.snapshot.allDetailsUnavailable'
      )
    } finally {
      mockReport.kpis.labelPeriod = original
    }
  })

  test('combines the two completed agreement months using credit-weighted prices', ({
    render,
    theme
  }) => {
    const originalRows = mockReport.agreementMonthly
    const sample = originalRows[0]
    mockReport.agreementMonthly = [
      { ...sample, period: '2026-03', volume: 1000, transferValue: 1000 },
      {
        ...sample,
        period: '2026-04',
        transfers: 2,
        volume: 10,
        transferValue: 500,
        minPrice: 40,
        maxPrice: 60
      },
      {
        ...sample,
        period: '2026-05',
        transfers: 4,
        volume: 110,
        transferValue: 8800,
        minPrice: 60,
        maxPrice: 90
      },
      { ...sample, period: '2026-06', volume: 1000, transferValue: 1000 }
    ]
    try {
      render(<PublicMarketData />, [theme])
      const details = screen.getByTestId('agreement-two-month-details')
      const allTransfers = screen.getByTestId('average-price-all')
      expect(details).toHaveTextContent('$77.50')
      expect(details).toHaveTextContent('Apr 2026 – May 2026')
      expect(within(details).getByText('6')).toBeInTheDocument()
      expect(within(details).getByText('120')).toBeInTheDocument()
      expect(within(details).getByText('$40.00')).toBeInTheDocument()
      expect(within(details).getByText('$90.00')).toBeInTheDocument()
      expect(details.nextElementSibling).toBe(allTransfers)
      expect(
        screen.queryByTestId('agreement-two-month-price')
      ).not.toBeInTheDocument()
      for (const card of [details, allTransfers]) {
        const label = within(card).getByText(
          'publicDashboard.marketData.tables.weightedAveragePrice'
        )
        expect(label.parentElement?.parentElement?.firstElementChild).toBe(
          label.parentElement
        )
      }
    } finally {
      mockReport.agreementMonthly = originalRows
    }
  })

  test('places A, B and C definitions in an accordion before detailed reports', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])
    const section = screen.getByTestId('transfer-classifications')
    expect(section).toHaveClass('pdf-classifications-section')
    expect(section.firstElementChild).toHaveTextContent(
      'publicDashboard.marketData.classifications.historicalNote'
    )
    for (const category of ['a', 'b', 'c']) {
      expect(
        within(section).getByText(
          `publicDashboard.marketData.classifications.${category}.title`
        )
      ).toBeInTheDocument()
      expect(
        within(section).getByText(
          `publicDashboard.marketData.classifications.${category}.body`
        )
      ).toBeInTheDocument()
    }
    expect(
      screen.queryByText('publicDashboard.marketData.classifications.a1.title')
    ).not.toBeInTheDocument()
    expect(section.nextElementSibling).toHaveClass(
      'pdf-detailed-reports-section'
    )
  })

  test('groups classifications and the recorded monthly table in the PDF landscape block', ({
    render,
    theme
  }) => {
    const { container } = render(<PublicMarketData />, [theme])
    const root = container.querySelector('[data-pdf-root="true"]')
    if (!root) throw new Error('Missing PDF root')
    const clone = root.cloneNode(true) as HTMLElement
    reorderReportTablesForPdf(clone)
    const classifications = clone.querySelector('.pdf-classifications-section')
    const monthly = clone.querySelector('[data-pdf-table="monthly"]')
    const quarterly = clone.querySelector('[data-pdf-table="quarterly"]')
    const annual = clone.querySelector('[data-pdf-table="annual"]')
    expect(classifications).toHaveClass('pdf-landscape')
    expect(classifications?.firstElementChild).toHaveTextContent(
      'publicDashboard.marketData.classifications.historicalNote'
    )
    expect(monthly?.parentElement).toBe(classifications)
    expect(monthly).not.toHaveClass('pdf-landscape')
    expect(quarterly?.parentElement).toHaveClass('pdf-fit-page')
    expect(annual?.parentElement).toBe(quarterly?.parentElement)
    expect(quarterly?.parentElement?.nextElementSibling).toBe(classifications)
    expect(clone.querySelector('.pdf-detailed-reports-section')).toHaveStyle({
      display: 'none'
    })
    expect(
      screen.getByTestId('transfer-classifications').nextElementSibling
    ).toHaveClass('pdf-detailed-reports-section')
  })

  test('renders the CO2 impact band and report downloads', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])
    expect(
      screen.getByTestId('monthly-average-price-chart')
    ).toBeInTheDocument()
    expect(
      screen.queryByTestId('transfer-price-trend-chart')
    ).not.toBeInTheDocument()
    expect(screen.queryByTestId('trade-volume-chart')).not.toBeInTheDocument()
    expect(screen.getByTestId('download-pdf')).toBeInTheDocument()
    expect(screen.getByTestId('download-all-xlsx')).toBeInTheDocument()
    expect(screen.getByTestId('download-monthly-csv')).toBeInTheDocument()
    expect(
      screen.queryByTestId('download-monthly-xlsx')
    ).not.toBeInTheDocument()
    expect(screen.getByTestId('download-quarterly-csv')).toBeInTheDocument()
    expect(
      screen.queryByTestId('download-quarterly-xlsx')
    ).not.toBeInTheDocument()
    expect(screen.getByTestId('download-annual-csv')).toBeInTheDocument()
    expect(screen.queryByTestId('download-annual-xlsx')).not.toBeInTheDocument()
  })

  test('shows total transfer value for each year only in the yearly report', ({
    render,
    theme
  }) => {
    const { container } = render(<PublicMarketData />, [theme])
    const annual = container.querySelector(
      '[data-pdf-table="annual"]'
    ) as HTMLElement
    const quarterly = container.querySelector(
      '[data-pdf-table="quarterly"]'
    ) as HTMLElement
    expect(within(annual).getByText('Total Value')).toBeInTheDocument()
    expect(within(annual).getByText('2026').closest('tr')).toHaveTextContent(
      '$129,371,924.00'
    )
    expect(within(quarterly).queryByText('Total Value')).not.toBeInTheDocument()
  })

  test('centres column headers and data in all report tables', ({
    render,
    theme
  }) => {
    const { container } = render(<PublicMarketData />, [theme])
    const tables = container.querySelectorAll('[data-pdf-table] table')
    expect(tables).toHaveLength(4)
    tables.forEach((table) => {
      table.querySelectorAll('th, td').forEach((cell) => {
        expect(getComputedStyle(cell).textAlign).toBe('center')
      })
    })
  })

  test('exports compressed PDFs without replacing lossless page images', async ({
    render,
    theme
  }) => {
    const canvas = document.createElement('canvas')
    canvas.width = 100
    canvas.height = 100
    vi.mocked(JsPdf).mockClear()
    vi.mocked(html2canvas).mockResolvedValue(canvas)
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
    vi.spyOn(HTMLCanvasElement.prototype, 'toDataURL').mockReturnValue(
      'data:image/png;base64,'
    )
    render(<PublicMarketData />, [theme])

    fireEvent.click(screen.getByTestId('download-pdf'))

    await waitFor(() => expect(JsPdf).toHaveBeenCalled())
    const pdf = vi.mocked(JsPdf).mock.results[0]?.value
    await waitFor(() => expect(pdf?.save).toHaveBeenCalled())
    expect(JsPdf).toHaveBeenCalledWith({
      orientation: 'p',
      unit: 'mm',
      format: 'a4',
      compress: true
    })
    expect(pdf?.addImage).toHaveBeenCalledWith(
      'data:image/png;base64,',
      'PNG',
      expect.any(Number),
      expect.any(Number),
      expect.any(Number),
      expect.any(Number)
    )
  })

  test('captures definitions and the monthly table together on a landscape page', async ({
    render,
    theme
  }) => {
    const canvas = document.createElement('canvas')
    canvas.width = 100
    canvas.height = 100
    vi.mocked(JsPdf).mockClear()
    vi.mocked(html2canvas).mockReset()
    let capturedLandscape: {
      hasLandscapeClass: boolean
      text: string
      hasMonthlyTable: boolean
    } | null = null
    let capturedTitleStyles: { whiteSpace: string; fontSize: string }[] = []
    let capturedCardAlignment = ''
    vi.mocked(html2canvas).mockImplementation(async (element, options) => {
      const clonedDoc = document.implementation.createHTMLDocument()
      clonedDoc.body.innerHTML = document.body.innerHTML
      const root = clonedDoc.querySelector<HTMLElement>(
        '[data-pdf-root="true"]'
      )
      const classifications = clonedDoc.querySelector<HTMLElement>(
        '.pdf-classifications-section'
      )
      if (!root || !classifications) throw new Error('Missing PDF sections')
      const titles = Array.from(
        root.querySelectorAll<HTMLElement>('.pdf-detail-card-title')
      )
      titles.forEach((title, index) => {
        Object.defineProperties(title, {
          clientWidth: { value: 400 },
          scrollWidth: { value: index === 0 ? 600 : 300 }
        })
      })
      root.getBoundingClientRect = () =>
        ({ top: 0, bottom: 100, width: 100 }) as DOMRect
      classifications.getBoundingClientRect = () =>
        ({ top: 50, bottom: 75, width: 100 }) as DOMRect
      const target = element.classList.contains('pdf-classifications-section')
        ? classifications
        : root
      await options?.onclone?.(clonedDoc, target)
      if (target === root) {
        capturedCardAlignment =
          root.querySelector<HTMLElement>('.pdf-snapshot-cards')?.style
            .alignItems ?? ''
        capturedTitleStyles = titles.map((title) => ({
          whiteSpace: title.style.whiteSpace,
          fontSize: title.style.fontSize
        }))
      }
      if (target === classifications) {
        capturedLandscape = {
          hasLandscapeClass: target.classList.contains('pdf-landscape'),
          text: target.textContent ?? '',
          hasMonthlyTable: !!target.querySelector('[data-pdf-table="monthly"]')
        }
      }
      return canvas
    })
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
    vi.spyOn(HTMLCanvasElement.prototype, 'toDataURL').mockReturnValue(
      'data:image/png;base64,'
    )
    render(<PublicMarketData />, [theme])
    fireEvent.click(screen.getByTestId('download-pdf'))

    await waitFor(() => {
      const pdf = vi.mocked(JsPdf).mock.results[0]?.value
      expect(pdf?.save).toHaveBeenCalled()
    })
    expect(capturedLandscape).toEqual({
      hasLandscapeClass: true,
      text: expect.stringContaining(
        'publicDashboard.marketData.classifications.a.title'
      ),
      hasMonthlyTable: true
    })
    const pdf = vi.mocked(JsPdf).mock.results[0]?.value
    expect(pdf?.addPage).toHaveBeenCalledWith('a4', 'l')
    expect(capturedCardAlignment).toBe('stretch')
    expect(capturedTitleStyles).toEqual([
      { whiteSpace: 'nowrap', fontSize: '9.8px' },
      { whiteSpace: 'nowrap', fontSize: '9.8px' }
    ])
    expect(
      document.querySelector<HTMLElement>('.pdf-snapshot-cards')?.style
        .alignItems
    ).toBe('')
    for (const title of document.querySelectorAll<HTMLElement>(
      '.pdf-detail-card-title'
    )) {
      expect(title.style.whiteSpace).toBe('')
      expect(title.style.fontSize).toBe('')
    }
    expect(screen.getByTestId('transfer-classifications')).not.toHaveClass(
      'pdf-landscape'
    )
  })

  test('keeps the agreement chart and table together in their own section', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])
    const report = screen.getByTestId('agreement-month-report')
    expect(report).toHaveClass('pdf-fit-page')
    expect(
      within(report).getByTestId('monthly-average-price-chart')
    ).toBeInTheDocument()
    expect(
      report.querySelector('[data-pdf-table="agreementMonthly"]')
    ).not.toBeNull()
    expect(
      within(report).getByTestId('download-agreementMonthly-csv')
    ).toBeInTheDocument()
    const activitySummary = screen.getByRole('button', {
      name: 'publicDashboard.marketData.sections.activityAndStatistics'
    })
    const trendsSummary = screen.getByRole('button', {
      name: 'publicDashboard.marketData.sections.marketTrendsHistoricalPerformance'
    })
    expect(activitySummary.closest('section')).not.toBe(
      trendsSummary.closest('section')
    )
    expect(activitySummary).toHaveAttribute('aria-expanded', 'true')
    expect(trendsSummary).toHaveAttribute('aria-expanded', 'true')
    fireEvent.click(activitySummary)
    expect(activitySummary).toHaveAttribute('aria-expanded', 'false')
    expect(trendsSummary).toHaveAttribute('aria-expanded', 'true')

    const root = activitySummary.closest('section')?.parentElement
    if (!root) throw new Error('Missing market report container')
    const clone = root.cloneNode(true) as HTMLElement
    groupStatisticsAndTrendsForPdf(clone)
    const statistics = clone.querySelector('.pdf-market-statistics-section')
    const trends = clone.querySelector('.pdf-market-trends-section')
    expect(statistics?.parentElement).toHaveClass('pdf-fit-page')
    expect(trends?.parentElement).toBe(statistics?.parentElement)
    expect(statistics?.nextElementSibling).toBe(trends)
    expect(
      trends?.querySelector('[data-test="price-volume-chart-keyboard"]')
    ).not.toBeNull()
  })

  test('packs a fit-to-page block with earlier content only when it fits', () => {
    expect(pdfFitBlockEnd(0, 1000, { top: 400, bottom: 900 }, 200, true)).toBe(
      900
    )
    expect(pdfFitBlockEnd(0, 1000, { top: 400, bottom: 1000 }, 200, true)).toBe(
      1000
    )
    expect(pdfFitBlockEnd(0, 1000, { top: 400, bottom: 1001 }, 200, true)).toBe(
      400
    )
    expect(pdfFitBlockEnd(0, 1000, { top: 100, bottom: 1001 }, 200, true)).toBe(
      100
    )
    expect(pdfFitBlockEnd(0, 1000, { top: 100, bottom: 1000 }, 200, true)).toBe(
      1000
    )
    expect(pdfFitBlockEnd(400, 1400, { top: 400, bottom: 1500 }, 200)).toBe(
      1500
    )
  })

  test('shows minimum and maximum prices in the price and volume chart', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])

    const mainChart = getChartOptions().find((option) =>
      option.series?.some(
        (series) =>
          series.name === 'publicDashboard.marketData.trendCharts.minimumPrice'
      )
    )

    expect(mainChart?.aria?.enabled).toBe(true)
    expect(mainChart?.series?.map((series) => series.name)).toEqual([
      'publicDashboard.marketData.tables.volume',
      'publicDashboard.marketData.kpi.avgPrice',
      'publicDashboard.marketData.trendCharts.minimumPrice',
      'publicDashboard.marketData.trendCharts.maximumPrice'
    ])
    expect(mainChart?.series?.[2].data).toEqual([110])
    expect(mainChart?.series?.[3].data).toEqual([170])
  })

  test('shows the volume scale for each recorded-transfer time range', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])

    for (const range of ['month', 'quarter', 'year']) {
      fireEvent.click(
        screen.getByRole('button', {
          name: `publicDashboard.marketData.granularity.${range}`
        })
      )
      const chart = within(
        screen.getByTestId('price-volume-chart-keyboard')
      ).getByTestId('echarts-chart')
      const option = JSON.parse(
        chart.getAttribute('data-chart-option') ?? '{}'
      ) as ChartOption
      expect(option.yAxis?.[1]).toMatchObject({
        name: 'publicDashboard.marketData.tables.volume',
        axisLabel: { show: true }
      })
      expect(option.series?.[0].yAxisIndex).toBe(1)
    }
  })

  test('separates agreement-month metrics from recorded-month classifications', ({
    render,
    theme
  }) => {
    const { container } = render(<PublicMarketData />, [theme])
    const agreementTable = container.querySelector(
      '[data-pdf-table="agreementMonthly"]'
    ) as HTMLElement
    const recordedTable = container.querySelector(
      '[data-pdf-table="monthly"]'
    ) as HTMLElement

    expect(
      within(agreementTable).getByText(
        'publicDashboard.marketData.tables.agreementMonth'
      )
    ).toBeInTheDocument()
    expect(
      within(agreementTable).getByText(
        'publicDashboard.marketData.tables.minUnitPriceCad'
      )
    ).toBeInTheDocument()
    expect(
      within(agreementTable).getByText(
        'publicDashboard.marketData.tables.maxUnitPriceCad'
      )
    ).toBeInTheDocument()
    const agreementRow = within(agreementTable)
      .getByText('May 2026')
      .closest('tr')
    expect(agreementRow).toHaveTextContent('120.30')
    expect(agreementRow).toHaveTextContent('155.00')
    expect(
      within(recordedTable).getByText(
        'publicDashboard.marketData.tables.recordedMonth'
      )
    ).toBeInTheDocument()
    expect(
      within(recordedTable).getByText(
        'publicDashboard.marketData.tables.categoryATransfers'
      )
    ).toBeInTheDocument()
    expect(
      within(recordedTable).queryByText(
        'publicDashboard.marketData.tables.categoryA1Transfers'
      )
    ).not.toBeInTheDocument()
    expect(
      screen.getByTestId('download-agreementMonthly-csv')
    ).toBeInTheDocument()
  })

  test('limits the agreement table to the last 12 completed calendar months', ({
    render,
    theme
  }) => {
    const originalRows = mockReport.agreementMonthly
    mockReport.agreementMonthly = originalRows.filter(
      (row) => row.period !== '2025-09'
    )
    try {
      const { container } = render(<PublicMarketData />, [theme])
      const table = container.querySelector(
        '[data-pdf-table="agreementMonthly"]'
      )
      const periods = Array.from(
        table?.querySelectorAll('tbody tr td:first-child') ?? []
      ).map((cell) => cell.textContent)
      expect(periods).toHaveLength(11)
      expect(periods[0]).toBe('May 2026')
      expect(periods[periods.length - 1]).toBe('Jun 2025')
      expect(periods).not.toContain('Sep 2025')
      expect(periods).not.toContain('May 2025')
      expect(periods).not.toContain('Jun 2026')
    } finally {
      mockReport.agreementMonthly = originalRows
    }
  })

  test('shows the last 12 agreement months with prices and volumes', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])

    const a1Chart = getChartOptions().find(
      (option) =>
        option.series?.[0].name ===
        'publicDashboard.marketData.trendCharts.weightedAverage'
    )

    expect(a1Chart?.aria?.enabled).toBe(true)
    expect(a1Chart?.xAxis?.data).toEqual([
      'Jun 2025',
      'Jul 2025',
      'Aug 2025',
      'Sep 2025',
      'Oct 2025',
      'Nov 2025',
      'Dec 2025',
      'Jan 2026',
      'Feb 2026',
      'Mar 2026',
      'Apr 2026',
      'May 2026'
    ])
    expect(a1Chart?.xAxis?.axisLabel?.interval).toBe(0)
    expect(a1Chart?.series?.[0].data).toHaveLength(12)
    expect(a1Chart?.series?.[1].data).toEqual(Array(12).fill(30000))
    expect(a1Chart?.series?.[2].data).toEqual(Array(12).fill(120.3))
    expect(a1Chart?.series?.[3].data).toEqual(Array(12).fill(155))
    expect(a1Chart?.legend?.data).toContain(
      'publicDashboard.marketData.tables.minPrice'
    )
    expect(a1Chart?.legend?.data).toContain(
      'publicDashboard.marketData.tables.maxPrice'
    )
    expect(screen.getByTestId('agreement-two-month-details')).toHaveTextContent(
      'Apr 2026 – May 2026'
    )
    expect(screen.getByTestId('agreement-two-month-details')).toHaveTextContent(
      '60,000'
    )
    expect(screen.getByTestId('a1-price-chart-keyboard')).toHaveAttribute(
      'tabindex',
      '0'
    )
  })

  test('fills missing agreement months without inventing prices or volumes', ({
    render,
    theme
  }) => {
    const originalRows = mockReport.agreementMonthly
    mockReport.agreementMonthly = originalRows.filter(
      (row) => !['2025-09', '2026-05'].includes(row.period)
    )
    try {
      render(<PublicMarketData />, [theme])

      const a1Chart = getChartOptions().find(
        (option) =>
          option.series?.[0].name ===
          'publicDashboard.marketData.trendCharts.weightedAverage'
      )
      expect(a1Chart?.xAxis?.data).toHaveLength(12)
      expect(a1Chart?.xAxis?.data?.[0]).toBe('Jun 2025')
      expect(a1Chart?.xAxis?.data?.[11]).toBe('May 2026')
      expect(a1Chart?.series?.[0].data?.[3]).toBeNull()
      expect(a1Chart?.series?.[1].data?.[3]).toBeNull()
      expect(a1Chart?.series?.[2].data?.[3]).toBeNull()
      expect(a1Chart?.series?.[3].data?.[3]).toBeNull()
      expect(a1Chart?.series?.[0].data?.[11]).toBeNull()
      expect(a1Chart?.series?.[0].data?.[4]).toBe(147.75)
      const details = screen.getByTestId('agreement-two-month-details')
      expect(details).toHaveTextContent('Apr 2026 – May 2026')
      expect(details).toHaveTextContent('30,000')
      expect(details).toHaveTextContent('$153.75')

      const chart = screen.getByTestId('a1-price-chart-keyboard')
      for (let index = 0; index < 4; index += 1) {
        fireEvent.keyDown(chart, { key: 'ArrowRight' })
      }
      const announcement = chart.querySelector('[aria-live="polite"]')
      expect(announcement?.textContent).toContain('Sep 2025')
      expect(announcement?.textContent).toContain('—')
    } finally {
      mockReport.agreementMonthly = originalRows
    }
  })

  test('shows unavailable values when neither completed agreement month has data', ({
    render,
    theme
  }) => {
    const originalRows = mockReport.agreementMonthly
    mockReport.agreementMonthly = originalRows.filter(
      (row) => !['2026-04', '2026-05'].includes(row.period)
    )
    try {
      render(<PublicMarketData />, [theme])
      const details = screen.getByTestId('agreement-two-month-details')
      expect(within(details).getAllByText('—')).toHaveLength(5)
      expect(details).toHaveTextContent('Apr 2026 – May 2026')
    } finally {
      mockReport.agreementMonthly = originalRows
    }
  })

  test('ends the agreement-month display in December when it is January', ({
    render,
    theme
  }) => {
    const originalMonth = mockReport.currentMonth
    mockReport.currentMonth = '2026-01'
    try {
      render(<PublicMarketData />, [theme])

      const chart = getChartOptions().find(
        (option) =>
          option.series?.[0].name ===
          'publicDashboard.marketData.trendCharts.weightedAverage'
      )
      expect(chart?.xAxis?.data?.[0]).toBe('Jan 2025')
      expect(chart?.xAxis?.data?.[11]).toBe('Dec 2025')
      expect(
        screen.getByText(
          'publicDashboard.marketData.titleWithMonth: December 2025'
        )
      ).toBeInTheDocument()
      const agreementTable = screen
        .getByTestId('agreement-month-report')
        .querySelector('[data-pdf-table="agreementMonthly"]')
      expect(agreementTable?.textContent).toContain('Dec 2025')
      expect(agreementTable?.textContent).not.toContain('Jan 2026')
      expect(
        screen.getByTestId('agreement-two-month-details')
      ).toHaveTextContent('Nov 2025 – Dec 2025')
      expect(
        screen.getByTestId('agreement-two-month-details')
      ).not.toHaveTextContent('Jan 2026')
    } finally {
      mockReport.currentMonth = originalMonth
    }
  })

  test('uses the database month for the agreement snapshot, table and graph', ({
    render,
    theme
  }) => {
    const originalMonth = mockReport.currentMonth
    const originalRows = mockReport.agreementMonthly
    const originalLabel = mockReport.kpis.labelPeriod
    try {
      vi.setSystemTime(new Date('2026-12-01T00:30:00Z'))
      mockReport.currentMonth = '2026-12'
      mockReport.kpis.labelPeriod = '2026-11'
      mockReport.agreementMonthly = [
        { ...originalRows[0], period: '2026-10' },
        { ...originalRows[1], period: '2026-11' }
      ]
      render(<PublicMarketData />, [theme])
      expect(
        screen.getByTestId('agreement-two-month-details')
      ).toHaveTextContent('Oct 2026 – Nov 2026')
      expect(screen.getByTestId('average-price-all')).toHaveTextContent(
        'publicDashboard.marketData.snapshot.allDetails: November 2026'
      )
      const table = screen
        .getByTestId('agreement-month-report')
        .querySelector('[data-pdf-table="agreementMonthly"]')
      expect(table?.textContent).toContain('Nov 2026')
      const chart = getChartOptions().find(
        (option) =>
          option.series?.[0].name ===
          'publicDashboard.marketData.trendCharts.weightedAverage'
      )
      expect(chart?.xAxis?.data?.[11]).toBe('Nov 2026')
    } finally {
      mockReport.currentMonth = originalMonth
      mockReport.agreementMonthly = originalRows
      mockReport.kpis.labelPeriod = originalLabel
    }
  })

  test('shows every legend entry without canvas paging or series toggles', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])

    const mainChart = getChartOptions().find(
      (option) =>
        option.series?.[0].name === 'publicDashboard.marketData.tables.volume'
    )
    expect(mainChart?.legend?.show).toBe(false)
    const legend = screen.getByTestId('price-volume-chart-legend')
    expect(legend.querySelectorAll('li')).toHaveLength(4)
    for (const series of mainChart?.series ?? []) {
      expect(legend.textContent).toContain(series.name)
    }
    expect(legend.querySelector('button, [tabindex]')).toBeNull()
  })

  test('supports keyboard navigation through agreement-month chart values', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])

    const chart = screen.getByTestId('a1-price-chart-keyboard')
    fireEvent.keyDown(chart, { key: 'ArrowRight' })
    const announcement = chart.querySelector('[aria-live="polite"]')
    expect(announcement?.textContent).toContain('Jun 2025')
    expect(announcement?.textContent).toContain('30,000')
    expect(announcement?.textContent).toContain('$120.30')
    expect(announcement?.textContent).toContain('$155.00')

    fireEvent.keyDown(chart, { key: 'ArrowLeft' })
    expect(announcement?.textContent).toContain('May 2026')

    fireEvent.keyDown(chart, { key: 'Escape' })
    expect(announcement?.textContent).toBe('')
  })

  test('announces price range and volume while navigating the main chart', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])

    const chart = screen.getByTestId('price-volume-chart-keyboard')
    fireEvent.keyDown(chart, { key: 'ArrowRight' })

    const announcement = chart.querySelector('[aria-live="polite"]')
    expect(announcement?.textContent).toContain('$139.86')
    expect(announcement?.textContent).toContain('$110.00')
    expect(announcement?.textContent).toContain('$170.00')
    expect(announcement?.textContent).toContain('302,359')
  })

  test('downloads all report tables as a formatted Excel workbook', ({
    render,
    theme
  }) => {
    render(<PublicMarketData />, [theme])

    fireEvent.click(screen.getByTestId('download-all-xlsx'))

    expect(XLSX.utils.json_to_sheet).toHaveBeenCalledTimes(4)
    const agreementRows = vi.mocked(XLSX.utils.json_to_sheet).mock
      .calls[0][0] as Array<Record<string, unknown>>
    expect(agreementRows).toHaveLength(12)
    expect(
      agreementRows[0]['publicDashboard.marketData.tables.agreementMonth']
    ).toBe('May 2026')
    expect(
      agreementRows[11]['publicDashboard.marketData.tables.agreementMonth']
    ).toBe('Jun 2025')
    expect(
      agreementRows[0]['publicDashboard.marketData.tables.minUnitPriceCad']
    ).toBe(120.3)
    expect(
      agreementRows[0]['publicDashboard.marketData.tables.maxUnitPriceCad']
    ).toBe(155)
    const annualRows = vi.mocked(XLSX.utils.json_to_sheet).mock
      .calls[3][0] as Array<Record<string, unknown>>
    expect(annualRows[0]['Total Value']).toBe(129371924)
    expect(XLSX.utils.book_append_sheet).toHaveBeenCalledTimes(4)
    expect(XLSX.writeFile).toHaveBeenCalledWith(
      expect.anything(),
      expect.stringMatching(
        /^lcfs-credit-market-report-\d{4}-\d{2}-\d{2}\.xlsx$/
      ),
      { bookType: 'xlsx' }
    )

    const firstWorksheet = vi.mocked(XLSX.utils.book_append_sheet).mock
      .calls[0][1]
    expect(firstWorksheet).toMatchObject({
      '!autofilter': { ref: 'A1:B2' },
      '!cols': expect.any(Array)
    })
    const annualWorksheet = vi.mocked(XLSX.utils.book_append_sheet).mock
      .calls[3][1]
    expect(annualWorksheet.G2.z).toBe('$#,##0.00')
  })
})
