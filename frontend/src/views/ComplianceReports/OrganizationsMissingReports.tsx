import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Link from '@mui/material/Link'
import Paper from '@mui/material/Paper'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Typography from '@mui/material/Typography'
import { Link as RouterLink } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useGetOrganizationsMissingReports } from '@/hooks/useComplianceReports'
import { ROUTES } from '@/routes/routes'

export const OrganizationsMissingReports = () => {
  const { t } = useTranslation(['report'])
  const { data, isError, isLoading, refetch } =
    useGetOrganizationsMissingReports()
  const previousPeriod = data?.previousPeriod
  const currentPeriod = data?.currentPeriod
  const organizations = data?.organizations ?? []

  return (
    <Box>
      <Typography variant="h5" color="primary" gutterBottom>
        {t('missingReportOrganizations.title')}
      </Typography>
      <Typography variant="body2" sx={{ mb: 2 }}>
        {t('missingReportOrganizations.description')}
      </Typography>

      {isLoading && (
        <Typography role="status">
          {t('missingReportOrganizations.loading')}
        </Typography>
      )}

      {isError && (
        <Alert
          severity="error"
          action={
            <Button color="inherit" size="small" onClick={() => void refetch()}>
              {t('missingReportOrganizations.retry')}
            </Button>
          }
        >
          {t('missingReportOrganizations.error')}
        </Alert>
      )}

      {!isLoading && !isError && (!previousPeriod || !currentPeriod) && (
        <Alert severity="info">
          {t('missingReportOrganizations.noPeriods')}
        </Alert>
      )}

      {!isLoading &&
        !isError &&
        previousPeriod &&
        currentPeriod &&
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
                    {t('missingReportOrganizations.previousPeriod')}
                  </TableCell>
                  <TableCell>
                    {t('missingReportOrganizations.currentPeriod')}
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
                    <TableCell>{previousPeriod.description}</TableCell>
                    <TableCell>{currentPeriod.description}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        ))}
    </Box>
  )
}
