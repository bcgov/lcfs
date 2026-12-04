import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { AxiosResponse } from 'axios'
import type {
  QueryOptions,
  PaginationParams,
  ExtMutationOptions
} from './types'
import type { OptionsData } from '@/types/schema'
import type { BCPaginationOptions } from '@/components/BCDataGrid/types'

export interface FuelCodeListResponse {
  pagination?: BCPaginationOptions
  fuelCodes: Array<{
    fuelCodeId: number | string
    [key: string]: unknown
  }>
  [key: string]: unknown
}

export interface FuelCodeOptionsData extends OptionsData {
  fuelCodePrefixes?: Array<{
    fuelCodePrefixId: number
    prefix: string
    nextFuelCode?: string
  }>
}

export interface FuelCodeDetailData {
  id?: string
  fuelCodeId?: number | null
  fuelSuffix: string
  fuelCodeStatus: { status: import('@/constants/statuses').FuelCodeStatus }
  feedstockFuelTransportModes?: Array<{
    feedstockFuelTransportMode: { transportMode: string }
    distance?: number | null
  }> | null
  finishedFuelTransportModes?: Array<{
    finishedFuelTransportMode: { transportMode: string }
    distance?: number | null
  }> | null
  notes?: string | null
  isNotesRequired?: boolean
  canEditCi?: boolean
  legacyLockReason?: 'CI_APPLICATION' | 'NOT_APPROVED' | null
  openCiApplicationId?: number | null
  [key: string]: unknown
}

export const useFuelCodeOptions = (
  _params: Record<string, unknown> = {},
  options: QueryOptions<FuelCodeOptionsData> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: ['fuel-code-options'],
    queryFn: async () => (await client.get(apiRoutes.fuelCodeOptions)).data,
    staleTime: 5 * 60 * 1000, // 5 minutes
    gcTime: 30 * 60 * 1000, // 30 minutes
    ...options
  })
}

export const useGetFuelCode = (
  fuelCodeID: unknown = undefined,
  options: QueryOptions<FuelCodeDetailData> = {}
) => {
  const client = useApiService()
  return useQuery({
    enabled: !!fuelCodeID,
    queryKey: ['fuel-code', fuelCodeID],
    queryFn: async () => {
      return (
        await client.get(
          apiRoutes.getFuelCode.replace(':fuelCodeId', String(fuelCodeID ?? ''))
        )
      ).data
    },
    staleTime: 2 * 60 * 1000, // 2 minutes
    gcTime: 10 * 60 * 1000, // 10 minutes
    ...options
  })
}

export const useGetFuelCodeGroup = (
  fuelCodeID: unknown,
  options: QueryOptions<unknown> = {}
) => {
  const client = useApiService()
  return useQuery({
    enabled: !!fuelCodeID,
    queryKey: ['fuel-code-group', fuelCodeID],
    queryFn: async () => {
      return (
        await client.get(
          apiRoutes.getFuelCodeGroup.replace(
            ':fuelCodeId',
            String(fuelCodeID ?? '')
          )
        )
      ).data
    },
    staleTime: 2 * 60 * 1000,
    gcTime: 10 * 60 * 1000,
    ...options
  })
}

export const useGetFuelCodes = (
  {
    page = 1,
    size = 10,
    sortOrders = [],
    filters = [],
    excludeArchived = false
  }: Record<string, unknown> = {},
  options: QueryOptions<FuelCodeListResponse> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: ['fuel-codes', page, size, sortOrders, filters, excludeArchived],
    queryFn: async () => {
      return (
        await client.post(
          apiRoutes.getFuelCodes,
          {
            page,
            size,
            sortOrders,
            filters
          },
          { params: excludeArchived ? { excludeArchived: true } : undefined }
        )
      ).data
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
    gcTime: 5 * 60 * 1000, // 5 minutes
    ...options
  })
}

export const useGetMyFuelCodes = (
  {
    page = 1,
    size = 10,
    sortOrders = [],
    filters = []
  }: Record<string, unknown> = {},
  options: QueryOptions<FuelCodeListResponse> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: ['my-fuel-codes', page, size, sortOrders, filters],
    queryFn: async () => {
      return (
        await client.post(apiRoutes.getMyFuelCodes, {
          page,
          size,
          sortOrders,
          filters
        })
      ).data
    },
    staleTime: 5 * 60 * 1000,
    gcTime: 5 * 60 * 1000,
    ...options
  })
}

export const useFuelCodeStatuses = (options: QueryOptions<unknown> = {}) => {
  const client = useApiService()
  return useQuery({
    queryKey: ['fuel-code-statuses'],
    queryFn: async () => {
      const response = await client.get('/fuel-codes/statuses')
      return response.data
    },
    staleTime: 24 * 60 * 60 * 1000, // 24 hours
    gcTime: 24 * 60 * 60 * 1000, // 24 hours
    ...options
  })
}

export const useFuelCodeBulletins = (
  bulletinType: unknown,
  paginationOptions: PaginationParams,
  options: QueryOptions<unknown> = {},
  isGovernment = false
) => {
  const client = useApiService()
  return useQuery({
    queryKey: [
      'fuel-code-bulletins',
      bulletinType,
      paginationOptions,
      isGovernment
    ],
    queryFn: async () => {
      const url = isGovernment
        ? apiRoutes.governmentFuelCodeBulletins
        : apiRoutes.fuelCodeBulletins
      const response = await client.post(
        `${url}?bulletinType=${bulletinType}`,
        {
          page: paginationOptions.page || 1,
          size: paginationOptions.size || 25,
          sortOrders: paginationOptions.sortOrders || [],
          filters: paginationOptions.filters || []
        }
      )
      return response.data
    },
    enabled: !!bulletinType,
    staleTime: 5 * 60 * 1000,
    gcTime: 10 * 60 * 1000,
    ...options
  })
}

export const useDownloadFuelCodeBulletins = (
  options: ExtMutationOptions<
    unknown,
    {
      bulletinType: string
      format?: string
      body?: Record<string, unknown>
      idir?: boolean
    }
  > = {}
) => {
  const client = useApiService()
  return useMutation({
    mutationFn: async ({
      bulletinType,
      format = 'xlsx',
      body,
      idir
    }: {
      bulletinType: string
      format?: string
      body?: Record<string, unknown>
      idir?: boolean
    }) => {
      if (!bulletinType) {
        throw new Error('bulletinType is required for bulletin download')
      }

      return await client.download({
        url: idir
          ? apiRoutes.exportGovernmentFuelCodeBulletins
          : apiRoutes.exportFuelCodeBulletins,
        method: 'post',
        params: { bulletinType, format },
        data: body
      })
    },
    ...options
  })
}

export const useTransportModes = (options: QueryOptions<unknown> = {}) => {
  const client = useApiService()
  return useQuery({
    queryKey: ['transport-modes'],
    queryFn: async () => {
      const response = await client.get('/fuel-codes/transport-modes')
      return response.data
    },
    staleTime: 24 * 60 * 60 * 1000, // 24 hours
    gcTime: 24 * 60 * 60 * 1000, // 24 hours
    ...options
  })
}

// Single unified mutation hook for all fuel code operations
export const useFuelCodeMutation = (
  options: ExtMutationOptions<
    unknown,
    {
      action: 'create' | 'save' | 'update' | 'approve' | 'delete' | 'download'
      data?: Record<string, unknown> & {
        format?: string
        excludeArchived?: boolean
        body?: Record<string, unknown>
      }
      fuelCodeId?: number | string
    }
  > = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({
      action,
      data,
      fuelCodeId
    }: {
      action: 'create' | 'save' | 'update' | 'approve' | 'delete' | 'download'
      data?: Record<string, unknown> & {
        format?: string
        excludeArchived?: boolean
        body?: Record<string, unknown>
      }
      fuelCodeId?: number | string
    }): Promise<AxiosResponse<FuelCodeDetailData> | void> => {
      switch (action) {
        case 'create':
        case 'save':
          return await client.post(apiRoutes.saveFuelCode, data)

        case 'update':
        case 'approve':
          if (!fuelCodeId)
            throw new Error('fuelCodeId is required for update operation')
          return await client.put(
            apiRoutes.updateFuelCodeStatus.replace(
              ':fuelCodeId',
              String(fuelCodeId ?? '')
            ),
            data
          )

        case 'delete':
          if (!fuelCodeId)
            throw new Error('fuelCodeId is required for delete operation')
          return await client.delete(
            apiRoutes.deleteFuelCode.replace(
              ':fuelCodeId',
              String(fuelCodeId ?? '')
            )
          )

        case 'download':
          if (!data?.format || !data?.body) {
            throw new Error(
              'format and body are required for download operation'
            )
          }
          return await client.download({
            url: apiRoutes.exportFuelCodes,
            method: 'post',
            params: {
              format: data.format,
              ...(data.excludeArchived ? { excludeArchived: true } : {})
            },
            data: data.body
          })

        default:
          throw new Error(`Unknown action: ${action}`)
      }
    },
    onSuccess: (_data, variables) => {
      const { action, fuelCodeId } = variables

      // Invalidate relevant queries based on the action
      switch (action) {
        case 'create':
          // Invalidate fuel codes list and options to get updated nextFuelCode
          queryClient.invalidateQueries({ queryKey: ['fuel-codes'] })
          queryClient.invalidateQueries({ queryKey: ['fuel-code-options'] })
          break

        case 'update':
          // Invalidate specific fuel code, lists, and options
          if (fuelCodeId) {
            queryClient.invalidateQueries({
              queryKey: ['fuel-code', fuelCodeId]
            })
          }
          queryClient.invalidateQueries({ queryKey: ['fuel-codes'] })
          queryClient.invalidateQueries({ queryKey: ['fuel-code-options'] })
          break

        case 'approve':
          // Invalidate specific fuel code, lists, and statuses
          if (fuelCodeId) {
            queryClient.invalidateQueries({
              queryKey: ['fuel-code', fuelCodeId]
            })
          }
          queryClient.invalidateQueries({ queryKey: ['fuel-codes'] })
          queryClient.invalidateQueries({ queryKey: ['fuel-code-statuses'] })
          break

        case 'delete':
          // Remove specific fuel code from cache and invalidate lists
          if (fuelCodeId) {
            queryClient.removeQueries({ queryKey: ['fuel-code', fuelCodeId] })
          }
          queryClient.invalidateQueries({ queryKey: ['fuel-codes'] })
          queryClient.invalidateQueries({ queryKey: ['fuel-code-options'] })
          break

        case 'download':
          // No cache invalidation needed for downloads
          break
      }
    },
    ...options
  })
}

// Convenience hooks for backward compatibility (optional)
type FuelCodeMutationVariables = {
  action: 'create' | 'save' | 'update' | 'approve' | 'delete' | 'download'
  data?: Record<string, unknown> & {
    format?: string
    excludeArchived?: boolean
    body?: Record<string, unknown>
  }
  fuelCodeId?: number | string
}

export const useCreateFuelCode = (
  options: ExtMutationOptions<unknown, FuelCodeMutationVariables> = {}
) => {
  const mutation = useFuelCodeMutation(options)
  return {
    ...mutation,
    mutateAsync: (data: Record<string, unknown>) =>
      mutation.mutateAsync({ action: 'create', data })
  }
}

export const useUpdateFuelCode = (
  fuelCodeId: number | string,
  options: ExtMutationOptions<unknown, FuelCodeMutationVariables> = {}
) => {
  const mutation = useFuelCodeMutation(options)
  return {
    ...mutation,
    mutateAsync: (data: Record<string, unknown>) =>
      mutation.mutateAsync({ action: 'update', data, fuelCodeId })
  }
}

export const useDeleteFuelCode = (
  options: ExtMutationOptions<unknown, FuelCodeMutationVariables> = {}
) => {
  const mutation = useFuelCodeMutation(options)
  return {
    ...mutation,
    mutateAsync: (fuelCodeId: number | string) =>
      mutation.mutateAsync({ action: 'delete', fuelCodeId })
  }
}

export const useApproveFuelCode = (
  options: ExtMutationOptions<unknown, FuelCodeMutationVariables> = {}
) => {
  const mutation = useFuelCodeMutation(options)
  return {
    ...mutation,
    mutateAsync: (fuelCodeId: number | string) =>
      mutation.mutateAsync({ action: 'approve', fuelCodeId })
  }
}

export const useDownloadFuelCodes = (
  options: ExtMutationOptions<unknown, FuelCodeMutationVariables> = {}
) => {
  const mutation = useFuelCodeMutation(options)
  return {
    ...mutation,
    mutateAsync: (data: Record<string, unknown>) =>
      mutation.mutateAsync({ action: 'download', data })
  }
}
