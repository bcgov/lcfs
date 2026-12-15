import { describe, it, expect, vi } from 'vite-plus/test'
import { initiativeAgreementRoutes } from '../initiativeAgreementRoutes'
import type { AppRouteObject, RouteHandle } from '../../types'

function expectRouteWithHandle(
  route: AppRouteObject | undefined
): asserts route is AppRouteObject & { handle: RouteHandle } {
  expect(route).toBeDefined()
  if (!route?.handle) throw new Error('Expected route to have a handle')
}

function expectRouteWithCrumb(
  route: AppRouteObject | undefined
): asserts route is AppRouteObject & {
  handle: RouteHandle & { crumb: () => string }
} {
  expectRouteWithHandle(route)
  expect(route.handle.crumb).toBeDefined()
  if (!route.handle.crumb) throw new Error('Expected route to have a crumb')
}

vi.mock('@/constants/config', () => ({
  FEATURE_FLAGS: { INITIATIVE_AGREEMENTS: 'initiativeAgreements' },
  isFeatureEnabled: vi.fn(() => false)
}))

// Mock the view components
vi.mock('@/views/InitiativeAgreements', () => ({
  InitiativeAgreements: () => 'InitiativeAgreements',
  InitiativeAgreementDetail: () => 'InitiativeAgreementDetail',
  NewInitiativeAgreement: () => 'NewInitiativeAgreement',
  DesignatedActionDetail: () => 'DesignatedActionDetail',
  DesignatedActions: () => 'DesignatedActions'
}))

vi.mock('../routes', () => ({
  __esModule: true,
  default: {
    INITIATIVE_AGREEMENTS: {
      LIST: '/initiative-agreements',
      ACTIONS_LIST: '/initiative-agreements/designated-actions',
      NEW: '/initiative-agreements/new',
      VIEW: '/initiative-agreements/:initiativeAgreementId',
      ACTION_VIEW:
        '/initiative-agreements/:initiativeAgreementId/designated-actions/:designatedActionId'
    }
  }
}))

describe('initiativeAgreementRoutes', () => {
  it('should export the list and detail route configurations', () => {
    expect(Array.isArray(initiativeAgreementRoutes)).toBe(true)
    expect(initiativeAgreementRoutes).toHaveLength(5)
  })

  it('should have correct route structure for the agreements list', () => {
    const listRoute = initiativeAgreementRoutes.find(
      (route) => route.path === '/initiative-agreements'
    )
    expectRouteWithCrumb(listRoute)
    expect(listRoute.handle.title).toBe('Initiative agreements')
    expect(listRoute.handle.crumb()).toBe('Initiative agreements')
  })

  it('lists every designated action on its own tab route (#5078)', () => {
    const tabRoute = initiativeAgreementRoutes.find(
      (route) => route.path === '/initiative-agreements/designated-actions'
    )
    expectRouteWithCrumb(tabRoute)
    expect(tabRoute.handle.title).toBe('Designated actions')
    expect(tabRoute.handle.crumb()).toBe('Designated actions')
  })

  it('has a static route for the blank new agreement page (#5552)', () => {
    const newRoute = initiativeAgreementRoutes.find(
      (route) => route.path === '/initiative-agreements/new'
    )
    expectRouteWithCrumb(newRoute)
    expect(newRoute.handle.title).toBe('New initiative agreement')
    expect(newRoute.handle.crumb()).toBe('New initiative agreement')
  })

  it('should have correct route structure for the agreement detail page', () => {
    const detailRoute = initiativeAgreementRoutes.find(
      (route) => route.path === '/initiative-agreements/:initiativeAgreementId'
    )
    expectRouteWithCrumb(detailRoute)
    expect(detailRoute.handle.title).toBe('Initiative agreement')
    expect(detailRoute.handle.crumb()).toBe('Initiative agreement')
  })

  it('should have correct route structure for the designated action detail', () => {
    const actionRoute = initiativeAgreementRoutes.find(
      (route) =>
        route.path ===
        '/initiative-agreements/:initiativeAgreementId/designated-actions/:designatedActionId'
    )
    expectRouteWithCrumb(actionRoute)
    expect(actionRoute.handle.title).toBe('Designated action')
    expect(actionRoute.handle.crumb()).toBe('Designated action')
  })
})
