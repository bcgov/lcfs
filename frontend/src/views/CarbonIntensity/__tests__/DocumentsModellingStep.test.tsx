import { test } from '@/tests/utils/fixtures'
import 'react'
import { afterEach, beforeEach, describe, expect, vi } from 'vite-plus/test'
import { cleanup, fireEvent, screen, waitFor } from '@testing-library/react'

import { DocumentsModellingStep } from '@/views/CarbonIntensity/components/DocumentsModellingStep'
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, options: { fileName?: string } = {}) => {
      if (key === 'carbonIntensity:step3.deleteDocumentConfirmText') {
        return `Are you sure you want to delete ${options.fileName}?`
      }
      return key
    }
  })
}))

let mockDocs: Array<{
  documentId: number
  fileName: string
  fileSize?: number
  documentCategory?: string
  displayName?: string
  createDate?: string
  scanStatus?: string
}> = []
const mockUpload = vi.fn().mockResolvedValue({})
const mockDelete = vi.fn().mockResolvedValue({})
const mockUpdate = vi.fn().mockResolvedValue({})
const mockDownloadDoc = vi.fn().mockResolvedValue({})

vi.mock('@/hooks/useDocuments', () => ({
  useDocuments: vi.fn(() => ({ data: mockDocs, isLoading: false })),
  useUploadDocument: vi.fn(() => ({
    mutateAsync: mockUpload,
    isPending: false
  })),
  useDeleteDocument: vi.fn(() => ({
    mutateAsync: mockDelete,
    isPending: false
  })),
  useUpdateDocument: vi.fn(() => ({
    mutateAsync: mockUpdate
  })),
  useDownloadDocument: vi.fn(() => mockDownloadDoc)
}))

vi.mock('@/components/Documents/DocumentPreviewButton', () => ({
  __esModule: true,
  default: () => (
    <button type="button" data-test="document-preview-button">
      Preview document
    </button>
  )
}))

const mockDownload = vi.fn().mockResolvedValue({})
vi.mock('@/services/useApiService', () => ({
  useApiService: () => ({ download: mockDownload, get: vi.fn(), post: vi.fn() })
}))

// The shared upload modal is exercised by its own DocumentTable tests; stub it
// here so we can assert Step 3 opens it (rather than the OS file browser).
vi.mock('@/components/Documents/DocumentUploadDialog', () => ({
  __esModule: true,
  default: ({
    open,
    parentType,
    parentID
  }: {
    open: boolean
    parentType: string
    parentID?: string | number
  }) =>
    open ? (
      <div
        data-test="ci-step3-upload-dialog"
        data-parent-type={parentType}
        data-parent-id={String(parentID)}
      />
    ) : null
}))

const baseCi = { ciApplicationId: 99, supportingDocumentOther: '' }

describe('DocumentsModellingStep (simplified upload — #4669)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockDocs = []
  })
  afterEach(cleanup)

  test('renders a single upload control, description input, and Save/Delete', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <DocumentsModellingStep
        ciApplication={baseCi}
        onSave={vi.fn()}
        onDelete={vi.fn()}
      />,
      [query, theme, localization, router]
    )
    expect(screen.getByTestId('ci-step3-upload-supporting')).toBeInTheDocument()
    // The separate GHGenius upload control was removed by the simplification.
    expect(
      screen.queryByTestId('ci-step3-upload-ghgenius')
    ).not.toBeInTheDocument()
    expect(screen.getByTestId('ci-step3-guidance')).toBeInTheDocument()
    expect(screen.getByTestId('ci-step3-other-description')).toBeInTheDocument()
    expect(screen.getByTestId('ci-step3-save-btn')).toBeInTheDocument()
    expect(screen.getByTestId('ci-step3-delete-btn')).toBeInTheDocument()
  })

  test('hides the uploaded-documents list until a document exists', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<DocumentsModellingStep ciApplication={baseCi} onSave={vi.fn()} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(
      screen.queryByTestId('ci-step3-uploaded-list')
    ).not.toBeInTheDocument()
  })

  test('shows the uploaded-documents list once a document exists', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockDocs = [
      {
        documentId: 1,
        fileName: 'tech.pdf',
        fileSize: 100,
        documentCategory: 'supporting'
      }
    ]
    render(<DocumentsModellingStep ciApplication={baseCi} onSave={vi.fn()} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(screen.getByTestId('ci-step3-uploaded-list')).toBeInTheDocument()
    expect(screen.getByTestId('ci-step3-uploaded-row')).toBeInTheDocument()
  })

  test('downloads the document when its file name is clicked (#4645)', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockDocs = [
      {
        documentId: 7,
        fileName: 'tech.pdf',
        fileSize: 100,
        documentCategory: 'supporting'
      }
    ]
    render(<DocumentsModellingStep ciApplication={baseCi} onSave={vi.fn()} />, [
      query,
      theme,
      localization,
      router
    ])
    fireEvent.click(screen.getByTestId('ci-step3-download-doc'))
    expect(mockDownloadDoc).toHaveBeenCalledWith(7, 'tech.pdf')
  })

  test('downloads a renamed document using its display name', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockDocs = [
      {
        documentId: 8,
        fileName: 'tech.pdf',
        displayName: 'My Renamed Report.pdf',
        fileSize: 100,
        documentCategory: 'supporting'
      }
    ]
    render(<DocumentsModellingStep ciApplication={baseCi} onSave={vi.fn()} />, [
      query,
      theme,
      localization,
      router
    ])
    fireEvent.click(screen.getByTestId('ci-step3-download-doc'))
    expect(mockDownloadDoc).toHaveBeenCalledWith(8, 'My Renamed Report.pdf')
  })

  test('shows a confirmation modal before deleting a document', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockDocs = [
      {
        documentId: 7,
        fileName: 'tech.pdf',
        fileSize: 100,
        documentCategory: 'supporting'
      }
    ]
    render(<DocumentsModellingStep ciApplication={baseCi} onSave={vi.fn()} />, [
      query,
      theme,
      localization,
      router
    ])

    fireEvent.click(screen.getByTestId('ci-step3-delete-doc'))

    expect(
      screen.getByText('carbonIntensity:step3.deleteDocumentConfirmTitle')
    ).toBeInTheDocument()
    expect(
      screen.getByText('Are you sure you want to delete tech.pdf?')
    ).toBeInTheDocument()
    expect(mockDelete).not.toHaveBeenCalled()
  })

  test('deletes a document after confirmation', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockDocs = [
      {
        documentId: 7,
        fileName: 'tech.pdf',
        fileSize: 100,
        documentCategory: 'supporting'
      }
    ]
    render(<DocumentsModellingStep ciApplication={baseCi} onSave={vi.fn()} />, [
      query,
      theme,
      localization,
      router
    ])

    fireEvent.click(screen.getByTestId('ci-step3-delete-doc'))
    fireEvent.click(screen.getByText('common:deleteBtn'))

    await waitFor(() => expect(mockDelete).toHaveBeenCalledWith(7))
  })

  test('does not delete a document when confirmation is cancelled', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockDocs = [
      {
        documentId: 7,
        fileName: 'tech.pdf',
        fileSize: 100,
        documentCategory: 'supporting'
      }
    ]
    render(<DocumentsModellingStep ciApplication={baseCi} onSave={vi.fn()} />, [
      query,
      theme,
      localization,
      router
    ])

    fireEvent.click(screen.getByTestId('ci-step3-delete-doc'))
    fireEvent.click(screen.getByText('common:cancelBtn'))

    expect(mockDelete).not.toHaveBeenCalled()
    expect(
      screen.queryByText('carbonIntensity:step3.deleteDocumentConfirmTitle')
    ).not.toBeInTheDocument()
  })

  test('allows Save & proceed with no uploads (required-doc validation disabled)', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn().mockResolvedValue(undefined)
    render(
      <DocumentsModellingStep
        ciApplication={{ ...baseCi, supportingDocumentOther: 'CCS notes' }}
        onSave={onSave}
      />,
      [query, theme, localization, router]
    )
    const btn = screen.getByTestId('ci-step3-save-btn')
    expect(btn).not.toBeDisabled()
    fireEvent.click(btn)
    await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1))
    expect(onSave.mock.calls[0][0].supportingDocumentOther).toBe('CCS notes')
  })

  test('opens the shared upload modal instead of the OS file browser (#4740)', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<DocumentsModellingStep ciApplication={baseCi} onSave={vi.fn()} />, [
      query,
      theme,
      localization,
      router
    ])
    // The modal is not open (and the browser is not triggered) until the user
    // clicks the upload control.
    expect(
      screen.queryByTestId('ci-step3-upload-dialog')
    ).not.toBeInTheDocument()

    fireEvent.click(screen.getByTestId('ci-step3-upload-supporting'))

    const dialog = screen.getByTestId('ci-step3-upload-dialog')
    expect(dialog).toBeInTheDocument()
    // Wired to the common component for this CI application.
    expect(dialog).toHaveAttribute('data-parent-type', 'ci_application')
    expect(dialog).toHaveAttribute('data-parent-id', '99')
  })

  test('does not open the upload modal while the upload control is disabled (readOnly)', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <DocumentsModellingStep
        ciApplication={baseCi}
        onSave={vi.fn()}
        readOnly
      />,
      [query, theme, localization, router]
    )
    fireEvent.click(screen.getByTestId('ci-step3-upload-supporting'))
    expect(
      screen.queryByTestId('ci-step3-upload-dialog')
    ).not.toBeInTheDocument()
  })
})
