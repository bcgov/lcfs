import { useCallback, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate, useParams } from 'react-router-dom'
import Box from '@mui/material/Box'
import List from '@mui/material/List'
import BCTypography from '@/components/BCTypography'
import { apiRoutes } from '@/constants/routes'
import { ROUTES } from '@/routes/routes'
import '@mui/material/Chip'
import '@mui/material/styles'
import '@/themes/base/colors'
import DocumentUploadDialog from '@/components/Documents/DocumentUploadDialog'
import { COMPLIANCE_REPORT_STATUSES } from '@/constants/statuses'
import BCButton from '@/components/BCButton/index'
import { useApiService } from '@/services/useApiService'
import FileDownload from '@mui/icons-material/FileDownload'
import { StyledChip } from '@/components/StyledChip'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { getQuarterDateRange } from '@/utils/dateQuarterUtils'
import { dateToLongString } from '@/utils/formatters'
import { LEGISLATION_TRANSITION_YEAR } from '@/constants/common'
import { canAccessApplicationRoute } from '@/routes/routeAccess'

interface ActivityLinksListProps {
  currentStatus?: string
  isQuarterlyReport?: boolean
  reportQuarter?: string | number | null
}

interface ActivityLink {
  name: string
  label: string
  enableForQuarterly: boolean
  action: () => void
}

export const ActivityLinksList = ({
  currentStatus,
  isQuarterlyReport,
  reportQuarter
}: ActivityLinksListProps) => {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const apiService = useApiService()
  const { compliancePeriod, complianceReportId } = useParams()
  const { data: currentUser } = useCurrentUser()

  const [isOpen, setIsOpen] = useState(false)

  const createActivity = useCallback(
    (
      nameKey: string,
      labelKey: string,
      route: string,
      enableForQuarterly: boolean
    ): ActivityLink => ({
      name: t(nameKey),
      label: t(labelKey),
      enableForQuarterly,
      action: () => {
        navigate(
          route
            .replace(':compliancePeriod', String(compliancePeriod))
            .replace(':complianceReportId', String(complianceReportId))
        )
      }
    }),
    [t, navigate, compliancePeriod, complianceReportId]
  )

  const [isDownloading, setIsDownloading] = useState(false)
  const onDownloadReport = async () => {
    setIsDownloading(true)
    try {
      const endpoint = apiRoutes.exportComplianceReport.replace(
        ':reportID',
        String(complianceReportId)
      )
      await apiService.download({ url: endpoint })
    } finally {
      setIsDownloading(false)
    }
  }

  const primaryList = useMemo(
    () => [
      createActivity(
        'report:activityLists.supplyOfFuel',
        'report:activityLabels.supplyOfFuel',
        ROUTES.REPORTS.ADD.SUPPLY_OF_FUEL,
        true
      ),
      createActivity(
        'report:activityLists.notionalTransfers',
        'report:activityLabels.notionalTransfers',
        ROUTES.REPORTS.ADD.NOTIONAL_TRANSFERS,
        true
      ),
      createActivity(
        'report:activityLists.fuelsOtherUse',
        'report:activityLabels.fuelsOtherUse',
        ROUTES.REPORTS.ADD.OTHER_USE_FUELS,
        false
      ),
      ...(parseInt(String(compliancePeriod)) >= LEGISLATION_TRANSITION_YEAR
        ? [
            createActivity(
              'report:activityLists.exportFuels',
              'report:activityLabels.exportFuels',
              ROUTES.REPORTS.ADD.FUEL_EXPORTS,
              false
            )
          ]
        : [])
    ],
    [createActivity, compliancePeriod]
  )

  const secondaryList = useMemo(
    () => [
      ...(parseInt(String(compliancePeriod)) >= LEGISLATION_TRANSITION_YEAR &&
      currentUser &&
      canAccessApplicationRoute(ROUTES.REPORTS.CHARGING_SITE.INDEX, currentUser)
        ? [
            createActivity(
              'report:activityLists.finalSupplyEquipment',
              'report:activityLabels.finalSupplyEquipment',
              ROUTES.REPORTS.CHARGING_SITE.INDEX,
              true
            )
          ]
        : []),
      createActivity(
        'report:activityLists.allocationAgreements',
        'report:activityLabels.allocationAgreements',
        ROUTES.REPORTS.ADD.ALLOCATION_AGREEMENTS,
        true
      ),
      {
        name: t('report:activityLists.uploadDocuments'),
        label: t('report:activityLabels.uploadDocuments'),
        action: () => {
          setIsOpen(true)
        },
        enableForQuarterly: true
      }
    ],
    [createActivity, compliancePeriod, currentUser, t]
  )

  const quarterAsStr = `Q${reportQuarter}`
  const dateRange = getQuarterDateRange(quarterAsStr, String(compliancePeriod))

  return (
    <>
      {isQuarterlyReport && (
        <BCTypography variant="body4" color="text" component="p" sx={{ mb: 2 }}>
          Did{' '}
          <span style={{ fontWeight: 'bold' }}>
            {currentUser?.organization?.name}
          </span>{' '}
          engage in any of the following activities between{' '}
          {dateToLongString(dateRange.from)} and{' '}
          {dateToLongString(dateRange.to)}?
        </BCTypography>
      )}
      <BCTypography
        variant="body4"
        color="text"
        component="div"
        fontWeight="bold"
      >
        {t('report:activityLinksList')}:
      </BCTypography>
      <List
        data-test="schedule-list"
        component="div"
        sx={{ maxWidth: '100%', listStyleType: 'disc' }}
      >
        {primaryList
          .filter((activity) => {
            if (!isQuarterlyReport) return true
            return activity.enableForQuarterly
          })
          .map((activity) => (
            <Box
              sx={{ cursor: 'pointer' }}
              component="a"
              key={activity.name}
              alignItems="flex-start"
              onClick={activity.action}
              data-test={activity.label}
            >
              <BCTypography
                variant="subtitle2"
                color="link"
                sx={{
                  textDecoration: 'underline',
                  '&:hover': { color: 'info.main' }
                }}
              >
                <StyledChip color="primary" label={activity.label} />
                {activity.name}
              </BCTypography>
            </Box>
          ))}
      </List>
      <BCTypography
        variant="body4"
        fontWeight="bold"
        color="text"
        component="div"
      >
        {t('report:activitySecondList')}:
      </BCTypography>
      <List
        data-test="schedule-list"
        component="div"
        sx={{ maxWidth: '100%', listStyleType: 'disc' }}
      >
        {secondaryList
          .filter((activity) => {
            if (!isQuarterlyReport) return true
            return activity.enableForQuarterly
          })
          .map((activity) => (
            <Box
              sx={{ cursor: 'pointer' }}
              component="a"
              key={activity.name}
              alignItems="flex-start"
              onClick={activity.action}
              data-test={activity.label}
            >
              <BCTypography
                variant="subtitle2"
                color="link"
                sx={{
                  textDecoration: 'underline',
                  '&:hover': { color: 'info.main' }
                }}
              >
                <StyledChip color="primary" label={activity.label} />
                {activity.name}
              </BCTypography>
            </Box>
          ))}
      </List>
      {currentStatus === COMPLIANCE_REPORT_STATUSES.DRAFT && (
        <Box sx={{ display: 'flex', alignItems: 'center', mt: 2 }}>
          <BCButton
            data-test="download-report"
            size="small"
            className="svg-icon-button"
            variant="outlined"
            color="primary"
            onClick={onDownloadReport}
            startIcon={<FileDownload />}
            sx={{ mr: 2 }}
            isLoading={isDownloading}
            disabled={isDownloading}
          >
            {t('report:downloadExcel')}
          </BCButton>
          {!isDownloading && (
            <BCTypography
              variant="subtitle2"
              color="link"
              onClick={onDownloadReport}
              sx={{
                cursor: 'pointer',
                textDecoration: 'underline',
                '&:hover': { color: 'info.main' }
              }}
            >
              {t('report:activityLists.downloadExcel')}
            </BCTypography>
          )}
        </Box>
      )}
      <DocumentUploadDialog
        parentID={String(complianceReportId)}
        parentType="compliance_report"
        open={isOpen}
        close={() => {
          setIsOpen(false)
        }}
      />
    </>
  )
}
