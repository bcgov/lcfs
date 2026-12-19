import BCTypography from '@/components/BCTypography'
import Box from '@mui/material/Box'
import Accordion from '@mui/material/Accordion'
import AccordionDetails from '@mui/material/AccordionDetails'
import Chip from '@mui/material/Chip'
import CircularProgress from '@mui/material/CircularProgress'
import IconButton from '@mui/material/IconButton'
import Link from '@mui/material/Link'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate, useParams, useLocation } from 'react-router-dom'

import BCAlert from '@/components/BCAlert'
import DocumentUploadDialog from '@/components/Documents/DocumentUploadDialog'
import { Role } from '@/components/Role'
import { TogglePanel } from '@/components/TogglePanel'
import {
  REPORT_SCHEDULES,
  LEGISLATION_TRANSITION_YEAR
} from '@/constants/common'
import { roles } from '@/constants/roles'
import { COMPLIANCE_REPORT_STATUSES } from '@/constants/statuses'
import { useGetAllAllocationAgreements } from '@/hooks/useAllocationAgreement'
import {
  useComplianceReportDocuments,
  useComplianceReportScheduleOverview,
  useComplianceReportWithCache
} from '@/hooks/useComplianceReports'
import type { ComplianceReportScheduleOverview } from '@/hooks/useComplianceReports'
import { useGetFSEReportingList } from '@/hooks/useFinalSupplyEquipment'
import { useGetFuelExports } from '@/hooks/useFuelExport'
import { useGetFuelSupplies } from '@/hooks/useFuelSupply'
import { useGetAllNotionalTransfers } from '@/hooks/useNotionalTransfer'
import { useGetAllOtherUses } from '@/hooks/useOtherUses'
import { ROUTES, buildPath } from '@/routes/routes'
import colors from '@/themes/base/colors'
import { isArrayEmpty } from '@/utils/array'
import { AllocationAgreementChangelog } from '@/views/AllocationAgreements/AllocationAgreementChangelog'
import { AllocationAgreementSummary } from '@/views/AllocationAgreements/AllocationAgreementSummary'
import { FinalSupplyEquipmentSummary } from '@/views/FinalSupplyEquipments/FinalSupplyEquipmentSummary'
import { FuelExportChangelog } from '@/views/FuelExports/FuelExportChangelog.tsx'
import { FuelExportSummary } from '@/views/FuelExports/FuelExportSummary'
import { FuelSupplyChangelog } from '@/views/FuelSupplies/FuelSupplyChangelog'
import { FuelSupplySummary } from '@/views/FuelSupplies/FuelSupplySummary'
import { NotionalTransferChangelog } from '@/views/NotionalTransfers/NotionalTransferChangelog.tsx'
import { NotionalTransferSummary } from '@/views/NotionalTransfers/NotionalTransferSummary'
import { OtherUsesChangelog } from '@/views/OtherUses/OtherUsesChangelog'
import { OtherUsesSummary } from '@/views/OtherUses/OtherUsesSummary'
import { SupportingDocumentSummary } from '@/views/SupportingDocuments/SupportingDocumentSummary'
import type { ComponentProps } from 'react'
import DeleteOutline from '@mui/icons-material/DeleteOutline'
import Edit from '@mui/icons-material/Edit'
import ExpandMore from '@mui/icons-material/ExpandMore'
import InfoOutlined from '@mui/icons-material/InfoOutlined'
import NewReleasesOutlined from '@mui/icons-material/NewReleasesOutlined'

type ChipType = 'deleted' | 'edited' | 'empty'
type ChipAlertType = keyof typeof colors.alerts
type ActivityKey =
  | 'supportingDocs'
  | 'fuelSupplies'
  | 'finalSupplyEquipments'
  | 'allocationAgreements'
  | 'notionalTransfers'
  | 'otherUses'
  | 'fuelExports'
type FuelSupplyActivityData = NonNullable<
  ComponentProps<typeof FuelSupplySummary>['data']
> & { wasEdited?: boolean }
type AllocationActivityData = NonNullable<
  ComponentProps<typeof AllocationAgreementSummary>['data']
> & { wasEdited?: boolean }
type NotionalTransferActivityData = NonNullable<
  ComponentProps<typeof NotionalTransferSummary>['data']
> & { wasEdited?: boolean }
type OtherUsesActivityData = NonNullable<
  ComponentProps<typeof OtherUsesSummary>['data']
> & { wasEdited?: boolean }
type FuelExportActivityData = NonNullable<
  ComponentProps<typeof FuelExportSummary>['data']
> & { wasEdited?: boolean }
const overviewKeyMap: Record<
  ActivityKey,
  keyof ComplianceReportScheduleOverview
> = {
  supportingDocs: 'supportingDocs',
  fuelSupplies: 'fuelSupplies',
  finalSupplyEquipments: 'finalSupplyEquipments',
  allocationAgreements: 'allocationAgreements',
  notionalTransfers: 'notionalTransfers',
  otherUses: 'otherUses',
  fuelExports: 'fuelExports'
}
const isActivityKey = (key: string): key is ActivityKey =>
  Object.prototype.hasOwnProperty.call(overviewKeyMap, key)
const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null
const chipTypeMap: Record<ChipType, ChipAlertType> = {
  deleted: 'warning',
  edited: 'success',
  empty: 'info'
}

const getAlertChipStyles = (alertType: (typeof chipTypeMap)[ChipType]) => ({
  color: colors.alerts[alertType].color,
  '& .MuiChip-icon': {
    color: colors.alerts[alertType].color
  },
  backgroundImage: `linear-gradient(195deg, ${colors.alerts[alertType].border},${colors.alerts[alertType].background})`
})
const chipTypeStyles: Record<
  ChipType,
  ReturnType<typeof getAlertChipStyles>
> = {
  deleted: getAlertChipStyles('warning'),
  edited: getAlertChipStyles('success'),
  empty: getAlertChipStyles('info')
}

const getChipStyles = (type: ChipType) => {
  return {
    ml: 2,
    border: '1px solid rgba(108, 74, 0, 0.1)',
    boxShadow:
      '0 1px 2px rgba(0, 0, 0, 0.15), inset 0 1px 1px rgba(255,255,255,0.5)',
    ...(chipTypeStyles[type] || {})
  }
}

interface ReportDetailsProps {
  canEdit?: boolean
  currentStatus?: string
  hasRoles: (...roles: string[]) => boolean
}

const ReportDetails = ({
  canEdit = false,
  currentStatus = 'Draft',
  hasRoles
}: ReportDetailsProps) => {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const location = useLocation()
  const { compliancePeriod = '', complianceReportId = '' } = useParams()
  const { data: complianceReportData } =
    useComplianceReportWithCache(complianceReportId)
  const {
    data: scheduleOverview,
    isLoading: scheduleOverviewLoading,
    error: scheduleOverviewError
  } = useComplianceReportScheduleOverview(complianceReportId)
  const [isFileDialogOpen, setFileDialogOpen] = useState(false)
  const [expanded, setExpanded] = useState<string[]>([])
  const [hasAutoExpanded, setHasAutoExpanded] = useState(false)

  const hasAnalystRole = useMemo(() => hasRoles('Analyst'), [hasRoles])
  const hasSupplierRole = useMemo(() => hasRoles('Supplier'), [hasRoles])

  const reportInfo = useMemo(() => {
    if (!complianceReportData)
      return {
        isSupplemental: false,
        hasVersions: false,
        isEarlyIssuance: false
      }

    return {
      isSupplemental: Number(complianceReportData.report?.version) > 0,
      hasVersions: (complianceReportData.chain?.length ?? 0) > 1,
      isEarlyIssuance:
        complianceReportData.report?.reportingFrequency ===
        REPORT_SCHEDULES.QUARTERLY
    }
  }, [complianceReportData])

  const editSupportingDocs = useMemo(() => {
    // Allow BCeID users to edit in Draft status
    if (hasSupplierRole && currentStatus === COMPLIANCE_REPORT_STATUSES.DRAFT) {
      return true
    }
    // Allow analysts to edit in Submitted/Assessed/Analyst Adjustment/Recommended statuses
    if (hasAnalystRole) {
      return true
    }
    return false
  }, [hasAnalystRole, hasSupplierRole, currentStatus])

  const shouldShowEditIcon = useCallback(
    (activityKey: ActivityKey) => {
      if (activityKey === 'supportingDocs') {
        return editSupportingDocs
      }
      if (
        activityKey === 'finalSupplyEquipments' &&
        !hasRoles(roles.compliance_reporting) &&
        !hasAnalystRole
      ) {
        return false
      }
      return canEdit
    },
    [editSupportingDocs, canEdit, hasAnalystRole, hasRoles]
  )

  // Backend-computed flag on the activity list response. Detects edits even
  // when the only change was a deletion in a supplemental — those rows are
  // filtered out of VIEW responses so we can't infer this client-side.
  const wasEdited = useCallback(
    (data: { wasEdited?: boolean } | null | undefined) =>
      Boolean(data?.wasEdited),
    []
  )

  const navigationHandlers = useMemo(
    () => ({
      fuelSupplies: () =>
        navigate(
          buildPath(ROUTES.REPORTS.ADD.SUPPLY_OF_FUEL, {
            compliancePeriod,
            complianceReportId
          })
        ),
      finalSupplyEquipments: () =>
        navigate(
          buildPath(ROUTES.REPORTS.ADD.FSE_REPORTING, {
            compliancePeriod,
            complianceReportId
          })
        ),
      allocationAgreements: () =>
        navigate(
          buildPath(ROUTES.REPORTS.ADD.ALLOCATION_AGREEMENTS, {
            compliancePeriod,
            complianceReportId
          })
        ),
      notionalTransfers: () =>
        navigate(
          buildPath(ROUTES.REPORTS.ADD.NOTIONAL_TRANSFERS, {
            compliancePeriod,
            complianceReportId
          })
        ),
      otherUses: () =>
        navigate(
          buildPath(ROUTES.REPORTS.ADD.OTHER_USE_FUELS, {
            compliancePeriod,
            complianceReportId
          })
        ),
      fuelExports: () =>
        navigate(
          buildPath(ROUTES.REPORTS.ADD.FUEL_EXPORTS, {
            compliancePeriod,
            complianceReportId
          })
        )
    }),
    [navigate, compliancePeriod, complianceReportId]
  )

  const handleFileDialogOpen = useCallback((e: React.SyntheticEvent) => {
    e.stopPropagation()
    setFileDialogOpen(true)
  }, [])

  const handleFileDialogClose = useCallback(() => {
    setFileDialogOpen(false)
  }, [])

  const activityList = useMemo(
    () =>
      [
        {
          name: t('report:supportingDocs'),
          key: 'supportingDocs',
          action: handleFileDialogOpen,
          useFetch: useComplianceReportDocuments,
          component: (data: unknown) => (
            <>
              <SupportingDocumentSummary
                parentType="compliance_report"
                parentID={complianceReportId}
                data={Array.isArray(data) ? data : []}
              />
              <DocumentUploadDialog
                parentID={complianceReportId}
                parentType="compliance_report"
                open={isFileDialogOpen}
                close={handleFileDialogClose}
              />
            </>
          ),
          condition: true
        },
        {
          name: t('report:activityLists.supplyOfFuel'),
          key: 'fuelSupplies',
          action: navigationHandlers.fuelSupplies,
          useFetch: useGetFuelSupplies,
          component: (data: FuelSupplyActivityData) =>
            (data?.fuelSupplies?.length ?? 0) > 0 && (
              <TogglePanel
                label="Change log"
                disabled={
                  !(reportInfo.hasVersions || reportInfo.isSupplemental) ||
                  !wasEdited(data)
                }
                onComponent={
                  <FuelSupplyChangelog
                    isEarlyIssuance={reportInfo.isEarlyIssuance}
                  />
                }
                offComponent={
                  <FuelSupplySummary
                    status={currentStatus}
                    data={data}
                    isEarlyIssuance={reportInfo.isEarlyIssuance}
                  />
                }
              />
            )
        },
        {
          name: t('finalSupplyEquipment:fseTitle'),
          key: 'finalSupplyEquipments',
          action: navigationHandlers.finalSupplyEquipments,
          useFetch: useGetFSEReportingList,
          component: (data: {
            finalSupplyEquipments?: unknown[]
            hasChargingEquipment?: boolean
          }) =>
            (data?.finalSupplyEquipments?.length ?? 0) > 0 ? (
              <FinalSupplyEquipmentSummary
                status={currentStatus}
                organizationId={complianceReportData?.report?.organizationId}
              />
            ) : data?.hasChargingEquipment ? (
              <BCTypography variant="body4" color="text">
                {t('finalSupplyEquipment:noFseLinkedToReport')}
              </BCTypography>
            ) : null
        },
        {
          name: t('report:activityLists.allocationAgreements'),
          key: 'allocationAgreements',
          action: navigationHandlers.allocationAgreements,
          useFetch: useGetAllAllocationAgreements,
          component: (data: AllocationActivityData) =>
            (data?.allocationAgreements?.length ?? 0) > 0 && (
              <TogglePanel
                label="Change log"
                disabled={
                  !(reportInfo.hasVersions || reportInfo.isSupplemental) ||
                  !wasEdited(data)
                }
                onComponent={
                  <AllocationAgreementChangelog
                    isEarlyIssuance={reportInfo.isEarlyIssuance}
                  />
                }
                offComponent={
                  <AllocationAgreementSummary
                    status={currentStatus}
                    data={data}
                    isEarlyIssuance={reportInfo.isEarlyIssuance}
                  />
                }
              />
            )
        },
        {
          name: t('report:activityLists.notionalTransfers'),
          key: 'notionalTransfers',
          action: navigationHandlers.notionalTransfers,
          useFetch: useGetAllNotionalTransfers,
          component: (data: NotionalTransferActivityData) =>
            (data?.notionalTransfers?.length ?? 0) > 0 && (
              <TogglePanel
                label="Change log"
                disabled={
                  !(reportInfo.hasVersions || reportInfo.isSupplemental) ||
                  !wasEdited(data)
                }
                onComponent={<NotionalTransferChangelog />}
                offComponent={
                  <NotionalTransferSummary status={currentStatus} data={data} />
                }
              />
            )
        },
        {
          name: t('otherUses:summaryTitle'),
          key: 'otherUses',
          action: navigationHandlers.otherUses,
          useFetch: useGetAllOtherUses,
          component: (data: OtherUsesActivityData) =>
            (data?.otherUses?.length ?? 0) > 0 && (
              <TogglePanel
                label="Change log"
                disabled={
                  !(reportInfo.hasVersions || reportInfo.isSupplemental) ||
                  !wasEdited(data)
                }
                onComponent={<OtherUsesChangelog />}
                offComponent={
                  <OtherUsesSummary status={currentStatus} data={data} />
                }
              />
            )
        },
        {
          name: t('fuelExport:fuelExportTitle'),
          key: 'fuelExports',
          action: navigationHandlers.fuelExports,
          useFetch: useGetFuelExports,
          component: (data: FuelExportActivityData) =>
            !isArrayEmpty(data) && (
              <TogglePanel
                label="Change log"
                disabled={
                  !(reportInfo.hasVersions || reportInfo.isSupplemental) ||
                  !wasEdited(data)
                }
                onComponent={<FuelExportChangelog />}
                offComponent={
                  <FuelExportSummary status={currentStatus} data={data} />
                }
              />
            )
        }
      ] as const,
    [
      t,
      handleFileDialogOpen,
      navigationHandlers,
      complianceReportId,
      isFileDialogOpen,
      handleFileDialogClose,
      reportInfo,
      wasEdited,
      currentStatus,
      complianceReportData?.report?.organizationId
    ]
  )

  const getOverviewForActivity = useCallback(
    (activityKey: string) => {
      if (!scheduleOverview) return null
      if (!isActivityKey(activityKey)) return null

      return scheduleOverview[overviewKeyMap[activityKey]] ?? null
    },
    [scheduleOverview]
  )

  const shouldFetchActivityData = useCallback(
    (activity: { key: string }, index: number) => {
      const panelId = `panel${index}`
      const overview = getOverviewForActivity(activity.key)
      const expandedSchedule = location.state?.expandedSchedule
      const hasKnownData = (overview?.count ?? 0) > 0
      const hasFSECapability =
        activity.key === 'finalSupplyEquipments' &&
        overview?.hasChargingEquipment === true &&
        currentStatus !== COMPLIANCE_REPORT_STATUSES.ASSESSED

      if (activity.key === 'supportingDocs') {
        return expanded.includes(panelId) || hasKnownData
      }

      return (
        expanded.includes(panelId) ||
        expandedSchedule === activity.key ||
        hasKnownData ||
        hasFSECapability
      )
    },
    [
      expanded,
      currentStatus,
      getOverviewForActivity,
      location.state?.expandedSchedule
    ]
  )

  const onExpand = useCallback(
    (panel: string) => (_event: React.SyntheticEvent, isExpanded: boolean) => {
      setExpanded((prev) =>
        isExpanded ? [...prev, panel] : prev.filter((p) => p !== panel)
      )
    },
    []
  )

  // Get data for all activities to determine visibility
  const activityDataResults = activityList.map((activity, index) => {
    const result =
      activity.key === 'supportingDocs'
        ? activity.useFetch(complianceReportId, {
            enabled: shouldFetchActivityData(activity, index)
          })
        : activity.useFetch(
            complianceReportId,
            {
              changelog: reportInfo.isSupplemental
            },
            {
              enabled: shouldFetchActivityData(activity, index)
            },
            complianceReportData?.report?.organizationId
          )
    return {
      activity,
      ...result
    }
  })

  // Calculate which accordions should actually be shown based on real data
  const accordionsWithData = useMemo(() => {
    const accordionsData = new Map()
    const expandedSchedule = location.state?.expandedSchedule

    activityList.forEach((activity, index) => {
      const panelId = `panel${index}`
      const dataResult = activityDataResults[index]
      const overview = getOverviewForActivity(activity.key)

      const activityResultData = dataResult?.data
      const scheduleData =
        activity.key === 'supportingDocs'
          ? activityResultData || []
          : isRecord(activityResultData) && activity.key in activityResultData
            ? activityResultData[activity.key] || []
            : []
      const visibleCount = overview?.count ?? 0
      const hasRealData = visibleCount > 0

      // FSE is not applicable for compliance periods before 2024
      const isFSEHiddenByYear =
        activity.key === 'finalSupplyEquipments' &&
        parseInt(compliancePeriod) < LEGISLATION_TRANSITION_YEAR

      // Fuel exports are not applicable for compliance periods before 2024
      const isFuelExportHiddenByYear =
        activity.key === 'fuelExports' &&
        parseInt(compliancePeriod) < LEGISLATION_TRANSITION_YEAR

      // For FSE section: show if organization has any charging equipment,
      // not just if there's FSE linked to the current report group.
      // This ensures users can add FSE to supplemental reports even when
      // FSE was deleted and recreated after the original report.
      const hasFSECapability =
        activity.key === 'finalSupplyEquipments' &&
        overview?.hasChargingEquipment === true &&
        currentStatus !== COMPLIANCE_REPORT_STATUSES.ASSESSED

      // Show if has data OR if in editing mode OR if it was recently edited
      // OR (for FSE) if organization has charging equipment
      const shouldShow =
        !isFSEHiddenByYear &&
        !isFuelExportHiddenByYear &&
        (hasRealData ||
          hasFSECapability ||
          activity.key === 'supportingDocs' ||
          expandedSchedule === activity.key)

      accordionsData.set(panelId, {
        shouldShow,
        hasData: hasRealData || hasFSECapability,
        activity,
        data: dataResult?.data,
        isLoading:
          activity.key === 'supportingDocs'
            ? scheduleOverviewLoading || dataResult?.isLoading
            : scheduleOverviewLoading || dataResult?.isLoading,
        error: scheduleOverviewError || dataResult?.error,
        scheduleData,
        overview
      })
    })
    return accordionsData
  }, [
    activityList,
    activityDataResults,
    getOverviewForActivity,
    currentStatus,
    compliancePeriod,
    location.state?.expandedSchedule,
    scheduleOverviewError,
    scheduleOverviewLoading
  ])

  // Auto-expand panels once overview metadata is loaded
  useEffect(() => {
    if (hasAutoExpanded) return
    if (!scheduleOverviewLoading && accordionsWithData.size > 0) {
      const accordionsWithActualData: string[] = []
      const expandedSchedule = location.state?.expandedSchedule

      accordionsWithData.forEach((accordionInfo, panelId) => {
        let shouldExpand = false

        // Always expand schedules that have actual data
        if (accordionInfo.shouldShow && accordionInfo.hasData) {
          shouldExpand = true
        }

        // Additionally, if a specific schedule was recently modified, ensure it's expanded
        if (
          expandedSchedule &&
          accordionInfo.activity.key === expandedSchedule &&
          accordionInfo.shouldShow
        ) {
          shouldExpand = true
        }

        if (shouldExpand) {
          accordionsWithActualData.push(panelId)
        }
      })

      setExpanded(accordionsWithActualData)
      setHasAutoExpanded(true)
    }
  }, [
    accordionsWithData,
    hasAutoExpanded,
    location.state?.expandedSchedule,
    scheduleOverviewLoading
  ])

  // Clear the expandedSchedule state after processing to prevent re-expansion on next visit
  useEffect(() => {
    if (hasAutoExpanded && location.state?.expandedSchedule) {
      navigate(location.pathname, {
        replace: true,
        state: {
          ...location.state,
          expandedSchedule: undefined
        }
      })
    }
  }, [hasAutoExpanded, location.state, location.pathname, navigate])

  const onExpandAll = useCallback(() => {
    // Expand all visible accordions
    const allVisibleAccordions: string[] = []

    accordionsWithData.forEach((accordionInfo, panelId) => {
      if (accordionInfo.shouldShow) {
        allVisibleAccordions.push(panelId)
      }
    })

    setExpanded(allVisibleAccordions)
  }, [accordionsWithData])

  const onCollapseAll = useCallback(() => {
    setExpanded([])
  }, [])

  const accordionStyles = useMemo(
    () => ({
      '& .Mui-disabled': {
        backgroundColor: colors.light.main,
        opacity: '0.8 !important',
        '& .MuiTypography-root': {
          color: 'initial !important'
        }
      }
    }),
    []
  )

  const supportingDocsPanelId = useMemo(() => {
    const idx = activityList.findIndex((a) => a.key === 'supportingDocs')
    return idx >= 0 ? `panel${idx}` : null
  }, [activityList])

  useEffect(() => {
    if (!supportingDocsPanelId) return

    const hasDocs = (scheduleOverview?.supportingDocs?.count ?? 0) > 0

    setExpanded((prev) => {
      const isExpanded = prev.includes(supportingDocsPanelId)
      if (hasDocs === isExpanded) return prev
      return hasDocs
        ? [...prev, supportingDocsPanelId]
        : prev.filter((p) => p !== supportingDocsPanelId)
    })
  }, [scheduleOverview?.supportingDocs?.count, supportingDocsPanelId])

  return (
    <>
      <BCTypography color="primary" variant="h5" mb={2} component="div">
        {t('report:reportDetails')}
        <Link
          component="button"
          variant="body2"
          onClick={onExpandAll}
          sx={{ ml: 2, mr: 1, textDecoration: 'underline' }}
        >
          {t('report:expandAll')}
        </Link>
        |
        <Link
          component="button"
          variant="body2"
          onClick={onCollapseAll}
          sx={{ ml: 1, textDecoration: 'underline' }}
        >
          {t('report:collapseAll')}
        </Link>
      </BCTypography>

      {activityList.map((activity, index) => {
        const panelId = `panel${index}`
        const accordionInfo = accordionsWithData.get(panelId)

        if (!accordionInfo?.shouldShow) {
          return null
        }

        const { data, error, isLoading, scheduleData, overview } = accordionInfo
        const hasNoData =
          overview != null ? overview.count === 0 : isArrayEmpty(scheduleData)
        const isDisabled = !canEdit && hasNoData
        const isEdited = overview?.wasEdited ?? wasEdited(data)
        const isExpanded = expanded.includes(panelId)
        const isDataPending =
          isExpanded && !error && typeof data === 'undefined' && !hasNoData

        // Check if all records are marked as DELETE
        const allRecordsDeleted =
          overview != null
            ? overview.activeCount === 0 && overview.deletedCount > 0
            : Array.isArray(scheduleData) &&
              scheduleData.length > 0 &&
              scheduleData.every((item) => item.actionType === 'DELETE')

        const showEditIcon = shouldShowEditIcon(activity.key)
        const editAction = showEditIcon && (
          <Role
            roles={[
              roles.signing_authority,
              roles.compliance_reporting,
              roles.analyst
            ]}
          >
            <IconButton
              color="primary"
              aria-label={`${t('common:editBtn')} ${activity.name}`}
              className="small-icon"
              sx={{
                px: 2,
                flexShrink: 0,
                '&.Mui-focusVisible': {
                  outline: '2px solid',
                  outlineColor: 'primary.main',
                  outlineOffset: '2px'
                }
              }}
              onClick={(e) => {
                e.stopPropagation()
                activity.action(e)
              }}
            >
              <Edit aria-hidden="true" />
            </IconButton>
          </Role>
        )

        const accordionHeading = (
          <BCTypography
            style={{ display: 'flex', alignItems: 'center' }}
            variant="h6"
            color="primary"
            component="span"
          >
            {activity.name}&nbsp;&nbsp;
            {editAction}{' '}
            {isEdited && !allRecordsDeleted && (
              <Chip
                component="span"
                aria-label="changes were made since original report"
                icon={<NewReleasesOutlined fontSize="small" />}
                label={t('Edited')}
                size="small"
                sx={getChipStyles('edited')}
              />
            )}
            {allRecordsDeleted && (
              <Chip
                component="span"
                aria-label="all previous records deleted"
                icon={<DeleteOutline fontSize="small" />}
                label={t('Deleted')}
                size="small"
                sx={getChipStyles('deleted')}
              />
            )}
            {hasNoData && (
              <Chip
                component="span"
                aria-label="no records"
                icon={<InfoOutlined fontSize="small" />}
                label={t('Empty')}
                size="small"
                sx={getChipStyles('empty')}
              />
            )}
          </BCTypography>
        )

        return (
          <Accordion
            sx={{ ...accordionStyles, scrollMarginTop: 96 }}
            key={index}
            id={`report-section-${activity.key}`}
            expanded={isExpanded}
            onChange={onExpand(panelId)}
            disabled={Boolean(!showEditIcon && isDisabled)}
          >
            <Box
              component="span"
              id={`${panelId}-header`}
              role="group"
              aria-label={activity.name}
              aria-controls={`${panelId}-content`}
              sx={{
                position: 'relative',
                display: 'block',
                cursor: !showEditIcon && isDisabled ? 'default' : 'pointer'
              }}
              onClick={(event) => {
                if (!showEditIcon && isDisabled) return
                onExpand(panelId)(event, !isExpanded)
              }}
            >
              <Box
                component="span"
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  minHeight: 48,
                  pl: 2,
                  pr: '4rem'
                }}
              >
                {accordionHeading}
              </Box>
              <IconButton
                color="primary"
                aria-label={activity.name}
                aria-controls={`${panelId}-content`}
                aria-expanded={isExpanded}
                data-test={`${panelId}-summary`}
                disabled={Boolean(!showEditIcon && isDisabled)}
                className="small-icon"
                sx={{
                  position: 'absolute',
                  top: '50%',
                  right: 8,
                  transform: 'translateY(-50%)',
                  zIndex: 1,
                  '&.Mui-focusVisible': {
                    outline: '2px solid',
                    outlineColor: 'primary.main',
                    outlineOffset: '2px'
                  }
                }}
                onClick={(event) => {
                  event.stopPropagation()
                  onExpand(panelId)(event, !isExpanded)
                }}
              >
                <ExpandMore
                  aria-hidden="true"
                  sx={{
                    width: '2rem',
                    height: '2rem',
                    transform: isExpanded ? 'rotate(180deg)' : 'none',
                    transition: 'transform 150ms ease-in-out'
                  }}
                />
              </IconButton>
            </Box>
            <AccordionDetails>
              {allRecordsDeleted && (
                <BCAlert
                  severity="warning"
                  data-test="alert-box"
                  noFade={true}
                  dismissible={false}
                >
                  {t('report:allRecordsDeleted')}
                </BCAlert>
              )}
              {isLoading || isDataPending ? (
                <CircularProgress />
              ) : error ? (
                <BCTypography color="error">Error loading data</BCTypography>
              ) : activity.component ? (
                activity.component(data)
              ) : (
                <BCTypography>{JSON.stringify(data)}</BCTypography>
              )}
            </AccordionDetails>
          </Accordion>
        )
      })}

      <DocumentUploadDialog
        parentID={complianceReportId}
        parentType="compliance_report"
        open={isFileDialogOpen}
        close={handleFileDialogClose}
      />
    </>
  )
}

export default ReportDetails
