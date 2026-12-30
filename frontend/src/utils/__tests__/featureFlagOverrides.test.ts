import { afterEach, beforeEach, describe, expect, it, vi } from 'vite-plus/test'
import {
  CONFIG,
  FEATURE_FLAGS,
  applyFeatureFlagOverrides,
  getDeploymentFeatureFlag,
  isFeatureEnabled
} from '@/constants/config'
import { loadFeatureFlagOverrides } from '../featureFlagOverrides'

const flag = FEATURE_FLAGS.INITIATIVE_AGREEMENTS

describe('loadFeatureFlagOverrides', () => {
  beforeEach(() => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
  })

  afterEach(() => {
    applyFeatureFlagOverrides([])
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('applies the overrides from the public endpoint', async () => {
    const deployed = getDeploymentFeatureFlag(flag)
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [{ name: flag, enabled: !deployed }]
    })
    vi.stubGlobal('fetch', fetchMock)

    await loadFeatureFlagOverrides()

    expect(fetchMock).toHaveBeenCalledWith(
      `${CONFIG.API_BASE}/feature-flags/overrides`,
      expect.objectContaining({ credentials: 'omit' })
    )
    expect(isFeatureEnabled(flag)).toBe(!deployed)
  })

  it('keeps the deployment configuration when the request fails', async () => {
    const before = { ...CONFIG.feature_flags }
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))

    await loadFeatureFlagOverrides()

    expect(CONFIG.feature_flags).toEqual(before)
    expect(console.warn).toHaveBeenCalled()
  })

  it('keeps the deployment configuration on an error status', async () => {
    const before = { ...CONFIG.feature_flags }
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: false, status: 500, json: vi.fn() })
    )

    await loadFeatureFlagOverrides()

    expect(CONFIG.feature_flags).toEqual(before)
  })

  it('keeps the deployment configuration on an unexpected body', async () => {
    const before = { ...CONFIG.feature_flags }
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) })
    )

    await loadFeatureFlagOverrides()

    expect(CONFIG.feature_flags).toEqual(before)
  })

  it('gives up after the timeout so startup is not blocked', async () => {
    const before = { ...CONFIG.feature_flags }
    vi.stubGlobal(
      'fetch',
      vi.fn(
        (_url: string, init: RequestInit) =>
          new Promise((_resolve, reject) => {
            init.signal?.addEventListener('abort', () =>
              reject(new DOMException('Aborted', 'AbortError'))
            )
          })
      )
    )

    await loadFeatureFlagOverrides(10)

    expect(CONFIG.feature_flags).toEqual(before)
  })
})
