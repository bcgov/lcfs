import type {
  BCGridRow,
  BCPaginationOptions
} from '@/components/BCDataGrid/types'

export type AdminGridResponse<TData extends BCGridRow = BCGridRow> = {
  pagination?: BCPaginationOptions
  users?: TData[]
  activities?: TData[]
  histories?: TData[]
  auditLogs?: TData[]
  total_count?: number
  [key: string]: unknown
}
