import BCModal from '@/components/BCModal'
import Box from '@mui/material/Box'
import { useTranslation } from 'react-i18next'
import type { ReactNode } from 'react'
import BCTypography from '@/components/BCTypography'
import DocumentTable from '@/components/Documents/DocumentTable'
import DeletedItems from '@/components/Documents/DeletedItems'
import { DOCUMENT_BIN_PARENT_TYPES } from '@/constants/documentTypes'

interface DocumentUploadDialogProps {
  open: boolean
  close: () => void
  parentType: string
  parentID: number | string
  maxFiles?: number
  deleteToBin?: boolean
  showDeletedItems?: boolean
}

function DocumentUploadDialog({
  open,
  close,
  parentType,
  parentID,
  maxFiles,
  deleteToBin,
  showDeletedItems = true
}: DocumentUploadDialogProps) {
  const { t } = useTranslation([
    'report',
    'chargingSite',
    'carbonIntensity',
    'initiativeAgreement'
  ])
  const onClose = () => {
    close()
  }
  // Get dynamic text based on parent type
  const getModalTexts = (): {
    title: string
    documentLabel: string
    returnButton: string
  } => {
    switch (parentType) {
      case 'charging_site':
        return {
          title: t('chargingSite:documents.uploadTitle'),
          documentLabel: t('chargingSite:documents.documentLabel'),
          returnButton: t('chargingSite:documents.returnButton')
        }
      case 'ci_application':
        return {
          title: t('carbonIntensity:documents.uploadTitle'),
          documentLabel: t('carbonIntensity:documents.documentLabel'),
          returnButton: t('carbonIntensity:documents.returnButton')
        }
      case 'fuel_production_facility':
        return {
          title: t('carbonIntensity:step1.processFlowUploadTitle'),
          documentLabel: t('carbonIntensity:step1.processFlowDocumentLabel'),
          returnButton: t('carbonIntensity:documents.returnButton')
        }
      case 'initiativeAgreement':
        return {
          title: t('initiativeAgreement:documents.uploadTitle'),
          documentLabel: t('initiativeAgreement:documents.documentLabel'),
          returnButton: t('initiativeAgreement:documents.returnButton')
        }
      case 'designatedAction':
        return {
          title: t('initiativeAgreement:actionDocuments.uploadTitle'),
          documentLabel: t('initiativeAgreement:actionDocuments.documentLabel'),
          returnButton: t('initiativeAgreement:actionDocuments.returnButton')
        }
      case 'compliance_report':
      default:
        return {
          title: t('report:documents.uploadTitle'),
          documentLabel: t('report:documentLabel'),
          returnButton: t('report:documents.returnButton')
        }
    }
  }

  const modalTexts = getModalTexts()

  const content: ReactNode = (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        width: '100%',
        maxWidth: '100%',
        overflow: 'hidden',
        boxSizing: 'border-box'
      }}
    >
      <BCTypography variant="body2" style={{ marginTop: '10px' }}>
        {modalTexts.documentLabel}
      </BCTypography>
      <DocumentTable
        parentID={parentID}
        parentType={parentType}
        maxFiles={maxFiles}
        deleteToBin={deleteToBin}
      />
      {open &&
        showDeletedItems &&
        DOCUMENT_BIN_PARENT_TYPES.has(parentType) && (
          <DeletedItems parentType={parentType} parentID={parentID} />
        )}
    </Box>
  )

  return (
    <BCModal
      onClose={onClose}
      open={open}
      data={{
        title: modalTexts.title,
        secondaryButtonAction: onClose,
        secondaryButtonText: modalTexts.returnButton,
        content
      }}
    ></BCModal>
  )
}

export default DocumentUploadDialog
