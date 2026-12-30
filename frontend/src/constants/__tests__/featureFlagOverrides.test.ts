import { afterEach, describe, expect, it } from 'vite-plus/test'
import {
  ADMIN_MANAGED_FEATURE_FLAGS,
  CONFIG,
  FEATURE_FLAGS,
  applyFeatureFlagOverrides,
  getDeploymentFeatureFlag,
  isFeatureEnabled
} from '../config'

describe('applyFeatureFlagOverrides', () => {
  afterEach(() => applyFeatureFlagOverrides([]))

  it.each(ADMIN_MANAGED_FEATURE_FLAGS)(
    'turns %s on and off over the deployment value',
    (flag) => {
      applyFeatureFlagOverrides([{ name: flag, enabled: true }])
      expect(isFeatureEnabled(flag)).toBe(true)

      applyFeatureFlagOverrides([{ name: flag, enabled: false }])
      expect(isFeatureEnabled(flag)).toBe(false)
    }
  )

  it('restores the deployment value when an override is removed', () => {
    const flag = FEATURE_FLAGS.CI_APPLICATIONS
    const deployed = getDeploymentFeatureFlag(flag)

    applyFeatureFlagOverrides([{ name: flag, enabled: !deployed }])
    expect(isFeatureEnabled(flag)).toBe(!deployed)

    applyFeatureFlagOverrides([])
    expect(isFeatureEnabled(flag)).toBe(deployed)
  })

  it('leaves the deployment value alone for flags without an override', () => {
    const before = { ...CONFIG.feature_flags }

    applyFeatureFlagOverrides([
      { name: FEATURE_FLAGS.LCJFIP, enabled: !before.lcjfip }
    ])

    for (const flag of ADMIN_MANAGED_FEATURE_FLAGS) {
      if (flag === FEATURE_FLAGS.LCJFIP) continue
      expect(isFeatureEnabled(flag)).toBe(before[flag])
    }
  })

  it('ignores macro uploads, which the backend also enforces', () => {
    const flag = FEATURE_FLAGS.MACRO_ENABLED_UPLOADS
    const deployed = getDeploymentFeatureFlag(flag)
    expect(ADMIN_MANAGED_FEATURE_FLAGS).not.toContain(flag)

    applyFeatureFlagOverrides([{ name: flag, enabled: !deployed }])

    expect(isFeatureEnabled(flag)).toBe(deployed)
  })

  it('ignores unknown flags and non-boolean values', () => {
    const before = { ...CONFIG.feature_flags }

    applyFeatureFlagOverrides([
      { name: 'notAFlag', enabled: true },
      {
        name: FEATURE_FLAGS.MANAGE_FSE,
        enabled: 'yes' as unknown as boolean
      }
    ])

    expect(CONFIG.feature_flags).toEqual(before)
    expect(CONFIG.feature_flags).not.toHaveProperty('notAFlag')
  })
})
