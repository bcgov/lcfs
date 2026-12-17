import { vi, describe, expect, beforeEach } from 'vite-plus/test'
import { screen, fireEvent } from '@testing-library/react'
import { FeatureFlagHistory } from '../FeatureFlagHistory'
import { FEATURE_FLAGS, getDeploymentFeatureFlag } from '@/constants/config'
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

const mockUseHistory = vi.fn()

vi.mock('@/hooks/useFeatureFlags', () => ({
  useFeatureFlagHistory: (...args: unknown[]) => mockUseHistory(...args)
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const flag = FEATURE_FLAGS.LCJFIP
const entries = () =>
  document.querySelectorAll('[data-test="feature-flag-history-entry"]')

describe('FeatureFlagHistory', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockUseHistory.mockReturnValue({
      data: [
        {
          change: 'reset_to_default',
          changedBy: 'sysadmin',
          changedAt: '2026-12-16T21:00:00Z'
        },
        {
          change: 'turned_on',
          changedBy: 'otheradmin',
          changedAt: '2026-12-16T20:00:00Z'
        }
      ],
      isLoading: false,
      isError: false
    })
  })

  test('lists the value each change left, with who made it, newest first', ({
    render
  }) => {
    render(<FeatureFlagHistory flag={flag} open onClose={vi.fn()} />)

    expect(entries()).toHaveLength(2)
    // A reset shows the deployment value it restored
    expect(entries()[0].textContent).toContain(
      getDeploymentFeatureFlag(flag) ? 'featureFlags.on' : 'featureFlags.off'
    )
    expect(entries()[0].textContent).toContain('sysadmin')
    expect(entries()[1].textContent).toContain('featureFlags.on')
    expect(entries()[1].textContent).toContain('otheradmin')
    expect(mockUseHistory).toHaveBeenCalledWith(flag, { enabled: true })
  })

  test('says when a flag has never been changed', ({ render }) => {
    mockUseHistory.mockReturnValue({
      data: [],
      isLoading: false,
      isError: false
    })
    render(<FeatureFlagHistory flag={flag} open onClose={vi.fn()} />)

    expect(screen.getByText('featureFlags.history.empty')).toBeInTheDocument()
  })

  test('reports a failed load', ({ render }) => {
    mockUseHistory.mockReturnValue({
      data: undefined,
      isLoading: false,
      isError: true
    })
    render(<FeatureFlagHistory flag={flag} open onClose={vi.fn()} />)

    expect(
      screen.getByText('featureFlags.history.loadFailed')
    ).toBeInTheDocument()
  })

  test('does not fetch while closed', ({ render }) => {
    render(<FeatureFlagHistory flag={flag} open={false} onClose={vi.fn()} />)

    expect(mockUseHistory).toHaveBeenCalledWith(flag, { enabled: false })
    expect(entries()).toHaveLength(0)
  })

  test('closes from its close button', ({ render }) => {
    const onClose = vi.fn()
    render(<FeatureFlagHistory flag={flag} open onClose={onClose} />)

    fireEvent.click(
      screen.getByRole('button', { name: 'featureFlags.history.close' })
    )

    expect(onClose).toHaveBeenCalled()
  })
})
