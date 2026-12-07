import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import BCWidgetCard from '@/components/BCWidgetCard/BCWidgetCard'
import Loading from '@/components/Loading'
import { Role } from '@/components/Role'
import { FEATURE_FLAGS, isFeatureEnabled } from '@/constants/config'
import { roles } from '@/constants/roles'
import { apiRoutes } from '@/constants/routes'
import { COMPLIANCE_REPORT_STATUSES } from '@/constants/statuses'
import { useCreateSupplementalReport } from '@/hooks/useComplianceReports'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useOrganizationSnapshot } from '@/hooks/useOrganizationSnapshot.js'
import { useReportOpenings } from '@/hooks/useReportOpenings'
import { useApiService } from '@/services/useApiService.js'
import { buildPath, ROUTES } from '@/routes/routes.js'
import { HistoryCard } from '@/views/ComplianceReports/components/HistoryCard.tsx'
import { OrganizationAddress } from '@/views/ComplianceReports/components/OrganizationAddress.tsx'
import Assignment from '@mui/icons-material/Assignment'
import FileDownload from '@mui/icons-material/FileDownload'
import PictureAsPdf from '@mui/icons-material/PictureAsPdf'
import Stack from '@mui/material/Stack'
import Box from '@mui/material/Box'
import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useNavigate } from 'react-router-dom'
import type { ComplianceReport } from '@/stores/useComplianceReportStore'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'

interface AssessmentModalData {
  primaryButtonAction: () => void
  primaryButtonText: string
  primaryButtonLoading?: boolean
  secondaryButtonText: string
  secondaryButtonAction: () => void
  title: string
  content: string
}

interface AssessmentCardProps {
  reportData: ComplianceReport
  orgData?: {
    organizationId?: number | string
    name?: string
    hasRepresentativeAgreement?: boolean
    representativeOrganizationName?: string | null
  } | null
  hasSupplemental?: boolean
  isGovernmentUser: boolean
  currentStatus: string
  complianceReportId: number | string
  alertRef?: { current: FloatingAlertHandle | null } | null
  chain?: ComplianceReport['chain']
  setModalData: (data: AssessmentModalData | null) => void
  hasGovernmentReassessmentInProgress?: boolean
  compliancePeriodYear?: string | number
}

export const AssessmentCard = ({
  reportData,
  orgData,
  hasSupplemental,
  isGovernmentUser,
  currentStatus,
  complianceReportId,
  alertRef,
  chain,
  setModalData,
  hasGovernmentReassessmentInProgress,
  compliancePeriodYear
}: AssessmentCardProps) => {
  const { t } = useTranslation(['report', 'org', 'common'])
  const navigate = useNavigate()
  const apiService = useApiService()
  const { hasRoles } = useCurrentUser()

  const [isEditing, setIsEditing] = useState(false)

  const onEdit = () => {
    setIsEditing(true)
  }

  const { data: snapshotData, isLoading: snapshotLoading } =
    useOrganizationSnapshot(complianceReportId)

  const { data: reportOpenings } = useReportOpenings({
    enabled: !isGovernmentUser
  })

  const [isDownloading, setIsDownloading] = useState(false)
  const [isDownloadingPdf, setIsDownloadingPdf] = useState(false)
  const downloadFrom = async (
    route: string,
    setLoading: (loading: boolean) => void
  ) => {
    setLoading(true)
    try {
      const endpoint = route.replace(':reportID', String(complianceReportId))
      await apiService.download({ url: endpoint })
    } finally {
      setLoading(false)
    }
  }
  const onDownloadReport = () =>
    downloadFrom(apiRoutes.exportComplianceReport, setIsDownloading)
  const onDownloadSummaryPdf = () =>
    downloadFrom(
      apiRoutes.exportComplianceReportSummaryPdf,
      setIsDownloadingPdf
    )

  const { mutate: createSupplementalReport, isPending: isLoading } =
    useCreateSupplementalReport(complianceReportId, {
      onSuccess: (data) => {
        setModalData(null)

        // Navigate to the new report's page
        const newReportId = data.data.complianceReportId
        const compliancePeriodYear = data.data.compliancePeriod.description

        navigate(`/compliance-reporting/${compliancePeriodYear}/${newReportId}`)

        // Use alertRef to display the success message
        alertRef?.current?.triggerAlert({
          message: t('report:supplementalCreated'),
          severity: 'success'
        })
      },
      onError: (error) => {
        setModalData(null)

        alertRef?.current?.triggerAlert({
          message: error.message,
          severity: 'error'
        })
      }
    })

  const handleCreateSupplementalClick = () => {
    setModalData({
      primaryButtonAction: () => {
        createSupplementalReport()
      },
      primaryButtonText: t('report:createSupplementalRptBtn'),
      primaryButtonLoading: isLoading,
      secondaryButtonText: t('common:cancelBtn'),
      secondaryButtonAction: () => setModalData(null),
      title: t('report:createSupplementalRptBtn'),
      content: t('report:createBceidSupplementalConfirmText')
    })
  }

  const filteredChain = useMemo(() => {
    return chain?.filter(
      (report) => report.history && report.history.length > 0
    )
  }, [chain])

  const isAddressEditable = useMemo(() => {
    return (
      !isEditing &&
      (currentStatus === COMPLIANCE_REPORT_STATUSES.DRAFT ||
        (hasRoles(roles.analyst) &&
          currentStatus === COMPLIANCE_REPORT_STATUSES.SUBMITTED))
    )
  }, [isEditing, currentStatus, hasRoles])

  const derivedCompliancePeriod = useMemo(() => {
    if (compliancePeriodYear) {
      return compliancePeriodYear
    }
    return reportData?.report?.compliancePeriod?.description ?? ''
  }, [compliancePeriodYear, reportData])

  const compliancePeriodNumber = useMemo(() => {
    if (!derivedCompliancePeriod) {
      return NaN
    }
    if (typeof derivedCompliancePeriod === 'number') {
      return derivedCompliancePeriod
    }
    return parseInt(derivedCompliancePeriod, 10)
  }, [derivedCompliancePeriod])

  // Per-year IDIR configuration (Report openings) for this report's year, if the
  // year is one the administrator can configure at all.
  const yearConfig = useMemo(() => {
    if (
      !Array.isArray(reportOpenings) ||
      Number.isNaN(compliancePeriodNumber)
    ) {
      return null
    }
    return (
      reportOpenings.find(
        (opening) => opening.complianceYear === compliancePeriodNumber
      ) ?? null
    )
  }, [reportOpenings, compliancePeriodNumber])

  // The per-year IDIR configuration is authoritative wherever it exists, so an
  // administrator enabling "Create supplemental" for 2023 or earlier makes the
  // button available for that year (#4691). The legacy lock flag predates that
  // toggle and would otherwise override it; it now only guards years with no
  // configuration row (compliance periods outside the configurable range), which
  // an administrator has no way to open up.
  const isLegacySupplementalRestricted =
    !isGovernmentUser &&
    isFeatureEnabled(FEATURE_FLAGS.LEGACY_SUPPLEMENTAL_LOCK) &&
    !Number.isNaN(compliancePeriodNumber) &&
    compliancePeriodNumber <= 2023 &&
    !yearConfig

  // Show/hide Create Supplemental button for BCeID by IDIR config per year.
  const isCreateSupplementalAllowedForYear = yearConfig
    ? yearConfig.createSupplementalEnabled !== false
    : true

  return (
    <BCWidgetCard
      component="div"
      style={{ height: 'fit-content', flexGrow: 1 }}
      title={
        currentStatus === COMPLIANCE_REPORT_STATUSES.ASSESSED ||
        currentStatus === COMPLIANCE_REPORT_STATUSES.EXEMPTED ||
        isGovernmentUser ||
        hasSupplemental
          ? t('report:assessment')
          : t('report:orgDetails')
      }
      editButton={
        (isAddressEditable && {
          onClick: onEdit,
          text: 'Edit',
          id: 'edit'
        }) ||
        null
      }
      content={
        <>
          <Stack direction="column" spacing={0.5}>
            <BCTypography variant="h6" color="primary">
              {isGovernmentUser && orgData?.organizationId ? (
                <BCTypography
                  component={Link}
                  variant="h6"
                  color="primary"
                  to={buildPath(ROUTES.ORGANIZATIONS.VIEW, {
                    orgID: orgData.organizationId
                  })}
                  sx={{ textDecoration: 'underline' }}
                >
                  {orgData?.name}
                </BCTypography>
              ) : (
                orgData?.name
              )}{' '}
              {snapshotData?.isEdited && t('report:addressEdited')}
            </BCTypography>
            {snapshotLoading && <Loading />}
            {!snapshotLoading && (
              <OrganizationAddress
                snapshotData={snapshotData}
                complianceReportId={complianceReportId}
                isEditing={isEditing}
                setIsEditing={setIsEditing}
                isGovernmentUser={isGovernmentUser}
                orgID={orgData?.organizationId}
                reportID={complianceReportId}
              />
            )}
            {/* {!snapshotLoading && !isEditing && orgData && (
              <Box data-test="report-representative-agreement" sx={{ pt: 1 }}>
                <BCTypography variant="body4" component="div">
                  <strong>{t('org:representativeAgreementLabel')}:</strong>{' '}
                  {orgData.hasRepresentativeAgreement
                    ? t('common:yes')
                    : t('common:no')}
                </BCTypography>
                <BCTypography variant="body4" component="div">
                  <strong>{t('org:reportingRepresentativeLabel')}:</strong>{' '}
                  {(orgData.hasRepresentativeAgreement &&
                    orgData.representativeOrganizationName) ||
                    t('org:notApplicable')}
                </BCTypography>
              </Box>
            )} */}
            {filteredChain &&
              filteredChain.length > 0 &&
              currentStatus !== COMPLIANCE_REPORT_STATUSES.DRAFT && (
                <>
                  <BCTypography
                    sx={{ paddingTop: '16px' }}
                    component="div"
                    variant="h6"
                    color="primary"
                  >
                    {t('report:reportHistory')}
                  </BCTypography>
                  {filteredChain?.map((report, index) => {
                    const assessmentStatement = filteredChain.find(
                      (r) =>
                        r?.assessmentStatement !== null &&
                        r?.assessmentStatement !== undefined
                    )?.assessmentStatement

                    // Hide assessment statement for supplemental reports (version > 0) for IDIR users
                    const shouldShowAssessment =
                      index === 0 &&
                      assessmentStatement &&
                      !(isGovernmentUser && report.version > 0)

                    return (
                      <HistoryCard
                        defaultExpanded={index === 0}
                        key={report.version}
                        report={report}
                        assessedMessage={
                          shouldShowAssessment ? assessmentStatement : false
                        }
                        reportVersion={report.version}
                        currentStatus={currentStatus}
                      />
                    )
                  })}
                </>
              )}
            <Role roles={[roles.supplier]}>
              {isFeatureEnabled(FEATURE_FLAGS.SUPPLEMENTAL_REPORTING) &&
                currentStatus === COMPLIANCE_REPORT_STATUSES.ASSESSED && (
                  <BCTypography
                    sx={{ paddingTop: '16px' }}
                    component="div"
                    variant="body4"
                  >
                    {t('report:supplementalWarning')}
                  </BCTypography>
                )}
            </Role>
            {currentStatus !== COMPLIANCE_REPORT_STATUSES.DRAFT && (
              <Box display={'flex'} gap={2}>
                <Role roles={[roles.supplier]}>
                  {isFeatureEnabled(FEATURE_FLAGS.SUPPLEMENTAL_REPORTING) &&
                    currentStatus === COMPLIANCE_REPORT_STATUSES.ASSESSED &&
                    !hasGovernmentReassessmentInProgress &&
                    !isLegacySupplementalRestricted &&
                    isCreateSupplementalAllowedForYear && (
                      <Box>
                        <BCButton
                          data-test="create-supplemental"
                          size="small"
                          variant="contained"
                          color="primary"
                          onClick={handleCreateSupplementalClick}
                          startIcon={
                            <Assignment
                              sx={{
                                width: '1rem',
                                height: '1rem'
                              }}
                            />
                          }
                          sx={{ mt: 3 }}
                          disabled={isLoading}
                        >
                          {t('report:createSupplementalRptBtn')}
                        </BCButton>
                      </Box>
                    )}
                </Role>
                <BCButton
                  data-test="download-report"
                  size="small"
                  className="svg-icon-button"
                  variant="outlined"
                  color="primary"
                  onClick={onDownloadReport}
                  startIcon={<FileDownload />}
                  sx={{ mt: 3 }}
                  loading={isDownloading}
                  disabled={isDownloading}
                >
                  {t('report:downloadExcel')}
                </BCButton>
                <BCButton
                  data-test="download-summary-pdf"
                  size="small"
                  className="svg-icon-button"
                  variant="outlined"
                  color="primary"
                  onClick={onDownloadSummaryPdf}
                  startIcon={<PictureAsPdf />}
                  sx={{ mt: 3 }}
                  loading={isDownloadingPdf}
                  disabled={isDownloadingPdf}
                >
                  {t('report:downloadPdfSummary')}
                </BCButton>
              </Box>
            )}
          </Stack>
        </>
      }
    />
  )
}
