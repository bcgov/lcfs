import 'react'
import { fireEvent, screen, waitFor, within } from '@testing-library/react'

import { describe, expect, vi, beforeEach } from 'vite-plus/test'

import axe from 'axe-core'
import {
  CombinedDeletedItems,
  DeletedItems
} from '@/components/Documents/DeletedItems'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, vars?: Record<string, unknown>) =>
      vars ? `${key} ${JSON.stringify(vars)}` : key
  })
}))

vi.mock('@/utils/formatters', () => ({
  timezoneFormatter: ({ value }: { value?: unknown }) =>
    value ? '2026-08-26 09:00' : ''
}))

const mockDeleted = vi.fn()
const mockRestore = vi.fn()
const mockRestoreFolder = vi.fn()
const mockHardDelete = vi.fn()
vi.mock('@/hooks/useDocumentFolders', () => ({
  useDeletedDocuments: (parentType: string, parentID: string | number) =>
    mockDeleted(parentType, parentID),
  useRestoreDocument: () => ({ mutate: mockRestore }),
  useRestoreFolder: () => ({ mutate: mockRestoreFolder }),
  useHardDeleteDocument: () => ({ mutateAsync: mockHardDelete })
}))

const binned = (overrides = {}) => ({
  documentId: 88,
  fileName: 'obsolete.pdf',
  fileSize: 46080,
  deletedDate: '2026-08-26T09:00:00Z',
  deletedBy: 'ALZORKIN',
  deletedByName: 'Alex Zorkin',
  restoreFolderId: 12,
  restoreFolderName: 'Permits',
  ...overrides
})

describe('DeletedItems', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockRestore.mockReset()
    mockHardDelete.mockResolvedValue(undefined)
    mockDeleted.mockReturnValue({
      data: { documents: [binned()], total: 1 }
    })
  })

  test('shows the count while collapsed', ({ render, app }) => {
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)

    expect(screen.getByTestId('deleted-items-count')).toHaveTextContent('1')
    expect(screen.getByTestId('deleted-items-header')).toHaveAttribute(
      'aria-expanded',
      'false'
    )
    // Collapsed by default: the bin is reference, not the main view.
    expect(screen.queryByTestId('deleted-item-88')).not.toBeVisible()
  })

  test('combines multiple parent bins without mixing their restore targets', ({
    render,
    app
  }) => {
    mockDeleted.mockImplementation((parentType: string) => ({
      data: {
        documents: [
          parentType === 'ci_application'
            ? binned({ documentId: 88 })
            : binned({ documentId: 89 })
        ],
        total: 1
      }
    }))
    render(
      <CombinedDeletedItems
        first={{ parentType: 'ci_application', parentID: 1 }}
        second={{ parentType: 'fuel_production_facility', parentID: 2 }}
      />,
      app
    )
    expect(screen.getAllByTestId('deleted-items-header')).toHaveLength(1)
    expect(screen.getByTestId('deleted-items-count')).toHaveTextContent('2')
    fireEvent.click(screen.getByTestId('deleted-items-header'))
    expect(screen.getByTestId('deleted-item-88')).toBeVisible()
    expect(screen.getByTestId('deleted-item-89')).toBeVisible()
  })

  test('lists what was removed, by whom, and where it returns to', ({
    render,
    app
  }) => {
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    fireEvent.click(screen.getByTestId('deleted-items-header'))

    const row = screen.getByTestId('deleted-item-88')
    expect(row).toHaveTextContent('obsolete.pdf')
    expect(row).toHaveTextContent('Alex Zorkin')
    expect(row).toHaveTextContent('folders.restoreTo')
    expect(row).toHaveTextContent('Permits')
  })

  test('says a file returns to the top level when its folder has gone', ({
    render,
    app
  }) => {
    mockDeleted.mockReturnValue({
      data: {
        documents: [binned({ restoreFolderId: null, restoreFolderName: null })],
        total: 1
      }
    })
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    fireEvent.click(screen.getByTestId('deleted-items-header'))

    expect(screen.getByTestId('deleted-item-88')).toHaveTextContent(
      'folders.restoreToRoot'
    )
  })

  test('restores a document', ({ render, app }) => {
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    fireEvent.click(screen.getByTestId('deleted-items-header'))
    fireEvent.click(screen.getByTestId('restore-88'))

    expect(mockRestore).toHaveBeenCalledWith(
      88,
      expect.objectContaining({ onError: expect.any(Function) })
    )
  })

  test('shows a restore failure from the server', ({ render, app }) => {
    mockRestore.mockImplementation((_id, options) =>
      options.onError({
        response: { data: { detail: 'Remove the current document.' } }
      })
    )
    render(
      <DeletedItems parentType="fuel_production_facility" parentID="9" />,
      app
    )
    fireEvent.click(screen.getByTestId('deleted-items-header'))
    fireEvent.click(screen.getByTestId('restore-88'))
    expect(screen.getByTestId('restore-error')).toHaveTextContent(
      'Remove the current document.'
    )
  })

  test('offers hard delete only when the user uploaded and deleted the file', async ({
    render,
    app
  }) => {
    mockDeleted.mockReturnValue({
      data: {
        documents: [binned({ canHardDelete: true })],
        total: 1
      }
    })
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    fireEvent.click(screen.getByTestId('deleted-items-header'))

    fireEvent.click(screen.getByTestId('hard-delete-88'))
    expect(screen.getByRole('dialog')).toHaveTextContent(
      'initiativeAgreement:folders.confirmHardDeleteBody'
    )
    fireEvent.click(
      within(screen.getByRole('dialog')).getByRole('button', {
        name: 'initiativeAgreement:folders.hardDelete'
      })
    )
    expect(mockHardDelete).toHaveBeenCalledWith(88)
    await waitFor(() =>
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    )
    expect(screen.queryByTestId('hard-delete-error')).not.toBeInTheDocument()
  })

  test('reports a refused hard delete and leaves the control for a retry', async ({
    render,
    app
  }) => {
    mockDeleted.mockReturnValue({
      data: {
        documents: [binned({ canHardDelete: true })],
        total: 1
      }
    })
    mockHardDelete.mockRejectedValueOnce({
      response: {
        status: 409,
        data: {
          detail:
            'This file is linked to another record and cannot be permanently deleted.'
        }
      }
    })
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    fireEvent.click(screen.getByTestId('deleted-items-header'))

    fireEvent.click(screen.getByTestId('hard-delete-88'))
    fireEvent.click(
      within(screen.getByRole('dialog')).getByRole('button', {
        name: 'initiativeAgreement:folders.hardDelete'
      })
    )

    // The server's explanation reaches the user instead of vanishing.
    const alert = await screen.findByTestId('hard-delete-error')
    expect(alert).toHaveTextContent('obsolete.pdf')
    expect(alert).toHaveTextContent('linked to another record')
    await waitFor(() =>
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    )

    // Still in the bin, still removable: a second attempt goes through
    // and clears the earlier message.
    fireEvent.click(screen.getByTestId('hard-delete-88'))
    fireEvent.click(
      within(screen.getByRole('dialog')).getByRole('button', {
        name: 'initiativeAgreement:folders.hardDelete'
      })
    )
    expect(mockHardDelete).toHaveBeenCalledTimes(2)
    await waitFor(() =>
      expect(screen.queryByTestId('hard-delete-error')).not.toBeInTheDocument()
    )
  })

  test('explains why a file uploaded by another user cannot be permanently deleted', ({
    render,
    app
  }) => {
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    fireEvent.click(screen.getByTestId('deleted-items-header'))

    expect(screen.getByTestId('hard-delete-88')).toBeDisabled()
    expect(screen.getByTestId('hard-delete-88')).toHaveAttribute(
      'title',
      'initiativeAgreement:folders.hardDeleteUnavailable'
    )
  })

  test('falls back to the username when no name resolved', ({
    render,
    app
  }) => {
    mockDeleted.mockReturnValue({
      data: { documents: [binned({ deletedByName: null })], total: 1 }
    })
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    fireEvent.click(screen.getByTestId('deleted-items-header'))

    expect(screen.getByTestId('deleted-item-88')).toHaveTextContent('ALZORKIN')
  })

  test('shows an empty bin honestly', ({ render, app }) => {
    mockDeleted.mockReturnValue({ data: { documents: [], total: 0 } })
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    fireEvent.click(screen.getByTestId('deleted-items-header'))

    expect(screen.getByTestId('deleted-items-count')).toHaveTextContent('0')
    expect(
      screen.getByText('initiativeAgreement:folders.binEmpty')
    ).toBeInTheDocument()
  })

  test('toggles from anywhere on the header row, not just the chevron', ({
    render,
    app
  }) => {
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)

    const header = screen.getByTestId('deleted-items-header')
    expect(header).toHaveAttribute('aria-expanded', 'false')

    fireEvent.click(header)
    expect(header).toHaveAttribute('aria-expanded', 'true')

    fireEvent.keyDown(header, { key: 'Enter' })
    expect(header).toHaveAttribute('aria-expanded', 'false')
  })

  test('has no accessibility violations', async ({ render, app }) => {
    const { container } = render(
      <DeletedItems parentType="designatedAction" parentID="9" />,
      app
    )
    fireEvent.click(screen.getByTestId('deleted-items-header'))

    const results = await axe.run(container, {
      rules: {
        'color-contrast': { enabled: false },
        region: { enabled: false }
      }
    })
    expect(results.violations.map((v) => v.id)).toEqual([])
  })
})

describe('DeletedItems folders', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockDeleted.mockReturnValue({
      data: {
        documents: [],
        folders: [
          {
            folderId: 12,
            name: 'Permits',
            path: ['Evidence', '2026'],
            documentCount: 3,
            documents: [
              {
                documentId: 1,
                fileName: 'permit.pdf',
                fileSize: 1024,
                relativePath: ''
              },
              {
                documentId: 2,
                fileName: 'site-plan.pdf',
                fileSize: 2048,
                relativePath: 'Drawings'
              },
              {
                documentId: 3,
                fileName: 'elevation.pdf',
                fileSize: 4096,
                relativePath: 'Drawings / North'
              }
            ],
            deletedDate: '2026-08-20T00:00:00Z',
            deletedBy: 'LCFS1_bat',
            deletedByName: 'Bat Analyst'
          },
          {
            folderId: 13,
            name: 'At the top',
            path: [],
            documentCount: 1,
            deletedDate: '2026-08-19T00:00:00Z',
            deletedBy: 'LCFS1_bat',
            deletedByName: 'Bat Analyst'
          }
        ],
        total: 2
      }
    })
  })

  const open = () => fireEvent.click(screen.getByTestId('deleted-items-header'))

  test('lists a deleted folder with what it holds and where it returns to', ({
    render,
    app
  }) => {
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    open()

    const row = screen.getByTestId('deleted-folder-12')
    expect(row).toHaveTextContent('Permits')
    expect(row).toHaveTextContent('binFileCount')
    // The path shows where a restore will put it back.
    expect(row).toHaveTextContent('Evidence / 2026')
  })

  test('says a folder returns to the top level when it has no path', ({
    render,
    app
  }) => {
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    open()

    expect(screen.getByTestId('deleted-folder-13')).toHaveTextContent(
      'restoreToRoot'
    )
  })

  test('restores a folder', ({ render, app }) => {
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    open()

    fireEvent.click(screen.getByTestId('restore-folder-12'))

    expect(mockRestoreFolder).toHaveBeenCalledWith(12)
    // A folder restore is its own operation; it must not be routed
    // through the single-document restore.
    expect(mockRestore).not.toHaveBeenCalled()
  })

  test('previews what a folder restore brings back, on request', ({
    render,
    app
  }) => {
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    open()

    // Closed by default: the row is a summary, the list is detail.
    expect(
      screen.queryByTestId('deleted-folder-files-12')
    ).not.toBeInTheDocument()

    fireEvent.click(screen.getByTestId('toggle-folder-files-12'))

    const list = screen.getByTestId('deleted-folder-files-12')
    expect(list).toHaveTextContent('permit.pdf')
    // Nested files show where under the folder they will land.
    expect(list).toHaveTextContent('Drawings / site-plan.pdf')
    expect(list).toHaveTextContent('Drawings / North / elevation.pdf')
    expect(screen.getByTestId('toggle-folder-files-12')).toHaveAttribute(
      'aria-expanded',
      'true'
    )
  })

  test('is not empty when only folders are in the bin', ({ render, app }) => {
    render(<DeletedItems parentType="designatedAction" parentID="9" />, app)
    open()

    expect(
      screen.queryByText('initiativeAgreement:folders.binEmpty')
    ).toBeNull()
  })
})
