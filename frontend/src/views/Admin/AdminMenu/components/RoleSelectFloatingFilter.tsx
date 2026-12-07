import 'react'
import {
  BCSelectFloatingFilter,
  type BCSelectFloatingFilterProps
} from '@/components/BCDataGrid/components/Filters/BCSelectFloatingFilter'
import { useRoleList } from '@/hooks/useRole'

type RoleFilterProps = Omit<
  BCSelectFloatingFilterProps,
  'optionsQuery' | 'params'
> & { params?: string | Record<string, unknown> | null }

export const RoleSelectFloatingFilter = (props: RoleFilterProps) => {
  const { params, ...rest } = props
  const { data, isLoading } = useRoleList<Record<string, unknown>[]>(params)

  return (
    <BCSelectFloatingFilter
      {...rest}
      optionsQuery={() => ({ data, isLoading })}
    />
  )
}
