import Alert from '@mui/material/Alert'
import Autocomplete from '@mui/material/Autocomplete'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Chip from '@mui/material/Chip'
import FormControl from '@mui/material/FormControl'
import InputLabel from '@mui/material/InputLabel'
import Link from '@mui/material/Link'
import Select from '@mui/material/Select'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useMemo, useRef, useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import type {
  ColDef,
  GetRowIdParams,
  ICellRendererParams,
  ValueGetterParams
} from 'ag-grid-community'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { BCSelectFloatingFilter } from '@/components/BCDataGrid/components/Filters/BCSelectFloatingFilter'
import type {
  BCGridRef,
  BCGridRow,
  BCPaginationOptions
} from '@/components/BCDataGrid/types'
import {
  useCompliancePeriod,
  useGetOrganizationsMissingReports,
  type CompliancePeriod
} from '@/hooks/useComplianceReports'
import { useOrganizationNames } from '@/hooks/useOrganizations'
import { ROUTES } from '@/routes/routes'
import { OrgTypeRenderer } from '@/utils/grid/cellRenderers'
import {
  getOrgTypeDisplayLabel,
  getOrgTypesDisplayLabel
} from '@/utils/organizationTypes'
import { useOrganizationTypeFilterOptions } from '@/views/Organizations/OrganizationView/_schema'

const initialPagination: BCPaginationOptions = {
  page: 1,
  size: 10,
  sortOrders: [{ field: 'name', direction: 'asc' }],
  filters: []
}
const serverTextFilter = {
  maxNumConditions: 1,
  filterOptions: [
    'contains',
    'notContains',
    'equals',
    'notEqual',
    'startsWith',
    'endsWith'
  ],
  textMatcher: () => true
}

interface OrganizationOption {
  organizationId: number
  name: string
}

const isOrganizationType = (
  value: unknown
): value is { orgType: string; description?: string | null } =>
  typeof value === 'object' &&
  value !== null &&
  'orgType' in value &&
  typeof value.orgType === 'string'

const submittedPeriodLabels = (periods: CompliancePeriod[]): string[] => {
  const years = [
    ...new Set(
      periods.flatMap((period) =>
        period.description && /^\d{4}$/.test(period.description)
          ? [Number(period.description)]
          : []
      )
    )
  ].sort((a, b) => a - b)
  const labels: string[] = []
  for (let i = 0; i < years.length; i++) {
    const start = years[i]
    while (i + 1 < years.length && years[i + 1] === years[i] + 1) i++
    labels.push(start === years[i] ? String(start) : `${start}-${years[i]}`)
  }
  return [
    ...labels,
    ...periods.flatMap((period) =>
      period.description && !/^\d{4}$/.test(period.description)
        ? [period.description]
        : []
    )
  ]
}

export const OrganizationsMissingReports = () => {
  const { t } = useTranslation(['report'])
  const [selectedPeriodId, setSelectedPeriodId] = useState<number>()
  const [organization, setOrganization] = useState<OrganizationOption | null>(
    null
  )
  const [pagination, setPagination] = useState(initialPagination)
  const gridRef = useRef<BCGridRef['current']>(null)
  const periodsQuery = useCompliancePeriod({}, true)
  const organizationsQuery = useOrganizationNames<OrganizationOption>(null, {
    orgFilter: 'all'
  })
  const resultsQuery = useGetOrganizationsMissingReports(
    selectedPeriodId,
    organization?.organizationId,
    pagination
  )
  const periodData = periodsQuery.data
  const periods = Array.isArray(periodData)
    ? periodData
    : (periodData?.data ?? [])
  const hasSelection = selectedPeriodId !== undefined || organization !== null
  const selectedPeriod = periods.find(
    (period) => period.compliancePeriodId === selectedPeriodId
  )
  const selectedYear = selectedPeriod?.description?.trim()
  const comparisonMessage = selectedYear
    ? /^\d{4}$/.test(selectedYear)
      ? t('missingReportOrganizations.comparison', {
          selectedPeriod: selectedYear,
          previousPeriod: Number(selectedYear) - 1
        })
      : t('missingReportOrganizations.comparisonPreviousPeriod', {
          selectedPeriod: selectedYear
        })
    : null
  const columnDefs = useMemo<ColDef<BCGridRow>[]>(
    () => [
      {
        field: 'name',
        headerName: t('missingReportOrganizations.organization'),
        filter: 'agTextColumnFilter',
        filterParams: serverTextFilter,
        comparator: () => 0,
        sortable: true,
        minWidth: 250,
        cellRenderer: ({ data }: ICellRendererParams<BCGridRow>) =>
          data && typeof data.organizationId === 'number' ? (
            <Link
              component={RouterLink}
              to={ROUTES.ORGANIZATIONS.VIEW.replace(
                ':orgID',
                String(data.organizationId)
              )}
            >
              {typeof data.name === 'string'
                ? data.name
                : String(data.organizationCode ?? '')}
            </Link>
          ) : null
      },
      {
        field: 'orgType',
        headerName: t('missingReportOrganizations.organizationType'),
        minWidth: 220,
        valueGetter: ({ data }: ValueGetterParams<BCGridRow>) => {
          const types = Array.isArray(data?.orgTypes)
            ? data.orgTypes.filter(isOrganizationType)
            : []
          return types.length
            ? getOrgTypesDisplayLabel(types)
            : getOrgTypeDisplayLabel(
                isOrganizationType(data?.orgType) ? data.orgType : null
              )
        },
        filterValueGetter: ({ data }: ValueGetterParams<BCGridRow>) =>
          isOrganizationType(data?.orgType) ? data.orgType.orgType : '',
        cellRenderer: OrgTypeRenderer,
        cellRendererParams: {
          isAbsolute: true,
          url: ({ data }: { data: BCGridRow }) =>
            ROUTES.ORGANIZATIONS.VIEW.replace(
              ':orgID',
              String(data.organizationId)
            )
        },
        cellClass: 'vertical-middle',
        filter: 'agTextColumnFilter',
        filterParams: { maxNumConditions: 1, textMatcher: () => true },
        floatingFilterComponent: BCSelectFloatingFilter,
        floatingFilterComponentParams: {
          valueKey: 'orgType',
          labelKey: 'shortLabel',
          optionsQuery: useOrganizationTypeFilterOptions
        },
        suppressFloatingFilterButton: true,
        comparator: () => 0,
        sortable: true
      },
      {
        field: 'submittedPeriods',
        headerName: t('missingReportOrganizations.submittedPeriods'),
        sortable: false,
        filter: false,
        minWidth: 300,
        autoHeight: true,
        cellRenderer: ({
          value
        }: ICellRendererParams<BCGridRow, CompliancePeriod[]>) => (
          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, py: 0.5 }}>
            {submittedPeriodLabels(value ?? []).map((label) => (
              <Chip key={label} label={label} size="small" />
            ))}
          </Box>
        )
      }
    ],
    [t]
  )

  const resetPage = () =>
    setPagination((previous) => ({ ...previous, page: 1 }))

  return (
    <Box>
      <Typography variant="h5" color="primary" gutterBottom>
        {t('missingReportOrganizations.title')}
      </Typography>
      <Typography variant="body2" sx={{ mb: 2 }}>
        {t('missingReportOrganizations.description')}
      </Typography>
      <Box
        sx={{
          display: 'flex',
          flexWrap: 'wrap',
          gap: 2,
          pt: 3,
          mb: 2,
          '& .MuiOutlinedInput-root': { height: 48 }
        }}
      >
        {periods.length > 0 && (
          <FormControl sx={{ minWidth: 200 }}>
            <InputLabel shrink htmlFor="missing-reports-period">
              {t('missingReportOrganizations.selectPeriod')}
            </InputLabel>
            <Select
              native
              id="missing-reports-period"
              value={selectedPeriodId ?? ''}
              label={t('missingReportOrganizations.selectPeriod')}
              onChange={(event) => {
                setSelectedPeriodId(
                  event.target.value === ''
                    ? undefined
                    : Number(event.target.value)
                )
                resetPage()
              }}
            >
              <option value="">
                {t('missingReportOrganizations.allPeriods')}
              </option>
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
        <Autocomplete
          sx={{ width: 320, maxWidth: '100%' }}
          options={organizationsQuery.data ?? []}
          value={organization}
          loading={organizationsQuery.isLoading}
          getOptionLabel={(option) => option.name ?? ''}
          isOptionEqualToValue={(option, value) =>
            option.organizationId === value.organizationId
          }
          onChange={(_, option) => {
            setOrganization(option)
            resetPage()
          }}
          renderInput={(params) => (
            <TextField
              {...params}
              label={t('missingReportOrganizations.filterOrganization')}
            />
          )}
        />
      </Box>

      {organizationsQuery.isError && (
        <Alert
          severity="error"
          action={
            <Button
              color="inherit"
              size="small"
              onClick={() => void organizationsQuery.refetch()}
            >
              {t('missingReportOrganizations.retry')}
            </Button>
          }
        >
          {t('missingReportOrganizations.error')}
        </Alert>
      )}
      {periodsQuery.isLoading && (
        <Typography role="status">
          {t('missingReportOrganizations.loading')}
        </Typography>
      )}
      {periodsQuery.isError && (
        <Alert
          severity="error"
          action={
            <Button
              color="inherit"
              size="small"
              onClick={() => void periodsQuery.refetch()}
            >
              {t('missingReportOrganizations.retry')}
            </Button>
          }
        >
          {t('missingReportOrganizations.error')}
        </Alert>
      )}
      {!periodsQuery.isLoading &&
        !periodsQuery.isError &&
        periods.length === 0 && (
          <Alert severity="info">
            {t('missingReportOrganizations.noPeriods')}
          </Alert>
        )}
      {hasSelection && resultsQuery.isError && (
        <Alert
          severity="error"
          action={
            <Button
              color="inherit"
              size="small"
              onClick={() => void resultsQuery.refetch()}
            >
              {t('missingReportOrganizations.retry')}
            </Button>
          }
        >
          {t('missingReportOrganizations.error')}
        </Alert>
      )}
      {hasSelection && (
        <Box sx={{ display: resultsQuery.isError ? 'none' : 'block' }}>
          {comparisonMessage && (
            <Alert severity="info" sx={{ mb: 2, fontWeight: 600 }}>
              {comparisonMessage}
            </Alert>
          )}
          <BCGridViewer
            gridRef={gridRef}
            gridKey="organizations-missing-reports-types-grid"
            columnDefs={columnDefs}
            queryData={{
              data: resultsQuery.data
                ? {
                    ...resultsQuery.data,
                    pagination: resultsQuery.data.pagination ?? undefined
                  }
                : undefined,
              error: resultsQuery.error,
              isError: resultsQuery.isError,
              isLoading: resultsQuery.isLoading
            }}
            dataKey="organizations"
            getRowId={(params: GetRowIdParams<BCGridRow>) =>
              String(params.data.organizationId)
            }
            paginationOptions={pagination}
            onPaginationChange={setPagination}
            filterToolbarConfig={{
              additionalPills: organization
                ? [
                    {
                      id: 'organization',
                      label: t('missingReportOrganizations.organization'),
                      value: organization.name,
                      type: 'select',
                      onRemove: () => {
                        setOrganization(null)
                        resetPage()
                      }
                    }
                  ]
                : []
            }}
            onClearFilters={() => {
              setOrganization(null)
              setPagination((previous) => ({
                ...previous,
                page: 1,
                filters: []
              }))
            }}
            enablePageCaching={false}
            overlayNoRowsTemplate={t('missingReportOrganizations.noResults')}
            autoSizeStrategy={{ type: 'fitGridWidth', defaultMinWidth: 50 }}
          />
        </Box>
      )}
    </Box>
  )
}
