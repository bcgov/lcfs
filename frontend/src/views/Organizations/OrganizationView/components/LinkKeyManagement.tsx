import { useState, useEffect, useCallback, useMemo, useRef } from 'react'
import FormControl from '@mui/material/FormControl'
import Select from '@mui/material/Select'
import MenuItem from '@mui/material/MenuItem'
import IconButton from '@mui/material/IconButton'
import Dialog from '@mui/material/Dialog'
import DialogActions from '@mui/material/DialogActions'
import DialogContent from '@mui/material/DialogContent'
import DialogContentText from '@mui/material/DialogContentText'
import DialogTitle from '@mui/material/DialogTitle'
import Box from '@mui/material/Box'
import Skeleton from '@mui/material/Skeleton'
import ContentCopy from '@mui/icons-material/ContentCopy'
import Refresh from '@mui/icons-material/Refresh'
import AddCircleOutline from '@mui/icons-material/AddCircleOutline'
import WarningIcon from '@mui/icons-material/Warning'

import BCBox from '@/components/BCBox'
import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import BCAlert from '@/components/BCAlert'
import { useTranslation } from 'react-i18next'
import {
  useAvailableFormTypes,
  useOrganizationLinkKeys,
  useGenerateLinkKey,
  useRegenerateLinkKey
} from '@/hooks/useOrganization'
import { copyToClipboard } from '@/utils/clipboard'
import { ROW_LABEL_WIDTH, fieldLabelSx } from './fieldLayout'
import {
  normalizeFormId,
  normalizeKeyData,
  generateFormLink,
  hasExistingKey as hasExistingKeyService,
  getExistingKey as getExistingKeyService,
  updateCacheEntry,
  removeCacheEntry,
  buildCacheFromLinkKeys
} from './linkKeyUtils'
import type { OrganizationData } from '@/hooks/useOrganization'
import type { LinkKeyApiData, LinkKeyCache, LinkKeyData } from './linkKeyUtils'
import type { AlertSeverity } from '@/components/BCAlert/BCAlertRoot'

type AvailableFormsResponse = {
  forms?: Record<string, { name: string; slug: string }>
}
type LinkKeysResponse = {
  linkKeys?: LinkKeyApiData[]
  link_keys?: LinkKeyApiData[]
}
type LinkKeyResponse = { data?: LinkKeyApiData } & LinkKeyApiData
type LinkKeyAlert = {
  show: boolean
  message: string
  severity: AlertSeverity
  key: number
}
type LinkKeyFormId = string | number | null | undefined

const getErrorMessage = (error: unknown): string => {
  if (typeof error === 'object' && error !== null && 'response' in error) {
    const response = error.response
    if (
      typeof response === 'object' &&
      response !== null &&
      'data' in response
    ) {
      const data = response.data
      if (
        typeof data === 'object' &&
        data !== null &&
        'detail' in data &&
        typeof data.detail === 'string'
      ) {
        return data.detail
      }
    }
  }
  if (error instanceof Error) return error.message
  return 'Unknown error'
}

const hasForms = (value: unknown): value is AvailableFormsResponse =>
  typeof value === 'object' && value !== null && 'forms' in value

const hasLinkKeys = (value: unknown): value is LinkKeysResponse =>
  typeof value === 'object' &&
  value !== null &&
  ('linkKeys' in value || 'link_keys' in value)

const isLinkKeyResponse = (value: unknown): value is LinkKeyResponse =>
  typeof value === 'object' && value !== null

// Constants
const ALERT_DISPLAY_DURATION = 5000
const CLIPBOARD_FALLBACK_DELAY = 100

const ALERT_TYPES = {
  SUCCESS: 'success',
  ERROR: 'error',
  INFO: 'info'
} as const

type LinkKeyManagementProps = {
  orgID?: string | number
  orgData?: OrganizationData
}

export const LinkKeyManagement = ({ orgID }: LinkKeyManagementProps) => {
  const { t } = useTranslation(['common', 'org'])

  // State management
  const [selectedFormId, setSelectedFormId] = useState('')
  const [showRegenerateDialog, setShowRegenerateDialog] = useState(false)
  const [alert, setAlert] = useState<LinkKeyAlert>({
    show: false,
    message: '',
    severity: ALERT_TYPES.SUCCESS,
    key: 0
  })
  const [isRegenerating, setIsRegenerating] = useState(false)
  const [linkKeyCache, setLinkKeyCache] = useState<LinkKeyCache>({})

  // Ref to track current alert timeout
  const alertTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // API hooks
  const {
    data: formTypes,
    isLoading: loadingFormTypes,
    error: formTypesError
  } = useAvailableFormTypes(orgID)

  const {
    data: linkKeysData,
    isLoading: loadingLinkKeys,
    error: linkKeysError,
    refetch
  } = useOrganizationLinkKeys(orgID)

  // Computed values
  const availableForms = useMemo(() => {
    if (!hasForms(formTypes) || !formTypes.forms) return []
    return Object.entries(formTypes.forms).map(([id, form]) => ({
      id,
      name: form.name,
      slug: form.slug
    }))
  }, [formTypes])

  const normalizedLinkKeys = useMemo(() => {
    const keys = hasLinkKeys(linkKeysData)
      ? (linkKeysData.linkKeys ?? linkKeysData.link_keys ?? [])
      : []
    return keys.map(normalizeKeyData)
  }, [linkKeysData])

  const selectedForm = useMemo(() => {
    return availableForms.find((form) => form.id === selectedFormId)
  }, [availableForms, selectedFormId])

  // Alert management
  const showAlert = useCallback(
    (message: string, severity: AlertSeverity = ALERT_TYPES.SUCCESS) => {
      // Clear any existing timeout to ignore previous alert
      if (alertTimeoutRef.current) {
        clearTimeout(alertTimeoutRef.current)
        alertTimeoutRef.current = null
      }

      // Show new alert immediately
      setAlert((prev) => ({
        show: true,
        message,
        severity,
        key: prev.key + 1
      }))

      // Set timeout for success alerts only
      if (severity === ALERT_TYPES.SUCCESS) {
        alertTimeoutRef.current = setTimeout(() => {
          setAlert((prev) => ({ ...prev, show: false }))
          alertTimeoutRef.current = null
        }, ALERT_DISPLAY_DURATION)
      }
    },
    []
  )

  // Cleanup timeout on unmount
  useEffect(() => {
    return () => {
      if (alertTimeoutRef.current) {
        clearTimeout(alertTimeoutRef.current)
      }
    }
  }, [])

  // Key management utilities
  const hasExistingKey = useCallback(
    (formId: LinkKeyFormId) =>
      hasExistingKeyService(normalizedLinkKeys, linkKeyCache, formId),
    [linkKeyCache, normalizedLinkKeys]
  )

  const getExistingKey = useCallback(
    (formId: LinkKeyFormId) =>
      getExistingKeyService(normalizedLinkKeys, linkKeyCache, formId),
    [linkKeyCache, normalizedLinkKeys]
  )

  // Cache management
  const updateCache = useCallback(
    (formId: LinkKeyFormId, keyData: LinkKeyData) => {
      setLinkKeyCache((prev) => updateCacheEntry(prev, formId, keyData))
    },
    []
  )

  const clearCacheEntry = useCallback((formId: LinkKeyFormId) => {
    setLinkKeyCache((prev) => removeCacheEntry(prev, formId))
  }, [])

  // Clipboard operations
  const handleCopyToClipboard = useCallback(
    async (link: string, formName?: string) => {
      try {
        const success = await copyToClipboard(link)

        if (success) {
          showAlert(
            t('org:linkKeyManagement.linkSuccessfullyCopied', { formName })
          )
          return true
        }
        throw new Error('Clipboard operation failed')
      } catch (error) {
        console.error('Copy to clipboard failed:', error)
        showAlert(
          t('org:linkKeyManagement.failedToCopyLink'),
          ALERT_TYPES.ERROR
        )
        return false
      }
    },
    [showAlert, t]
  )

  // Event handlers
  const handleRegenerate = useCallback(() => {
    setShowRegenerateDialog(true)
  }, [])

  // Mutation success handlers
  const handleGenerateSuccess = useCallback(
    async (data: unknown) => {
      const responseData = isLinkKeyResponse(data) ? (data.data ?? data) : {}
      const normalizedData = normalizeKeyData(responseData)
      const formName = selectedForm?.name ?? 'Unknown Form'

      await refetch()

      if (normalizedData.formSlug && normalizedData.linkKey) {
        updateCache(selectedFormId, normalizedData)

        const link = generateFormLink(
          normalizedData.formSlug,
          normalizedData.linkKey
        )
        const copySuccess = await handleCopyToClipboard(link, formName)

        if (!copySuccess) {
          showAlert(t('org:linkKeyManagement.linkKeyGenerated', { formName }))
        }
      } else {
        showAlert(t('org:linkKeyManagement.linkKeyGenerated', { formName }))
      }
    },
    [
      selectedForm,
      selectedFormId,
      refetch,
      updateCache,
      handleCopyToClipboard,
      showAlert,
      t
    ]
  )

  const handleGenerateError = useCallback(
    (error: unknown) => {
      const errorMessage = getErrorMessage(error)

      if (errorMessage.includes('already exists')) {
        setTimeout(async () => {
          await refetch()
          const existingKey = getExistingKey(selectedFormId)

          if (existingKey?.formSlug && existingKey?.linkKey && selectedForm) {
            const link = generateFormLink(
              existingKey.formSlug,
              existingKey.linkKey
            )
            await handleCopyToClipboard(link, selectedForm.name)
          } else {
            showAlert(
              t('org:linkKeyManagement.keyExistsButNotRetrieved'),
              ALERT_TYPES.ERROR
            )
          }
        }, CLIPBOARD_FALLBACK_DELAY)
      } else {
        showAlert(
          t('org:linkKeyManagement.errorGeneratingLinkKey', { errorMessage }),
          ALERT_TYPES.ERROR
        )
      }
    },
    [
      refetch,
      getExistingKey,
      selectedFormId,
      selectedForm,
      handleCopyToClipboard,
      showAlert,
      t
    ]
  )

  const handleRegenerateSuccess = useCallback(async () => {
    const formName = selectedForm?.name ?? 'Unknown Form'

    clearCacheEntry(selectedFormId)
    await refetch()

    showAlert(
      t('org:linkKeyManagement.linkSuccessfullyRefreshed', { formName })
    )
    setIsRegenerating(false)
  }, [selectedForm, selectedFormId, clearCacheEntry, refetch, showAlert, t])

  const handleRegenerateError = useCallback(
    (error: unknown) => {
      const errorMessage = getErrorMessage(error)

      showAlert(
        t('org:linkKeyManagement.errorRegeneratingLinkKey', { errorMessage }),
        ALERT_TYPES.ERROR
      )
      setIsRegenerating(false)
    },
    [showAlert, t]
  )

  // Mutation hooks
  const generateMutation = useGenerateLinkKey(orgID, {
    onSuccess: handleGenerateSuccess,
    onError: handleGenerateError
  })

  const regenerateMutation = useRegenerateLinkKey(orgID, {
    onSuccess: handleRegenerateSuccess,
    onError: handleRegenerateError
  })

  const handleCopyLink = useCallback(async () => {
    const existingKey = getExistingKey(selectedFormId)

    if (existingKey?.formSlug && existingKey?.linkKey) {
      const link = generateFormLink(existingKey.formSlug, existingKey.linkKey)
      await handleCopyToClipboard(link, selectedForm?.name)
    } else {
      generateMutation.mutate({ formId: normalizeFormId(selectedFormId) })
    }
  }, [
    selectedFormId,
    selectedForm,
    getExistingKey,
    handleCopyToClipboard,
    generateMutation
  ])

  const confirmRegenerate = useCallback(() => {
    if (!selectedFormId) return

    setIsRegenerating(true)
    setShowRegenerateDialog(false)
    regenerateMutation.mutate(normalizeFormId(selectedFormId))
  }, [selectedFormId, regenerateMutation])

  // Effects
  useEffect(() => {
    const cacheUpdates = buildCacheFromLinkKeys(normalizedLinkKeys)
    if (Object.keys(cacheUpdates).length > 0) {
      setLinkKeyCache((prev) => ({ ...prev, ...cacheUpdates }))
    }
  }, [normalizedLinkKeys])

  // Render helpers
  const renderLoadingState = () => (
    <BCBox>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <BCTypography variant="body4" sx={fieldLabelSx(ROW_LABEL_WIDTH)}>
          <strong>{t('org:linkKeyManagement.externalFormLinks')}</strong>
        </BCTypography>
        <Skeleton variant="rectangular" width={200} height={40} />
        <Skeleton variant="circular" width={40} height={40} />
        <Skeleton variant="circular" width={40} height={40} />
      </Box>
    </BCBox>
  )

  const renderErrorState = () => (
    <BCBox>
      <BCAlert severity="error">
        {t('org:linkKeyManagement.failedToLoadData')}
      </BCAlert>
    </BCBox>
  )

  const renderEmptyState = () => (
    <BCBox>
      <BCTypography variant="body2" color="text.secondary">
        {t('org:linkKeyManagement.noFormsAvailable')}
      </BCTypography>
    </BCBox>
  )

  // Early returns for different states
  if (loadingFormTypes || loadingLinkKeys) {
    return renderLoadingState()
  }

  if (formTypesError || linkKeysError) {
    return renderErrorState()
  }

  if (availableForms.length === 0) {
    return renderEmptyState()
  }

  return (
    <BCBox>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <BCTypography variant="body4" sx={fieldLabelSx(ROW_LABEL_WIDTH)}>
          <strong>{t('org:linkKeyManagement.externalFormLinks')}</strong>
        </BCTypography>

        <FormControl size="small" sx={{ minWidth: 200 }}>
          <Select
            value={selectedFormId}
            onChange={(e) => setSelectedFormId(e.target.value)}
            displayEmpty
            variant="outlined"
            sx={{
              padding: '8px',
              borderRadius: 1
            }}
            aria-label={t('org:linkKeyManagement.selectFormAriaLabel')}
          >
            <MenuItem value="" disabled>
              {t('org:linkKeyManagement.selectLinkToCopy')}
            </MenuItem>
            {availableForms.map((form) => (
              <MenuItem key={form.id} value={form.id}>
                {form.name}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        <IconButton
          onClick={handleCopyLink}
          disabled={!selectedFormId || generateMutation.isPending}
          color="primary"
          size="medium"
          aria-label={
            hasExistingKey(selectedFormId)
              ? t('org:linkKeyManagement.copyExistingLinkAriaLabel')
              : t('org:linkKeyManagement.generateNewLinkAriaLabel')
          }
          sx={{ display: 'flex', alignItems: 'center', gap: 1 }}
        >
          {hasExistingKey(selectedFormId) ? (
            <ContentCopy />
          ) : (
            <AddCircleOutline />
          )}
          <BCTypography variant="body2">
            {hasExistingKey(selectedFormId)
              ? t('org:linkKeyManagement.copy')
              : t('org:linkKeyManagement.generate')}
          </BCTypography>
        </IconButton>

        <IconButton
          onClick={handleRegenerate}
          disabled={
            !selectedFormId ||
            !hasExistingKey(selectedFormId) ||
            regenerateMutation.isPending ||
            isRegenerating
          }
          color="warning"
          size="medium"
          aria-label={t(
            'org:linkKeyManagement.regenerateExistingLinkAriaLabel'
          )}
          sx={{ display: 'flex', alignItems: 'center', gap: 1 }}
        >
          <Refresh />
          <BCTypography variant="body2">
            {t('org:linkKeyManagement.refresh')}
          </BCTypography>
        </IconButton>
      </Box>

      <Dialog
        open={showRegenerateDialog}
        onClose={() => setShowRegenerateDialog(false)}
        aria-labelledby="regenerate-dialog-title"
        aria-describedby="regenerate-dialog-description"
      >
        <DialogTitle
          id="regenerate-dialog-title"
          sx={{
            backgroundColor: 'primary.main',
            color: 'white',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 1
          }}
        >
          {t('org:linkKeyManagement.caution')}
          <WarningIcon sx={{ color: '#e69e10' }} />
        </DialogTitle>

        <DialogContent sx={{ pt: 2, mt: 2 }}>
          <DialogContentText
            id="regenerate-dialog-description"
            sx={{ textAlign: 'center' }}
          >
            <BCTypography variant="body2" sx={{ mb: 1 }}>
              <strong>{t('org:linkKeyManagement.regeneratingWarning')}</strong>
            </BCTypography>
            <BCTypography variant="body2">
              {t('org:linkKeyManagement.regeneratingInstruction')}
            </BCTypography>
          </DialogContentText>
        </DialogContent>

        <DialogActions>
          <BCButton
            variant="outlined"
            color="dark"
            onClick={() => setShowRegenerateDialog(false)}
          >
            {t('org:linkKeyManagement.cancel')}
          </BCButton>
          <BCButton
            variant="contained"
            color="primary"
            autoFocus
            onClick={confirmRegenerate}
            disabled={isRegenerating}
            isLoading={isRegenerating}
          >
            {t('org:linkKeyManagement.regenerateLink')}
          </BCButton>
        </DialogActions>
      </Dialog>

      {alert.show && (
        <BCAlert
          key={alert.key}
          severity={alert.severity}
          dismissible={alert.severity === ALERT_TYPES.ERROR}
          sx={{ mt: 2 }}
        >
          {alert.message}
        </BCAlert>
      )}
    </BCBox>
  )
}
