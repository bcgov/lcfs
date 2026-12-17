import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { FeatureFlagOverride, FeatureFlagValue } from '@/constants/config'
import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import type { ExtMutationOptions, QueryOptions } from './types'

export const FEATURE_FLAG_OVERRIDES_QUERY_KEY = 'feature-flag-overrides'
export const FEATURE_FLAG_HISTORY_QUERY_KEY = 'feature-flag-history'

/** An override as the admin page sees it: with who changed it and when. */
export interface FeatureFlagOverrideDetail extends FeatureFlagOverride {
  changedBy?: string | null
  changedAt?: string | null
}

export interface FeatureFlagHistoryEntry {
  change: 'turned_on' | 'turned_off' | 'reset_to_default'
  changedBy?: string | null
  changedAt: string
}

/**
 * System Admin overrides of feature flags in this environment, with who last
 * changed each, for the admin page. The running app applies overrides once,
 * at startup (loadFeatureFlagOverrides), from the public endpoint.
 */
export const useFeatureFlagOverrides = (
  options: QueryOptions<FeatureFlagOverrideDetail[]> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: [FEATURE_FLAG_OVERRIDES_QUERY_KEY],
    queryFn: async () => {
      const response = await client.get<FeatureFlagOverrideDetail[]>(
        apiRoutes.featureFlags
      )
      return response.data
    },
    ...options
  })
}

const featureFlagPath = (flag: FeatureFlagValue) =>
  apiRoutes.featureFlag.replace(':flag', flag)

/**
 * Who changed a flag and when, newest first. Fetched only while a flag is
 * given and the query is enabled.
 */
export const useFeatureFlagHistory = (
  flag: FeatureFlagValue | null,
  options: QueryOptions<FeatureFlagHistoryEntry[]> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: [FEATURE_FLAG_HISTORY_QUERY_KEY, flag],
    queryFn: async () => {
      const response = await client.get<FeatureFlagHistoryEntry[]>(
        apiRoutes.featureFlagHistory.replace(':flag', flag as string)
      )
      return response.data
    },
    staleTime: 0,
    ...options,
    enabled: flag !== null && (options.enabled ?? true)
  })
}

const invalidateFlagQueries = (
  queryClient: ReturnType<typeof useQueryClient>
) => {
  queryClient.invalidateQueries({
    queryKey: [FEATURE_FLAG_OVERRIDES_QUERY_KEY]
  })
  queryClient.invalidateQueries({ queryKey: [FEATURE_FLAG_HISTORY_QUERY_KEY] })
}

export const useUpdateFeatureFlag = (
  options: ExtMutationOptions<
    FeatureFlagOverride,
    { flag: FeatureFlagValue; enabled: boolean }
  > = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  const { onSuccess, onError, ...rest } = options

  return useMutation({
    mutationFn: async ({ flag, enabled }) => {
      const response = await client.put<FeatureFlagOverride>(
        featureFlagPath(flag),
        { enabled }
      )
      return response.data
    },
    onSuccess: (data, variables, context) => {
      invalidateFlagQueries(queryClient)
      onSuccess?.(data, variables, context)
    },
    onError,
    ...rest
  })
}

/** Removes the override, so the deployment configuration applies again. */
export const useResetFeatureFlag = (
  options: ExtMutationOptions<void, { flag: FeatureFlagValue }> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  const { onSuccess, onError, ...rest } = options

  return useMutation({
    mutationFn: async ({ flag }) => {
      await client.delete(featureFlagPath(flag))
    },
    onSuccess: (data, variables, context) => {
      invalidateFlagQueries(queryClient)
      onSuccess?.(data, variables, context)
    },
    onError,
    ...rest
  })
}
