/*
 * LEGACY BACKUP — pre-#4669 Step 3 layout + document validation.
 *
 * This is the original multi-section upload UI (separate supporting-document
 * category picker + a dedicated GHGenius upload) together with the mandatory
 * Technical report / GHGenius upload gating. It was replaced by the simplified
 * single-upload flow in `DocumentsModellingStep.tsx` for #4669.
 *
 * It is retained (unused) so the previous layout and validation can be
 * re-enabled without redevelopment: swap the import in
 * `EditViewCIApplication.tsx` back to this component and re-enable the backend
 * check via `CI_STEP3_REQUIRE_DOCUMENTS` in the CI application service.
 *
 * Do not delete. Kept intentionally out of the active render path.
 */
import { useRef, useState } from 'react'
import type { ChangeEvent } from 'react'
import { useTranslation } from 'react-i18next'
import Box from '@mui/material/Box'
import IconButton from '@mui/material/IconButton'
import InputLabel from '@mui/material/InputLabel'
import Link from '@mui/material/Link'
import MenuItem from '@mui/material/MenuItem'
import Select from '@mui/material/Select'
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
import {
  COMPLIANCE_REPORT_FILE_TYPES,
  MAX_FILE_SIZE_BYTES
} from '@/constants/common'
import {
  useDeleteDocument,
  useDocuments,
  useDownloadDocument,
  useUploadDocument
} from '@/hooks/useDocuments'
import colors from '@/themes/base/colors'
import { validateFile } from '@/utils/fileValidation'
import type {
  CIApplication,
  CIApplicationStep3SavePayload
} from '../ciApplication.types'
import type { DocumentMetadata } from '@/types/documents'

type DocumentsModellingStepLegacyProps = {
  ciApplication?: CIApplication | null
  onSave?: (payload: CIApplicationStep3SavePayload) => Promise<boolean | void>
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

export const DOC_CATEGORY_TECHNICAL_REPORT = 'technical_report'
export const DOC_CATEGORY_GHGENIUS_MODEL = 'ghgenius_model'
export const DOC_CATEGORY_SUPPORTING = 'supporting'

const PARENT_TYPE = 'ci_application'

const formatBytes = (bytes: number | null | undefined) => {
  if (bytes == null) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

const formatDate = (iso: string | null | undefined) =>
  iso ? String(iso).slice(0, 10) : ''

export const DocumentsModellingStepLegacy = ({
  ciApplication,
  onSave,
  onDelete,
  isSaving = false,
  readOnly = false,
  showTitle = true,
  showSaveControls = true
}: DocumentsModellingStepLegacyProps) => {
  const { t } = useTranslation(['common', 'carbonIntensity'])
  const ciApplicationId = ciApplication?.ciApplicationId

  const supportingFileRef = useRef<HTMLInputElement | null>(null)
  const ghgeniusFileRef = useRef<HTMLInputElement | null>(null)

  const [supportingCategory, setSupportingCategory] = useState(
    DOC_CATEGORY_TECHNICAL_REPORT
  )
  const [otherDescription, setOtherDescription] = useState(
    ciApplication?.supportingDocumentOther || ''
  )
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [uploadErrorAlertKey, setUploadErrorAlertKey] = useState(0)
  const [documentPendingDelete, setDocumentPendingDelete] =
    useState<DocumentMetadata | null>(null)
  const showUploadError = (message: string) => {
    setUploadError(message)
    setUploadErrorAlertKey((key) => key + 1)
  }

  const { data: documents = [], isLoading: isLoadingDocs } = useDocuments(
    PARENT_TYPE,
    ciApplicationId
  )
  const { mutateAsync: uploadDoc, isPending: isUploading } = useUploadDocument(
    PARENT_TYPE,
    ciApplicationId
  )
  const { mutateAsync: deleteDoc, isPending: isDeletingDoc } =
    useDeleteDocument(PARENT_TYPE, ciApplicationId)
  const downloadDocument = useDownloadDocument(PARENT_TYPE, ciApplicationId)

  const hasTechnicalReport = documents.some(
    (d) => d.documentCategory === DOC_CATEGORY_TECHNICAL_REPORT
  )
  const hasGHGeniusModel = documents.some(
    (d) => d.documentCategory === DOC_CATEGORY_GHGENIUS_MODEL
  )

  const handleFileChosen = async (
    event: ChangeEvent<HTMLInputElement>,
    category: string
  ) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return

    const result = validateFile(
      file,
      MAX_FILE_SIZE_BYTES,
      COMPLIANCE_REPORT_FILE_TYPES
    )
    if (!result.isValid) {
      showUploadError(
        result.errorMessage || t('carbonIntensity:step3.errors.uploadFailed')
      )
      return
    }
    setUploadError(null)
    try {
      await uploadDoc({ file, documentCategory: category })
    } catch (err) {
      const error = (err ?? {}) as DocumentRequestError
      showUploadError(
        error.response?.data?.detail ||
          error.message ||
          t('carbonIntensity:step3.errors.uploadFailed')
      )
    }
  }

  const handleDelete = async (documentId: number | string) => {
    try {
      await deleteDoc(documentId)
    } catch (err) {
      const error = (err ?? {}) as DocumentRequestError
      showUploadError(
        error.response?.data?.detail ||
          error.message ||
          t('carbonIntensity:step3.errors.deleteFailed')
      )
    }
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

  const canProceed = hasTechnicalReport && hasGHGeniusModel && !readOnly

  const handleSaveAndProceed = async () => {
    setUploadError(null)
    if (!hasTechnicalReport || !hasGHGeniusModel) {
      setUploadError(t('carbonIntensity:step3.errors.missingRequired'))
      return
    }
    await onSave?.({ supportingDocumentOther: otherDescription || null })
  }

  return (
    <Box>
      {showTitle && (
        <BCTypography variant="h6" sx={{ pb: 2, color: colors.primary.main }}>
          {t('carbonIntensity:step3.title')}
        </BCTypography>
      )}

      {/* Uploaded documents list */}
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
        ) : documents.length === 0 ? (
          <BCTypography variant="body2" color="text.secondary">
            {t('carbonIntensity:step3.noDocuments')}
          </BCTypography>
        ) : (
          documents.map((doc) => (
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
              <Link
                component="button"
                type="button"
                underline="hover"
                onClick={() => downloadDocument(doc.documentId, doc.fileName)}
                sx={{
                  minWidth: 0,
                  textAlign: 'left',
                  cursor: 'pointer',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  whiteSpace: 'nowrap'
                }}
                title={doc.fileName}
                data-test="ci-step3-download-doc"
              >
                {doc.fileName}
              </Link>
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
              )}
            </Box>
          ))
        )}
      </BCBox>

      {uploadError && (
        <Box mb={2}>
          <BCAlert key={uploadErrorAlertKey} severity="error" dismissible>
            {uploadError}
          </BCAlert>
        </Box>
      )}

      {/* Supporting documentation */}
      <BCTypography variant="subtitle1" sx={{ fontWeight: 600, mb: 1 }}>
        {t('carbonIntensity:step3.supportingHeader')}
      </BCTypography>

      <Stack direction="row" spacing={2} alignItems="flex-end" sx={{ mb: 1 }}>
        <Box sx={{ minWidth: 340 }}>
          <InputLabel
            htmlFor="ci-step3-supporting-category"
            shrink={false}
            sx={{ pb: 1, color: 'text.primary', position: 'static' }}
          >
            {t('carbonIntensity:step3.documentCategoryLabel')}
          </InputLabel>
          <Select
            id="ci-step3-supporting-category"
            value={supportingCategory}
            onChange={(e) => setSupportingCategory(e.target.value)}
            disabled={readOnly}
            displayEmpty
            fullWidth
            inputProps={{ 'data-test': 'ci-step3-supporting-category' }}
            sx={{ height: 40 }}
          >
            <MenuItem value={DOC_CATEGORY_TECHNICAL_REPORT}>
              {t('carbonIntensity:step3.categoryTechnicalReport')}
            </MenuItem>
            <MenuItem value={DOC_CATEGORY_SUPPORTING}>
              {t('carbonIntensity:step3.categorySupporting')}
            </MenuItem>
          </Select>
        </Box>
        <BCButton
          type="button"
          variant="outlined"
          color="primary"
          size="medium"
          startIcon={<CloudUploadIcon sx={{ fontSize: '1.5rem !important' }} />}
          onClick={() => supportingFileRef.current?.click()}
          disabled={readOnly || isUploading}
          data-test="ci-step3-upload-supporting"
          sx={{ height: 40 }}
        >
          {t('carbonIntensity:step3.uploadSupporting')}
        </BCButton>
        <input
          ref={supportingFileRef}
          type="file"
          accept={COMPLIANCE_REPORT_FILE_TYPES.ACCEPT_STRING}
          hidden
          onChange={(e) => handleFileChosen(e, supportingCategory)}
          data-test="ci-step3-supporting-input"
        />
      </Stack>

      <Box component="ul" sx={{ pl: 3, mb: 2 }}>
        <li>
          <BCTypography variant="body2">
            {t('carbonIntensity:step3.bullets.technicalReport')}
            {!hasTechnicalReport && (
              <BCTypography
                component="span"
                variant="body2"
                color="error"
                sx={{ ml: 1 }}
              >
                {t('carbonIntensity:step3.notUploaded')}
              </BCTypography>
            )}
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

      {/* GHGenius modelling */}
      <BCTypography variant="subtitle1" sx={{ fontWeight: 600, mb: 1 }}>
        {t('carbonIntensity:step3.ghgeniusHeader')}
      </BCTypography>
      <BCTypography variant="body2" sx={{ mb: 2 }}>
        {t('carbonIntensity:step3.ghgeniusIntro')}
      </BCTypography>

      <Stack direction="row" spacing={2} sx={{ mb: 2 }}>
        <BCButton
          type="button"
          variant="outlined"
          color="primary"
          size="medium"
          startIcon={<CloudUploadIcon sx={{ fontSize: '1.5rem !important' }} />}
          onClick={() => ghgeniusFileRef.current?.click()}
          disabled={readOnly || isUploading}
          data-test="ci-step3-upload-ghgenius"
        >
          {t('carbonIntensity:step3.uploadGHGenius')}
        </BCButton>
        <input
          ref={ghgeniusFileRef}
          type="file"
          accept={COMPLIANCE_REPORT_FILE_TYPES.ACCEPT_STRING}
          hidden
          onChange={(e) => handleFileChosen(e, DOC_CATEGORY_GHGENIUS_MODEL)}
          data-test="ci-step3-ghgenius-input"
        />
      </Stack>

      {!hasGHGeniusModel && (
        <BCTypography variant="body2" color="error" sx={{ mb: 2 }}>
          {t('carbonIntensity:step3.ghgeniusRequired')}
        </BCTypography>
      )}

      {showSaveControls && (
        <Stack direction="row" spacing={2} sx={{ mt: 2 }} alignItems="center">
          <BCButton
            type="button"
            variant="contained"
            color="primary"
            onClick={handleSaveAndProceed}
            disabled={!canProceed || isSaving || isUploading}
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

      {documentPendingDelete && (
        <BCModal
          open={!!documentPendingDelete}
          onClose={handleCancelDelete}
          data={{
            title: t('carbonIntensity:step3.deleteDocumentConfirmTitle'),
            content: (
              <BCTypography variant="body2">
                {t('carbonIntensity:step3.deleteDocumentConfirmText', {
                  fileName: documentPendingDelete.fileName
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

DocumentsModellingStepLegacy.displayName = 'DocumentsModellingStepLegacy'
