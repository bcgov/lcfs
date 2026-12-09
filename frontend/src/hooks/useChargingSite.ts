import { omitProperties } from '@/utils/omitProperties'
import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import type { AxiosRequestConfig } from 'axios'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import type {
  QueryOptions,
  PaginationParams,
  ExtMutationOptions
} from './types'
import type {
  ChargingSiteRecord,
  ChargingSiteEquipmentResponse,
  ChargingSiteImportJobSummary
} from '@/views/ChargingSite/types'

// Default cache configuration
const DEFAULT_STALE_TIME = 5 * 60 * 1000 // 5 minutes
const DEFAULT_CACHE_TIME = 10 * 60 * 1000 // 10 minutes
const OPTIONS_STALE_TIME = 60 * 60 * 1000 // 1 hr (options change less frequently)
const JOB_STATUS_STALE_TIME = 0 // Real-time for job status

export const useGetAllocationOrganizations = (
  options: QueryOptions<unknown> = {}
) => {
  const client = useApiService()
  const {
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = omitProperties(options, ['staleTime'])

  return useQuery({
    queryKey: ['allocationOrganizations'],
    queryFn: async () => {
      const response = await client.get(apiRoutes.allocationOrganizationsSearch)
      return response.data
    },
    staleTime: OPTIONS_STALE_TIME,
    gcTime,
    enabled,
    retry: 2,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useGetChargingSiteById = (
  siteId: number | string | undefined | null,
  {
    historyMode = false,
    ...options
  }: { historyMode?: boolean } & QueryOptions<ChargingSiteRecord> = {}
) => {
  const client = useApiService()
  const {
    staleTime = DEFAULT_STALE_TIME,
    gcTime = DEFAULT_CACHE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery({
    queryKey: ['chargingSite', siteId, historyMode],
    queryFn: async () => {
      const response = await client.get<ChargingSiteRecord>(
        apiRoutes.getChargingSite.replace(':siteId', String(siteId ?? '')),
        {
          params: historyMode ? { history_mode: true } : undefined
        }
      )
      return response.data
    },
    staleTime,
    gcTime,
    enabled: enabled && !!siteId,
    retry: 2,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useGetAllChargingSites = (
  pagination: PaginationParams,
  isIDIR: boolean,
  organizationId: number | string | undefined | null,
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
    queryKey: isIDIR
      ? ['chargingSitesAll', pagination]
      : ['chargingSitesByOrg', organizationId, pagination],
    queryFn: async () => {
      const response = await client.post(
        isIDIR
          ? apiRoutes.getAllChargingSites
          : apiRoutes.getAllChargingSitesByOrg.replace(
              ':orgID',
              String(organizationId ?? '')
            ),
        {
          ...pagination
        }
      )
      return response.data
    },
    staleTime,
    gcTime,
    enabled,
    retry: 2,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useSaveChargingSite = (
  organizationId: number | string | undefined | null,
  options: ExtMutationOptions<
    unknown,
    Record<string, unknown> & { chargingSiteId?: number | string | null }
  > = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  const {
    onSuccess,
    onError,
    clearCache = true,
    invalidateRelatedQueries: ignoredInvalidateRelatedQueries,
    ...restOptions
  } = options
  // oxlint-disable-next-line typescript/no-meaningless-void-operator -- Exclude this control flag from the React Query options.
  void ignoredInvalidateRelatedQueries

  return useMutation({
    mutationFn: async (
      data: Record<string, unknown> & {
        chargingSiteId?: number | string | null
      }
    ) => {
      if (!organizationId) {
        throw new Error('Organization ID is required')
      }
      const chargingSiteId = data.chargingSiteId || null
      // Determine operation type
      if (data.deleted) {
        // Delete operation
        if (!chargingSiteId) {
          throw new Error('Charging site ID is required for deletion')
        }
        return await client.delete(
          `${apiRoutes.saveChargingSite.replace(':orgID', String(organizationId ?? ''))}/${chargingSiteId}`,
          data as AxiosRequestConfig
        )
      } else if (data.chargingSiteId) {
        // Update operation (has ID and not explicitly creating)
        return await client.put(
          `${apiRoutes.saveChargingSite.replace(':orgID', String(organizationId ?? ''))}/${chargingSiteId}`,
          data
        )
      } else {
        // Create operation (no ID or explicitly creating)
        return await client.post(
          apiRoutes.saveChargingSite.replace(
            ':orgID',
            String(organizationId ?? '')
          ),
          data
        )
      }
    },
    onSuccess: (data, variables, context) => {
      const responseSiteId = (
        data as { data?: { chargingSiteId?: number | string } }
      )?.data?.chargingSiteId

      // Comprehensive cache invalidation for charging site mutations
      if (clearCache) {
        // Remove all charging site related queries
        queryClient.removeQueries({ queryKey: ['chargingSitesByOrg'] })
        queryClient.removeQueries({ queryKey: ['chargingSitesAll'] })
        queryClient.removeQueries({ queryKey: ['chargingSite'] })
        queryClient.removeQueries({
          queryKey: ['charging-site-equipment-paginated']
        })
      } else {
        // Invalidate all related queries
        queryClient.invalidateQueries({ queryKey: ['chargingSitesByOrg'] })
        queryClient.invalidateQueries({ queryKey: ['chargingSitesAll'] })
        queryClient.invalidateQueries({ queryKey: ['chargingSite'] })
        queryClient.invalidateQueries({
          queryKey: ['charging-site-equipment-paginated']
        })

        // Also invalidate any specific charging site queries
        if (variables.chargingSiteId) {
          queryClient.invalidateQueries({
            queryKey: ['chargingSite', variables.chargingSiteId]
          })
          queryClient.invalidateQueries({
            queryKey: [
              'charging-site-equipment-paginated',
              variables.chargingSiteId
            ]
          })
        }

        if (responseSiteId && responseSiteId !== variables.chargingSiteId) {
          queryClient.invalidateQueries({
            queryKey: ['chargingSite', responseSiteId]
          })
          queryClient.invalidateQueries({
            queryKey: ['charging-site-equipment-paginated', responseSiteId]
          })
        }
      }

      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      // Always invalidate on error to ensure fresh data on retry
      queryClient.invalidateQueries({ queryKey: ['chargingSitesByOrg'] })
      queryClient.invalidateQueries({ queryKey: ['chargingSitesAll'] })
      queryClient.invalidateQueries({ queryKey: ['chargingSite'] })
      queryClient.invalidateQueries({
        queryKey: ['charging-site-equipment-paginated']
      })

      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useChargingSiteStatuses = () => {
  const apiService = useApiService()

  return useQuery({
    queryKey: ['charging-site-statuses'],
    queryFn: () => apiService.get(apiRoutes.getSiteStatuses),
    select: (response) => response.data,
    staleTime: OPTIONS_STALE_TIME,
    retry: 0
  })
}

export const useChargingEquipmentStatuses = () => {
  const apiService = useApiService()

  return useQuery({
    queryKey: ['charging-equipment-statuses'],
    queryFn: () => apiService.get(apiRoutes.getEquipmentStatuses),
    select: (response) => response.data,
    staleTime: OPTIONS_STALE_TIME
  })
}

export interface ChargingSiteName {
  chargingSiteId: number | string
  siteName: string
}

export const useSiteNames = (
  organizationId: number | string | undefined | null = null,
  options: QueryOptions<ChargingSiteName[]> = {}
) => {
  const client = useApiService()
  const { data: currentUser } = useCurrentUser()
  const {
    staleTime = OPTIONS_STALE_TIME,
    enabled = true,
    ...restOptions
  } = options

  return useQuery<ChargingSiteName[]>({
    queryKey: ['site-names', organizationId],
    queryFn: async () => {
      const isIDIR = currentUser?.roles?.some(
        (role: { name?: string }) => role.name === 'Government'
      )
      const url =
        isIDIR && organizationId
          ? `/charging-sites/names?organization_id=${organizationId}`
          : '/charging-sites/names'
      const response = await client.get(url)
      return response.data
    },
    staleTime,
    enabled: enabled && !!currentUser,
    ...restOptions
  })
}

export const useUpdateChargingSiteStatus = (
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const apiService = useApiService()
  const queryClient = useQueryClient()
  const { onSuccess, onError, ...restOptions } = options

  return useMutation({
    mutationFn: async ({ siteId, newStatus }: Record<string, unknown>) => {
      if (!siteId) {
        throw new Error('Charging site ID is required')
      }
      const response = await apiService.patch(
        apiRoutes.updateChargingSiteStatus.replace(':siteId', String(siteId)),
        { new_status: newStatus }
      )
      return response.data
    },
    onSuccess: (data, variables) => {
      const siteId = variables?.siteId
      if (siteId) {
        queryClient.invalidateQueries({ queryKey: ['chargingSite', siteId] })
        queryClient.invalidateQueries({
          queryKey: ['charging-site-equipment-paginated', siteId]
        })
        queryClient.invalidateQueries({ queryKey: ['chargingSitesByOrg'] })
        queryClient.invalidateQueries({ queryKey: ['chargingSitesAll'] })
      }
      onSuccess?.(data, variables, undefined)
    },
    onError,
    retry: 0,
    ...restOptions
  })
}

export const useBulkUpdateEquipmentStatus = (
  options: ExtMutationOptions<
    unknown,
    {
      siteId?: number | string
      equipmentIds?: Array<number | string>
      equipment_ids?: Array<number | string>
      newStatus?: string
      new_status?: string
    }
  > = {}
) => {
  const apiService = useApiService()
  const queryClient = useQueryClient()

  const { onSuccess, onError, invalidateAll = true, ...restOptions } = options

  return useMutation({
    mutationFn: (vars) => {
      const { siteId } = vars || {}
      // Validate siteId before making the API call
      if (!siteId || siteId === 'undefined') {
        throw new Error('Invalid charging site ID provided')
      }

      // Support both snake_case and camelCase from callers
      const equipmentIds = vars?.equipmentIds || vars?.equipment_ids || []
      const newStatus = vars?.newStatus || vars?.new_status

      return apiService.post(
        apiRoutes.bulkUpdateEquipmentStatus.replace(
          ':siteId',
          String(siteId ?? '')
        ),
        {
          equipment_ids: equipmentIds,
          new_status: newStatus
        }
      )
    },
    onSuccess: (data, variables, context) => {
      const { siteId } = variables

      if (invalidateAll) {
        // Comprehensive cache invalidation - invalidate all related queries

        // 1. Invalidate specific and general charging site queries
        queryClient.invalidateQueries({
          queryKey: ['chargingSite', siteId]
        })
        queryClient.invalidateQueries({
          queryKey: ['chargingSite']
        })
        // 2. Invalidate equipment pagination queries for this site
        queryClient.invalidateQueries({
          queryKey: ['charging-site-equipment-paginated', siteId]
        })
        queryClient.invalidateQueries({
          queryKey: ['charging-site-equipment-paginated']
        })
        // 3. Invalidate all charging sites list queries (both IDIR and org)
        queryClient.invalidateQueries({
          queryKey: ['chargingSitesAll']
        })
        queryClient.invalidateQueries({
          queryKey: ['chargingSitesByOrg']
        })
      } else {
        // Minimal invalidation - just the specific queries
        queryClient.invalidateQueries({
          queryKey: ['chargingSite', siteId]
        })
        queryClient.invalidateQueries({
          queryKey: ['charging-site-equipment-paginated', siteId]
        })
      }

      // Call custom success handler
      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      console.error('Failed to bulk update equipment status:', error)

      // On error, invalidate queries to ensure we have fresh data
      const { siteId } = variables || {}

      if (siteId && siteId !== 'undefined') {
        queryClient.invalidateQueries({
          queryKey: ['chargingSite', siteId]
        })
        queryClient.invalidateQueries({
          queryKey: ['charging-site-equipment-paginated', siteId]
        })
      }

      // Call custom error handler
      onError?.(error, variables, context)
    },
    // Tests expect immediate error without retries
    retry: 0,
    ...restOptions
  })
}

export const useChargingSiteEquipmentPaginated = (
  siteId: number | string | undefined | null,
  paginationOptions: PaginationParams,
  { historyMode = false, ...options }: Record<string, unknown> = {}
) => {
  const apiService = useApiService()

  return useQuery({
    queryKey: [
      'charging-site-equipment-paginated',
      siteId,
      paginationOptions,
      historyMode
    ],
    queryFn: async () => {
      // Validate siteId before making the API call
      if (!siteId || siteId === 'undefined') {
        throw new Error('Invalid site ID provided')
      }

      const url = `/charging-sites/${siteId}/equipment/list-all`
      const payload = {
        page: paginationOptions?.page ?? 1,
        size: paginationOptions?.size ?? 10,
        sortOrders: paginationOptions?.sortOrders ?? [],
        filters: paginationOptions?.filters ?? []
      }

      const response = await apiService.post<ChargingSiteEquipmentResponse>(
        url,
        payload,
        {
          params: historyMode ? { history_mode: true } : undefined
        }
      )

      // For these tests, return data as-is
      return response.data
    },
    enabled: !!siteId && siteId !== 'undefined',
    staleTime: 0,
    retry: (_failureCount, error) => {
      // Don't retry if it's a validation error about invalid site ID
      if (
        error?.message?.includes('Invalid site ID') ||
        (error as { response?: { status?: number } })?.response?.status === 400
      ) {
        return false
      }
      return false
    },
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 5000),
    ...options
  })
}

// Charging site import/export hooks
export const useImportChargingSites = (
  _organizationId: number | string | undefined | null,
  options: ExtMutationOptions<
    unknown,
    { file: File; isOverwrite: boolean }
  > = {}
) => {
  const client = useApiService()

  const { onSuccess, onError, ...restOptions } = options

  return useMutation({
    mutationFn: async ({
      file,
      isOverwrite
    }: {
      file: File
      isOverwrite: boolean
    }) => {
      if (!file) {
        throw new Error('File is required for import')
      }

      const formData = new FormData()
      formData.append('file', file)
      formData.append('filename', file.name)
      formData.append('overwrite', isOverwrite as unknown as string)

      return await client.post(apiRoutes.importChargingSites, formData, {
        headers: {
          accept: 'application/json',
          'Content-Type': 'multipart/form-data'
        }
      })
    },
    onSuccess: (data, variables, context) => {
      onSuccess?.(data, variables, context)
    },
    onError: (error, variables, context) => {
      onError?.(error, variables, context)
    },
    ...restOptions
  })
}

export const useGetChargingSitesImportJobStatus = (
  jobId: string | undefined | null,
  options: QueryOptions<ChargingSiteImportJobSummary> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  const {
    staleTime = JOB_STATUS_STALE_TIME,
    gcTime = 1 * 60 * 1000,
    enabled = true,
    refetchInterval = 2000,
    ...restOptions
  } = options

  return useQuery({
    queryKey: ['chargingSitesImportJobStatus', jobId],
    queryFn: async () => {
      const response = await client.get<ChargingSiteImportJobSummary>(
        apiRoutes.getImportChargingSitesJobStatus.replace(
          ':jobID',
          String(jobId ?? '')
        )
      )
      return response.data
    },
    staleTime,
    gcTime,
    enabled: enabled && !!jobId,
    refetchInterval: (data) => {
      const responseData = (
        data as
          | {
              state?: { data?: { status?: string; progress?: number } }
            }
          | undefined
      )?.state?.data
      // Stop polling when job is complete or failed
      if (
        responseData?.status === 'Import process completed.' ||
        responseData?.status === 'Import process failed.' ||
        responseData?.progress === 100
      ) {
        // Invalidate charging site queries when job completes successfully
        if (
          responseData?.progress === 100 &&
          responseData?.status === 'Import process completed.'
        ) {
          queryClient.invalidateQueries({ queryKey: ['chargingSitesByOrg'] })
          queryClient.invalidateQueries({ queryKey: ['chargingSite'] })
          queryClient.invalidateQueries({ queryKey: ['chargingSitesAll'] })
        }
        return false
      }
      return refetchInterval as number | false
    },
    retry: 2,
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
    ...restOptions
  })
}

export const useInvalidateChargingSiteQueries = () => {
  const queryClient = useQueryClient()

  return {
    invalidateAll: () => {
      queryClient.invalidateQueries({ queryKey: ['chargingSite'] })
      queryClient.invalidateQueries({ queryKey: ['chargingSitesByOrg'] })
      queryClient.invalidateQueries({ queryKey: ['chargingSitesAll'] })
      queryClient.invalidateQueries({
        queryKey: ['charging-site-equipment-paginated']
      })
      queryClient.invalidateQueries({ queryKey: ['charging-site-statuses'] })
    },
    invalidateForSite: (siteId: unknown) => {
      queryClient.invalidateQueries({ queryKey: ['chargingSite', siteId] })
      queryClient.invalidateQueries({
        queryKey: ['charging-site-equipment-paginated', siteId]
      })
    },
    invalidateForOrganization: (orgId: unknown) => {
      queryClient.invalidateQueries({ queryKey: ['chargingSitesByOrg', orgId] })
    },
    // Add method to invalidate all lists
    invalidateAllLists: () => {
      queryClient.invalidateQueries({ queryKey: ['chargingSitesByOrg'] })
      queryClient.invalidateQueries({ queryKey: ['chargingSitesAll'] })
    }
  }
}
