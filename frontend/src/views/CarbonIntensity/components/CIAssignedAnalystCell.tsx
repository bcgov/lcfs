import { useState } from 'react'
import Box from '@mui/material/Box'
import Chip from '@mui/material/Chip'
import CircularProgress from '@mui/material/CircularProgress'
import FormControl from '@mui/material/FormControl'
import MenuItem from '@mui/material/MenuItem'
import Select from '@mui/material/Select'
import Tooltip from '@mui/material/Tooltip'
import useTheme from '@mui/material/styles/useTheme'

import {
  useAssignCIApplicationAnalyst,
  useGetCIApplicationAnalysts
} from '@/hooks/useCIApplication'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useTranslation } from 'react-i18next'

type AssignedAnalyst = {
  userProfileId?: number | string
  fullName?: string | null
  firstName?: string | null
  lastName?: string | null
  initials?: string | null
}
const isAssignedAnalyst = (value: unknown): value is AssignedAnalyst =>
  typeof value === 'object' && value !== null
type AssignedAnalystCellData = {
  ciApplicationId?: number | string | null
  status?: { status?: string | null } | null
  assignedAnalyst?: AssignedAnalyst | null
}
type CIAssignedAnalystCellProps = {
  data?: AssignedAnalystCellData | null
  onRefresh?: (() => void) | null
}

export const CIAssignedAnalystCell = ({
  data,
  onRefresh
}: CIAssignedAnalystCellProps) => {
  const { t } = useTranslation(['carbonIntensity'])
  const theme = useTheme()
  const [isOpen, setIsOpen] = useState(false)
  const { hasRoles } = useCurrentUser()
  const canAssign =
    hasRoles?.('Government', 'Analyst') ||
    hasRoles?.('Government', 'Compliance Manager') ||
    hasRoles?.('Government', 'Director')
  const isStatusLocked = ['Completed', 'Withdrawn'].includes(
    data?.status?.status || ''
  )

  const { data: analystsData, isLoading } = useGetCIApplicationAnalysts({
    enabled: canAssign
  })
  const analysts = Array.isArray(analystsData)
    ? analystsData.filter(isAssignedAnalyst)
    : []
  const { mutate: assignAnalyst, isPending } = useAssignCIApplicationAnalyst(
    data?.ciApplicationId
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

  const renderChip = (analyst?: AssignedAnalyst | null) => {
    if (!analyst) return <span>-</span>
    return (
      <Tooltip
        title={analyst.fullName || `${analyst.firstName} ${analyst.lastName}`}
      >
        <Chip label={analyst.initials} size="small" sx={chipStyles} />
      </Tooltip>
    )
  }

  if (!canAssign || isStatusLocked) {
    return (
      <Box
        display="flex"
        alignItems="center"
        justifyContent="center"
        height="100%"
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
        alignItems: 'center'
      }}
    >
      <Select
        value={currentAssignee?.userProfileId || ''}
        displayEmpty
        open={isOpen}
        onOpen={() => setIsOpen(true)}
        onClose={() => setIsOpen(false)}
        disabled={isLoading}
        onChange={(event) => {
          assignAnalyst(event.target.value || null, {
            onSuccess: () => {
              if (onRefresh) onRefresh()
            }
          })
          setIsOpen(false)
        }}
        renderValue={() => renderChip(currentAssignee)}
        sx={{
          height: '100%',
          minHeight: '32px',
          width: '100%',
          '& .MuiSelect-select': {
            padding: '4px 8px',
            fontSize: '12px',
            height: '100%',
            display: 'flex',
            alignItems: 'center',
            minHeight: '24px'
          },
          '&:before': {
            borderBottom: 'none !important',
            content: '""'
          },
          '& .MuiInputBase-root': {
            width: '100%',
            height: '100%'
          },
          '& .MuiInput-root': {
            height: '100%',
            width: '100%'
          }
        }}
      >
        <MenuItem value="">
          <em>{t('carbonIntensity:unassign')}</em>
        </MenuItem>
        {analysts.map((analyst, index) => (
          <MenuItem
            key={analyst.userProfileId ?? index}
            value={analyst.userProfileId ?? ''}
          >
            <Box display="flex" alignItems="center" gap={1}>
              <Chip label={analyst.initials} size="small" sx={chipStyles} />
              <span>
                {analyst.firstName} {analyst.lastName}
              </span>
            </Box>
          </MenuItem>
        ))}
      </Select>
    </FormControl>
  )
}

export default CIAssignedAnalystCell
