import BCAlert, { FloatingAlert } from '@/components/BCAlert'
import BCBox from '@/components/BCBox'
import BCButton from '@/components/BCButton'
import BCModal from '@/components/BCModal'
import type { ModalData } from '@/components/BCModal'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import BCTypography from '@/components/BCTypography'
import Comments from '@/components/Comments'
import Loading from '@/components/Loading'
import { Role } from '@/components/Role'
import { govRoles, roles, formatDelegatedRoleLabel } from '@/constants/roles'
import { COMPLIANCE_REPORT_STATUSES } from '@/constants/statuses'
import {
  useComplianceReportYearNavigation,
  useDeleteComplianceReport,
  useUpdateComplianceReport,
  useCreateSupplementalReport,
  useCreateAnalystAdjustment,
  useCreateIdirSupplementalReport
} from '@/hooks/useComplianceReports'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useForm } from 'react-hook-form'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import ComplianceReportSummary from './components/ComplianceReportSummary'
import ReportDetails from './components/ReportDetails'
import { AnalystReviewSummary } from './components/AnalystReviewSummary/index'
import { ComplianceReportPageNav } from './components/ComplianceReportPageNav'

import { buttonClusterConfigFn } from './buttonConfigs'
import { ActivityListCard } from './components/ActivityListCard'
import { AssessmentCard } from './components/AssessmentCard'
import { AssessmentRecommendation } from '@/views/ComplianceReports/components/AssessmentRecommendation.tsx'
import { AssessmentStatement } from '@/views/ComplianceReports/components/AssessmentStatement.tsx'
import { useOrganization } from '@/hooks/useOrganization.js'
import { useTranslation } from 'react-i18next'
import { useCurrentUser } from '@/hooks/useCurrentUser.js'
import Fab from '@mui/material/Fab'
import Stack from '@mui/material/Stack'
import Tooltip from '@mui/material/Tooltip'
import Box from '@mui/material/Box'
import '@mui/material/Divider'
import { Introduction } from '@/views/ComplianceReports/components/Introduction.tsx'
import { ReportYearNavigator } from '@/views/ComplianceReports/components/ReportYearNavigator.tsx'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import colors from '@/themes/base/colors'
import ROUTES from '@/routes/routes.js'
import KeyboardArrowDown from '@mui/icons-material/KeyboardArrowDown'
import KeyboardArrowUp from '@mui/icons-material/KeyboardArrowUp'
import { FILTER_KEYS, REPORT_SCHEDULES } from '@/constants/common'
import { FEATURE_FLAGS, isFeatureEnabled } from '@/constants/config'
import '@/utils/grid/cellEditables'
import ComplianceReportEarlyIssuanceSummary from '@/views/ComplianceReports/components/ComplianceReportEarlyIssuanceSummary.tsx'
import { DateTime } from 'luxon'
import useComplianceReportStore from '@/stores/useComplianceReportStore'
import { useQueryClient } from '@tanstack/react-query'
import type { ButtonContext } from './buttonConfigs'

const iconStyle = {
  width: '2rem',
  height: '2rem',
  color: colors.white.main
}

interface EditViewComplianceReportProps {
  isError?: boolean
  error?: unknown
}

interface ApiError {
  message?: unknown
  response?: {
    status?: number
    data?: { detail?: unknown }
  }
}

const isApiError = (error: unknown): error is Error & ApiError =>
  typeof error === 'object' && error !== null && 'response' in error

// The backend explains a refused action in response.data.detail. Validation
// errors (422) put a list there instead, so fall back to the axios message.
const getErrorMessage = (error: unknown) => {
  const detail = isApiError(error) ? error.response?.data?.detail : undefined
  if (typeof detail === 'string' && detail) return detail
  if (error instanceof Error) return error.message
  return isApiError(error) && typeof error.message === 'string'
    ? error.message
    : ''
}

const getApiErrorDetail = (error: unknown) => {
  const detail = isApiError(error) ? error.response?.data?.detail : undefined
  return typeof detail === 'string' ? detail : ''
}

export const EditViewComplianceReport = ({
  isError = false,
  error
}: EditViewComplianceReportProps) => {
  const { t } = useTranslation(['common', 'report'])
  const location = useLocation()
  const [modalData, setModalData] = useState<ModalData | null>(null)
  const [isDeleted, setIsDeleted] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)
  const [, setHasEligibleRenewableFuel] = useState(false)

  const [isSigningAuthorityDeclared, setIsSigningAuthorityDeclared] =
    useState(false)
  const alertRef = useRef<FloatingAlertHandle | null>(null)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const isDeterministicReportSummaryEnabled = isFeatureEnabled(
    FEATURE_FLAGS.DETERMINISTIC_REPORT_SUMMARY
  )

  // Store if we've already shown an alert for this location state to prevent duplicates
  const [hasProcessedLocationAlert, setHasProcessedLocationAlert] =
    useState(false)

  const { compliancePeriod, complianceReportId } = useParams()

  const { data: yearNavigation, isLoading: isYearNavigationLoading } =
    useComplianceReportYearNavigation(complianceReportId, {
      enabled: !!complianceReportId && !isDeleted && !isDeleting
    })

  // Get report data from store
  const reportData = useComplianceReportStore((state) =>
    state.getCachedReport(complianceReportId ?? '')
  )!

  // Use the actual compliance period from the report data, not the URL parameter
  // This prevents URL manipulation from showing incorrect year in the UI
  const reportCompliancePeriod =
    reportData?.report?.compliancePeriod?.description || compliancePeriod || ''

  const [isScrollingUp, setIsScrollingUp] = useState(false)
  const [lastScrollTop, setLastScrollTop] = useState(0)

  const scrollToTopOrBottom = () => {
    if (isScrollingUp) {
      window.scrollTo({
        top: 0,
        behavior: 'smooth'
      })
    } else {
      window.scrollTo({
        top: document.documentElement.scrollHeight,
        behavior: 'smooth'
      })
    }
  }

  const handleScroll = useCallback(() => {
    const scrollTop = window.scrollY || document.documentElement.scrollTop
    const scrollPosition = window.scrollY + window.innerHeight
    const documentHeight = document.documentElement.scrollHeight
    if (scrollTop === 0) {
      setIsScrollingUp(false)
    } else if (scrollPosition >= documentHeight - 10) {
      setIsScrollingUp(true)
    } else {
      setIsScrollingUp(scrollTop < lastScrollTop || scrollTop === 0)
    }
    setLastScrollTop(scrollTop)
  }, [lastScrollTop])

  useEffect(() => {
    window.addEventListener('scroll', handleScroll)
    return () => window.removeEventListener('scroll', handleScroll)
  }, [handleScroll])

  // Get current user data - with conditional fetching
  const {
    data: currentUser,
    isLoading: isCurrentUserLoading,
    hasRoles,
    hasAnyRole
  } = useCurrentUser()

  const isGovernmentUser = currentUser?.isGovernmentUser
  const isIdirUser =
    isGovernmentUser && !currentUser?.organization?.organizationId
  const isAdminRole = hasRoles(roles.administrator)
  const currentStatus = reportData?.report?.currentStatus?.status ?? ''
  const canEdit =
    (currentStatus === COMPLIANCE_REPORT_STATUSES.DRAFT &&
      hasAnyRole(roles.compliance_reporting, roles.signing_authority)) ||
    (currentStatus === COMPLIANCE_REPORT_STATUSES.ANALYST_ADJUSTMENT &&
      hasRoles(roles.analyst))

  // The 30-day submission warning only encourages the *initial* submission of
  // a supplemental report. Once it has been submitted for the first time the
  // warning is permanently retired: returning it to Draft for analyst-requested
  // revisions (any number of return/resubmit cycles) must not re-trigger it
  // (#4630). A prior Submitted entry in the report's history is the signal.
  const hasBeenSubmitted = useMemo(
    () =>
      (reportData?.report?.history ?? []).some(
        (h) => h.status?.status === COMPLIANCE_REPORT_STATUSES.SUBMITTED
      ),
    [reportData?.report?.history]
  )

  const supplierSupplementalInfo = useMemo(() => {
    // The 30-day notice applies to supplementals the supplier is expected to
    // submit: their own ("Supplier Supplemental") and analyst-requested ones
    // ("Government Initiated", created by the ministry for the supplier to
    // edit). "Government Reassessment" (analyst adjustment) is excluded — the
    // government does that work, not the supplier.
    const supplementalInitiator = reportData?.report?.supplementalInitiator
    const isSupplierSubmittableSupplemental =
      typeof supplementalInitiator === 'string' &&
      ['Supplier Supplemental', 'Government Initiated'].includes(
        supplementalInitiator
      )
    const isDraftStatus = currentStatus === COMPLIANCE_REPORT_STATUSES.DRAFT
    if (
      isGovernmentUser ||
      !isDraftStatus ||
      !reportData?.report ||
      !isSupplierSubmittableSupplemental ||
      hasBeenSubmitted
    ) {
      return {
        isSupplementalExpiring: false,
        submissionDeadline: null,
        daysRemaining: null,
        warningText: ''
      }
    }

    // The 30-day clock runs from the supplemental's *creation*, per both the
    // notice text ("30 days from the date of creation") and #4630 — not its
    // last edit. The detail payload carries no report-level create date, but a
    // Draft history record is written when the supplemental is created, so the
    // earliest history entry's createDate is its creation date.
    const creationDate = (reportData?.report?.history ?? [])
      .map((h) => h.createDate)
      .filter((date): date is string => Boolean(date))
      .reduce<string | null>(
        (earliest, d) =>
          !earliest ||
          DateTime.fromISO(d).valueOf() < DateTime.fromISO(earliest).valueOf()
            ? d
            : earliest,
        null
      )

    const shouldShowAlert =
      isSupplierSubmittableSupplemental &&
      isDraftStatus &&
      !!creationDate &&
      !isGovernmentUser

    let submissionDeadline = null
    let daysRemaining = null
    let warningText = ''

    if (shouldShowAlert) {
      submissionDeadline = DateTime.fromISO(creationDate).plus({ days: 30 })
      daysRemaining = Math.ceil(submissionDeadline.diffNow('days').days)
      warningText = t('report:supplementalExpiryWarningText', {
        deadlineDate: submissionDeadline.toLocaleString(DateTime.DATE_FULL)
      })
    }

    return {
      isSupplementalExpiring: shouldShowAlert,
      submissionDeadline,
      daysRemaining,
      warningText
    }
  }, [reportData, currentStatus, isGovernmentUser, hasBeenSubmitted, t])

  const { data: orgData, isLoading } = useOrganization(
    reportData?.report?.organizationId,
    {
      enabled: !isDeleted && !isDeleting && !!reportData?.report?.organizationId
    }
  )

  const qReport = useMemo(() => {
    // Don't calculate if report is being deleted
    if (isDeleted || isDeleting || !reportData) {
      return { quarter: null, isQuarterly: false }
    }

    const isQuarterly =
      reportData?.report?.reportingFrequency === REPORT_SCHEDULES.QUARTERLY
    let quarter = null

    if (isQuarterly) {
      const isDraft = currentStatus === COMPLIANCE_REPORT_STATUSES.DRAFT
      const now = new Date()
      const submittedHistory = (reportData?.report?.history ?? [])
        .filter(
          (h) =>
            h.status.status === COMPLIANCE_REPORT_STATUSES.SUBMITTED &&
            !h.isReturn
        )
        .sort(
          (a, b) =>
            new Date(b.createDate).getTime() - new Date(a.createDate).getTime()
        )[0]
      const createDateFromHistory = submittedHistory?.createDate
      const updateDate = reportData?.report?.updateDate

      const submittedDate = createDateFromHistory
        ? new Date(createDateFromHistory)
        : updateDate
          ? new Date(updateDate)
          : now

      // Get month (0-11) and calculate quarter based on Early Issuance schedule
      const month = submittedDate.getMonth()
      const submittedYear = submittedDate.getFullYear()
      const currentYear = now.getFullYear()
      if (
        (isDraft && currentYear > parseInt(String(reportCompliancePeriod))) ||
        submittedYear > parseInt(String(reportCompliancePeriod))
      ) {
        // If we're past the compliance period year, it's always Q4 (year-end)
        quarter = 4
      } else if (month >= 2 && month <= 5) {
        quarter = 1 // Mar-Jun: Q1
      } else if (month >= 6 && month <= 8) {
        quarter = 2 // Jul-Sep: Q2
      } else if (month >= 9 && month <= 11) {
        quarter = 3 // Oct-Dec: Q3
      } else {
        quarter = 4 // Jan-Feb: Q4
      }
    }

    return {
      quarter,
      isQuarterly
    }
  }, [reportData, currentStatus, reportCompliancePeriod, isDeleted, isDeleting])

  // Derive hasDraftSupplemental state
  const [hasDraftSupplemental, setHasDraftSupplemental] = useState(false)
  useEffect(() => {
    if (reportData && !isDeleted && !isDeleting) {
      // Simply use the isNewest flag from the backend
      // If isNewest is false, there's a newer version (which would be a draft)
      setHasDraftSupplemental(!reportData.isNewest)
    } else {
      setHasDraftSupplemental(false)
    }
  }, [reportData, isDeleted, isDeleting])

  const { mutate: updateComplianceReport } = useUpdateComplianceReport(
    complianceReportId,
    {
      onSuccess: (response) => {
        setModalData(null)
        const updatedStatus = JSON.parse(response.config.data)?.status

        // If Director is acting as another role, stay on the report page and show alert
        if (
          hasRoles(roles.director) &&
          updatedStatus !== COMPLIANCE_REPORT_STATUSES.RETURN_TO_SUPPLIER
        ) {
          // Invalidate queries to refresh the report data. Cache key is
          // kebab-case (`compliance-report`); the previous camelCase key
          // here was a silent no-op, leaving stale data on the page.
          queryClient.invalidateQueries({ queryKey: ['compliance-reports'] })
          queryClient.invalidateQueries({
            queryKey: ['compliance-report', complianceReportId]
          })
          queryClient.invalidateQueries({
            queryKey: ['compliance-report-summary', complianceReportId]
          })

          // Show success alert on the current page
          alertRef.current?.triggerAlert({
            message: t('report:savedSuccessText', {
              status: updatedStatus.toLowerCase().replace('return', 'returned')
            }),
            severity: 'success'
          })
        } else {
          // Return to the list when the updated report is no longer visible
          // Clear Filters before navigating to ensure they can see the report
          sessionStorage.setItem(FILTER_KEYS.COMPLIANCE_REPORT_GRID, '{}')

          navigate(ROUTES.REPORTS.LIST, {
            state: {
              message: t('report:savedSuccessText', {
                status: updatedStatus
                  .toLowerCase()
                  .replace('return', 'returned')
              }),
              severity: 'success'
            }
          })
        }
      },
      onError: (error) => {
        setModalData(null)

        // 409 from the backend means the report has already advanced
        // (e.g. another tab / a previous click already submitted it). Treat
        // it as a success-ish state: refresh caches and navigate the user
        // to the list so they see the actual current state instead of a
        // confusing "error" toast that pushes them to retry.
        if (isApiError(error) && error.response?.status === 409) {
          queryClient.invalidateQueries({ queryKey: ['compliance-reports'] })
          queryClient.invalidateQueries({
            queryKey: ['compliance-report', complianceReportId]
          })
          queryClient.invalidateQueries({
            queryKey: ['compliance-report-summary', complianceReportId]
          })

          if (!hasRoles(roles.director)) {
            sessionStorage.setItem(FILTER_KEYS.COMPLIANCE_REPORT_GRID, '{}')
            navigate(ROUTES.REPORTS.LIST, {
              state: {
                message:
                  getApiErrorDetail(error) || t('report:alreadyAdvancedText'),
                severity: 'info'
              }
            })
            return
          }

          alertRef.current?.triggerAlert({
            message:
              getApiErrorDetail(error) || t('report:alreadyAdvancedText'),
            severity: 'info'
          })
          return
        }

        alertRef.current?.triggerAlert({
          message: getErrorMessage(error),
          severity: 'error'
        })
      }
    }
  )

  const { mutate: deleteComplianceReport } = useDeleteComplianceReport(
    currentUser?.organization?.organizationId,
    complianceReportId,
    {
      onMutate: () => {
        setIsDeleting(true)
        setIsDeleted(true)
      },
      onSuccess: () => {
        setModalData(null)

        // Clean up React Query cache
        queryClient.removeQueries({
          queryKey: ['complianceReport', complianceReportId]
        })
        queryClient.removeQueries({
          queryKey: ['organization', reportData?.report?.organizationId]
        })

        // Navigate to list page
        navigate(ROUTES.REPORTS.LIST, {
          state: {
            message: t('report:reportDeleteSuccessText'),
            severity: 'success'
          },
          replace: true
        })
      },
      onError: (error) => {
        // Reset states on error
        setIsDeleting(false)
        setIsDeleted(false)
        setModalData(null)
        alertRef.current?.triggerAlert({
          message: getErrorMessage(error),
          severity: 'error'
        })
      }
    }
  )

  const { mutate: createSupplementalReport } = useCreateSupplementalReport(
    complianceReportId,
    {
      onSuccess: (res) => {
        setModalData(null)
        navigate(
          `${ROUTES.REPORTS.LIST}/${res.data.compliancePeriod.description}/${res.data.complianceReportId}`
        )
      },
      onError: (error) => {
        setModalData(null)
        alertRef.current?.triggerAlert({
          message: getErrorMessage(error),
          severity: 'error'
        })
      }
    }
  )

  const { mutate: createAnalystAdjustment } = useCreateAnalystAdjustment(
    complianceReportId,
    {
      onSuccess: (res) => {
        setModalData(null)
        navigate(
          `${ROUTES.REPORTS.LIST}/${res.data.compliancePeriod.description}/${res.data.complianceReportId}`
        )
      },
      onError: (error) => {
        setModalData(null)
        alertRef.current?.triggerAlert({
          message: getErrorMessage(error),
          severity: 'error'
        })
      }
    }
  )

  const { mutate: createIdirSupplementalReport } =
    useCreateIdirSupplementalReport(complianceReportId, {
      onSuccess: () => {
        setModalData(null)
        // Clear Filters before navigating to ensure they can see the report
        sessionStorage.setItem(FILTER_KEYS.COMPLIANCE_REPORT_GRID, '{}')
        navigate(ROUTES.REPORTS.LIST, {
          state: {
            message: t(
              'report:supplementalCreatedSuccessText',
              'Supplemental report created successfully.'
            ),
            severity: 'success'
          }
        })
      },
      onError: (error) => {
        setModalData(null)
        alertRef.current?.triggerAlert({
          message: getErrorMessage(error),
          severity: 'error'
        })
      }
    })

  // Initialize useForm with assessmentStatement
  const methods = useForm({
    defaultValues: {
      assessmentStatement: reportData?.report?.assessmentStatement || '',
      supplementalNote: reportData?.report?.supplementalNote || '',
      isNonAssessment: reportData?.report?.isNonAssessment || false,
      isRenewableFuelExempted:
        reportData?.report?.isRenewableFuelExempted || false,
      isLowCarbonFuelExempted:
        reportData?.report?.isLowCarbonFuelExempted || false
    }
  })

  // Update form values when reportData changes
  useEffect(() => {
    if (reportData?.report?.assessmentStatement !== undefined) {
      methods.setValue(
        'assessmentStatement',
        reportData.report.assessmentStatement ?? ''
      )
    }
    if (reportData?.report?.supplementalNote !== undefined) {
      methods.setValue(
        'supplementalNote',
        reportData.report.supplementalNote ?? ''
      )
    }
    if (reportData?.report?.isNonAssessment !== undefined) {
      methods.setValue('isNonAssessment', reportData.report.isNonAssessment)
    }
    if (reportData?.report?.isRenewableFuelExempted !== undefined) {
      methods.setValue(
        'isRenewableFuelExempted',
        reportData.report.isRenewableFuelExempted
      )
    }
    if (reportData?.report?.isLowCarbonFuelExempted !== undefined) {
      methods.setValue(
        'isLowCarbonFuelExempted',
        reportData.report.isLowCarbonFuelExempted
      )
    }
  }, [reportData?.report, methods])

  // Memoized report context conditions
  const reportConditions = useMemo(() => {
    if (isDeleted || isDeleting || !reportData) {
      return {
        isSupplemental: false,
        isEarlyIssuance: false,
        showEarlyIssuanceSummary: false
      }
    }

    const isSupplemental = reportData?.report?.hasSupplemental
    const isEarlyIssuance =
      reportData?.report?.reportingFrequency === REPORT_SCHEDULES.QUARTERLY
    // TODO: Currently showing full summary instead of early issuance summary
    // Original logic: const showEarlyIssuanceSummary = isEarlyIssuance && !isQuarterEditable(4, compliancePeriod)
    const showEarlyIssuanceSummary = false // Always show full summary for now

    return {
      isSupplemental,
      isEarlyIssuance,
      showEarlyIssuanceSummary
    }
  }, [reportData, isDeleted, isDeleting])

  // Memoized assessment section visibility - with deletion checks
  const assessmentSectionConfig = useMemo(() => {
    if (isDeleted || isDeleting) {
      return {
        shouldShowAssessmentStatement: false,
        shouldShowAssessmentRecommendation: false,
        shouldShowAssessmentSectionTitle: false
      }
    }

    const shouldShowAssessmentStatement =
      isGovernmentUser &&
      !qReport?.isQuarterly &&
      !hasDraftSupplemental &&
      currentStatus !== COMPLIANCE_REPORT_STATUSES.ASSESSED

    const shouldShowAssessmentRecommendation =
      (hasRoles(roles.analyst) || hasRoles(roles.director)) &&
      !qReport?.isQuarterly &&
      !hasDraftSupplemental

    const shouldShowAssessmentSectionTitle =
      (shouldShowAssessmentStatement || shouldShowAssessmentRecommendation) &&
      currentStatus !== COMPLIANCE_REPORT_STATUSES.ASSESSED

    return {
      shouldShowAssessmentStatement,
      shouldShowAssessmentRecommendation,
      shouldShowAssessmentSectionTitle
    }
  }, [
    isGovernmentUser,
    qReport?.isQuarterly,
    currentStatus,
    hasDraftSupplemental,
    hasRoles,
    isDeleted,
    isDeleting
  ])

  const { isEarlyIssuance, showEarlyIssuanceSummary } = reportConditions
  const {
    shouldShowAssessmentStatement,
    shouldShowAssessmentRecommendation,
    shouldShowAssessmentSectionTitle
  } = assessmentSectionConfig

  const buttonClusterConfig = useMemo(() => {
    // Don't create button config if report is being deleted
    if (isDeleted || isDeleting || !reportData) {
      return {}
    }

    const context: ButtonContext = {
      // Required fields
      currentStatus,
      hasRoles,
      hasAnyRole,
      t,
      setModalData,

      // Report metadata
      reportVersion: reportData?.report?.version,
      supplementalInitiator: reportData?.report?.supplementalInitiator,
      compliancePeriod: reportCompliancePeriod,
      isSigningAuthorityDeclared,

      // Report type flags
      isEarlyIssuance,
      isOriginalReport: reportData?.report?.version === 0,
      isAnalystAdjustment:
        currentStatus === COMPLIANCE_REPORT_STATUSES.ANALYST_ADJUSTMENT,
      isNonAssessment: reportData?.report?.isNonAssessment || false,
      isRenewableFuelExempted:
        reportData?.report?.isRenewableFuelExempted || false,
      isLowCarbonFuelExempted:
        reportData?.report?.isLowCarbonFuelExempted || false,

      // Conflict detection
      hasDraftSupplemental,

      // Business rules
      hadBeenAssessed: reportData?.hadBeenAssessed,

      // Action functions
      updateComplianceReport,
      deleteComplianceReport: (_data) => deleteComplianceReport(),
      createSupplementalReport: (_data) => createSupplementalReport(),
      createIdirSupplementalReport: (data) =>
        createIdirSupplementalReport(data),
      createAnalystAdjustment,
      amendPenalties: () => {}
    }
    return buttonClusterConfigFn(context)
  }, [
    hasRoles,
    t,
    setModalData,
    updateComplianceReport,
    deleteComplianceReport,
    createSupplementalReport,
    createAnalystAdjustment,
    createIdirSupplementalReport,
    reportCompliancePeriod,
    isSigningAuthorityDeclared,
    hasDraftSupplemental,
    hasAnyRole,
    reportData,
    isDeleted,
    isDeleting,
    currentStatus,
    isEarlyIssuance
  ])

  const pageNavItems = useMemo(
    () => [
      { id: 'report-section-analyst-review', label: 'Analyst pre-screen' },
      { id: 'report-section-review-actions', label: 'Review actions' },
      {
        id: 'report-section-supportingDocs',
        label: t('report:supportingDocs')
      },
      {
        id: 'report-section-fuelSupplies',
        label: t('report:activityLists.supplyOfFuel')
      },
      {
        id: 'report-section-finalSupplyEquipments',
        label: t('finalSupplyEquipment:fseTitle')
      },
      {
        id: 'report-section-allocationAgreements',
        label: t('report:activityLists.allocationAgreements')
      },
      {
        id: 'report-section-notionalTransfers',
        label: t('report:activityLists.notionalTransfers')
      },
      { id: 'report-section-otherUses', label: t('otherUses:summaryTitle') },
      {
        id: 'report-section-fuelExports',
        label: t('fuelExport:fuelExportTitle')
      },
      {
        id: 'report-section-summary',
        label: t('report:summaryAndDeclaration')
      },
      {
        id: 'report-section-assessment',
        label: t('report:assessmentRecommendation')
      }
    ],
    [t]
  )

  useEffect(() => {
    // Don't process alerts if report is being deleted
    if (isDeleted || isDeleting) return

    // Only handle location state alerts if we haven't processed them yet
    if (location.state?.message && !hasProcessedLocationAlert) {
      alertRef.current?.triggerAlert({
        message: location.state.message,
        severity: location.state.severity || 'info'
      })
      // Mark that we've processed this alert
      setHasProcessedLocationAlert(true)

      // Clear the message from location state to prevent child components from showing it
      navigate(location.pathname, {
        replace: true,
        state: { ...location.state, message: undefined, severity: undefined }
      })
    }

    if (isError) {
      alertRef.current?.triggerAlert({
        message: getErrorMessage(error),
        severity: 'error'
      })
    }
  }, [
    location.state,
    isError,
    error,
    navigate,
    hasProcessedLocationAlert,
    location.pathname,
    isDeleted,
    isDeleting
  ])

  // Don't render main content if report is being deleted
  if (isLoading || isCurrentUserLoading || isDeleted || isDeleting) {
    return <Loading />
  }

  if (isError) {
    return (
      <>
        <FloatingAlert ref={alertRef} data-test="alert-box" delay={10000} />
        <BCTypography color="error">{t('report:errorRetrieving')}</BCTypography>
      </>
    )
  }

  return (
    <>
      <FloatingAlert ref={alertRef} data-test="alert-box" delay={10000} />
      <ComplianceReportPageNav items={pageNavItems} />
      <BCBox>
        <BCModal
          open={!!modalData}
          onClose={() => setModalData(null)}
          data={modalData}
        />
        {supplierSupplementalInfo?.isSupplementalExpiring && (
          <BCAlert
            data-test="supplier-supplemental-alert"
            severity={
              (supplierSupplementalInfo?.daysRemaining ?? 0) < 0
                ? 'error'
                : 'warning'
            }
            noFade={true}
            dismissible={true}
            sx={{ mt: 1, mb: 2 }}
          >
            <BCTypography variant="body2">
              {supplierSupplementalInfo?.warningText || ''}
            </BCTypography>
          </BCAlert>
        )}
        <BCBox pb={2}>
          <Stack
            direction={{ xs: 'column', md: 'row' }}
            justifyContent="space-between"
            alignItems={{ xs: 'flex-start', md: 'center' }}
            spacing={1}
          >
            <BCTypography
              data-test="compliance-report-header"
              variant="h5"
              color="primary"
            >
              {qReport?.isQuarterly
                ? `${reportCompliancePeriod} ${t('report:complianceReportEarlyIssuance')} ${qReport?.quarter}`
                : `${reportCompliancePeriod} ${t('report:complianceReport')} - ${reportData?.report?.nickname}`}
            </BCTypography>
            <ReportYearNavigator
              currentCompliancePeriod={
                yearNavigation?.currentCompliancePeriod ||
                reportCompliancePeriod
              }
              previous={yearNavigation?.previous}
              next={yearNavigation?.next}
              isLoading={isYearNavigationLoading}
            />
          </Stack>
          <BCTypography
            variant="h6"
            color="primary"
            style={{ marginLeft: '0.25rem' }}
            data-test="compliance-report-status"
          >
            Status: {currentStatus}
          </BCTypography>
        </BCBox>
        <Stack direction="column" mt={2}>
          {(isDeterministicReportSummaryEnabled || isAdminRole) &&
            isIdirUser &&
            !location.state?.newReport && (
              <BCBox
                id="report-section-analyst-review"
                sx={{ scrollMarginTop: 96, marginBottom: '2rem' }}
              >
                <AnalystReviewSummary
                  complianceReportId={complianceReportId ?? ''}
                />
              </BCBox>
            )}
          <Stack
            id="report-section-review-actions"
            direction={{ md: 'column', lg: 'row' }}
            spacing={2}
            pb={2}
            sx={{ scrollMarginTop: 96 }}
          >
            {canEdit && (
              <ActivityListCard
                name={orgData?.name}
                period={reportCompliancePeriod}
                isQuarterlyReport={qReport?.isQuarterly}
                quarter={qReport?.quarter}
                reportID={complianceReportId}
                currentStatus={currentStatus}
              />
            )}
            <AssessmentCard
              reportData={reportData}
              orgData={orgData}
              isGovernmentUser={isGovernmentUser ?? false}
              currentStatus={currentStatus}
              complianceReportId={complianceReportId ?? ''}
              alertRef={alertRef}
              hasSupplemental={reportData?.report?.hasSupplemental}
              chain={reportData?.chain}
              createSupplementalEnabled={reportData?.createSupplementalEnabled}
              setModalData={setModalData}
              hasGovernmentReassessmentInProgress={
                reportData?.hasGovernmentReassessmentInProgress
              }
              compliancePeriodYear={reportCompliancePeriod}
            />
          </Stack>
          {!location.state?.newReport && (
            <>
              <ReportDetails
                canEdit={canEdit}
                currentStatus={currentStatus}
                hasRoles={hasRoles}
              />
              {!showEarlyIssuanceSummary &&
                !reportData?.report?.isNonAssessment && (
                  <BCBox
                    id="report-section-summary"
                    sx={{ scrollMarginTop: 96 }}
                  >
                    <ComplianceReportSummary
                      reportID={complianceReportId ?? ''}
                      enableCompareMode={(reportData?.chain?.length ?? 0) > 1}
                      canEdit={canEdit}
                      currentStatus={currentStatus}
                      compliancePeriodYear={reportCompliancePeriod}
                      isSigningAuthorityDeclared={isSigningAuthorityDeclared}
                      setIsSigningAuthorityDeclared={
                        setIsSigningAuthorityDeclared
                      }
                      setHasEligibleRenewableFuel={setHasEligibleRenewableFuel}
                      buttonClusterConfig={buttonClusterConfig}
                      methods={methods}
                      alertRef={alertRef}
                      isRenewableFuelExempted={
                        methods.watch('isRenewableFuelExempted') || false
                      }
                      isLowCarbonFuelExempted={
                        methods.watch('isLowCarbonFuelExempted') || false
                      }
                    />
                  </BCBox>
                )}
              {showEarlyIssuanceSummary &&
                !reportData?.report?.isNonAssessment && (
                  <BCBox
                    id="report-section-summary"
                    sx={{ scrollMarginTop: 96 }}
                  >
                    <ComplianceReportEarlyIssuanceSummary
                      reportData={reportData}
                    />
                  </BCBox>
                )}
            </>
          )}
          {!isGovernmentUser && (
            <Introduction
              expanded={location.state?.newReport}
              compliancePeriod={reportCompliancePeriod}
              isEarlyIssuance={isEarlyIssuance}
            />
          )}
          {shouldShowAssessmentSectionTitle && (
            <BCTypography
              color="primary"
              variant="h5"
              mb={2}
              mt={2}
              component="div"
            >
              {t('report:assessmentRecommendation')}
            </BCTypography>
          )}
          {(shouldShowAssessmentSectionTitle || isGovernmentUser) && (
            <BCBox
              id="report-section-assessment"
              sx={{
                border: '1px solid rgba(0, 0, 0, 0.28)',
                padding: '20px',
                boxShadow: '0 1px 2px rgba(0,0,0,0.28)',
                scrollMarginTop: 96
              }}
            >
              {shouldShowAssessmentStatement && (
                <AssessmentStatement methods={methods} />
              )}
              {shouldShowAssessmentRecommendation && (
                <AssessmentRecommendation
                  reportData={reportData}
                  complianceReportId={complianceReportId ?? ''}
                  currentStatus={currentStatus}
                  methods={methods}
                />
              )}
              {/* Comments */}
              {isGovernmentUser && (
                <BCBox mt={2}>
                  <BCTypography variant="h6" color="primary">
                    {t(`report:internalComments`)}
                  </BCTypography>
                  <BCBox>
                    <Role roles={govRoles}>
                      <Comments
                        entityType="complianceReport"
                        entityId={parseInt(complianceReportId ?? '')}
                      />
                    </Role>
                  </BCBox>
                </BCBox>
              )}
            </BCBox>
          )}
          {/* Action Buttons */}
          {buttonClusterConfig[currentStatus]?.length > 0 &&
            buttonClusterConfig[currentStatus]?.some((config) => config) &&
            currentStatus !== COMPLIANCE_REPORT_STATUSES.DRAFT && (
              <Stack
                direction="row"
                justifyContent="flex-start"
                mt={3}
                mb={2}
                gap={2}
              >
                {(() => {
                  const buttons = buttonClusterConfig[currentStatus] || []
                  const directorButtons = buttons.filter(
                    (b) => b && !b.roleIndicator
                  )
                  const delegatedButtons = buttons.filter(
                    (b) => b?.roleIndicator
                  )

                  return (
                    <Stack direction="column" spacing={2.5}>
                      {/* Primary Director Actions */}
                      {directorButtons.length > 0 && (
                        <Stack direction="row" spacing={2}>
                          {directorButtons.map((config) => (
                            <BCButton
                              key={config.id}
                              id={config.id}
                              data-test={config.id}
                              size="small"
                              variant={config.variant}
                              color={config.color}
                              onClick={methods.handleSubmit(config.handler)}
                              disabled={config.disabled}
                              startIcon={
                                config.startIcon && (
                                  <FontAwesomeIcon
                                    icon={config.startIcon}
                                    className="small-icon"
                                  />
                                )
                              }
                            >
                              {config.label}
                            </BCButton>
                          ))}
                        </Stack>
                      )}

                      {/* Delegated Authority Actions */}
                      {delegatedButtons.length > 0 && (
                        <Box
                          sx={{
                            borderLeft: '3px solid',
                            borderColor: 'primary.main',
                            pl: 2,
                            py: 0.5
                          }}
                        >
                          <Stack direction="column" spacing={1.5}>
                            <BCTypography
                              variant="caption"
                              sx={{
                                color: 'primary.main',
                                fontSize: '0.75rem',
                                fontWeight: 600,
                                letterSpacing: '0.3px'
                              }}
                            >
                              Acting as{' '}
                              {formatDelegatedRoleLabel(
                                delegatedButtons[0]?.roleIndicator || 'Analyst'
                              )}
                            </BCTypography>
                            <Stack direction="row" spacing={2}>
                              {delegatedButtons.map((config) => (
                                <Tooltip
                                  key={config.id}
                                  title={config.tooltip || ''}
                                  placement="top"
                                >
                                  <span>
                                    <BCButton
                                      id={config.id}
                                      data-test={config.id}
                                      size="small"
                                      variant={config.variant}
                                      color={config.color}
                                      onClick={methods.handleSubmit(
                                        config.handler
                                      )}
                                      disabled={config.disabled}
                                      startIcon={
                                        config.startIcon && (
                                          <FontAwesomeIcon
                                            icon={config.startIcon}
                                            className="small-icon"
                                          />
                                        )
                                      }
                                    >
                                      {config.label}
                                    </BCButton>
                                  </span>
                                </Tooltip>
                              ))}
                            </Stack>
                          </Stack>
                        </Box>
                      )}
                    </Stack>
                  )
                })()}
              </Stack>
            )}
        </Stack>
        <Tooltip
          title={
            isScrollingUp ? t('common:scrollToTop') : t('common:scrollToBottom')
          }
          placement="left"
          arrow
        >
          <Fab
            color="secondary"
            size="large"
            aria-label={isScrollingUp ? 'scroll to top' : 'scroll to bottom'}
            onClick={scrollToTopOrBottom}
            sx={{
              position: 'fixed',
              bottom: 75,
              right: 24
            }}
          >
            {isScrollingUp ? (
              <KeyboardArrowUp sx={iconStyle} />
            ) : (
              <KeyboardArrowDown sx={iconStyle} />
            )}
          </Fab>
        </Tooltip>
      </BCBox>
    </>
  )
}
