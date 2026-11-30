import { useTranslation } from 'react-i18next'
import BCTypography from '@/components/BCTypography'
import Accordion from '@mui/material/Accordion'
import AccordionDetails from '@mui/material/AccordionDetails'
import AccordionSummary from '@mui/material/AccordionSummary'
import IconButton from '@mui/material/IconButton'
import List from '@mui/material/List'
import { useCallback, useState, type SyntheticEvent } from 'react'
import colors from '@/themes/base/colors'
import Edit from '@mui/icons-material/Edit'
import ExpandMore from '@mui/icons-material/ExpandMore'
import { Role } from '@/components/Role'
import { roles } from '@/constants/roles'
import BCBox from '@/components/BCBox'
import { timezoneFormatter } from '@/utils/formatters'
import { useParams } from 'react-router-dom'
import { useDownloadDocument } from '@/hooks/useDocuments'
import DocumentUploadDialog from '@/components/Documents/DocumentUploadDialog'
import DocumentPreviewButton from '@/components/Documents/DocumentPreviewButton'

interface ChargingSiteAttachment {
  documentId: number
  fileName: string
  createDate: string
  createUser: string
}

interface ChargingSiteDocumentProps {
  attachments?: ChargingSiteAttachment[]
}

const accordionStyles = {
  '& .Mui-disabled': {
    backgroundColor: colors.light.main,
    opacity: '0.8 !important',
    '& .MuiTypography-root': {
      color: 'initial !important'
    }
  }
}

export const ChargingSiteDocument = ({
  attachments
}: ChargingSiteDocumentProps) => {
  const { t } = useTranslation('chargingSite')
  const [expanded, setExpanded] = useState<string | false>(
    attachments?.length ? 'document' : ''
  )
  const [isFileDialogOpen, setFileDialogOpen] = useState(false)
  const { siteId } = useParams()
  const downloadDocument = useDownloadDocument('charging_site', siteId)

  const handleChange =
    (panel: string) => (_event: SyntheticEvent, isExpanded: boolean) => {
      setExpanded(isExpanded ? panel : false)
    }
  const handleFileDialogOpen = useCallback(() => {
    setFileDialogOpen(true)
  }, [])
  const handleFileDialogClose = useCallback(() => {
    setFileDialogOpen(false)
  }, [])

  return (
    <>
      <Accordion
        expanded={expanded === 'document'}
        onChange={handleChange('document')}
        sx={accordionStyles}
      >
        <AccordionSummary
          expandIcon={<ExpandMore sx={{ width: '2rem', height: '2rem' }} />}
          aria-controls="documentd-content"
          id="documentd-header"
          sx={{
            '& .MuiAccordionSummary-content': { alignItems: 'center' }
          }}
        >
          <BCTypography
            style={{ display: 'flex', alignItems: 'center' }}
            variant="h6"
            color="primary"
            component="div"
          >
            {t('documentTitle')}
            <Role
              roles={[
                roles.signing_authority,
                roles.compliance_reporting,
                roles.analyst
              ]}
            >
              <IconButton
                color="primary"
                sx={{ px: 2 }}
                aria-label="edit"
                className="small-icon"
                onClick={(e) => {
                  e.stopPropagation()
                  handleFileDialogOpen()
                }}
              >
                <Edit />
              </IconButton>
            </Role>
          </BCTypography>
        </AccordionSummary>
        <AccordionDetails>
          <BCBox>
            <List
              component="div"
              sx={{ maxWidth: '100%', listStyleType: 'disc' }}
            >
              {attachments?.map((file) => (
                <BCBox
                  sx={{
                    display: 'list-item',
                    padding: '0',
                    marginLeft: '1.2rem'
                  }}
                  key={file.documentId}
                >
                  <BCTypography
                    component="span"
                    variant="subtitle2"
                    color="link"
                    onClick={() => {
                      downloadDocument(file.documentId)
                    }}
                    sx={{
                      textDecoration: 'underline',
                      cursor: 'pointer',
                      '&:hover': { color: 'info.main' }
                    }}
                  >
                    {file.fileName}
                  </BCTypography>
                  <DocumentPreviewButton
                    parentType="charging_site"
                    parentID={siteId as string}
                    document={file}
                  />
                  <BCTypography
                    component="span"
                    variant="subtitle2"
                    sx={{ marginLeft: 1 }}
                  >
                    - {timezoneFormatter({ value: file.createDate })}{' '}
                    {file.createUser}
                  </BCTypography>
                </BCBox>
              ))}
            </List>
          </BCBox>
        </AccordionDetails>
      </Accordion>
      {/* Document Upload Dialog */}
      <DocumentUploadDialog
        parentID={siteId as string}
        parentType="charging_site"
        open={isFileDialogOpen}
        close={handleFileDialogClose}
      />
    </>
  )
}
