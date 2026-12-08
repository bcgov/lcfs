import { useState } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import Box from '@mui/material/Box'
import Collapse from '@mui/material/Collapse'
import Paper from '@mui/material/Paper'
import DeleteOutlineIcon from '@mui/icons-material/DeleteOutline'
import DeleteForeverOutlinedIcon from '@mui/icons-material/DeleteForeverOutlined'
import ExpandLessIcon from '@mui/icons-material/ExpandLess'
import ExpandMoreIcon from '@mui/icons-material/ExpandMore'
import FolderOutlinedIcon from '@mui/icons-material/FolderOutlined'
import RestoreIcon from '@mui/icons-material/Restore'
import prettyBytes from 'pretty-bytes'

import BCAlert from '@/components/BCAlert'
import BCBox from '@/components/BCBox'
import BCModal from '@/components/BCModal'
import BCTypography from '@/components/BCTypography'
import {
  useDeletedDocuments,
  useHardDeleteDocument,
  useRestoreDocument,
  useRestoreFolder
} from '@/hooks/useDocumentFolders'
import { timezoneFormatter } from '@/utils/formatters'

interface DeletedItemsProps {
  parentType: string
  parentID: number | string
  heading?: string
  readOnly?: boolean
  embedded?: boolean
}

interface DeletedDocument {
  documentId: number
  fileName: string
  fileSize?: number
  deletedBy?: string | null
  deletedByName?: string | null
  deletedDate: string
  canHardDelete: boolean
  relativePath?: string | null
  restoreFolderName?: string | null
}

interface DeletedFolder {
  folderId: number
  name: string
  documentCount: number
  deletedBy?: string | null
  deletedByName?: string | null
  deletedDate: string
  path?: string[]
  documents?: DeletedDocument[]
}

interface DeletedDocumentsResponse {
  documents: DeletedDocument[]
  folders: DeletedFolder[]
  total: number
}

interface PendingHardDelete {
  documentId: number
  fileName: string
}

interface HardDeleteError {
  fileName: string
  message: ReactNode
}

interface ErrorWithDisplayMessage {
  response?: { data?: { detail?: ReactNode } }
  message?: ReactNode
}

const getErrorDetail = (error: unknown): ReactNode | undefined => {
  const typedError = error as ErrorWithDisplayMessage
  return typedError?.response?.data?.detail || typedError?.message
}

// Shared bin for uploaded documents. Files can be restored, or permanently
// removed by the user who uploaded and deleted them.
export const DeletedItems = ({
  parentType,
  parentID,
  heading,
  readOnly = false,
  embedded = false
}: DeletedItemsProps) => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const [expanded, setExpanded] = useState(false)
  const [pendingHardDelete, setPendingHardDelete] =
    useState<PendingHardDelete | null>(null)
  // The last failed hard delete, kept until the next attempt or dismissed:
  // a file the server refused to destroy (409, still linked elsewhere)
  // would otherwise just sit in the bin with no explanation.
  const [hardDeleteError, setHardDeleteError] =
    useState<HardDeleteError | null>(null)
  const [restoreError, setRestoreError] = useState<HardDeleteError | null>(null)
  // Folder rows can open to show what a restore would bring back.
  const [openFolders, setOpenFolders] = useState<Set<number>>(() => new Set())
  const toggleFolder = (folderId: number) =>
    setOpenFolders((current) => {
      const next = new Set(current)
      if (next.has(folderId)) next.delete(folderId)
      else next.add(folderId)
      return next
    })
  const { data: response } = useDeletedDocuments(parentType, parentID)
  const data = response as DeletedDocumentsResponse | undefined
  const { mutate: restore } = useRestoreDocument(parentType, parentID)
  const { mutate: restoreFolder } = useRestoreFolder(parentType, parentID)
  const { mutateAsync: hardDelete } = useHardDeleteDocument(
    parentType,
    parentID
  )

  const confirmHardDelete = async () => {
    const target = pendingHardDelete
    setHardDeleteError(null)
    if (!target) return
    try {
      await hardDelete(target.documentId)
    } catch (error) {
      setHardDeleteError({
        fileName: target.fileName,
        message:
          getErrorDetail(error) ||
          t('initiativeAgreement:folders.hardDeleteFailed')
      })
    } finally {
      // BCModal disables its buttons for the life of the action and only
      // re-arms on reopen, so the dialog closes either way; the failure is
      // reported in the bin itself and the row's control stays for a retry.
      setPendingHardDelete(null)
    }
  }

  const documents = data?.documents ?? []
  const folders = data?.folders ?? []
  const total = data?.total ?? 0
  const isEmpty = documents.length === 0 && folders.length === 0

  const restoreControl = (key: string, label: string, onRestore: () => void) =>
    !readOnly && (
      <BCTypography
        component="button"
        {...{ type: 'button' }}
        variant="body2"
        color="link"
        data-test={key}
        aria-label={label}
        onClick={onRestore}
        sx={{
          background: 'none',
          border: 'none',
          padding: 0,
          cursor: 'pointer',
          textDecoration: 'underline',
          display: 'inline-flex',
          alignItems: 'center',
          gap: 0.5
        }}
      >
        <RestoreIcon fontSize="inherit" />
        {t('initiativeAgreement:folders.restore')}
      </BCTypography>
    )

  const hardDeleteControl = (document: DeletedDocument, key: string) =>
    !readOnly ? (
      <BCTypography
        component="button"
        {...{ type: 'button', disabled: !document.canHardDelete }}
        variant="body2"
        color={document.canHardDelete ? 'error' : 'text.secondary'}
        data-test={key}
        title={
          document.canHardDelete
            ? undefined
            : t('initiativeAgreement:folders.hardDeleteUnavailable')
        }
        aria-label={t('initiativeAgreement:folders.hardDeleteLabel', {
          name: document.fileName
        })}
        onClick={() =>
          setPendingHardDelete({
            documentId: document.documentId,
            fileName: document.fileName
          })
        }
        sx={{
          background: 'none',
          border: 'none',
          padding: 0,
          cursor: document.canHardDelete ? 'pointer' : 'not-allowed',
          textDecoration: 'underline',
          display: 'inline-flex',
          alignItems: 'center',
          gap: 0.5
        }}
      >
        <DeleteForeverOutlinedIcon fontSize="inherit" />
        {t('initiativeAgreement:folders.hardDelete')}
      </BCTypography>
    ) : null

  return (
    <Paper
      variant="outlined"
      sx={embedded ? { border: 0, boxShadow: 'none' } : { mt: 2, p: 1.5 }}
      data-test="deleted-items-section"
    >
      {/* The whole header toggles, not just the chevron — a small target
          in a full-width row is a needless miss. */}
      {!embedded && (
        <Box
          role="button"
          tabIndex={0}
          aria-expanded={expanded}
          data-test="deleted-items-header"
          onClick={() => setExpanded((open) => !open)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' || event.key === ' ') {
              event.preventDefault()
              setExpanded((open) => !open)
            }
          }}
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 1,
            cursor: 'pointer',
            borderRadius: 1,
            '&:hover': { bgcolor: 'action.hover' }
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <DeleteOutlineIcon fontSize="small" color="action" />
            <BCTypography variant="body4" sx={{ fontWeight: 700 }}>
              {heading ?? t('initiativeAgreement:folders.deletedItems')}
            </BCTypography>
            {/* The count shows while collapsed, so a full bin is visible
              without opening it. */}
            <BCBox
              component="span"
              data-test="deleted-items-count"
              sx={{
                px: 1,
                py: 0.1,
                borderRadius: 4,
                bgcolor: 'action.selected',
                fontSize: '0.8rem'
              }}
            >
              {total}
            </BCBox>
          </Box>
          {/* The row is the control; this is only its affordance. */}
          <Box
            component="span"
            aria-hidden="true"
            sx={{ display: 'inline-flex', color: 'action.active', p: 0.5 }}
          >
            {expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
          </Box>
        </Box>
      )}

      <Collapse in={expanded || embedded}>
        <Box sx={{ mt: 1.5, display: 'flex', flexDirection: 'column', gap: 1 }}>
          {hardDeleteError && (
            <BCAlert
              key={`${hardDeleteError.fileName}-${hardDeleteError.message}`}
              severity="error"
              dismissible
              data-test="hard-delete-error"
            >
              {t('initiativeAgreement:folders.hardDeleteError', {
                name: hardDeleteError.fileName,
                detail: hardDeleteError.message
              })}
            </BCAlert>
          )}
          {restoreError && (
            <BCAlert severity="error" dismissible data-test="restore-error">
              {t('initiativeAgreement:folders.restoreError', {
                name: restoreError.fileName,
                detail: restoreError.message
              })}
            </BCAlert>
          )}
          {/* Folders first: restoring one brings its files back with it,
              so those files are not listed separately below. */}
          {folders.map((folder) => (
            <Box
              key={`folder-${folder.folderId}`}
              data-test={`deleted-folder-${folder.folderId}`}
              sx={{
                display: 'flex',
                alignItems: 'center',
                gap: 1,
                flexWrap: 'wrap'
              }}
            >
              <FolderOutlinedIcon fontSize="small" color="action" />
              <BCTypography variant="subtitle2">{folder.name}</BCTypography>
              <BCTypography variant="subtitle2" color="text.secondary">
                {t('initiativeAgreement:folders.binFileCount', {
                  count: folder.documentCount
                })}
                {' · '}
                {t('initiativeAgreement:folders.deletedBy', {
                  name: folder.deletedByName || folder.deletedBy || '—'
                })}
                {' · '}
                {timezoneFormatter({ value: folder.deletedDate })}
              </BCTypography>
              {/* Where it will land. Any folders on that path that are
                  also in the bin come back with it, empty. */}
              <BCTypography variant="subtitle2" color="text.secondary">
                {folder.path?.length
                  ? t('initiativeAgreement:folders.restoreTo', {
                      folder: folder.path.join(' / ')
                    })
                  : t('initiativeAgreement:folders.restoreToRoot')}
              </BCTypography>
              {restoreControl(
                `restore-folder-${folder.folderId}`,
                t('initiativeAgreement:folders.restoreFolderLabel', {
                  name: folder.name
                }),
                () => restoreFolder(folder.folderId)
              )}
              {folder.documents && folder.documents.length > 0 && (
                <>
                  <BCTypography
                    component="button"
                    {...{ type: 'button' }}
                    variant="subtitle2"
                    color="link"
                    data-test={`toggle-folder-files-${folder.folderId}`}
                    aria-expanded={openFolders.has(folder.folderId)}
                    aria-controls={`deleted-folder-files-${folder.folderId}`}
                    onClick={() => toggleFolder(folder.folderId)}
                    sx={{
                      background: 'none',
                      border: 'none',
                      padding: 0,
                      font: 'inherit',
                      cursor: 'pointer',
                      textDecoration: 'underline'
                    }}
                  >
                    {openFolders.has(folder.folderId)
                      ? t('initiativeAgreement:folders.hideFolderFiles')
                      : t('initiativeAgreement:folders.showFolderFiles', {
                          count: folder.documents.length
                        })}
                  </BCTypography>
                  {openFolders.has(folder.folderId) && (
                    <Box
                      component="ul"
                      id={`deleted-folder-files-${folder.folderId}`}
                      data-test={`deleted-folder-files-${folder.folderId}`}
                      sx={{
                        flexBasis: '100%',
                        m: 0,
                        pl: 4,
                        listStyle: 'none',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 0.25
                      }}
                    >
                      {folder.documents.map((document) => (
                        <Box
                          component="li"
                          key={document.documentId}
                          sx={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: 1,
                            flexWrap: 'wrap'
                          }}
                        >
                          <BCTypography
                            variant="subtitle2"
                            color="text.secondary"
                          >
                            {document.relativePath
                              ? `${document.relativePath} / `
                              : ''}
                            {document.fileName}
                            {' · '}
                            {prettyBytes(document.fileSize ?? 0)}
                          </BCTypography>
                          {hardDeleteControl(
                            document,
                            `hard-delete-folder-document-${document.documentId}`
                          )}
                        </Box>
                      ))}
                    </Box>
                  )}
                </>
              )}
            </Box>
          ))}
          {isEmpty && !embedded ? (
            <BCTypography variant="body4" color="text.secondary">
              {t('initiativeAgreement:folders.binEmpty')}
            </BCTypography>
          ) : (
            documents.map((document) => (
              <Box
                key={document.documentId}
                data-test={`deleted-item-${document.documentId}`}
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 1,
                  flexWrap: 'wrap'
                }}
              >
                <BCTypography variant="subtitle2">
                  {document.fileName}
                </BCTypography>
                <BCTypography variant="subtitle2" color="text.secondary">
                  {prettyBytes(document.fileSize ?? 0)}
                  {' · '}
                  {t('initiativeAgreement:folders.deletedBy', {
                    name: document.deletedByName || document.deletedBy || '—'
                  })}
                  {' · '}
                  {timezoneFormatter({ value: document.deletedDate })}
                </BCTypography>
                <BCTypography variant="subtitle2" color="text.secondary">
                  {document.restoreFolderName
                    ? t('initiativeAgreement:folders.restoreTo', {
                        folder: document.restoreFolderName
                      })
                    : t('initiativeAgreement:folders.restoreToRoot')}
                </BCTypography>
                {restoreControl(
                  `restore-${document.documentId}`,
                  t('initiativeAgreement:folders.restoreFileLabel', {
                    name: document.fileName
                  }),
                  () => {
                    setRestoreError(null)
                    restore(document.documentId, {
                      onError: (error) =>
                        setRestoreError({
                          fileName: document.fileName,
                          message:
                            getErrorDetail(error) ||
                            t('initiativeAgreement:folders.hardDeleteFailed')
                        })
                    })
                  }
                )}
                {hardDeleteControl(
                  document,
                  `hard-delete-${document.documentId}`
                )}
              </Box>
            ))
          )}
          {isEmpty && !embedded && (
            <BCTypography variant="body4" color="text.secondary" component="p">
              {t('initiativeAgreement:folders.binHelp')}
            </BCTypography>
          )}
        </Box>
      </Collapse>
      <BCModal
        open={!!pendingHardDelete}
        onClose={() => setPendingHardDelete(null)}
        data={{
          title: t('initiativeAgreement:folders.confirmHardDeleteTitle'),
          primaryButtonText: t('initiativeAgreement:folders.hardDelete'),
          primaryButtonAction: confirmHardDelete,
          secondaryButtonText: t('common:cancelBtn'),
          content: (
            <BCTypography variant="body4" data-test="confirm-hard-delete-body">
              {t('initiativeAgreement:folders.confirmHardDeleteBody', {
                name: pendingHardDelete?.fileName ?? ''
              })}
            </BCTypography>
          )
        }}
      />
    </Paper>
  )
}

export const CombinedDeletedItems = ({
  first,
  second
}: {
  first: Pick<DeletedItemsProps, 'parentType' | 'parentID'>
  second: Pick<DeletedItemsProps, 'parentType' | 'parentID'>
}) => {
  const { t } = useTranslation('initiativeAgreement')
  const [expanded, setExpanded] = useState(false)
  const firstQuery = useDeletedDocuments(first.parentType, first.parentID)
  const secondQuery = useDeletedDocuments(second.parentType, second.parentID)
  const firstData = firstQuery.data as DeletedDocumentsResponse | undefined
  const secondData = secondQuery.data as DeletedDocumentsResponse | undefined
  const total = (firstData?.total ?? 0) + (secondData?.total ?? 0)

  return (
    <Paper
      variant="outlined"
      sx={{ mt: 2, p: 1.5 }}
      data-test="deleted-items-section"
    >
      <Box
        component="button"
        type="button"
        aria-expanded={expanded}
        data-test="deleted-items-header"
        onClick={() => setExpanded((open) => !open)}
        sx={{
          width: '100%',
          border: 0,
          background: 'none',
          padding: 0,
          display: 'flex',
          alignItems: 'center',
          gap: 1,
          cursor: 'pointer'
        }}
      >
        <DeleteOutlineIcon fontSize="small" color="action" />
        <BCTypography variant="body4" sx={{ fontWeight: 700 }}>
          {t('folders.deletedItems')}
        </BCTypography>
        <BCBox
          component="span"
          data-test="deleted-items-count"
          sx={{
            px: 1,
            borderRadius: 4,
            bgcolor: 'action.selected',
            fontSize: '0.8rem'
          }}
        >
          {total}
        </BCBox>
        <Box
          sx={{
            ml: 'auto',
            display: 'inline-flex',
            color: 'action.active',
            p: 0.5
          }}
        >
          {expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
        </Box>
      </Box>
      <Collapse in={expanded}>
        {(firstQuery.isError || secondQuery.isError) && (
          <BCAlert severity="error">{t('folders.binLoadFailed')}</BCAlert>
        )}
        {total === 0 && !firstQuery.isError && !secondQuery.isError ? (
          <BCTypography variant="body4" color="text.secondary">
            {t('folders.binEmpty')}
          </BCTypography>
        ) : (
          <>
            {!!firstData?.total && <DeletedItems {...first} embedded />}
            {!!secondData?.total && <DeletedItems {...second} embedded />}
          </>
        )}
      </Collapse>
    </Paper>
  )
}

export default DeletedItems
