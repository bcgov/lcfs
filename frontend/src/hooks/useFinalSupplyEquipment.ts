import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import {
  type QueryClient,
  type UseMutationOptions,
  useMutation,
  useQuery,
  useQueryClient
} from '@tanstack/react-query'
import { invalidateComplianceReportRelatedQueries } from './reportQueryInvalidation'
import type {
  QueryOptions,
  PaginationParams,
  ExtMutationOptions
} from './types'
import type { FinalSupplyEquipmentOptions } from '@/types/schema'

export interface FinalSupplyEquipmentRow extends Record<string, unknown> {
  id?: number | string
  chargingEquipmentId?: number | string
  chargingEquipmentComplianceId?: number | string | null
  complianceReportId?: number | string | null
  complianceReportGroupUuid?: string | null
  chargingEquipmentVersion?: number
  complianceNotes?: string | null
  organizationId?: number | string | null
  isActive?: boolean
  supplyFromDate?: string | null
  supplyToDate?: string | null
  kwhUsage?: number | null
  powerOutput?: number | null
  [key: string]: unknown
}

export interface FinalSupplyEquipmentListResponse extends Record<
  string,
  unknown
> {
  finalSupplyEquipments: FinalSupplyEquipmentRow[]
}

export interface FinalSupplyEquipmentImportJobStatus {
  progress: number
  status: string
  created: number
  skipped?: number
  rejected: number
  errors: string[]
}

export interface FSEReportingListResponse extends Record<string, unknown> {
  finalSupplyEquipments?: FinalSupplyEquipmentRow[] | null
  pagination?: { total: number; page: number; size: number }
  totalKwhUsage?: number | null
  hasChargingEquipment?: boolean
}

export interface FSEImportJobStatus {
  progress: number
  status: string
  created: number
  skipped?: number
  rejected: number
  errors: string[]
}

interface FSEMapResponse extends Record<string, unknown> {
  finalSupplyEquipments: Array<{
    [key: string]: unknown
    chargingEquipmentId?: string | number | null
    chargingSiteId?: string | number | null
    siteName?: string
    organizationName?: string
    latitude?: string | number | null
    longitude?: string | number | null
    siteLatitude?: string | number | null
    siteLongitude?: string | number | null
    registrationNumber?: string | number | null
    serialNumber?: string | number | null
    manufacturer?: string
    model?: string
    levelOfEquipmentName?: string
    ports?: string | number | null
    status?: string
    intendedUses?: unknown[]
    intendedUsers?: unknown[]
    streetAddress?: string
    city?: string
    postalCode?: string
  }>
  pagination?: { total: number; page: number; size: number }
  totalCount?: number
}

interface ChargingSitesMapResponse extends Record<string, unknown> {
  chargingSites: Array<{
    [key: string]: unknown
    chargingSiteId?: string | number | null
    siteName?: string
    organizationName?: string
    latitude?: string | number | null
    longitude?: string | number | null
    streetAddress?: string
    city?: string
    postalCode?: string
    status?: string | { status?: string } | null
  }>
  pagination?: { total: number; page: number; size: number }
  totalCount?: number
}

interface EquipmentPayload extends Record<string, unknown> {
  id?: number | string
  levelOfEquipment?: string | { name: string }
  chargingEquipmentComplianceId?: number | string
}

type ImportHookCallbacks<TVariables> = Omit<
  UseMutationOptions<unknown, Error, TVariables>,
  'mutationFn'
> & {
  invalidateRelatedQueries?: boolean
}

interface ImportVariables {
  file: File
  isOverwrite?: boolean | string
}

// Default cache configuration
const DEFAULT_STALE_TIME = 5 * 60 * 1000 // 5 minutes
const DEFAULT_CACHE_TIME = 10 * 60 * 1000 // 10 minutes
const OPTIONS_STALE_TIME = 30 * 60 * 1000 // 30 minutes (options change less frequently)
const JOB_STATUS_STALE_TIME = 0 // Real-time for job status

export const useFinalSupplyEquipmentOptions = (
  options: QueryOptions<FinalSupplyEquipmentOptions> = {}
) => {
  const client = useApiService()

  const {
    staleTime = OPTIONS_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<FinalSupplyEquipmentOptions>({
    queryKey: ['final-supply-equipment-options'],
    queryFn: async () => {
      const response = await client.get(apiRoutes.finalSupplyEquipmentOptions)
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

export const useGetFinalSupplyEquipments = (
  complianceReportId: number | string | undefined | null,
  pagination: PaginationParams = {},
  options: QueryOptions<FinalSupplyEquipmentListResponse> = {}
) => {
  const client = useApiService()

  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<FinalSupplyEquipmentListResponse>({
    queryKey: ['final-supply-equipments', complianceReportId, pagination],
    queryFn: async () => {
      if (!complianceReportId) {
        throw new Error('Compliance report ID is required')
      }

      const response = await client.post(
        apiRoutes.getAllFinalSupplyEquipments,
        { complianceReportId, ...pagination }
      )
      return response.data
    },
    enabled: enabled && !!complianceReportId,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useSaveFinalSupplyEquipment = (
  complianceReportId: number | string | undefined | null,
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    invalidateRelatedQueries = true,
    clearCache = false,
    ...restOptions
  } = options

  return useMutation({
    mutationFn: async (data: EquipmentPayload) => {
      if (!complianceReportId) {
        throw new Error('Compliance report ID is required')
      }

      const modifiedData = {
        ...data,
        levelOfEquipment:
          typeof data.levelOfEquipment === 'string'
            ? data.levelOfEquipment
            : data.levelOfEquipment?.name || data.levelOfEquipment,
        complianceReportId
      }

      return await client.post(
        apiRoutes.saveFinalSupplyEquipments,
        modifiedData
      )
    },
    onSuccess: (data, variables, context) => {
      if (clearCache) {
        queryClient.removeQueries({
          queryKey: ['final-supply-equipments', complianceReportId]
        })
      } else {
        // Invalidate all variations of final supply equipment queries for this report
        queryClient.invalidateQueries({
          predicate: (query) => {
            return (
              query.queryKey[0] === 'final-supply-equipments' &&
              query.queryKey[1] === complianceReportId
            )
          }
        })
      }

      if (invalidateRelatedQueries) {
        invalidateComplianceReportRelatedQueries(
          queryClient,
          complianceReportId
        )
      }

      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      // Invalidate on error to ensure fresh data on retry
      queryClient.invalidateQueries({
        predicate: (query) => {
          return (
            query.queryKey[0] === 'final-supply-equipments' &&
            query.queryKey[1] === complianceReportId
          )
        }
      })

      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useUpdateFinalSupplyEquipment = (
  complianceReportId: number | string | undefined | null,
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    invalidateRelatedQueries = true,
    clearCache = false,
    ...restOptions
  } = options

  return useMutation({
    mutationFn: async (data: EquipmentPayload) => {
      if (!complianceReportId) {
        throw new Error('Compliance report ID is required')
      }
      if (!data?.id) {
        throw new Error('Equipment ID is required for update')
      }

      const modifiedData = {
        ...data,
        levelOfEquipment:
          typeof data.levelOfEquipment === 'string'
            ? data.levelOfEquipment
            : data.levelOfEquipment?.name || data.levelOfEquipment,
        complianceReportId
      }

      return await client.put(
        `${apiRoutes.saveFinalSupplyEquipments}/${data.id}`,
        modifiedData
      )
    },
    onSuccess: (data, variables, context) => {
      if (clearCache) {
        queryClient.removeQueries({
          queryKey: ['final-supply-equipments', complianceReportId]
        })
      } else {
        queryClient.invalidateQueries({
          predicate: (query) => {
            return (
              query.queryKey[0] === 'final-supply-equipments' &&
              query.queryKey[1] === complianceReportId
            )
          }
        })
      }

      if (invalidateRelatedQueries) {
        invalidateComplianceReportRelatedQueries(
          queryClient,
          complianceReportId
        )
      }

      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      queryClient.invalidateQueries({
        predicate: (query) => {
          return (
            query.queryKey[0] === 'final-supply-equipments' &&
            query.queryKey[1] === complianceReportId
          )
        }
      })

      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useDeleteFinalSupplyEquipment = (
  complianceReportId: number | string | undefined | null,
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
    mutationFn: async (equipmentId: unknown) => {
      if (!complianceReportId) {
        throw new Error('Compliance report ID is required')
      }
      if (!equipmentId) {
        throw new Error('Equipment ID is required for deletion')
      }

      return await client.delete(
        `${apiRoutes.saveFinalSupplyEquipments}/${equipmentId}`
      )
    },
    onSuccess: (data, variables, context) => {
      // Always invalidate after deletion to ensure removed item is gone from cache
      queryClient.invalidateQueries({
        predicate: (query) => {
          return (
            query.queryKey[0] === 'final-supply-equipments' &&
            query.queryKey[1] === complianceReportId
          )
        }
      })

      if (invalidateRelatedQueries) {
        invalidateComplianceReportRelatedQueries(
          queryClient,
          complianceReportId
        )
      }

      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      queryClient.invalidateQueries({
        predicate: (query) => {
          return (
            query.queryKey[0] === 'final-supply-equipments' &&
            query.queryKey[1] === complianceReportId
          )
        }
      })

      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useImportFinalSupplyEquipment = (
  complianceReportId: number | string | undefined | null,
  options: ImportHookCallbacks<ImportVariables> = {}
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
      file,
      isOverwrite
    }: {
      file: File
      isOverwrite?: boolean | string
    }) => {
      if (!complianceReportId) {
        throw new Error('Compliance report ID is required')
      }
      if (!file) {
        throw new Error('File is required for import')
      }

      const path = apiRoutes.importFinalSupplyEquipments.replace(
        ':reportID',
        String(complianceReportId ?? '')
      )

      const formData = new FormData()
      formData.append('file', file)
      formData.append('filename', file.name)
      formData.append('overwrite', String(isOverwrite))

      return await client.post(path, formData, {
        headers: {
          accept: 'application/json',
          'Content-Type': 'multipart/form-data'
        }
      })
    },
    onSuccess: (data, variables, onMutateResult, context) => {
      // Invalidate all final supply equipment queries for this report
      queryClient.invalidateQueries({
        predicate: (query) => {
          return (
            query.queryKey[0] === 'final-supply-equipments' &&
            query.queryKey[1] === complianceReportId
          )
        }
      })

      if (invalidateRelatedQueries) {
        invalidateComplianceReportRelatedQueries(
          queryClient,
          complianceReportId
        )
      }
      onSuccess?.(data, variables, onMutateResult, context)
    },
    onError: (error, variables, onMutateResult, context) => {
      onError?.(error, variables, onMutateResult, context)
    },
    ...restOptions
  })
}

export const useGetFinalSupplyEquipmentImportJobStatus = (
  jobID: string | number | undefined | null,
  options: QueryOptions<FinalSupplyEquipmentImportJobStatus> = {}
) => {
  const client = useApiService()

  const {
    staleTime = JOB_STATUS_STALE_TIME,
    gcTime = 1 * 60 * 1000, // 1 minute cache for job status
    enabled = true,
    refetchInterval = 2000, // Poll every 2 seconds for active jobs
    ...restOptions
  } = options

  return useQuery<FinalSupplyEquipmentImportJobStatus>({
    queryKey: ['import-job-status', 'final-supply-equipment', jobID],
    queryFn: async () => {
      if (!jobID) {
        throw new Error('Job ID is required')
      }

      const response = await client.get(
        apiRoutes.getImportFinalSupplyEquipmentsJobStatus.replace(
          ':jobID',
          String(jobID ?? '')
        )
      )
      return response.data
    },
    enabled: enabled && !!jobID,
    staleTime,
    gcTime,
    refetchInterval: (data) => {
      // Stop polling when job is complete or failed
      if (
        (data?.state?.data as { status?: string } | undefined)?.status ===
          'completed' ||
        (data?.state?.data as { status?: string } | undefined)?.status ===
          'failed'
      ) {
        return false
      }
      return refetchInterval as number | false
    },
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useGetFSEReportingList = (
  complianceReportId: number | string | undefined | null,
  pagination: PaginationParams = {
    page: 1,
    size: 10,
    filters: [],
    sort_orders: []
  },
  options: QueryOptions<FSEReportingListResponse> = {},
  organizationId: number | string | undefined | null = null,
  mode?: string,
  source?: string
) => {
  const client = useApiService()

  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<FSEReportingListResponse>({
    queryKey: [
      'fse-reporting-list',
      complianceReportId,
      organizationId,
      pagination,
      mode,
      source
    ],
    queryFn: async () => {
      if (!organizationId) {
        throw new Error('Organization ID is required')
      }

      // Build query params conditionally
      const queryParams = new URLSearchParams()

      if (organizationId) {
        queryParams.append('organizationId', String(organizationId ?? ''))
      }

      if (complianceReportId) {
        queryParams.append(
          'complianceReportId',
          String(complianceReportId ?? '')
        )
      }
      if (mode) {
        queryParams.append('mode', mode)
      }
      if (source) {
        queryParams.append('source', source)
      }

      const queryString = queryParams.toString()
      const url = `/final-supply-equipments/reporting/list${queryString ? `?${queryString}` : ''}`

      const response = await client.post(url, pagination)
      return response.data
    },
    enabled: enabled && !!organizationId,
    staleTime,
    gcTime,
    retry: 3,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

// A report's versions share FSE reporting rows: the report page of every
// version can show a change saved on one of them. Refresh all the lists.
export const invalidateFseReportingLists = (queryClient: QueryClient) =>
  queryClient.invalidateQueries({ queryKey: ['fse-reporting-list'] })

export const useSaveFSEReporting = (
  organizationId: number | string | undefined | null,
  complianceReportId: number | string | undefined | null,
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    invalidateRelatedQueries = true,
    clearCache = false,
    ...restOptions
  } = options

  return useMutation({
    mutationFn: async (
      data: FinalSupplyEquipmentRow | FinalSupplyEquipmentRow[]
    ) => {
      if (!organizationId) {
        throw new Error('Organization ID is required')
      }
      if (!complianceReportId) {
        throw new Error('Compliance report ID is required')
      }

      // Handle batch operations for multiple selected rows
      if (Array.isArray(data)) {
        return await client.post(apiRoutes.saveFSEReportingBatch, {
          fseReports: [...data],
          complianceReportId,
          organizationId
        })
      }

      const chargingEquipmentComplianceId =
        data.chargingEquipmentComplianceId || null

      // UPDATE operation (has ID)
      if (chargingEquipmentComplianceId) {
        return await client.put(
          `/final-supply-equipments/reporting/${chargingEquipmentComplianceId}`,
          { ...data }
        )
      }

      // CREATE operation (no ID yet — row from view with no compliance record)
      return await client.post(apiRoutes.saveFSEReportingBatch, {
        fseReports: [data],
        complianceReportId,
        organizationId
      })
    },
    onSuccess: (data, variables, context) => {
      if (clearCache) {
        // Remove all FSE reporting queries from cache
        queryClient.removeQueries({
          queryKey: ['fse-reporting-list']
        })
      } else {
        invalidateFseReportingLists(queryClient)
      }

      if (invalidateRelatedQueries) {
        // Invalidate compliance report related queries
        invalidateComplianceReportRelatedQueries(
          queryClient,
          complianceReportId
        )
        queryClient.invalidateQueries({
          queryKey: ['final-supply-equipments', complianceReportId]
        })
      }

      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      // Invalidate on error to ensure fresh data on retry
      invalidateFseReportingLists(queryClient)

      onError?.(error, variables, context)
    },
    retry: 0,
    ...restOptions
  })
}

export const useDeleteFSEReportingBatch = (
  complianceReportId: number | string | undefined | null,
  organizationId: number | string | undefined | null = null,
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
    mutationFn: async (reportingIds: unknown) => {
      if (!Array.isArray(reportingIds) || reportingIds.length === 0) {
        throw new Error('Reporting IDs array is required')
      }

      return await client.delete(apiRoutes.saveFSEReportingBatch, {
        data: { reportingIds, complianceReportId, organizationId }
      })
    },
    onSuccess: (data, variables, context) => {
      invalidateFseReportingLists(queryClient)

      if (invalidateRelatedQueries) {
        // Invalidate compliance report related queries
        invalidateComplianceReportRelatedQueries(
          queryClient,
          complianceReportId
        )
        queryClient.invalidateQueries({
          queryKey: ['final-supply-equipments', complianceReportId]
        })
      }

      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      // Invalidate on error to ensure fresh data on retry
      invalidateFseReportingLists(queryClient)

      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useUpdateFSEReportingActiveStatus = (
  complianceReportId: number | string | undefined | null,
  organizationId: number | string | undefined | null = null,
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
    mutationFn: async ({ reportingIds, isActive }: Record<string, unknown>) => {
      if (!Array.isArray(reportingIds) || reportingIds.length === 0) {
        throw new Error('Reporting IDs array is required')
      }
      if (typeof isActive !== 'boolean') {
        throw new Error('isActive flag is required')
      }

      return await client.patch(apiRoutes.updateFSEReportingActiveStatus, {
        reportingIds,
        isActive,
        complianceReportId,
        organizationId
      })
    },
    onSuccess: (data, variables, context) => {
      invalidateFseReportingLists(queryClient)

      if (invalidateRelatedQueries) {
        invalidateComplianceReportRelatedQueries(
          queryClient,
          complianceReportId
        )
      }

      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      invalidateFseReportingLists(queryClient)
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useSetFSEReportingDefaultDates = (
  complianceReportId: number | string | undefined | null,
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
    mutationFn: async (data: EquipmentPayload) => {
      return await client.post(
        '/final-supply-equipments/reporting/set-default',
        data
      )
    },
    onSuccess: (data, variables, context) => {
      invalidateFseReportingLists(queryClient)

      if (invalidateRelatedQueries) {
        invalidateComplianceReportRelatedQueries(
          queryClient,
          complianceReportId
        )
      }

      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

/**
 * Hook to fetch all charging sites for the map view
 */
export const useGetAllChargingSitesForMap = (
  organizationId: number | string | undefined | null,
  options: QueryOptions<ChargingSitesMapResponse> = {}
) => {
  const client = useApiService()

  const {
    staleTime = 5 * 60 * 1000,
    gcTime = 10 * 60 * 1000,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<ChargingSitesMapResponse>({
    queryKey: ['charging-sites-map-data', organizationId],
    queryFn: async () => {
      const requestBody: PaginationParams & {
        organization_id?: number | string
      } = {
        page: 1,
        size: 10000,
        filters: [],
        sort_orders: []
      }

      const endpoint = organizationId
        ? `/charging-sites/organization/${organizationId}/list-all`
        : '/charging-sites/list-all'

      const response = await client.post(endpoint, requestBody)

      return {
        chargingSites:
          response.data?.chargingSites || response.data?.charging_sites || [],
        pagination: response.data?.pagination,
        totalCount: response.data?.pagination?.total || 0
      }
    },
    enabled,
    staleTime,
    gcTime,
    retry: 2,
    retryDelay: 1000,
    ...restOptions
  })
}

/**
 * Hook to fetch ALL FSE/Charging Equipment data for the map view.
 */
export const useGetAllFSEForMap = (
  complianceReportId: number | string | undefined | null,
  organizationId: number | string | undefined | null,
  options: QueryOptions<FSEMapResponse> = {}
) => {
  const client = useApiService()

  const {
    staleTime = 5 * 60 * 1000, // 5 minutes - map data doesn't change frequently
    gcTime = 10 * 60 * 1000, // 10 minutes
    enabled = true,
    ...restOptions
  } = options

  return useQuery<FSEMapResponse>({
    queryKey: ['fse-map-data', complianceReportId, organizationId],
    queryFn: async () => {
      // Organization is mandatory only when we're scoped to a specific report
      if (complianceReportId && !organizationId) {
        throw new Error('Organization ID is required when viewing a report')
      }

      // If we have a compliance report ID, use the FSE reporting endpoint
      if (complianceReportId) {
        const params = new URLSearchParams({
          organizationId: String(organizationId),
          complianceReportId: String(complianceReportId),
          mode: 'summary'
        })

        const response = await client.post(
          `/final-supply-equipments/reporting/list?${params}`,
          { page: 1, size: 10000, filters: [], sort_orders: [] }
        )

        // Transform FSE reporting data to consistent camelCase format
        const items = response.data?.finalSupplyEquipments || []
        return {
          finalSupplyEquipments: items.map((eq: Record<string, unknown>) => ({
            chargingEquipmentId:
              eq.charging_equipment_id || eq.chargingEquipmentId,
            chargingSiteId: eq.charging_site_id || eq.chargingSiteId,
            siteName: eq.site_name || eq.siteName,
            organizationName: eq.organization_name || eq.organizationName,
            latitude: eq.latitude,
            longitude: eq.longitude,
            // Charging site coordinates (from the site itself, not equipment)
            siteLatitude: eq.siteLatitude || eq.site_latitude,
            siteLongitude: eq.siteLongitude || eq.site_longitude,
            registrationNumber: eq.registration_number || eq.registrationNumber,
            serialNumber: eq.serial_number || eq.serialNumber,
            manufacturer: eq.manufacturer,
            model: eq.model,
            levelOfEquipmentName: eq.level_of_equipment || eq.levelOfEquipment,
            ports: eq.ports,
            status: eq.status || 'Draft',
            intendedUses: eq.intended_uses || eq.intendedUses || [],
            intendedUsers: eq.intended_users || eq.intendedUsers || [],
            streetAddress: eq.street_address || eq.streetAddress,
            city: eq.city,
            postalCode: eq.postal_code || eq.postalCode
          })),
          pagination: response.data?.pagination,
          totalCount: response.data?.pagination?.total || items.length
        }
      }

      // Fetch all charging equipment (optionally filtered by organization)
      const requestBody: PaginationParams & {
        organization_id?: number | string
      } = {
        page: 1,
        size: 10000,
        filters: [],
        sort_orders: []
      }

      if (organizationId) {
        requestBody.organization_id = organizationId
      }

      const response = await client.post(
        '/charging-equipment/list',
        requestBody
      )

      // Transform API response - handle both camelCase and snake_case
      const items = response.data?.items || []

      return {
        finalSupplyEquipments: items.map((eq: Record<string, unknown>) => ({
          chargingEquipmentId:
            eq.chargingEquipmentId || eq.charging_equipment_id,
          chargingSiteId: eq.chargingSiteId || eq.charging_site_id,
          registrationNumber:
            eq.registrationNumber ||
            eq.registration_number ||
            eq.equipment_number,
          organizationName: eq.organizationName || eq.organization_name,
          siteName: eq.siteName || eq.site_name,
          latitude: eq.latitude,
          longitude: eq.longitude,
          // Charging site coordinates (from the site itself, not equipment)
          siteLatitude: eq.siteLatitude || eq.site_latitude,
          siteLongitude: eq.siteLongitude || eq.site_longitude,
          levelOfEquipmentName:
            eq.levelOfEquipmentName || eq.level_of_equipment_name,
          ports: eq.ports,
          serialNumber: eq.serialNumber || eq.serial_number,
          manufacturer: eq.manufacturer,
          model: eq.model,
          version: eq.version,
          status: eq.status,
          intendedUses: eq.intendedUses || eq.intended_uses || [],
          intendedUsers: eq.intendedUsers || eq.intended_users || [],
          streetAddress: eq.streetAddress || eq.street_address,
          city: eq.city || eq.town || eq.locality,
          postalCode: eq.postalCode || eq.postal_code,
          createdDate: eq.createdDate || eq.created_date,
          updatedDate: eq.updatedDate || eq.updated_date
        })),
        pagination: response.data?.pagination,
        totalCount: response.data?.pagination?.total || items.length
      }
    },
    enabled: enabled && (complianceReportId ? !!organizationId : true),
    staleTime,
    gcTime,
    retry: 2,
    retryDelay: 1000,
    ...restOptions
  })
}

/**
 * Mutation hook to upload an FSE bulk-update Excel file.
 * Matches the calling convention expected by ImportDialog:
 *   importHook(complianceReportId, { onSuccess, onError })
 *   importFile({ file, isOverwrite })
 */
export const useImportFSEReportingUpdate = (
  complianceReportId: number | string | undefined | null,
  options: ImportHookCallbacks<ImportVariables> = {}
) => {
  const client = useApiService()
  const { onSuccess, onError, ...restOptions } = options

  return useMutation({
    mutationFn: async ({ file }: ImportVariables) => {
      if (!complianceReportId) {
        throw new Error('Compliance report ID is required')
      }
      const formData = new FormData()
      formData.append('file', file)

      const url = apiRoutes.fseReportingBulkUpdate.replace(
        ':reportID',
        String(complianceReportId ?? '')
      )
      const response = await client.post(url, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      return response.data
    },
    onSuccess,
    onError,
    retry: 0,
    ...restOptions
  })
}

/**
 * Query hook to poll the progress of an FSE bulk-update import job.
 * Automatically stops polling when progress reaches 100.
 */
export const useGetFSEReportingUpdateJobStatus = (
  jobId: string | number | undefined | null,
  options: QueryOptions<FSEImportJobStatus> = {}
) => {
  const client = useApiService()
  const { enabled = true, ...restOptions } = options

  return useQuery<FSEImportJobStatus>({
    queryKey: ['fse-reporting-bulk-update-status', jobId],
    queryFn: async () => {
      const url = apiRoutes.fseReportingBulkUpdateStatus.replace(
        ':jobID',
        String(jobId ?? '')
      )
      const response = await client.get(url)
      return response.data
    },
    enabled: enabled && !!jobId,
    refetchInterval: (data) => {
      if (
        !data ||
        ((data?.state?.data as { progress?: number } | undefined)?.progress ??
          0) >= 100
      )
        return false
      return 300
    },
    staleTime: 0,
    retry: 2,
    ...restOptions
  })
}
