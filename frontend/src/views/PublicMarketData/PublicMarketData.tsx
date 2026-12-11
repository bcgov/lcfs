import {
  type KeyboardEvent,
  type ReactNode,
  type RefObject,
  useEffect,
  useMemo,
  useRef,
  useState
} from 'react'
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Box,
  Button,
  CircularProgress,
  ToggleButton,
  ToggleButtonGroup
} from '@mui/material'
import DownloadOutlinedIcon from '@mui/icons-material/DownloadOutlined'
import ExpandMore from '@mui/icons-material/ExpandMore'
import PictureAsPdfOutlinedIcon from '@mui/icons-material/PictureAsPdfOutlined'
import ReactECharts from 'echarts-for-react'
import { getInstanceByDom } from 'echarts/core'
import { useTranslation } from 'react-i18next'
import * as XLSX from 'xlsx'
import html2canvas from 'html2canvas'
import { jsPDF as JsPdf } from 'jspdf'
import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import { useCreditMarketPublicReport } from '@/hooks/useCreditMarket'
import BCButton from '@/components/BCButton'
import {
  groupStatisticsAndTrendsForPdf,
  pdfFitBlockEnd,
  reorderReportTablesForPdf
} from './pdfPagination'

const NAVY = '#003366'
const LINK = '#1A5A96'
const DARK = '#313132'
const MUTED = '#565656'
const BORDER = '#D8D8D8'
const PDF_MAX_TABLE_ROWS = 15
// Layout width used to render the report for the portrait PDF; MUI's `md`
// breakpoint applies at this width so wide grids collapse to two columns.
const PDF_EXPORT_WIDTH_PX = 1100
// Wider layout used for landscape-only blocks (the monthly report table).
const PDF_LANDSCAPE_EXPORT_WIDTH_PX = 1600
// Fit-to-page blocks (tables) may share a page with a short lead-in (e.g. the
// section heading) rather than leaving that heading orphaned on its own page.
const PDF_FIT_BLOCK_MAX_LEAD_RATIO = 0.2
// Only short slices are scanned for blankness; a slice counts as blank when
// every pixel is at least this light (borders/shadows allowed, text is not).
const PDF_BLANK_CHECK_MAX_RATIO = 0.25
const PDF_BLANK_LUMA_MIN = 200
const AGREEMENT_MONTHS = 12

type ReportKey = 'agreementMonthly' | 'monthly' | 'quarterly' | 'annual'
type Granularity = 'month' | 'quarter' | 'year'
type TooltipParam = {
  value: number | null
  seriesName: string
  marker: string
  axisValue: string
}

type MarketReportPeriod = {
  period: string
  transfers: number
  volume: number
  weightedAvgPrice: number | null
  minPrice: number | null
  maxPrice: number | null
  categoryATransfers: number
  categoryAAveragePrice: number | null
  categoryACreditVolume: number
  categoryBTransfers: number
  categoryBAveragePrice: number | null
  categoryBCreditVolume: number
  categoryCTransfers: number
  categoryCAveragePrice: number | null
  categoryCCreditVolume: number
  categoryA1Transfers: number
  categoryA1AveragePrice: number | null
  categoryA1CreditVolume: number
  minA1Price: number | null
  maxA1Price: number | null
  transferValue: number
}

type MetricDelta = {
  current: number | null
  prior: number | null
  deltaPct: number | null
}

type MarketReportKpis = {
  labelPeriod: string | null
  transfers: MetricDelta
  volume: MetricDelta
  weightedAvgPrice: MetricDelta
}

type PublicMarketReportPayload = {
  currentMonth: string
  monthly: MarketReportPeriod[]
  a1Monthly?: MarketReportPeriod[]
  agreementMonthly: MarketReportPeriod[]
  quarterly: MarketReportPeriod[]
  annual: MarketReportPeriod[]
  allTime: {
    transfers: number
    volume: number
    weightedAvgPrice: number | null
    minPrice: number | null
    maxPrice: number | null
    transferValue: number
  }
  kpis: MarketReportKpis
  ytdKpis?: MarketReportKpis
  a1Kpis?: MarketReportKpis
}

type DetailItem = {
  label: string
  value: string
}

const intFmt = new Intl.NumberFormat('en-CA')
const price2Fmt = new Intl.NumberFormat('en-CA', {
  style: 'currency',
  currency: 'CAD',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2
})
const money0Fmt = new Intl.NumberFormat('en-CA', {
  style: 'currency',
  currency: 'CAD',
  maximumFractionDigits: 0
})
const percentFmt = new Intl.NumberFormat('en-CA', {
  maximumFractionDigits: 1,
  minimumFractionDigits: 1
})

const MONTHS = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec'
]
const fmtPeriod = (p?: string | null) => {
  const m = /^(\d{4})-(\d{2})$/.exec(p || '')
  return m ? `${MONTHS[+m[2] - 1]} ${m[1]}` : p
}

const handleChartKeyboardNavigation = (
  event: KeyboardEvent<HTMLElement>,
  chartRef: RefObject<ReactECharts | null>,
  activeIndex: number | null,
  setActiveIndex: (index: number | null) => void,
  pointCount: number
) => {
  if (event.key === 'Escape') {
    chartRef.current?.getEchartsInstance().dispatchAction({ type: 'hideTip' })
    setActiveIndex(null)
    return
  }

  if (
    (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') ||
    pointCount === 0
  ) {
    return
  }

  event.preventDefault()
  const direction = event.key === 'ArrowRight' ? 1 : -1
  const nextIndex =
    activeIndex === null
      ? direction === 1
        ? 0
        : pointCount - 1
      : (activeIndex + direction + pointCount) % pointCount

  setActiveIndex(nextIndex)
  chartRef.current
    ?.getEchartsInstance()
    .dispatchAction({ type: 'showTip', seriesIndex: 0, dataIndex: nextIndex })
}

const todayStamp = () => new Date().toISOString().slice(0, 10)
const reportTypeName = (key: ReportKey) =>
  ({
    agreementMonthly: 'agreement-monthly',
    monthly: 'monthly',
    quarterly: 'quarterly',
    annual: 'yearly'
  })[key]

const CardShell = ({
  children,
  dataTest,
  sx = {}
}: {
  children: ReactNode
  dataTest?: string
  sx?: Record<string, unknown>
}) => (
  <BCBox
    data-test={dataTest}
    className="pdf-avoid-break"
    sx={{
      border: `1px solid ${BORDER}`,
      borderRadius: '4px',
      background: '#fff',
      p: { xs: 1.5, md: 2 },
      minWidth: 0,
      ...sx
    }}
  >
    {children}
  </BCBox>
)

const DetailItems = ({
  items,
  highlightFirst = false
}: {
  items: DetailItem[]
  highlightFirst?: boolean
}) => (
  <BCBox sx={{ display: 'grid', gap: 1.15 }}>
    {items.map((item, index) => (
      <BCBox
        key={item.label}
        sx={{
          display: 'grid',
          gridTemplateColumns: 'minmax(0, 1fr) auto',
          gap: 2,
          alignItems: 'baseline'
        }}
      >
        <BCTypography
          sx={{
            fontSize: highlightFirst && index === 0 ? 18 : 14.5,
            color: DARK
          }}
        >
          {item.label}
        </BCTypography>
        <BCTypography
          sx={{
            fontSize: highlightFirst && index === 0 ? 18 : 14.5,
            color: '#000',
            fontWeight: 700
          }}
        >
          {item.value}
        </BCTypography>
      </BCBox>
    ))}
  </BCBox>
)

const DetailCard = ({
  title,
  items,
  dataTest,
  highlightFirst = false
}: {
  title: string
  items: DetailItem[]
  dataTest?: string
  highlightFirst?: boolean
}) => (
  <CardShell dataTest={dataTest} sx={{ minHeight: 172 }}>
    <BCTypography
      className={highlightFirst ? 'pdf-detail-card-title' : undefined}
      sx={{ fontSize: 15, color: DARK, fontWeight: 700, mb: 2.5 }}
    >
      {title}
    </BCTypography>
    <DetailItems items={items} highlightFirst={highlightFirst} />
  </CardShell>
)

const DefinitionCard = ({ title, body }: { title: string; body: string }) => (
  <CardShell>
    <BCTypography sx={{ fontSize: 15, color: DARK, fontWeight: 700, mb: 2.25 }}>
      {title}
    </BCTypography>
    <BCTypography sx={{ fontSize: 14.5, color: DARK, lineHeight: 1.4 }}>
      {body}
    </BCTypography>
  </CardShell>
)

const DownloadControls = ({
  reportKey,
  title,
  onCsv,
  csvLabel
}: {
  reportKey: ReportKey
  title: string
  onCsv: () => void
  csvLabel: string
}) => (
  <BCBox
    className="no-print"
    sx={{ display: 'flex', justifyContent: 'flex-start', mt: 1.25 }}
  >
    <BCButton
      variant="contained"
      color="primary"
      size="small"
      startIcon={<DownloadOutlinedIcon sx={{ width: 20, height: 20 }} />}
      data-test={`download-${reportKey}-csv`}
      aria-label={`${title} ${csvLabel}`}
      onClick={onCsv}
      sx={{
        textTransform: 'none',
        borderRadius: '3px',
        backgroundColor: NAVY,
        '&:hover': { backgroundColor: LINK }
      }}
    >
      {csvLabel}
    </BCButton>
  </BCBox>
)

type MarketReportTableColumn = {
  key: string
  header: string
  value: (row: MarketReportPeriod) => string
  exportValue: (row: MarketReportPeriod) => string | number
}

type TableExportRow = Record<string, string | number>

const MarketReportTable = ({
  reportKey,
  rows,
  periodHeader,
  columns,
  noDataLabel
}: {
  reportKey: ReportKey
  rows: MarketReportPeriod[]
  periodHeader: string
  columns: MarketReportTableColumn[]
  noDataLabel: string
}) => (
  <BCBox
    className="print-table"
    sx={{
      border: `1px solid ${BORDER}`,
      borderRadius: '4px',
      overflow: 'auto',
      maxHeight: 420
    }}
  >
    <Box
      component="table"
      sx={{
        width: '100%',
        minWidth:
          reportKey === 'monthly'
            ? 2300
            : reportKey === 'agreementMonthly'
              ? 550
              : 920,
        borderCollapse: 'separate',
        borderSpacing: 0,
        fontSize: 14
      }}
    >
      <Box
        component="thead"
        sx={{
          position: 'sticky',
          top: 0,
          zIndex: 2,
          background: '#F2F2F2',
          '& th': {
            textAlign: 'right',
            p: '10px 16px',
            fontWeight: 700,
            fontSize: 13,
            color: LINK,
            borderBottom: `1px solid ${BORDER}`,
            whiteSpace: 'nowrap',
            background: '#F2F2F2'
          },
          '& th:first-of-type': {
            textAlign: 'left',
            ...(reportKey === 'monthly'
              ? {
                  position: 'sticky',
                  left: 0,
                  zIndex: 3,
                  boxShadow: '2px 0 0 #D8D8D8'
                }
              : {})
          }
        }}
      >
        <tr>
          <th>{periodHeader}</th>
          {columns.map((column) => (
            <th key={column.key}>{column.header}</th>
          ))}
        </tr>
      </Box>
      <Box
        component="tbody"
        sx={{
          '& td': {
            textAlign: 'right',
            p: '9px 16px',
            color: DARK,
            borderBottom: '1px solid #ECECEC',
            whiteSpace: 'nowrap',
            background: '#fff'
          },
          '& td:first-of-type': {
            textAlign: 'left',
            color: LINK,
            ...(reportKey === 'monthly'
              ? {
                  position: 'sticky',
                  left: 0,
                  zIndex: 1,
                  boxShadow: '2px 0 0 #ECECEC'
                }
              : {})
          },
          '& tr:hover td': { background: '#F8FAFC' }
        }}
      >
        {rows.length === 0 ? (
          <tr className="pdf-avoid-row">
            <td
              colSpan={columns.length + 1}
              style={{ textAlign: 'left', color: MUTED }}
            >
              {noDataLabel}
            </td>
          </tr>
        ) : (
          [...rows].reverse().map((r) => (
            <tr key={r.period} className="pdf-avoid-row">
              <td>{fmtPeriod(r.period)}</td>
              {columns.map((column) => (
                <td
                  key={column.key}
                  style={
                    column.key === 'weightedAvgPrice'
                      ? { fontWeight: 700, color: NAVY }
                      : undefined
                  }
                >
                  {column.value(r)}
                </td>
              ))}
            </tr>
          ))
        )}
      </Box>
    </Box>
  </BCBox>
)

const ReportSection = ({
  title,
  children,
  dataTest,
  className
}: {
  title: string
  children: ReactNode
  dataTest?: string
  className?: string
}) => (
  <Accordion
    component="section"
    className={className}
    data-test={dataTest}
    defaultExpanded
    disableGutters
    sx={{
      border: `1px solid ${BORDER}`,
      borderRadius: '4px',
      background: '#fff',
      boxShadow: '0 1px 3px rgba(0,0,0,0.18)',
      mb: 3,
      '&:before': { display: 'none' },
      '&.Mui-expanded': { m: '0 0 24px' }
    }}
  >
    <AccordionSummary
      expandIcon={<ExpandMore sx={{ width: '2rem', height: '2rem' }} />}
      sx={{
        minHeight: 58,
        px: { xs: 2, md: 3 },
        '& .MuiAccordionSummary-content': { my: 1.5 }
      }}
    >
      <BCTypography
        variant="h2"
        sx={{ fontSize: 20, fontWeight: 700, color: NAVY }}
      >
        {title}
      </BCTypography>
    </AccordionSummary>
    <AccordionDetails
      sx={{ px: { xs: 2, md: 3 }, pt: 0, pb: { xs: 2, md: 3 } }}
    >
      {children}
    </AccordionDetails>
  </Accordion>
)

export const PublicMarketData = () => {
  const { t } = useTranslation()
  const { data: reportData, isLoading } = useCreditMarketPublicReport()
  const data = reportData as PublicMarketReportPayload | undefined
  const [gran, setGran] = useState<Granularity>('quarter')
  const [isExportingPdf, setIsExportingPdf] = useState(false)
  const [activeMainChartIndex, setActiveMainChartIndex] = useState<
    number | null
  >(null)
  const [activeA1ChartIndex, setActiveA1ChartIndex] = useState<number | null>(
    null
  )
  const reportRef = useRef<HTMLDivElement | null>(null)
  const mainChartRef = useRef<ReactECharts | null>(null)
  const monthlyAvgChartRef = useRef<ReactECharts | null>(null)

  // Charts render at their on-screen container width; the browser doesn't
  // automatically re-layout echarts canvases for the print stylesheet, so
  // resize them explicitly around the print event to avoid clipped/blank
  // charts in the printed/PDF output.
  useEffect(() => {
    const resizeCharts = () => {
      ;[mainChartRef, monthlyAvgChartRef].forEach((ref) => {
        ref.current?.getEchartsInstance().resize()
      })
    }
    window.addEventListener('beforeprint', resizeCharts)
    window.addEventListener('afterprint', resizeCharts)
    return () => {
      window.removeEventListener('beforeprint', resizeCharts)
      window.removeEventListener('afterprint', resizeCharts)
    }
  }, [])

  const seriesKey: ReportKey = {
    month: 'monthly',
    quarter: 'quarterly',
    year: 'annual'
  }[gran] as ReportKey
  const series = useMemo(() => data?.[seriesKey] ?? [], [data, seriesKey])
  const kpis = data?.kpis
  const ytdKpis = data?.ytdKpis ?? kpis
  const allTime = data?.allTime
  const agreementMonthlyChartRows = useMemo(() => {
    if (!data) return []
    const rows = data.agreementMonthly ?? []
    const [year, month] = data.currentMonth.split('-').map(Number)
    const rowsByMonth = new Map(rows.map((row) => [row.period, row]))
    return Array.from({ length: AGREEMENT_MONTHS }, (_, index) => {
      const date = new Date(
        Date.UTC(year, month - AGREEMENT_MONTHS + index - 1, 1)
      )
      const period = `${date.getUTCFullYear()}-${String(
        date.getUTCMonth() + 1
      ).padStart(2, '0')}`
      return {
        period,
        weightedAvgPrice: rowsByMonth.get(period)?.weightedAvgPrice ?? null,
        volume: rowsByMonth.get(period)?.volume ?? null,
        transfers: rowsByMonth.get(period)?.transfers ?? null,
        minPrice: rowsByMonth.get(period)?.minPrice ?? null,
        maxPrice: rowsByMonth.get(period)?.maxPrice ?? null
      }
    })
  }, [data])
  const agreementMonthlyRows = (data?.agreementMonthly ?? []).filter((row) =>
    agreementMonthlyChartRows.some((month) => month.period === row.period)
  )

  const chartOption = useMemo(() => {
    const priceName = t('publicDashboard.marketData.kpi.avgPrice')
    const volName = t('publicDashboard.marketData.tables.volume')
    const minPriceName = t(
      'publicDashboard.marketData.trendCharts.minimumPrice'
    )
    const maxPriceName = t(
      'publicDashboard.marketData.trendCharts.maximumPrice'
    )
    return {
      aria: {
        enabled: true,
        label: {
          description: t(
            'publicDashboard.marketData.trendCharts.priceVolumeChartAriaDescription'
          )
        }
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' },
        formatter: (params: TooltipParam[]) => {
          if (!params || !params.length) return ''
          const lines = params
            .map((p) => {
              const value =
                p.value == null
                  ? '—'
                  : p.seriesName === volName
                    ? intFmt.format(Math.round(p.value))
                    : price2Fmt.format(p.value)
              return `${p.marker}${p.seriesName}: ${value}`
            })
            .join('<br/>')
          return `${params[0].axisValue}<br/>${lines}`
        }
      },
      legend: {
        show: false
      },
      grid: {
        left: '2%',
        right: '8%',
        bottom: '12%',
        top: '8%',
        containLabel: true
      },
      xAxis: {
        type: 'category',
        data: series.map((p) => p.period),
        axisLabel: { color: '#767676', fontSize: 10 }
      },
      yAxis: [
        {
          type: 'value',
          name: 'CA$/credit',
          axisLabel: { color: '#767676', fontSize: 10 },
          splitLine: { lineStyle: { color: '#ECECEC' } }
        },
        {
          type: 'value',
          name: volName,
          nameTextStyle: { fontSize: 10 },
          splitLine: { show: false },
          axisLabel: { show: true, color: '#767676', fontSize: 10 }
        }
      ],
      series: [
        {
          name: volName,
          type: 'bar',
          yAxisIndex: 1,
          barMaxWidth: 26,
          itemStyle: { color: 'rgba(252,186,25,0.75)' },
          data: series.map((p) => p.volume)
        },
        {
          name: priceName,
          type: 'line',
          symbol: 'circle',
          symbolSize: 7,
          lineStyle: { width: 2.5, color: NAVY },
          itemStyle: { color: '#fff', borderColor: NAVY, borderWidth: 2 },
          connectNulls: true,
          data: series.map((p) => p.weightedAvgPrice)
        },
        {
          name: minPriceName,
          type: 'line',
          symbol: 'triangle',
          symbolSize: 7,
          lineStyle: { width: 2, color: '#007A5E', type: 'dashed' },
          itemStyle: { color: '#007A5E' },
          connectNulls: true,
          data: series.map((p) => p.minPrice)
        },
        {
          name: maxPriceName,
          type: 'line',
          symbol: 'diamond',
          symbolSize: 7,
          lineStyle: { width: 2, color: '#A52834', type: 'dotted' },
          itemStyle: { color: '#A52834' },
          connectNulls: true,
          data: series.map((p) => p.maxPrice)
        }
      ]
    }
  }, [series, t])

  const monthlyAverageChartOption = useMemo(() => {
    const title = t(
      'publicDashboard.marketData.trendCharts.monthlyAverageTitle'
    )
    const volumeName = t('publicDashboard.marketData.tables.volume')
    const priceName = t(
      'publicDashboard.marketData.trendCharts.weightedAverage'
    )
    const minPriceName = t('publicDashboard.marketData.tables.minPrice')
    const maxPriceName = t('publicDashboard.marketData.tables.maxPrice')
    return {
      aria: {
        enabled: true,
        label: {
          description: t(
            'publicDashboard.marketData.trendCharts.a1ChartAriaDescription'
          )
        }
      },
      tooltip: {
        trigger: 'axis',
        formatter: (params: TooltipParam[]) =>
          `${params[0]?.axisValue ?? ''}<br/>${params
            .map(
              (p) =>
                `${p.marker}${p.seriesName}: ${
                  p.value == null
                    ? '—'
                    : p.seriesName === volumeName
                      ? intFmt.format(p.value)
                      : price2Fmt.format(p.value)
                }`
            )
            .join('<br/>')}`
      },
      title: { text: title, textStyle: { fontSize: 13, color: DARK } },
      legend: {
        data: [priceName, volumeName, minPriceName, maxPriceName],
        bottom: 0
      },
      grid: { left: '10%', right: '10%', top: '20%', bottom: '28%' },
      xAxis: {
        type: 'category',
        data: agreementMonthlyChartRows.map((p) => fmtPeriod(p.period)),
        axisLabel: { interval: 0, rotate: 35, fontSize: 10 }
      },
      yAxis: [
        {
          type: 'value',
          name: 'CA$',
          axisLabel: { formatter: (value: number) => `CA$${value}` }
        },
        { type: 'value', name: volumeName, splitLine: { show: false } }
      ],
      series: [
        {
          name: priceName,
          type: 'line',
          smooth: false,
          symbol: 'circle',
          symbolSize: 6,
          itemStyle: { color: '#4BA3E3' },
          lineStyle: { color: '#4BA3E3', width: 2 },
          label: {
            show: true,
            position: 'top',
            distance: 8,
            fontSize: 10,
            color: DARK,
            backgroundColor: 'rgba(255,255,255,0.9)',
            borderRadius: 2,
            padding: [2, 3],
            formatter: (p: { value: number | null }) =>
              p.value == null ? '' : price2Fmt.format(p.value)
          },
          labelLayout: { hideOverlap: true },
          data: agreementMonthlyChartRows.map((p) => p.weightedAvgPrice)
        },
        {
          name: volumeName,
          type: 'bar',
          yAxisIndex: 1,
          itemStyle: { color: 'rgba(252,186,25,0.75)' },
          data: agreementMonthlyChartRows.map((p) => p.volume)
        },
        {
          name: minPriceName,
          type: 'line',
          symbol: 'triangle',
          symbolSize: 6,
          itemStyle: { color: '#007A5E' },
          lineStyle: { color: '#007A5E', width: 2, type: 'dashed' },
          data: agreementMonthlyChartRows.map((p) => p.minPrice)
        },
        {
          name: maxPriceName,
          type: 'line',
          symbol: 'diamond',
          symbolSize: 6,
          itemStyle: { color: '#A52834' },
          lineStyle: { color: '#A52834', width: 2, type: 'dotted' },
          data: agreementMonthlyChartRows.map((p) => p.maxPrice)
        }
      ]
    }
  }, [agreementMonthlyChartRows, t])

  const keyboardHelp = t(
    'publicDashboard.marketData.trendCharts.chartKeyboardInstructions'
  )
  const mainChartAnnouncement =
    activeMainChartIndex === null || !series[activeMainChartIndex]
      ? ''
      : t(
          'publicDashboard.marketData.trendCharts.priceVolumeChartKeyboardAnnouncement',
          {
            period: fmtPeriod(series[activeMainChartIndex].period),
            weightedAverage:
              series[activeMainChartIndex].weightedAvgPrice == null
                ? '—'
                : price2Fmt.format(
                    series[activeMainChartIndex].weightedAvgPrice
                  ),
            minimumPrice:
              series[activeMainChartIndex].minPrice == null
                ? '—'
                : price2Fmt.format(series[activeMainChartIndex].minPrice),
            maximumPrice:
              series[activeMainChartIndex].maxPrice == null
                ? '—'
                : price2Fmt.format(series[activeMainChartIndex].maxPrice),
            volume: intFmt.format(series[activeMainChartIndex].volume)
          }
        )
  const a1ChartAnnouncement =
    activeA1ChartIndex === null ||
    !agreementMonthlyChartRows[activeA1ChartIndex]
      ? ''
      : t(
          'publicDashboard.marketData.trendCharts.a1ChartKeyboardAnnouncement',
          {
            period: fmtPeriod(
              agreementMonthlyChartRows[activeA1ChartIndex].period
            ),
            price:
              agreementMonthlyChartRows[activeA1ChartIndex].weightedAvgPrice ==
              null
                ? '—'
                : price2Fmt.format(
                    agreementMonthlyChartRows[activeA1ChartIndex]
                      .weightedAvgPrice
                  ),
            minimumPrice:
              agreementMonthlyChartRows[activeA1ChartIndex].minPrice == null
                ? '—'
                : price2Fmt.format(
                    agreementMonthlyChartRows[activeA1ChartIndex].minPrice
                  ),
            maximumPrice:
              agreementMonthlyChartRows[activeA1ChartIndex].maxPrice == null
                ? '—'
                : price2Fmt.format(
                    agreementMonthlyChartRows[activeA1ChartIndex].maxPrice
                  ),
            volume:
              agreementMonthlyChartRows[activeA1ChartIndex].volume == null
                ? '—'
                : intFmt.format(
                    agreementMonthlyChartRows[activeA1ChartIndex].volume
                  )
          }
        )

  const classificationItems = [
    {
      key: 'a',
      title: t('publicDashboard.marketData.classifications.a.title'),
      body: t('publicDashboard.marketData.classifications.a.body')
    },
    {
      key: 'b',
      title: t('publicDashboard.marketData.classifications.b.title'),
      body: t('publicDashboard.marketData.classifications.b.body')
    },
    {
      key: 'c',
      title: t('publicDashboard.marketData.classifications.c.title'),
      body: t('publicDashboard.marketData.classifications.c.body')
    }
  ]

  const periodHeaderFor = (_key: ReportKey) =>
    ({
      agreementMonthly: t('publicDashboard.marketData.tables.agreementMonth'),
      monthly: t('publicDashboard.marketData.tables.recordedMonth'),
      quarterly: t('publicDashboard.marketData.tables.quarter'),
      annual: t('publicDashboard.marketData.tables.year')
    })[_key]

  const nullableNumber = (value: number | null | undefined) =>
    value != null ? Number(value.toFixed(2)) : ''
  const formatNullablePrice = (value: number | null | undefined) =>
    value != null ? price2Fmt.format(value) : '—'

  const summaryTableColumns: MarketReportTableColumn[] = [
    {
      key: 'transfers',
      header: t('publicDashboard.marketData.tables.transfers'),
      value: (r) => intFmt.format(r.transfers),
      exportValue: (r) => r.transfers
    },
    {
      key: 'volume',
      header: t('publicDashboard.marketData.tables.volumeCredits'),
      value: (r) => intFmt.format(r.volume),
      exportValue: (r) => r.volume
    },
    {
      key: 'weightedAvgPrice',
      header: t('publicDashboard.marketData.tables.weightedAveragePrice'),
      value: (r) => formatNullablePrice(r.weightedAvgPrice),
      exportValue: (r) => nullableNumber(r.weightedAvgPrice)
    },
    {
      key: 'minPrice',
      header: t('publicDashboard.marketData.tables.minUnitPriceCad'),
      value: (r) => formatNullablePrice(r.minPrice),
      exportValue: (r) => nullableNumber(r.minPrice)
    },
    {
      key: 'maxPrice',
      header: t('publicDashboard.marketData.tables.maxUnitPriceCad'),
      value: (r) => formatNullablePrice(r.maxPrice),
      exportValue: (r) => nullableNumber(r.maxPrice)
    }
  ]

  const monthlyTableColumns: MarketReportTableColumn[] = [
    {
      key: 'categoryATransfers',
      header: t('publicDashboard.marketData.tables.categoryATransfers'),
      value: (r) => intFmt.format(r.categoryATransfers ?? 0),
      exportValue: (r) => r.categoryATransfers ?? 0
    },
    {
      key: 'categoryACreditVolume',
      header: t('publicDashboard.marketData.tables.categoryACreditVolume'),
      value: (r) => intFmt.format(r.categoryACreditVolume ?? 0),
      exportValue: (r) => r.categoryACreditVolume ?? 0
    },
    {
      key: 'categoryAAveragePrice',
      header: t('publicDashboard.marketData.tables.categoryAAveragePrice'),
      value: (r) => formatNullablePrice(r.categoryAAveragePrice),
      exportValue: (r) => nullableNumber(r.categoryAAveragePrice)
    },
    {
      key: 'categoryBTransfers',
      header: t('publicDashboard.marketData.tables.categoryBTransfers'),
      value: (r) => intFmt.format(r.categoryBTransfers ?? 0),
      exportValue: (r) => r.categoryBTransfers ?? 0
    },
    {
      key: 'categoryBCreditVolume',
      header: t('publicDashboard.marketData.tables.categoryBCreditVolume'),
      value: (r) => intFmt.format(r.categoryBCreditVolume ?? 0),
      exportValue: (r) => r.categoryBCreditVolume ?? 0
    },
    {
      key: 'categoryBAveragePrice',
      header: t('publicDashboard.marketData.tables.categoryBAveragePrice'),
      value: (r) => formatNullablePrice(r.categoryBAveragePrice),
      exportValue: (r) => nullableNumber(r.categoryBAveragePrice)
    },
    {
      key: 'categoryCTransfers',
      header: t('publicDashboard.marketData.tables.categoryCTransfers'),
      value: (r) => intFmt.format(r.categoryCTransfers ?? 0),
      exportValue: (r) => r.categoryCTransfers ?? 0
    },
    {
      key: 'categoryCCreditVolume',
      header: t('publicDashboard.marketData.tables.categoryCCreditVolume'),
      value: (r) => intFmt.format(r.categoryCCreditVolume ?? 0),
      exportValue: (r) => r.categoryCCreditVolume ?? 0
    },
    {
      key: 'categoryCAveragePrice',
      header: t('publicDashboard.marketData.tables.categoryCAveragePrice'),
      value: (r) => formatNullablePrice(r.categoryCAveragePrice),
      exportValue: (r) => nullableNumber(r.categoryCAveragePrice)
    },
    {
      key: 'transfers',
      header: t('publicDashboard.marketData.tables.allTransfers'),
      value: (r) => intFmt.format(r.transfers),
      exportValue: (r) => r.transfers
    },
    {
      key: 'volume',
      header: t('publicDashboard.marketData.tables.allVolumeCredits'),
      value: (r) => intFmt.format(r.volume),
      exportValue: (r) => r.volume
    },
    {
      key: 'weightedAvgPrice',
      header: t('publicDashboard.marketData.tables.allWeightedAveragePrice'),
      value: (r) => formatNullablePrice(r.weightedAvgPrice),
      exportValue: (r) => nullableNumber(r.weightedAvgPrice)
    },
    {
      key: 'minPrice',
      header: t('publicDashboard.marketData.tables.allMinUnitPriceCad'),
      value: (r) => formatNullablePrice(r.minPrice),
      exportValue: (r) => nullableNumber(r.minPrice)
    },
    {
      key: 'maxPrice',
      header: t('publicDashboard.marketData.tables.allMaxUnitPriceCad'),
      value: (r) => formatNullablePrice(r.maxPrice),
      exportValue: (r) => nullableNumber(r.maxPrice)
    }
  ]

  const columnsForReport = (key: ReportKey) => {
    if (key === 'monthly') return monthlyTableColumns
    if (key === 'annual') {
      return [
        ...summaryTableColumns,
        {
          key: 'transferValue',
          header: t('publicDashboard.marketData.tables.transferValue'),
          value: (r: MarketReportPeriod) =>
            formatNullablePrice(r.transferValue),
          exportValue: (r: MarketReportPeriod) =>
            nullableNumber(r.transferValue)
        }
      ]
    }
    return summaryTableColumns
  }

  const displayRows = (rows: MarketReportPeriod[]) => [...rows].reverse()

  const tableExportRows = (
    key: ReportKey,
    rows: MarketReportPeriod[]
  ): TableExportRow[] =>
    displayRows(rows).map((r) => {
      const exportRow: TableExportRow = {
        [periodHeaderFor(key)]: fmtPeriod(r.period) ?? ''
      }
      columnsForReport(key).forEach((column) => {
        exportRow[column.header] = column.exportValue(r)
      })
      return exportRow
    })

  const tableExportHeaders = (key: ReportKey) => [
    periodHeaderFor(key),
    ...columnsForReport(key).map((column) => column.header)
  ]

  const isCurrencyExportHeader = (header: string) => {
    const lower = header.toLowerCase()
    return (
      lower.includes('price') ||
      lower.includes('cad') ||
      lower.includes('$') ||
      lower.includes('transfer value')
    )
  }

  const isIntegerExportHeader = (header: string) => {
    const lower = header.toLowerCase()
    return (
      lower.includes('transfer') ||
      lower.includes('volume') ||
      lower.includes('credits')
    )
  }

  const buildFormattedWorksheet = (
    key: ReportKey,
    rows: MarketReportPeriod[]
  ) => {
    const exportRows = tableExportRows(key, rows)
    const headers = tableExportHeaders(key)
    const worksheet = XLSX.utils.json_to_sheet(exportRows, { header: headers })
    const ref = worksheet['!ref']

    if (!ref) return worksheet

    const range = XLSX.utils.decode_range(ref)
    worksheet['!autofilter'] = { ref }
    worksheet['!cols'] = headers.map((header) => {
      const values = exportRows
        .slice(0, 100)
        .map((row) => String(row[header] ?? ''))
      return {
        wch: Math.min(
          Math.max(header.length, ...values.map((v) => v.length)) + 2,
          34
        )
      }
    })

    headers.forEach((header, columnIndex) => {
      const headerCell =
        worksheet[XLSX.utils.encode_cell({ r: 0, c: columnIndex })]
      if (headerCell) {
        headerCell.s = {
          font: { bold: true, color: { rgb: 'FFFFFF' } },
          fill: { fgColor: { rgb: '003366' } }
        }
      }

      for (let rowIndex = 1; rowIndex <= range.e.r; rowIndex += 1) {
        const cell =
          worksheet[XLSX.utils.encode_cell({ r: rowIndex, c: columnIndex })]
        if (!cell || typeof cell.v !== 'number') continue
        if (isCurrencyExportHeader(header)) {
          cell.z = '$#,##0.00'
        } else if (isIntegerExportHeader(header)) {
          cell.z = '#,##0'
        }
      }
    })

    return worksheet
  }

  const fileNameFor = (key: ReportKey, format: 'csv' | 'xlsx') =>
    `lcfs-credit-market-${reportTypeName(key)}-report-${todayStamp()}.${format}`

  const downloadCsv = (key: ReportKey, rows: MarketReportPeriod[]) => {
    const exportRows: TableExportRow[] = tableExportRows(key, rows)
    const headers = tableExportHeaders(key)
    const escapeCsvValue = (value: string | number) => {
      const text = String(value ?? '')
      return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
    }
    const csv = [
      headers.map(escapeCsvValue).join(','),
      ...exportRows.map((row) =>
        headers
          .map((header) => escapeCsvValue(row[header] as string | number))
          .join(',')
      )
    ].join('\r\n')

    const blob = new Blob([`\uFEFF${csv}`], {
      type: 'text/csv;charset=utf-8;'
    })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = fileNameFor(key, 'csv')
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
  }

  const downloadCombinedExcel = () => {
    const workbook = XLSX.utils.book_new()
    const reports = [
      {
        key: 'agreementMonthly' as ReportKey,
        rows: agreementMonthlyRows
      },
      { key: 'monthly' as ReportKey, rows: data?.monthly ?? [] },
      { key: 'quarterly' as ReportKey, rows: data?.quarterly ?? [] },
      { key: 'annual' as ReportKey, rows: data?.annual ?? [] }
    ]

    reports.forEach(({ key, rows }) => {
      const worksheet = buildFormattedWorksheet(key, rows)
      XLSX.utils.book_append_sheet(
        workbook,
        worksheet,
        `${reportTypeName(key)} report`.slice(0, 31)
      )
    })

    XLSX.writeFile(workbook, `lcfs-credit-market-report-${todayStamp()}.xlsx`, {
      bookType: 'xlsx'
    })
  }

  const downloadPdf = async () => {
    if (!reportRef.current || isExportingPdf) return
    setIsExportingPdf(true)
    try {
      const node = reportRef.current
      type PxRange = { top: number; bottom: number }
      const isRendered = (el: HTMLElement) => el.getClientRects().length > 0

      // Snapshot each chart at its on-screen aspect ratio. The cloned DOM is
      // laid out at a different width than the screen and echarts won't
      // re-render there, so the raw canvases would overflow/clip the page.
      const chartSnapshots = Array.from(
        node.querySelectorAll<HTMLElement>('.echarts-for-react')
      ).map((el) => {
        const instance = getInstanceByDom(el)
        if (!instance) return null
        return {
          src: instance.getDataURL({
            type: 'png',
            pixelRatio: 2,
            backgroundColor: '#ffffff'
          }),
          width: instance.getWidth(),
          height: instance.getHeight()
        }
      })

      // Shared clone preparation for every capture: strip interactive
      // chrome, expand collapsed sections, compact the tables, swap charts for
      // their snapshots and lay the report out at the requested width.
      const prepareClone = (clonedDoc: Document, widthPx: number) => {
        clonedDoc.querySelectorAll<HTMLElement>('.no-print').forEach((el) => {
          el.style.display = 'none'
        })
        clonedDoc
          .querySelectorAll<HTMLElement>('.MuiCollapse-root')
          .forEach((el) => {
            el.style.height = 'auto'
            el.style.visibility = 'visible'
          })
        clonedDoc
          .querySelectorAll<HTMLElement>('.MuiCollapse-wrapper')
          .forEach((el) => {
            el.style.display = 'block'
          })
        clonedDoc
          .querySelectorAll<HTMLElement>('.print-table')
          .forEach((el) => {
            el.style.maxHeight = 'none'
            el.style.overflow = 'visible'
          })
        // Collapse the wide scrolling tables to the page width: drop the
        // min-width, let headers wrap and remove the sticky first column.
        clonedDoc
          .querySelectorAll<HTMLElement>('.print-table table')
          .forEach((table) => {
            table.style.minWidth = '0'
            table.style.width = '100%'
            table.style.tableLayout = 'auto'
          })
        clonedDoc
          .querySelectorAll<HTMLElement>('.print-table th, .print-table td')
          .forEach((cell) => {
            cell.style.whiteSpace = 'normal'
            cell.style.padding = '6px 8px'
            cell.style.fontSize = '13px'
            cell.style.position = 'static'
            cell.style.boxShadow = 'none'
          })
        clonedDoc
          .querySelectorAll<HTMLElement>('.print-table tbody')
          .forEach((tbody) => {
            const rows = Array.from(tbody.querySelectorAll('tr'))
            rows.slice(PDF_MAX_TABLE_ROWS).forEach((row) => row.remove())
          })
        clonedDoc
          .querySelectorAll<HTMLElement>('.echarts-for-react')
          .forEach((el, index) => {
            const snapshot = chartSnapshots[index]
            if (!snapshot) return
            const img = clonedDoc.createElement('img')
            img.src = snapshot.src
            // Intrinsic size lets the clone lay out the image (and the
            // page-break measurements below) before the data URL decodes.
            img.width = snapshot.width
            img.height = snapshot.height
            img.style.width = '100%'
            img.style.height = 'auto'
            img.style.display = 'block'
            el.replaceChildren(img)
            el.style.height = 'auto'
            el.style.width = '100%'
          })

        const clonedRoot = clonedDoc.querySelector<HTMLElement>(
          '[data-pdf-root="true"]'
        )
        if (clonedRoot) {
          clonedRoot.style.maxWidth = 'none'
          clonedRoot.style.width = `${widthPx}px`
          const snapshotCards = clonedRoot.querySelector<HTMLElement>(
            '.pdf-snapshot-cards'
          )
          if (snapshotCards) {
            snapshotCards.style.alignItems = 'stretch'
            const titles = Array.from(
              snapshotCards.querySelectorAll<HTMLElement>(
                '.pdf-detail-card-title'
              )
            )
            titles.forEach((title) => {
              title.style.whiteSpace = 'nowrap'
            })
            const titleFontSize = titles.reduce((size, title) => {
              const { clientWidth, scrollWidth } = title
              return clientWidth > 0 && scrollWidth > clientWidth
                ? Math.min(size, (15 * clientWidth * 0.98) / scrollWidth)
                : size
            }, 15)
            titles.forEach((title) => {
              title.style.fontSize = `${titleFontSize}px`
            })
          }
        }
        return clonedRoot
      }

      // Capture the monthly table with its definitions at landscape width.
      const landscapeNodes = Array.from(
        node.querySelectorAll<HTMLElement>('.pdf-landscape')
      )
      const landscapeCanvases: HTMLCanvasElement[] = []
      for (const landscapeNode of landscapeNodes) {
        const isMonthly = landscapeNode.dataset.pdfTable === 'monthly'
        const captureNode = isMonthly
          ? node.querySelector<HTMLElement>('.pdf-classifications-section')
          : landscapeNode
        if (!captureNode) {
          throw new Error('Unable to capture market classifications for PDF')
        }
        landscapeCanvases.push(
          await html2canvas(captureNode, {
            scale: 2,
            useCORS: true,
            backgroundColor: '#ffffff',
            windowWidth: PDF_LANDSCAPE_EXPORT_WIDTH_PX,
            onclone: (clonedDoc) => {
              const clonedRoot = prepareClone(
                clonedDoc,
                PDF_LANDSCAPE_EXPORT_WIDTH_PX
              )
              if (isMonthly && clonedRoot) {
                reorderReportTablesForPdf(clonedRoot)
              }
            }
          })
        )
      }

      let atomicRangesPx: PxRange[] = []
      let fitPageRangesPx: (PxRange & { strictFit: boolean })[] = []
      let forcedPageBreaksPx: number[] = []
      let landscapeTopsPx: number[] = []
      let clonedRootWidthPx = 0

      const canvas = await html2canvas(node, {
        scale: 2,
        useCORS: true,
        backgroundColor: '#ffffff',
        windowWidth: PDF_EXPORT_WIDTH_PX,
        onclone: (clonedDoc) => {
          const clonedRoot = prepareClone(clonedDoc, PDF_EXPORT_WIDTH_PX)
          if (!clonedRoot) return
          groupStatisticsAndTrendsForPdf(clonedRoot)
          reorderReportTablesForPdf(clonedRoot)

          const rootRect = clonedRoot.getBoundingClientRect()
          clonedRootWidthPx = rootRect.width
          const rangeOf = (el: HTMLElement): PxRange => {
            const rect = el.getBoundingClientRect()
            return {
              top: rect.top - rootRect.top,
              bottom: rect.bottom - rootRect.top
            }
          }
          // Record where each landscape block sits, then pull it out of the
          // portrait flow (it was captured separately above). Measuring each
          // one just before hiding it keeps the positions consistent.
          landscapeTopsPx = Array.from(
            clonedRoot.querySelectorAll<HTMLElement>('.pdf-landscape')
          ).map((el) => {
            const top = rangeOf(el).top
            el.style.display = 'none'
            return top
          })
          atomicRangesPx = Array.from(
            clonedRoot.querySelectorAll<HTMLElement>(
              '.pdf-avoid-break, .pdf-avoid-row'
            )
          )
            .filter(isRendered)
            .map(rangeOf)
            .filter((range) => range.bottom > range.top)
          fitPageRangesPx = Array.from(
            clonedRoot.querySelectorAll<HTMLElement>('.pdf-fit-page')
          )
            .filter(isRendered)
            .map((el) => ({
              ...rangeOf(el),
              strictFit: el.classList.contains('pdf-strict-fit')
            }))
            .filter((range) => range.bottom > range.top)
          forcedPageBreaksPx = Array.from(
            clonedRoot.querySelectorAll<HTMLElement>('.pdf-page-break-before')
          )
            .filter(isRendered)
            .map((el) => rangeOf(el).top)
            .filter((top) => top > 0)
        }
      })

      const pdf = new JsPdf({
        orientation: 'p',
        unit: 'mm',
        format: 'a4',
        compress: true
      })
      const marginMm = 8
      const portraitContentWidthMm =
        pdf.internal.pageSize.getWidth() - marginMm * 2
      const portraitContentHeightMm =
        pdf.internal.pageSize.getHeight() - marginMm * 2

      const pxPerMm = canvas.width / portraitContentWidthMm
      const pageHeightPx = Math.floor(portraitContentHeightMm * pxPerMm)
      const maxFitLeadPx = pageHeightPx * PDF_FIT_BLOCK_MAX_LEAD_RATIO

      const canvasScale = clonedRootWidthPx
        ? canvas.width / clonedRootWidthPx
        : 1
      const toCanvasRange = (r: PxRange): PxRange => ({
        top: r.top * canvasScale,
        bottom: r.bottom * canvasScale
      })
      const byTop = (a: { top: number }, b: { top: number }) => a.top - b.top
      const atomicRangesCanvasPx = atomicRangesPx.map(toCanvasRange).sort(byTop)
      const fitPageRangesCanvasPx = fitPageRangesPx
        .map((range) => ({
          ...toCanvasRange(range),
          strictFit: range.strictFit
        }))
        .sort(byTop)
      const landscapeInserts = landscapeTopsPx
        .map((top, index) => ({
          top: top * canvasScale,
          canvas: landscapeCanvases[index]
        }))
        .filter((insert) => insert.canvas)
        .sort(byTop)
      const forcedPageBreaksCanvasPx = [
        ...forcedPageBreaksPx.map((top) => top * canvasScale),
        ...landscapeInserts.map((insert) => insert.top)
      ].sort((a, b) => a - b)

      // Trailing/intermediate slices made only of padding, borders and
      // shadows (no text or graphics) are not worth a page of their own.
      const isVisuallyBlank = (pageCanvas: HTMLCanvasElement) => {
        const ctx = pageCanvas.getContext('2d')
        if (!ctx) return false
        const { data } = ctx.getImageData(
          0,
          0,
          pageCanvas.width,
          pageCanvas.height
        )
        for (let i = 0; i < data.length; i += 4) {
          if (
            data[i] < PDF_BLANK_LUMA_MIN ||
            data[i + 1] < PDF_BLANK_LUMA_MIN ||
            data[i + 2] < PDF_BLANK_LUMA_MIN
          ) {
            return false
          }
        }
        return true
      }

      let pageIndex = 0
      const addImagePage = (
        pageCanvas: HTMLCanvasElement,
        orientation: 'p' | 'l'
      ) => {
        if (pageIndex > 0) pdf.addPage('a4', orientation)
        pageIndex += 1
        const contentWidthMm = pdf.internal.pageSize.getWidth() - marginMm * 2
        const contentHeightMm = pdf.internal.pageSize.getHeight() - marginMm * 2
        // Fill the page width, shrinking further only if the slice would
        // otherwise overflow the page height, so it always fits on one page.
        const mmPerPx = Math.min(
          contentWidthMm / pageCanvas.width,
          contentHeightMm / pageCanvas.height
        )
        const drawWidthMm = pageCanvas.width * mmPerPx
        const drawHeightMm = pageCanvas.height * mmPerPx
        pdf.addImage(
          pageCanvas.toDataURL('image/png'),
          'PNG',
          marginMm + (contentWidthMm - drawWidthMm) / 2,
          marginMm,
          drawWidthMm,
          drawHeightMm
        )
      }

      const addPortraitSlice = (startPx: number, endPx: number) => {
        const sliceHeightPx = Math.max(1, Math.round(endPx - startPx))
        const pageCanvas = document.createElement('canvas')
        pageCanvas.width = canvas.width
        pageCanvas.height = sliceHeightPx
        const ctx = pageCanvas.getContext('2d')
        if (ctx) {
          ctx.drawImage(
            canvas,
            0,
            startPx,
            canvas.width,
            sliceHeightPx,
            0,
            0,
            canvas.width,
            sliceHeightPx
          )
        }
        if (
          sliceHeightPx < pageHeightPx * PDF_BLANK_CHECK_MAX_RATIO &&
          isVisuallyBlank(pageCanvas)
        ) {
          return
        }
        addImagePage(pageCanvas, 'p')
      }

      let nextLandscape = 0
      const flushLandscapePagesUpTo = (px: number) => {
        while (
          nextLandscape < landscapeInserts.length &&
          landscapeInserts[nextLandscape].top <= px + 1
        ) {
          addImagePage(landscapeInserts[nextLandscape].canvas, 'l')
          nextLandscape += 1
        }
      }

      let renderedPx = 0
      while (renderedPx < canvas.height) {
        flushLandscapePagesUpTo(renderedPx)
        let candidateEnd = Math.min(renderedPx + pageHeightPx, canvas.height)

        const forcedBreak = forcedPageBreaksCanvasPx.find(
          (top) => top > renderedPx + 1 && top < candidateEnd
        )
        if (forcedBreak) candidateEnd = forcedBreak

        // Keep fit-to-page blocks together.
        const fitBlock = fitPageRangesCanvasPx.find(
          (r) => r.top >= renderedPx - 1 && r.top < candidateEnd
        )
        if (fitBlock) {
          const end = pdfFitBlockEnd(
            renderedPx,
            candidateEnd,
            fitBlock,
            maxFitLeadPx,
            fitBlock.strictFit
          )
          if (end === fitBlock.bottom) {
            addPortraitSlice(renderedPx, fitBlock.bottom)
            renderedPx = fitBlock.bottom
            continue
          }
          candidateEnd = end
        }

        const breaking = atomicRangesCanvasPx.find(
          (r) =>
            r.top > renderedPx &&
            r.top < candidateEnd &&
            r.bottom > candidateEnd &&
            r.bottom - r.top <= pageHeightPx
        )
        if (breaking && breaking.top > renderedPx) {
          candidateEnd = breaking.top
        }

        addPortraitSlice(renderedPx, candidateEnd)
        renderedPx = candidateEnd
      }
      flushLandscapePagesUpTo(canvas.height)

      pdf.save(`lcfs-credit-market-report-${todayStamp()}.pdf`)
    } finally {
      setIsExportingPdf(false)
    }
  }

  const reportTables = [
    {
      key: 'monthly' as ReportKey,
      title: t('publicDashboard.marketData.tables.monthly')
    },
    {
      key: 'quarterly' as ReportKey,
      title: t('publicDashboard.marketData.tables.quarterly')
    },
    {
      key: 'annual' as ReportKey,
      title: t('publicDashboard.marketData.tables.annual')
    }
  ]

  const latestMonth = /^(\d{4})-(\d{2})$/.exec(kpis?.labelPeriod ?? '')
  const validLatestMonth =
    latestMonth && Number(latestMonth[2]) >= 1 && Number(latestMonth[2]) <= 12
  const latestMonthLabel = validLatestMonth ? fmtPeriod(latestMonth[0]) : '—'
  const latestMonthTitle = validLatestMonth
    ? new Intl.DateTimeFormat('en-CA', {
        month: 'long',
        year: 'numeric',
        timeZone: 'UTC'
      }).format(new Date(`${latestMonth[0]}-01T00:00:00Z`))
    : null
  const monthlyRows = data?.monthly ?? []
  const latestMonthlyRow = monthlyRows[monthlyRows.length - 1]
  const agreementPeriods = agreementMonthlyChartRows.slice(-2)
  const agreementPeriodLabels = agreementPeriods.map((month) =>
    fmtPeriod(month.period)
  )
  const agreementPeriodLabel = agreementPeriodLabels.join(' – ')
  const reportPeriod = agreementPeriods[agreementPeriods.length - 1]?.period
  const reportMonthTitle = reportPeriod
    ? new Intl.DateTimeFormat('en-CA', {
        month: 'long',
        year: 'numeric',
        timeZone: 'UTC'
      }).format(new Date(`${reportPeriod}-01T00:00:00Z`))
    : null
  const agreementRows = agreementMonthlyRows.filter((row) =>
    agreementPeriods.some((month) => month.period === row.period)
  )
  const agreementVolume = agreementRows.reduce(
    (total, row) => total + row.volume,
    0
  )
  const agreementTransfers = agreementRows.reduce(
    (total, row) => total + row.transfers,
    0
  )
  const agreementValue = agreementRows.reduce(
    (total, row) => total + row.transferValue,
    0
  )
  const agreementAverage =
    agreementVolume > 0 ? agreementValue / agreementVolume : null
  const minimumPrices = agreementRows.flatMap((row) =>
    row.minPrice == null ? [] : [row.minPrice]
  )
  const maximumPrices = agreementRows.flatMap((row) =>
    row.maxPrice == null ? [] : [row.maxPrice]
  )
  const agreementDetails: DetailItem[] = [
    {
      label: t('publicDashboard.marketData.tables.weightedAveragePrice'),
      value: agreementAverage == null ? '—' : price2Fmt.format(agreementAverage)
    },
    {
      label: t('publicDashboard.marketData.snapshot.agreementMonths'),
      value: agreementPeriodLabel
    },
    {
      label: t('publicDashboard.marketData.kpi.transfers'),
      value: agreementRows.length ? intFmt.format(agreementTransfers) : '—'
    },
    {
      label: t('publicDashboard.marketData.tables.volumeCredits'),
      value: agreementRows.length ? intFmt.format(agreementVolume) : '—'
    },
    {
      label: t('publicDashboard.marketData.tables.minPrice'),
      value: minimumPrices.length
        ? price2Fmt.format(Math.min(...minimumPrices))
        : '—'
    },
    {
      label: t('publicDashboard.marketData.tables.maxPrice'),
      value: maximumPrices.length
        ? price2Fmt.format(Math.max(...maximumPrices))
        : '—'
    }
  ]
  const allTransfersDetails: DetailItem[] = [
    {
      label: t('publicDashboard.marketData.tables.weightedAveragePrice'),
      value:
        kpis?.weightedAvgPrice?.current != null
          ? price2Fmt.format(kpis.weightedAvgPrice.current)
          : '—'
    },
    {
      label: t('publicDashboard.marketData.tables.month'),
      value: latestMonthLabel || '—'
    },
    {
      label: t('publicDashboard.marketData.kpi.transfers'),
      value:
        latestMonthlyRow?.transfers != null
          ? intFmt.format(latestMonthlyRow.transfers)
          : '—'
    },
    {
      label: t('publicDashboard.marketData.tables.volumeCredits'),
      value:
        kpis?.volume?.current != null ? intFmt.format(kpis.volume.current) : '—'
    },
    {
      label: t('publicDashboard.marketData.tables.minPrice'),
      value:
        latestMonthlyRow?.minPrice != null
          ? price2Fmt.format(latestMonthlyRow.minPrice)
          : '—'
    },
    {
      label: t('publicDashboard.marketData.tables.maxPrice'),
      value:
        latestMonthlyRow?.maxPrice != null
          ? price2Fmt.format(latestMonthlyRow.maxPrice)
          : '—'
    }
  ]

  if (isLoading) {
    return (
      <BCBox display="flex" justifyContent="center" sx={{ py: 8 }}>
        <CircularProgress />
      </BCBox>
    )
  }

  return (
    <>
      <style>{`
        @media print {
          @page {
            size: A4 landscape;
            margin: 12mm 10mm;
          }
        }
      `}</style>
      <BCBox
        ref={reportRef}
        data-pdf-root="true"
        sx={{
          maxWidth: 1380,
          mx: 'auto',
          px: 0,
          py: { xs: 1, md: 2 },
          '@media print': {
            maxWidth: 'none',
            px: 0,
            py: 0,
            '& .no-print': { display: 'none !important' },
            '& section': {
              breakInside: 'avoid',
              boxShadow: 'none',
              borderColor: '#BDBDBD'
            },
            '& .MuiCollapse-root': {
              height: 'auto !important',
              visibility: 'visible !important'
            },
            '& .MuiCollapse-wrapper': {
              display: 'block !important'
            },
            '& .print-table': {
              maxHeight: 'none !important',
              overflow: 'visible !important'
            },
            '& .pdf-avoid-break, & .pdf-avoid-row, & .pdf-fit-page': {
              breakInside: 'avoid',
              pageBreakInside: 'avoid'
            },
            '& .pdf-page-break-before': {
              breakBefore: 'page',
              pageBreakBefore: 'always'
            }
          }
        }}
      >
        <BCBox
          sx={{
            display: 'flex',
            alignItems: { xs: 'flex-start', md: 'flex-end' },
            justifyContent: 'space-between',
            gap: 2,
            flexWrap: 'wrap',
            mb: 3
          }}
        >
          <BCBox sx={{ maxWidth: 760 }}>
            <BCTypography
              variant="h1"
              sx={{ fontSize: 32, fontWeight: 700, color: NAVY, mb: 0.75 }}
            >
              {reportMonthTitle
                ? t('publicDashboard.marketData.titleWithMonth', {
                    month: reportMonthTitle
                  })
                : t('publicDashboard.marketData.title')}
            </BCTypography>
            <BCTypography
              sx={{ fontSize: 18, color: '#000', lineHeight: 1.65 }}
            >
              {t('publicDashboard.marketData.subtitle')}
            </BCTypography>
            <BCTypography
              sx={{
                fontSize: 13,
                color: '#5A6B7A',
                lineHeight: 1.6,
                mt: 1
              }}
              data-test="market-data-disclaimer"
            >
              {t('publicDashboard.marketData.disclaimer')}
            </BCTypography>
          </BCBox>
          <BCBox
            className="no-print"
            sx={{ display: 'flex', gap: 1.5, alignItems: 'center' }}
          >
            <Button
              disableElevation
              onClick={downloadCombinedExcel}
              data-test="download-all-xlsx"
              startIcon={<DownloadOutlinedIcon sx={{ fontSize: 18 }} />}
              sx={{
                backgroundColor: '#fff',
                color: NAVY,
                fontWeight: 700,
                fontSize: 14,
                textTransform: 'none',
                px: 2.5,
                py: 1.1,
                borderRadius: '4px',
                border: `1px solid ${NAVY}`,
                '&:hover': { backgroundColor: '#F2F7FC' }
              }}
            >
              {t('publicDashboard.marketData.downloadAllExcel')}
            </Button>
            <Button
              disableElevation
              onClick={downloadPdf}
              disabled={isExportingPdf}
              data-test="download-pdf"
              startIcon={
                isExportingPdf ? (
                  <CircularProgress size={16} color="inherit" />
                ) : (
                  <PictureAsPdfOutlinedIcon sx={{ fontSize: 18 }} />
                )
              }
              sx={{
                backgroundColor: '#fff',
                color: NAVY,
                fontWeight: 700,
                fontSize: 14,
                textTransform: 'none',
                px: 2.5,
                py: 1.1,
                borderRadius: '4px',
                border: `1px solid ${NAVY}`,
                '&:hover': { backgroundColor: '#F2F7FC' }
              }}
            >
              {isExportingPdf
                ? t('publicDashboard.marketData.generatingPdf')
                : t('publicDashboard.marketData.downloadPdf')}
            </Button>
          </BCBox>
        </BCBox>
        <BCBox sx={{ height: 10, background: NAVY, mb: 2 }} />

        <ReportSection
          title={t('publicDashboard.marketData.sections.currentSnapshot')}
        >
          <BCBox
            className="pdf-snapshot-cards"
            sx={{
              display: 'grid',
              gridTemplateColumns: {
                xs: '1fr',
                md: 'repeat(2, minmax(0, 1fr))'
              },
              alignItems: 'start',
              gap: 1.5
            }}
          >
            <DetailCard
              dataTest="agreement-two-month-details"
              highlightFirst
              title={t(
                'publicDashboard.marketData.snapshot.twoMonthAgreementDetails'
              )}
              items={agreementDetails}
            />
            <DetailCard
              dataTest="average-price-all"
              highlightFirst
              title={
                latestMonthTitle
                  ? t('publicDashboard.marketData.snapshot.allDetails', {
                      month: latestMonthTitle
                    })
                  : t(
                      'publicDashboard.marketData.snapshot.allDetailsUnavailable'
                    )
              }
              items={allTransfersDetails}
            />
          </BCBox>
        </ReportSection>

        <ReportSection
          title={t('publicDashboard.marketData.tables.agreementMonthly')}
          className="pdf-fit-page pdf-strict-fit"
          dataTest="agreement-month-report"
        >
          <BCTypography sx={{ fontSize: 13, color: MUTED, mb: 1 }}>
            {t('publicDashboard.marketData.snapshot.agreementNote')}
          </BCTypography>
          <CardShell dataTest="monthly-average-price-chart" sx={{ mb: 3 }}>
            <BCBox
              tabIndex={0}
              role="group"
              aria-label={t(
                'publicDashboard.marketData.trendCharts.monthlyAverageTitle'
              )}
              aria-describedby="a1-chart-keyboard-help"
              aria-keyshortcuts="ArrowLeft ArrowRight Escape"
              data-test="a1-price-chart-keyboard"
              onKeyDown={(event) =>
                handleChartKeyboardNavigation(
                  event,
                  monthlyAvgChartRef,
                  activeA1ChartIndex,
                  setActiveA1ChartIndex,
                  agreementMonthlyChartRows.length
                )
              }
            >
              <ReactECharts
                ref={monthlyAvgChartRef}
                option={monthlyAverageChartOption}
                style={{ height: 290 }}
              />
              <span id="a1-chart-keyboard-help" className="visually-hidden">
                {keyboardHelp}
              </span>
              <span
                aria-live="polite"
                aria-atomic="true"
                className="visually-hidden"
              >
                {a1ChartAnnouncement}
              </span>
            </BCBox>
          </CardShell>
          <BCBox data-pdf-table="agreementMonthly">
            <BCTypography sx={{ fontSize: 13, color: MUTED, mb: 1 }}>
              {t('publicDashboard.marketData.tables.agreementWindowNote')}
            </BCTypography>
            <MarketReportTable
              reportKey="agreementMonthly"
              rows={agreementMonthlyRows}
              periodHeader={periodHeaderFor('agreementMonthly')}
              columns={columnsForReport('agreementMonthly')}
              noDataLabel={t('publicDashboard.marketData.tables.noData')}
            />
            <DownloadControls
              reportKey="agreementMonthly"
              title={t('publicDashboard.marketData.tables.agreementMonthly')}
              csvLabel={t('publicDashboard.marketData.downloadCsv')}
              onCsv={() =>
                downloadCsv('agreementMonthly', agreementMonthlyRows)
              }
            />
          </BCBox>
        </ReportSection>

        <ReportSection
          className="pdf-market-statistics-section"
          title={t('publicDashboard.marketData.sections.activityAndStatistics')}
        >
          <BCBox
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', lg: '1.1fr 0.9fr' },
              gap: 3,
              alignItems: 'start'
            }}
          >
            <BCBox>
              <BCTypography
                variant="h3"
                sx={{ fontSize: 18, fontWeight: 700, color: NAVY, mb: 2 }}
              >
                {t('publicDashboard.marketData.sections.yearToDateActivity')}
              </BCTypography>
              <BCBox
                sx={{
                  display: 'grid',
                  gridTemplateColumns: {
                    xs: '1fr',
                    md: 'repeat(2, minmax(0, 1fr))'
                  },
                  gap: 2
                }}
              >
                <DetailCard
                  dataTest="kpi-transfers"
                  title={t('publicDashboard.marketData.ytd.transferCount')}
                  items={[
                    {
                      label: t(
                        'publicDashboard.marketData.ytd.currentTransfers'
                      ),
                      value:
                        ytdKpis?.transfers.current != null
                          ? intFmt.format(ytdKpis.transfers.current)
                          : '—'
                    },
                    {
                      label: t(
                        'publicDashboard.marketData.ytd.previousTransfers'
                      ),
                      value:
                        ytdKpis?.transfers.prior != null
                          ? intFmt.format(ytdKpis.transfers.prior)
                          : '—'
                    },
                    {
                      label: t(
                        'publicDashboard.marketData.ytd.percentageChange'
                      ),
                      value:
                        ytdKpis?.transfers.deltaPct != null
                          ? `${percentFmt.format(ytdKpis.transfers.deltaPct)}%`
                          : '—'
                    }
                  ]}
                />
                <DetailCard
                  dataTest="kpi-volume"
                  title={t('publicDashboard.marketData.ytd.transferVolume')}
                  items={[
                    {
                      label: t('publicDashboard.marketData.ytd.currentVolume'),
                      value:
                        ytdKpis?.volume.current != null
                          ? intFmt.format(ytdKpis.volume.current)
                          : '—'
                    },
                    {
                      label: t('publicDashboard.marketData.ytd.previousVolume'),
                      value:
                        ytdKpis?.volume.prior != null
                          ? intFmt.format(ytdKpis.volume.prior)
                          : '—'
                    },
                    {
                      label: t(
                        'publicDashboard.marketData.ytd.percentageChange'
                      ),
                      value:
                        ytdKpis?.volume.deltaPct != null
                          ? `${percentFmt.format(ytdKpis.volume.deltaPct)}%`
                          : '—'
                    }
                  ]}
                />
              </BCBox>
            </BCBox>
            <BCBox>
              <BCTypography
                variant="h3"
                sx={{ fontSize: 18, fontWeight: 700, color: NAVY, mb: 2 }}
              >
                {t('publicDashboard.marketData.sections.cumulativeMarketStats')}
              </BCTypography>
              <DetailCard
                title={t('publicDashboard.marketData.allTimeTitle')}
                items={[
                  {
                    label: t('publicDashboard.marketData.allTime.transfers'),
                    value: allTime ? intFmt.format(allTime.transfers) : '—'
                  },
                  {
                    label: t('publicDashboard.marketData.allTime.volume'),
                    value: allTime ? intFmt.format(allTime.volume) : '—'
                  },
                  {
                    label: t('publicDashboard.marketData.allTime.minPrice'),
                    value:
                      allTime?.minPrice != null
                        ? price2Fmt.format(allTime.minPrice)
                        : '—'
                  },
                  {
                    label: t('publicDashboard.marketData.allTime.maxPrice'),
                    value:
                      allTime?.maxPrice != null
                        ? price2Fmt.format(allTime.maxPrice)
                        : '—'
                  },
                  {
                    label: t('publicDashboard.marketData.allTime.avgPrice'),
                    value:
                      allTime?.weightedAvgPrice != null
                        ? price2Fmt.format(allTime.weightedAvgPrice)
                        : '—'
                  },
                  {
                    label: t(
                      'publicDashboard.marketData.allTime.transferValue'
                    ),
                    value: allTime
                      ? money0Fmt.format(allTime.transferValue)
                      : '—'
                  }
                ]}
              />
            </BCBox>
          </BCBox>
        </ReportSection>

        <ReportSection
          className="pdf-market-trends-section"
          title={t(
            'publicDashboard.marketData.sections.marketTrendsHistoricalPerformance'
          )}
        >
          <BCBox>
            <BCBox className="pdf-avoid-break">
              <BCBox
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 2,
                  flexWrap: 'wrap',
                  mb: 2
                }}
              >
                <BCBox>
                  <BCTypography
                    variant="h3"
                    sx={{ fontSize: 20, fontWeight: 700, color: DARK }}
                  >
                    {t('publicDashboard.marketData.chartTitle')}
                  </BCTypography>
                  <BCTypography sx={{ fontSize: 13.5, color: MUTED }}>
                    {t('publicDashboard.marketData.chartSubtitle')}
                  </BCTypography>
                </BCBox>
                <ToggleButtonGroup
                  className="no-print"
                  size="small"
                  exclusive
                  value={gran}
                  onChange={(_, v) => v && setGran(v)}
                  data-test="granularity-toggle"
                >
                  <ToggleButton value="month">
                    {t('publicDashboard.marketData.granularity.month')}
                  </ToggleButton>
                  <ToggleButton value="quarter">
                    {t('publicDashboard.marketData.granularity.quarter')}
                  </ToggleButton>
                  <ToggleButton value="year">
                    {t('publicDashboard.marketData.granularity.year')}
                  </ToggleButton>
                </ToggleButtonGroup>
              </BCBox>
              {series.length > 0 ? (
                <BCBox
                  tabIndex={0}
                  role="group"
                  aria-label={t('publicDashboard.marketData.chartTitle')}
                  aria-describedby="price-volume-chart-keyboard-help"
                  aria-keyshortcuts="ArrowLeft ArrowRight Escape"
                  data-test="price-volume-chart-keyboard"
                  onKeyDown={(event) =>
                    handleChartKeyboardNavigation(
                      event,
                      mainChartRef,
                      activeMainChartIndex,
                      setActiveMainChartIndex,
                      series.length
                    )
                  }
                >
                  <ReactECharts
                    ref={mainChartRef}
                    option={chartOption}
                    style={{ height: 380 }}
                  />
                  <BCBox
                    component="ul"
                    data-test="price-volume-chart-legend"
                    sx={{
                      display: 'flex',
                      flexWrap: 'wrap',
                      justifyContent: 'center',
                      gap: 2,
                      listStyle: 'none',
                      m: 0,
                      p: 0,
                      fontSize: 12,
                      color: DARK
                    }}
                  >
                    {chartOption.series.map((entry) => (
                      <li key={entry.name}>
                        <Box
                          component="span"
                          aria-hidden="true"
                          sx={{
                            display: 'inline-block',
                            width: 20,
                            mr: 1,
                            verticalAlign: 'middle',
                            borderTop: `3px ${
                              entry.lineStyle?.type === 'dashed'
                                ? 'dashed'
                                : entry.lineStyle?.type === 'dotted'
                                  ? 'dotted'
                                  : 'solid'
                            } ${entry.lineStyle?.color ?? entry.itemStyle.color}`
                          }}
                        />
                        {entry.name}
                      </li>
                    ))}
                  </BCBox>
                  <span
                    id="price-volume-chart-keyboard-help"
                    className="visually-hidden"
                  >
                    {keyboardHelp}
                  </span>
                  <span
                    aria-live="polite"
                    aria-atomic="true"
                    className="visually-hidden"
                  >
                    {mainChartAnnouncement}
                  </span>
                </BCBox>
              ) : (
                <BCTypography sx={{ fontSize: 14, color: MUTED, py: 4 }}>
                  {t('publicDashboard.marketData.tables.noData')}
                </BCTypography>
              )}
            </BCBox>
          </BCBox>
        </ReportSection>
        <BCBox
          className="pdf-classifications-section"
          data-test="transfer-classifications"
        >
          <BCTypography sx={{ fontSize: 14, color: DARK, mb: 2 }}>
            {t('publicDashboard.marketData.classifications.historicalNote')}
          </BCTypography>
          <ReportSection
            title={t(
              'publicDashboard.marketData.sections.transferClassifications'
            )}
          >
            <BCBox
              sx={{
                display: 'grid',
                gridTemplateColumns: {
                  xs: '1fr',
                  md: 'repeat(3, minmax(0, 1fr))'
                },
                gap: 1.5
              }}
            >
              {classificationItems.map((item) => (
                <DefinitionCard
                  key={item.key}
                  title={item.title}
                  body={item.body}
                />
              ))}
            </BCBox>
          </ReportSection>
        </BCBox>

        <ReportSection
          title={t('publicDashboard.marketData.sections.detailedReports')}
          className="pdf-page-break-before pdf-detailed-reports-section"
        >
          {reportTables.map((tbl) => {
            const rows = data?.[tbl.key] ?? []
            return (
              <BCBox
                key={tbl.key}
                className={
                  tbl.key === 'monthly'
                    ? 'pdf-fit-page pdf-landscape'
                    : 'pdf-fit-page'
                }
                data-pdf-table={tbl.key}
                sx={{ mb: 4 }}
              >
                <BCBox
                  sx={{
                    display: 'flex',
                    gap: 2,
                    flexDirection: 'column',
                    mb: 1.5
                  }}
                >
                  <BCTypography
                    variant="h3"
                    sx={{ fontSize: 20, fontWeight: 700, color: DARK }}
                  >
                    {tbl.title}
                  </BCTypography>
                  {tbl.key !== 'monthly' && (
                    <BCTypography variant="subtitle2">
                      {t('publicDashboard.marketData.tables.allTransfersNote')}
                    </BCTypography>
                  )}
                </BCBox>
                <MarketReportTable
                  reportKey={tbl.key}
                  rows={rows}
                  periodHeader={periodHeaderFor(tbl.key)}
                  columns={columnsForReport(tbl.key)}
                  noDataLabel={t('publicDashboard.marketData.tables.noData')}
                />
                <DownloadControls
                  reportKey={tbl.key}
                  title={tbl.title}
                  csvLabel={t('publicDashboard.marketData.downloadCsv')}
                  onCsv={() => downloadCsv(tbl.key, rows)}
                />
              </BCBox>
            )
          })}
        </ReportSection>
      </BCBox>
    </>
  )
}

export default PublicMarketData
