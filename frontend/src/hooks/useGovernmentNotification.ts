import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query'
import { useApiService } from '@/services/useApiService'
import { apiRoutes } from '@/constants/routes'
import type { QueryOptions } from './types'

export interface GovernmentNotification {
  governmentNotificationId?: number
  notificationTitle?: string | null
  notificationText?: string | null
  linkUrl?: string | null
  notificationType?: 'Alert' | 'Outage' | 'Deadline' | 'General' | null
}

/**
 * Hook to fetch the current government notification
 * Available to all authenticated users (BCeID and IDIR)
 */
export const useCurrentGovernmentNotification = (
  options: QueryOptions<GovernmentNotification | null> = {}
) => {
  const client = useApiService()
  const path = apiRoutes.currentGovernmentNotification

  return useQuery<GovernmentNotification | null>({
    queryKey: ['current-government-notification'],
    queryFn: async () => {
      const response = await client.get(path)
      return response.data
    },
    staleTime: 5 * 60 * 1000, // 5 minutes
    ...options
  })
}

/**
 * Hook to update the government notification
 * Only available to Compliance Manager IDIR users
 */
type NotificationCallbacks = {
  onSuccess?: (data: unknown) => void
  onError?: (error: unknown) => void
}

export const useUpdateGovernmentNotification = ({
  onSuccess,
  onError
}: NotificationCallbacks = {}) => {
  const apiService = useApiService()
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (notificationData: Record<string, unknown>) => {
      const response = await apiService.put(
        apiRoutes.updateGovernmentNotification,
        notificationData
      )
      return response.data
    },
    onMutate: async (notificationData) => {
      // Cancel any outgoing refetches
      await queryClient.cancelQueries({
        queryKey: ['current-government-notification']
      })

      // Snapshot the previous value
      const previousNotification = queryClient.getQueryData([
        'current-government-notification'
      ])

      // Optimistically update to the new value
      // If there's no previous notification, create a temporary one with the form data
      queryClient.setQueryData(['current-government-notification'], (old) => {
        if (!old) {
          // Creating first notification - use form data with temporary ID
          return {
            government_notification_id: -1, // Temporary ID
            ...notificationData,
            create_date: new Date().toISOString(),
            update_date: new Date().toISOString(),
            create_user: 'Current User',
            update_user: 'Current User'
          }
        }
        // Updating existing notification
        return {
          ...old,
          ...notificationData
        }
      })

      // Return context with the snapshotted value
      return { previousNotification }
    },
    onSuccess: (data) => {
      // Update with the actual server response
      queryClient.setQueryData(['current-government-notification'], data)
      if (onSuccess) {
        onSuccess(data)
      }
    },
    onError: (error, _variables, context) => {
      // Rollback to the previous value on error
      if (context?.previousNotification) {
        queryClient.setQueryData(
          ['current-government-notification'],
          context.previousNotification
        )
      }
      if (onError) {
        onError(error)
      }
    },
    onSettled: (_data, error) => {
      // Only invalidate on error to trigger a refetch
      // On success, we already have the correct data from onSuccess
      if (error) {
        queryClient.invalidateQueries({
          queryKey: ['current-government-notification']
        })
      }
    }
  })
}

/**
 * Hook to delete the government notification
 * Only available to Compliance Manager and Director IDIR users
 */
export const useDeleteGovernmentNotification = ({
  onSuccess,
  onError
}: NotificationCallbacks = {}) => {
  const apiService = useApiService()
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async () => {
      const response = await apiService.delete(
        apiRoutes.deleteGovernmentNotification
      )
      return response.data
    },
    onMutate: async () => {
      // Cancel any outgoing refetches
      await queryClient.cancelQueries({
        queryKey: ['current-government-notification']
      })

      // Snapshot the previous value
      const previousNotification = queryClient.getQueryData([
        'current-government-notification'
      ])

      // Optimistically set to null (deleted)
      queryClient.setQueryData(['current-government-notification'], null)

      // Return context with the snapshotted value
      return { previousNotification }
    },
    onSuccess: () => {
      // Ensure the cache is set to null
      queryClient.setQueryData(['current-government-notification'], null)
      if (onSuccess) {
        onSuccess(null)
      }
    },
    onError: (error, _variables, context) => {
      // Rollback to the previous value on error
      if (context?.previousNotification) {
        queryClient.setQueryData(
          ['current-government-notification'],
          context.previousNotification
        )
      }
      if (onError) {
        onError(error)
      }
    },
    onSettled: (_data, error) => {
      // Only invalidate on error to trigger a refetch
      if (error) {
        queryClient.invalidateQueries({
          queryKey: ['current-government-notification']
        })
      }
    }
  })
}
