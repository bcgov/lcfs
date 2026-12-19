import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse } from 'msw'
import { afterEach, describe, expect, vi } from 'vite-plus/test'
import axe from 'axe-core'

import { CONFIG } from '@/constants/config'
import type {
  LCJFIPApplication,
  LCJFIPLetter,
  LCJFIPLetterPreview
} from '@/hooks/useLCJFIP'
import type { TestFixtures } from '@/tests/utils/fixtures'
import { test } from '@/tests/utils/fixtures'
import { LettersSection } from '../components/LettersSection'
import { lettersFor, parseApplicationNumber } from '../letters'

vi.mock('@react-keycloak/web', () => ({
  useKeycloak: () => ({ keycloak: { authenticated: true, token: 'test' } })
}))
vi.mock('@/contexts/AuthorizationContext', () => ({
  useAuthorization: () => ({
    setForbidden: vi.fn(),
    addErrorRef: vi.fn(),
    setErrorStatus: vi.fn(),
    serverErrorBlockedRef: { current: false }
  })
}))

const INITIAL_API_BASE = CONFIG.API_BASE

const approvedApplication = (
  overrides: Partial<LCJFIPApplication> = {}
): LCJFIPApplication => ({
  lcjfipApplicationId: 7,
  applicationNumber: 'JF-7',
  status: 'Approved',
  organization: null,
  contact: null,
  carTypeIds: [],
  certificateTypeId: null,
  incentiveOptionId: 1,
  incentiveType: 'Cash',
  estimatedCarbonIntensity: null,
  fuelCode: null,
  requestedIncentiveVolume: null,
  totalEstimatedVolume: null,
  maxIncentiveRatePerLitre: null,
  estimatedIncentiveAmount: 1125000,
  fuelSupplierOrganization: null,
  fuelSupplierLegalName: null,
  fuelSupplierContactFirstName: null,
  fuelSupplierContactLastName: null,
  fuelSupplierContactEmail: null,
  applicationPeriod: '2027 Intake',
  signedBy: null,
  signedDate: null,
  purchaseDetails: [],
  createDate: null,
  updateDate: null,
  ...overrides
})

const ISSUED: LCJFIPLetter = {
  lcjfipLetterId: 3,
  letterType: 'Award',
  title: 'Incentive Award Letter',
  reference: 'R-1',
  letterDate: '2027-01-05',
  applicationNumbers: ['JF-7'],
  templateVersion: 'draft',
  issuedBy: 'analyst',
  issuedDate: '2027-01-05T18:00:00Z'
}

type Fixtures = Pick<
  TestFixtures,
  'render' | 'query' | 'theme' | 'localization' | 'i18n' | 'server'
>

const mockApi = (
  server: TestFixtures['server'],
  {
    preview,
    letters = []
  }: { preview: LCJFIPLetterPreview; letters?: LCJFIPLetter[] }
) => {
  CONFIG.API_BASE = 'http://localhost:8000/api'
  const calls: { previews: unknown[]; issues: unknown[] } = {
    previews: [],
    issues: []
  }
  server.httpOverwrite('get', '/lcjfip/applications/7/letters', () =>
    HttpResponse.json(letters)
  )
  server.httpOverwrite(
    'post',
    '/lcjfip/applications/7/letters/preview',
    async ({ request }) => {
      calls.previews.push(await request.json())
      return HttpResponse.json(preview)
    }
  )
  server.httpOverwrite(
    'post',
    '/lcjfip/applications/7/letters',
    async ({ request }) => {
      calls.issues.push(await request.json())
      return HttpResponse.json(ISSUED, { status: 201 })
    }
  )
  return calls
}

const renderSection = (
  { render, query, theme, localization, i18n }: Fixtures,
  application: LCJFIPApplication,
  canIssue = true
) =>
  render(<LettersSection application={application} canIssue={canIssue} />, [
    query,
    theme,
    localization,
    i18n
  ])

const READY: LCJFIPLetterPreview = {
  html: '<p>Letter</p>',
  missingFields: [],
  canIssue: true
}

describe('LCJFIP letters', () => {
  afterEach(() => {
    CONFIG.API_BASE = INITIAL_API_BASE
  })

  test('offers the disbursement letter for the incentive type', () => {
    expect(lettersFor('Cash')).toEqual(['Award', 'CashDisbursement'])
    expect(lettersFor('Credit')).toEqual(['Award', 'CreditDisbursement'])
    expect(lettersFor(null)).toEqual(['Award'])
    expect(parseApplicationNumber('JF-12')).toBe(12)
    expect(parseApplicationNumber('jf 3')).toBe(3)
    expect(parseApplicationNumber('JF-')).toBeNull()
  })

  test('previews an award letter, then issues it', async ({
    render,
    query,
    theme,
    localization,
    i18n,
    server
  }) => {
    const calls = mockApi(server, { preview: READY })
    renderSection(
      { render, query, theme, localization, i18n, server },
      approvedApplication()
    )
    const user = userEvent.setup()

    // Issuing waits for a preview.
    expect(screen.getByRole('button', { name: 'Issue letter' })).toBeDisabled()
    // The amount starts at the applicant's estimate.
    expect(screen.getByTestId('lcjfip-letter-award-amount')).toHaveValue(
      1125000
    )

    await user.type(screen.getByTestId('lcjfip-letter-ref'), 'LCJF-1')
    await user.click(screen.getByRole('button', { name: 'Preview letter' }))

    expect(await screen.findByTitle('Letter preview')).toBeInTheDocument()
    expect(calls.previews[0]).toMatchObject({
      letterType: 'Award',
      reference: 'LCJF-1',
      lines: [{ lcjfipApplicationId: 7, amount: 1125000 }]
    })
    // The preview frame runs no scripts.
    expect(screen.getByTitle('Letter preview')).toHaveAttribute('sandbox', '')

    await user.click(screen.getByRole('button', { name: 'Issue letter' }))
    expect(await screen.findByText('Letter issued.')).toBeInTheDocument()
    expect(calls.issues).toEqual([calls.previews[0]])
  })

  test('lists unresolved fields and keeps Issue disabled', async ({
    render,
    query,
    theme,
    localization,
    i18n,
    server
  }) => {
    mockApi(server, {
      preview: { html: '<p>x</p>', missingFields: ['Ref'], canIssue: false }
    })
    renderSection(
      { render, query, theme, localization, i18n, server },
      approvedApplication()
    )
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Preview letter' }))

    const missing = await screen.findByTestId('lcjfip-letter-missing')
    expect(within(missing).getByText('Ref')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Issue letter' })).toBeDisabled()
  })

  test('asks for a new preview after a value changes', async ({
    render,
    query,
    theme,
    localization,
    i18n,
    server
  }) => {
    mockApi(server, { preview: READY })
    renderSection(
      { render, query, theme, localization, i18n, server },
      approvedApplication()
    )
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Preview letter' }))
    await screen.findByTitle('Letter preview')
    expect(screen.getByRole('button', { name: 'Issue letter' })).toBeEnabled()

    await user.type(screen.getByTestId('lcjfip-letter-ref'), 'X')
    expect(
      screen.getByText(/values changed since the preview/)
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Issue letter' })).toBeDisabled()
  })

  test('builds a cash disbursement letter with added applications', async ({
    render,
    query,
    theme,
    localization,
    i18n,
    server
  }) => {
    const calls = mockApi(server, { preview: READY })
    renderSection(
      { render, query, theme, localization, i18n, server },
      approvedApplication()
    )
    const user = userEvent.setup()

    await user.click(screen.getByRole('combobox', { name: 'Letter' }))
    await user.click(
      await screen.findByRole('option', {
        name: 'Cash incentive disbursement letter'
      })
    )
    // The cash template has no Ref.
    expect(screen.queryByTestId('lcjfip-letter-ref')).not.toBeInTheDocument()

    await user.type(screen.getByTestId('lcjfip-letter-amount-7'), '400000')
    await user.type(screen.getByTestId('lcjfip-letter-add-input'), 'JF-9')
    await user.click(screen.getByTestId('lcjfip-letter-add'))
    await user.type(screen.getByTestId('lcjfip-letter-amount-9'), '250000.5')
    await user.click(screen.getByRole('button', { name: 'Preview letter' }))

    await waitFor(() => expect(calls.previews).toHaveLength(1))
    expect(calls.previews[0]).toMatchObject({
      letterType: 'CashDisbursement',
      reference: null,
      lines: [
        { lcjfipApplicationId: 7, amount: 400000 },
        { lcjfipApplicationId: 9, amount: 250000.5 }
      ]
    })

    await user.click(screen.getByRole('button', { name: 'Remove JF-9' }))
    expect(
      screen.queryByTestId('lcjfip-letter-amount-9')
    ).not.toBeInTheDocument()
  })

  test('hides Issue from staff who cannot issue and lists issued letters', async ({
    render,
    query,
    theme,
    localization,
    i18n,
    server
  }) => {
    mockApi(server, { preview: READY, letters: [ISSUED] })
    renderSection(
      { render, query, theme, localization, i18n, server },
      approvedApplication(),
      false
    )
    expect(
      screen.queryByRole('button', { name: 'Issue letter' })
    ).not.toBeInTheDocument()
    expect(
      screen.getByText('Only an IA analyst can issue letters.')
    ).toBeInTheDocument()
    const table = await screen.findByTestId('lcjfip-issued-letters')
    expect(
      within(table).getByText('Incentive Award Letter')
    ).toBeInTheDocument()
    expect(
      within(table).getByRole('button', {
        name: 'Download Incentive Award Letter dated 2027-01-05 as PDF'
      })
    ).toBeInTheDocument()
  })

  test('has no machine-detectable accessibility violations', async ({
    render,
    query,
    theme,
    localization,
    i18n,
    server
  }) => {
    mockApi(server, { preview: READY, letters: [ISSUED] })
    const { container } = renderSection(
      { render, query, theme, localization, i18n, server },
      approvedApplication()
    )
    await screen.findByTestId('lcjfip-issued-letters')
    const results = await axe.run(container)
    expect(results.violations).toEqual([])
  })
})
