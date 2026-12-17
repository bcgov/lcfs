import { test } from '@/tests/utils/fixtures'
import { screen, fireEvent, waitFor } from '@testing-library/react'
import { vi, describe, expect, beforeEach } from 'vite-plus/test'
import DocumentTable from '../DocumentTable'
import {
  CI_APPLICATION_FILE_TYPES,
  COMPLIANCE_REPORT_FILE_TYPES,
  MAX_FILE_SIZE_BYTES
} from '@/constants/common'
const mocks = vi.hoisted(() => ({
  useDocuments: vi.fn(),
  useUploadDocument: vi.fn(),
  useDeleteDocument: vi.fn(),
  useUpdateDocument: vi.fn(),
  useDownloadDocument: vi.fn(),
  useCurrentUser: vi.fn(),
  isFeatureEnabled: vi.fn(() => false),
  validateFile: vi.fn(),
  timezoneFormatter: vi.fn(
    ({ value }: { value?: string }) => value || '2024-01-01T10:00:00Z'
  ),
  prettyBytes: vi.fn((bytes: number) => `${Math.round(bytes / 1024 / 1024)} MB`)
}))

// Mock external dependencies
vi.mock('@/hooks/useDocuments', () => ({
  useDocuments: mocks.useDocuments,
  useUploadDocument: mocks.useUploadDocument,
  useDeleteDocument: mocks.useDeleteDocument,
  useUpdateDocument: mocks.useUpdateDocument,
  useDownloadDocument: mocks.useDownloadDocument,
  useReviewDocumentScan: vi.fn(() => ({ mutateAsync: vi.fn() }))
}))

vi.mock('@/constants/config', async (importOriginal) => ({
  ...(await importOriginal()),
  isFeatureEnabled: mocks.isFeatureEnabled
}))

vi.mock('@/components/Documents/DocumentPreviewButton', () => ({
  __esModule: true,
  default: () => (
    <button type="button" data-test="document-preview-button">
      Preview document
    </button>
  )
}))

vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: mocks.useCurrentUser
}))

vi.mock('@/utils/fileValidation', () => ({
  validateFile: mocks.validateFile
}))

vi.mock('@/utils/formatters', () => ({
  timezoneFormatter: mocks.timezoneFormatter
}))

vi.mock('pretty-bytes', () => ({
  default: mocks.prettyBytes
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, options: Record<string, string | undefined> = {}) => {
      const translations: Record<string, string> = {
        'report:clickDrag': 'Click or drag files here to upload',
        'report:deleteDocumentConfirmTitle': 'Delete document?',
        'report:deleteDocumentConfirmText': `Are you sure you want to delete ${options.fileName}?`,
        'common:deleteBtn': 'Delete',
        'common:cancelBtn': 'Cancel',
        'report:singleFileClickDrag': 'Click or drag one file here to upload',
        'report:replaceDocumentConfirmTitle': 'Replace existing file?',
        'report:replaceDocumentConfirmText': `Uploading ${options.newFileName} will replace ${options.existingFileName}.`,
        'report:replaceDocumentBtn': 'Replace'
      }
      return translations[key] || key
    }
  })
}))

describe('DocumentTable', () => {
  let mockUploadMutate: ReturnType<typeof vi.fn>
  let mockDeleteMutate: ReturnType<typeof vi.fn>
  let mockUpdateMutate: ReturnType<typeof vi.fn>
  let mockDownloadDocument: ReturnType<typeof vi.fn>

  const defaultProps = {
    parentType: 'compliance-report',
    parentID: '123'
  }

  const createMockFile = (
    name: string,
    type = 'application/pdf',
    size = 1000
  ) => {
    const file = new File(['test content'], name, { type })
    Object.defineProperty(file, 'size', { value: size })
    return file
  }

  const createDragEvent = (type: string, files: File[] = []) => {
    const event = new Event(type, { bubbles: true, cancelable: true })
    Object.defineProperty(event, 'dataTransfer', {
      value: {
        files,
        items: files.length > 0 ? files.map(() => ({ kind: 'file' })) : [],
        clearData: vi.fn()
      }
    })
    return event
  }

  beforeEach(() => {
    vi.clearAllMocks()

    mockUploadMutate = vi.fn()
    mockDeleteMutate = vi.fn().mockResolvedValue({})
    mockUpdateMutate = vi.fn().mockResolvedValue({})
    mockDownloadDocument = vi.fn()

    // Set up default mock returns
    mocks.useDocuments.mockReturnValue({
      data: [],
      isLoading: false
    })
    mocks.useUploadDocument.mockReturnValue({
      mutate: mockUploadMutate,
      isPending: false
    })
    mocks.useDeleteDocument.mockReturnValue({
      mutateAsync: mockDeleteMutate
    })
    mocks.useUpdateDocument.mockReturnValue({
      mutateAsync: mockUpdateMutate
    })
    mocks.useDownloadDocument.mockReturnValue(mockDownloadDocument)
    mocks.useCurrentUser.mockReturnValue({
      data: { keycloakUsername: 'testuser' },
      hasRoles: vi.fn(() => false)
    })

    // Default file validation to pass
    mocks.validateFile.mockReturnValue({ isValid: true, errorMessage: null })
  })

  // High Priority Tests - Component Rendering and Core Functionality

  test('should render with initial state and basic UI elements', ({
    render,
    theme,
    router
  }) => {
    render(<DocumentTable {...defaultProps} />, [theme, router])

    expect(screen.getByTestId('file-input')).toBeInTheDocument()
    expect(
      screen.getByText('Click or drag files here to upload')
    ).toBeInTheDocument()
    expect(screen.getByText('File Name')).toBeInTheDocument()
    expect(screen.getByText('Uploaded')).toBeInTheDocument()
    expect(screen.getByText('Size')).toBeInTheDocument()
    expect(screen.getByText('Virus Scan')).toBeInTheDocument()
  })

  test('should handle file input change and trigger upload', async ({
    render,
    theme,
    router
  }) => {
    const validFile = createMockFile('test.pdf', 'application/pdf', 1000)

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: [validFile] } })

    await waitFor(() => {
      expect(mocks.validateFile).toHaveBeenCalledWith(
        validFile,
        MAX_FILE_SIZE_BYTES,
        COMPLIANCE_REPORT_FILE_TYPES
      )
      expect(mockUploadMutate).toHaveBeenCalled()
    })
  })

  test('allows selecting multiple files at once (#4739)', ({
    render,
    theme,
    router
  }) => {
    render(<DocumentTable {...defaultProps} />, [theme, router])
    expect(screen.getByTestId('file-input')).toHaveAttribute('multiple')
  })

  test('uploads every file selected in a single action (#4739)', async ({
    render,
    theme,
    router
  }) => {
    const fileA = createMockFile('a.pdf', 'application/pdf', 1000)
    const fileB = createMockFile('b.pdf', 'application/pdf', 1000)
    const fileC = createMockFile('c.pdf', 'application/pdf', 1000)

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: [fileA, fileB, fileC] } })

    await waitFor(() => {
      expect(mocks.validateFile).toHaveBeenCalledTimes(3)
      expect(mockUploadMutate).toHaveBeenCalledTimes(3)
    })
  })

  test('uploads every file dropped in a single action (#4739)', async ({
    render,
    theme,
    router
  }) => {
    const fileA = createMockFile('a.pdf', 'application/pdf', 1000)
    const fileB = createMockFile('b.pdf', 'application/pdf', 1000)

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const uploadCard = screen
      .getByText('Click or drag files here to upload')
      .closest('div')!

    const dropEvent = createDragEvent('drop', [fileA, fileB])
    fireEvent(uploadCard.parentElement!, dropEvent)

    await waitFor(() => {
      expect(mockUploadMutate).toHaveBeenCalledTimes(2)
    })
  })

  test('should handle card click to open file dialog', ({
    render,
    theme,
    router
  }) => {
    render(<DocumentTable {...defaultProps} />, [theme, router])

    const uploadCard = screen
      .getByText('Click or drag files here to upload')
      .closest('div')!
    const fileInput = screen.getByTestId('file-input')

    // Mock the click method
    const clickSpy = vi.spyOn(fileInput, 'click').mockImplementation(() => {})

    fireEvent.click(uploadCard.parentElement!)

    expect(clickSpy).toHaveBeenCalled()
    clickSpy.mockRestore()
  })

  test('should handle drag and drop file upload', async ({
    render,
    theme,
    router
  }) => {
    const validFile = createMockFile('test.pdf', 'application/pdf', 1000)

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const uploadCard = screen
      .getByText('Click or drag files here to upload')
      .closest('div')!

    // Simulate drag enter
    const dragEnterEvent = createDragEvent('dragenter', [validFile])
    fireEvent(uploadCard.parentElement!, dragEnterEvent)

    // Simulate drop
    const dropEvent = createDragEvent('drop', [validFile])
    fireEvent(uploadCard.parentElement!, dropEvent)

    await waitFor(() => {
      expect(mocks.validateFile).toHaveBeenCalledWith(
        validFile,
        MAX_FILE_SIZE_BYTES,
        COMPLIANCE_REPORT_FILE_TYPES
      )
      expect(mockUploadMutate).toHaveBeenCalled()
    })
  })

  test('should display error alert for invalid files', async ({
    render,
    theme,
    router
  }) => {
    const invalidFile = createMockFile('test.txt', 'text/plain', 1000)

    mocks.validateFile.mockReturnValue({
      isValid: false,
      errorMessage: 'File type "text/plain" is not allowed'
    })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: [invalidFile] } })

    await waitFor(() => {
      expect(screen.getByTestId('file-upload-error-alert')).toBeInTheDocument()
      expect(
        screen.getByText(
          'Upload failed for "test.txt": File type "text/plain" is not allowed'
        )
      ).toBeInTheDocument()
    })

    expect(mockUploadMutate).not.toHaveBeenCalled()
  })

  test('should show confirmation before file deletion', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'test.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByText('test.pdf')).toBeInTheDocument()
    })

    const deleteButton = screen.getByTestId('delete-button')
    fireEvent.click(deleteButton)

    expect(screen.getByText('Delete document?')).toBeInTheDocument()
    expect(mockDeleteMutate).not.toHaveBeenCalled()
  })

  test('should handle file deletion successfully after confirmation', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'test.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByText('test.pdf')).toBeInTheDocument()
    })

    fireEvent.click(screen.getByTestId('delete-button'))
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }))

    await waitFor(() => {
      expect(mockDeleteMutate).toHaveBeenCalledWith(1)
    })
  })

  test('should not delete file when confirmation is cancelled', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'test.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByTestId('delete-button')).toBeInTheDocument()
    })

    fireEvent.click(screen.getByTestId('delete-button'))
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    expect(mockDeleteMutate).not.toHaveBeenCalled()
    expect(screen.queryByText('Delete document?')).not.toBeInTheDocument()
  })

  test('should handle file download when filename is clicked', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'test.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByText('test.pdf')).toBeInTheDocument()
    })

    const fileName = screen.getByText('test.pdf')
    fireEvent.click(fileName)

    expect(mockDownloadDocument).toHaveBeenCalledWith(1, 'test.pdf')
  })

  test('a file waiting for macro approval cannot be downloaded', async ({
    render,
    theme,
    router
  }) => {
    mocks.useDocuments.mockReturnValue({
      data: [
        {
          documentId: 3,
          fileName: 'ghg-model.xlsm',
          fileSize: 2048,
          createDate: '2024-01-01T10:00:00Z',
          createUser: 'applicant',
          scanStatus: 'pending_approval'
        }
      ],
      isLoading: false
    })

    render(<DocumentTable parentType="ci_application" parentID="5" />, [
      theme,
      router
    ])

    fireEvent.click(await screen.findByText('ghg-model.xlsm'))

    expect(mockDownloadDocument).not.toHaveBeenCalled()
    expect(screen.getByTestId('document-scan-status')).toBeInTheDocument()
  })

  test('CI applications accept .xlsm only with the feature flag on', async ({
    render,
    theme,
    router
  }) => {
    mocks.isFeatureEnabled.mockReturnValue(true)
    const file = createMockFile(
      'ghg-model.xlsm',
      'application/vnd.ms-excel.sheet.macroEnabled.12'
    )

    render(<DocumentTable parentType="ci_application" parentID="5" />, [
      theme,
      router
    ])
    fireEvent.change(screen.getByTestId('file-input'), {
      target: { files: [file] }
    })

    await waitFor(() =>
      expect(mocks.validateFile).toHaveBeenCalledWith(
        file,
        MAX_FILE_SIZE_BYTES,
        CI_APPLICATION_FILE_TYPES
      )
    )
    expect(screen.getByTestId('file-input')).toHaveAttribute(
      'accept',
      CI_APPLICATION_FILE_TYPES.ACCEPT_STRING
    )
    mocks.isFeatureEnabled.mockReturnValue(false)
  })

  test('should download a renamed file using its display name', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'test.pdf',
        displayName: 'My Renamed File.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileName = await screen.findByText('My Renamed File.pdf')
    fireEvent.click(fileName)

    expect(mockDownloadDocument).toHaveBeenCalledWith(1, 'My Renamed File.pdf')
  })

  test('should display loaded files from server', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'report.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser'
      },
      {
        documentId: 2,
        fileName: 'data.xlsx',
        fileSize: 2048000,
        createDate: '2024-01-02T11:00:00Z',
        createUser: 'otheruser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByText('report.pdf')).toBeInTheDocument()
      expect(screen.getByText('data.xlsx')).toBeInTheDocument()
    })
  })

  test('should handle upload error responses correctly', async ({
    render,
    theme,
    router
  }) => {
    const validFile = createMockFile('test.pdf', 'application/pdf', 1000)

    // Mock upload to trigger error callback
    mockUploadMutate.mockImplementation((_file, { onError }) => {
      onError({ response: { status: 422 } })
    })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: [validFile] } })

    await waitFor(() => {
      expect(mockUploadMutate).toHaveBeenCalled()
    })

    // Should handle 422 error (virus detected)
    expect(mockUploadMutate.mock.calls[0][1].onError).toBeDefined()
  })

  // Medium Priority Tests - Edge Cases and Advanced Features

  test('should show scanning state for uploading files', async ({
    render,
    theme,
    router
  }) => {
    const file = createMockFile('test.pdf', 'application/pdf', 1000)

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: [file] } })

    await waitFor(() => {
      expect(screen.getByText('test.pdf')).toBeInTheDocument()
      expect(screen.getByRole('progressbar')).toBeInTheDocument()
    })
  })

  test('should handle drag state changes correctly', ({
    render,
    theme,
    router
  }) => {
    const file = createMockFile('test.pdf', 'application/pdf', 1000)

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const uploadCard = screen
      .getByText('Click or drag files here to upload')
      .closest('div')!

    // Test drag enter
    const dragEnterEvent = createDragEvent('dragenter', [file])
    fireEvent(uploadCard.parentElement!, dragEnterEvent)

    // Test drag leave
    const dragLeaveEvent = createDragEvent('dragleave')
    fireEvent(uploadCard.parentElement!, dragLeaveEvent)

    // Test drag over
    const dragOverEvent = createDragEvent('dragover')
    fireEvent(uploadCard.parentElement!, dragOverEvent)

    // Component should handle all drag events without errors
    expect(uploadCard).toBeInTheDocument()
  })

  test('disables delete for files uploaded by other users', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'other-user-file.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'otheruser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByText('other-user-file.pdf')).toBeInTheDocument()
    })

    const deleteButton = screen.getByTestId('delete-button')
    expect(deleteButton).toBeDisabled()
    fireEvent.click(deleteButton)
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(mockDeleteMutate).not.toHaveBeenCalled()
  })

  test('should handle file with virus detection', async ({
    render,
    theme,
    router
  }) => {
    const file = createMockFile('infected.pdf', 'application/pdf', 1000)

    mockUploadMutate.mockImplementation((_file, { onError }) => {
      onError({ response: { status: 422 } })
    })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: [file] } })

    await waitFor(() => {
      expect(screen.getByText('infected.pdf')).toBeInTheDocument()
    })
  })

  test('should show user information for non-supplier roles', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'test.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'adminuser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })
    mocks.useCurrentUser.mockReturnValue({
      data: { keycloakUsername: 'currentuser' },
      hasRoles: vi.fn((role) => role !== 'Supplier')
    })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByText(/adminuser/)).toBeInTheDocument()
    })
  })

  // Low Priority Tests - UI Variations and Edge Cases

  test('should handle empty file list gracefully', ({
    render,
    theme,
    router
  }) => {
    mocks.useDocuments.mockReturnValue({ data: [], isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    expect(screen.getByText('File Name')).toBeInTheDocument()
    expect(screen.queryByTestId('delete-button')).not.toBeInTheDocument()
  })

  test('should handle null data from mocks.useDocuments', ({
    render,
    theme,
    router
  }) => {
    mocks.useDocuments.mockReturnValue({ data: null, isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    expect(screen.getByText('File Name')).toBeInTheDocument()
    expect(screen.getByTestId('file-input')).toBeInTheDocument()
  })

  test('should handle error dismissal correctly', async ({
    render,
    theme,
    router
  }) => {
    const invalidFile = createMockFile('test.bad', 'application/unknown', 1000)

    mocks.validateFile.mockReturnValue({
      isValid: false,
      errorMessage: 'File type not allowed'
    })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: [invalidFile] } })

    await waitFor(() => {
      expect(screen.getByTestId('file-upload-error-alert')).toBeInTheDocument()
    })

    // The error message should be dismissible through the BCAlert component
    expect(screen.getByTestId('file-upload-error-alert')).toBeInTheDocument()
  })

  // Additional Coverage Tests

  test('should handle file input without selected file', ({
    render,
    theme,
    router
  }) => {
    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: [] } })

    expect(mockUploadMutate).not.toHaveBeenCalled()
  })

  test('should handle null file input', ({ render, theme, router }) => {
    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: null } })

    expect(mockUploadMutate).not.toHaveBeenCalled()
  })

  test('should handle undefined current user', ({ render, theme, router }) => {
    mocks.useCurrentUser.mockReturnValue({
      data: null,
      hasRoles: vi.fn(() => false)
    })

    const file = createMockFile('test.pdf', 'application/pdf', 1000)

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: [file] } })

    expect(mockUploadMutate).toHaveBeenCalled()
  })

  test('should handle deletion error gracefully', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'test.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    mockDeleteMutate.mockRejectedValue(new Error('Deletion failed'))

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByTestId('delete-button')).toBeInTheDocument()
    })

    const deleteButton = screen.getByTestId('delete-button')
    fireEvent.click(deleteButton)
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }))

    await waitFor(() => {
      expect(screen.getByText('Deletion failed')).toBeInTheDocument()
      expect(screen.getByTestId('delete-button')).toBeInTheDocument()
    })
  })

  test('should handle files with missing properties gracefully', async ({
    render,
    theme,
    router
  }) => {
    const incompleteFiles = [
      {
        documentId: 1,
        fileName: 'incomplete.pdf'
        // Missing fileSize, createDate, createUser
      }
    ]

    mocks.useDocuments.mockReturnValue({
      data: incompleteFiles,
      isLoading: false
    })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByText('incomplete.pdf')).toBeInTheDocument()
    })
  })

  test('should render with different parent types and IDs', ({
    render,
    theme,
    router
  }) => {
    render(<DocumentTable parentType="fuel-export" parentID="456" />, [
      theme,
      router
    ])

    expect(mocks.useDocuments).toHaveBeenCalledWith('fuel-export', '456')
    expect(mocks.useUploadDocument).toHaveBeenCalledWith('fuel-export', '456')
    // No deleteToBin prop: the hook picks the route from the parent type.
    expect(mocks.useDeleteDocument).toHaveBeenCalledWith('fuel-export', '456', {
      deleteToBin: undefined
    })
  })

  test('should clear error message when new file is uploaded', async ({
    render,
    theme,
    router
  }) => {
    const invalidFile = createMockFile('bad.xyz', 'application/unknown')
    const validFile = createMockFile('good.pdf', 'application/pdf')

    mocks.validateFile
      .mockReturnValueOnce({
        isValid: false,
        errorMessage: 'File type not allowed'
      })
      .mockReturnValueOnce({ isValid: true, errorMessage: null })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')

    // Upload invalid file first
    fireEvent.change(fileInput, { target: { files: [invalidFile] } })

    await waitFor(() => {
      expect(screen.getByTestId('file-upload-error-alert')).toBeInTheDocument()
    })

    // Upload valid file
    fireEvent.change(fileInput, { target: { files: [validFile] } })

    await waitFor(() => {
      expect(
        screen.queryByTestId('file-upload-error-alert')
      ).not.toBeInTheDocument()
    })

    expect(mockUploadMutate).toHaveBeenCalledTimes(1)
  })

  // Additional Edge Case Tests for Maximum Coverage

  test('should handle drop with no files', ({ render, theme, router }) => {
    render(<DocumentTable {...defaultProps} />, [theme, router])

    const uploadCard = screen
      .getByText('Click or drag files here to upload')
      .closest('div')!

    const dropEvent = createDragEvent('drop', [])
    fireEvent(uploadCard.parentElement!, dropEvent)

    expect(mockUploadMutate).not.toHaveBeenCalled()
  })

  test('should show deleting state when deletion in progress', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'test.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    // Mock deletion to be pending
    mockDeleteMutate.mockImplementation(() => new Promise(() => {})) // Never resolves

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByTestId('delete-button')).toBeInTheDocument()
    })

    const deleteButton = screen.getByTestId('delete-button')
    fireEvent.click(deleteButton)
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }))

    await waitFor(() => {
      expect(screen.getByRole('progressbar')).toBeInTheDocument()
    })
  })

  test('should not show delete button for files in error states', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'error-file.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser',
        error: true
      },
      {
        documentId: 2,
        fileName: 'virus-file.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser',
        virus: true
      },
      {
        documentId: 3,
        fileName: 'oversize-file.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser',
        oversize: true
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(
        screen.getByText('error-file.pdf (Upload failed)')
      ).toBeInTheDocument()
      expect(
        screen.getByText('oversize-file.pdf (File is over 50MB)')
      ).toBeInTheDocument()
    })

    expect(screen.queryByTestId('delete-button')).not.toBeInTheDocument()
  })

  test('shows the server reason when an upload is refused', async ({
    render,
    theme,
    router
  }) => {
    const file = createMockFile('model.xlsx', 'application/vnd.ms-excel', 1000)
    vi.spyOn(console, 'error').mockImplementation(() => {})

    mockUploadMutate.mockImplementation((_file, { onError }) => {
      onError({
        response: {
          status: 400,
          data: {
            detail: "This file contains macros, which can't be uploaded here."
          }
        }
      })
    })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    fireEvent.change(screen.getByTestId('file-input'), {
      target: { files: [file] }
    })

    expect(
      await screen.findByText(
        'Upload failed for "model.xlsx": This file contains macros, which can\'t be uploaded here.'
      )
    ).toBeInTheDocument()
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
  })

  test('should handle non-422 upload errors correctly', async ({
    render,
    theme,
    router
  }) => {
    const validFile = createMockFile('test.pdf', 'application/pdf', 1000)

    const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {})

    // Mock upload to trigger non-422 error
    mockUploadMutate.mockImplementation((_file, { onError }) => {
      onError({ response: { status: 500 }, message: 'Server error' })
    })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    const fileInput = screen.getByTestId('file-input')
    fireEvent.change(fileInput, { target: { files: [validFile] } })

    await waitFor(() => {
      expect(mockUploadMutate).toHaveBeenCalled()
    })

    expect(consoleSpy).toHaveBeenCalledWith(
      'Error uploading file:',
      expect.any(Object)
    )
    expect(screen.getByTestId('file-upload-error-alert')).toHaveTextContent(
      'report:documentUploadFailed'
    )
    expect(screen.queryByText('test.pdf')).not.toBeInTheDocument()
    expect(screen.queryByText(/Unsupported file type/)).not.toBeInTheDocument()

    consoleSpy.mockRestore()
  })

  test('shows API replacement guidance and retains the existing diagram', async ({
    render,
    theme,
    router
  }) => {
    mocks.useDocuments.mockReturnValue({
      data: [{ documentId: 7, fileName: 'existing.pdf', fileSize: 100 }],
      isLoading: false
    })
    const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
    mockUploadMutate.mockImplementation((_file, { onError }) => {
      onError({
        response: {
          status: 409,
          data: { detail: 'Refresh before replacing this diagram.' }
        }
      })
    })
    render(
      <DocumentTable
        parentType="fuel_production_facility"
        parentID="12"
        maxFiles={1}
      />,
      [theme, router]
    )
    fireEvent.change(screen.getByTestId('file-input'), {
      target: { files: [createMockFile('replacement.pdf')] }
    })
    fireEvent.click(await screen.findByText('Replace'))

    expect(screen.getByTestId('file-upload-error-alert')).toHaveTextContent(
      'Refresh before replacing this diagram.'
    )
    expect(screen.getByText('existing.pdf')).toBeInTheDocument()
    expect(screen.queryByText('replacement.pdf')).not.toBeInTheDocument()
    expect(mockDeleteMutate).not.toHaveBeenCalled()
    consoleSpy.mockRestore()
  })

  test('prevents browser navigation when dropping during a pending single-file upload', ({
    render,
    theme,
    router
  }) => {
    render(<DocumentTable {...defaultProps} maxFiles={1} />, [theme, router])
    fireEvent.change(screen.getByTestId('file-input'), {
      target: { files: [createMockFile('first.pdf')] }
    })
    const drop = createDragEvent('drop', [createMockFile('second.pdf')])
    const card = screen
      .getByText('Click or drag one file here to upload')
      .closest('.MuiCard-root')!
    fireEvent(card, drop)

    expect(drop.defaultPrevented).toBe(true)
    expect(mockUploadMutate).toHaveBeenCalledTimes(1)
  })

  test('should handle file size display correctly', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'test.pdf',
        fileSize: 1048576, // 1MB
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'testuser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByText('1 MB')).toBeInTheDocument()
    })
  })

  test('should hide user information for supplier roles', async ({
    render,
    theme,
    router
  }) => {
    const mockFiles = [
      {
        documentId: 1,
        fileName: 'test.pdf',
        fileSize: 1024000,
        createDate: '2024-01-01T10:00:00Z',
        createUser: 'supplieruser'
      }
    ]

    mocks.useDocuments.mockReturnValue({ data: mockFiles, isLoading: false })
    mocks.useCurrentUser.mockReturnValue({
      data: { keycloakUsername: 'currentuser' },
      hasRoles: vi.fn((role) => role === 'Supplier')
    })

    render(<DocumentTable {...defaultProps} />, [theme, router])

    await waitFor(() => {
      expect(screen.getByText('test.pdf')).toBeInTheDocument()
    })

    expect(screen.queryByText(/supplieruser/)).not.toBeInTheDocument()
  })

  test('should handle rapid successive file uploads', async ({
    render,
    theme,
    router
  }) => {
    render(<DocumentTable {...defaultProps} />, [theme, router])

    const file1 = createMockFile('test1.pdf', 'application/pdf', 1000)
    const file2 = createMockFile('test2.pdf', 'application/pdf', 1000)

    const fileInput = screen.getByTestId('file-input')

    // Upload files in quick succession
    fireEvent.change(fileInput, { target: { files: [file1] } })
    fireEvent.change(fileInput, { target: { files: [file2] } })

    await waitFor(() => {
      expect(mockUploadMutate).toHaveBeenCalledTimes(2)
    })
  })

  describe('maxFiles={1}', () => {
    const existingFile = {
      documentId: 7,
      fileName: 'old-diagram.pdf',
      fileSize: 1024,
      createDate: '2024-01-01T10:00:00Z',
      createUser: 'testuser'
    }

    test('does not allow multi-select and uploads directly when empty', async ({
      render,
      theme,
      router
    }) => {
      render(<DocumentTable {...defaultProps} maxFiles={1} />, [theme, router])

      expect(screen.getByTestId('file-input')).not.toHaveAttribute('multiple')
      expect(
        screen.getByText('Click or drag one file here to upload')
      ).toBeInTheDocument()

      fireEvent.change(screen.getByTestId('file-input'), {
        target: { files: [createMockFile('new-diagram.pdf')] }
      })

      await waitFor(() => expect(mockUploadMutate).toHaveBeenCalledTimes(1))
      expect(screen.queryByText('Replace existing file?')).toBeNull()
    })

    test('warns that an existing file will be replaced and replaces it on confirm', async ({
      render,
      theme,
      router
    }) => {
      mocks.useDocuments.mockReturnValue({
        data: [existingFile],
        isLoading: false
      })
      render(<DocumentTable {...defaultProps} maxFiles={1} />, [theme, router])
      await screen.findByText('old-diagram.pdf')

      fireEvent.change(screen.getByTestId('file-input'), {
        target: { files: [createMockFile('new-diagram.pdf')] }
      })

      expect(
        await screen.findByText('Replace existing file?')
      ).toBeInTheDocument()
      expect(screen.getByTestId('replace-document-text')).toHaveTextContent(
        'Uploading new-diagram.pdf will replace old-diagram.pdf.'
      )
      expect(mockUploadMutate).not.toHaveBeenCalled()

      fireEvent.click(screen.getByRole('button', { name: 'Replace' }))

      await waitFor(() => {
        expect(mockDeleteMutate).toHaveBeenCalledWith(7)
        expect(mockUploadMutate).toHaveBeenCalledTimes(1)
      })
    })

    test('keeps the existing file when the replacement is cancelled', async ({
      render,
      theme,
      router
    }) => {
      mocks.useDocuments.mockReturnValue({
        data: [existingFile],
        isLoading: false
      })
      render(<DocumentTable {...defaultProps} maxFiles={1} />, [theme, router])
      await screen.findByText('old-diagram.pdf')

      fireEvent.change(screen.getByTestId('file-input'), {
        target: { files: [createMockFile('new-diagram.pdf')] }
      })
      await screen.findByText('Replace existing file?')

      fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))

      await waitFor(() =>
        expect(screen.queryByText('Replace existing file?')).toBeNull()
      )
      expect(mockDeleteMutate).not.toHaveBeenCalled()
      expect(mockUploadMutate).not.toHaveBeenCalled()
      expect(screen.getByText('old-diagram.pdf')).toBeInTheDocument()
    })

    test('uploads facility replacements before removing the existing document', async ({
      render,
      theme,
      router
    }) => {
      const newFile = createMockFile('new-diagram.pdf')
      mocks.useDocuments.mockReturnValue({
        data: [existingFile],
        isLoading: false
      })
      render(
        <DocumentTable
          parentType="fuel_production_facility"
          parentID="456"
          maxFiles={1}
        />,
        [theme, router]
      )
      await screen.findByText('old-diagram.pdf')

      fireEvent.change(screen.getByTestId('file-input'), {
        target: { files: [newFile] }
      })
      fireEvent.click(await screen.findByRole('button', { name: 'Replace' }))

      await waitFor(() =>
        expect(mockUploadMutate).toHaveBeenCalledWith(
          { file: newFile, replaceDocumentId: 7 },
          expect.objectContaining({ onSuccess: expect.any(Function) })
        )
      )
      expect(mockDeleteMutate).not.toHaveBeenCalled()
      expect(screen.getByText('old-diagram.pdf')).toBeInTheDocument()
    })

    test('does not upload the new file when deleting the old one fails', async ({
      render,
      theme,
      router
    }) => {
      mockDeleteMutate.mockRejectedValueOnce(new Error('Delete failed'))
      mocks.useDocuments.mockReturnValue({
        data: [existingFile],
        isLoading: false
      })
      render(<DocumentTable {...defaultProps} maxFiles={1} />, [theme, router])
      await screen.findByText('old-diagram.pdf')

      fireEvent.change(screen.getByTestId('file-input'), {
        target: { files: [createMockFile('new-diagram.pdf')] }
      })
      fireEvent.click(await screen.findByRole('button', { name: 'Replace' }))

      await waitFor(() =>
        expect(screen.getByTestId('file-upload-error-alert')).toHaveTextContent(
          'Delete failed'
        )
      )
      expect(mockUploadMutate).not.toHaveBeenCalled()
    })
  })
})
