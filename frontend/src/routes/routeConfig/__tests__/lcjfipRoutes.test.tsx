import { screen } from '@testing-library/react'
import { Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, vi } from 'vite-plus/test'

import { CONFIG, FEATURE_FLAGS } from '@/constants/config'
import { roles } from '@/constants/roles'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useLCJFIPApplications } from '@/hooks/useLCJFIP'
import ROUTES from '@/routes/routes'
import { test } from '@/tests/utils/fixtures'
import type { TestRender } from '@/tests/utils/fixtures'
import type { ProviderValue, RouterProviderValue } from '@/tests/utils/fixtures'
import { lcjfipRoutes } from '../lcjfipRoutes'

vi.mock('@/hooks/useCurrentUser')
vi.mock('@/hooks/useLCJFIP')
vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: () => <div data-test="lcjfip-grid" />
}))

const PAGE_TITLE = 'Low carbon jet fuel incentive program (LCJFIP) application'
const initialFlag = CONFIG.feature_flags.lcjfip

const renderRoute = (
  render: TestRender,
  {
    router,
    theme,
    i18n
  }: {
    router: RouterProviderValue
    theme: ProviderValue
    i18n: ProviderValue
  }
) => {
  const [route] = lcjfipRoutes
  return render(
    <Routes>
      <Route path={route.path} element={route.element} />
      <Route path={ROUTES.DASHBOARD} element={<div data-test="dashboard" />} />
    </Routes>,
    [router.with({ initialEntries: [ROUTES.LCJFIP.MAIN] }), theme, i18n]
  )
}

describe('lcjfipRoutes', () => {
  afterEach(() => {
    CONFIG.feature_flags.lcjfip = initialFlag
  })

  test('serves the index under Jet fuel, crumbed as in the mock-up (#5541)', () => {
    expect(FEATURE_FLAGS.LCJFIP).toBe('lcjfip')
    const [route] = lcjfipRoutes
    expect(route.path).toBe('/jet-fuel/lcjfip')
    expect(route.handle?.title).toBe('LCJFIP application')
    expect(route.handle?.crumb?.()).toBe('LCJFIP application')
  })

  test('serves the application form, titled for the breadcrumb (#5532)', () => {
    const applicationRoutes = lcjfipRoutes.slice(1)
    expect(applicationRoutes.map((r) => r.path)).toEqual([
      '/jet-fuel/lcjfip/applications/new',
      '/jet-fuel/lcjfip/applications/:applicationId'
    ])
    for (const applicationRoute of applicationRoutes) {
      expect(applicationRoute.handle?.title).toBe('LCJFIP application')
    }
  })

  test('renders both form routes with one component, so opening a new draft keeps the form', () => {
    const [newApplication, application] = lcjfipRoutes.slice(1)
    expect(newApplication.element).toBe(application.element)
  })

  test('renders the page when the flag is on', async ({
    render,
    router,
    theme,
    i18n
  }) => {
    CONFIG.feature_flags.lcjfip = true
    vi.mocked(useLCJFIPApplications).mockReturnValue({
      data: {
        applications: [],
        pagination: { total: 0, page: 1, size: 10, totalPages: 0 }
      },
      isLoading: false,
      isError: false
    })
    vi.mocked(useCurrentUser).mockReturnValue({
      data: { isGovernmentUser: true, roles: [{ name: roles.director }] }
    } as never)
    renderRoute(render, { router, theme, i18n })

    expect(await screen.findByText(PAGE_TITLE)).toBeInTheDocument()
  })

  test('sends everyone to the dashboard when the flag is off', async ({
    render,
    router,
    theme,
    i18n
  }) => {
    CONFIG.feature_flags.lcjfip = false
    vi.mocked(useCurrentUser).mockReturnValue({
      data: { isGovernmentUser: true, roles: [{ name: roles.director }] }
    } as never)
    renderRoute(render, { router, theme, i18n })

    expect(await screen.findByTestId('dashboard')).toBeInTheDocument()
    expect(screen.queryByText(PAGE_TITLE)).not.toBeInTheDocument()
  })
})
