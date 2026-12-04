import React, { useState, useRef, useMemo, useCallback, useEffect } from 'react'
import Box from '@mui/material/Box'
import Grid from '@mui/material/Grid'
import FormControl from '@mui/material/FormControl'
import Select from '@mui/material/Select'
import MenuItem from '@mui/material/MenuItem'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Stack from '@mui/material/Stack'
import Accordion from '@mui/material/Accordion'
import AccordionSummary from '@mui/material/AccordionSummary'
import AccordionDetails from '@mui/material/AccordionDetails'
import ExpandMore from '@mui/icons-material/ExpandMore'

import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import { BCResponsiveEChart } from '@/components/charts/BCResponsiveEchart'
import {
  BC_CHART_AXIS_LABEL,
  BC_CHART_CATEGORY_AXIS_LABEL,
  BC_CHART_COLORS,
  BC_CHART_GRID,
  BC_CHART_PALETTE
} from '@/components/charts/chartStyles'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { ClearFiltersButton } from '@/components/ClearFiltersButton'
import { useOrganizationFuelSupply } from '@/hooks/useFuelSupply'
import type { OrganizationFuelSupplyData } from '@/hooks/useFuelSupply'
import type {
  EChartsOption,
  TooltipComponentFormatterCallbackParams
} from 'echarts'
import type {
  BCPaginationOptions,
  BCGridRef
} from '@/components/BCDataGrid/types'
import type { SelectChangeEvent } from '@mui/material/Select'
import { useTranslation } from 'react-i18next'
import { defaultInitialPagination } from '@/constants/schedules'

import {
  supplyHistoryColDefs,
  defaultColDef,
  gridOptions
} from './_supplyHistorySchema'
import { normalizeFuelTypeVolumeTrendRows } from './supplyHistoryHelpers'
import {
  abbreviateNumber,
  formatCompactAxisNumber,
  formatPlainNumber
} from './_supplyHistoryFormatters'
import { FuelCategoryBreakdown } from './FuelCategoryBreakdown'

const GRID_KEY = 'organization-supply-history'
const YEAR_FILTER_STORAGE_KEY = `${GRID_KEY}-year-filter`
const CHART_COLORS = {
  green: BC_CHART_COLORS.green,
  orange: BC_CHART_COLORS.orange,
  blue: BC_CHART_COLORS.blue,
  sky: BC_CHART_COLORS.teal,
  yellow: BC_CHART_COLORS.orange,
  purple: BC_CHART_COLORS.purple,
  vermillion: BC_CHART_COLORS.magenta,
  neutralText: BC_CHART_COLORS.text
}
const CHART_PALETTE = BC_CHART_PALETTE
const CHART_GRID = BC_CHART_GRID
const CHART_AXIS_LABEL = BC_CHART_AXIS_LABEL
const CHART_CATEGORY_AXIS_LABEL = BC_CHART_CATEGORY_AXIS_LABEL
type YearRange = { from: string; to: string }
type ChartSummaryRow = {
  label: string
  values: { key: string; value: string }[]
}
type ChartSeries = { name: string; data: Array<number | null> }
type NumericValue = number | string | null | undefined
type YearComparison = { pct?: number; previousVolume?: number }
type ChartSummaryOptions = {
  rowType?: string
  maxRows?: number
  maxValuesPerRow?: number
  preferLatestRows?: boolean
}
const toNumericValue = (value: unknown): NumericValue =>
  typeof value === 'number' || typeof value === 'string' ? value : null

const getStoredYearRange = (): YearRange => {
  if (typeof window === 'undefined') {
    return { from: '', to: '' }
  }
  const storedValue = sessionStorage.getItem(YEAR_FILTER_STORAGE_KEY)
  if (!storedValue || storedValue === 'all') {
    return { from: '', to: '' }
  }
  try {
    const parsedValue = JSON.parse(storedValue)
    if (parsedValue?.from || parsedValue?.to) {
      return {
        from: parsedValue.from ? String(parsedValue.from) : '',
        to: parsedValue.to ? String(parsedValue.to) : ''
      }
    }
    if (Array.isArray(parsedValue)) {
      const sortedYears = parsedValue.map(String).sort()
      return {
        from: sortedYears[0] || '',
        to: sortedYears[sortedYears.length - 1] || ''
      }
    }
  } catch {
    // Legacy stored values were plain strings.
  }
  return { from: storedValue, to: '' }
}

const getYearsInRange = ({ from, to }: YearRange) => {
  if (!from && !to) {
    return []
  }
  if (!from) {
    return [String(to)]
  }
  if (!to) {
    return [String(from)]
  }

  const start = Number(from)
  const end = Number(to)
  if (Number.isNaN(start) || Number.isNaN(end)) {
    return [String(from), String(to)]
  }

  return Array.from({ length: end - start + 1 }, (_, index) =>
    String(start + index)
  )
}

const formatSignedPercent = (value: NumericValue) => {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—'
  }
  const numericValue = Number(value)
  const sign = numericValue > 0 ? '+' : ''
  return `${sign}${numericValue.toFixed(2)}%`
}

const formatDisplayDate = (value: string | null | undefined) => {
  if (!value) {
    return '—'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  return new Intl.DateTimeFormat('en-CA', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    timeZone: 'America/Vancouver'
  }).format(date)
}

const formatAccessibleChartValue = (value: NumericValue) => {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return 'No value'
  }
  return formatPlainNumber(value, 2)
}

const formatSignedAccessibleChartValue = (value: NumericValue) => {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return 'No value'
  }
  const number = Number(value)
  return `${number > 0 ? '+' : ''}${formatAccessibleChartValue(number)}`
}

const getSeriesChartSummaryRows = (
  chartData: { labels: Array<string | number>; series: ChartSeries[] },
  formatValue: (series: ChartSeries, index: number) => string = (
    series,
    index
  ) => String(formatAccessibleChartValue(series.data[index]))
): ChartSummaryRow[] =>
  chartData.labels.map((label, index) => ({
    label: String(label),
    values: chartData.series.map((series) => ({
      key: series.name,
      value: formatValue(series, index)
    }))
  }))

const getSingleSeriesChartSummaryRows = (
  labels: string[],
  values: Array<number | null>,
  valueLabel: string
): ChartSummaryRow[] =>
  labels.map((label, index) => ({
    label,
    values: [
      {
        key: valueLabel,
        value: String(formatAccessibleChartValue(values[index]))
      }
    ]
  }))

const getChartAriaLabel = (
  title: string,
  chartType: string,
  rows: ChartSummaryRow[],
  {
    rowType = 'rows',
    maxRows = 4,
    maxValuesPerRow = 5,
    preferLatestRows = false
  }: ChartSummaryOptions = {}
) => {
  if (!rows.length) {
    return `${title}. ${chartType}. No values are available. Open the data table for all values.`
  }

  const sampleRows = preferLatestRows
    ? rows.slice(-maxRows)
    : rows.slice(0, maxRows)
  const rowDescriptions = sampleRows.map((row) => {
    const sampleValues = row.values.slice(0, maxValuesPerRow)
    const values = sampleValues
      .map((item) => `${item.key}: ${item.value}`)
      .join('; ')
    const remainingValueCount = row.values.length - sampleValues.length
    const omittedValues = remainingValueCount
      ? `; ${remainingValueCount} more series are in the data table`
      : ''
    return `${row.label}: ${values}${omittedValues}.`
  })
  const remainingRowCount = rows.length - sampleRows.length
  const omittedRows = remainingRowCount
    ? preferLatestRows
      ? ` ${remainingRowCount} earlier ${rowType} are in the data table.`
      : ` ${remainingRowCount} more ${rowType} are in the data table.`
    : ''

  return `${title}. ${chartType}. ${rowDescriptions.join(' ')}${omittedRows} Open the data table for all values.`
}

const getComparisonColor = (value: unknown): 'text' | 'success' | 'error' => {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return 'text'
  }
  if (Number(value) > 0) return 'success'
  if (Number(value) < 0) return 'error'
  return 'text'
}

const hasNumericValue = (value: unknown) =>
  value !== null && value !== undefined && !Number.isNaN(Number(value))

const hasNonZeroValue = (value: unknown) =>
  hasNumericValue(value) && Number(value) !== 0

const chartSeriesHasData = (series: Array<{ data?: unknown[] }> = []) =>
  series.some((item) => (item.data || []).some(hasNonZeroValue))

const chartValuesHaveData = (values: unknown[] = []) =>
  values.some(hasNonZeroValue)

const chartValueLabel = (overrides: Record<string, unknown> = {}) => ({
  show: true,
  formatter: ({ value }: { value?: unknown }) =>
    formatCompactAxisNumber(toNumericValue(value)),
  color: CHART_COLORS.neutralText,
  overflow: 'truncate' as const,
  width: 64,
  ...overrides
})

const getTopFuelTypesByVolume = (
  rows: Array<{ fuelType: string; totalVolume: number }>,
  limit = 8
) =>
  Array.from(
    rows
      .reduce((acc, row) => {
        acc.set(row.fuelType, (acc.get(row.fuelType) || 0) + row.totalVolume)
        return acc
      }, new Map())
      .entries()
  )
    .sort((a, b) => b[1] - a[1])
    .slice(0, limit)
    .map(([fuelType]) => fuelType)

type SupplyMetricCardProps = {
  title: string
  value: React.ReactNode
  period?: string
  hasData?: boolean
  comparisons?: Array<{ label: string; color: 'text' | 'success' | 'error' }>
}
type SupplyMetricCardData = SupplyMetricCardProps & {
  key: string
  hasData: boolean
}
const SupplyMetricCard = ({
  title,
  value,
  period,
  comparisons = []
}: SupplyMetricCardProps) => (
  <Card
    elevation={1}
    sx={{
      height: '100%',
      border: '1px solid',
      borderColor: 'divider',
      borderRadius: 2
    }}
  >
    <CardContent sx={{ p: 2.5, '&:last-child': { pb: 2.5 } }}>
      <BCTypography variant="subtitle2" color="text.secondary" sx={{ mb: 1 }}>
        {title}
      </BCTypography>
      <BCTypography
        variant="h4"
        component="div"
        fontWeight="bold"
        color="primary"
        sx={{ lineHeight: 1.1 }}
      >
        {value}
      </BCTypography>
      {period && (
        <BCTypography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
          {period}
        </BCTypography>
      )}
      <Stack spacing={0.25} sx={{ mt: 1 }}>
        {comparisons.map((comparison) => (
          <BCTypography
            key={comparison.label}
            variant="caption"
            color={comparison.color}
            fontWeight={comparison.color === 'text' ? 'regular' : 'bold'}
          >
            {comparison.label}
          </BCTypography>
        ))}
      </Stack>
    </CardContent>
  </Card>
)

type ChartPanelProps = {
  title: string
  subtitle?: string
  description?: string
  option: EChartsOption
  height?: number
  summaryRows?: ChartSummaryRow[]
  chartType: string
  summaryOptions?: ChartSummaryOptions
}

const ChartPanel = ({
  title,
  subtitle,
  description,
  option,
  height = 340,
  summaryRows = [],
  chartType,
  summaryOptions = {}
}: ChartPanelProps) => {
  const generatedId = React.useId().replace(/[^a-zA-Z0-9_-]/g, '')
  const id = `supply-history-${generatedId}`
  const titleId = `${id}-title`
  const tableId = `${id}-data-table`
  const tableCaptionId = `${tableId}-caption`
  const disclosureSummaryId = `${id}-data-disclosure-summary`
  const columns = Array.from(
    new Set(summaryRows.flatMap((row) => row.values.map((item) => item.key)))
  )
  const ariaLabel = getChartAriaLabel(
    title,
    chartType,
    summaryRows,
    summaryOptions
  )

  return (
    <Card
      component="section"
      aria-labelledby={titleId}
      elevation={2}
      sx={{
        height: '100%',
        overflow: 'hidden',
        minWidth: 0
      }}
    >
      <CardContent sx={{ minWidth: 0, overflow: 'hidden' }}>
        <BCTypography
          id={titleId}
          component="h3"
          variant="subtitle1"
          sx={{ mb: subtitle ? 0.5 : 2 }}
        >
          {title}
        </BCTypography>
        {subtitle && (
          <BCTypography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            {subtitle}
          </BCTypography>
        )}
        {description && (
          <BCTypography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            {description}
          </BCTypography>
        )}
        <BCResponsiveEChart
          option={option}
          height={height}
          ariaLabel={ariaLabel}
          ariaDescription={ariaLabel}
          ariaDescribedBy={disclosureSummaryId}
          sx={{
            '&:focus-visible': {
              outline: '2px solid',
              outlineColor: 'primary.main',
              outlineOffset: 2
            }
          }}
        />
        <details id={`${id}-data-disclosure`} style={{ marginTop: 8 }}>
          <summary
            id={disclosureSummaryId}
            aria-controls={tableId}
            style={{ cursor: 'pointer' }}
          >
            View data table for {title}
          </summary>
          <Box
            role="region"
            aria-labelledby={tableCaptionId}
            tabIndex={0}
            sx={{
              maxWidth: '100%',
              overflowX: 'auto',
              mt: 1,
              '&:focus-visible': {
                outline: '2px solid',
                outlineColor: 'primary.main',
                outlineOffset: 2
              }
            }}
          >
            <table
              id={tableId}
              style={{
                borderCollapse: 'collapse',
                minWidth: 480,
                width: '100%'
              }}
            >
              <caption id={tableCaptionId} style={{ textAlign: 'left' }}>
                {title} data values
              </caption>
              <thead>
                <tr>
                  <th scope="col" style={{ textAlign: 'left' }}>
                    Label
                  </th>
                  {columns.map((key) => (
                    <th key={key} scope="col" style={{ textAlign: 'left' }}>
                      {key}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {summaryRows.map((row, rowIndex) => {
                  const valueByKey = new Map(
                    row.values.map((item) => [item.key, item.value])
                  )
                  return (
                    <tr key={`${row.label}-${rowIndex}`}>
                      <th scope="row" style={{ textAlign: 'left' }}>
                        {row.label}
                      </th>
                      {columns.map((key) => (
                        <td key={`${rowIndex}-${key}`}>
                          {valueByKey.get(key) ?? '—'}
                        </td>
                      ))}
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </Box>
        </details>
      </CardContent>
    </Card>
  )
}

export const SupplyHistory = ({
  organizationId: propOrganizationId
}: {
  organizationId?: number | string | null
}) => {
  const { t } = useTranslation(['org'])
  // BCGridBase exposes clearFilters on the ref alongside the AG Grid instance.
  const gridRef = useRef<
    (NonNullable<BCGridRef['current']> & { clearFilters?: () => void }) | null
  >(null)

  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(() => ({
      ...defaultInitialPagination
    }))
  const [selectedYearRange, setSelectedYearRange] = useState(getStoredYearRange)
  const [availableYears, setAvailableYears] = useState<string[]>([])
  const selectedYears = useMemo(
    () => getYearsInRange(selectedYearRange),
    [selectedYearRange]
  )

  useEffect(() => {
    setAvailableYears([])
    setPaginationOptions((prev) => ({
      ...prev,
      page: 1
    }))
  }, [propOrganizationId])

  // Build filters based on selected years
  const yearFilter = useMemo(() => {
    if (!selectedYears.length) {
      return null
    }
    return {
      field: 'compliancePeriod',
      values: selectedYears,
      type: 'set',
      filterType: 'set'
    }
  }, [selectedYears])

  const combinedFilters = useMemo(() => {
    if (!yearFilter) {
      return paginationOptions.filters || []
    }

    const otherFilters = (paginationOptions.filters || []).filter(
      (filter) => filter.field !== 'compliancePeriod'
    )

    return [...otherFilters, yearFilter]
  }, [paginationOptions.filters, yearFilter])

  const paginationPayload = useMemo(
    () => ({
      ...paginationOptions,
      filters: combinedFilters
    }),
    [paginationOptions, combinedFilters]
  )

  const persistYearFilter = useCallback((value: YearRange) => {
    if (typeof window === 'undefined') {
      return
    }
    if (!value?.from && !value?.to) {
      sessionStorage.removeItem(YEAR_FILTER_STORAGE_KEY)
    } else {
      sessionStorage.setItem(YEAR_FILTER_STORAGE_KEY, JSON.stringify(value))
    }
  }, [])

  // Fetch fuel supply data
  const queryData = useOrganizationFuelSupply(
    propOrganizationId,
    paginationPayload,
    {
      enabled: !!propOrganizationId
    }
  )

  const analytics: OrganizationFuelSupplyData['analytics'] | undefined =
    queryData.data?.analytics
  const fuelCategoryTrend = analytics?.fuelCategoryTrend || []

  // Maintain a stable list of available years even after filtering
  useEffect(() => {
    if (!analytics?.totalByYear) return
    const nextYears = Object.keys(analytics?.totalByYear)
    if (nextYears.length === 0) return

    setAvailableYears((prev) => {
      const merged = Array.from(new Set([...prev, ...nextYears]))
      return merged.sort((a, b) => Number(b) - Number(a))
    })
  }, [analytics?.totalByYear])

  const updateYearRange = useCallback(
    (nextRange: YearRange) => {
      setSelectedYearRange(nextRange)
      persistYearFilter(nextRange)
      setPaginationOptions((prev) => ({
        ...prev,
        page: 1
      }))
    },
    [persistYearFilter]
  )

  const handleFromYearChange = useCallback(
    (event: SelectChangeEvent<string>) => {
      const from = event.target.value
      const to =
        selectedYearRange.to && Number(selectedYearRange.to) <= Number(from)
          ? ''
          : selectedYearRange.to
      updateYearRange({ from, to })
    },
    [selectedYearRange.to, updateYearRange]
  )

  const handleToYearChange = useCallback(
    (event: SelectChangeEvent<string>) => {
      const to = event.target.value
      const from =
        selectedYearRange.from && Number(selectedYearRange.from) >= Number(to)
          ? ''
          : selectedYearRange.from
      updateYearRange({ from, to })
    },
    [selectedYearRange.from, updateYearRange]
  )

  const handleGridPaginationChange = useCallback(
    (newPagination: BCPaginationOptions) => {
      setPaginationOptions((prev) => ({
        ...prev,
        ...newPagination
      }))
    },
    []
  )

  const handleClearFilters = useCallback(() => {
    gridRef.current?.clearFilters?.()
    const emptyRange = { from: '', to: '' }
    setSelectedYearRange(emptyRange)
    persistYearFilter(emptyRange)
    setPaginationOptions({ ...defaultInitialPagination })
  }, [persistYearFilter])

  const hasGridFilters = (paginationOptions.filters || []).length > 0
  const hasActiveFilters = hasGridFilters || selectedYears.length > 0
  const yearOptionsAscending = useMemo(
    () => [...availableYears].sort((a, b) => Number(a) - Number(b)),
    [availableYears]
  )
  const fromYearOptions = useMemo(
    () =>
      selectedYearRange.to
        ? yearOptionsAscending.filter(
            (year) => Number(year) < Number(selectedYearRange.to)
          )
        : yearOptionsAscending,
    [selectedYearRange.to, yearOptionsAscending]
  )
  const toYearOptions = useMemo(
    () =>
      selectedYearRange.from
        ? yearOptionsAscending.filter(
            (year) => Number(year) > Number(selectedYearRange.from)
          )
        : yearOptionsAscending,
    [selectedYearRange.from, yearOptionsAscending]
  )

  const dashboardMetricCards = useMemo<SupplyMetricCardData[]>(() => {
    const selectedYearSummary = analytics?.selectedYearSummary
    const year = selectedYearSummary?.reportingYear || '—'
    const priorYear = selectedYearSummary?.priorYear
    const previousVolume = selectedYearSummary?.priorYearVolume
    const previousComplianceUnits =
      selectedYearSummary?.priorYearComplianceUnits

    return [
      {
        key: 'volume-yoy',
        hasData: hasNumericValue(selectedYearSummary?.totalVolume),
        title: t('org:supplyHistory.analytics.fuelVolumeSupplyTrend'),
        value: abbreviateNumber(selectedYearSummary?.totalVolume || 0, {
          unitLabel: 'L'
        }),
        period: year,
        comparisons: [
          {
            label: `${formatSignedPercent(
              selectedYearSummary?.volumePctChangeYoy
            )} ${t('org:supplyHistory.analytics.vsPreviousYear')}`,
            color: getComparisonColor(selectedYearSummary?.volumePctChangeYoy)
          },
          {
            label: `${t('org:supplyHistory.analytics.previousYear')}: ${
              priorYear || t('org:supplyHistory.analytics.noData')
            } • ${abbreviateNumber(previousVolume, { unitLabel: 'L' })}`,
            color: 'text' as const
          }
        ]
      },
      {
        key: 'net-compliance-units',
        hasData: hasNumericValue(selectedYearSummary?.totalComplianceUnits),
        title: t('org:supplyHistory.analytics.netComplianceUnitVolume'),
        value: formatPlainNumber(selectedYearSummary?.totalComplianceUnits, 2),
        period: year,
        comparisons: [
          {
            label: `${formatSignedPercent(
              selectedYearSummary?.complianceUnitsPctChangeYoy
            )} ${t('org:supplyHistory.analytics.vsPreviousYear')}`,
            color: getComparisonColor(
              selectedYearSummary?.complianceUnitsPctChangeYoy
            )
          },
          {
            label: `${t('org:supplyHistory.analytics.previousYear')}: ${
              priorYear || t('org:supplyHistory.analytics.noData')
            } • ${formatPlainNumber(previousComplianceUnits, 2)}`,
            color: 'text' as const
          }
        ]
      },
      {
        key: 'renewable-volume',
        hasData: hasNumericValue(selectedYearSummary?.totalRenewableVolume),
        title: t('org:supplyHistory.analytics.totalRenewableLiquidVolume'),
        value: abbreviateNumber(selectedYearSummary?.totalRenewableVolume, {
          unitLabel: 'L'
        }),
        period: year,
        comparisons: [
          {
            label: `${formatSignedPercent(
              selectedYearSummary?.renewableVolumePctChangeYoy
            )} ${t('org:supplyHistory.analytics.vsPreviousYear')}`,
            color: getComparisonColor(
              selectedYearSummary?.renewableVolumePctChangeYoy
            )
          },
          {
            label: `${t('org:supplyHistory.analytics.previousYear')}: ${
              priorYear || t('org:supplyHistory.analytics.noData')
            } • ${abbreviateNumber(
              selectedYearSummary?.priorYearRenewableVolume,
              { unitLabel: 'L' }
            )}`,
            color: 'text' as const
          }
        ]
      },
      {
        key: 'submission-activity',
        hasData: Number(analytics?.totalReports || 0) > 0,
        title: t('org:supplyHistory.analytics.totalReports'),
        value: formatPlainNumber(analytics?.totalReports),
        period:
          selectedYears.length === 0
            ? t('org:supplyHistory.allYears')
            : selectedYears.join(', '),
        comparisons: analytics?.mostRecentSubmission
          ? [
              {
                label: `${t(
                  'org:supplyHistory.analytics.mostRecentSubmission'
                )}: ${formatDisplayDate(analytics?.mostRecentSubmission)}`,
                color: 'text' as const
              }
            ]
          : []
      }
    ].filter((card) => card.hasData)
  }, [
    analytics?.mostRecentSubmission,
    analytics?.selectedYearSummary,
    analytics?.totalReports,
    selectedYears,
    t
  ])

  const complianceUnitCreditDebitTrendData = useMemo(() => {
    const rows = analytics?.complianceUnitCreditDebitTrend || []
    const years = Array.from(
      new Set(rows.map((row) => row.reportingYear))
    ).sort()
    const groups = [
      'Positive compliance units',
      'Zero or negative compliance units'
    ]

    return {
      labels: years,
      series: groups.map((group) => ({
        name: group,
        type: 'line' as const,
        smooth: true,
        symbol: 'circle',
        symbolSize: 7,
        data: years.map((year) => {
          const match = rows.find(
            (row) =>
              row.reportingYear === year && row.complianceUnitGroup === group
          )
          return match?.complianceUnits ?? 0
        })
      }))
    }
  }, [analytics?.complianceUnitCreditDebitTrend])

  const fuelTypeVolumeTrendData = useMemo(() => {
    const rows = normalizeFuelTypeVolumeTrendRows(
      analytics?.fuelTypeVolumeTrend || []
    )
    const years = Array.from(
      new Set(rows.map((row) => row.reportingYear))
    ).sort()
    const topFuelTypes = getTopFuelTypesByVolume(rows)
    const fuelTypeColors: Record<string, string> = Object.fromEntries(
      topFuelTypes.map((fuelType, index) => [
        fuelType,
        CHART_PALETTE[index % CHART_PALETTE.length]
      ])
    )

    return {
      labels: years,
      fuelTypeColors,
      series: topFuelTypes.map((fuelType) => ({
        name: fuelType,
        type: 'line' as const,
        smooth: true,
        itemStyle: { color: fuelTypeColors[fuelType] },
        lineStyle: { color: fuelTypeColors[fuelType] },
        data: years.map((year) => {
          const match = rows.find(
            (row) => row.reportingYear === year && row.fuelType === fuelType
          )
          return match?.totalVolume ?? 0
        })
      }))
    }
  }, [analytics?.fuelTypeVolumeTrend])

  // YoY % change per fuel type/year, used to annotate the volume trend tooltip.
  const fuelTypeYoyChangeData = useMemo(() => {
    const rows = normalizeFuelTypeVolumeTrendRows(
      analytics?.fuelTypeVolumeTrend || []
    )
    const years = Array.from(
      new Set(rows.map((row) => row.reportingYear))
    ).sort()
    const topFuelTypes = getTopFuelTypesByVolume(rows)

    // Skip the first year in the range since there is no prior year to compare against.
    const yoyYears = years.slice(1)

    const lookup: Record<string, Record<string, YearComparison>> = {}
    topFuelTypes.forEach((fuelType) => {
      yoyYears.forEach((year) => {
        const previousYear = years[years.indexOf(year) - 1]
        // Use 0 when a fuel type has no row for a year, matching the volume chart's fallback.
        const currentVolume =
          rows.find(
            (row) => row.reportingYear === year && row.fuelType === fuelType
          )?.totalVolume ?? 0
        const previousVolume =
          rows.find(
            (row) =>
              row.reportingYear === previousYear && row.fuelType === fuelType
          )?.totalVolume ?? 0

        if (!previousVolume) {
          // Can't express a % change from a zero baseline, but a 0 -> nonzero jump is
          // still real and worth surfacing, so show the prior-year volume instead.
          if (currentVolume > 0) {
            lookup[fuelType] ||= {}
            lookup[fuelType][year] = { previousVolume: 0 }
          }
          return
        }

        lookup[fuelType] ||= {}
        lookup[fuelType][year] = {
          pct: Number(
            (((currentVolume - previousVolume) / previousVolume) * 100).toFixed(
              2
            )
          )
        }
      })
    })

    return { lookup }
  }, [analytics?.fuelTypeVolumeTrend])

  const renewableSupplyVolumeChangeData = useMemo(() => {
    const rows = analytics?.renewableLiquidFuelVolumeTrend || []
    const years = Array.from(
      new Set(rows.map((row) => row.reportingYear))
    ).sort()
    const groups = [
      t('org:supplyHistory.analytics.renewable'),
      t('org:supplyHistory.analytics.nonRenewable')
    ]
    const totalsByYearAndGroup = rows.reduce<
      Record<string, Record<string, number>>
    >((acc, row) => {
      const year = row.reportingYear
      const group =
        row.renewableCategory === 'Renewable'
          ? t('org:supplyHistory.analytics.renewable')
          : t('org:supplyHistory.analytics.nonRenewable')
      acc[year] ||= {}
      acc[year][group] = (acc[year][group] || 0) + (row.totalVolume || 0)
      return acc
    }, {})

    return {
      labels: years,
      series: groups.map((group) => ({
        name: group,
        type: 'bar' as const,
        data: years.map((year, index) => {
          const current = totalsByYearAndGroup[year]?.[group] || 0
          if (index === 0) return null
          const previousYear = years[index - 1]
          const previous = totalsByYearAndGroup[previousYear]?.[group] || 0
          return current - previous
        })
      }))
    }
  }, [analytics?.renewableLiquidFuelVolumeTrend, t])

  const topFuelCodesChartData = useMemo(() => {
    const rows = analytics?.topFuelCodes || []
    return {
      labels: rows.map((row) => row.fuelCode),
      values: rows.map((row) => row.totalVolume)
    }
  }, [analytics?.topFuelCodes])

  const complianceUnitCreditDebitSummaryRows = useMemo(
    () =>
      getSeriesChartSummaryRows(
        complianceUnitCreditDebitTrendData,
        (series, index) =>
          `${formatSignedAccessibleChartValue(series.data[index])} compliance units`
      ),
    [complianceUnitCreditDebitTrendData]
  )
  const fuelTypeVolumeTrendSummaryRows = useMemo(
    () =>
      getSeriesChartSummaryRows(fuelTypeVolumeTrendData, (series, index) => {
        const year = fuelTypeVolumeTrendData.labels[index]
        const comparison = fuelTypeYoyChangeData.lookup[series.name]?.[year]
        let comparisonText = ''
        if (comparison?.pct !== undefined) {
          comparisonText = ` (${formatSignedPercent(comparison.pct)} ${t(
            'org:supplyHistory.analytics.vsPreviousYear'
          )})`
        } else if (comparison?.previousVolume !== undefined) {
          comparisonText = ` (${t(
            'org:supplyHistory.analytics.previousYear'
          )}: ${formatAccessibleChartValue(comparison.previousVolume)} L; percentage change unavailable from zero)`
        }
        return `${formatAccessibleChartValue(series.data[index])} L${comparisonText}`
      }),
    [fuelTypeVolumeTrendData, fuelTypeYoyChangeData, t]
  )
  const renewableSupplyVolumeChangeSummaryRows = useMemo(
    () =>
      getSeriesChartSummaryRows(
        renewableSupplyVolumeChangeData,
        (series, index) => {
          const value = series.data[index]
          return value == null
            ? 'No previous year in range'
            : `${formatSignedAccessibleChartValue(value)} L`
        }
      ),
    [renewableSupplyVolumeChangeData]
  )
  const topFuelCodesSummaryRows = useMemo(
    () =>
      getSingleSeriesChartSummaryRows(
        topFuelCodesChartData.labels,
        topFuelCodesChartData.values,
        `${t('org:supplyHistory.analytics.quantity')} (L)`
      ),
    [topFuelCodesChartData, t]
  )

  const showComplianceUnitCreditDebitChart =
    complianceUnitCreditDebitTrendData.labels.length > 1 &&
    chartSeriesHasData(complianceUnitCreditDebitTrendData.series)
  const showFuelTypeVolumeTrendChart =
    fuelTypeVolumeTrendData.labels.length > 1 &&
    chartSeriesHasData(fuelTypeVolumeTrendData.series)
  const showRenewableSupplyVolumeChangeChart =
    renewableSupplyVolumeChangeData.labels.length > 1 &&
    chartSeriesHasData(renewableSupplyVolumeChangeData.series)
  const showTopFuelCodesChart =
    topFuelCodesChartData.labels.length > 1 &&
    chartValuesHaveData(topFuelCodesChartData.values)
  const showFuelCategoryBreakdown = fuelCategoryTrend.some((row) =>
    [row.totalEnergy, row.totalLitres, row.totalComplianceUnits].some(
      hasNonZeroValue
    )
  )

  const hasDashboardContent =
    dashboardMetricCards.length > 0 ||
    showComplianceUnitCreditDebitChart ||
    showFuelTypeVolumeTrendChart ||
    showRenewableSupplyVolumeChangeChart ||
    showTopFuelCodesChart ||
    showFuelCategoryBreakdown

  const complianceUnitCreditDebitTrendOption = useMemo<EChartsOption>(
    () => ({
      tooltip: {
        trigger: 'axis',
        appendToBody: true,
        valueFormatter: (value) =>
          formatCompactAxisNumber(toNumericValue(value))
      },
      legend: {
        top: 0,
        left: 0,
        right: 0,
        icon: 'circle',
        type: 'scroll'
      },
      grid: {
        ...CHART_GRID,
        top: 66
      },
      xAxis: {
        type: 'category',
        name: t('org:supplyHistory.analytics.complianceYear'),
        nameGap: 28,
        data: complianceUnitCreditDebitTrendData.labels,
        axisLabel: CHART_CATEGORY_AXIS_LABEL
      },
      yAxis: {
        type: 'value',
        name: t('org:supplyHistory.analytics.complianceUnits'),
        nameLocation: 'middle',
        nameGap: 52,
        nameRotate: 90,
        nameTextStyle: {
          color: CHART_COLORS.neutralText,
          align: 'center'
        },
        axisLabel: {
          ...CHART_AXIS_LABEL,
          formatter: (value) => formatCompactAxisNumber(value)
        }
      },
      series: complianceUnitCreditDebitTrendData.series.map((series) => {
        const isPositive = series.name === 'Positive compliance units'
        const lineColor = isPositive ? CHART_COLORS.green : CHART_COLORS.orange
        return {
          ...series,
          areaStyle: {
            color: isPositive
              ? 'rgba(0, 158, 115, 0.2)'
              : 'rgba(213, 94, 0, 0.16)'
          },
          itemStyle: {
            color: lineColor
          },
          lineStyle: {
            color: lineColor,
            width: 2
          },
          label: chartValueLabel({ width: 56 })
        }
      })
    }),
    [complianceUnitCreditDebitTrendData, t]
  )

  const fuelTypeVolumeTrendOption = useMemo<EChartsOption>(
    () => ({
      tooltip: {
        trigger: 'axis',
        appendToBody: true,
        formatter: (params: TooltipComponentFormatterCallbackParams) => {
          const items = Array.isArray(params) ? params : [params]
          const first = items[0]
          if (!first) return ''
          const axisValueLabel: unknown = Reflect.get(first, 'axisValueLabel')
          const axisValue: unknown = Reflect.get(first, 'axisValue')
          const year = String(axisValueLabel ?? axisValue)
          const rows = items
            .map((param) => {
              if (!param || typeof param !== 'object') return ''
              if (!param.seriesName) return ''
              const change =
                fuelTypeYoyChangeData.lookup[param.seriesName]?.[year]
              let changeText = ''
              if (change?.pct !== undefined) {
                changeText = ` (${formatSignedPercent(change.pct)} ${t(
                  'org:supplyHistory.analytics.vsPreviousYear'
                )})`
              } else if (change?.previousVolume !== undefined) {
                changeText = ` (${t(
                  'org:supplyHistory.analytics.previousYear'
                )}: ${formatCompactAxisNumber(change.previousVolume)} L)`
              }
              return `<div>${param.marker}${param.seriesName}: ${formatCompactAxisNumber(
                toNumericValue(param.value)
              )} L${changeText}</div>`
            })
            .join('')
          return `<div style="font-weight:600;margin-bottom:4px;">${year}</div>${rows}`
        }
      },
      legend: {
        type: 'scroll',
        bottom: 0,
        left: 8,
        right: 8
      },
      color: CHART_PALETTE,
      grid: {
        ...CHART_GRID,
        top: 40,
        bottom: 108
      },
      xAxis: {
        type: 'category',
        name: t('org:supplyHistory.analytics.complianceYear'),
        nameGap: 28,
        data: fuelTypeVolumeTrendData.labels,
        axisLabel: CHART_CATEGORY_AXIS_LABEL
      },
      yAxis: {
        type: 'value',
        name: `${t('org:supplyHistory.analytics.quantity')} (L)`,
        nameLocation: 'middle',
        nameGap: 52,
        nameRotate: 90,
        nameTextStyle: {
          color: CHART_COLORS.neutralText,
          align: 'center'
        },
        axisLabel: {
          ...CHART_AXIS_LABEL,
          formatter: (value) => formatCompactAxisNumber(toNumericValue(value))
        }
      },
      series: fuelTypeVolumeTrendData.series.map((series) => ({
        ...series,
        label: chartValueLabel({ position: 'top' })
      }))
    }),
    [fuelTypeVolumeTrendData, fuelTypeYoyChangeData, t]
  )

  const renewableSupplyVolumeChangeOption = useMemo<EChartsOption>(
    () => ({
      tooltip: {
        trigger: 'axis',
        appendToBody: true,
        axisPointer: { type: 'shadow' },
        valueFormatter: (value) =>
          value == null
            ? 'No previous year'
            : `${formatCompactAxisNumber(toNumericValue(value))} L`
      },
      legend: {
        bottom: 0,
        left: 8,
        right: 8
      },
      grid: {
        ...CHART_GRID,
        top: 40,
        bottom: 96
      },
      xAxis: {
        type: 'category',
        name: t('org:supplyHistory.analytics.complianceYear'),
        nameGap: 28,
        data: renewableSupplyVolumeChangeData.labels,
        axisLabel: CHART_CATEGORY_AXIS_LABEL
      },
      yAxis: {
        type: 'value',
        name: `${t('org:supplyHistory.analytics.volumeChange')} (L)`,
        nameLocation: 'middle',
        nameGap: 52,
        nameRotate: 90,
        nameTextStyle: {
          color: CHART_COLORS.neutralText,
          align: 'center'
        },
        axisLabel: {
          ...CHART_AXIS_LABEL,
          formatter: (value) => formatCompactAxisNumber(toNumericValue(value))
        }
      },
      series: renewableSupplyVolumeChangeData.series.map((series) => ({
        ...series,
        label: chartValueLabel({ position: 'top' }),
        itemStyle: {
          color:
            series.name === t('org:supplyHistory.analytics.renewable')
              ? CHART_COLORS.green
              : CHART_COLORS.orange
        }
      }))
    }),
    [renewableSupplyVolumeChangeData, t]
  )

  const topFuelCodesChartOption = useMemo<EChartsOption>(
    () => ({
      tooltip: {
        trigger: 'axis',
        appendToBody: true,
        axisPointer: { type: 'shadow' },
        valueFormatter: (value) =>
          `${formatCompactAxisNumber(toNumericValue(value))} L`
      },
      grid: {
        ...CHART_GRID,
        top: 16,
        right: 72,
        bottom: 48
      },
      xAxis: {
        type: 'value',
        name: `${t('org:supplyHistory.analytics.quantity')} (L)`,
        nameLocation: 'middle',
        nameGap: 36,
        nameTextStyle: {
          color: CHART_COLORS.neutralText,
          align: 'center'
        },
        axisLabel: {
          ...CHART_AXIS_LABEL,
          formatter: (value) => formatCompactAxisNumber(toNumericValue(value))
        }
      },
      yAxis: {
        type: 'category',
        data: topFuelCodesChartData.labels,
        axisLabel: {
          ...CHART_AXIS_LABEL,
          width: 96,
          overflow: 'truncate'
        }
      },
      series: [
        {
          name: `${t('org:supplyHistory.analytics.quantity')} (L)`,
          type: 'bar',
          data: topFuelCodesChartData.values,
          label: chartValueLabel({ position: 'right' }),
          itemStyle: {
            color: CHART_COLORS.blue
          }
        }
      ]
    }),
    [topFuelCodesChartData, t]
  )

  return (
    <BCBox py={0}>
      {/* Filters */}
      <Grid container spacing={2} alignItems="flex-end" sx={{ mb: 3 }}>
        <Grid item xs={12}>
          <Stack
            direction="row"
            spacing={1.5}
            mb={2}
            alignItems="center"
            flexWrap="wrap"
            useFlexGap
          >
            <BCTypography variant="body2" color="primary">
              {t('org:supplyHistory.filterByYear')}
            </BCTypography>
            <FormControl size="small" sx={{ minWidth: 128 }}>
              <Select
                value={selectedYearRange.from}
                onChange={handleFromYearChange}
                displayEmpty
              >
                <MenuItem value="">{t('org:supplyHistory.fromYear')}</MenuItem>
                {fromYearOptions.map((year) => (
                  <MenuItem key={year} value={year}>
                    {year}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <BCTypography variant="body2" color="primary">
              {t('org:supplyHistory.toYear')}
            </BCTypography>
            <FormControl size="small" sx={{ minWidth: 128 }}>
              <Select
                value={selectedYearRange.to}
                onChange={handleToYearChange}
                displayEmpty
              >
                <MenuItem value="">{t('org:supplyHistory.toYear')}</MenuItem>
                {toYearOptions.map((year) => (
                  <MenuItem key={year} value={year}>
                    {year}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <ClearFiltersButton
              onClick={handleClearFilters}
              disabled={!hasActiveFilters}
              sx={{
                minWidth: { xs: '100%', sm: 'fit-content' },
                whiteSpace: 'nowrap'
              }}
            />
          </Stack>
        </Grid>
      </Grid>

      {hasDashboardContent && (
        <Accordion defaultExpanded sx={{ mb: 4 }}>
          <AccordionSummary
            expandIcon={<ExpandMore sx={{ width: '2rem', height: '2rem' }} />}
            sx={{
              '& .MuiAccordionSummary-content': {
                alignItems: 'center'
              }
            }}
          >
            <BCBox>
              <BCTypography variant="h6" color="primary">
                {t('org:supplyHistory.analytics.dashboardTitle')}
              </BCTypography>
              <BCTypography variant="body2" color="text.secondary">
                {t('org:supplyHistory.analytics.dashboardDescription')}
              </BCTypography>
            </BCBox>
          </AccordionSummary>
          <AccordionDetails sx={{ minWidth: 0, overflow: 'hidden' }}>
            {dashboardMetricCards.length > 0 && (
              <Grid container spacing={2} sx={{ mb: 3 }}>
                {dashboardMetricCards.map(({ key, ...card }) => (
                  <Grid
                    item
                    xs={12}
                    sm={6}
                    lg={3}
                    key={key}
                    sx={{ minWidth: 0 }}
                  >
                    <SupplyMetricCard {...card} />
                  </Grid>
                ))}
              </Grid>
            )}

            <Grid container spacing={3} sx={{ minWidth: 0 }}>
              {showFuelCategoryBreakdown && (
                <Grid item xs={12} sx={{ minWidth: 0 }}>
                  <FuelCategoryBreakdown rows={fuelCategoryTrend} />
                </Grid>
              )}

              {showComplianceUnitCreditDebitChart && (
                <Grid item xs={12} md={6} sx={{ minWidth: 0 }}>
                  <ChartPanel
                    title={t('org:supplyHistory.analytics.netCreditsDebitsYoy')}
                    option={complianceUnitCreditDebitTrendOption}
                    chartType="Line chart of positive and zero or negative compliance units by compliance year"
                    summaryOptions={{
                      rowType: 'years',
                      preferLatestRows: true
                    }}
                    height={320}
                    summaryRows={complianceUnitCreditDebitSummaryRows}
                  />
                </Grid>
              )}

              {showTopFuelCodesChart && (
                <Grid item xs={12} md={6} sx={{ minWidth: 0 }}>
                  <ChartPanel
                    title={t('org:supplyHistory.analytics.topFuelCodes')}
                    option={topFuelCodesChartOption}
                    chartType="Horizontal bar chart of fuel volume by fuel code, in litres"
                    summaryOptions={{ rowType: 'fuel codes' }}
                    height={360}
                    summaryRows={topFuelCodesSummaryRows}
                  />
                </Grid>
              )}

              {showFuelTypeVolumeTrendChart && (
                <Grid item xs={12} sx={{ minWidth: 0 }}>
                  <ChartPanel
                    title={t('org:supplyHistory.analytics.fuelTypeVolumeTrend')}
                    subtitle={t(
                      'org:supplyHistory.analytics.fuelTypeVolumeTrendHelp'
                    )}
                    option={fuelTypeVolumeTrendOption}
                    chartType="Line chart of supply volume by fuel type and compliance year, in litres"
                    summaryOptions={{
                      rowType: 'years',
                      preferLatestRows: true
                    }}
                    height={380}
                    summaryRows={fuelTypeVolumeTrendSummaryRows}
                  />
                </Grid>
              )}

              {showRenewableSupplyVolumeChangeChart && (
                <Grid item xs={12} sx={{ minWidth: 0 }}>
                  <ChartPanel
                    title={t(
                      'org:supplyHistory.analytics.renewableSupplyVolumeChange'
                    )}
                    description={t(
                      'org:supplyHistory.analytics.renewableSupplyVolumeChangeHelp'
                    )}
                    option={renewableSupplyVolumeChangeOption}
                    chartType="Grouped bar chart of year-over-year renewable and non-renewable volume change, in litres"
                    summaryOptions={{
                      rowType: 'years',
                      preferLatestRows: true
                    }}
                    height={360}
                    summaryRows={renewableSupplyVolumeChangeSummaryRows}
                  />
                </Grid>
              )}
            </Grid>
          </AccordionDetails>
        </Accordion>
      )}

      {/* Data Grid */}
      <BCBox sx={{ mb: 4 }}>
        <BCGridViewer
          gridRef={gridRef}
          gridKey={GRID_KEY}
          columnDefs={supplyHistoryColDefs()}
          defaultColDef={defaultColDef}
          gridOptions={gridOptions}
          queryData={{
            data: queryData.data,
            isError: queryData.isError,
            isLoading: queryData.isLoading,
            error: queryData.error
          }}
          dataKey="fuelSupplies"
          paginationOptions={paginationOptions}
          onPaginationChange={handleGridPaginationChange}
          onClearFilters={handleClearFilters}
        />
      </BCBox>
    </BCBox>
  )
}

export default SupplyHistory
