import { describe, expect, it } from 'vite-plus/test'
import ROUTES from '@/routes/routes'
import { findPages } from './pages'

describe('findPages', () => {
  it('applies route eligibility before limiting ranked suggestions', () => {
    const eligibleRoutes = new Set<string>([
      ROUTES.FUEL_CODES.BULLETINS,
      ROUTES.FUEL_CODES.MY_LIST
    ])

    const pages = findPages(
      'co',
      false,
      () => false,
      5,
      (route) => eligibleRoutes.has(route)
    )

    expect(pages.map(({ route }) => route)).toEqual([
      ROUTES.FUEL_CODES.BULLETINS,
      ROUTES.FUEL_CODES.MY_LIST
    ])
    expect(pages).toHaveLength(2)
  })

  it('retains the default limit when no route filter is provided', () => {
    expect(findPages('co', false, () => false)).toHaveLength(5)
  })
})
