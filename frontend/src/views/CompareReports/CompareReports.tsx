import { useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import {
  lowCarbonColumns,
  nonCompliancePenaltyColumns,
  renewableFuelColumns
} from '@/views/CompareReports/_schema'
import { useGetComplianceReportSummary } from '@/hooks/useComplianceReports'
import Icon from '@mui/material/Icon'
import MenuItem from '@mui/material/MenuItem'
import Select from '@mui/material/Select'
import Box from '@mui/material/Box'
import Loading from '@/components/Loading'
import CompareTable from '@/views/CompareReports/components/CompareTable'
import { styled } from '@mui/material/styles'
import useComplianceReportStore from '@/stores/useComplianceReportStore'
import { COMPLIANCE_REPORT_STATUSES } from '@/constants/statuses'
import type { SelectChangeEvent } from '@mui/material/Select'
import type {
  ComplianceReport,
  ReportId
} from '@/stores/useComplianceReportStore'
import type { ComplianceReportSummaryData } from '@/hooks/useComplianceReports'

type FuelType = 'gasoline' | 'diesel' | 'jetFuel'
interface ComparisonRow {
  line?: number | string | null
  description?: string | number | boolean | null
  format?: string
  report1?: number | string | boolean | null
  report2?: number | string | boolean | null
  delta?: number | string | boolean | null
  greyed?: boolean
  [key: string]: string | number | boolean | null | undefined
}
type ReportChainItem = NonNullable<ComplianceReport['chain']>[number]

const Controls = styled(Box)({
  width: '66%'
})

const FUEL_TYPES: FuelType[] = ['gasoline', 'diesel', 'jetFuel']

/**
 * Mirrors the grey-out rules from SummaryTable.isLineGreyedByYear exactly:
 * - Lines 12, 13, 14, 16, 19: grey for years before 2024
 * - Lines 17, 22: grey for 2022 and prior
 */
const isLowCarbonLineGreyed = (
  lineNumber: number | string | null | undefined,
  compliancePeriodYear: string | null
): boolean => {
  if (!compliancePeriodYear) return false
  const year = parseInt(compliancePeriodYear)
  const line = parseInt(String(lineNumber))

  if ([12, 13, 14, 16, 19].includes(line) && year < 2024) return true
  if ([17, 22].includes(line) && year <= 2022) return true

  return false
}

export const CompareReports = () => {
  const { t } = useTranslation(['common', 'report'])
  const [isLoading, setIsLoading] = useState(true)
  const [reportChain, setReportChain] = useState<ReportChainItem[]>([])

  const { currentReport } = useComplianceReportStore()

  const compliancePeriodYear =
    currentReport?.report?.compliancePeriod?.description ?? null

  const [report1ID, setReport1ID] = useState<ReportId | null | undefined>(null)
  const [report2ID, setReport2ID] = useState<ReportId | null | undefined>(null)
  const [fuelType, setFuelType] = useState<FuelType>('gasoline')
  const [hasUserSelectedFuel, setHasUserSelectedFuel] = useState(false)

  const hasAssessedReport = useMemo(() => {
    if (!Array.isArray(reportChain)) return false
    return reportChain.some(
      (report) =>
        report.currentStatus?.status === COMPLIANCE_REPORT_STATUSES.ASSESSED
    )
  }, [reportChain])

  const isReportNotAssessed = (reportId: ReportId | null | undefined) => {
    if (!hasAssessedReport) return false
    const report = reportChain.find((r) => r.complianceReportId === reportId)
    if (!report) return false
    const status = report.currentStatus?.status
    return (
      status !== COMPLIANCE_REPORT_STATUSES.ASSESSED &&
      status !== COMPLIANCE_REPORT_STATUSES.EXEMPTED
    )
  }

  useEffect(() => {
    if (currentReport) {
      const chain = currentReport.chain!
      setReportChain(chain)

      // Set default selections to the two most recent reports
      // with the oldest on the left (report1) and newest on the right (report2)
      if (chain.length >= 2) {
        const sortedChain = [...chain].sort(
          (a, b) =>
            new Date(b.timestamp ?? '').getTime() -
            new Date(a.timestamp ?? '').getTime()
        )
        setReport1ID(sortedChain[1].complianceReportId)
        setReport2ID(sortedChain[0].complianceReportId)
      }

      setIsLoading(false)
    }
  }, [currentReport])

  const { data: report1Summary } = useGetComplianceReportSummary(report1ID, {
    enabled: !!report1ID
  })
  const { data: report2Summary } = useGetComplianceReportSummary(report2ID, {
    enabled: !!report2ID
  })

  const [renewableSummary, setRenewableSummary] = useState<ComparisonRow[]>([])
  const [lowCarbonSummary, setLowCarbonSummary] = useState<ComparisonRow[]>([])
  const [nonCompliancePenaltySummary, setNonCompliancePenaltySummary] =
    useState<ComparisonRow[]>([])

  const fuelAvailability = useMemo(() => {
    const summaries = [report1Summary, report2Summary].filter(
      (summary): summary is ComplianceReportSummaryData => summary !== undefined
    )
    if (!summaries.length) return null

    const getFuelValue = (
      summary: ComplianceReportSummaryData,
      lineNumber: number,
      fuelKey: FuelType
    ) => {
      const line = summary?.renewableFuelTargetSummary?.find(
        (row) => Number(row.line) === lineNumber
      )
      return line?.[fuelKey]
    }

    const hasFuelContent = (
      summary: ComplianceReportSummaryData,
      fuelKey: FuelType
    ) => {
      const line3Value = getFuelValue(summary, 3, fuelKey)
      const line9Value = getFuelValue(summary, 9, fuelKey)
      const line3Number = Number(line3Value)
      const line9Number = Number(line9Value)
      const line3HasContent = Number.isFinite(line3Number) && line3Number !== 0
      const line9HasContent = Number.isFinite(line9Number) && line9Number !== 0
      return line3HasContent || line9HasContent
    }

    return FUEL_TYPES.reduce(
      (acc, fuelKey) => {
        acc[fuelKey] = summaries.some((summary) =>
          hasFuelContent(summary, fuelKey)
        )
        return acc
      },
      {} as Record<FuelType, boolean>
    )
  }, [report1Summary, report2Summary])

  useEffect(() => {
    if (!fuelAvailability) return
    const availableFuelTypes = FUEL_TYPES.filter(
      (fuelKey) => fuelAvailability[fuelKey]
    )
    if (!availableFuelTypes.length) return
    const preferredFuelType = availableFuelTypes[0]

    if (!hasUserSelectedFuel) {
      if (fuelType !== preferredFuelType) {
        setFuelType(preferredFuelType)
      }
      return
    }

    if (!fuelAvailability[fuelType]) {
      setFuelType(preferredFuelType)
    }
  }, [fuelAvailability, fuelType, hasUserSelectedFuel])

  useEffect(() => {
    const renewableSummary: ComparisonRow[] = []
    const lowCarbonSummary: ComparisonRow[] = []
    const nonCompliancePenaltySummary: ComparisonRow[] = []
    if (report1Summary) {
      for (const row of report1Summary.renewableFuelTargetSummary!) {
        renewableSummary.push({
          line: row.line,
          description: row.description,
          format: typeof row.format === 'string' ? row.format : undefined,
          report1: row[fuelType]
        })
      }
      for (const row of report1Summary.lowCarbonFuelTargetSummary!) {
        const greyed = isLowCarbonLineGreyed(row.line, compliancePeriodYear)
        lowCarbonSummary.push({
          line: row.line,
          description: row.description,
          format: row.format,
          report1: greyed ? null : row.value,
          greyed
        })
      }
      for (const row of report1Summary.nonCompliancePenaltySummary!) {
        nonCompliancePenaltySummary.push({
          line: row.line,
          description: row.description,
          format: row.format,
          report1:
            row.value || row.totalValue || row.amount || row[fuelType] || 0
        })
      }
    }
    if (report2Summary) {
      for (const row of renewableSummary) {
        const matchingRow = report2Summary.renewableFuelTargetSummary!.find(
          (row2) => row2.line === row.line
        )
        if (matchingRow) {
          row.report2 = matchingRow[fuelType]
          row.delta =
            row.report2 !== null && row.report2 !== undefined
              ? Number(row.report2) - Number(row.report1 ?? 0)
              : null
        } else {
          row.report2 = null
          row.delta = null
        }
      }
      for (const row of lowCarbonSummary) {
        if (row.greyed) {
          row.report2 = null
          row.delta = null
          continue
        }
        const matchingRow = report2Summary.lowCarbonFuelTargetSummary!.find(
          (row2) => row2.line === row.line
        )
        if (matchingRow) {
          row.report2 = matchingRow.value
          row.delta =
            row.report2 !== null
              ? Number(row.report2) - Number(row.report1 ?? 0)
              : null
        } else {
          row.report2 = null
          row.delta = null
        }
      }
      for (const row of nonCompliancePenaltySummary) {
        const matchingRow = report2Summary.nonCompliancePenaltySummary!.find(
          (row2) => row2.line === row.line
        )
        if (matchingRow) {
          row.report2 =
            matchingRow.value ||
            matchingRow.totalValue ||
            matchingRow.amount ||
            matchingRow[fuelType] ||
            0
          row.delta =
            row.report2 !== null
              ? Number(row.report2) - Number(row.report1 ?? 0)
              : null
        } else {
          row.report2 = null
          row.delta = null
        }
      }
    }
    setRenewableSummary(renewableSummary)
    setLowCarbonSummary(lowCarbonSummary)
    setNonCompliancePenaltySummary(nonCompliancePenaltySummary)
  }, [report1Summary, report2Summary, fuelType, compliancePeriodYear])

  function onSelectReport1(event: SelectChangeEvent<string>) {
    const newReport1ID = event.target.value
    setReport1ID(newReport1ID)
    setHasUserSelectedFuel(false)

    if (newReport1ID === report2ID && reportChain.length > 1) {
      const availableReports = reportChain.filter(
        (report) => report.complianceReportId !== newReport1ID
      )

      if (availableReports.length > 0) {
        setReport2ID(availableReports[0].complianceReportId)
      } else {
        setReport2ID(null)
      }
    }
  }

  function onSelectReport2(event: SelectChangeEvent<string>) {
    const newReport2ID = event.target.value
    setReport2ID(newReport2ID)
    setHasUserSelectedFuel(false)

    if (newReport2ID === report1ID && reportChain.length > 1) {
      const availableReports = reportChain.filter(
        (report) => report.complianceReportId !== newReport2ID
      )

      if (availableReports.length > 0) {
        setReport1ID(availableReports[0].complianceReportId)
      } else {
        setReport1ID(null)
      }
    }
  }

  if (isLoading) {
    return <Loading />
  }

  const selectedReportName1 = report1ID
    ? reportChain.find((report) => report.complianceReportId === report1ID)
        ?.nickname || ''
    : ''

  const selectedReportName2 = report2ID
    ? reportChain.find((report) => report.complianceReportId === report2ID)
        ?.nickname || ''
    : ''

  const report1Label = isReportNotAssessed(report1ID)
    ? t('report:reportNotAssessed', { nickname: selectedReportName1 })
    : selectedReportName1

  const report2Label = isReportNotAssessed(report2ID)
    ? t('report:reportNotAssessed', { nickname: selectedReportName2 })
    : selectedReportName2

  const highlightedColumns = []
  if (isReportNotAssessed(report1ID)) {
    highlightedColumns.push('report1')
  }
  if (isReportNotAssessed(report2ID)) {
    highlightedColumns.push('report2')
  }

  return (
    <>
      <Controls>
        <Box>
          <h5>{t('report:compareReports')}:</h5>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: '1fr 48px 1fr',
              alignItems: 'center',
              justifyContent: 'center'
            }}
          >
            <Select
              name="Report 1 Select"
              sx={{
                marginTop: 1,
                padding: '8px',
                borderRadius: 1
              }}
              value={report1ID?.toString() || ''}
              variant="outlined"
              onChange={onSelectReport1}
              displayEmpty
            >
              {reportChain
                .filter((report) => report.complianceReportId !== report2ID)
                .map((report) => (
                  <MenuItem
                    key={report.complianceReportId}
                    value={report.complianceReportId}
                  >
                    {report.nickname}
                  </MenuItem>
                ))}
            </Select>
            <Icon sx={{ transform: 'scale(1.5)', marginTop: '4px', width: 1 }}>
              compare_arrows
            </Icon>
            <Select
              name="Report 2 Select"
              sx={{
                marginTop: 1,
                padding: '8px',
                borderRadius: 1
              }}
              value={report2ID?.toString() || ''}
              variant="outlined"
              onChange={onSelectReport2}
              displayEmpty
            >
              {reportChain
                .filter((report) => report.complianceReportId !== report1ID)
                .map((report) => (
                  <MenuItem
                    key={report.complianceReportId}
                    value={report.complianceReportId}
                  >
                    {report.nickname}
                  </MenuItem>
                ))}
            </Select>
          </Box>
        </Box>
      </Controls>
      <CompareTable
        title={t('report:renewableFuelTargetSummary')}
        columns={renewableFuelColumns(t, report1Label, report2Label)}
        data={renewableSummary}
        useParenthesis
        enableFuelControls
        setFuelType={(nextFuelType) => {
          setFuelType(nextFuelType)
          setHasUserSelectedFuel(true)
        }}
        fuelType={fuelType}
        highlightedColumns={highlightedColumns}
        fuelAvailability={fuelAvailability}
      />
      <CompareTable
        title={t('report:lowCarbonFuelTargetSummary')}
        columns={lowCarbonColumns(t, report1Label, report2Label)}
        data={lowCarbonSummary}
        highlightedColumns={highlightedColumns}
      />
      <CompareTable
        title={t('report:nonCompliancePenaltySummary')}
        columns={nonCompliancePenaltyColumns(
          t,
          report1Label || '',
          report2Label || ''
        )}
        data={nonCompliancePenaltySummary}
        highlightedColumns={highlightedColumns}
      />
    </>
  )
}
