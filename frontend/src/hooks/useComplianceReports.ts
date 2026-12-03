import { roles } from '@/constants/roles'
import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useCurrentUser } from './useCurrentUser'
import useComplianceReportStore from '@/stores/useComplianceReportStore'
import type {
  ComplianceReport,
  ReportId
} from '@/stores/useComplianceReportStore'
import type { QueryOptions, ExtMutationOptions } from './types'
import type { AxiosResponse } from 'axios'
import type { RenewableFuelSummaryRow } from '@/types/schema'
import type { BCPaginationOptions } from '@/components/BCDataGrid/types'

export interface CompliancePeriod {
  compliancePeriodId: number
  description?: string | null
  effectiveDate?: string | null
}

export const overdueCompliancePeriods = (
  periods: CompliancePeriod[],
  now: Date = new Date()
): CompliancePeriod[] => {
  const dateParts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/Vancouver',
    year: 'numeric',
    month: 'numeric'
  }).formatToParts(now)
  const year = Number(dateParts.find((part) => part.type === 'year')?.value)
  const month = Number(dateParts.find((part) => part.type === 'month')?.value)
  const latestYear = year - (month <= 3 ? 2 : 1)

  return periods.filter((period) => {
    const description = period.description?.trim()
    if (!description) return false
    const yearText = /^[+-]?\d+$/.test(description)
      ? description
      : description.replace(/\D/g, '')
    return yearText !== '' && Number(yearText) <= latestYear
  })
}

export interface MissingReportOrganization extends Record<string, unknown> {
  organizationId: number
  organizationCode: string
  name?: string | null
  orgType?: { orgType: string; description?: string | null } | null
  orgTypes: { orgType: string; description?: string | null }[]
  submittedPeriods: CompliancePeriod[]
}

export interface MissingReportOrganizations extends Record<string, unknown> {
  periods: CompliancePeriod[]
  selectedPeriod: CompliancePeriod | null
  pagination: BCPaginationOptions | null
  organizations: MissingReportOrganization[]
}

export interface AvailableAnalyst {
  userProfileId: number
  firstName: string
  lastName: string
  initials: string
  fullName?: string
}

interface ComplianceReportCreationResult {
  complianceReportId: number | string
  compliancePeriod: { description: string }
}

export interface ComplianceReportListData extends Record<string, unknown> {
  reports: Array<Record<string, unknown>>
  pagination?: { page?: number; size?: number; total?: number }
  total_count?: number
}

interface PenaltySummaryRow {
  line?: number | string | null
  invoiceSent?: boolean | null
  paymentReceived?: boolean | null
  totalValue?: number | string | null
}

export interface ComplianceReportSummaryRow extends PenaltySummaryRow {
  value?: number
  gasoline?: number
  diesel?: number
  jetFuel?: number
  format?: 'number' | 'currency'
  bold?: boolean
  [key: string]: string | number | boolean | null | undefined
}

export interface ComplianceReportSummaryData {
  canSign?: boolean
  penaltyOverrideEnabled?: boolean
  renewableFuelTargetSummary?: RenewableFuelSummaryRow[]
  lowCarbonFuelTargetSummary?: ComplianceReportSummaryRow[]
  earlyIssuanceSummary?: ComplianceReportSummaryRow[]
  nonCompliancePenaltySummary?: ComplianceReportSummaryRow[]
  renewablePenaltyOverride?: number | string | null
  lowCarbonPenaltyOverride?: number | string | null
  lines6And8Locked?: boolean
  lines7And9Locked?: boolean
  [key: string]: unknown
}

export interface ComplianceReportScheduleOverview {
  supportingDocs?: { count?: number; hasChargingEquipment?: boolean }
  fuelSupplies?: { count?: number; hasChargingEquipment?: boolean }
  finalSupplyEquipments?: { count?: number; hasChargingEquipment?: boolean }
  allocationAgreements?: { count?: number; hasChargingEquipment?: boolean }
  notionalTransfers?: { count?: number; hasChargingEquipment?: boolean }
  otherUses?: { count?: number; hasChargingEquipment?: boolean }
  fuelExports?: { count?: number; hasChargingEquipment?: boolean }
}

interface CachedComplianceReportSummary {
  nonCompliancePenaltySummary?: PenaltySummaryRow[]
}

// Default cache configuration
const DEFAULT_STALE_TIME = 5 * 60 * 1000 // 5 minutes
const DEFAULT_CACHE_TIME = 10 * 60 * 1000 // 10 minutes
const STATIC_DATA_STALE_TIME = 60 * 60 * 1000 // 1 hour (for periods, statuses)
const DOCUMENT_STALE_TIME = 10 * 60 * 1000 // 10 minutes (documents change less frequently)

export const useCompliancePeriod = (
  options: QueryOptions<CompliancePeriod[] | { data: CompliancePeriod[] }> = {}
) => {
  const client = useApiService()

  const {
    staleTime = 1 * 60 * 1000, // 1 minute
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<CompliancePeriod[] | { data: CompliancePeriod[] }>({
    queryKey: ['compliance-periods'],
    queryFn: async () => {
      const response = await client.get(apiRoutes.getCompliancePeriods)
      return response.data
    },
    enabled,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useGetOrganizationsMissingReports = (
  selectedPeriodId: number | undefined,
  organizationName: string,
  pagination: BCPaginationOptions
) => {
  const client = useApiService()

  return useQuery<MissingReportOrganizations>({
    queryKey: [
      'organizations-missing-reports',
      selectedPeriodId,
      organizationName,
      pagination
    ],
    queryFn: async () => {
      const response = await client.post(
        apiRoutes.getOrganizationsMissingReports,
        pagination,
        {
          params: {
            selected_period_id: selectedPeriodId,
            organization_name: organizationName
          }
        }
      )
      return response.data
    },
    staleTime: 0,
    enabled: selectedPeriodId !== undefined
  })
}

export const useListComplianceReports = (
  orgID: number | string | undefined | null,
  options: QueryOptions<unknown> = {}
) => {
  const client = useApiService()

  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery({
    queryKey: ['compliance-reports', orgID],
    queryFn: async () => {
      if (!orgID) {
        throw new Error('Organization ID is required')
      }
      const path = apiRoutes.getOrgComplianceReports.replace(
        ':orgID',
        String(orgID ?? '')
      )
      const response = await client.post(path, {
        page: 0,
        size: 20,
        sort_orders: [],
        filters: []
      })
      return response.data
    },
    enabled: enabled && !!orgID,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useCreateComplianceReport = (
  orgID: number | string | undefined | null,
  options: ExtMutationOptions<
    AxiosResponse<ComplianceReportCreationResult>,
    Record<string, unknown>
  > = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    invalidateRelatedQueries = true,
    ...restOptions
  } = options

  return useMutation<
    AxiosResponse<ComplianceReportCreationResult>,
    Error,
    Record<string, unknown>
  >({
    mutationFn: async (data: Record<string, unknown>) => {
      if (!orgID) {
        throw new Error('Organization ID is required')
      }
      const path = apiRoutes.createComplianceReport.replace(
        ':orgID',
        String(orgID ?? '')
      )
      return await client.post<ComplianceReportCreationResult>(path, data)
    },
    onSuccess: (data, variables, context) => {
      if (invalidateRelatedQueries) {
        queryClient.invalidateQueries({ queryKey: ['compliance-reports'] })
        queryClient.invalidateQueries({ queryKey: ['compliance-reports-list'] })
      }
      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useGetComplianceReport = (
  orgID: number | string | undefined | null,
  reportID: number | string | undefined | null,
  options: QueryOptions<ComplianceReport> = {}
) => {
  const client = useApiService()
  const { setCurrentReport, cacheReport } = useComplianceReportStore()

  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery({
    queryKey: ['compliance-report', reportID],
    queryFn: async () => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }

      const path = orgID
        ? apiRoutes.getOrgComplianceReport
            .replace(':orgID', String(orgID ?? ''))
            .replace(':reportID', String(reportID ?? ''))
        : apiRoutes.getComplianceReport.replace(
            ':reportID',
            String(reportID ?? '')
          )

      const { data } = await client.get<ComplianceReport>(path)
      setCurrentReport(data)
      cacheReport(reportID, data)
      return data
    },
    enabled: enabled && !!reportID,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useComplianceReportWithCache = (
  reportId: number | string,
  options: QueryOptions<ComplianceReport> = {}
) => {
  const { getCachedReport, shouldFetchReport } = useComplianceReportStore()

  const cachedReport = getCachedReport(reportId)
  const needsFetch = shouldFetchReport(reportId)
  const { data: currentUser } = useCurrentUser()
  // Wait for the current user: a supplier reads the report through its
  // organization, a government user (no organization) reads it directly.
  const queryResult = useGetComplianceReport(
    currentUser?.organization?.organizationId,
    reportId,
    {
      ...options,
      enabled: needsFetch && !!reportId && !!currentUser
    }
  )

  // Return cached data if available, otherwise return query result
  return {
    ...queryResult,
    data: cachedReport || queryResult.data,
    isPending: needsFetch ? queryResult.isPending : false,
    isCached: !!cachedReport
  }
}

export const useGetComplianceReportSummary = (
  reportID: number | string | undefined | null,
  options: QueryOptions<ComplianceReportSummaryData> = {}
) => {
  const client = useApiService()

  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<ComplianceReportSummaryData>({
    queryKey: ['compliance-report-summary', reportID],
    queryFn: async () => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }
      const path = apiRoutes.getComplianceReportSummary.replace(
        ':reportID',
        String(reportID ?? '')
      )
      const response = await client.get(path)
      return response.data
    },
    enabled: enabled && !!reportID,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useGetComplianceReportReviewSummary = (
  reportID: number | string | undefined | null,
  options: QueryOptions<unknown> = {}
) => {
  const client = useApiService()

  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery({
    queryKey: ['compliance-report-review-summary', reportID],
    queryFn: async () => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }
      const path = apiRoutes.getComplianceReportReviewSummary.replace(
        ':reportID',
        String(reportID ?? '')
      )
      const response = await client.get(path)
      return response.data
    },
    enabled: enabled && !!reportID,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useComplianceReportScheduleOverview = (
  reportID: number | string | undefined | null,
  options: QueryOptions<ComplianceReportScheduleOverview> = {}
) => {
  const client = useApiService()

  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<ComplianceReportScheduleOverview>({
    queryKey: ['compliance-report-schedule-overview', reportID],
    queryFn: async () => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }

      const path = apiRoutes.getComplianceReportScheduleOverview.replace(
        ':reportID',
        String(reportID ?? '')
      )
      const response = await client.get(path)
      return response.data
    },
    enabled: enabled && !!reportID,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useUpdateComplianceReportSummary = (
  reportID: number | string | undefined | null,
  options: ExtMutationOptions<
    AxiosResponse<ComplianceReportSummaryData>,
    ComplianceReportSummaryData
  > = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    clearCache: ignoredClearCache,
    ...restOptions
  } = options
  void ignoredClearCache

  return useMutation({
    mutationFn: async (data: ComplianceReportSummaryData) => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }
      const path = apiRoutes.updateComplianceReportSummary.replace(
        ':reportID',
        String(reportID ?? '')
      )
      return await client.put(path, data)
    },
    onSuccess: (data, variables, context) => {
      queryClient.setQueryData(
        ['compliance-report-summary', reportID],
        data.data
      )
      queryClient.invalidateQueries({
        queryKey: ['compliance-report-summary', reportID],
        refetchType: 'active'
      })
      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      queryClient.invalidateQueries({
        queryKey: ['compliance-report-summary', reportID]
      })
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useUpdateComplianceReportPenaltyStatus = (
  reportID: number | string | undefined | null,
  options: ExtMutationOptions<
    AxiosResponse<PenaltySummaryRow>,
    Pick<PenaltySummaryRow, 'line' | 'invoiceSent' | 'paymentReceived'>
  > = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const { onSuccess, onError, ...restOptions } = options

  return useMutation({
    mutationFn: async (
      data: Pick<PenaltySummaryRow, 'line' | 'invoiceSent' | 'paymentReceived'>
    ) => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }
      const path = apiRoutes.updateComplianceReportPenaltyStatus.replace(
        ':reportID',
        String(reportID ?? '')
      )
      return await client.put(path, data)
    },
    onSuccess: (data, variables, context) => {
      queryClient.setQueryData<CachedComplianceReportSummary>(
        ['compliance-report-summary', reportID],
        (old) => {
          if (!old) return old

          const updatedStatus = data?.data

          return {
            ...old,
            nonCompliancePenaltySummary: old.nonCompliancePenaltySummary?.map(
              (row: PenaltySummaryRow) =>
                Number(row.line) === Number(updatedStatus?.line)
                  ? {
                      ...row,
                      invoiceSent: updatedStatus.invoiceSent,
                      paymentReceived: updatedStatus.paymentReceived
                    }
                  : row
            )
          }
        }
      )
      queryClient.invalidateQueries({
        queryKey: ['organization-penalty-analytics']
      })
      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      queryClient.invalidateQueries({
        queryKey: ['compliance-report-summary', reportID]
      })
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useUpdateComplianceReport = (
  reportID: number | string | undefined | null,
  options: ExtMutationOptions<AxiosResponse<ComplianceReport>, unknown> = {}
) => {
  const client = useApiService()
  const { removeReport, cacheReport, setCurrentReport } =
    useComplianceReportStore()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    clearCache = false,
    invalidateRelatedQueries = true,
    ...restOptions
  } = options

  return useMutation<AxiosResponse<ComplianceReport>, Error, unknown>({
    // Compliance report updates (including submission) are NOT idempotent
    // from the client's perspective: the backend serialises concurrent
    // submits with a row lock and rejects the second attempt with a 409
    // ("This report has already been submitted"). If react-query silently
    // retries a slow-but-successful PUT, the retry races the first
    // request's tail and surfaces that 409 as a "network error" toast even
    // though the submit succeeded. See ticket #4431.
    retry: 0,
    mutationFn: async (data: unknown) => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }
      const path = apiRoutes.updateComplianceReport.replace(
        ':reportID',
        String(reportID ?? '')
      )
      return await client.put<ComplianceReport>(path, data)
    },
    onSuccess: (data, variables, context) => {
      // Update cache and store
      if (clearCache) {
        queryClient.removeQueries({ queryKey: ['compliance-report', reportID] })
      } else {
        queryClient.setQueryData(['compliance-report', reportID], data.data)
      }

      removeReport(reportID as ReportId)
      if (data?.data) {
        setCurrentReport(data.data)
        cacheReport(reportID as ReportId, data.data)
      }

      if (invalidateRelatedQueries) {
        queryClient.invalidateQueries({ queryKey: ['compliance-reports'] })
        queryClient.invalidateQueries({ queryKey: ['compliance-reports-list'] })
      }

      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      queryClient.invalidateQueries({
        queryKey: ['compliance-report', reportID]
      })
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useDeleteComplianceReport = (
  orgID: number | string | undefined | null,
  reportID: number | string | undefined | null,
  options: ExtMutationOptions<AxiosResponse<unknown>, void> = {}
) => {
  const client = useApiService()
  const { hasRoles } = useCurrentUser()
  const queryClient = useQueryClient()
  const { removeReport } = useComplianceReportStore()

  const { onSuccess, onError, ...restOptions } = options

  return useMutation<AxiosResponse<unknown>, Error, void>({
    mutationFn: async () => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }

      const path = (
        hasRoles(roles.government)
          ? apiRoutes.deleteComplianceReport
          : apiRoutes.deleteSupplementalReport.replace(
              ':orgID',
              String(orgID ?? '')
            )
      ).replace(':reportID', String(reportID ?? ''))

      return await client.delete(path)
    },
    onSuccess: (data, variables, context) => {
      // Remove from Zustand store first
      removeReport(reportID as ReportId)

      const queriesToInvalidate: readonly (readonly unknown[])[] = [
        ['compliance-reports'],
        ['compliance-reports-list'],
        ['allocation-agreements', reportID],
        ['final-supply-equipments', reportID],
        ['fuel-exports', reportID],
        ['fuel-supplies', reportID],
        ['other-uses', reportID]
      ]

      queriesToInvalidate.forEach((query) =>
        queryClient.invalidateQueries({ queryKey: query })
      )

      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useComplianceReportDocuments = (
  parentID: number | string | undefined | null,
  options: QueryOptions<unknown[]> = {}
) => {
  const client = useApiService()

  const {
    staleTime = DOCUMENT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<unknown[]>({
    queryKey: ['documents', 'compliance_report', parentID],
    queryFn: async () => {
      if (!parentID) {
        throw new Error('Parent ID is required')
      }

      const path = apiRoutes.getDocuments
        .replace(':parentID', String(parentID ?? ''))
        .replace(':parentType', 'compliance_report')

      const response = await client.get(path)
      return response.data
    },
    enabled: enabled && !!parentID,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useCreateSupplementalReport = (
  reportID: number | string | undefined | null,
  options: ExtMutationOptions<
    AxiosResponse<ComplianceReportCreationResult>,
    void
  > = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    invalidateRelatedQueries = true,
    ...restOptions
  } = options

  return useMutation<
    AxiosResponse<ComplianceReportCreationResult>,
    Error,
    void
  >({
    mutationFn: async () => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }
      const path = apiRoutes.createSupplementalReport.replace(
        ':reportID',
        String(reportID ?? '')
      )
      return await client.post(path)
    },
    onSuccess: (data, variables, context) => {
      if (invalidateRelatedQueries) {
        queryClient.invalidateQueries({ queryKey: ['compliance-reports'] })
        queryClient.invalidateQueries({ queryKey: ['compliance-reports-list'] })
      }
      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useCreateAnalystAdjustment = (
  reportID: number | string | undefined | null,
  options: ExtMutationOptions<
    AxiosResponse<ComplianceReportCreationResult>,
    unknown
  > = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    invalidateRelatedQueries = true,
    ...restOptions
  } = options

  return useMutation({
    mutationFn: async (_variables: unknown) => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }
      const path = apiRoutes.createAnalystAdjustment.replace(
        ':reportID',
        String(reportID ?? '')
      )
      return await client.post(path)
    },
    onSuccess: (data, variables, context) => {
      if (invalidateRelatedQueries) {
        queryClient.invalidateQueries({ queryKey: ['compliance-reports'] })
        queryClient.invalidateQueries({ queryKey: ['compliance-reports-list'] })
      }
      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useCreateIdirSupplementalReport = (
  reportID: number | string | undefined | null,
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    invalidateRelatedQueries = true,
    ...restOptions
  } = options

  return useMutation({
    mutationFn: async () => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }
      const path = apiRoutes.createIdirSupplementalReport.replace(
        ':reportID',
        String(reportID ?? '')
      )
      return await client.post(path)
    },
    onSuccess: (data, variables, context) => {
      if (invalidateRelatedQueries) {
        queryClient.invalidateQueries({ queryKey: ['compliance-reports-list'] })
        queryClient.invalidateQueries({
          queryKey: ['compliance-report', reportID]
        })
      }
      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export interface ComplianceReportYearNavigation {
  currentCompliancePeriod?: string | number
  previous?: {
    complianceReportId?: string | number | null
    compliancePeriod?: string | number | null
  } | null
  next?: {
    complianceReportId?: string | number | null
    compliancePeriod?: string | number | null
  } | null
}

export const useComplianceReportYearNavigation = (
  reportID: number | string | undefined | null,
  options: QueryOptions<ComplianceReportYearNavigation> = {}
) => {
  const client = useApiService()

  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<ComplianceReportYearNavigation>({
    queryKey: ['compliance-report-navigation', reportID],
    queryFn: async () => {
      if (!reportID) {
        throw new Error('Report ID is required')
      }
      const path = apiRoutes.getComplianceReportNavigation.replace(
        ':reportID',
        String(reportID ?? '')
      )
      const response = await client.get(path)
      return response.data
    },
    enabled: enabled && !!reportID,
    staleTime,
    gcTime,
    retry: 2,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useGetComplianceReportList = (
  {
    page = 1,
    size = 10,
    sortOrders = [],
    filters = []
  }: Record<string, unknown> = {},
  options: QueryOptions<ComplianceReportListData> = {}
) => {
  const client = useApiService()
  const {
    data: currentUser,
    hasRoles,
    hasAnyRole,
    isLoading
  } = useCurrentUser()

  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<ComplianceReportListData>({
    queryKey: ['compliance-reports-list', page, size, sortOrders, filters],
    queryFn: async () => {
      if (hasAnyRole(roles.compliance_reporting, roles.signing_authority)) {
        const orgId = currentUser?.organization?.organizationId
        if (!orgId) {
          throw new Error('Organization ID not found for supplier')
        }

        const response = await client.post(
          apiRoutes.getOrgComplianceReports.replace(
            ':orgID',
            String(orgId ?? '')
          ),
          { page, size, sort_orders: sortOrders, filters }
        )
        return response.data
      } else if (hasRoles(roles.government)) {
        const response = await client.post(apiRoutes.getComplianceReports, {
          page,
          size,
          sort_orders: sortOrders,
          filters
        })
        return response.data
      } else {
        throw new Error(
          'User does not have permission to view compliance reports'
        )
      }
    },
    enabled: enabled && !isLoading,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useGetComplianceReportStatuses = (
  options: QueryOptions<unknown> = {}
) => {
  const client = useApiService()

  const {
    staleTime = STATIC_DATA_STALE_TIME,
    gcTime = STATIC_DATA_STALE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery({
    queryKey: ['compliance-report-statuses'],
    queryFn: async () => {
      const response = await client.get(apiRoutes.getComplianceReportStatuses)
      return response.data
    },
    enabled,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useGetChangeLog = <TData = unknown>(
  { complianceReportGroupUuid, dataType }: Record<string, unknown>,
  options: QueryOptions<TData> = {}
) => {
  const client = useApiService()

  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery({
    queryKey: ['changelog', complianceReportGroupUuid, dataType],
    queryFn: async () => {
      if (!complianceReportGroupUuid || !dataType) {
        throw new Error(
          'Compliance Report Group UUID and Data Type are required'
        )
      }

      const path = apiRoutes.getChangelog
        .replace(
          ':complianceReportGroupUuid',
          String(complianceReportGroupUuid ?? '')
        )
        .replace(':dataType', String(dataType ?? ''))

      const response = await client.get<TData>(path)
      return response.data
    },
    enabled: enabled && !!complianceReportGroupUuid && !!dataType,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useGetAvailableAnalysts = (
  options: QueryOptions<AvailableAnalyst[]> = {}
) => {
  const client = useApiService()

  const {
    staleTime = STATIC_DATA_STALE_TIME,
    gcTime = STATIC_DATA_STALE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery({
    queryKey: ['available-analysts'],
    queryFn: async () => {
      const response = await client.get(apiRoutes.getAvailableAnalysts)
      return response.data
    },
    enabled,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useAssignAnalyst = (
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    invalidateRelatedQueries = true,
    ...restOptions
  } = options

  return useMutation({
    mutationFn: async ({
      reportId,
      assignedAnalystId
    }: Record<string, unknown>) => {
      const path = apiRoutes.assignAnalyst.replace(
        ':reportId',
        String(reportId ?? '')
      )
      return await client.put(path, { assignedAnalystId })
    },
    onSuccess: async (data, variables, context) => {
      if (invalidateRelatedQueries) {
        // More aggressive cache clearing - remove and refetch everything
        queryClient.removeQueries({ queryKey: ['compliance-reports-list'] })
        queryClient.removeQueries({ queryKey: ['compliance-reports'] })
        queryClient.invalidateQueries({
          queryKey: ['compliance-report', variables.reportId]
        })

        // Small delay to ensure backend transaction is committed
        await new Promise((resolve) => setTimeout(resolve, 200))

        // Force refetch of all compliance report list queries with exact matching
        await queryClient.refetchQueries({
          queryKey: ['compliance-reports-list'],
          exact: false,
          type: 'active'
        })

        // Invalidate available analysts list to ensure updated roles are reflected
        queryClient.invalidateQueries({ queryKey: ['available-analysts'] })
      }
      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}
