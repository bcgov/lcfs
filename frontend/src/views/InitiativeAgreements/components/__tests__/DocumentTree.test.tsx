import 'react'
import type { DndContextProps } from '@dnd-kit/core'
import { fireEvent, screen } from '@testing-library/react'

import { describe, expect, vi, beforeEach } from 'vite-plus/test'

import { DocumentTree } from '../DocumentTree'
import type { DocumentTree as DocumentTreeData } from '../documentTreeDnd'
import { test } from '@/tests/utils/fixtures'

vi.mock('@dnd-kit/core', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@dnd-kit/core')>()
  return {
    ...actual,
    DndContext: ({
      children,
      onDragEnd,
      ...props
    }: Omit<DndContextProps, 'onDragEnd'> & {
      onDragEnd: (event: {
        active: { id: string }
        over: { id: string }
      }) => void
    }) => (
      <actual.DndContext {...props}>
        {children}
        <button
          type="button"
          onClick={() =>
            onDragEnd({
              active: { id: 'folder-14' },
              over: { id: 'folder-13' }
            })
          }
        >
          Simulate folder drop
        </button>
      </actual.DndContext>
    )
  }
})

vi.mock('@/components/Documents/DocumentPreviewDialog', () => ({
  default: ({
    open,
    document,
    parentType,
    parentID
  }: {
    open: boolean
    document: { fileName: string }
    parentType: string
    parentID: number | string
  }) =>
    open ? (
      <div
        data-test="tree-document-preview"
        data-parent-type={parentType}
        data-parent-id={parentID}
      >
        {document.fileName}
      </div>
    ) : null
}))

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const mockTree = vi.fn()
const mockCreate = vi.fn()
const mockUpdate = vi.fn()
const mockDelete = vi.fn()
const mockMove = vi.fn()
const mockUpload = vi.fn()
const mockSoftDelete = vi.fn()
const mockRestoreFolder = vi.fn()
vi.mock('@/hooks/useDocumentFolders', () => ({
  useDocumentTree: () => mockTree(),
  useCreateFolder: () => ({ mutate: mockCreate }),
  useUpdateFolder: () => ({ mutate: mockUpdate }),
  useDeleteFolder: () => ({ mutate: mockDelete }),
  useMoveDocuments: () => ({ mutate: mockMove }),
  useFolderUpload: () => ({ mutate: mockUpload }),
  useSoftDeleteDocument: () => ({ mutate: mockSoftDelete }),
  useDeletedDocuments: () => ({ data: { documents: [], total: 0 } }),
  useRestoreDocument: () => ({ mutate: vi.fn() }),
  useRestoreFolder: () => ({ mutate: mockRestoreFolder }),
  useHardDeleteDocument: () => ({ mutate: vi.fn() })
}))

const mockDownload = vi.fn()
const mockRename = vi.fn()
vi.mock('@/hooks/useDocuments', () => ({
  useDownloadDocument: () => mockDownload,
  useUpdateDocument: () => ({ mutateAsync: mockRename })
}))

const tree = {
  folders: [
    {
      folderId: 12,
      name: 'Permits & Approvals',
      parentFolderId: null,
      sortOrder: 0,
      isSystem: false,
      canDelete: false,
      documentCount: 1,
      documents: [
        {
          documentId: 88,
          fileName: 'permit.pdf',
          fileSize: 46080,
          createDate: '2026-05-12T00:00:00Z',
          createUser: 'LCFS1_bat',
          uploadingOrganizationCode: 'ORG1'
        }
      ],
      children: [
        {
          folderId: 13,
          name: '2026',
          parentFolderId: 12,
          sortOrder: 0,
          isSystem: false,
          canDelete: false,
          documentCount: 0,
          documents: [],
          children: []
        }
      ]
    }
  ],
  rootDocuments: [
    {
      documentId: 90,
      fileName: 'root-letter.pdf',
      fileSize: 2048,
      createDate: '2026-05-13T00:00:00Z',
      createUser: 'IDIRSTAFF'
    }
  ]
}

describe('DocumentTree', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockTree.mockReturnValue({ data: tree, isLoading: false })
  })

  test('survives the transition from loading to loaded', ({ render, app }) => {
    // Every hook must run on the loading render too. A hook placed after
    // the loading return renders fine in isolation and then throws React
    // #310 the moment the data arrives — which is how the deployed
    // environment crashed on 2026-09-17.
    mockTree.mockReturnValue({ data: undefined, isLoading: true })
    const { rerender } = render(
      <DocumentTree parentType="designatedAction" parentID="9" />,
      app
    )
    expect(screen.queryByText('Permits & Approvals')).not.toBeInTheDocument()

    mockTree.mockReturnValue({ data: tree, isLoading: false })
    expect(() =>
      rerender(<DocumentTree parentType="designatedAction" parentID="9" />)
    ).not.toThrow()
    expect(screen.getByText('Permits & Approvals')).toBeInTheDocument()
  })

  test('offers only browsing, preview and download when read-only (#5554)', ({
    render,
    app
  }) => {
    render(
      <DocumentTree
        parentType="designatedAction"
        parentID="9"
        enablePreview
        readOnly
      />,
      app
    )

    // Still browsable and downloadable.
    expect(screen.getByText('permit.pdf')).toBeInTheDocument()
    expect(screen.getByTestId('tree-file-download-88')).toBeInTheDocument()
    // No control that would change the package.
    for (const testId of [
      'new-folder-button',
      'folder-menu-12',
      'tree-file-delete-88',
      'tree-file-delete-90',
      'tree-file-to-root-88',
      'tree-file-handle-88',
      'tree-file-rename-88'
    ]) {
      expect(screen.queryByTestId(testId)).not.toBeInTheDocument()
    }
    // The bin only restores or destroys, so it goes too.
    expect(
      screen.queryByTestId('deleted-items-section')
    ).not.toBeInTheDocument()
  })

  test('renders nested folders with counts and files', ({ render, app }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    expect(screen.getByText('Permits & Approvals')).toBeInTheDocument()
    expect(screen.getByText('(1)')).toBeInTheDocument()
    expect(screen.getByText('2026')).toBeInTheDocument()
    expect(screen.getByText('permit.pdf')).toBeInTheDocument()
    expect(screen.getByText('root-letter.pdf')).toBeInTheDocument()
  })

  test('downloads a file from its own button', ({ render, app }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)
    fireEvent.click(screen.getByTestId('tree-file-download-88'))
    expect(mockDownload).toHaveBeenCalledWith(88)
  })

  test('does not add preview controls unless explicitly enabled', ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)
    expect(
      screen.queryByTestId('document-preview-button')
    ).not.toBeInTheDocument()
  })

  test('previews both folder and root evidence submissions while retaining downloads', ({
    render,
    app
  }) => {
    render(
      <DocumentTree parentType="designatedAction" parentID="9" enablePreview />,
      app
    )
    fireEvent.click(screen.getByRole('button', { name: 'Preview permit.pdf' }))
    expect(screen.getByTestId('tree-document-preview')).toHaveTextContent(
      'permit.pdf'
    )
    expect(screen.getByTestId('tree-document-preview')).toHaveAttribute(
      'data-parent-type',
      'designatedAction'
    )
    expect(screen.getByTestId('tree-document-preview')).toHaveAttribute(
      'data-parent-id',
      '9'
    )
    fireEvent.click(
      screen.getByRole('button', { name: 'Preview root-letter.pdf' })
    )
    expect(screen.getAllByTestId('tree-document-preview')).toHaveLength(2)
    fireEvent.click(screen.getByTestId('tree-file-download-90'))
    expect(mockDownload).toHaveBeenCalledWith(90)
  })
  test('lays each file row out in aligned columns', ({ render, app }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    const row = screen.getByTestId('tree-file-88')
    // Name, then size, organisation and date in their own lanes, so the
    // columns line up down the list rather than trailing each name.
    expect(row).toHaveTextContent('permit.pdf')
    expect(row).toHaveTextContent('46.1 kB')
    expect(row).toHaveTextContent('ORG1')
  })

  test('titles the section and offers folder creation in its header', ({
    render,
    app
  }) => {
    render(
      <DocumentTree
        parentType="designatedAction"
        parentID="9"
        title="Evidence submissions"
      />,
      app
    )

    expect(screen.getByTestId('document-tree-title')).toHaveTextContent(
      'Evidence submissions'
    )
    expect(screen.getByTestId('new-folder-button')).toBeInTheDocument()
  })

  test('renames a file by double-clicking its name', ({ render, app }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.doubleClick(screen.getByText('permit.pdf'))
    const input = screen.getByTestId('folder-name-input')
    fireEvent.change(input, { target: { value: 'Signed permit.pdf' } })
    fireEvent.keyDown(input, { key: 'Enter' })

    // A rename only sets display_name; the stored object keeps its key.
    expect(mockRename).toHaveBeenCalledWith({
      documentID: 88,
      data: { displayName: 'Signed permit.pdf' }
    })
  })

  test('offers rename from a real button, not only a double-click', ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    // Double-click is a mouse shortcut; a keyboard user needs a control.
    fireEvent.click(screen.getByTestId('tree-file-rename-88'))
    const input = screen.getByTestId('folder-name-input')
    fireEvent.change(input, { target: { value: 'Signed permit.pdf' } })
    fireEvent.keyDown(input, { key: 'Enter' })

    expect(mockRename).toHaveBeenCalledWith({
      documentID: 88,
      data: { displayName: 'Signed permit.pdf' }
    })
  })

  test('does not rename when the name comes back unchanged', ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.doubleClick(screen.getByText('permit.pdf'))
    fireEvent.keyDown(screen.getByTestId('folder-name-input'), { key: 'Enter' })

    expect(mockRename).not.toHaveBeenCalled()
  })

  test('leaves the name alone where renaming is not enabled', ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="initiativeAgreement" parentID="9" />, app)

    fireEvent.doubleClick(screen.getByText('permit.pdf'))

    expect(screen.queryByTestId('folder-name-input')).not.toBeInTheDocument()
  })

  test('prefers the display name over the stored file name', ({
    render,
    app
  }) => {
    mockTree.mockReturnValue({
      data: {
        ...tree,
        rootDocuments: [
          { ...tree.rootDocuments[0], displayName: 'Cover letter.pdf' }
        ]
      },
      isLoading: false
    })
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    expect(screen.getByText('Cover letter.pdf')).toBeInTheDocument()
    expect(screen.queryByText('root-letter.pdf')).not.toBeInTheDocument()
  })

  test('creates a folder inline with Enter and cancels with Escape', ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.click(screen.getByTestId('new-folder-button'))
    const input = screen.getByTestId('folder-name-input')
    fireEvent.change(input, { target: { value: 'Signed agreements' } })
    fireEvent.keyDown(input, { key: 'Enter' })

    expect(mockCreate).toHaveBeenCalledWith({
      name: 'Signed agreements',
      parentFolderId: null
    })

    fireEvent.click(screen.getByTestId('new-folder-button'))
    const second = screen.getByTestId('folder-name-input')
    fireEvent.keyDown(second, { key: 'Escape' })
    expect(mockCreate).toHaveBeenCalledTimes(1)
  })

  test('renames a folder from its menu', async ({ render, app }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.click(screen.getByTestId('folder-menu-12'))
    fireEvent.click(screen.getByTestId('menu-rename'))
    // The editor mounts once the menu has finished closing, so that its
    // autofocus is not lost to the menu's teardown.
    const input = await screen.findByTestId('folder-name-input')
    fireEvent.change(input, { target: { value: 'Approvals' } })
    fireEvent.keyDown(input, { key: 'Enter' })

    expect(mockUpdate).toHaveBeenCalledWith({ folderId: 12, name: 'Approvals' })
  })

  test('a rename is abandoned by clicking away, keeping the original name', async ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.click(screen.getByTestId('folder-menu-12'))
    fireEvent.click(screen.getByTestId('menu-rename'))
    const input = await screen.findByTestId('folder-name-input')
    fireEvent.change(input, { target: { value: 'Half typed' } })
    fireEvent.blur(input)

    expect(mockUpdate).not.toHaveBeenCalled()
    expect(screen.queryByTestId('folder-name-input')).not.toBeInTheDocument()
    expect(screen.getByText('Permits & Approvals')).toBeInTheDocument()
  })

  test('moves a file in a folder to the top level from its own button', ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.click(screen.getByTestId('tree-file-to-root-88'))

    expect(mockMove).toHaveBeenCalledWith(
      { documentIds: [88], folderId: null },
      expect.anything()
    )
    // A file already at the root has nowhere higher to go.
    expect(screen.queryByTestId('tree-file-to-root-90')).not.toBeInTheDocument()
  })

  test('moves a nested folder to the top level from its menu, and offers nothing for a root folder', ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    // The root folder's menu has no such item.
    fireEvent.click(screen.getByTestId('folder-menu-12'))
    expect(screen.queryByTestId('menu-move-to-root')).not.toBeInTheDocument()
    fireEvent.keyDown(document.activeElement!, { key: 'Escape' })

    // The nested one's does.
    fireEvent.click(screen.getByTestId('folder-menu-13'))
    fireEvent.click(screen.getByTestId('menu-move-to-root'))

    expect(mockUpdate).toHaveBeenCalledWith(
      { folderId: 13, moveToRoot: true },
      expect.anything()
    )
  })

  test('undo restores a dragged folder to its original parent', ({
    render,
    app
  }) => {
    const emptyFolder = tree.folders[0].children[0]
    mockTree.mockReturnValue({
      data: {
        ...tree,
        folders: [
          tree.folders[0],
          {
            ...emptyFolder,
            folderId: 15,
            name: 'Original parent',
            parentFolderId: null,
            children: [
              {
                ...emptyFolder,
                folderId: 14,
                name: 'Dragged folder',
                parentFolderId: 15
              }
            ]
          }
        ]
      },
      isLoading: false
    })
    mockUpdate.mockImplementationOnce(
      (_payload: unknown, { onSuccess }: { onSuccess: () => void }) =>
        onSuccess()
    )
    render(
      <DocumentTree
        parentType="designatedAction"
        parentID="9"
        allowSubfolders
      />,
      app
    )

    fireEvent.click(
      screen.getByRole('button', { name: 'Simulate folder drop' })
    )
    expect(mockUpdate).toHaveBeenNthCalledWith(
      1,
      { folderId: 14, parentFolderId: 13 },
      expect.anything()
    )

    fireEvent.click(screen.getByTestId('undo-move-button'))
    expect(mockUpdate).toHaveBeenNthCalledWith(2, {
      folderId: 14,
      parentFolderId: 15
    })
  })

  test('only offers deletion for empty folders', ({ render, app }) => {
    mockTree.mockReturnValue({
      data: {
        folders: [
          tree.folders[0],
          {
            folderId: 14,
            name: 'Empty folder',
            parentFolderId: null,
            canDelete: true,
            documentCount: 0,
            documents: [],
            children: []
          }
        ],
        rootDocuments: []
      },
      isLoading: false
    })
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.click(screen.getByTestId('folder-menu-12'))
    expect(screen.queryByTestId('menu-delete')).not.toBeInTheDocument()
    fireEvent.keyDown(document.activeElement!, { key: 'Escape' })

    fireEvent.click(screen.getByTestId('folder-menu-14'))
    fireEvent.click(screen.getByTestId('menu-delete'))

    // Empty-folder deletion still asks for confirmation.
    expect(mockDelete).not.toHaveBeenCalled()
    expect(screen.getByTestId('confirm-delete-folder-body')).toHaveTextContent(
      'confirmDeleteFolderEmpty'
    )

    fireEvent.click(
      screen.getByText('initiativeAgreement:folders.confirmDelete')
    )

    expect(mockDelete).toHaveBeenCalledWith(14)
  })

  test('offers no subfolder option by default — one level, per the PO', ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.click(screen.getByTestId('folder-menu-12'))

    expect(screen.queryByTestId('menu-new-subfolder')).not.toBeInTheDocument()
  })

  test('creates a subfolder under the menu folder when nesting is allowed', async ({
    render,
    app
  }) => {
    render(
      <DocumentTree
        parentType="designatedAction"
        parentID="9"
        allowSubfolders
      />,
      app
    )

    fireEvent.click(screen.getByTestId('folder-menu-12'))
    fireEvent.click(screen.getByTestId('menu-new-subfolder'))
    const input = await screen.findByTestId('folder-name-input')
    fireEvent.change(input, { target: { value: 'Evidence' } })
    fireEvent.keyDown(input, { key: 'Enter' })

    expect(mockCreate).toHaveBeenCalledWith({
      name: 'Evidence',
      parentFolderId: 12
    })
  })

  test('uploads into a folder from the menu', ({ render, app }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.click(screen.getByTestId('folder-menu-12'))
    fireEvent.click(screen.getByTestId('menu-upload-here'))

    const input = screen.getByTestId('folder-upload-input')
    const file = new File(['x'], 'evidence.pdf', { type: 'application/pdf' })
    fireEvent.change(input, { target: { files: [file] } })

    expect(mockUpload).toHaveBeenCalledWith(
      { files: [file], folderId: 12 },
      expect.anything()
    )
  })

  test('refuses a file the server would reject, naming it and why', ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.click(screen.getByTestId('folder-menu-12'))
    fireEvent.click(screen.getByTestId('menu-upload-here'))

    const input = screen.getByTestId('folder-upload-input')
    const file = new File(['x'], 'notes.exe', {
      type: 'application/x-msdownload'
    })
    fireEvent.change(input, { target: { files: [file] } })

    // Refused here rather than after a round trip that was always going
    // to 400.
    expect(mockUpload).not.toHaveBeenCalled()
    expect(screen.getByTestId('upload-error-toast')).toHaveTextContent(
      'notes.exe'
    )
  })

  test('uploads the good files and reports only the bad one', ({
    render,
    app
  }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.click(screen.getByTestId('folder-menu-12'))
    fireEvent.click(screen.getByTestId('menu-upload-here'))

    const good = new File(['x'], 'evidence.pdf', { type: 'application/pdf' })
    const bad = new File(['x'], 'notes.exe', {
      type: 'application/x-msdownload'
    })
    fireEvent.change(screen.getByTestId('folder-upload-input'), {
      target: { files: [good, bad] }
    })

    // One bad file in a batch should not cost the rest their upload.
    expect(mockUpload).toHaveBeenCalledWith(
      { files: [good], folderId: 12 },
      expect.anything()
    )
    expect(screen.getByTestId('upload-error-toast')).toHaveTextContent(
      'notes.exe'
    )
  })

  test('shows an upload in flight on the folder it was dropped on', ({
    render,
    app
  }) => {
    // Held open: the indicator must survive until the mutation settles.
    mockUpload.mockImplementation(() => {})
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    const file = new File(['x'], 'evidence.pdf', { type: 'application/pdf' })
    fireEvent.drop(screen.getByTestId('tree-folder-12'), {
      dataTransfer: { types: ['Files'], files: [file] }
    })

    expect(screen.getByTestId('folder-uploading-12')).toBeInTheDocument()
    // And not on a folder nobody dropped on.
    expect(screen.queryByTestId('folder-uploading-13')).not.toBeInTheDocument()
  })

  test('clears the in-flight indicator once the upload settles', ({
    render,
    app
  }) => {
    mockUpload.mockImplementation(
      (
        _payload: unknown,
        handlers: {
          onSettled: () => void
          onError: (error: { message: string }) => void
        }
      ) => handlers.onSettled()
    )
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    const file = new File(['x'], 'evidence.pdf', { type: 'application/pdf' })
    fireEvent.drop(screen.getByTestId('tree-folder-12'), {
      dataTransfer: { types: ['Files'], files: [file] }
    })

    expect(screen.queryByTestId('folder-uploading-12')).not.toBeInTheDocument()
  })

  test('surfaces the reason an upload failed', ({ render, app }) => {
    mockUpload.mockImplementation(
      (
        _payload: unknown,
        handlers: {
          onSettled: () => void
          onError: (error: { message: string }) => void
        }
      ) => {
        handlers.onError({
          message: 'evidence.pdf: File size exceeds the maximum limit of 50 MB'
        })
        handlers.onSettled()
      }
    )
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    const file = new File(['x'], 'evidence.pdf', { type: 'application/pdf' })
    fireEvent.drop(screen.getByTestId('tree-folder-12'), {
      dataTransfer: { types: ['Files'], files: [file] }
    })

    expect(screen.getByTestId('upload-error-toast')).toHaveTextContent(
      'File size exceeds'
    )
  })

  test('asks before moving a file to deleted items', ({ render, app }) => {
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)

    fireEvent.click(screen.getByTestId('tree-file-delete-88'))
    // Nothing happens until it is confirmed. (The translation mock in this
    // file drops interpolations, so the body renders its key, not the
    // file name.)
    expect(mockSoftDelete).not.toHaveBeenCalled()
    expect(screen.getByTestId('confirm-delete-body')).toBeInTheDocument()

    fireEvent.click(
      screen.getByText('initiativeAgreement:folders.confirmDelete')
    )
    expect(mockSoftDelete).toHaveBeenCalledWith(88)
  })

  test('shows the empty state', ({ render, app }) => {
    mockTree.mockReturnValue({
      data: { folders: [], rootDocuments: [] },
      isLoading: false
    })
    render(<DocumentTree parentType="designatedAction" parentID="9" />, app)
    expect(
      screen.getByText('initiativeAgreement:folders.empty')
    ).toBeInTheDocument()
  })
  test('protects government items while retaining downloads and owned controls', ({
    render,
    app
  }) => {
    const protectedTree: DocumentTreeData = structuredClone(tree)
    protectedTree.folders[0].canManage = false
    protectedTree.folders[0].documents[0].canManage = false
    protectedTree.rootDocuments[0].canManage = true
    mockTree.mockReturnValue({ data: protectedTree, isLoading: false })
    render(
      <DocumentTree
        parentType="designatedAction"
        parentID="9"
        allowSubfolders
      />,
      app
    )
    expect(screen.queryByTestId('folder-menu-12')).not.toBeInTheDocument()
    expect(screen.queryByTestId('tree-file-delete-88')).not.toBeInTheDocument()
    expect(screen.queryByTestId('tree-file-rename-88')).not.toBeInTheDocument()
    expect(screen.queryByTestId('tree-file-handle-88')).not.toBeInTheDocument()
    expect(screen.getByTestId('tree-file-download-88')).toBeInTheDocument()
    expect(screen.getByTestId('tree-file-delete-90')).toBeInTheDocument()
    fireEvent.doubleClick(screen.getByText('permit.pdf'))
    expect(screen.queryByTestId('folder-name-input')).not.toBeInTheDocument()
  })
})
