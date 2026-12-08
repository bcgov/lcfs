import { useEffect, useRef, useState } from 'react'
import type { ChangeEvent, DragEvent, MouseEvent, ReactNode } from 'react'
import type { AxiosError } from 'axios'
import type { DragEndEvent, DragOverEvent, DragStartEvent } from '@dnd-kit/core'
import type {
  DocumentTreeDocument,
  DocumentTreeFolder
} from './documentTreeDnd'
import { useTranslation } from 'react-i18next'
import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import CircularProgress from '@mui/material/CircularProgress'
import IconButton from '@mui/material/IconButton'
import Paper from '@mui/material/Paper'
import ListItemIcon from '@mui/material/ListItemIcon'
import ListItemText from '@mui/material/ListItemText'
import Menu from '@mui/material/Menu'
import MenuItem from '@mui/material/MenuItem'
import Snackbar from '@mui/material/Snackbar'
import TextField from '@mui/material/TextField'
import {
  DOCUMENT_FILE_TYPES,
  MAX_FILE_SIZE_BYTES,
  isDocumentRenameEnabled
} from '@/constants/common'
import { validateFile } from '@/utils/fileValidation'
import { SimpleTreeView } from '@mui/x-tree-view/SimpleTreeView'
import { TreeItem } from '@mui/x-tree-view/TreeItem'
import {
  DndContext,
  DragOverlay,
  KeyboardSensor,
  PointerSensor,
  pointerWithin,
  useDraggable,
  useDroppable,
  useSensor,
  useSensors
} from '@dnd-kit/core'
import CreateNewFolderOutlinedIcon from '@mui/icons-material/CreateNewFolderOutlined'
import DeleteOutlineIcon from '@mui/icons-material/DeleteOutline'
import FileDownloadOutlinedIcon from '@mui/icons-material/FileDownloadOutlined'
import DriveFileRenameOutlineIcon from '@mui/icons-material/DriveFileRenameOutline'
import VerticalAlignTopIcon from '@mui/icons-material/VerticalAlignTop'
import FolderIcon from '@mui/icons-material/Folder'
import InsertDriveFileOutlinedIcon from '@mui/icons-material/InsertDriveFileOutlined'
import MoreVertIcon from '@mui/icons-material/MoreVert'
import DragIndicatorIcon from '@mui/icons-material/DragIndicator'
import UploadFileOutlinedIcon from '@mui/icons-material/UploadFileOutlined'
import prettyBytes from 'pretty-bytes'

import BCBox from '@/components/BCBox'
import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import BCModal from '@/components/BCModal'
import Loading from '@/components/Loading'
import { useDownloadDocument, useUpdateDocument } from '@/hooks/useDocuments'
import DocumentPreviewButton from '@/components/Documents/DocumentPreviewButton'
import {
  useCreateFolder,
  useDeleteFolder,
  useDocumentTree,
  useFolderUpload,
  useMoveDocuments,
  useSoftDeleteDocument,
  useUpdateFolder
} from '@/hooks/useDocumentFolders'
import { DeletedItems } from '@/components/Documents/DeletedItems'
import { timezoneFormatter } from '@/utils/formatters'
import {
  ROOT_DROP_ID,
  collectDescendantFolderIds,
  docDragId,
  folderDragId,
  invertDocumentMove,
  resolveDrop
} from './documentTreeDnd'

// Folder tree for a designated action's evidence files (#4925), and since
// #5337 for an agreement's own documents too. Phase 3 adds dragging: files
// and folders move by pointer, multi-selections travel as one unit, OS file
// drops upload into the target folder, and every move offers an undo.

const AUTO_EXPAND_MS = 700

type FolderId = number | null
interface DocumentTreeProps {
  parentType: string
  parentID: string | number
  title?: ReactNode
  headerAction?: ReactNode
  allowSubfolders?: boolean
  enablePreview?: boolean
  readOnly?: boolean
}
interface NameEditorProps {
  initialValue: string
  onCommit: (value: string) => void
  onCancel: () => void
}
interface FileLabelProps {
  file: DocumentTreeDocument
  parentType: string
  parentID: string | number
  enablePreview: boolean
  onDownload: (id: number) => void
  onDelete: (id: number) => void
  canRename?: boolean
  renaming?: boolean
  onStartRename?: () => void
  onCommitRename?: (value: string) => void
  onCancelRename?: () => void
  onMoveToRoot?: (id: number) => void
  readOnly?: boolean
}
interface FolderLabelProps {
  folder: DocumentTreeFolder
  invalid: boolean
  renaming: boolean
  dragDisabled: boolean
  uploadingCount: number
  onCommitRename: (value: string) => void
  onCancelRename: () => void
  onOpenMenu: (event: MouseEvent<HTMLButtonElement>) => void
  onStartRename: () => void
  onOsFileDrop: (files: File[]) => void
  externalDragSuppressed: boolean
  readOnly?: boolean
}

// One lane of a file row's trailing metadata. Fixed widths are the whole
// point: they are what make size, organisation and date line up down the
// list instead of drifting with each name's length.
const MetaColumn = ({
  width,
  align = 'left',
  children
}: {
  width: number
  align?: 'left' | 'right'
  children: ReactNode
}) => (
  <BCTypography
    component="span"
    variant="subtitle2"
    color="text.secondary"
    sx={{
      width,
      flexShrink: 0,
      textAlign: align,
      overflow: 'hidden',
      textOverflow: 'ellipsis',
      whiteSpace: 'nowrap',
      display: { xs: 'none', sm: 'block' }
    }}
  >
    {children}
  </BCTypography>
)

// Enter commits, Escape cancels, and so does clicking away: an editor
// that stays open until someone finds the right key is a trap, and a
// click elsewhere is a clearer "never mind" than an accidental rename.
// The keys are written under the box because nothing else says them.
const NameEditor = ({ initialValue, onCommit, onCancel }: NameEditorProps) => {
  const { t } = useTranslation(['initiativeAgreement'])
  return (
    <Box sx={{ display: 'inline-flex', flexDirection: 'column' }}>
      <TextField
        size="small"
        variant="standard"
        autoFocus
        defaultValue={initialValue}
        inputProps={{
          'data-test': 'folder-name-input',
          'aria-describedby': 'folder-name-hint'
        }}
        onFocus={(event) => event.target.select()}
        onClick={(event) => event.stopPropagation()}
        onBlur={onCancel}
        onKeyDown={(event) => {
          event.stopPropagation()
          if (event.key === 'Enter') {
            onCommit((event.target as HTMLInputElement).value)
          } else if (event.key === 'Escape') {
            onCancel()
          }
        }}
      />
      <BCTypography
        id="folder-name-hint"
        variant="body4"
        color="text.secondary"
        component="span"
        sx={{ fontSize: '0.75rem' }}
      >
        {t('initiativeAgreement:folders.renameHint')}
      </BCTypography>
    </Box>
  )
}

// Downloading is its own button, which frees the name to behave the way
// every other name in this tree does: double-click to rename. A rename
// only sets display_name, so the stored object keeps the key it was
// written under and nothing that points at it breaks.
const FileLabel = ({
  file,
  parentType,
  parentID,
  enablePreview,
  onDownload,
  onDelete,
  canRename,
  renaming,
  onStartRename,
  onCommitRename,
  onCancelRename,
  // Present only for files inside a folder: a root file has nowhere
  // higher to go, so the control is absent rather than disabled.
  onMoveToRoot,
  // Preview and download only (see DocumentTree's readOnly).
  readOnly = false
}: FileLabelProps) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: docDragId(file.documentId),
    disabled: readOnly || file.canManage === false
  })
  const canRenameHere = canRename && !readOnly
  const displayName = file.displayName || file.fileName

  if (renaming) {
    return (
      <NameEditor
        initialValue={displayName}
        onCommit={onCommitRename!}
        onCancel={onCancelRename!}
      />
    )
  }

  return (
    <Box
      ref={setNodeRef}
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 1,
        py: 0.25,
        opacity: isDragging ? 0.4 : 1
      }}
      data-test={`tree-file-${file.documentId}`}
    >
      <InsertDriveFileOutlinedIcon
        fontSize="small"
        sx={{ color: 'info.main', flexShrink: 0 }}
      />
      {/* A fixed basis rather than flex:1. Both keep the columns after it
          aligned, but growing to fill the row shoves the metadata and the
          actions out to the far edge, stranding them from the name they
          describe. This keeps the whole cluster packed left. */}
      <BCTypography
        component="span"
        variant="subtitle2"
        onDoubleClick={(event) => {
          if (!canRenameHere || file.canManage === false) return
          event.stopPropagation()
          onStartRename!()
        }}
        sx={{
          flex: '0 1 340px',
          minWidth: 0,
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          whiteSpace: 'nowrap',
          cursor: canRenameHere ? 'text' : 'default'
        }}
      >
        {displayName}
      </BCTypography>
      <MetaColumn width={64} align="right">
        {prettyBytes(file.fileSize ?? 0)}
      </MetaColumn>
      <MetaColumn width={64}>{file.uploadingOrganizationCode}</MetaColumn>
      <MetaColumn width={96}>
        {timezoneFormatter({ value: file.createDate })}
      </MetaColumn>
      {/* Double-click is the mouse shortcut, but it is only a shortcut:
          a rename reachable no other way would be mouse-only, which axe
          cannot see and a keyboard user cannot get past. */}
      {canRenameHere && file.canManage !== false && (
        <IconButton
          size="small"
          data-test={`tree-file-rename-${file.documentId}`}
          aria-label={t('initiativeAgreement:folders.renameFile', {
            name: displayName
          })}
          onClick={(event) => {
            event.stopPropagation()
            onStartRename!()
          }}
        >
          <DriveFileRenameOutlineIcon fontSize="inherit" />
        </IconButton>
      )}
      {enablePreview && (
        <DocumentPreviewButton
          parentType={parentType}
          parentID={parentID}
          document={file}
        />
      )}
      <IconButton
        size="small"
        data-test={`tree-file-download-${file.documentId}`}
        aria-label={t('initiativeAgreement:folders.downloadFile', {
          name: displayName
        })}
        onClick={(event) => {
          event.stopPropagation()
          onDownload(file.documentId)
        }}
      >
        <FileDownloadOutlinedIcon fontSize="inherit" />
      </IconButton>
      {/* Dragging to the top level is possible but the drop zone only
          exists mid-drag, below the tree, where nobody finds it. A
          button is discoverable and works from the keyboard. */}
      {onMoveToRoot && !readOnly && file.canManage !== false && (
        <IconButton
          size="small"
          data-test={`tree-file-to-root-${file.documentId}`}
          aria-label={t('initiativeAgreement:folders.moveFileToRoot', {
            name: displayName
          })}
          onClick={(event) => {
            event.stopPropagation()
            onMoveToRoot(file.documentId)
          }}
        >
          <VerticalAlignTopIcon fontSize="inherit" />
        </IconButton>
      )}
      {/* Removing a file sends it to the bin below; nothing is
          destroyed. */}
      {!readOnly && file.canManage !== false && (
        <IconButton
          size="small"
          data-test={`tree-file-delete-${file.documentId}`}
          aria-label={t('initiativeAgreement:folders.deleteFile', {
            name: file.fileName
          })}
          onClick={(event) => {
            event.stopPropagation()
            onDelete(file.documentId)
          }}
        >
          <DeleteOutlineIcon fontSize="inherit" />
        </IconButton>
      )}
      {!readOnly && file.canManage !== false && (
        <IconButton
          size="small"
          {...attributes}
          {...listeners}
          data-test={`tree-file-handle-${file.documentId}`}
          aria-label={t('initiativeAgreement:folders.fileDragHandle', {
            name: file.fileName
          })}
          sx={{ cursor: 'grab' }}
        >
          <DragIndicatorIcon fontSize="inherit" />
        </IconButton>
      )}
    </Box>
  )
}

const FolderLabel = ({
  folder,
  invalid,
  renaming,
  dragDisabled,
  uploadingCount,
  onCommitRename,
  onCancelRename,
  onOpenMenu,
  onStartRename,
  onOsFileDrop,
  externalDragSuppressed,
  // No rename, drop, drag or folder menu (see DocumentTree's readOnly).
  readOnly = false
}: FolderLabelProps) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const {
    attributes,
    listeners,
    setNodeRef: setDragRef,
    isDragging
  } = useDraggable({
    id: folderDragId(folder.folderId),
    // Nesting under another folder is the only thing folder-drag does, so
    // when subfolders are off the handle is inert rather than a drag that
    // could only ever be refused.
    disabled:
      folder.isSystem || dragDisabled || readOnly || folder.canManage === false
  })
  const { setNodeRef: setDropRef, isOver } = useDroppable({
    id: folderDragId(folder.folderId),
    disabled: invalid || readOnly || folder.canManage === false
  })
  const [osDragOver, setOsDragOver] = useState(false)

  if (renaming) {
    return (
      <NameEditor
        initialValue={folder.name}
        onCommit={onCommitRename}
        onCancel={onCancelRename}
      />
    )
  }

  const isExternalFileDrag = (event: DragEvent<HTMLElement>) =>
    !readOnly &&
    folder.canManage !== false &&
    !externalDragSuppressed &&
    Array.from(event.dataTransfer?.types ?? []).includes('Files')

  return (
    <Box
      ref={setDropRef}
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 1,
        borderRadius: 1,
        px: 0.5,
        opacity: invalid || isDragging ? 0.4 : 1,
        bgcolor: isOver || osDragOver ? 'action.selected' : 'transparent'
      }}
      data-test={`tree-folder-${folder.folderId}`}
      onDoubleClick={(event) => {
        if (folder.isSystem || readOnly || folder.canManage === false) return
        event.stopPropagation()
        onStartRename()
      }}
      onDragEnter={(event) => {
        if (isExternalFileDrag(event)) {
          event.preventDefault()
          setOsDragOver(true)
        }
      }}
      onDragOver={(event) => {
        if (isExternalFileDrag(event)) event.preventDefault()
      }}
      onDragLeave={() => setOsDragOver(false)}
      onDrop={(event) => {
        if (isExternalFileDrag(event)) {
          event.preventDefault()
          setOsDragOver(false)
          onOsFileDrop(Array.from(event.dataTransfer.files))
        }
      }}
    >
      <FolderIcon
        fontSize="small"
        sx={{ color: 'primary.main', flexShrink: 0 }}
      />
      {/* The drag handle is the name, not the whole row: the row also
          holds the actions button, and nesting one control inside another
          leaves neither reachable in order. */}
      <BCTypography
        component="span"
        variant="subtitle2"
        ref={setDragRef}
        {...attributes}
        {...listeners}
        aria-label={t('initiativeAgreement:folders.folderDragHandle', {
          name: folder.name
        })}
        sx={{
          cursor: dragDisabled || readOnly ? 'default' : 'grab',
          color: 'primary.main',
          fontWeight: 700
        }}
      >
        {folder.name}
      </BCTypography>
      {/* A drop is silent otherwise: the file only appears once the
          upload and the refetch are both done, which reads as nothing
          having happened. */}
      {uploadingCount > 0 && (
        <Box
          sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}
          data-test={`folder-uploading-${folder.folderId}`}
        >
          <CircularProgress size={14} aria-hidden="true" />
          <BCTypography variant="body4" color="text.secondary">
            {t('initiativeAgreement:folders.uploading', {
              count: uploadingCount
            })}
          </BCTypography>
        </Box>
      )}
      <BCTypography component="span" variant="subtitle2" color="text.secondary">
        ({folder.documentCount})
      </BCTypography>
      {!folder.isSystem && !readOnly && folder.canManage !== false && (
        <IconButton
          size="small"
          data-test={`folder-menu-${folder.folderId}`}
          aria-label="folder actions"
          onClick={onOpenMenu}
        >
          <MoreVertIcon fontSize="inherit" />
        </IconButton>
      )}
    </Box>
  )
}

const RootDropZone = ({
  visible,
  label
}: {
  visible: boolean
  label: string
}) => {
  const { setNodeRef, isOver } = useDroppable({ id: ROOT_DROP_ID })
  if (!visible) return null
  return (
    <Box
      ref={setNodeRef}
      data-test="root-drop-zone"
      sx={{
        mt: 1,
        p: 1,
        border: '1px dashed',
        borderColor: isOver ? 'primary.main' : 'divider',
        borderRadius: 1,
        bgcolor: isOver ? 'action.selected' : 'transparent',
        textAlign: 'center'
      }}
    >
      <BCTypography variant="body4" color="text.secondary">
        {label}
      </BCTypography>
    </Box>
  )
}

// allowSubfolders defaults off: the PO wants a single level of folders
// for now. The nesting machinery underneath (depth walking, path-shell
// restore) is built and stays; turning nesting back on is this prop plus
// the backend's per-parent depth constant.
export const DocumentTree = ({
  parentType,
  parentID,
  title,
  headerAction,
  allowSubfolders = false,
  enablePreview = false,
  // Browse, preview and download only: no upload, folder, move, rename,
  // bin or restore controls. The initiative agreement pages set it while
  // the agreement's package is read-only (#5554); the API refuses those
  // writes regardless.
  readOnly = false
}: DocumentTreeProps) => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const { data: tree, isLoading } = useDocumentTree(parentType, parentID)
  const downloadDocument = useDownloadDocument(parentType, parentID)
  const { mutate: createFolder } = useCreateFolder(parentType, parentID)
  const { mutate: updateFolder } = useUpdateFolder(parentType, parentID)
  const { mutate: deleteFolder } = useDeleteFolder(parentType, parentID)
  const { mutate: moveDocuments } = useMoveDocuments(parentType, parentID)
  const { mutate: uploadToFolder } = useFolderUpload(parentType, parentID)
  const { mutate: deleteDocument } = useSoftDeleteDocument(parentType, parentID)
  const { mutateAsync: renameDocument } = useUpdateDocument(
    parentType,
    parentID
  )
  const canRenameFiles = isDocumentRenameEnabled(parentType)

  const [creating, setCreating] = useState<{ parentFolderId: FolderId } | null>(
    null
  )
  const [renamingId, setRenamingId] = useState<number | null>(null)
  const [renamingFileId, setRenamingFileId] = useState<number | null>(null)
  const [menu, setMenu] = useState<{
    anchorEl: HTMLButtonElement
    folder: DocumentTreeFolder
  } | null>(null)
  // Deleting is reversible — the file goes to the bin — but it still
  // disappears from the tree, so it asks first.
  const [pendingDelete, setPendingDelete] = useState<{
    documentId: number
    fileName: string
  } | null>(null)
  // Folder deletion is only offered for empty folders.
  const [pendingFolderDelete, setPendingFolderDelete] = useState<{
    folderId: number
    name: string
  } | null>(null)
  const [selectedItems, setSelectedItems] = useState<string[]>([])
  const [expandedItems, setExpandedItems] = useState<string[]>([])
  const seededExpansion = useRef(false)
  const [dragState, setDragState] = useState<{
    activeId: string
    invalid: Set<number>
  } | null>(null)
  const [undo, setUndo] = useState<{ message: string; run: () => void } | null>(
    null
  )
  // Folder id -> number of files in flight, so the row that was dropped
  // on is the row that shows the spinner. Root drops key on 'root'.
  const [uploading, setUploading] = useState<Record<string, number>>({})
  const [uploadError, setUploadError] = useState('')
  const hoverTimer = useRef<ReturnType<typeof setTimeout> | undefined>(
    undefined
  )
  const uploadInputRef = useRef<HTMLInputElement | null>(null)
  const uploadTargetRef = useRef<FolderId>(null)
  // The action a folder-menu item queued to run once the menu has exited.
  const afterMenuClosed = useRef<(() => void) | null>(null)

  const sensors = useSensors(
    // A few pixels of slack so click-to-download never starts a drag.
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
    // Dragging must not be the only way to move something: space picks a
    // node up, the arrows move between targets, space drops it.
    useSensor(KeyboardSensor)
  )

  useEffect(() => {
    if (!seededExpansion.current && tree?.folders?.length) {
      setExpandedItems(tree.folders.map((f) => `folder-${f.folderId}`))
      seededExpansion.current = true
    }
  }, [tree])

  if (isLoading) {
    return <Loading message={t('initiativeAgreement:folders.loading')} />
  }

  const folders = tree?.folders ?? []
  const rootDocuments = tree?.rootDocuments ?? []

  const selectedDocumentIds = selectedItems
    .filter((id) => id.startsWith('doc-'))
    .map((id) => Number(id.slice(4)))

  const openMenu = (
    event: MouseEvent<HTMLButtonElement>,
    folder: DocumentTreeFolder
  ) => {
    event.stopPropagation()
    setMenu({ anchorEl: event.currentTarget, folder })
  }
  const closeMenu = () => setMenu(null)
  // An inline editor opened from the menu must mount after the menu has
  // finished closing. Mounted during the close, it autofocuses into a
  // Menu still tearing down its focus trap, loses focus, and cancels
  // itself before anyone sees it.
  const closeMenuThen = (action: () => void) => {
    afterMenuClosed.current = action
    setMenu(null)
  }
  const runAfterMenuClosed = () => {
    const action = afterMenuClosed.current
    afterMenuClosed.current = null
    action?.()
  }

  const commitCreate = (name: string) => {
    const trimmed = name.trim()
    if (trimmed) {
      createFolder({
        name: trimmed,
        parentFolderId: creating?.parentFolderId ?? null
      })
    }
    setCreating(null)
  }

  const commitRename = (folderId: number, name: string) => {
    const trimmed = name.trim()
    if (trimmed) {
      updateFolder({ folderId, name: trimmed })
    }
    setRenamingId(null)
  }

  // Same move the drag path performs, with the same undo; only the
  // way in differs.
  const moveFolderToRoot = (folder: DocumentTreeFolder) => {
    const previousParent = folder.parentFolderId ?? null
    updateFolder(
      { folderId: folder.folderId, moveToRoot: true },
      {
        onSuccess: () =>
          setUndo({
            message: t('initiativeAgreement:folders.movedFolder'),
            run: () =>
              updateFolder(
                previousParent === null
                  ? { folderId: folder.folderId, moveToRoot: true }
                  : {
                      folderId: folder.folderId,
                      parentFolderId: previousParent
                    }
              )
          })
      }
    )
  }

  const runDocumentMove = (documentIds: number[], folderId: FolderId) => {
    const inverse = invertDocumentMove(tree!, documentIds)
    moveDocuments(
      { documentIds, folderId },
      {
        onSuccess: () => {
          setUndo({
            message: t('initiativeAgreement:folders.moved', {
              count: documentIds.length
            }),
            run: () =>
              inverse.forEach((group) =>
                moveDocuments({
                  documentIds: group.documentIds,
                  folderId: group.folderId
                })
              )
          })
        }
      }
    )
  }

  const handleDragStart = (event: DragStartEvent) => {
    const activeId = String(event.active.id)
    let invalid = new Set<number>()
    if (activeId.startsWith('folder-')) {
      const folderId = Number(activeId.slice(7))
      invalid = collectDescendantFolderIds(folders, folderId)
      invalid.add(folderId)
    }
    setDragState({ activeId, invalid })
  }

  const handleDragOver = (event: DragOverEvent) => {
    const overId = event.over ? String(event.over.id) : null
    clearTimeout(hoverTimer.current)
    if (overId?.startsWith('folder-')) {
      // A collapsed folder should not be a two-step target.
      hoverTimer.current = setTimeout(() => {
        setExpandedItems((current) =>
          current.includes(overId) ? current : [...current, overId]
        )
      }, AUTO_EXPAND_MS)
    }
  }

  const handleDragEnd = (event: DragEndEvent) => {
    clearTimeout(hoverTimer.current)
    setDragState(null)
    const descriptor = resolveDrop({
      activeId: String(event.active.id),
      overId: event.over ? String(event.over.id) : null,
      tree,
      selectedDocumentIds
    })
    if (!descriptor) return
    if (descriptor.type === 'moveDocuments') {
      runDocumentMove(descriptor.documentIds, descriptor.folderId)
    } else if (descriptor.type === 'moveFolder') {
      const previousParent =
        folders && descriptor.folderId
          ? (function find(
              list: DocumentTreeFolder[]
            ): number | null | undefined {
              for (const folder of list) {
                if (folder.folderId === descriptor.folderId) {
                  return folder.parentFolderId ?? null
                }
                const nested = find(folder.children ?? [])
                if (nested !== undefined) return nested
              }
              return undefined
            })(folders)
          : null
      updateFolder(
        descriptor.parentFolderId === null
          ? { folderId: descriptor.folderId, moveToRoot: true }
          : {
              folderId: descriptor.folderId,
              parentFolderId: descriptor.parentFolderId
            },
        {
          onSuccess: () => {
            setUndo({
              message: t('initiativeAgreement:folders.movedFolder'),
              run: () =>
                updateFolder(
                  previousParent === null
                    ? { folderId: descriptor.folderId, moveToRoot: true }
                    : {
                        folderId: descriptor.folderId,
                        parentFolderId: previousParent
                      }
                )
            })
          }
        }
      )
    }
  }

  const commitFileRename = async (
    documentId: number,
    value: string,
    currentName: string
  ) => {
    const next = value.trim()
    setRenamingFileId(null)
    if (!next || next === currentName) return
    try {
      await renameDocument({
        documentID: documentId,
        data: { displayName: next }
      })
    } catch (error) {
      const err = error as AxiosError<{ detail?: string }>
      setUploadError(
        err?.response?.data?.detail ||
          err?.message ||
          t('initiativeAgreement:folders.renameFailed')
      )
    }
  }

  const uploadKey = (folderId: FolderId) => folderId ?? 'root'

  const trackUpload = (folderId: FolderId, delta: number) =>
    setUploading((prev) => {
      const key = uploadKey(folderId)
      const next = (prev[key] ?? 0) + delta
      if (next <= 0) {
        const rest = { ...prev }
        delete rest[key]
        return rest
      }
      return { ...prev, [key]: next }
    })

  // Everything that uploads goes through here: checks the files the way
  // the server will, shows what is in flight, and says why if it fails.
  const uploadFiles = (files: File[], folderId: FolderId) => {
    const accepted: File[] = []
    const rejected: string[] = []
    files.forEach((file) => {
      const { isValid, errorMessage } = validateFile(
        file,
        MAX_FILE_SIZE_BYTES,
        DOCUMENT_FILE_TYPES
      )
      if (isValid) accepted.push(file)
      else rejected.push(`${file.name}: ${errorMessage}`)
    })

    if (rejected.length) setUploadError(rejected.join('\n'))
    if (!accepted.length) return

    trackUpload(folderId, accepted.length)
    uploadToFolder(
      { files: accepted, folderId },
      {
        onError: (err) =>
          setUploadError(
            (err as AxiosError<{ detail?: string }>)?.response?.data?.detail ||
              err?.message ||
              t('initiativeAgreement:folders.uploadFailed')
          ),
        onSettled: () => trackUpload(folderId, -accepted.length)
      }
    )
  }

  const startUploadHere = (folderId: FolderId) => {
    uploadTargetRef.current = folderId
    uploadInputRef.current?.click()
  }

  const handleUploadInput = (event: ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(event.target.files ?? [])
    if (files.length) {
      uploadFiles(files, uploadTargetRef.current ?? null)
    }
    event.target.value = ''
  }

  const renderFolder = (folder: DocumentTreeFolder): JSX.Element => (
    <TreeItem
      key={folder.folderId}
      itemId={`folder-${folder.folderId}`}
      label={
        <FolderLabel
          folder={folder}
          invalid={dragState?.invalid?.has(folder.folderId) ?? false}
          dragDisabled={!allowSubfolders}
          readOnly={readOnly}
          renaming={renamingId === folder.folderId}
          onCommitRename={(value) => commitRename(folder.folderId, value)}
          onCancelRename={() => setRenamingId(null)}
          onOpenMenu={(event) => openMenu(event, folder)}
          onStartRename={() => setRenamingId(folder.folderId)}
          onOsFileDrop={(files) => uploadFiles(files, folder.folderId)}
          uploadingCount={uploading[uploadKey(folder.folderId)] ?? 0}
          externalDragSuppressed={!!dragState}
        />
      }
    >
      {folder.children?.map(renderFolder)}
      {folder.documents?.map((file) => (
        <TreeItem
          key={`doc-${file.documentId}`}
          itemId={`doc-${file.documentId}`}
          label={
            <FileLabel
              file={file}
              parentType={parentType}
              parentID={parentID}
              enablePreview={enablePreview}
              onMoveToRoot={(documentId) => runDocumentMove([documentId], null)}
              readOnly={readOnly}
              onDownload={downloadDocument}
              onDelete={(documentId) =>
                setPendingDelete({ documentId, fileName: file.fileName })
              }
              canRename={canRenameFiles}
              renaming={renamingFileId === file.documentId}
              onStartRename={() => setRenamingFileId(file.documentId)}
              onCommitRename={(value) =>
                commitFileRename(
                  file.documentId,
                  value,
                  file.displayName || file.fileName
                )
              }
              onCancelRename={() => setRenamingFileId(null)}
            />
          }
        />
      ))}
      {creating?.parentFolderId === folder.folderId && (
        <TreeItem
          itemId={`new-under-${folder.folderId}`}
          label={
            <NameEditor
              initialValue={t('initiativeAgreement:folders.newFolderName')}
              onCommit={commitCreate}
              onCancel={() => setCreating(null)}
            />
          }
        />
      )}
    </TreeItem>
  )

  const activeDragLabel = () => {
    if (!dragState) return null
    if (dragState.activeId.startsWith('doc-')) {
      const count = selectedDocumentIds.includes(
        Number(dragState.activeId.slice(4))
      )
        ? selectedDocumentIds.length
        : 1
      return t('initiativeAgreement:folders.draggingFiles', { count })
    }
    return t('initiativeAgreement:folders.draggingFolder')
  }

  return (
    <BCBox data-test="document-tree">
      <Paper variant="outlined" sx={{ borderRadius: 1, overflow: 'hidden' }}>
        {/* Title and the one creating action share a header band, so the
            card reads as a section rather than a loose list. */}
        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 1,
            px: 2,
            py: 1.25,
            bgcolor: 'grey.100',
            borderBottom: '1px solid',
            borderColor: 'divider'
          }}
        >
          <BCTypography
            variant="body4"
            color="primary"
            sx={{ fontWeight: 700 }}
            data-test="document-tree-title"
          >
            {title ?? t('initiativeAgreement:folders.title')}
          </BCTypography>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            {headerAction}
            {!readOnly && (
              <BCButton
                type="button"
                variant="outlined"
                color="primary"
                size="small"
                startIcon={<CreateNewFolderOutlinedIcon fontSize="small" />}
                data-test="new-folder-button"
                onClick={() => setCreating({ parentFolderId: null })}
              >
                {t('initiativeAgreement:folders.newFolder')}
              </BCButton>
            )}
          </Box>
        </Box>

        <Box sx={{ px: 1.5, py: 1 }}>
          <DndContext
            sensors={sensors}
            collisionDetection={pointerWithin}
            onDragStart={handleDragStart}
            onDragOver={handleDragOver}
            onDragEnd={handleDragEnd}
            onDragCancel={() => {
              clearTimeout(hoverTimer.current)
              setDragState(null)
            }}
          >
            <SimpleTreeView
              multiSelect
              selectedItems={selectedItems}
              onSelectedItemsChange={(_event, items) =>
                setSelectedItems(Array.isArray(items) ? items : [items])
              }
              expandedItems={expandedItems}
              onExpandedItemsChange={(_event, items) => setExpandedItems(items)}
            >
              {folders.map(renderFolder)}
              {creating && creating.parentFolderId === null && (
                <TreeItem
                  itemId="new-at-root"
                  label={
                    <NameEditor
                      initialValue={t(
                        'initiativeAgreement:folders.newFolderName'
                      )}
                      onCommit={commitCreate}
                      onCancel={() => setCreating(null)}
                    />
                  }
                />
              )}
              {rootDocuments.map((file) => (
                <TreeItem
                  key={`doc-${file.documentId}`}
                  itemId={`doc-${file.documentId}`}
                  label={
                    <FileLabel
                      file={file}
                      parentType={parentType}
                      parentID={parentID}
                      enablePreview={enablePreview}
                      readOnly={readOnly}
                      onDownload={downloadDocument}
                      canRename={canRenameFiles}
                      renaming={renamingFileId === file.documentId}
                      onStartRename={() => setRenamingFileId(file.documentId)}
                      onCommitRename={(value) =>
                        commitFileRename(
                          file.documentId,
                          value,
                          file.displayName || file.fileName
                        )
                      }
                      onCancelRename={() => setRenamingFileId(null)}
                      onDelete={(documentId) =>
                        setPendingDelete({
                          documentId,
                          fileName: file.fileName
                        })
                      }
                    />
                  }
                />
              ))}
            </SimpleTreeView>

            <RootDropZone
              visible={!!dragState}
              label={t('initiativeAgreement:folders.dropToRoot')}
            />

            <DragOverlay>
              {dragState ? (
                <Box
                  sx={{
                    px: 1.5,
                    py: 0.5,
                    bgcolor: 'background.paper',
                    border: '1px solid',
                    borderColor: 'divider',
                    borderRadius: 1,
                    boxShadow: 2
                  }}
                >
                  <BCTypography variant="subtitle2">
                    {activeDragLabel()}
                  </BCTypography>
                </Box>
              ) : null}
            </DragOverlay>
          </DndContext>

          {!folders.length && !rootDocuments.length && !creating && (
            <BCTypography variant="body4" color="text.secondary">
              {t('initiativeAgreement:folders.empty')}
            </BCTypography>
          )}
        </Box>
      </Paper>

      <BCModal
        open={!!pendingFolderDelete}
        onClose={() => setPendingFolderDelete(null)}
        data={{
          title: t('initiativeAgreement:folders.confirmDeleteFolderTitle'),
          primaryButtonText: t('initiativeAgreement:folders.confirmDelete'),
          primaryButtonAction: () => {
            deleteFolder(pendingFolderDelete!.folderId)
            setPendingFolderDelete(null)
          },
          secondaryButtonText: t('common:cancelBtn'),
          content: (
            <BCTypography
              variant="body4"
              data-test="confirm-delete-folder-body"
            >
              {t('initiativeAgreement:folders.confirmDeleteFolderEmpty', {
                name: pendingFolderDelete?.name ?? ''
              })}
            </BCTypography>
          )
        }}
      />

      <BCModal
        open={!!pendingDelete}
        onClose={() => setPendingDelete(null)}
        data={{
          title: t('initiativeAgreement:folders.confirmDeleteTitle'),
          primaryButtonText: t('initiativeAgreement:folders.confirmDelete'),
          primaryButtonAction: () => {
            deleteDocument(pendingDelete!.documentId)
            setPendingDelete(null)
          },
          secondaryButtonText: t('common:cancelBtn'),
          content: (
            <BCTypography variant="body4" data-test="confirm-delete-body">
              {t('initiativeAgreement:folders.confirmDeleteBody', {
                name: pendingDelete?.fileName ?? ''
              })}
            </BCTypography>
          )
        }}
      />

      {/* Everything in the bin can only be restored or destroyed, and
          neither is open while the tree is read-only. */}
      {!readOnly && (
        <DeletedItems parentType={parentType} parentID={parentID} />
      )}

      {!readOnly && (
        <BCTypography
          variant="body4"
          color="text.secondary"
          component="p"
          sx={{ mt: 1.5, textAlign: 'center' }}
        >
          {t('initiativeAgreement:folders.helperText')}
        </BCTypography>
      )}

      <input
        ref={uploadInputRef}
        type="file"
        multiple
        hidden
        data-test="folder-upload-input"
        onChange={handleUploadInput}
      />

      {/* Focus must land on the inline editor a menu action opens, so the
          menu must not yank it back to its anchor on close. */}
      <Menu
        anchorEl={menu?.anchorEl}
        open={!!menu}
        onClose={closeMenu}
        disableRestoreFocus
        TransitionProps={{ onExited: runAfterMenuClosed }}
        {...{ dense: true }}
        slotProps={{
          paper: { sx: { maxWidth: 260 } }
        }}
        sx={{
          '& .MuiMenuItem-root': { fontSize: '0.875rem', minHeight: 36 },
          '& .MuiListItemIcon-root': { minWidth: 30 },
          '& .MuiTypography-root': { fontSize: '0.875rem' }
        }}
      >
        {allowSubfolders && (
          <MenuItem
            data-test="menu-new-subfolder"
            onClick={() => {
              const { folderId } = menu!.folder
              closeMenuThen(() => setCreating({ parentFolderId: folderId }))
            }}
          >
            <ListItemIcon>
              <CreateNewFolderOutlinedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>
              {t('initiativeAgreement:folders.newSubfolder')}
            </ListItemText>
          </MenuItem>
        )}
        <MenuItem
          data-test="menu-upload-here"
          onClick={() => {
            startUploadHere(menu!.folder.folderId)
            closeMenu()
          }}
        >
          <ListItemIcon>
            <UploadFileOutlinedIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>
            {t('initiativeAgreement:folders.uploadHere')}
          </ListItemText>
        </MenuItem>
        {menu?.folder?.parentFolderId != null && (
          <MenuItem
            data-test="menu-move-to-root"
            onClick={() => {
              moveFolderToRoot(menu!.folder)
              closeMenu()
            }}
          >
            <ListItemIcon>
              <VerticalAlignTopIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>
              {t('initiativeAgreement:folders.moveToRoot')}
            </ListItemText>
          </MenuItem>
        )}
        <MenuItem
          data-test="menu-rename"
          onClick={() => {
            const { folderId } = menu!.folder
            closeMenuThen(() => setRenamingId(folderId))
          }}
        >
          <ListItemIcon>
            <DriveFileRenameOutlineIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>{t('initiativeAgreement:folders.rename')}</ListItemText>
        </MenuItem>
        {menu?.folder?.canDelete === true &&
          menu!.folder.documentCount === 0 &&
          !menu!.folder.children?.length &&
          !menu!.folder.documents?.length && (
            <MenuItem
              data-test="menu-delete"
              onClick={() => {
                setPendingFolderDelete({
                  folderId: menu!.folder.folderId,
                  name: menu!.folder.name
                })
                closeMenu()
              }}
            >
              <ListItemIcon>
                <DeleteOutlineIcon fontSize="small" />
              </ListItemIcon>
              <ListItemText>
                {t('initiativeAgreement:folders.delete')}
              </ListItemText>
            </MenuItem>
          )}
      </Menu>

      {/* A rejected upload is not a passing notice — it means a file the
          user meant to file is not there — so this waits to be dismissed
          rather than timing out. */}
      <Snackbar
        open={!!uploadError}
        onClose={() => setUploadError('')}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
        data-test="upload-error-toast"
      >
        <Alert
          severity="error"
          onClose={() => setUploadError('')}
          sx={{ whiteSpace: 'pre-line' }}
        >
          {uploadError}
        </Alert>
      </Snackbar>

      <Snackbar
        open={!!undo}
        autoHideDuration={6000}
        onClose={() => setUndo(null)}
        message={undo?.message}
        data-test="move-undo-toast"
        action={
          <Button
            color="secondary"
            size="small"
            data-test="undo-move-button"
            onClick={() => {
              undo?.run()
              setUndo(null)
            }}
          >
            {t('initiativeAgreement:folders.undo')}
          </Button>
        }
      />
    </BCBox>
  )
}

export default DocumentTree
