import BCModal from '@/components/BCModal'
import Box from '@mui/material/Box'
import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import IconButton from '@mui/material/IconButton'
import LinearProgress from '@mui/material/LinearProgress'
import { useTranslation } from 'react-i18next'
import BCTypography from '@/components/BCTypography'
import { styled } from '@mui/system'
import CloudUpload from '@mui/icons-material/CloudUpload'
import { useEffect, useRef, useState } from 'react'
import type { ChangeEvent, DragEvent, ComponentProps } from 'react'
import {
  MAX_FILE_SIZE_BYTES,
  SCHEDULE_IMPORT_FILE_TYPES
} from '@/constants/common'
import { validateFile } from '@/utils/fileValidation'
import BCAlert from '@/components/BCAlert'
import BCBox from '@/components/BCBox'
import { useQueryClient } from '@tanstack/react-query'
import { invalidateComplianceReportRelatedQueries } from '@/hooks/reportQueryInvalidation'

interface ImportJobStatus {
  progress: number
  status: string
  created?: number
  skipped?: number
  rejected?: number
  errors?: string[]
}

export interface ImportJobResult extends ImportJobStatus {
  jobId: string | number
}

interface ImportVariables {
  file: File
  isOverwrite: boolean
}

export interface ImportHookOptions {
  onSuccess: (data: unknown) => void
  onError: (error: Error) => void
}

interface ImportDialogProps {
  open: boolean
  close: () => void
  complianceReportId?: number | string | null
  isOverwrite: boolean
  importHook: (
    id: number | string | null | undefined,
    options: ImportHookOptions
  ) => {
    mutate: (variables: ImportVariables) => void
  }
  getJobStatusHook: (jobId: string | number | null) => {
    data?: ImportJobStatus
    refetch: () => Promise<unknown>
  }
  onComplete?: (result: ImportJobResult) => void
  invalidateComplianceReportOnComplete?: boolean
  title?: string
  importedLabel?: string
  skippedLabel?: string
}

function LinearProgressWithLabel(
  props: ComponentProps<typeof LinearProgress> & { value: number }
) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center' }}>
      <Box sx={{ width: '100%', mr: 1 }}>
        <LinearProgress variant="determinate" {...props} />
      </Box>
      <Box sx={{ minWidth: 35 }}>
        <BCTypography variant="body2">{`${Math.round(props.value)}%`}</BCTypography>
      </Box>
    </Box>
  )
}

const StyledCard = styled(Card)(() => ({
  width: '100%',
  textAlign: 'center',
  border: '1px solid #ccc',
  boxShadow: 'none',
  padding: '20px',
  boxSizing: 'border-box',
  transition: 'all 0.3s ease'
}))

const DragDropCard = styled(StyledCard)(({ theme }) => ({
  border: '1px dashed #ccc',
  cursor: 'pointer',
  backgroundColor: 'transparent',
  '&:hover': {
    backgroundColor: theme.palette.action.hover
  }
}))

const DIALOG_STATES = {
  SELECT_FILE: 'SELECT_FILE',
  UPLOADING: 'UPLOADING',
  COMPLETED: 'COMPLETED'
}

/**
 * Generic ImportDialog component.
 *
 * Props:
 * - open: Boolean, whether the dialog is open.
 * - close: Function, to call when closing the dialog.
 * - complianceReportId: The report id used for the import.
 * - isOverwrite: Boolean, whether the import mode is “overwrite.”
 * - importHook: A hook that returns the import mutation (e.g. useImportAllocationAgreement or useImportFinalSupplyEquipment).
 * - getJobStatusHook: A hook to check the import job status.
 * - onComplete: Callback invoked when the background import job finishes successfully.
 * - invalidateComplianceReportOnComplete: Boolean, whether to refresh compliance report caches on successful completion.
 * - title: Optional string to override the default dialog title.
 */
function ImportDialog({
  open,
  close,
  complianceReportId,
  isOverwrite,
  importHook,
  getJobStatusHook,
  onComplete,
  invalidateComplianceReportOnComplete = false,
  title: titleProp,
  importedLabel: importedLabelProp,
  skippedLabel: skippedLabelProp
}: ImportDialogProps) {
  const { t } = useTranslation(['common'])
  const queryClient = useQueryClient()
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const [uploadedFile, setUploadedFile] = useState<{
    documentId: number
    fileName: string
    fileSize: number
  } | null>(null)
  const [dialogState, setDialogState] = useState(DIALOG_STATES.SELECT_FILE)

  // Upload progress and status
  const [uploadProgress, setUploadProgress] = useState(0)
  const [uploadStatus, setUploadStatus] = useState(
    t(`common:importExport.import.dialog.uploadStatusStarting`)
  )
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [errorMsgs, setErrorMsgs] = useState<string[] | undefined>([])

  // Job tracking
  const [jobID, setJobID] = useState<string | number | null>(null)
  const [intervalID, setIntervalID] = useState<ReturnType<
    typeof setInterval
  > | null>(null)

  // Imported/Skipped/Rejected counts
  const [createdCount, setCreatedCount] = useState<number | undefined>(0)
  const [skippedCount, setSkippedCount] = useState(0)
  const [rejectedCount, setRejectedCount] = useState<number | undefined>(0)

  const { mutate: importFile } = importHook(complianceReportId, {
    onSuccess: (data) => {
      const result = data as {
        data?: { jobId?: string | number }
        jobId?: string | number
      } | null
      const jobId = result?.data?.jobId ?? result?.jobId

      if (jobId) {
        setJobID(jobId)
      } else {
        setDialogState(DIALOG_STATES.COMPLETED)
        setErrorMsg(
          t(`common:importExport.import.dialog.fileError.uploadFailed`)
        )
      }
    },
    onError: (error) => {
      setDialogState(DIALOG_STATES.COMPLETED)
      const response =
        'response' in error &&
        error.response &&
        typeof error.response === 'object'
          ? error.response
          : undefined
      if (response && 'status' in response && response.status === 422) {
        setUploadedFile(null)
        setErrorMsg(
          t(`common:importExport.import.dialog.fileError.virusDetected`)
        )
      } else if (response && 'status' in response && response.status === 400) {
        // Backend validation errors (MIME type, file size, etc.)
        const response =
          'response' in error &&
          error.response &&
          typeof error.response === 'object'
            ? error.response
            : undefined
        const data = response && 'data' in response ? response.data : undefined
        const detail =
          data && typeof data === 'object' && 'detail' in data
            ? data.detail
            : undefined
        const backendMessage = typeof detail === 'string' ? detail : undefined
        setErrorMsg(
          backendMessage ||
            t(`common:importExport.import.dialog.fileError.uploadFailed`)
        )
      } else {
        setErrorMsg(
          t(`common:importExport.import.dialog.fileError.uploadFailed`)
        )
      }
    }
  })

  const { data, refetch } = getJobStatusHook(jobID)

  useEffect(() => {
    let intervalId: ReturnType<typeof setInterval> | undefined
    if (jobID && open) {
      intervalId = setInterval(async () => {
        try {
          await refetch()
          if (data) {
            setUploadProgress(data.progress)
            setUploadStatus(data.status)
            setCreatedCount(data.created)
            setSkippedCount(data.skipped ?? 0)
            setRejectedCount(data.rejected)
            if (data.progress >= 100) {
              if (data.status === 'Import process completed.') {
                if (invalidateComplianceReportOnComplete) {
                  invalidateComplianceReportRelatedQueries(
                    queryClient,
                    complianceReportId
                  )
                }
                onComplete?.({
                  ...data,
                  jobId: jobID
                })
              }
              setDialogState(DIALOG_STATES.COMPLETED)
              setErrorMsgs(data.errors)
              clearInterval(intervalId)
              setIntervalID(null)
              setJobID(null)
            }
          }
        } catch {
          clearInterval(intervalId)
          setIntervalID(null)
        }
      }, 300)
      setIntervalID(intervalId)
    }

    // Clean up the interval on unmount or if jobID/open changes
    return () => {
      if (intervalId) {
        clearInterval(intervalId)
        setIntervalID(null)
      }
    }
  }, [
    jobID,
    data,
    refetch,
    open,
    onComplete,
    queryClient,
    complianceReportId,
    invalidateComplianceReportOnComplete
  ])

  const preventBrowserDefaults = (e: DragEvent<HTMLElement>) => {
    e.preventDefault()
    e.stopPropagation()
  }

  const handleClose = () => {
    setErrorMsg(null)
    setUploadedFile(null)
    setDialogState(DIALOG_STATES.SELECT_FILE)
    setUploadProgress(0)
    setJobID(null)
    setCreatedCount(0)
    setSkippedCount(0)
    setRejectedCount(0)
    setErrorMsgs([])
    setUploadStatus(t(`common:importExport.import.dialog.uploadStatusStarting`))

    if (intervalID) {
      clearInterval(intervalID)
      setIntervalID(null)
    }

    close()
  }

  const handleDrop = (e: DragEvent<HTMLElement>) => {
    preventBrowserDefaults(e)
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFileUpload(e.dataTransfer.files[0])
      e.dataTransfer.clearData()
    }
  }

  const handleCardClick = () => {
    if (fileInputRef.current) {
      fileInputRef.current.click()
    }
  }

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const fileList = e.target.files
    if (fileList && fileList.length > 0) {
      handleFileUpload(fileList[0])
    }
  }

  const startImport = (file: File) => {
    setDialogState(DIALOG_STATES.UPLOADING)
    setUploadProgress(0)
    importFile({ file, isOverwrite })
  }

  const handleFileUpload = (file: File | undefined) => {
    setErrorMsg(null)
    if (!file) return

    // Validate file type and size
    const validation = validateFile(
      file,
      MAX_FILE_SIZE_BYTES,
      SCHEDULE_IMPORT_FILE_TYPES
    )
    if (!validation.isValid) {
      setUploadedFile(null)
      setErrorMsg(
        `Upload failed for "${file.name}": ${validation.errorMessage}`
      )
      return
    }

    if (file.size > MAX_FILE_SIZE_BYTES) {
      setUploadedFile(null)
      setErrorMsg(t(`common:importExport.import.dialog.fileError.tooLarge`))
      return
    }

    setUploadedFile({
      documentId: Date.now(),
      fileName: file.name,
      fileSize: file.size
    })
    startImport(file)
  }

  const renderUploadStatus = () => {
    switch (dialogState) {
      case DIALOG_STATES.SELECT_FILE:
        return (
          <DragDropCard
            onClick={handleCardClick}
            onDragEnter={preventBrowserDefaults}
            onDragLeave={preventBrowserDefaults}
            onDragOver={preventBrowserDefaults}
            onDrop={handleDrop}
          >
            <CardContent>
              <IconButton aria-label="upload" size="medium">
                <CloudUpload style={{ fontSize: '40px', color: '#999' }} />
              </IconButton>
              <BCTypography variant="body2">
                {t(`common:importExport.import.dialog.selectorText`)}
              </BCTypography>
            </CardContent>
          </DragDropCard>
        )

      case DIALOG_STATES.UPLOADING:
        return (
          <StyledCard>
            <CardContent>
              <BCTypography variant="body2">{uploadStatus}</BCTypography>
              <LinearProgressWithLabel value={uploadProgress} />
              <Box>
                <BCTypography variant="body2">
                  {importedLabelProp ??
                    t(
                      `common:importExport.import.dialog.uploadStatus.imported`
                    )}{' '}
                  <BCTypography color="success" component="span">
                    {createdCount}
                  </BCTypography>
                </BCTypography>
                {(skippedLabelProp || skippedCount > 0) && (
                  <BCTypography variant="body2">
                    {skippedLabelProp ??
                      t(
                        `common:importExport.import.dialog.uploadStatus.skipped`
                      )}{' '}
                    <BCTypography color="warning" component="span">
                      {skippedCount}
                    </BCTypography>
                  </BCTypography>
                )}
                <BCTypography variant="body2">
                  {t(`common:importExport.import.dialog.uploadStatus.rejected`)}{' '}
                  <BCTypography color="error" component="span">
                    {rejectedCount}
                  </BCTypography>
                </BCTypography>
              </Box>
            </CardContent>
          </StyledCard>
        )

      case DIALOG_STATES.COMPLETED:
      default:
        return (
          <StyledCard>
            <CardContent>
              {uploadedFile ? (
                <>
                  <BCTypography variant="body1">
                    {t(`common:importExport.import.dialog.completed.success`, {
                      fileName: uploadedFile.fileName
                    })}
                  </BCTypography>
                  <Box
                    sx={{
                      display: 'flex',
                      justifyContent: 'center',
                      flexWrap: 'wrap',
                      gap: 2
                    }}
                  >
                    <Box sx={{ display: 'flex' }}>
                      <BCTypography variant="body2">
                        {importedLabelProp ??
                          t(
                            `common:importExport.import.dialog.uploadStatus.imported`
                          )}
                        &nbsp;
                      </BCTypography>
                      <BCTypography variant="body2" color="success">
                        {createdCount}
                      </BCTypography>
                    </Box>
                    {(skippedLabelProp || skippedCount > 0) && (
                      <Box sx={{ display: 'flex' }}>
                        <BCTypography variant="body2">
                          {skippedLabelProp ??
                            t(
                              `common:importExport.import.dialog.uploadStatus.skipped`
                            )}
                          &nbsp;
                        </BCTypography>
                        <BCTypography variant="body2" color="warning">
                          {skippedCount}
                        </BCTypography>
                      </Box>
                    )}
                    <Box sx={{ display: 'flex' }}>
                      <BCTypography variant="body2">
                        {t(
                          `common:importExport.import.dialog.uploadStatus.rejected`
                        )}
                        &nbsp;
                      </BCTypography>
                      <BCTypography variant="body2" color="error">
                        {rejectedCount}
                      </BCTypography>
                    </Box>
                  </Box>
                </>
              ) : (
                <BCTypography color="error" variant="h4">
                  {t(`common:importExport.import.dialog.completed.failure`)}
                </BCTypography>
              )}
            </CardContent>
          </StyledCard>
        )
    }
  }

  return (
    <BCModal
      onClose={handleClose}
      open={open}
      data={{
        title:
          titleProp ??
          t(`common:importExport.import.dialog.title`, {
            mode: isOverwrite
              ? t(`common:importExport.import.dialog.uploadMode.overwrite`)
              : t(`common:importExport.import.dialog.uploadMode.append`)
          }),
        secondaryButtonAction: handleClose,
        secondaryButtonText:
          dialogState === DIALOG_STATES.COMPLETED
            ? t(`common:importExport.import.dialog.buttons.close`)
            : t(`common:importExport.import.dialog.buttons.cancel`),
        content: (
          <Box
            sx={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center'
            }}
          >
            <BCTypography variant="body2" sx={{ mt: 1 }}>
              {t(`common:importExport.import.dialog.header`)}
            </BCTypography>

            {/* Hidden file input for manual file selection */}
            <input
              id="file"
              type="file"
              data-test="file-input"
              ref={fileInputRef}
              style={{ display: 'none' }}
              onChange={handleFileChange}
              accept={SCHEDULE_IMPORT_FILE_TYPES.ACCEPT_STRING}
            />

            {/* Render UI based on current dialog state */}
            {renderUploadStatus()}

            {/* Errors from the job (e.g. row-level rejects) */}
            {!!errorMsgs?.length && (
              <BCBox sx={{ width: '100%', ml: 2 }}>
                <BCTypography color="error" variant="body1">
                  {t(`common:importExport.import.dialog.uploadStatus.rejected`)}
                </BCTypography>
                {errorMsgs?.map((msg, idx) => (
                  <BCTypography key={idx} variant="body2">
                    {msg}
                  </BCTypography>
                ))}
              </BCBox>
            )}

            {!!errorMsg && (
              <BCAlert sx={{ mt: 1, width: '100%' }} severity="error">
                {errorMsg}
              </BCAlert>
            )}
          </Box>
        )
      }}
    />
  )
}

export default ImportDialog
