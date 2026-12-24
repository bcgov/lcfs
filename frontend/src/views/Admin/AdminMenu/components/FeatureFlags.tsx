import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { TFunction } from 'i18next'
import { useTranslation } from 'react-i18next'
import HistoryIcon from '@mui/icons-material/History'
import SearchIcon from '@mui/icons-material/Search'
import Checkbox from '@mui/material/Checkbox'
import FormControlLabel from '@mui/material/FormControlLabel'
import IconButton from '@mui/material/IconButton'
import InputAdornment from '@mui/material/InputAdornment'
import Paper from '@mui/material/Paper'
import Switch from '@mui/material/Switch'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import TextField from '@mui/material/TextField'
import Tooltip from '@mui/material/Tooltip'
import { FloatingAlert } from '@/components/BCAlert'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import { BCAlert } from '@/components/BCAlert/BCAlert'
import BCBox from '@/components/BCBox'
import BCButton from '@/components/BCButton'
import BCModal from '@/components/BCModal'
import BCTypography from '@/components/BCTypography'
import Loading from '@/components/Loading'
import {
  getDeploymentFeatureFlag,
  type FeatureFlagValue
} from '@/constants/config'
import {
  useFeatureFlagOverrides,
  useResetFeatureFlag,
  useUpdateFeatureFlag,
  type FeatureFlagOverrideDetail
} from '@/hooks/useFeatureFlags'
import { timezoneFormatter } from '@/utils/formatters'
import { FeatureFlagHistory } from './FeatureFlagHistory'
import { FEATURE_FLAG_GROUPS } from './featureFlagGroups'

// Carries the saved flag across the reload that applies it, so the success
// message still shows once the page is back
export const SAVED_FEATURE_FLAG_KEY = 'feature-flags-admin-saved'

const COLUMN_COUNT = 4

// The API's explanation of a failed request, when it gives one as text.
// Validation errors (422) carry a list instead, which is not shown.
const errorDetail = (error: unknown): string | undefined => {
  const detail = (error as { response?: { data?: { detail?: unknown } } })
    ?.response?.data?.detail
  return typeof detail === 'string' && detail ? detail : undefined
}

const matchesSearch = (
  flag: FeatureFlagValue,
  query: string,
  t: TFunction
): boolean =>
  [
    flag,
    t(`featureFlags.flags.${flag}.label`),
    t(`featureFlags.flags.${flag}.description`)
  ].some((text) => text.toLowerCase().includes(query))

interface PendingChange {
  flag: FeatureFlagValue
  enabled: boolean
  /** From the reset button; enabled is then the deployment default. */
  reset?: boolean
}

interface FeatureFlagRowProps {
  flag: FeatureFlagValue
  override?: FeatureFlagOverrideDetail
  disabled: boolean
  onToggle: (flag: FeatureFlagValue, enabled: boolean) => void
  onReset: (flag: FeatureFlagValue) => void
  onShowHistory: (flag: FeatureFlagValue) => void
}

const FeatureFlagRow = ({
  flag,
  override,
  disabled,
  onToggle,
  onReset,
  onShowHistory
}: FeatureFlagRowProps) => {
  const { t } = useTranslation(['admin'])
  const enabled = override?.enabled ?? getDeploymentFeatureFlag(flag)
  const label = t(`featureFlags.flags.${flag}.label`)

  return (
    <TableRow hover data-test={`feature-flag-${flag}`}>
      <TableCell>
        <BCTypography variant="subtitle2" fontWeight="bold">
          {label}
        </BCTypography>
        <BCTypography variant="body2" color="text.secondary">
          {t(`featureFlags.flags.${flag}.description`)}
        </BCTypography>
      </TableCell>
      <TableCell>
        <BCBox display="flex" alignItems="center" gap={0.5}>
          <Switch
            checked={enabled}
            disabled={disabled}
            onChange={(_event, checked) => onToggle(flag, checked)}
            inputProps={{
              'aria-label': t('featureFlags.toggleLabel', { label })
            }}
          />
          <BCTypography
            variant="body2"
            fontWeight="bold"
            color={enabled ? 'success.main' : 'text.secondary'}
            sx={{ minWidth: '2rem' }}
          >
            {enabled ? t('featureFlags.on') : t('featureFlags.off')}
          </BCTypography>
        </BCBox>
      </TableCell>
      <TableCell>
        {override?.changedAt ? (
          <>
            <BCTypography variant="body2">
              {override.changedBy ?? t('System')}
            </BCTypography>
            <BCTypography variant="caption" color="text.secondary">
              {timezoneFormatter({ value: override.changedAt })}
            </BCTypography>
          </>
        ) : (
          <BCTypography variant="body2" color="text.secondary">
            {t('featureFlags.usingDefault')}
          </BCTypography>
        )}
      </TableCell>
      <TableCell align="right" sx={{ whiteSpace: 'nowrap' }}>
        {override && (
          <BCButton
            variant="text"
            color="primary"
            disabled={disabled}
            onClick={() => onReset(flag)}
            aria-label={t('featureFlags.resetToDefaultFor', { label })}
            sx={{ textTransform: 'none' }}
          >
            {t('featureFlags.resetToDefault')}
          </BCButton>
        )}
        <Tooltip title={t('featureFlags.history.open')}>
          <IconButton
            size="small"
            onClick={() => onShowHistory(flag)}
            aria-label={t('featureFlags.history.openFor', { label })}
          >
            <HistoryIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      </TableCell>
    </TableRow>
  )
}

/**
 * Lets a System Admin turn feature flags on or off for this environment.
 * Each change is confirmed in a modal first. Turning a flag back to its
 * deployment default, or resetting it, removes the override, so the flag
 * follows the deployment configuration again. The API enforces the System
 * Admin role independently of this page.
 */
export function FeatureFlags() {
  const { t } = useTranslation(['admin', 'common'])
  const alertRef = useRef<FloatingAlertHandle>(null)
  // The change stays set while the modal closes, so its text does not
  // vanish during the closing transition
  const [pending, setPending] = useState<PendingChange | null>(null)
  const [confirmOpen, setConfirmOpen] = useState(false)
  // Kept while the history closes, for the same reason
  const [historyFlag, setHistoryFlag] = useState<FeatureFlagValue | null>(null)
  const [historyOpen, setHistoryOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [reloadAfterSave, setReloadAfterSave] = useState(true)

  const { data: overrides, isLoading, isError } = useFeatureFlagOverrides()
  const { mutateAsync: updateFlag, isPending: isUpdating } =
    useUpdateFeatureFlag()
  const { mutateAsync: resetFlag, isPending: isResetting } =
    useResetFeatureFlag()

  const overridesByName = useMemo(
    () => new Map((overrides ?? []).map((o) => [o.name, o])),
    [overrides]
  )

  const visibleGroups = useMemo(() => {
    const query = search.trim().toLowerCase()
    return FEATURE_FLAG_GROUPS.map((group) => ({
      ...group,
      flags: query
        ? group.flags.filter((flag) => matchesSearch(flag, query, t))
        : group.flags
    })).filter((group) => group.flags.length > 0)
  }, [search, t])

  const handleShowHistory = useCallback((flag: FeatureFlagValue) => {
    setHistoryFlag(flag)
    setHistoryOpen(true)
  }, [])
  const handleCloseHistory = useCallback(() => setHistoryOpen(false), [])

  const handleToggle = useCallback(
    (flag: FeatureFlagValue, enabled: boolean) => {
      setReloadAfterSave(true)
      setPending({ flag, enabled })
      setConfirmOpen(true)
    },
    []
  )
  const handleReset = useCallback((flag: FeatureFlagValue) => {
    setReloadAfterSave(true)
    setPending({ flag, enabled: getDeploymentFeatureFlag(flag), reset: true })
    setConfirmOpen(true)
  }, [])
  const handleCancel = useCallback(() => setConfirmOpen(false), [])

  const handleConfirm = useCallback(async () => {
    if (!pending) return
    const { flag, enabled } = pending
    const label = t(`featureFlags.flags.${flag}.label`)
    try {
      if (enabled === getDeploymentFeatureFlag(flag)) {
        await resetFlag({ flag })
      } else {
        await updateFlag({ flag, enabled })
      }
      if (reloadAfterSave) {
        // Flags are read when the app loads, so reload to apply the change
        // here. The modal stays open, its button spinning, until the page
        // goes.
        sessionStorage.setItem(SAVED_FEATURE_FLAG_KEY, flag)
        window.location.reload()
        return
      }
      setConfirmOpen(false)
      alertRef.current?.triggerAlert({
        message: t('featureFlags.savedWithoutReload', { label }),
        severity: 'success'
      })
    } catch (error) {
      setConfirmOpen(false)
      alertRef.current?.triggerAlert({
        message: errorDetail(error) ?? t('featureFlags.saveFailed', { label }),
        severity: 'error'
      })
    }
  }, [pending, reloadAfterSave, resetFlag, t, updateFlag])

  // Once per page load, after the page (and its alert) has rendered
  const savedNoticeChecked = useRef(false)
  useEffect(() => {
    if (isLoading || savedNoticeChecked.current) return
    savedNoticeChecked.current = true
    const savedFlag = sessionStorage.getItem(SAVED_FEATURE_FLAG_KEY)
    if (!savedFlag) return
    sessionStorage.removeItem(SAVED_FEATURE_FLAG_KEY)
    alertRef.current?.triggerAlert({
      message: t('featureFlags.saved', {
        label: t(`featureFlags.flags.${savedFlag}.label`)
      }),
      severity: 'success'
    })
  }, [isLoading, t])

  if (isLoading) return <Loading />

  const pendingIsDefault =
    pending !== null &&
    pending.enabled === getDeploymentFeatureFlag(pending.flag)
  const confirmTitleKey = pending?.reset
    ? 'featureFlags.confirmResetTitle'
    : pending?.enabled
      ? 'featureFlags.confirmOnTitle'
      : 'featureFlags.confirmOffTitle'

  // Without the stored overrides the page cannot show the live values, so
  // it does not offer changes based on what may be stale defaults.
  const controlsDisabled = isError || isUpdating || isResetting

  return (
    <BCBox>
      <FloatingAlert ref={alertRef} data-test="feature-flags-alert" />
      <BCTypography variant="h5" color="primary" mb={1}>
        {t('featureFlags.title')}
      </BCTypography>
      <BCTypography variant="body2" color="text.secondary" mb={3}>
        {t('featureFlags.description')}
      </BCTypography>

      <TextField
        type="search"
        size="small"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        placeholder={t('featureFlags.searchPlaceholder')}
        inputProps={{
          'aria-label': t('featureFlags.searchLabel'),
          maxLength: 100
        }}
        InputProps={{
          startAdornment: (
            <InputAdornment position="start">
              <SearchIcon fontSize="small" aria-hidden="true" />
            </InputAdornment>
          )
        }}
        sx={{ mb: 2, width: { xs: '100%', sm: 360 } }}
      />

      {isError && (
        <BCAlert severity="error" sx={{ mb: 2 }}>
          {t('featureFlags.loadFailed')}
        </BCAlert>
      )}

      <TableContainer component={Paper} variant="outlined">
        <Table aria-label={t('featureFlags.title')}>
          <TableHead>
            <TableRow
              sx={{
                '& th': {
                  backgroundColor: 'background.grey',
                  fontWeight: 'bold'
                }
              }}
            >
              <TableCell sx={{ width: '58%' }}>
                {t('featureFlags.columns.feature')}
              </TableCell>
              <TableCell sx={{ width: '20%' }}>
                {t('featureFlags.columns.status')}
              </TableCell>
              <TableCell sx={{ width: '17%' }}>
                {t('featureFlags.columns.lastChanged')}
              </TableCell>
              <TableCell sx={{ width: '5%' }}>
                <span className="visually-hidden">
                  {t('featureFlags.columns.history')}
                </span>
              </TableCell>
            </TableRow>
          </TableHead>
          {visibleGroups.map((group) => (
            <TableBody
              key={group.key}
              data-test={`feature-flag-group-${group.key}`}
            >
              <TableRow>
                <TableCell
                  component="th"
                  scope="colgroup"
                  colSpan={COLUMN_COUNT}
                  sx={{
                    py: 1,
                    bgcolor: 'grey.100',
                    color: 'primary.main',
                    fontWeight: 'bold',
                    fontSize: '0.75rem',
                    letterSpacing: '0.05em',
                    textTransform: 'uppercase'
                  }}
                >
                  {t(`featureFlags.groups.${group.key}`)}
                </TableCell>
              </TableRow>
              {group.flags.map((flag) => (
                <FeatureFlagRow
                  key={flag}
                  flag={flag}
                  override={overridesByName.get(flag)}
                  disabled={controlsDisabled}
                  onToggle={handleToggle}
                  onReset={handleReset}
                  onShowHistory={handleShowHistory}
                />
              ))}
            </TableBody>
          ))}
          {visibleGroups.length === 0 && (
            <TableBody>
              <TableRow>
                <TableCell colSpan={COLUMN_COUNT} align="center" sx={{ py: 4 }}>
                  <BCTypography variant="body2" color="text.secondary">
                    {t('featureFlags.noSearchResults', {
                      query: search.trim()
                    })}
                  </BCTypography>
                </TableCell>
              </TableRow>
            </TableBody>
          )}
        </Table>
      </TableContainer>

      <FeatureFlagHistory
        flag={historyFlag}
        open={historyOpen}
        onClose={handleCloseHistory}
      />

      <BCModal
        open={confirmOpen}
        onClose={handleCancel}
        data={{
          title: pending
            ? t(confirmTitleKey, {
                label: t(`featureFlags.flags.${pending.flag}.label`)
              })
            : '',
          content: (
            <BCBox data-test="feature-flag-confirm">
              {pending?.reset && (
                <BCTypography variant="body2" mb={1}>
                  {t('featureFlags.confirmResetBody', {
                    value: pending.enabled
                      ? t('featureFlags.on')
                      : t('featureFlags.off')
                  })}
                </BCTypography>
              )}
              <BCTypography variant="body2">
                {t('featureFlags.confirmBody')}
              </BCTypography>
              {pendingIsDefault && !pending?.reset && (
                <BCTypography variant="body2" mt={1}>
                  {t('featureFlags.confirmDefaultNote')}
                </BCTypography>
              )}
              <FormControlLabel
                sx={{ mt: 2 }}
                control={
                  <Checkbox
                    checked={reloadAfterSave}
                    onChange={(_event, checked) => setReloadAfterSave(checked)}
                  />
                }
                label={
                  <BCTypography variant="body2">
                    {t('featureFlags.reloadAfterSave')}
                  </BCTypography>
                }
              />
            </BCBox>
          ),
          primaryButtonText: t('common:saveBtn'),
          primaryButtonAction: handleConfirm,
          secondaryButtonText: t('common:cancelBtn'),
          secondaryButtonAction: handleCancel
        }}
      />
    </BCBox>
  )
}

export default FeatureFlags
