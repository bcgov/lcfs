import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { createMemoryRouter, Link, RouterProvider } from 'react-router-dom'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'
import {
  test,
  type ProviderValue,
  type TestFixtures
} from '@/tests/utils/fixtures'
import { ProponentEOC } from '../ProponentEOC'
import type { EOCResponse } from '../eocTypes'

const api = { get: vi.fn(), put: vi.fn(), post: vi.fn() }
vi.mock('@/services/useApiService', () => ({ useApiService: () => api }))
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({ hasRoles: () => true })
}))
vi.mock('../DocumentTree', () => ({
  default: () => null,
  DocumentTree: () => null
}))
vi.mock('@/components/Comments', () => ({ default: () => null }))
vi.mock('@/components/Documents/DocumentUploadDialog', () => ({
  default: () => null
}))
vi.mock('@/hooks/useDocuments', () => ({
  useDownloadDocument: () => vi.fn()
}))
vi.mock('react-quill-new', () => ({
  default: ({
    value,
    onChange
  }: {
    value: string
    onChange: (value: string) => void
  }) => (
    <textarea
      aria-label="Evidence response"
      value={value}
      onChange={(event) => onChange(event.target.value)}
    />
  )
}))

beforeEach(() => {
  vi.clearAllMocks()
  api.get.mockResolvedValue({
    data: {
      initiativeAgreementId: 2,
      iaCode: 'IA-2',
      actionNumber: 1,
      name: 'Install equipment',
      organizationName: 'Example company',
      status: 'Draft',
      canEdit: true,
      content: { summary_of_work_completed: 'Existing evidence' },
      requirements: [{ id: 'summary_of_work_completed', title: 'Equipment' }]
    }
  })
  api.put.mockImplementation(
    async (_url: string, body: Partial<EOCResponse>) => ({
      data: {
        initiativeAgreementId: 2,
        iaCode: 'IA-2',
        actionNumber: 1,
        name: 'Install equipment',
        organizationName: 'Example company',
        status: 'Draft',
        canEdit: true,
        content: {
          summary_of_work_completed: body.summaryOfWorkCompleted,
          how_evidence_meets_agreement_requirements:
            body.howEvidenceMeetsAgreementRequirements,
          exceptions_limitations_and_context:
            body.exceptionsLimitationsAndContext
        },
        requirements: [{ id: 'summary_of_work_completed', title: 'Equipment' }]
      }
    })
  )
})

const renderInRouter = (
  render: TestFixtures['render'],
  app: TestFixtures['app']
) => {
  const router = createMemoryRouter(
    [
      {
        path: '/eoc',
        element: (
          <>
            <ProponentEOC designatedActionId="3" />
            <Link to="/next">Open another page</Link>
          </>
        )
      },
      { path: '/next', element: <p>Another page</p> }
    ],
    { initialEntries: ['/eoc'] }
  )
  const routerProvider: ProviderValue = {
    kind: 'router',
    wrap: () => <RouterProvider router={router} />
  }
  render(<></>, [
    ...app.filter(({ kind }) => kind !== 'router'),
    routerProvider
  ])
}

test('in-app navigation waits for the user to save or discard dirty evidence', async ({
  render,
  app
}) => {
  renderInRouter(render, app)
  await screen.findByText('Example company')
  fireEvent.change(screen.getAllByLabelText('Evidence response')[0], {
    target: { value: 'Unsaved update' }
  })
  fireEvent.click(screen.getByRole('link', { name: 'Open another page' }))

  expect(
    await screen.findByRole('dialog', { name: 'Unsaved evidence changes' })
  ).toBeInTheDocument()
  expect(screen.queryByText('Another page')).not.toBeInTheDocument()

  fireEvent.click(screen.getByRole('button', { name: 'Stay on page' }))
  await waitFor(() =>
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  )
  fireEvent.click(screen.getByRole('link', { name: 'Open another page' }))
  await screen.findByRole('dialog', { name: 'Unsaved evidence changes' })
  fireEvent.click(screen.getByRole('button', { name: 'Save and leave' }))

  await waitFor(() => expect(api.put).toHaveBeenCalledTimes(1))
  expect(await screen.findByText('Another page')).toBeInTheDocument()
})

// An EOC reopened by a request for additional information (#5545) keeps its
// answer in its own section, apart from the page's whole-draft evidence.
describe('answer to a request for additional information', () => {
  const REQUEST_URL =
    '/initiative-agreements/designated-actions/3/eoc/information-requests/41'
  const answer = (summary: string): EOCResponse => ({
    summaryOfWorkCompleted: summary,
    howEvidenceMeetsAgreementRequirements: 'How',
    exceptionsLimitationsAndContext: 'None'
  })
  const request = {
    id: 41,
    submissionId: 7,
    evidenceRequirementId: 11,
    requirementNumber: 1,
    status: 'Requested',
    missingInformation: '<p>Please add the commissioning report</p>',
    requestedAt: '2026-11-20T18:00:00Z',
    response: answer('Original one'),
    documents: [],
    canEdit: true,
    canSubmit: true
  }
  const requirements = [
    { id: 11, requirementNumber: 1, title: 'Commissioning' },
    { id: 12, requirementNumber: 2, title: 'Invoices' }
  ]
  const submitted = {
    designatedActionId: 3,
    initiativeAgreementId: 2,
    iaCode: 'IA-2',
    actionNumber: 1,
    name: 'Install equipment',
    organizationName: 'Example company',
    status: 'Submitted',
    canEdit: false,
    submittedAt: '2026-11-17T18:00:00Z',
    requirements,
    evidenceResponses: { 11: answer('Original one'), 12: answer('Two') },
    submissions: [
      {
        id: 7,
        status: 'Submitted',
        submittedAt: '2026-11-17T18:00:00Z',
        requirements,
        evidenceResponses: { 11: answer('Original one'), 12: answer('Two') },
        documents: []
      }
    ],
    informationRequests: [request],
    submissionInformationRequests: { 7: [request] }
  }

  const editAnswer = async () => {
    const [section] = await screen.findAllByTestId('eoc-response-section-11')
    fireEvent.change(
      within(section).getAllByLabelText('Evidence response')[0],
      {
        target: { value: 'More detail' }
      }
    )
  }
  const leave = () =>
    fireEvent.click(screen.getByRole('link', { name: 'Open another page' }))

  beforeEach(() => {
    api.get.mockResolvedValue({ data: submitted })
    api.put.mockResolvedValue({ data: submitted })
  })

  test('holds in-app navigation until the answer is saved', async ({
    render,
    app
  }) => {
    renderInRouter(render, app)
    await editAnswer()
    leave()

    expect(
      await screen.findByRole('dialog', { name: 'Unsaved evidence changes' })
    ).toBeInTheDocument()
    expect(screen.queryByText('Another page')).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Stay on page' }))
    await waitFor(() =>
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    )
    expect(screen.getByTestId('eoc-information-status-41')).toHaveTextContent(
      'Unsaved changes'
    )

    leave()
    await screen.findByRole('dialog', { name: 'Unsaved evidence changes' })
    fireEvent.click(screen.getByRole('button', { name: 'Save and leave' }))

    expect(await screen.findByText('Another page')).toBeInTheDocument()
    // The answer saves on its request's route, not the whole-draft one.
    expect(api.put).toHaveBeenCalledTimes(1)
    expect(api.put).toHaveBeenCalledWith(REQUEST_URL, answer('More detail'))
  })

  test('discarding the answer leaves without saving it', async ({
    render,
    app
  }) => {
    renderInRouter(render, app)
    await editAnswer()
    leave()
    await screen.findByRole('dialog', { name: 'Unsaved evidence changes' })
    fireEvent.click(
      screen.getByRole('button', { name: 'Discard changes and leave' })
    )

    expect(await screen.findByText('Another page')).toBeInTheDocument()
    expect(api.put).not.toHaveBeenCalled()
  })

  test('a failed save keeps the user on the page with the reason', async ({
    render,
    app
  }) => {
    api.put.mockRejectedValueOnce({
      response: { data: { detail: 'This request is no longer open.' } }
    })
    renderInRouter(render, app)
    await editAnswer()
    leave()
    const dialog = await screen.findByRole('dialog', {
      name: 'Unsaved evidence changes'
    })
    fireEvent.click(screen.getByRole('button', { name: 'Save and leave' }))

    expect(
      await within(dialog).findByText('This request is no longer open.')
    ).toBeInTheDocument()
    expect(screen.queryByText('Another page')).not.toBeInTheDocument()
  })

  test('a saved answer does not hold navigation', async ({ render, app }) => {
    renderInRouter(render, app)
    await editAnswer()
    fireEvent.click(screen.getByTestId('eoc-information-save-41'))
    await waitFor(() =>
      expect(screen.getByTestId('eoc-information-status-41')).toHaveTextContent(
        'Saved.'
      )
    )
    leave()

    expect(await screen.findByText('Another page')).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })
})
