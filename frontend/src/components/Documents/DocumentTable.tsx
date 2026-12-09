import { useEffect, useRef, useState } from 'react'
import type { ChangeEvent, DragEvent } from 'react'
import Box from '@mui/material/Box'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import CircularProgress from '@mui/material/CircularProgress'
import Icon from '@mui/material/Icon'
import IconButton from '@mui/material/IconButton'
import Tooltip from '@mui/material/Tooltip'
import CloudUpload from '@mui/icons-material/CloudUpload'
import Delete from '@mui/icons-material/Delete'
import { useTranslation } from 'react-i18next'
import { styled } from '@mui/system'
import BCTypography from '@/components/BCTypography'
import BCAlert from '@/components/BCAlert'
import BCModal from '@/components/BCModal'
import prettyBytes from 'pretty-bytes'
import colors from '@/themes/base/colors'
import {
  useDeleteDocument,
  useDocuments,
  useUpdateDocument,
  useUploadDocument,
  useDownloadDocument
} from '@/hooks/useDocuments'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { timezoneFormatter } from '@/utils/formatters'
import {
  CI_APPLICATION_FILE_TYPES,
  COMPLIANCE_REPORT_FILE_TYPES,
  MAX_FILE_SIZE_BYTES,
  isDocumentRenameEnabled
} from '@/constants/common'
import { FEATURE_FLAGS, isFeatureEnabled } from '@/constants/config'
import { validateFile } from '@/utils/fileValidation'
import {
  getDocumentDisplayName,
  hasScanReview,
  isDocumentLocked
} from '@/utils/documents'
import RenameableFileName from '@/components/Documents/RenameableFileName'
import DocumentPreviewButton from '@/components/Documents/DocumentPreviewButton'
import DocumentScanStatus from '@/components/Documents/DocumentScanStatus'
import type { DocumentMetadata } from '@/types/documents'

interface DocumentTableProps {
  parentType: string
  parentID: number | string
  maxFiles?: number
  deleteToBin?: boolean
}

interface UploadProgressCallbacks {
  onSuccess: () => void
  onError: (error: Error) => void
}

const getErrorMessage = (error: unknown): string | undefined => {
  if (!error || typeof error !== 'object') return undefined
  const message = 'message' in error ? error.message : undefined
  const response = 'response' in error ? error.response : undefined
  const detail =
    response && typeof response === 'object' && 'data' in response
      ? response.data
      : undefined
  const responseDetail =
    detail && typeof detail === 'object' && 'detail' in detail
      ? detail.detail
      : undefined
  return typeof responseDetail === 'string'
    ? responseDetail
    : typeof message === 'string'
      ? message
      : undefined
}

const StyledCard = styled(Card, {
  shouldForwardProp: (prop) => prop !== 'isDragActive'
})<{ isDragActive?: boolean }>(({ theme, isDragActive = false }) => ({
  width: '100%',
  textAlign: 'center',
  border: '1px dashed #ccc',
  boxShadow: 'none',
  padding: '20px',
  boxSizing: 'border-box',
  cursor: 'pointer',
  transition: 'all 0.3s ease',
  backgroundColor: isDragActive ? theme.palette.action.hover : 'transparent',
  '&:hover': {
    backgroundColor: theme.palette.action.hover
  }
}))

const FileTable = styled(Box)(() => ({
  width: '100%',
  maxWidth: '100%',
  display: 'grid',
  gridTemplateColumns:
    'minmax(260px, 2fr) 200px minmax(80px, 110px) minmax(90px, 120px) minmax(90px, 110px)',
  gridColumnGap: '8px',
  overflow: 'hidden'
}))

const TableCell = styled(Box)({
  display: 'flex',
  alignItems: 'center',
  minWidth: 0,
  overflow: 'hidden'
})

// maxFiles limits how many documents a parent may hold; when the limit is
// reached a new upload replaces the existing document after confirmation.
// deleteToBin sends deletes to the parent's document bin (see
// useDeleteDocument); left unset, the hook picks by parent type.
function DocumentTable({
  parentType,
  parentID,
  maxFiles,
  deleteToBin
}: DocumentTableProps) {
  const { t } = useTranslation(['report', 'common'])
  const [, setIsDragActive] = useState(false)
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const [files, setFiles] = useState<DocumentMetadata[]>([])
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [documentPendingDelete, setDocumentPendingDelete] =
    useState<DocumentMetadata | null>(null)
  const [pendingReplace, setPendingReplace] = useState<{
    file: File
    existing: DocumentMetadata
  } | null>(null)
  const [singleFileUploadPending, setSingleFileUploadPending] = useState(false)
  const singleFileUploadPendingRef = useRef(false)
  const singleFile = maxFiles === 1
  const { data: currentUser, hasRoles } = useCurrentUser()

  const { data: filesResponse } = useDocuments(parentType, parentID)
  const loadedFiles = filesResponse as DocumentMetadata[] | undefined
  useEffect(() => {
    if (loadedFiles) {
      setFiles(loadedFiles)
    }
  }, [loadedFiles])

  const { mutate: uploadFile } = useUploadDocument(parentType, parentID)
  const { mutateAsync: deleteFile } = useDeleteDocument(parentType, parentID, {
    deleteToBin
  })
  const { mutateAsync: updateDocument } = useUpdateDocument(
    parentType,
    parentID
  )
  const viewDocument = useDownloadDocument(parentType, parentID)
  const renameEnabled = isDocumentRenameEnabled(parentType)
  // CI applications also take macro-enabled workbooks, held for approval
  const acceptsXlsm =
    parentType === 'ci_application' &&
    isFeatureEnabled(FEATURE_FLAGS.MACRO_ENABLED_UPLOADS)
  const fileTypes = acceptsXlsm
    ? CI_APPLICATION_FILE_TYPES
    : COMPLIANCE_REPORT_FILE_TYPES
  let dropPrompt = 'report:clickDrag'
  if (singleFile) {
    dropPrompt = 'report:singleFileClickDrag'
  } else if (acceptsXlsm) {
    dropPrompt = 'report:clickDragWithXlsm'
  }

  const handleDrag = (e: DragEvent<HTMLElement>) => {
    e.preventDefault()
    e.stopPropagation()
  }

  const handleDragIn = (e: DragEvent<HTMLElement>) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.dataTransfer.items && e.dataTransfer.items.length > 0) {
      setIsDragActive(true)
    }
  }

  const handleDragOut = (e: DragEvent<HTMLElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragActive(false)
  }

  const handleDrop = (e: DragEvent<HTMLElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragActive(false)
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFiles(e.dataTransfer.files)
      e.dataTransfer.clearData()
    }
  }

  const handleCardClick = () => {
    fileInputRef.current?.click()
  }

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    handleFiles(e.target.files)
    // Reset the input so selecting the same file(s) again still fires onChange.
    e.target.value = ''
  }

  // Upload every selected/dropped file. Validation and upload progress are
  // applied to each file independently so a range/multi-select uploads them
  // all in a single action (#4739). Single-file selection is the N=1 case.
  const handleFiles = (fileList: FileList | null) => {
    let selected = Array.from(fileList || [])
    if (selected.length === 0) {
      return
    }
    // Clear any existing error message before processing a new batch.
    setErrorMessage(null)
    if (singleFile) {
      if (
        singleFileUploadPendingRef.current ||
        files.some((file) => file.scanning || file.deleting)
      ) {
        setErrorMessage(t('report:singleFileUploadInProgress'))
        return
      }
      selected = selected.slice(0, 1)
      const existing = files.find(
        (file) =>
          !file.scanning &&
          !file.virus &&
          !file.oversize &&
          !file.error &&
          !file.deleting
      )
      if (existing) {
        setPendingReplace({ file: selected[0], existing })
        return
      }
    }
    selected.forEach((file, index) => handleFileUpload(file, index))
  }

  const handleCancelReplace = () => setPendingReplace(null)

  const handleConfirmReplace = async () => {
    if (!pendingReplace) return
    const { file, existing } = pendingReplace
    setPendingReplace(null)
    if (parentType === 'fuel_production_facility') {
      handleFileUpload(file, 0, existing.documentId)
      return
    }
    try {
      setFiles((current) =>
        current.map((item) => ({
          ...item,
          deleting: item.documentId === existing.documentId
        }))
      )
      await deleteFile(existing.documentId)
    } catch (error) {
      setFiles((current) =>
        current.map((item) =>
          item.documentId === existing.documentId
            ? { ...item, deleting: false }
            : item
        )
      )
      setErrorMessage(
        getErrorMessage(error) || t('common:errorPage.genericMessage')
      )
      return
    }
    handleFileUpload(file)
  }

  const handleFileUpload = async (
    file: File | undefined,
    index = 0,
    replaceDocumentId?: number | string
  ) => {
    if (!file) {
      return
    }
    if (singleFile && singleFileUploadPendingRef.current) {
      setErrorMessage(t('report:singleFileUploadInProgress'))
      return
    }
    if (singleFile) {
      singleFileUploadPendingRef.current = true
      setSingleFileUploadPending(true)
    }

    // Unique placeholder id so multiple files selected in the same tick do not
    // collide on their React key or optimistic row.
    const fileId = `${Date.now()}-${index}-${file.name}`

    const baseDocument = {
      documentId: fileId,
      fileName: file.name,
      fileSize: file.size,
      createDate: new Date().toISOString(),
      createUser: currentUser?.keycloakUsername
    }

    // Validate file type and size
    const validation = validateFile(file, MAX_FILE_SIZE_BYTES, fileTypes)
    if (!validation.isValid) {
      if (singleFile) {
        singleFileUploadPendingRef.current = false
        setSingleFileUploadPending(false)
      }
      // Show error alert with file name and allowed formats. Functional updates
      // keep every file's row when several are processed in the same batch.
      setErrorMessage(
        `Upload failed for "${file.name}": ${validation.errorMessage}`
      )
      setFiles((prev) => [
        ...prev,
        {
          ...baseDocument,
          error: true,
          errorMessage: validation.errorMessage ?? undefined
        }
      ])
      return
    }

    if (file.size > MAX_FILE_SIZE_BYTES) {
      if (singleFile) {
        singleFileUploadPendingRef.current = false
        setSingleFileUploadPending(false)
      }
      setFiles((prev) => [
        ...prev,
        {
          ...baseDocument,
          oversize: true
        }
      ])
      return
    }

    setFiles((prev) => [
      ...prev,
      {
        ...baseDocument,
        scanning: true
      }
    ])

    const uploadCallbacks: UploadProgressCallbacks = {
      onSuccess: () => {
        if (singleFile) {
          singleFileUploadPendingRef.current = false
          setSingleFileUploadPending(false)
        }
      },
      onError: (error) => {
        if (singleFile) {
          singleFileUploadPendingRef.current = false
          setSingleFileUploadPending(false)
        }
        // Show the server's reason (virus, too large to scan, macros, contents
        // not matching the type, a stale replacement) in the alert.
        const response =
          'response' in error &&
          error.response &&
          typeof error.response === 'object'
            ? error.response
            : undefined
        const status =
          response && 'status' in response ? response.status : undefined
        const data = response && 'data' in response ? response.data : undefined
        const detail =
          data && typeof data === 'object' && 'detail' in data
            ? data.detail
            : undefined
        const reason =
          typeof detail === 'string' ? detail : t('report:documentUploadFailed')
        setErrorMessage(`Upload failed for "${file.name}": ${reason}`)
        if (status === 422) {
          // Turn this file's own row from scanning to refused, matched by its
          // placeholder id so sibling uploads are untouched.
          setFiles((prev) =>
            prev.map((f) =>
              f.documentId === fileId
                ? { ...f, scanning: false, virus: true, errorMessage: reason }
                : f
            )
          )
        } else {
          console.error('Error uploading file:', error)
          // Drop the placeholder, so a failed replacement leaves the existing
          // file in place
          setFiles((prev) => prev.filter((item) => item.documentId !== fileId))
        }
      }
    }
    uploadFile(
      replaceDocumentId ? { file, replaceDocumentId } : file,
      uploadCallbacks
    )
  }

  const handleDeleteFile = async (documentId: number | string) => {
    setErrorMessage(null)
    try {
      setFiles((current) =>
        current.map((file) => ({
          ...file,
          deleting: file.documentId === documentId
        }))
      )
      await deleteFile(documentId)
    } catch (error) {
      setFiles((current) =>
        current.map((file) =>
          file.documentId === documentId ? { ...file, deleting: false } : file
        )
      )
      setErrorMessage(
        getErrorMessage(error) || t('common:errorPage.genericMessage')
      )
    }
  }

  const handleRenameFile = async (
    documentId: number | string,
    newDisplayName: string
  ) => {
    await updateDocument({
      documentID: documentId,
      data: { displayName: newDisplayName }
    })
  }

  const handleDeleteClick = (file: DocumentMetadata) => {
    setDocumentPendingDelete(file)
  }

  const handleCancelDelete = () => {
    setDocumentPendingDelete(null)
  }

  const handleConfirmDelete = async () => {
    if (!documentPendingDelete) return

    await handleDeleteFile(documentPendingDelete.documentId)
    setDocumentPendingDelete(null)
  }

  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        width: '100%',
        maxWidth: '100%',
        overflow: 'hidden'
      }}
    >
      {errorMessage && (
        <BCAlert
          severity="error"
          dismissible={true}
          sx={{ mb: 2, width: '100%' }}
          data-test="file-upload-error-alert"
        >
          {errorMessage}
        </BCAlert>
      )}
      <input
        id="file"
        type="file"
        multiple={!singleFile}
        data-test="file-input"
        ref={fileInputRef}
        disabled={singleFileUploadPending}
        style={{ display: 'none' }}
        accept={fileTypes.ACCEPT_STRING}
        onChange={handleFileChange}
      />
      <StyledCard
        isDragActive={false}
        onClick={singleFileUploadPending ? undefined : handleCardClick}
        onDragEnter={handleDragIn}
        onDragLeave={handleDragOut}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        aria-disabled={singleFileUploadPending}
      >
        <CardContent>
          <IconButton aria-label="upload" size="medium">
            <CloudUpload style={{ fontSize: '40px', color: '#999' }} />
          </IconButton>
          <BCTypography variant="body2">{t(dropPrompt)}</BCTypography>
        </CardContent>
      </StyledCard>
      <FileTable>
        <TableCell>
          <BCTypography color="primary" variant="subtitle1">
            File Name
          </BCTypography>
        </TableCell>
        <TableCell>
          <BCTypography color="primary" variant="subtitle1">
            Uploaded
          </BCTypography>
        </TableCell>
        <TableCell>
          <BCTypography color="primary" variant="subtitle1">
            Size
          </BCTypography>
        </TableCell>
        <TableCell>
          <BCTypography color="primary" variant="subtitle1">
            Virus Scan
          </BCTypography>
        </TableCell>
        <TableCell></TableCell>

        {files.map((file) => {
          const displayName = getDocumentDisplayName(file) || file.fileName
          const canRename =
            renameEnabled &&
            !file.deleting &&
            !file.scanning &&
            !file.virus &&
            !file.oversize &&
            !file.error &&
            file.createUser === currentUser?.keycloakUsername

          return (
            <div style={{ display: 'contents' }} key={file.documentId}>
              <TableCell
                // Stack the macro review chip under the file name
                sx={
                  hasScanReview(file)
                    ? { flexDirection: 'column', alignItems: 'flex-start' }
                    : undefined
                }
              >
                {!file.oversize && !file.error && (
                  <RenameableFileName
                    displayName={displayName}
                    canRename={canRename}
                    onRename={(newName) =>
                      handleRenameFile(file.documentId, newName)
                    }
                    renderName={(name) =>
                      isDocumentLocked(file) ? (
                        // Nobody downloads it until an administrator approves
                        <BCTypography
                          variant="subtitle2"
                          sx={{
                            overflow: 'hidden',
                            textOverflow: 'ellipsis',
                            whiteSpace: 'nowrap',
                            maxWidth: '100%'
                          }}
                          title={name}
                        >
                          {name}
                        </BCTypography>
                      ) : (
                        <BCTypography
                          variant="subtitle2"
                          color="link"
                          onClick={() => {
                            viewDocument(file.documentId, name)
                          }}
                          sx={{
                            '&:hover': { cursor: 'pointer' },
                            textDecoration: 'underline',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis',
                            whiteSpace: 'nowrap',
                            maxWidth: '100%'
                          }}
                          title={name}
                        >
                          {name}
                        </BCTypography>
                      )
                    }
                  />
                )}
                <DocumentScanStatus
                  document={file}
                  parentType={parentType}
                  parentID={parentID}
                />
                {file.oversize && (
                  <BCTypography
                    variant="subtitle2"
                    sx={{
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      maxWidth: '100%'
                    }}
                    title={`${file.fileName} (File is over 50MB)`}
                  >
                    {file.fileName} (File is over 50MB)
                  </BCTypography>
                )}
                {file.error && (
                  <BCTypography
                    variant="subtitle2"
                    color="error"
                    sx={{
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                      maxWidth: '100%'
                    }}
                    title={`${file.fileName}: ${file.errorMessage}`}
                  >
                    {file.fileName} (Upload failed)
                  </BCTypography>
                )}
              </TableCell>
              <TableCell>
                <BCTypography
                  variant="body2"
                  sx={{
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                    maxWidth: '100%'
                  }}
                  title={`${timezoneFormatter({ value: file.createDate })}${
                    file.createUser && !hasRoles('Supplier')
                      ? ` - ${file.createUser}`
                      : ''
                  }`}
                >
                  {timezoneFormatter({ value: file.createDate })}
                  {file.createUser && !hasRoles('Supplier')
                    ? ` - ${file.createUser}`
                    : ''}
                </BCTypography>
              </TableCell>
              <TableCell>
                {(file.oversize || file.error) && (
                  <Icon style={{ color: colors.error.main }}>close</Icon>
                )}
                {prettyBytes(file.fileSize)}
              </TableCell>
              <TableCell style={{ justifyContent: 'center' }}>
                {!file.scanning &&
                  !file.virus &&
                  !file.oversize &&
                  !file.error && (
                    <Icon style={{ color: colors.success.main }}>check</Icon>
                  )}
                {file.scanning && <CircularProgress size={22} />}
                {(file.virus || file.error) && (
                  <Icon style={{ color: colors.error.main }}>close</Icon>
                )}
              </TableCell>
              <TableCell>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  {!file.deleting &&
                    !file.virus &&
                    !file.scanning &&
                    !file.oversize &&
                    !file.error && (
                      <DocumentPreviewButton
                        parentType={parentType}
                        parentID={parentID}
                        document={file}
                      />
                    )}
                  <Tooltip title={t('common:deleteBtn')}>
                    <div>
                      {!file.deleting &&
                        !file.virus &&
                        !file.scanning &&
                        !file.oversize &&
                        !file.error && (
                          <IconButton
                            disabled={
                              file.createUser !== currentUser?.keycloakUsername
                            }
                            onClick={() => {
                              handleDeleteClick(file)
                            }}
                            aria-label="delete row"
                            data-test="delete-button"
                            color="error"
                          >
                            <Delete style={{ pointerEvents: 'none' }} />
                          </IconButton>
                        )}
                      {file.deleting && <CircularProgress size={22} />}
                    </div>
                  </Tooltip>
                </Box>
              </TableCell>
            </div>
          )
        })}
      </FileTable>
      {pendingReplace && (
        <BCModal
          open={!!pendingReplace}
          onClose={handleCancelReplace}
          data={{
            title: t('report:replaceDocumentConfirmTitle'),
            content: (
              <BCTypography variant="body2" data-test="replace-document-text">
                {t('report:replaceDocumentConfirmText', {
                  newFileName: pendingReplace.file.name,
                  existingFileName: getDocumentDisplayName(
                    pendingReplace.existing
                  )
                })}
              </BCTypography>
            ),
            primaryButtonText: t('report:replaceDocumentBtn'),
            primaryButtonAction: handleConfirmReplace,
            primaryButtonColor: 'primary',
            secondaryButtonText: t('common:cancelBtn'),
            secondaryButtonAction: handleCancelReplace
          }}
        />
      )}
      {documentPendingDelete && (
        <BCModal
          open={!!documentPendingDelete}
          onClose={handleCancelDelete}
          data={{
            title: t('report:deleteDocumentConfirmTitle'),
            content: (
              <BCTypography variant="body2">
                {t('report:deleteDocumentConfirmText', {
                  fileName: getDocumentDisplayName(documentPendingDelete)
                })}
              </BCTypography>
            ),
            primaryButtonText: t('common:deleteBtn'),
            primaryButtonAction: handleConfirmDelete,
            primaryButtonColor: 'error',
            secondaryButtonText: t('common:cancelBtn'),
            secondaryButtonAction: handleCancelDelete
          }}
        />
      )}
    </Box>
  )
}

export default DocumentTable
