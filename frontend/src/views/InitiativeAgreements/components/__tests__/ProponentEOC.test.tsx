import type { ComponentProps } from 'react'
import { act, fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, vi } from 'vite-plus/test'
import { test } from '@/tests/utils/fixtures'
import { ProponentEOC } from '../ProponentEOC'
import type Comments from '@/components/Comments'
import type DocumentUploadDialog from '@/components/Documents/DocumentUploadDialog'
import type DocumentTree from '../DocumentTree'

let signer = false
let submitted = false
const api = { get: vi.fn(), put: vi.fn(), post: vi.fn() }
const navigationBlocker = vi.hoisted(() => ({
  state: 'unblocked',
  shouldBlock: false,
  reset: vi.fn(),
  proceed: vi.fn()
}))
vi.mock('@/services/useApiService', () => ({ useApiService: () => api }))
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({ hasRoles: () => signer })
}))
vi.mock('react-router-dom', async (original) => ({
  ...(await original<typeof import('react-router-dom')>()),
  useParams: () => ({ initiativeAgreementId: '2' }),
  useBlocker: (shouldBlock: () => boolean) => {
    navigationBlocker.shouldBlock = shouldBlock()
    return navigationBlocker
  }
}))
vi.mock('../DocumentTree', () => ({
  default: ({
    readOnly,
    headerAction
  }: ComponentProps<typeof DocumentTree>) => (
    <div data-test="document-tree" data-read-only={String(readOnly)}>
      {headerAction}
    </div>
  ),
  DocumentTree: ({
    readOnly,
    headerAction
  }: ComponentProps<typeof DocumentTree>) => (
    <div data-test="document-tree" data-read-only={String(readOnly)}>
      {headerAction}
    </div>
  )
}))
vi.mock('@/components/Comments', () => ({
  default: (props: ComponentProps<typeof Comments>) => (
    <div data-enable-attachments={String(props.enableAttachments)}>
      Shared comments
    </div>
  )
}))
vi.mock('@/components/Documents/DocumentUploadDialog', () => ({
  default: ({ open, close }: ComponentProps<typeof DocumentUploadDialog>) =>
    open ? <button onClick={close}>Finish upload</button> : null
}))
vi.mock('react-quill-new', () => ({
  default: ({
    value,
    onChange,
    readOnly
  }: {
    value: string
    onChange: (value: string) => void
    readOnly?: boolean
  }) => (
    <textarea
      aria-label="Evidence response"
      value={value}
      disabled={readOnly}
      onChange={(event) => onChange(event.target.value)}
    />
  )
}))

beforeEach(() => {
  signer = false
  submitted = false
  vi.clearAllMocks()
  navigationBlocker.state = 'unblocked'
  navigationBlocker.shouldBlock = false
  api.get.mockImplementation(async () => ({
    data: {
      initiativeAgreementId: 2,
      iaCode: 'IA-2',
      actionNumber: 1,
      name: 'Install equipment',
      organizationName: 'Example company',
      status: submitted ? 'Submitted' : 'Draft',
      submittedAt: submitted ? '2026-11-17T18:00:00Z' : null,
      content: { summary_of_work_completed: 'Existing evidence' },
      requirements: [
        {
          id: 'summary_of_work_completed',
          title: 'Equipment',
          description: 'Provide installation evidence'
        }
      ]
    }
  }))
  api.put.mockResolvedValue({ data: {} })
  api.post.mockImplementation(async () => {
    submitted = true
    return { data: {} }
  })
})

test('proponents save and autosave but cannot sign or submit', async ({
  render,
  app
}) => {
  render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  expect(screen.getByText('Initiative agreement:')).toBeInTheDocument()
  expect(screen.getAllByText('IA-2').length).toBeGreaterThan(0)
  expect(
    screen.queryByRole('button', { name: 'Submit evidence' })
  ).not.toBeInTheDocument()
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Expand all' }))
  fireEvent.change(screen.getAllByLabelText('Evidence response')[0], {
    target: { value: '<p>Updated&nbsp;evidence</p>' }
  })
  await waitFor(
    () =>
      expect(api.put).toHaveBeenCalledWith(
        '/initiative-agreements/designated-actions/3/eoc',
        {
          evidenceResponses: {
            summary_of_work_completed: {
              summaryOfWorkCompleted: '<p>Updated evidence</p>',
              howEvidenceMeetsAgreementRequirements: '',
              exceptionsLimitationsAndContext: ''
            }
          },
          declarationAccepted: false
        }
      ),
    { timeout: 2500 }
  )
  await waitFor(() =>
    expect(screen.getByRole('button', { name: 'Save' })).toBeEnabled()
  )
  fireEvent.click(screen.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(api.put).toHaveBeenCalledTimes(2))
  expect(api.post).not.toHaveBeenCalled()
})

test('signers accept declaration and submitted evidence becomes read-only', async ({
  render,
  app
}) => {
  signer = true
  render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  expect(screen.getByRole('button', { name: 'Submit evidence' })).toBeDisabled()
  fireEvent.click(screen.getByRole('checkbox'))
  fireEvent.click(screen.getByRole('button', { name: 'Submit evidence' }))
  await waitFor(() =>
    expect(api.post).toHaveBeenCalledWith(
      '/initiative-agreements/designated-actions/3/eoc/submit',
      {
        evidenceResponses: {
          summary_of_work_completed: {
            summaryOfWorkCompleted: 'Existing evidence',
            howEvidenceMeetsAgreementRequirements: '',
            exceptionsLimitationsAndContext: ''
          }
        },
        declarationAccepted: true
      }
    )
  )
  await waitFor(() =>
    expect(
      screen.queryByRole('button', { name: 'Save' })
    ).not.toBeInTheDocument()
  )
  expect(screen.getByTestId('document-tree')).toHaveAttribute(
    'data-read-only',
    'true'
  )
  expect(screen.getAllByLabelText('Evidence response')[0]).toBeDisabled()
  expect(screen.getByText('Shared comments')).toBeInTheDocument()
  expect(
    screen.getByText('Shared comments').closest('[data-enable-attachments]')
  ).toHaveAttribute('data-enable-attachments', 'false')
})

test('shows the revision event and plain-text request message to the proponent', async ({
  render,
  app
}) => {
  const requestMessage = 'Please upload <em>signed permits</em>.'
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
      revisionRequest: {
        eventType: 'Information requested',
        message: requestMessage
      },
      requirements: [{ id: 'summary_of_work_completed', title: 'Equipment' }]
    }
  })

  render(<ProponentEOC designatedActionId="3" />, app)
  const revisionAlert = await screen.findByRole('alert')
  expect(revisionAlert).toHaveTextContent(
    'Revision requested: Information requested'
  )
  expect(revisionAlert).toHaveTextContent(requestMessage)
  expect(revisionAlert.querySelector('em')).not.toBeInTheDocument()
})

test('does not show revision instructions on a normal draft', async ({
  render,
  app
}) => {
  render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  expect(screen.queryByText(/Revision requested:/)).not.toBeInTheDocument()
})

test('failed saves preserve content and show an error', async ({
  render,
  app
}) => {
  api.put.mockRejectedValue(new Error('Network error'))
  render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  fireEvent.click(screen.getByRole('button', { name: 'Save' }))
  await screen.findByText(/Unable to save evidence/)
  expect(screen.getAllByLabelText('Evidence response')[0]).toHaveValue(
    '<p>Existing evidence</p>'
  )
})

test('manual save cancels the debounce and failed saves are not retried', async ({
  render,
  app
}) => {
  api.put.mockRejectedValue(new Error('Network error'))
  render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  fireEvent.change(screen.getAllByLabelText('Evidence response')[0], {
    target: { value: 'Unsaved evidence' }
  })
  fireEvent.click(screen.getByRole('button', { name: 'Save' }))
  await screen.findByText(/Unable to save evidence/)
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 1100))
  })

  expect(api.put).toHaveBeenCalledTimes(1)
  expect(screen.getAllByLabelText('Evidence response')[0]).toHaveValue(
    '<p>Unsaved evidence</p>'
  )
})

test('submitting cancels a pending autosave while the submission is in flight', async ({
  render,
  app
}) => {
  signer = true
  let resolveSubmission!: () => void
  api.post.mockImplementation(
    () =>
      new Promise((resolve) => {
        resolveSubmission = () => {
          submitted = true
          resolve({ data: {} })
        }
      })
  )
  render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  fireEvent.change(screen.getAllByLabelText('Evidence response')[0], {
    target: { value: 'Evidence being submitted' }
  })
  fireEvent.click(screen.getByRole('checkbox'))
  fireEvent.click(screen.getByRole('button', { name: 'Submit evidence' }))
  await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1))

  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 1100))
  })
  expect(api.put).not.toHaveBeenCalled()

  await act(async () => resolveSubmission())
  await screen.findByText('Evidence submitted.')
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 50))
  })
  expect(api.put).not.toHaveBeenCalled()
  expect(screen.queryByText(/Unable to save evidence/)).not.toBeInTheDocument()
})

test('draft saves refresh the EOC cache and later query data updates the editor', async ({
  render,
  app,
  query
}) => {
  let serverContent = 'Existing evidence'
  const savedData = {
    initiativeAgreementId: 2,
    iaCode: 'IA-2',
    actionNumber: 1,
    name: 'Install equipment',
    organizationName: 'Example company',
    status: 'Draft',
    evidenceResponses: {
      summary_of_work_completed: { summaryOfWorkCompleted: 'Saved evidence' }
    },
    requirements: [{ id: 'summary_of_work_completed', title: 'Equipment' }]
  }
  api.get.mockImplementation(async () => ({
    data: {
      ...savedData,
      evidenceResponses: {
        summary_of_work_completed: { summaryOfWorkCompleted: serverContent }
      }
    }
  }))
  api.put.mockResolvedValue({ data: savedData })
  const view = render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  fireEvent.click(screen.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(api.put).toHaveBeenCalledTimes(1))
  expect(query.client.getQueryData(['designated-action-eoc', '3'])).toEqual(
    savedData
  )

  serverContent = 'Newer saved evidence'
  await act(async () => {
    await query.client.invalidateQueries({
      queryKey: ['designated-action-eoc', '3']
    })
  })
  await waitFor(() =>
    expect(screen.getAllByLabelText('Evidence response')[0]).toHaveValue(
      '<p>Newer saved evidence</p>'
    )
  )
  view.unmount()
})

test('blocks dirty in-app navigation and offers save or discard actions', async ({
  render,
  app
}) => {
  signer = true
  const view = render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  fireEvent.change(screen.getAllByLabelText('Evidence response')[0], {
    target: { value: 'Unsaved evidence' }
  })
  expect(navigationBlocker.shouldBlock).toBe(true)

  navigationBlocker.state = 'blocked'
  view.rerender(<ProponentEOC designatedActionId="3" />)
  expect(
    await screen.findByRole('dialog', { name: 'Unsaved evidence changes' })
  ).toBeInTheDocument()
  fireEvent.click(
    screen.getByRole('button', { name: 'Discard changes and leave' })
  )
  expect(navigationBlocker.proceed).toHaveBeenCalled()
})

test('refreshes the evidence document tree when the upload dialog closes', async ({
  render,
  app,
  query
}) => {
  const invalidateQueries = vi.spyOn(query.client, 'invalidateQueries')
  render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  fireEvent.click(screen.getByRole('button', { name: 'Manage documents' }))
  fireEvent.click(screen.getByRole('button', { name: 'Finish upload' }))
  expect(invalidateQueries).toHaveBeenCalledWith({
    queryKey: ['document-tree', 'designatedAction', '3']
  })
})

test('government review locks disable draft edits and document management', async ({
  render,
  app
}) => {
  signer = true
  api.get.mockResolvedValue({
    data: {
      initiativeAgreementId: 2,
      iaCode: 'IA-2',
      actionNumber: 1,
      name: 'Install equipment',
      organizationName: 'Example company',
      status: 'Draft',
      daStatus: 'Approved',
      canEdit: false,
      content: { summary_of_work_completed: 'Existing evidence' },
      requirements: [{ id: 'summary_of_work_completed', title: 'Equipment' }]
    }
  })
  render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  expect(screen.queryByRole('button', { name: 'Save' })).not.toBeInTheDocument()
  expect(
    screen.queryByRole('button', { name: 'Submit evidence' })
  ).not.toBeInTheDocument()
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument()
  expect(screen.getAllByLabelText('Evidence response')[0]).toBeDisabled()
  expect(screen.getByTestId('document-tree')).toHaveAttribute(
    'data-read-only',
    'true'
  )
  expect(screen.getByText('Shared comments')).toBeInTheDocument()
})

test('IDIR read-only evidence updates when the latest submitted package refetches', async ({
  render,
  app,
  query
}) => {
  let text = 'Initial submitted evidence'
  const payload = () => ({
    data: {
      initiativeAgreementId: 2,
      iaCode: 'IA-2',
      actionNumber: 1,
      name: 'Equipment',
      organizationName: 'Example',
      status: 'Draft',
      canEdit: true,
      content: { summary_of_work_completed: 'Mutable draft' },
      requirements: [
        { id: 'summary_of_work_completed', title: 'Summary of work completed' }
      ],
      submissions: [
        {
          id: 7,
          submittedAt: '2026-11-17T18:00:00Z',
          evidenceResponses: {
            summary_of_work_completed: { summaryOfWorkCompleted: text }
          },
          requirements: [
            {
              id: 'summary_of_work_completed',
              title: 'Summary of work completed'
            }
          ],
          documents: [
            {
              documentId: 9,
              fileName: 'Original.pdf',
              folderPath: ['Original folder']
            }
          ]
        }
      ]
    }
  })
  api.get.mockImplementation(async () => payload())
  render(<ProponentEOC designatedActionId="3" readOnly />, app)
  await waitFor(() =>
    expect(screen.getAllByLabelText('Evidence response')[0]).toHaveValue(
      '<p>Initial submitted evidence</p>'
    )
  )
  expect(
    screen.getByRole('button', { name: /Original folder \/ Original.pdf/ })
  ).toBeInTheDocument()
  text = 'Newly submitted evidence'
  await act(async () => {
    await query.client.invalidateQueries({
      queryKey: ['designated-action-eoc', '3']
    })
  })
  await waitFor(() =>
    expect(screen.getAllByLabelText('Evidence response')[0]).toHaveValue(
      '<p>Newly submitted evidence</p>'
    )
  )
  expect(screen.getAllByLabelText('Evidence response')[0]).toBeDisabled()
  expect(
    screen.getByRole('button', { name: /Original folder \/ Original.pdf/ })
  ).toBeInTheDocument()
})

test('a reopened revision requires a fresh signing declaration', async ({
  render,
  app,
  query
}) => {
  signer = true
  render(<ProponentEOC designatedActionId="3" />, app)
  await screen.findByText('Example company')
  fireEvent.click(screen.getByRole('checkbox'))
  fireEvent.click(screen.getByRole('button', { name: 'Submit evidence' }))
  await waitFor(() =>
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument()
  )
  submitted = false
  await act(async () => {
    await query.client.invalidateQueries({
      queryKey: ['designated-action-eoc', '3']
    })
  })
  expect(await screen.findByRole('checkbox')).not.toBeChecked()
  expect(screen.getByRole('button', { name: 'Submit evidence' })).toBeDisabled()
})
