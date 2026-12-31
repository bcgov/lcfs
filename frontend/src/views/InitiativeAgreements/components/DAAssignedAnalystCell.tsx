import { useState } from 'react'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import CircularProgress from '@mui/material/CircularProgress'
import FormControl from '@mui/material/FormControl'
import MenuItem from '@mui/material/MenuItem'
import Select from '@mui/material/Select'
import Tooltip from '@mui/material/Tooltip'
import useTheme from '@mui/material/styles/useTheme'
import { useTranslation } from 'react-i18next'

import {
  useAssignDesignatedActionAnalyst,
  useInitiativeAgreementAnalysts
} from '@/hooks/useInitiativeAgreements'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { roles } from '@/constants/roles'

interface Analyst {
  initials?: string | null
  firstName?: string | null
  lastName?: string | null
  fullName?: string | null
  userProfileId?: number | string
}

interface DAAssignedAnalystCellProps {
  data: {
    designatedActionId: number | string
    assignedAnalyst?: Analyst | null
    // False outside an Underway package (#5753). Rows that don't carry it
    // leave the decision to the API.
    daActivityOpen?: boolean
  }
}

// Assignment cell for the designated actions grid (#4896, #5197). IDIR IA
// users (analysts, managers, directors) assign or reassign directly from
// the table, as with compliance reports; everyone else sees the read-only
// initials chip. Mirrors CIAssignedAnalystCell.
export const DAAssignedAnalystCell = ({ data }: DAAssignedAnalystCellProps) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const theme = useTheme()
  const [isOpen, setIsOpen] = useState(false)
  const { hasRoles } = useCurrentUser()
  const canAssign =
    data?.daActivityOpen !== false &&
    (hasRoles?.(roles.government, roles.ia_analyst) ||
      hasRoles?.(roles.government, roles.ia_manager) ||
      hasRoles?.(roles.government, roles.director))

  const { data: analystData } = useInitiativeAgreementAnalysts({
    enabled: canAssign
  })
  const analysts = (analystData as Analyst[] | undefined) ?? []
  const { mutate: assignAnalyst, isPending } = useAssignDesignatedActionAnalyst(
    data?.designatedActionId
  )

  const currentAssignee = data?.assignedAnalyst
  const chipStyles = {
    backgroundColor: theme.palette.grey[600],
    color: theme.palette.common.white,
    fontWeight: 700,
    height: 28,
    width: 28,
    borderRadius: '50%',
    '& .MuiChip-label': { padding: 0 }
  }

  const initialsOf = (analyst: Analyst | null | undefined) =>
    analyst?.initials ||
    `${analyst?.firstName?.[0] || ''}${analyst?.lastName?.[0] || ''}`.toUpperCase()

  const renderChip = (analyst: Analyst | null | undefined) => {
    if (!analyst) return <span>-</span>
    return (
      <Tooltip
        title={analyst.fullName || `${analyst.firstName} ${analyst.lastName}`}
      >
        <Chip label={initialsOf(analyst)} size="small" sx={chipStyles} />
      </Tooltip>
    )
  }

  if (!canAssign) {
    return (
      <Box
        display="flex"
        alignItems="center"
        justifyContent="center"
        height="100%"
        data-test="da-analyst-readonly"
      >
        {renderChip(currentAssignee)}
      </Box>
    )
  }

  if (isPending) {
    return (
      <Box
        display="flex"
        alignItems="center"
        justifyContent="center"
        height="100%"
      >
        <CircularProgress size={16} />
      </Box>
    )
  }

  return (
    <FormControl
      size="small"
      variant="standard"
      sx={{
        width: '100%',
        height: '100%',
        display: 'flex',
        justifyContent: 'center'
      }}
    >
      <Select
        SelectDisplayProps={{
          'aria-label': t('initiativeAgreement:actions.columns.assignedAnalyst')
        }}
        data-test="da-analyst-select"
        value={currentAssignee?.userProfileId ?? ''}
        open={isOpen}
        onOpen={() => setIsOpen(true)}
        onClose={() => setIsOpen(false)}
        onChange={(event) =>
          assignAnalyst(
            event.target.value === '' ? null : (event.target.value as number)
          )
        }
        displayEmpty
        disableUnderline
        renderValue={() => renderChip(currentAssignee)}
        sx={{ '& .MuiSelect-select': { display: 'flex', py: 0 } }}
      >
        <MenuItem value="">
          <em>{t('initiativeAgreement:actions.unassigned')}</em>
        </MenuItem>
        {analysts.map((analyst) => (
          <MenuItem key={analyst.userProfileId} value={analyst.userProfileId}>
            {analyst.fullName}
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  )
}

export default DAAssignedAnalystCell
