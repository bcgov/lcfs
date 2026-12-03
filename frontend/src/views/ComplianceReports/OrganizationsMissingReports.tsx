import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import FormControl from '@mui/material/FormControl'
import InputLabel from '@mui/material/InputLabel'
import Link from '@mui/material/Link'
import Paper from '@mui/material/Paper'
import Select from '@mui/material/Select'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Typography from '@mui/material/Typography'
import { useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useGetOrganizationsMissingReports } from '@/hooks/useComplianceReports'
import { ROUTES } from '@/routes/routes'

export const OrganizationsMissingReports = () => {
  const { t } = useTranslation(['report'])
  const [selectedPeriodId, setSelectedPeriodId] = useState<number>()
  const periodsQuery = useGetOrganizationsMissingReports()
  const resultsQuery = useGetOrganizationsMissingReports(
    selectedPeriodId,
    selectedPeriodId !== undefined
  )
  const periods = periodsQuery.data?.periods ?? []
  const organizations = resultsQuery.data?.organizations ?? []
  const isLoading = periodsQuery.isLoading || resultsQuery.isLoading
  const isError = periodsQuery.isError || resultsQuery.isError

  return (
    <Box>
      <Typography variant="h5" color="primary" gutterBottom>
        {t('missingReportOrganizations.title')}
      </Typography>
      <Typography variant="body2" sx={{ mb: 2 }}>
        {t('missingReportOrganizations.description')}
      </Typography>

      {periods.length > 0 && (
        <FormControl sx={{ minWidth: 200, mb: 2 }}>
          <InputLabel htmlFor="missing-reports-period">
            {t('missingReportOrganizations.selectPeriod')}
          </InputLabel>
          <Select
            native
            id="missing-reports-period"
            value={selectedPeriodId ?? ''}
            label={t('missingReportOrganizations.selectPeriod')}
            onChange={(event) =>
              setSelectedPeriodId(Number(event.target.value))
            }
          >
            <option value="" disabled />
            {periods.map((period) => (
              <option
                key={period.compliancePeriodId}
                value={period.compliancePeriodId}
              >
                {period.description}
              </option>
            ))}
          </Select>
        </FormControl>
      )}

      {isLoading && (
        <Typography role="status">
          {t('missingReportOrganizations.loading')}
        </Typography>
      )}

      {isError && (
        <Alert
          severity="error"
          action={
            <Button
              color="inherit"
              size="small"
              onClick={() =>
                void (periodsQuery.isError
                  ? periodsQuery.refetch()
                  : resultsQuery.refetch())
              }
            >
              {t('missingReportOrganizations.retry')}
            </Button>
          }
        >
          {t('missingReportOrganizations.error')}
        </Alert>
      )}

      {!isLoading && !isError && periods.length === 0 && (
        <Alert severity="info">
          {t('missingReportOrganizations.noPeriods')}
        </Alert>
      )}

      {!isLoading &&
        !isError &&
        selectedPeriodId !== undefined &&
        resultsQuery.data &&
        (organizations.length === 0 ? (
          <Typography role="status">
            {t('missingReportOrganizations.noResults')}
          </Typography>
        ) : (
          <TableContainer component={Paper}>
            <Table aria-label={t('missingReportOrganizations.title')}>
              <TableHead>
                <TableRow>
                  <TableCell>
                    {t('missingReportOrganizations.organization')}
                  </TableCell>
                  <TableCell>
                    {t('missingReportOrganizations.organizationCode')}
                  </TableCell>
                  <TableCell>
                    {t('missingReportOrganizations.submittedPeriods')}
                  </TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {organizations.map((organization) => (
                  <TableRow key={organization.organizationId}>
                    <TableCell>
                      <Link
                        component={RouterLink}
                        to={ROUTES.ORGANIZATIONS.VIEW.replace(
                          ':orgID',
                          String(organization.organizationId)
                        )}
                      >
                        {organization.name ?? organization.organizationCode}
                      </Link>
                    </TableCell>
                    <TableCell>{organization.organizationCode}</TableCell>
                    <TableCell>
                      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                        {organization.submittedPeriods.map((period) => (
                          <Chip
                            key={period.compliancePeriodId}
                            label={period.description}
                            size="small"
                          />
                        ))}
                      </Box>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        ))}
    </Box>
  )
}
