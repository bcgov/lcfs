import { useTranslation } from 'react-i18next'
import CircularProgress from '@mui/material/CircularProgress'
import { BCAlert } from '@/components/BCAlert/BCAlert'
import BCBox from '@/components/BCBox'
import BCModal from '@/components/BCModal'
import BCTypography from '@/components/BCTypography'
import type { FeatureFlagValue } from '@/constants/config'
import {
  useFeatureFlagHistory,
  type FeatureFlagHistoryEntry
} from '@/hooks/useFeatureFlags'
import { timezoneFormatter } from '@/utils/formatters'

// A reset is named as such, not shown as on or off: the default it went back
// to belongs to the deployment and may have changed since.
const CHANGE_LABEL_KEYS: Record<FeatureFlagHistoryEntry['change'], string> = {
  turned_on: 'featureFlags.on',
  turned_off: 'featureFlags.off',
  reset_to_default: 'featureFlags.resetToDefault'
}

interface FeatureFlagHistoryProps {
  /** Stays set while the modal closes, so its content does not vanish. */
  flag: FeatureFlagValue | null
  open: boolean
  onClose: () => void
}

/** Who changed a feature flag and when, newest first. */
export const FeatureFlagHistory = ({
  flag,
  open,
  onClose
}: FeatureFlagHistoryProps) => {
  const { t } = useTranslation(['admin'])
  const {
    data: history,
    isLoading,
    isError
  } = useFeatureFlagHistory(flag, {
    enabled: open
  })

  const title = flag
    ? t('featureFlags.history.title', {
        label: t(`featureFlags.flags.${flag}.label`)
      })
    : ''

  let content
  if (isLoading) {
    content = (
      <BCBox display="flex" justifyContent="center" py={2}>
        <CircularProgress
          size={28}
          aria-label={t('featureFlags.history.loading')}
        />
      </BCBox>
    )
  } else if (isError) {
    content = (
      <BCAlert severity="error">{t('featureFlags.history.loadFailed')}</BCAlert>
    )
  } else if (!history?.length) {
    content = (
      <BCTypography variant="body2">
        {t('featureFlags.history.empty')}
      </BCTypography>
    )
  } else {
    content = (
      <BCBox
        component="ol"
        aria-label={title}
        sx={{ listStyle: 'none', m: 0, p: 0 }}
      >
        {history.map((entry, index) => (
          <BCBox
            component="li"
            key={`${entry.changedAt}-${index}`}
            data-test="feature-flag-history-entry"
            sx={{
              position: 'relative',
              display: 'flex',
              flexWrap: 'wrap',
              alignItems: 'baseline',
              columnGap: 1,
              pl: 2.5,
              pb: index === history.length - 1 ? 0 : 1.25,
              // A dot per change, joined by a line to the next
              '&::before': {
                content: '""',
                position: 'absolute',
                left: 0,
                top: 7,
                width: 8,
                height: 8,
                borderRadius: '50%',
                bgcolor:
                  entry.change === 'turned_on' ? 'success.main' : 'grey.500',
                boxShadow: (theme) =>
                  `0 0 0 3px ${theme.palette.background.paper}`
              },
              '&:not(:last-of-type)::after': {
                content: '""',
                position: 'absolute',
                left: 3,
                top: 18,
                bottom: -6,
                width: 2,
                bgcolor: 'grey.200'
              }
            }}
          >
            <BCTypography
              variant="body2"
              fontWeight="bold"
              sx={{ minWidth: '2rem' }}
            >
              {t(CHANGE_LABEL_KEYS[entry.change])}
            </BCTypography>
            <BCTypography variant="body2" color="text.secondary">
              {entry.changedBy ?? t('System')}
              {' \u00b7 '}
              {timezoneFormatter({ value: entry.changedAt })}
            </BCTypography>
          </BCBox>
        ))}
      </BCBox>
    )
  }

  return (
    <BCModal
      open={open}
      onClose={onClose}
      data={{
        title,
        content: <BCBox data-test="feature-flag-history">{content}</BCBox>,
        secondaryButtonText: t('featureFlags.history.close'),
        secondaryButtonAction: onClose
      }}
    />
  )
}

export default FeatureFlagHistory
