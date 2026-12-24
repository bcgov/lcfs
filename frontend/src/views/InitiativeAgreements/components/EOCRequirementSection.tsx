import type { ReactNode } from 'react'
import Accordion from '@mui/material/Accordion'
import AccordionDetails from '@mui/material/AccordionDetails'
import AccordionSummary from '@mui/material/AccordionSummary'
import Chip from '@mui/material/Chip'
import ExpandMoreIcon from '@mui/icons-material/ExpandMore'
import { useTranslation } from 'react-i18next'
import BCButton from '@/components/BCButton'
import BCBox from '@/components/BCBox'
import { evidencePlainText } from './evidenceRichText'
import { visuallyHidden } from '../submissionStatus'
import { EOCRequirementResponses } from './EOCRequirementResponses'
import type {
  EOCResponse,
  EOCResponseChange,
  EOCResponseSection
} from './eocTypes'

interface EOCRequirementSectionProps {
  requirement: EOCResponseSection
  index: number
  response?: Partial<EOCResponse>
  expanded: boolean
  setExpanded: (open: boolean) => void
  readOnly?: boolean
  saving?: boolean
  onChange?: EOCResponseChange
  onSave?: () => void
  showSave?: boolean
  statusLabel?: ReactNode
  intro?: ReactNode
  children?: ReactNode
  // Keeps element IDs unique when the same EOC shows twice on a page: the
  // current evidence and a submission in the history.
  idPrefix?: string
  // Read before the EOC heading, but not shown: which submission in the
  // history this is, so each section's name is unique (#5756).
  headingContext?: string
}

export const EOCRequirementSection = ({
  requirement,
  index,
  response,
  expanded,
  setExpanded,
  readOnly = false,
  saving = false,
  onChange,
  onSave,
  showSave = true,
  statusLabel = null,
  intro = null,
  children = null,
  idPrefix = 'eoc-response',
  headingContext
}: EOCRequirementSectionProps) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const title =
    requirement.title ||
    evidencePlainText(requirement.description) ||
    t('initiativeAgreement:submission.evidenceRequirement')
  const heading = `${requirement.requirementNumber ?? index + 1}. ${title}`

  return (
    <Accordion
      expanded={expanded}
      onChange={(_, isExpanded) => setExpanded(isExpanded)}
      data-test={`eoc-response-section-${requirement.id}`}
      sx={{
        border: '1px solid #8c8c8c',
        '&:before': { display: 'none' },
        '&.Mui-expanded': { m: 0 }
      }}
    >
      <AccordionSummary
        expandIcon={<ExpandMoreIcon />}
        id={`${idPrefix}-heading-${requirement.id}`}
        aria-controls={`${idPrefix}-details-${requirement.id}`}
        sx={{
          minHeight: 62,
          '& .MuiAccordionSummary-content': {
            my: 1.5,
            alignItems: 'center',
            flexWrap: 'wrap',
            rowGap: 0.5
          },
          color: 'primary.main',
          fontWeight: 700
        }}
      >
        <span>
          {headingContext && (
            <BCBox component="span" sx={visuallyHidden}>
              {headingContext}:{' '}
            </BCBox>
          )}
          {heading}
        </span>
        {statusLabel && (
          <Chip
            size="small"
            label={statusLabel}
            data-test={`eoc-response-status-${requirement.id}`}
            sx={{ ml: 1.5, bgcolor: '#fff8e7', border: '1px solid #fcba19' }}
          />
        )}
      </AccordionSummary>
      <AccordionDetails
        id={`${idPrefix}-details-${requirement.id}`}
        sx={{ px: 2.5, pb: 2.5 }}
      >
        {intro}
        <EOCRequirementResponses
          requirement={requirement}
          response={response}
          readOnly={readOnly}
          saving={saving}
          onChange={onChange}
        />
        {children}
        {!readOnly && showSave && (
          <BCBox mt={2}>
            <BCButton
              variant="contained"
              color="primary"
              size="small"
              disabled={saving}
              onClick={onSave}
              data-test={`eoc-response-save-${requirement.id}`}
            >
              {t('initiativeAgreement:submission.save')}
            </BCButton>
          </BCBox>
        )}
      </AccordionDetails>
    </Accordion>
  )
}

export default EOCRequirementSection
