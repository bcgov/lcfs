import { test } from '@/tests/utils/fixtures'
import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi, describe, expect, beforeEach } from 'vite-plus/test'
import type { DocumentMetadata } from '@/types/documents'
import type { TestFixtures } from '@/tests/utils/fixtures'
import type { ProviderValue } from '@/tests/utils/fixtures'
import DocumentScanStatus from '../DocumentScanStatus'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useReviewDocumentScan } from '@/hooks/useDocuments'

vi.mock('@/hooks/useCurrentUser', () => ({ useCurrentUser: vi.fn() }))
vi.mock('@/hooks/useDocuments', () => ({ useReviewDocumentScan: vi.fn() }))

const FINDINGS = [
  'Contains macros (2 code modules)',
  'Runs automatically when the file is opened'
]

const pendingDocument = {
  documentId: 7,
  fileName: 'ghg-model.xlsm',
  fileSize: 100,
  createDate: null,
  scanStatus: 'pending_approval',
  scanFindings: FINDINGS
}

const asUser = ({ government = false, administrator = false } = {}) =>
  vi.mocked(useCurrentUser).mockReturnValue({
    data: { isGovernmentUser: government },
    hasRoles: vi.fn((role) => administrator && role === 'Administrator'),
    hasAnyRole: vi.fn((role) =>
      role === 'Administrator' ? administrator : false
    ),
    sameOrganization: vi.fn(() => false),
    fullName: vi.fn(() => ''),
    status: 'success',
    fetchStatus: 'idle',
    isPending: false,
    isLoading: false,
    isFetching: false,
    isPlaceholderData: false,
    isRefetching: false,
    isInitialLoading: false,
    isEnabled: true,
    isSuccess: true,
    isError: false,
    isFetched: true,
    isFetchedAfterMount: true,
    isStale: false,
    isPaused: false,
    isLoadingError: false,
    isRefetchError: false,
    error: null,
    dataUpdatedAt: 0,
    errorUpdatedAt: 0,
    failureCount: 0,
    failureReason: null,
    errorUpdateCount: 0,
    refetch: vi.fn(),
    promise: Promise.resolve({ isGovernmentUser: government })
  } as ReturnType<typeof useCurrentUser>)

describe('DocumentScanStatus', () => {
  let reviewScan: ReturnType<typeof vi.fn>

  beforeEach(() => {
    vi.clearAllMocks()
    reviewScan = vi.fn().mockResolvedValue({})
    vi.mocked(useReviewDocumentScan).mockReturnValue({
      mutate: vi.fn(),
      mutateAsync: reviewScan,
      reset: vi.fn(),
      status: 'idle',
      isIdle: true,
      isPending: false,
      isError: false,
      isSuccess: false,
      isPaused: false,
      data: undefined,
      error: null,
      variables: undefined,
      submittedAt: 0,
      failureCount: 0,
      failureReason: null,
      context: undefined
    } as ReturnType<typeof useReviewDocumentScan>)
  })

  const renderStatus = (
    render: TestFixtures['render'],
    providers: readonly ProviderValue[],
    document: DocumentMetadata = pendingDocument as DocumentMetadata
  ) =>
    render(
      <DocumentScanStatus
        document={document}
        parentType="ci_application"
        parentID={5}
      />,
      providers
    )

  for (const scanStatus of ['clean', 'legacy', undefined]) {
    test(`shows nothing for a ${scanStatus} file`, ({
      render,
      theme,
      i18n
    }) => {
      asUser({ government: true, administrator: true })
      renderStatus(render, [theme, i18n], {
        documentId: 1,
        fileName: 'clean-file.xlsx',
        fileSize: 100,
        createDate: null,
        scanStatus
      })
      expect(screen.queryByTestId('document-scan-status')).toBeNull()
    })
  }

  const confirmIn = async (name: string) =>
    fireEvent.click(
      within(await screen.findByRole('dialog')).getByRole('button', { name })
    )

  test('a supplier sees only that the file is under review', async ({
    render,
    theme,
    i18n
  }) => {
    asUser()
    renderStatus(render, [theme, i18n])

    expect(await screen.findByText('Under review')).toBeInTheDocument()
    expect(screen.queryByTestId('document-scan-approve')).toBeNull()
    expect(screen.queryByText(FINDINGS[1])).toBeNull()
  })

  test('staff see the flag but only administrators can decide', async ({
    render,
    theme,
    i18n
  }) => {
    asUser({ government: true })
    renderStatus(render, [theme, i18n])

    expect(
      await screen.findByText('Contains macros – awaiting approval')
    ).toBeInTheDocument()
    expect(screen.queryByTestId('document-scan-approve')).toBeNull()
    expect(screen.queryByTestId('document-scan-reject')).toBeNull()
  })

  test('staff can open the findings from the keyboard', async ({
    render,
    theme,
    i18n
  }) => {
    asUser({ government: true })
    renderStatus(render, [theme, i18n])

    const chip = await screen.findByTestId('document-scan-status')
    expect(chip).toHaveAttribute('tabindex', '0')
    await userEvent.tab()

    expect(chip).toHaveFocus()
    expect(await screen.findByText(FINDINGS[0])).toBeInTheDocument()
  })

  test('a chip without findings is not a tab stop', async ({
    render,
    theme,
    i18n
  }) => {
    asUser()
    renderStatus(render, [theme, i18n])

    const chip = await screen.findByTestId('document-scan-status')
    expect(chip).not.toHaveAttribute('tabindex')
  })

  test('an administrator approves after seeing the findings', async ({
    render,
    theme,
    i18n
  }) => {
    asUser({ government: true, administrator: true })
    renderStatus(render, [theme, i18n])

    fireEvent.click(await screen.findByTestId('document-scan-approve'))

    expect(await screen.findByText('Approve this file?')).toBeInTheDocument()
    expect(screen.getByText(FINDINGS[1])).toBeInTheDocument()

    await confirmIn('Approve')

    await waitFor(() =>
      expect(reviewScan).toHaveBeenCalledWith({
        documentID: 7,
        decision: 'approve'
      })
    )
  })

  test('an administrator can reject the file', async ({
    render,
    theme,
    i18n
  }) => {
    asUser({ government: true, administrator: true })
    renderStatus(render, [theme, i18n])

    fireEvent.click(await screen.findByTestId('document-scan-reject'))
    await confirmIn('Reject')

    await waitFor(() =>
      expect(reviewScan).toHaveBeenCalledWith({
        documentID: 7,
        decision: 'reject'
      })
    )
  })

  test('a failed decision says so', async ({ render, theme, i18n }) => {
    asUser({ government: true, administrator: true })
    reviewScan.mockRejectedValue(new Error('boom'))
    renderStatus(render, [theme, i18n])

    fireEvent.click(await screen.findByTestId('document-scan-approve'))
    await confirmIn('Approve')

    expect(
      await screen.findByText(
        "The decision couldn't be saved, please try again."
      )
    ).toBeInTheDocument()
  })

  test('approved files are marked for staff only', async ({
    render,
    theme,
    i18n
  }) => {
    const approved = { ...pendingDocument, scanStatus: 'approved' }

    asUser({ government: true })
    const { unmount } = renderStatus(render, [theme, i18n], approved)
    expect(await screen.findByText('Macros approved')).toBeInTheDocument()
    unmount()

    asUser()
    renderStatus(render, [theme, i18n], approved)
    expect(screen.queryByTestId('document-scan-status')).toBeNull()
  })

  test('rejected files are marked for everyone', async ({
    render,
    theme,
    i18n
  }) => {
    asUser()
    renderStatus(render, [theme, i18n], {
      ...pendingDocument,
      scanStatus: 'rejected'
    })
    expect(await screen.findByText('Rejected')).toBeInTheDocument()
  })
})
