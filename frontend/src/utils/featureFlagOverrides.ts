import {
  CONFIG,
  applyFeatureFlagOverrides,
  type FeatureFlagOverride
} from '@/constants/config'
import { apiRoutes } from '@/constants/routes/apiRoutes'

// Startup waits for the overrides this long at most; after that the app
// starts with the deployment configuration.
export const FEATURE_FLAG_OVERRIDES_TIMEOUT_MS = 5000

/**
 * Fetches the System Admin feature flag overrides from the public endpoint.
 * Plain fetch, no auth: it also runs before sign-in and before the app's
 * API client exists.
 */
export const fetchFeatureFlagOverrides = async (
  signal?: AbortSignal
): Promise<FeatureFlagOverride[]> => {
  const response = await fetch(
    `${CONFIG.API_BASE}${apiRoutes.featureFlagOverrides}`,
    { signal, credentials: 'omit' }
  )
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  const overrides: unknown = await response.json()
  if (!Array.isArray(overrides)) throw new Error('Unexpected response')
  return overrides as FeatureFlagOverride[]
}

/**
 * Fetches the overrides and applies them to CONFIG.feature_flags. Runs
 * before the app's modules load, because some flags are read at import time
 * (route tables). On any failure the deployment configuration is left as it
 * is.
 */
export const loadFeatureFlagOverrides = async (
  timeoutMs: number = FEATURE_FLAG_OVERRIDES_TIMEOUT_MS
): Promise<void> => {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    applyFeatureFlagOverrides(
      await fetchFeatureFlagOverrides(controller.signal)
    )
  } catch (error) {
    console.warn(
      'Feature flag overrides unavailable; using deployment configuration.',
      error
    )
  } finally {
    clearTimeout(timer)
  }
}
