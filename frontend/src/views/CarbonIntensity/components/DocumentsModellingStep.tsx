import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import Box from '@mui/material/Box'
import IconButton from '@mui/material/IconButton'
import Link from '@mui/material/Link'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Tooltip from '@mui/material/Tooltip'
import CloudUploadIcon from '@mui/icons-material/CloudUpload'
import DeleteIcon from '@mui/icons-material/Delete'

import BCAlert from '@/components/BCAlert'
import BCButton from '@/components/BCButton'
import BCBox from '@/components/BCBox'
import BCModal from '@/components/BCModal'
import BCTypography from '@/components/BCTypography'
import DocumentUploadDialog from '@/components/Documents/DocumentUploadDialog'
import DocumentPreviewButton from '@/components/Documents/DocumentPreviewButton'
import RenameableFileName from '@/components/Documents/RenameableFileName'
import DocumentScanStatus from '@/components/Documents/DocumentScanStatus'
import {
  useDeleteDocument,
  useDocuments,
  useDownloadDocument,
  useUpdateDocument
} from '@/hooks/useDocuments'
import colors from '@/themes/base/colors'
import { isDocumentRenameEnabled } from '@/constants/common'
import { getDocumentDisplayName, isDocumentLocked } from '@/utils/documents'
import type { DocumentMetadata } from '@/types/documents'
import type {
  CIApplication,
  CIApplicationStep3SavePayload
} from '../ciApplication.types'
import './documentCategories'

type DocumentsModellingStepProps = {
  ciApplication?: CIApplication | null
  onSave?: (
    payload: CIApplicationStep3SavePayload
  ) => unknown | Promise<unknown>
  onDelete?: (() => void) | null
  isSaving?: boolean
  readOnly?: boolean
  showTitle?: boolean
  showSaveControls?: boolean
}

type DocumentRequestError = {
  message?: string
  response?: { data?: { detail?: string } }
}

const PARENT_TYPE = 'ci_application'

const formatBytes = (bytes: number | null | undefined) => {
  if (bytes == null) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

const formatDate = (iso: string | null | undefined) =>
  iso ? String(iso).slice(0, 10) : ''

export const DocumentsModellingStep = ({
  ciApplication,
  onSave,
  onDelete,
  isSaving = false,
  readOnly = false,
  showTitle = true,
  showSaveControls = true
}: DocumentsModellingStepProps) => {
  const { t } = useTranslation(['common', 'carbonIntensity'])
  const ciApplicationId = ciApplication?.ciApplicationId

  const [otherDescription, setOtherDescription] = useState(
    ciApplication?.supportingDocumentOther || ''
  )
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [uploadDialogOpen, setUploadDialogOpen] = useState(false)
  const [documentPendingDelete, setDocumentPendingDelete] =
    useState<DocumentMetadata | null>(null)

  const { data: documents = [], isLoading: isLoadingDocs } = useDocuments(
    PARENT_TYPE,
    ciApplicationId
  )
  const { mutateAsync: deleteDoc, isPending: isDeletingDoc } =
    useDeleteDocument(PARENT_TYPE, ciApplicationId)
  const { mutateAsync: updateDoc } = useUpdateDocument(
    PARENT_TYPE,
    ciApplicationId
  )
  const downloadDocument = useDownloadDocument(PARENT_TYPE, ciApplicationId)
  const renameEnabled = isDocumentRenameEnabled(PARENT_TYPE)

  const hasDocuments = documents.length > 0

  const handleDelete = async (documentId: DocumentMetadata['documentId']) => {
    try {
      await deleteDoc(documentId)
    } catch (err) {
      const error = err as DocumentRequestError
      setUploadError(
        error?.response?.data?.detail ||
          error?.message ||
          t('carbonIntensity:step3.errors.deleteFailed')
      )
    }
  }

  const handleRename = async (
    documentId: DocumentMetadata['documentId'],
    newDisplayName: string
  ) => {
    await updateDoc({
      documentID: documentId,
      data: { displayName: newDisplayName }
    })
  }

  const handleDeleteClick = (document: DocumentMetadata) => {
    setDocumentPendingDelete(document)
  }

  const handleCancelDelete = () => {
    setDocumentPendingDelete(null)
  }

  const handleConfirmDelete = async () => {
    if (!documentPendingDelete) return

    await handleDelete(documentPendingDelete.documentId)
    setDocumentPendingDelete(null)
  }

  // Required-upload validation is intentionally disabled for the simplified
  // flow (#4669). The previous mandatory Technical report / GHGenius checks use the
  // backend CI_STEP3_REQUIRE_DOCUMENTS flag. Proceeding is always allowed here.
  const canProceed = !readOnly

  const handleSaveAndProceed = async () => {
    setUploadError(null)
    await onSave?.({ supportingDocumentOther: otherDescription || null })
  }

  return (
    <Box>
      {showTitle && (
        <BCTypography variant="h6" sx={{ pb: 2, color: colors.primary.main }}>
          {t('carbonIntensity:step3.title')}
        </BCTypography>
      )}

      {/* Uploaded documents — hidden until at least one document exists (#4669) */}
      {hasDocuments && (
        <BCBox
          sx={{
            border: 1,
            borderColor: 'divider',
            borderRadius: 1,
            p: 2,
            mb: 3,
            maxHeight: 240,
            overflowY: 'auto'
          }}
          data-test="ci-step3-uploaded-list"
        >
          <BCTypography variant="subtitle1" sx={{ fontWeight: 600, mb: 1 }}>
            {t('carbonIntensity:step3.uploadedHeader')}
          </BCTypography>
          {isLoadingDocs ? (
            <BCTypography variant="body2" color="text.secondary">
              {t('common:loading')}
            </BCTypography>
          ) : (
            documents.map((doc) => {
              const displayName = getDocumentDisplayName(doc)!
              return (
                <Box
                  key={doc.documentId}
                  sx={{
                    display: 'grid',
                    gridTemplateColumns: '2fr 1fr 1fr 1fr auto',
                    alignItems: 'center',
                    py: 0.5,
                    gap: 2
                  }}
                  data-test="ci-step3-uploaded-row"
                >
                  <Box sx={{ minWidth: 0 }}>
                    <RenameableFileName
                      displayName={displayName}
                      canRename={renameEnabled && !readOnly}
                      onRename={(newName) =>
                        handleRename(doc.documentId, newName)
                      }
                      renderName={(name) => (
                        <Link
                          component="button"
                          type="button"
                          underline="hover"
                          // Locked until an administrator approves the macros
                          disabled={isDocumentLocked(doc)}
                          onClick={() => downloadDocument(doc.documentId, name)}
                          sx={{
                            minWidth: 0,
                            textAlign: 'left',
                            cursor: 'pointer',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis',
                            whiteSpace: 'nowrap',
                            '&:disabled': {
                              cursor: 'default',
                              color: 'text.primary',
                              textDecoration: 'none'
                            }
                          }}
                          title={name}
                          data-test="ci-step3-download-doc"
                        >
                          {name}
                        </Link>
                      )}
                    />
                    <DocumentScanStatus
                      document={doc}
                      parentType={PARENT_TYPE}
                      parentID={ciApplicationId!}
                    />
                  </Box>
                  <BCTypography variant="body2">
                    {formatBytes(doc.fileSize)}
                  </BCTypography>
                  <BCTypography variant="body2">
                    {doc.createUser || ''}
                  </BCTypography>
                  <BCTypography variant="body2">
                    {formatDate(doc.createDate)}
                  </BCTypography>
                  {!readOnly && (
                    <Box sx={{ display: 'flex', alignItems: 'center' }}>
                      <DocumentPreviewButton
                        parentType={PARENT_TYPE}
                        parentID={ciApplicationId!}
                        document={doc}
                      />
                      <Tooltip title={t('common:deleteBtn')}>
                        <span>
                          <IconButton
                            aria-label="delete document"
                            size="small"
                            onClick={() => handleDeleteClick(doc)}
                            disabled={isDeletingDoc}
                            data-test="ci-step3-delete-doc"
                          >
                            <DeleteIcon fontSize="small" color="error" />
                          </IconButton>
                        </span>
                      </Tooltip>
                    </Box>
                  )}
                  {readOnly && (
                    <DocumentPreviewButton
                      parentType={PARENT_TYPE}
                      parentID={ciApplicationId!}
                      document={doc}
                    />
                  )}
                </Box>
              )
            })
          )}
        </BCBox>
      )}

      {uploadError && (
        <Box mb={2}>
          <BCAlert
            severity="error"
            {...{ onClose: () => setUploadError(null) }}
          >
            {uploadError}
          </BCAlert>
        </Box>
      )}

      {/* Upload via the shared document upload modal (#4740). Opening the
          modal shows the common drag-and-drop component (with the allowed file
          types and multi-file selection) rather than immediately opening the
          OS file browser. */}
      <Stack direction="row" spacing={2} sx={{ mb: 2 }}>
        <BCButton
          type="button"
          variant="outlined"
          color="primary"
          size="medium"
          startIcon={<CloudUploadIcon sx={{ fontSize: '1.5rem !important' }} />}
          onClick={() => setUploadDialogOpen(true)}
          disabled={readOnly}
          data-test="ci-step3-upload-supporting"
        >
          {t('carbonIntensity:step3.uploadSupporting')}
        </BCButton>
      </Stack>

      {/* Guidance on what to include — informational only, not enforced (#4669) */}
      <Box component="ul" sx={{ pl: 3, mb: 2 }} data-test="ci-step3-guidance">
        <li>
          <BCTypography variant="body2">
            {t('carbonIntensity:step3.bullets.technicalReport')}
          </BCTypography>
        </li>
        <li>
          <BCTypography variant="body2">
            {t('carbonIntensity:step3.bullets.ghgeniusTemplate')}
          </BCTypography>
        </li>
        <li>
          <BCTypography variant="body2">
            {t('carbonIntensity:step3.bullets.notification')}
          </BCTypography>
        </li>
        <li>
          <BCTypography variant="body2">
            {t('carbonIntensity:step3.bullets.other')}
          </BCTypography>
        </li>
      </Box>

      <TextField
        fullWidth
        value={otherDescription}
        onChange={(e) => setOtherDescription(e.target.value)}
        disabled={readOnly}
        placeholder={t('carbonIntensity:step3.otherPlaceholder')}
        inputProps={{
          'data-test': 'ci-step3-other-description',
          maxLength: 1000
        }}
        sx={{ mb: 4 }}
      />

      {/* Delete sits far right, away from the primary action (#4770). */}
      {showSaveControls && (
        <Stack
          direction="row"
          spacing={2}
          sx={{ mt: 2 }}
          alignItems="center"
          justifyContent="space-between"
        >
          <BCButton
            type="button"
            variant="contained"
            color="primary"
            onClick={handleSaveAndProceed}
            disabled={!canProceed || isSaving}
            data-test="ci-step3-save-btn"
          >
            {t('carbonIntensity:step3.saveAndProceed')}
          </BCButton>
          {ciApplicationId && onDelete && (
            <BCButton
              type="button"
              variant="outlined"
              color="error"
              onClick={onDelete}
              disabled={readOnly || isSaving}
              data-test="ci-step3-delete-btn"
            >
              {t('carbonIntensity:step1.deleteDraft')}
            </BCButton>
          )}
        </Stack>
      )}

      {ciApplicationId && (
        <DocumentUploadDialog
          open={uploadDialogOpen}
          close={() => setUploadDialogOpen(false)}
          parentType={PARENT_TYPE}
          parentID={ciApplicationId!}
        />
      )}

      {documentPendingDelete && (
        <BCModal
          open={!!documentPendingDelete}
          onClose={handleCancelDelete}
          data={{
            title: t('carbonIntensity:step3.deleteDocumentConfirmTitle'),
            content: (
              <BCTypography variant="body2">
                {t('carbonIntensity:step3.deleteDocumentConfirmText', {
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

DocumentsModellingStep.displayName = 'DocumentsModellingStep'
