import { useParams } from 'react-router-dom'
import { useAuditLog } from '@/hooks/useAuditLog'
import Loading from '@/components/Loading'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Paper from '@mui/material/Paper'
import Box from '@mui/material/Box'
import BCTypography from '@/components/BCTypography'
import { useTranslation } from 'react-i18next'
import colors from '@/themes/base/colors'

type AuditLogRecord = {
  auditLogId: number
  tableName: string
  operation: string
  rowId: number
  createDate: string
  createUser: string | null
  oldValues: Record<string, unknown> | null
  newValues: Record<string, unknown> | null
  delta: Record<string, unknown> | null
}

export const ViewAuditLog = () => {
  const { auditLogId } = useParams()
  const { data, isLoading, isError, error } = useAuditLog<AuditLogRecord>(
    auditLogId,
    {}
  )
  const { t } = useTranslation(['admin'])

  if (isLoading) return <Loading />
  if (isError) return <div>Error: {error.message}</div>

  // Extract necessary data
  const {
    auditLogId: id,
    tableName,
    operation,
    rowId,
    createDate,
    createUser,
    oldValues,
    newValues,
    delta
  } = data!

  // Get all unique field names from oldValues and newValues
  const fieldNames = Array.from(
    new Set([...Object.keys(oldValues || {}), ...Object.keys(newValues || {})])
  )

  // Function to format complex values
  const formatValue = (value: unknown) => {
    if (typeof value === 'object' && value !== null) {
      return JSON.stringify(value, null, 2)
    }
    return value !== null && value !== undefined ? value.toString() : ''
  }

  // Determine styles based on operation
  let rowStyle = {}
  if (operation === 'INSERT') {
    rowStyle = { backgroundColor: '#e8f5e9' } // Light green
  } else if (operation === 'DELETE') {
    rowStyle = { backgroundColor: '#ffebee' } // Light red
  }

  return (
    <Box>
      <BCTypography variant="h5" color="primary" mb={2}>
        {t('AuditLogDetails', { id })}
      </BCTypography>

      {/* Display the additional information */}
      <Box mb={2}>
        <BCTypography variant="body2">
          <strong>{t('auditLogColLabels.tableName')}:</strong> {tableName}
        </BCTypography>
        <BCTypography variant="body2">
          <strong>{t('auditLogColLabels.operation')}:</strong> {operation}
        </BCTypography>
        <BCTypography variant="body2">
          <strong>{t('auditLogColLabels.rowId')}:</strong> {rowId}
        </BCTypography>
        <BCTypography variant="body2">
          <strong>{t('auditLogColLabels.createDate')}:</strong>{' '}
          {new Date(createDate).toLocaleString()}
        </BCTypography>
        <BCTypography variant="body2">
          <strong>{t('auditLogColLabels.userId')}:</strong>{' '}
          {createUser || t('System')}
        </BCTypography>
      </Box>

      <TableContainer component={Paper}>
        <Table
          sx={{
            '& td, & th': {
              borderRight: '1px solid #ccc',
              borderBottom: '1px solid #ccc'
            },
            '& td:last-child, & th:last-child': {
              borderRight: 'none'
            },
            '& tr:last-child td': {
              borderBottom: 'none'
            }
          }}
        >
          <TableHead sx={{ textAlign: 'center' }}>
            <TableRow>
              <TableCell
                sx={{
                  width: '20%',
                  fontWeight: 'bold',
                  whiteSpace: 'nowrap',
                  bgcolor: colors.background.grey
                }}
              >
                {t('Field')}
              </TableCell>
              <TableCell
                sx={{
                  width: '40%',
                  fontWeight: 'bold',
                  bgcolor: colors.background.grey
                }}
              >
                {t('OldValue')}
              </TableCell>
              <TableCell
                sx={{
                  width: '40%',
                  fontWeight: 'bold',
                  bgcolor: colors.background.grey
                }}
              >
                {t('NewValue')}
              </TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {fieldNames.map((field) => {
              let isChanged = false
              if (operation === 'UPDATE') {
                isChanged =
                  !!delta && Object.prototype.hasOwnProperty.call(delta, field)
              }

              const fieldRowStyle = isChanged
                ? { backgroundColor: '#e3f2fd' } // Light blue for updates
                : {}

              const oldValue = oldValues ? oldValues[field] : ''
              const newValue = newValues ? newValues[field] : ''

              return (
                <TableRow
                  key={field}
                  style={operation === 'UPDATE' ? fieldRowStyle : rowStyle}
                >
                  <TableCell>{field}</TableCell>
                  <TableCell>
                    {isChanged ? (
                      <strong>{formatValue(oldValue)}</strong>
                    ) : (
                      formatValue(oldValue)
                    )}
                  </TableCell>
                  <TableCell>
                    {isChanged ? (
                      <strong>{formatValue(newValue)}</strong>
                    ) : (
                      formatValue(newValue)
                    )}
                  </TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
      </TableContainer>
    </Box>
  )
}
