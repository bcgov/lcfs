import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import { useQuery } from '@tanstack/react-query'
import type { QueryOptions } from './types'

export const useRoleList = <T = unknown>(
  params?: Record<string, unknown> | string | null,
  options?: QueryOptions<T>
) => {
  const client = useApiService()
  const path = apiRoutes.roles + (params ? `?${params}` : '')
  return useQuery<T>({
    queryKey: ['roles', params || 'all'],
    queryFn: async () => (await client.get<T>(path)).data,
    staleTime: 24 * 60 * 60 * 1000, // 24 hours
    ...options
  })
}
