import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import { useQuery } from '@tanstack/react-query'
import type { QueryOptions } from './types'

export const useAuditLogs = <T = unknown>(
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
    queryKey: ['audit-logs', page, size, sortOrders, filters],
    queryFn: async () =>
      (
        await client.post<T>(apiRoutes.getAuditLogs, {
          page,
          size,
          sortOrders,
          filters
        })
      ).data,
    ...options
  })
}

export const useAuditLog = <T = unknown>(
  auditLogId: number | string | undefined | null,
  options: QueryOptions<T>
) => {
  const client = useApiService()
  const path = apiRoutes.getAuditLog.replace(
    ':auditLogId',
    String(auditLogId ?? '')
  )
  return useQuery<T>({
    queryKey: ['audit-log', auditLogId],
    queryFn: () => client.get<T>(path).then((res) => res.data),
    enabled: !!auditLogId,
    ...options
  })
}
