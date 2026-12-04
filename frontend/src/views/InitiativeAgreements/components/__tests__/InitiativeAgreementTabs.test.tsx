import 'react'
import { afterEach, beforeEach, describe, expect, vi } from 'vite-plus/test'

import { cleanup, fireEvent, screen } from '@testing-library/react'

import { InitiativeAgreementTabs } from '../InitiativeAgreementTabs'
import { ROUTES } from '@/routes/routes'
import { roles } from '@/constants/roles'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

let mockRoles: string[] = [roles.ia_analyst]
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    data: { roles: mockRoles.map((name) => ({ name })) },
    hasRoles: (...names: string[]) => names.some((n) => mockRoles.includes(n)),
    hasAnyRole: (...names: string[]) => names.some((n) => mockRoles.includes(n))
  })
}))

const mockNavigate = vi.fn()
let mockLocation: { pathname: string; search: string } = {
  pathname: ROUTES.INITIATIVE_AGREEMENTS.LIST,
  search: ''
}
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
    useLocation: () => mockLocation
  }
})

const selected = (key: string) =>
  screen
    .getByTestId(`initiative-agreements-tab-${key}`)
    .getAttribute('aria-selected')

describe('InitiativeAgreementTabs', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockRoles = [roles.ia_analyst]
    mockLocation = { pathname: ROUTES.INITIATIVE_AGREEMENTS.LIST, search: '' }
  })
  afterEach(cleanup)

  test('offers the agreements and designated actions tabs, and no ledger', ({
    render,
    app
  }) => {
    render(<InitiativeAgreementTabs />, app)

    expect(
      screen.getByTestId('initiative-agreements-tab-initiativeAgreements')
    ).toBeInTheDocument()
    expect(
      screen.getByTestId('initiative-agreements-tab-designatedActions')
    ).toBeInTheDocument()
    // Removed by an earlier product decision; the wireframe still shows
    // it, and #5078 leaves it out on purpose.
    expect(screen.queryByText(/credit ledger/i)).not.toBeInTheDocument()
  })

  test('selects the agreements tab on the index and an agreement page', ({
    render,
    app
  }) => {
    render(<InitiativeAgreementTabs />, app)
    expect(selected('initiativeAgreements')).toBe('true')
    cleanup()

    mockLocation = { pathname: '/initiative-agreements/7', search: '' }
    render(<InitiativeAgreementTabs />, app)
    expect(selected('initiativeAgreements')).toBe('true')
    expect(selected('designatedActions')).toBe('false')
  })

  test('selects the actions tab on its list and on an action page', ({
    render,
    app
  }) => {
    mockLocation = {
      pathname: ROUTES.INITIATIVE_AGREEMENTS.ACTIONS_LIST,
      search: ''
    }
    render(<InitiativeAgreementTabs />, app)
    expect(selected('designatedActions')).toBe('true')
    cleanup()

    // The action's page belongs with the actions tab however it was
    // reached, even though its URL lives under the agreement.
    mockLocation = {
      pathname: '/initiative-agreements/7/designated-actions/12',
      search: ''
    }
    render(<InitiativeAgreementTabs />, app)
    expect(selected('designatedActions')).toBe('true')
    expect(selected('initiativeAgreements')).toBe('false')
  })

  test('offers a proponent only the agreements tab (#4893)', ({
    render,
    app
  }) => {
    // The actions list is IDIR-only and its endpoint refuses proponents;
    // a tab that bounces them off it would be worse than none.
    mockRoles = [roles.ia_proponent]
    render(<InitiativeAgreementTabs />, app)

    expect(
      screen.getByTestId('initiative-agreements-tab-initiativeAgreements')
    ).toBeInTheDocument()
    expect(
      screen.queryByTestId('initiative-agreements-tab-designatedActions')
    ).not.toBeInTheDocument()
  })

  test('navigates to the tab that is clicked', ({ render, app }) => {
    render(<InitiativeAgreementTabs />, app)

    fireEvent.click(
      screen.getByTestId('initiative-agreements-tab-designatedActions')
    )

    expect(mockNavigate).toHaveBeenCalledWith(
      ROUTES.INITIATIVE_AGREEMENTS.ACTIONS_LIST
    )
  })

  describe('from subpages below the index pages', () => {
    const AGREEMENT_PAGE = '/initiative-agreements/7'
    const ACTION_PAGE = '/initiative-agreements/7/designated-actions/12'
    const click = (key: string) =>
      fireEvent.click(screen.getByTestId(`initiative-agreements-tab-${key}`))

    test.for([
      ['an agreement page', AGREEMENT_PAGE],
      ['a designated action page', ACTION_PAGE]
    ])(
      'agreements tab returns to the agreements index from %s',
      ([, pathname], { render, app }) => {
        mockLocation = { pathname, search: '' }
        render(<InitiativeAgreementTabs />, app)

        click('initiativeAgreements')

        expect(mockNavigate).toHaveBeenCalledWith(
          ROUTES.INITIATIVE_AGREEMENTS.LIST
        )
      }
    )

    test.for([
      ['an agreement page', AGREEMENT_PAGE],
      ['a designated action page', ACTION_PAGE]
    ])(
      'designated actions tab returns to the actions index from %s',
      ([, pathname], { render, app }) => {
        mockLocation = { pathname, search: '' }
        render(<InitiativeAgreementTabs />, app)

        click('designatedActions')

        expect(mockNavigate).toHaveBeenCalledWith(
          ROUTES.INITIATIVE_AGREEMENTS.ACTIONS_LIST
        )
      }
    )

    test.for([
      ['initiativeAgreements', ROUTES.INITIATIVE_AGREEMENTS.LIST],
      ['designatedActions', ROUTES.INITIATIVE_AGREEMENTS.ACTIONS_LIST]
    ])(
      'the %s tab does not navigate to the index already being viewed',
      ([key, pathname], { render, app }) => {
        mockLocation = { pathname, search: '?page=2' }
        render(<InitiativeAgreementTabs />, app)

        click(key)

        expect(mockNavigate).not.toHaveBeenCalled()
      }
    )

    test('treats a trailing slash as the same index page', ({
      render,
      app
    }) => {
      mockLocation = {
        pathname: `${ROUTES.INITIATIVE_AGREEMENTS.LIST}/`,
        search: ''
      }
      render(<InitiativeAgreementTabs />, app)

      click('initiativeAgreements')

      expect(mockNavigate).not.toHaveBeenCalled()
    })
  })
})
