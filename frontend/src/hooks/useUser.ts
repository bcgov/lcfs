import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query'
import { useApiService } from '@/services/useApiService'
import { apiRoutes } from '@/constants/routes'
import type {
  QueryOptions,
  PaginationParams,
  ExtMutationOptions
} from './types'

export const useUsers = (options: QueryOptions<unknown>) => {
  const client = useApiService()
  return useQuery({
    queryKey: ['users'],
    queryFn: async () => (await client.post('/users/')).data,
    ...options
  })
}

export const useUsersList = <T = unknown>(
  paginationOptions: PaginationParams,
  options: QueryOptions<T>
) => {
  const client = useApiService()
  return useQuery<T>({
    queryKey: ['users-list', paginationOptions],
    queryFn: async () =>
      (await client.post<T>(apiRoutes.listUsers, paginationOptions)).data,
    ...options
  })
}

export const useUserActivities = <T = unknown>(
  userID: number | string | undefined | null,
  paginationOptions: PaginationParams,
  options: QueryOptions<T>
) => {
  const client = useApiService()
  return useQuery<T>({
    queryKey: ['user-activities', userID, paginationOptions],
    queryFn: async () => {
      const endpoint = apiRoutes.getUserActivities.replace(
        ':userID',
        String(userID ?? '')
      )
      return (await client.post<T>(endpoint, paginationOptions)).data
    },
    enabled: !!userID,
    ...options
  })
}

export type UserAssignedWork = {
  complianceReports: Array<{
    complianceReportId: number
    organization: string
    period: string
    status: string
  }>
  ciApplications: Array<{
    ciApplicationId: number
    organization: string
    status: string
  }>
}

export const useUserAssignedWork = (
  userId: number | null | undefined,
  options: QueryOptions<UserAssignedWork> = {}
) => {
  const client = useApiService()
  return useQuery<UserAssignedWork>({
    queryKey: ['user-assigned-work-v2', userId],
    queryFn: async () => {
      const endpoint = apiRoutes.getUserAssignedWork.replace(
        ':userID',
        String(userId)
      )
      return (await client.get<UserAssignedWork>(endpoint)).data
    },
    enabled: !!userId,
    staleTime: 0,
    ...options
  })
}

export const useUser = <T = unknown>(
  id: number | string | undefined | null,
  options: QueryOptions<T>
) => {
  const client = useApiService()
  return useQuery<T>({
    queryKey: ['user', id],
    queryFn: async () => (await client.get<T>(`/users/${id}`)).data,
    enabled: !!id,
    ...options
  })
}

export const useSeededTestUsers = (
  seedEnv: string | undefined,
  options: QueryOptions<unknown>
) => {
  const client = useApiService()
  const query = seedEnv ? `?seed_env=${seedEnv}` : ''
  return useQuery({
    queryKey: ['seeded-test-users', seedEnv || 'auto'],
    queryFn: async () =>
      (await client.get(`${apiRoutes.seededTestUsers}${query}`)).data,
    ...options
  })
}

export const useResolveOrgName = (
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const apiClient = useApiService()
  return useMutation({
    ...options,
    mutationFn: async (payload: unknown) => {
      return await apiClient.post(apiRoutes.resolveOrgName, payload)
    }
  })
}

export const useGetUserLoginHistory = <T = unknown>(
  {
    page = 1,
    size = 10,
    sortOrders = [],
    filters = []
  }: Record<string, unknown> = {},
  options: QueryOptions<T>
) => {
  const client = useApiService()
  return useQuery<T>({
    queryKey: ['user-login-history', page, size, sortOrders, filters],
    queryFn: async () =>
      (
        await client.post<T>(apiRoutes.getUserLoginHistories, {
          page,
          size,
          sortOrders,
          filters
        })
      ).data,
    ...options
  })
}

export const useGetUserActivities = <T = unknown>(
  {
    page = 1,
    size = 10,
    sortOrders = [],
    filters = []
  }: Record<string, unknown> = {},
  options: QueryOptions<T>
) => {
  const client = useApiService()
  return useQuery<T>({
    queryKey: ['/users/activities/all', page, size, sortOrders, filters],
    queryFn: async () =>
      (
        await client.post<T>(apiRoutes.getAllUserActivities, {
          page,
          size,
          sortOrders,
          filters
        })
      ).data,
    ...options
  })
}

export function useDeleteUser(
  options: ExtMutationOptions<unknown, unknown> = {}
) {
  const apiClient = useApiService()
  const queryClient = useQueryClient()

  return useMutation({
    ...options,
    mutationFn: async (userID: number | string) => {
      const path = apiRoutes.deleteUser.replace(':userID', String(userID ?? ''))
      return await apiClient.delete(path)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['user', options.userID] })
      queryClient.invalidateQueries({ queryKey: ['users'] })
      queryClient.invalidateQueries({ queryKey: ['currentUser'] })
    }
  })
}

export const useUpdateUser = ({
  onSuccess,
  onError,
  isSupplier = false,
  organizationId = null
}: {
  onSuccess?: (
    data: unknown,
    variables: {
      userID: number | string
      payload: Record<string, unknown>
      meta?: { admin?: boolean; role?: string }
    }
  ) => void
  onError?: (
    error: Error,
    variables: {
      userID: number | string
      payload: Record<string, unknown>
      meta?: { admin?: boolean; role?: string }
    }
  ) => void
  isSupplier?: boolean
  organizationId?: number | string | null
} = {}) => {
  const apiService = useApiService()
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({
      userID,
      payload
    }: {
      userID: number | string
      payload: Record<string, unknown>
      meta?: { admin?: boolean; role?: string }
    }) => {
      // The API refuses some role changes with a 403. The screens that save
      // users show that error in place, so keep the user there.
      const config = { skipForbiddenRedirect: true }
      if (isSupplier) {
        return await apiService.put(
          `/organization/${organizationId}/users/${userID}`,
          payload,
          config
        )
      }
      return await apiService.put(`/users/${userID}`, payload, config)
    },
    onSuccess: (data, variables) => {
      // Invalidate relevant queries after successful update
      queryClient.invalidateQueries({
        queryKey: ['currentUser']
      })

      // Invalidate the specific user query
      queryClient.invalidateQueries({
        queryKey: ['user', variables.userID]
      })

      // Invalidate organization users query if in supplier context
      if (isSupplier && organizationId) {
        queryClient.invalidateQueries({
          queryKey: ['organization-users', organizationId]
        })
        queryClient.invalidateQueries({
          queryKey: ['organization-user', organizationId, variables.userID]
        })
      }

      // Invalidate users list query
      queryClient.invalidateQueries({
        queryKey: ['users']
      })

      // Invalidate available analysts list when user roles change
      queryClient.invalidateQueries({
        queryKey: ['available-analysts']
      })

      // Invalidate organization details if updating organization user
      if (organizationId) {
        queryClient.invalidateQueries({
          queryKey: ['organization', organizationId]
        })
      }

      // Call the provided success callback
      onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      console.error('Error updating user:', error)
      onError?.(error, variables)
    }
  })
}

export const useCreateUser = ({
  onSuccess,
  onError,
  isSupplier = false,
  organizationId = null
}: {
  onSuccess?: (data: unknown, variables: unknown) => void
  onError?: (error: Error, variables: unknown) => void
  isSupplier?: boolean
  organizationId?: number | string | null
} = {}) => {
  const apiService = useApiService()
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (payload: unknown) => {
      if (isSupplier) {
        return await apiService.post(
          `/organization/${organizationId}/users`,
          payload
        )
      }
      return await apiService.post('/users', payload)
    },
    onSuccess: (data, variables) => {
      // Invalidate relevant queries after successful creation
      queryClient.invalidateQueries({
        queryKey: ['currentUser']
      })

      // Invalidate organization users query if in supplier context
      if (isSupplier && organizationId) {
        queryClient.invalidateQueries({
          queryKey: ['organization-users', organizationId]
        })
      }

      // Invalidate users list query
      queryClient.invalidateQueries({
        queryKey: ['users']
      })

      // Invalidate available analysts list when new users are created
      queryClient.invalidateQueries({
        queryKey: ['available-analysts']
      })

      // Invalidate organization details if creating organization user
      if (organizationId) {
        queryClient.invalidateQueries({
          queryKey: ['organization', organizationId]
        })
      }

      // Call the provided success callback
      onSuccess?.(data, variables)
    },
    onError: (error, variables) => {
      console.error('Error creating user:', error)
      onError?.(error, variables)
    }
  })
}
