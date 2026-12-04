import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import type { QueryOptions, ExtMutationOptions } from './types'

type NotificationRecord = {
  notificationMessageId: number
  type: string
  message: string
  createDate?: string
  isRead?: boolean
  relatedOrganization?: { name?: string }
}

type NotificationMessagesResponse = {
  notifications: NotificationRecord[]
  pagination?: {
    page?: number
    size?: number
    total?: number
    totalPages?: number
  }
}

export const useNotificationsCount = (
  options?: QueryOptions<{ count: number }>
) => {
  const client = useApiService()
  return useQuery({
    queryKey: ['notifications-count'],
    queryFn: async () => {
      const response = await client.get(apiRoutes.getNotificationsCount)
      return response.data
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
    gcTime: 10 * 60 * 1000, // 10 minutes
    refetchInterval: 5 * 60 * 1000, // 5 minutes
    refetchIntervalInBackground: false,
    refetchOnWindowFocus: true,
    ...options
  })
}

export const useGetNotificationMessages = (
  {
    page = 1,
    size = 10,
    sortOrders = [],
    filters = []
  }: {
    page?: number
    size?: number
    sortOrders?: Array<Record<string, unknown>>
    filters?: Array<Record<string, unknown>>
  } = {},
  options?: QueryOptions<NotificationMessagesResponse>
) => {
  const client = useApiService()
  return useQuery({
    queryKey: ['notification-messages', page, size, sortOrders, filters],
    queryFn: async () => {
      const response = await client.post(apiRoutes.getNotifications, {
        page,
        size,
        sortOrders,
        filters
      })
      return response.data
    },
    ...options
  })
}

export const useMarkNotificationAsRead = (
  options?: ExtMutationOptions<unknown, unknown>
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (_ids) => client.put(apiRoutes.notifications, _ids),
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications-count'] })
      queryClient.invalidateQueries({ queryKey: ['notification-messages'] })
      queryClient.invalidateQueries({ queryKey: ['notifications-messages'] })
    },
    ...options
  })
}

export const useDeleteNotificationMessages = (
  options?: ExtMutationOptions<unknown, unknown>
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (_ids) =>
      client.delete(apiRoutes.notifications, { data: _ids }),
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications-count'] })
      queryClient.invalidateQueries({ queryKey: ['notification-messages'] })
      queryClient.invalidateQueries({ queryKey: ['notifications-messages'] })
    },
    ...options
  })
}

export type UserNotificationSubscription = {
  isEnabled: boolean
  notificationTypeName: string
  notificationChannelName: string
}

export type NotificationSubscription = UserNotificationSubscription & {
  notificationChannelSubscriptionId: number | string
}

export const useTargetUserNotificationSubscriptions = (
  userId: number | null | undefined,
  options: QueryOptions<UserNotificationSubscription[]> = {}
) => {
  const client = useApiService()
  return useQuery<UserNotificationSubscription[]>({
    queryKey: ['notification-subscriptions-user-v2', userId],
    queryFn: async () => {
      if (!userId) return []
      try {
        const response = await client.get<UserNotificationSubscription[]>(
          `${apiRoutes.getUserNotificationSubscriptions}/${userId}`
        )
        return response.data
      } catch (error) {
        if (
          (error as { response?: { status?: number } }).response?.status === 404
        )
          return []
        throw error
      }
    },
    enabled: !!userId,
    staleTime: 0,
    ...options
  })
}

export const useNotificationSubscriptions = (
  options?: QueryOptions<NotificationSubscription[]>
) => {
  const client = useApiService()
  return useQuery({
    queryKey: ['notification-subscriptions'],
    queryFn: async () => {
      try {
        const response = await client.get<NotificationSubscription[]>(
          apiRoutes.getNotificationSubscriptions
        )
        return response.data
      } catch (error) {
        if (
          (error as { response?: { status?: number } }).response &&
          (error as { response?: { status?: number } }).response?.status === 404
        ) {
          // Return an empty array if 404 is returned
          return []
        }
        throw error
      }
    },
    ...options
  })
}

export const useCreateSubscription = (
  options?: ExtMutationOptions<unknown, unknown>
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data) =>
      client.post(apiRoutes.saveNotificationSubscriptions, data),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ['notification-subscriptions']
      })
    },
    ...options
  })
}

export const useDeleteSubscription = (
  options?: ExtMutationOptions<unknown, unknown>
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (subscriptionId) =>
      client.post(apiRoutes.saveNotificationSubscriptions, {
        notificationChannelSubscriptionId: subscriptionId,
        deleted: true
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ['notification-subscriptions']
      })
    },
    ...options
  })
}

export const useUpdateNotificationsEmail = (
  options?: ExtMutationOptions<unknown, unknown>
) => {
  const client = useApiService()
  return useMutation({
    mutationFn: (data) => client.post(apiRoutes.updateNotificationsEmail, data),
    ...options
  })
}
