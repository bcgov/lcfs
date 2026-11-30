import BCTypography from '@/components/BCTypography'
import BCModal from '@/components/BCModal'
import Box from '@mui/material/Box'
import { useTranslation } from 'react-i18next'

interface BulkActionModalsProps {
  showSubmitModal: boolean
  showDecommissionModal: boolean
  selectedCount: number
  onSubmitConfirm: () => void
  onDecommissionConfirm: () => void
  onSubmitCancel: () => void
  onDecommissionCancel: () => void
  isSubmitting: boolean
  isDecommissioning: boolean
}
export const BulkActionModals = ({
  showSubmitModal,
  showDecommissionModal,
  selectedCount,
  onSubmitConfirm,
  onDecommissionConfirm,
  onSubmitCancel,
  onDecommissionCancel,
  isSubmitting,
  isDecommissioning
}: BulkActionModalsProps) => {
  const { t } = useTranslation(['chargingEquipment'])

  const submitModalData = {
    title: t('chargingEquipment:submitConfirmTitle'),
    content: (
      <Box p={3}>
        <BCTypography variant="body1" gutterBottom>
          {t('chargingEquipment:submitConfirmMessage', {
            count: selectedCount
          })}
        </BCTypography>
        <BCTypography variant="body2" color="text.secondary" paragraph>
          {t('chargingEquipment:submitConfirmWarning')}
        </BCTypography>
      </Box>
    ),
    primaryButtonText: t('chargingEquipment:submitSelected'),
    primaryButtonAction: onSubmitConfirm,
    primaryButtonDisabled: isSubmitting,
    secondaryButtonText: t('common:cancel'),
    secondaryButtonAction: onSubmitCancel
  }

  const decommissionModalData = {
    title: t('chargingEquipment:decommissionConfirmTitle'),
    content: (
      <Box p={3}>
        <BCTypography variant="body1" gutterBottom>
          {t('chargingEquipment:decommissionConfirmMessage', {
            count: selectedCount
          })}
        </BCTypography>
        <BCTypography variant="body2" color="error" paragraph>
          {t('chargingEquipment:decommissionConfirmWarning')}
        </BCTypography>
      </Box>
    ),
    primaryButtonText: t('chargingEquipment:setToDecommissioned'),
    primaryButtonAction: onDecommissionConfirm,
    primaryButtonColor: 'error',
    primaryButtonDisabled: isDecommissioning,
    secondaryButtonText: t('common:cancel'),
    secondaryButtonAction: onDecommissionCancel
  }

  return (
    <>
      <BCModal
        open={showSubmitModal}
        onClose={onSubmitCancel}
        data={submitModalData}
      />
      <BCModal
        open={showDecommissionModal}
        onClose={onDecommissionCancel}
        data={decommissionModalData}
      />
    </>
  )
}
