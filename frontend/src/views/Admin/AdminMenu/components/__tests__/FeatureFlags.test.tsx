import { vi, describe, expect, beforeEach, afterEach } from 'vite-plus/test'
import { screen, fireEvent, waitFor, within } from '@testing-library/react'
import { forwardRef, useImperativeHandle } from 'react'
import { FeatureFlags, SAVED_FEATURE_FLAG_KEY } from '../FeatureFlags'
import { FEATURE_FLAG_GROUPS } from '../featureFlagGroups'
import {
  ADMIN_MANAGED_FEATURE_FLAGS,
  FEATURE_FLAGS,
  getDeploymentFeatureFlag
} from '@/constants/config'
import { test as fixtureTest } from '@/tests/utils/fixtures'
import type { TestRender, TestFixtures } from '@/tests/utils/fixtures'

const test = (
  name: string,
  callback: (fixtures: {
    render: TestRender
    theme: TestFixtures['theme']
  }) => void | Promise<void>
) =>
  fixtureTest(name, ({ render, theme }) =>
    callback({
      render: ((ui, providers = [], options = {}) =>
        render(ui, [theme, ...providers], options)) satisfies TestRender,
      theme
    })
  )

const CI = FEATURE_FLAGS.CI_APPLICATIONS
const LCJFIP = FEATURE_FLAGS.LCJFIP
const ciDefault = getDeploymentFeatureFlag(CI)

const mockUpdateMutateAsync = vi.fn()
const mockResetMutateAsync = vi.fn()
const mockTriggerAlert = vi.fn()
let mockOverrides: unknown[] = []
let mockIsError = false

vi.mock('@/hooks/useFeatureFlags', () => ({
  useFeatureFlagOverrides: () => ({
    data: mockOverrides,
    isLoading: false,
    isError: mockIsError
  }),
  useUpdateFeatureFlag: () => ({
    mutateAsync: mockUpdateMutateAsync,
    isPending: false
  }),
  useResetFeatureFlag: () => ({
    mutateAsync: mockResetMutateAsync,
    isPending: false
  }),
  useFeatureFlagHistory: () => ({
    data: [],
    isLoading: false,
    isError: false
  })
}))

vi.mock('@/components/BCAlert', () => ({
  FloatingAlert: forwardRef((_props, ref) => {
    useImperativeHandle(ref, () => ({ triggerAlert: mockTriggerAlert }))
    return null
  })
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const row = (flag: string) =>
  document.querySelector(`[data-test="feature-flag-${flag}"]`) as HTMLElement

// MUI renders the Switch input with the checkbox role
const toggle = (flag: string) =>
  within(row(flag)).getByRole('checkbox') as HTMLInputElement

const resetButton = (flag: string) =>
  within(row(flag)).queryByRole('button', {
    name: 'featureFlags.resetToDefaultFor'
  })

const save = () =>
  fireEvent.click(screen.getByRole('button', { name: 'common:saveBtn' }))

describe('FeatureFlags', () => {
  const reload = vi.fn()

  afterEach(() => {
    vi.unstubAllGlobals()
    sessionStorage.clear()
  })

  beforeEach(() => {
    vi.clearAllMocks()
    vi.stubGlobal('location', { ...window.location, reload })
    mockOverrides = [
      {
        name: CI,
        enabled: !ciDefault,
        changedBy: 'Sys Admin',
        changedAt: '2026-12-16T18:00:00Z'
      }
    ]
    mockIsError = false
    mockUpdateMutateAsync.mockResolvedValue({})
    mockResetMutateAsync.mockResolvedValue(undefined)
  })

  test('lists every admin-managed flag and no deployment-only ones', ({
    render
  }) => {
    render(<FeatureFlags />)

    for (const flag of ADMIN_MANAGED_FEATURE_FLAGS) {
      expect(row(flag)).toBeTruthy()
    }
    for (const flag of [
      FEATURE_FLAGS.MACRO_ENABLED_UPLOADS,
      FEATURE_FLAGS.ROLE_SWITCHER,
      FEATURE_FLAGS.ALLOCATION_AGREEMENT_IMPORT_EXPORT,
      FEATURE_FLAGS.REPORTING_2025_ENABLED,
      FEATURE_FLAGS.INTERNAL_COMMENT_SEARCH
    ]) {
      expect(row(flag)).toBeNull()
    }
  })

  test('shows the override over the deployment default', ({ render }) => {
    render(<FeatureFlags />)

    expect(toggle(CI).checked).toBe(!ciDefault)
    expect(within(row(CI)).getByText('Sys Admin')).toBeInTheDocument()
  })

  test('shows the deployment value for flags without an override', ({
    render
  }) => {
    render(<FeatureFlags />)

    expect(toggle(LCJFIP).checked).toBe(getDeploymentFeatureFlag(LCJFIP))
    expect(
      within(row(LCJFIP)).getByText('featureFlags.usingDefault')
    ).toBeInTheDocument()
  })

  test('saves a change only after confirmation, then reloads to apply it', async ({
    render
  }) => {
    render(<FeatureFlags />)

    fireEvent.click(toggle(LCJFIP))
    expect(mockUpdateMutateAsync).not.toHaveBeenCalled()
    save()

    await waitFor(() => expect(reload).toHaveBeenCalled())
    expect(mockUpdateMutateAsync).toHaveBeenCalledWith({
      flag: LCJFIP,
      enabled: !getDeploymentFeatureFlag(LCJFIP)
    })
    expect(mockResetMutateAsync).not.toHaveBeenCalled()
    expect(sessionStorage.getItem(SAVED_FEATURE_FLAG_KEY)).toBe(LCJFIP)
    // The modal stays open, with its content, while the page reloads
    expect(
      document.querySelector('[data-test="feature-flag-confirm"]')
    ).toBeInTheDocument()
  })

  test('saves without reloading when the reload box is unticked', async ({
    render
  }) => {
    render(<FeatureFlags />)

    fireEvent.click(toggle(LCJFIP))
    const reloadBox = screen.getByRole('checkbox', {
      name: 'featureFlags.reloadAfterSave'
    }) as HTMLInputElement
    expect(reloadBox.checked).toBe(true)
    fireEvent.click(reloadBox)
    save()

    await waitFor(() =>
      expect(mockTriggerAlert).toHaveBeenCalledWith({
        message: 'featureFlags.savedWithoutReload',
        severity: 'success'
      })
    )
    expect(mockUpdateMutateAsync).toHaveBeenCalled()
    expect(reload).not.toHaveBeenCalled()
    expect(sessionStorage.getItem(SAVED_FEATURE_FLAG_KEY)).toBeNull()
  })

  test('confirms the saved change once the page has reloaded', async ({
    render
  }) => {
    sessionStorage.setItem(SAVED_FEATURE_FLAG_KEY, LCJFIP)
    render(<FeatureFlags />)

    await waitFor(() =>
      expect(mockTriggerAlert).toHaveBeenCalledWith({
        message: 'featureFlags.saved',
        severity: 'success'
      })
    )
    expect(sessionStorage.getItem(SAVED_FEATURE_FLAG_KEY)).toBeNull()
  })

  test('does nothing when the change is cancelled', async ({ render }) => {
    render(<FeatureFlags />)

    fireEvent.click(toggle(LCJFIP))
    fireEvent.click(screen.getByRole('button', { name: 'common:cancelBtn' }))

    await waitFor(() =>
      expect(
        screen.queryByRole('button', { name: 'common:saveBtn' })
      ).toBeNull()
    )
    expect(mockUpdateMutateAsync).not.toHaveBeenCalled()
  })

  test('removes the override when a flag is switched back to its default', async ({
    render
  }) => {
    render(<FeatureFlags />)

    fireEvent.click(toggle(CI))
    expect(
      screen.getByText('featureFlags.confirmDefaultNote')
    ).toBeInTheDocument()
    save()

    await waitFor(() =>
      expect(mockResetMutateAsync).toHaveBeenCalledWith({ flag: CI })
    )
    expect(mockUpdateMutateAsync).not.toHaveBeenCalled()
    expect(reload).toHaveBeenCalled()
  })

  test('resets an override that already matches the default', async ({
    render
  }) => {
    mockOverrides = [{ name: CI, enabled: ciDefault }]
    render(<FeatureFlags />)

    fireEvent.click(resetButton(CI)!)
    expect(
      screen.getByText('featureFlags.confirmResetTitle')
    ).toBeInTheDocument()
    expect(mockResetMutateAsync).not.toHaveBeenCalled()
    save()

    await waitFor(() =>
      expect(mockResetMutateAsync).toHaveBeenCalledWith({ flag: CI })
    )
    expect(mockUpdateMutateAsync).not.toHaveBeenCalled()
  })

  test('offers a reset only for flags with an override', ({ render }) => {
    render(<FeatureFlags />)

    expect(resetButton(CI)).toBeInTheDocument()
    expect(resetButton(LCJFIP)).toBeNull()
  })

  test('reports a failed save', async ({ render }) => {
    mockUpdateMutateAsync.mockRejectedValue(new Error('Network Error'))
    render(<FeatureFlags />)

    fireEvent.click(toggle(LCJFIP))
    save()

    await waitFor(() =>
      expect(mockTriggerAlert).toHaveBeenCalledWith({
        message: 'featureFlags.saveFailed',
        severity: 'error'
      })
    )
    expect(reload).not.toHaveBeenCalled()
  })

  test('shows the server message when the API explains a failure', async ({
    render
  }) => {
    mockUpdateMutateAsync.mockRejectedValue({
      response: { data: { detail: 'Not authorized' } }
    })
    render(<FeatureFlags />)

    fireEvent.click(toggle(LCJFIP))
    save()

    await waitFor(() =>
      expect(mockTriggerAlert).toHaveBeenCalledWith({
        message: 'Not authorized',
        severity: 'error'
      })
    )
  })

  test('falls back to its own message for validation errors', async ({
    render
  }) => {
    mockUpdateMutateAsync.mockRejectedValue({
      response: {
        data: { detail: [{ msg: 'Input should be a valid boolean' }] }
      }
    })
    render(<FeatureFlags />)

    fireEvent.click(toggle(LCJFIP))
    save()

    await waitFor(() =>
      expect(mockTriggerAlert).toHaveBeenCalledWith({
        message: 'featureFlags.saveFailed',
        severity: 'error'
      })
    )
  })

  test('turns off changes when the current settings cannot load', ({
    render
  }) => {
    mockIsError = true
    mockOverrides = []
    render(<FeatureFlags />)

    expect(screen.getByText('featureFlags.loadFailed')).toBeInTheDocument()
    for (const flag of ADMIN_MANAGED_FEATURE_FLAGS) {
      expect(toggle(flag)).toBeDisabled()
    }
  })

  test('groups the flags by area', ({ render }) => {
    render(<FeatureFlags />)

    for (const group of FEATURE_FLAG_GROUPS) {
      const section = document.querySelector(
        `[data-test="feature-flag-group-${group.key}"]`
      ) as HTMLElement
      expect(
        within(section).getByText(`featureFlags.groups.${group.key}`)
      ).toBeInTheDocument()
      for (const flag of group.flags) {
        expect(section.contains(row(flag))).toBe(true)
      }
    }
  })

  test('search shows only the matching flags and their areas', ({ render }) => {
    render(<FeatureFlags />)

    fireEvent.change(
      screen.getByRole('searchbox', { name: 'featureFlags.searchLabel' }),
      { target: { value: 'LCJFIP' } }
    )

    expect(row(LCJFIP)).toBeTruthy()
    expect(row(CI)).toBeNull()
    expect(screen.getByText('featureFlags.groups.programs')).toBeInTheDocument()
    expect(screen.queryByText('featureFlags.groups.creditMarket')).toBeNull()
  })

  test('search says when nothing matches', ({ render }) => {
    render(<FeatureFlags />)

    fireEvent.change(
      screen.getByRole('searchbox', { name: 'featureFlags.searchLabel' }),
      { target: { value: 'no such flag' } }
    )

    expect(screen.getByText('featureFlags.noSearchResults')).toBeInTheDocument()
    for (const flag of ADMIN_MANAGED_FEATURE_FLAGS) {
      expect(row(flag)).toBeNull()
    }
  })

  test("opens a flag's change history", async ({ render }) => {
    render(<FeatureFlags />)

    fireEvent.click(
      within(row(CI)).getByRole('button', {
        name: 'featureFlags.history.openFor'
      })
    )

    expect(
      await screen.findByText('featureFlags.history.title')
    ).toBeInTheDocument()
  })
})

describe('FEATURE_FLAG_GROUPS', () => {
  test('puts every admin-managed flag in exactly one area', () => {
    const grouped = FEATURE_FLAG_GROUPS.flatMap((group) => group.flags)

    expect([...grouped].sort()).toEqual([...ADMIN_MANAGED_FEATURE_FLAGS].sort())
  })
})
