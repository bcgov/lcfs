import { useCallback, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useSnackbar } from 'notistack'
import * as XLSX from 'xlsx'
import BCBox from '@/components/BCBox'
import { DownloadButton } from '@/components/DownloadButton'
import BCTypography from '@/components/BCTypography'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import OrganizationList from '@/views/Transactions/components/OrganizationList'
import { useGetAllocationAgreementsIndex } from '@/hooks/useAllocationAgreement'
import { useApiService } from '@/services/useApiService'
import { apiRoutes } from '@/constants/routes'
import { ROUTES, buildPath } from '@/routes/routes'
import {
  allocationAgreementsIndexColDefs,
  allocationAgreementsIndexDefaultColDef
} from './_indexSchema'
import type { AgGridReact } from 'ag-grid-react'
import type { GetRowIdParams, RowClickedEvent } from 'ag-grid-community'
import type {
  BCPaginationOptions,
  BCGridRow,
  BCGridViewerProps
} from '@/components/BCDataGrid/types'

interface OrganizationFilter {
  id: number | string | null
  label: string | null
  name: string | null
}

const ORG_FILTER_STORAGE_KEY = 'allocation-agreements-index-orgFilter'
const NO_ORG: OrganizationFilter = { id: null, label: null, name: null }

const initialPaginationOptions: BCPaginationOptions = {
  page: 1,
  size: 25,
  sortOrders: [],
  filters: []
}

const readSavedOrg = (): OrganizationFilter => {
  try {
    const saved = sessionStorage.getItem(ORG_FILTER_STORAGE_KEY)
    if (saved) return JSON.parse(saved)
  } catch (error) {
    console.warn('Failed to read saved organization filter:', error)
  }
  return NO_ORG
}

/**
 * IDIR index of allocation agreements across every non-Draft compliance
 * report version. Read-only: rows open the compliance report they belong to.
 */
export const AllocationAgreementsIndex = () => {
  const { t } = useTranslation(['allocationAgreement', 'common'])
  const navigate = useNavigate()
  const { enqueueSnackbar } = useSnackbar()
  const apiService = useApiService()
  const gridRef = useRef<AgGridReact<BCGridRow> | null>(null)
  const [isExporting, setIsExporting] = useState(false)

  const [paginationOptions, setPaginationOptions] = useState(
    initialPaginationOptions
  )
  const [selectedOrg, setSelectedOrg] = useState(readSavedOrg)

  const queryData = useGetAllocationAgreementsIndex(
    {
      page: paginationOptions.page,
      size: paginationOptions.size,
      sortOrders: paginationOptions.sortOrders ?? [],
      filters: paginationOptions.filters ?? [],
      organizationId: selectedOrg?.id
    },
    { staleTime: 0 }
  )

  const columnDefs = useMemo(() => allocationAgreementsIndexColDefs(), [])

  const downloadExcel = useCallback(async () => {
    setIsExporting(true)
    try {
      const request = {
        page: 1,
        size: 500,
        sortOrders: paginationOptions.sortOrders,
        filters: paginationOptions.filters,
        organizationId: selectedOrg?.id ?? null
      }
      const firstResponse = await apiService.post(
        apiRoutes.exportAllocationAgreementsIndex,
        request
      )
      const rows = firstResponse.data.allocationAgreements

      const exportColumns = columnDefs.filter((column) => column.field)
      const headers = exportColumns.map((column) => column.headerName)
      const exportRows = rows.map((row: BCGridRow) =>
        exportColumns.map((column) => {
          const value = row[column.field as string]
          const formattedValue = column.valueFormatter
            ? (
                column.valueFormatter as (params: {
                  value: unknown
                  data: BCGridRow
                }) => string
              )({ value, data: row })
            : value
          return formattedValue ?? ''
        })
      )
      const worksheet = XLSX.utils.aoa_to_sheet([headers, ...exportRows])
      const workbook = XLSX.utils.book_new()
      XLSX.utils.book_append_sheet(workbook, worksheet, 'Allocation agreements')
      const date = new Date().toISOString().slice(0, 10)
      XLSX.writeFile(workbook, `allocation_agreements_${date}.xlsx`, {
        bookType: 'xlsx'
      })
    } catch (error) {
      enqueueSnackbar(
        (error as { message?: string } | null | undefined)?.message ||
          t('allocationAgreement:allocationAgreementIndex.downloadError'),
        { variant: 'error' }
      )
    } finally {
      setIsExporting(false)
    }
  }, [
    apiService,
    columnDefs,
    enqueueSnackbar,
    paginationOptions,
    selectedOrg?.id,
    t
  ])

  const updateOrgFilter = useCallback((org: OrganizationFilter) => {
    setSelectedOrg(org)
    // A different organization is a different result set: back to page 1,
    // keeping the grid's own filters and sort.
    setPaginationOptions((prev) => ({ ...prev, page: 1 }))
    try {
      if (org.id && org.label) {
        sessionStorage.setItem(ORG_FILTER_STORAGE_KEY, JSON.stringify(org))
      } else {
        sessionStorage.removeItem(ORG_FILTER_STORAGE_KEY)
      }
    } catch (error) {
      console.warn('Failed to persist organization filter:', error)
    }
  }, [])

  const resetGridFiltersState = useCallback(() => {
    setPaginationOptions(initialPaginationOptions)
    updateOrgFilter(NO_ORG)
  }, [updateOrgFilter])

  const filterToolbarConfig = useMemo<
    NonNullable<BCGridViewerProps<BCGridRow>['filterToolbarConfig']>
  >(() => {
    if (!selectedOrg.id || !selectedOrg.label) {
      return { additionalPills: [] }
    }
    return {
      additionalPills: [
        {
          id: `organization-${selectedOrg.id}`,
          label: t('common:Organization', 'Organization'),
          value: selectedOrg.name ?? undefined,
          type: 'select',
          onRemove: () => updateOrgFilter(NO_ORG)
        }
      ]
    }
  }, [selectedOrg, t, updateOrgFilter])

  const getRowId = useCallback(
    (params: GetRowIdParams<BCGridRow>) =>
      String(params.data.allocationAgreementId),
    []
  )

  const onRowClicked = useCallback(
    ({ data }: RowClickedEvent<BCGridRow>) => {
      if (!data?.complianceReportId) return
      const compliancePeriod =
        typeof data.compliancePeriod === 'string' ||
        typeof data.compliancePeriod === 'number'
          ? data.compliancePeriod
          : undefined
      const complianceReportId =
        typeof data.complianceReportId === 'string' ||
        typeof data.complianceReportId === 'number'
          ? data.complianceReportId
          : undefined
      if (complianceReportId == null) return
      navigate(
        buildPath(ROUTES.REPORTS.VIEW, {
          compliancePeriod: compliancePeriod ?? '',
          complianceReportId
        })
      )
    },
    [navigate]
  )

  return (
    <>
      <BCTypography variant="h5" color="primary">
        {t('allocationAgreement:allocationAgreementIndex.title')}
      </BCTypography>
      <BCTypography variant="body2" color="text.secondary" my={2}>
        {t('allocationAgreement:allocationAgreementIndex.description')}
      </BCTypography>
      <BCBox
        sx={{
          display: 'flex',
          alignItems: 'end',
          justifyContent: 'space-between',
          gap: 2,
          flexWrap: 'wrap',
          mb: 2
        }}
      >
        <OrganizationList
          selectedOrg={selectedOrg}
          onOrgChange={updateOrgFilter}
          onlyRegistered={false}
          orgFilter="all"
          showSelectedLabel={false}
          label={`${t('allocationAgreement:allocationAgreementIndex.showAgreementsInvolve')}:`}
          placeholder={t(
            'allocationAgreement:allocationAgreementIndex.selectOrganization'
          )}
        />
        <DownloadButton
          label={t(
            'allocationAgreement:allocationAgreementIndex.downloadExcel'
          )}
          downloadLabel={t(
            'allocationAgreement:allocationAgreementIndex.downloadingExcel'
          )}
          isDownloading={isExporting}
          onDownload={downloadExcel}
          dataTest="allocation-agreements-index-download"
        />
      </BCBox>
      <BCBox component="div" sx={{ height: '100%', width: '100%' }}>
        <BCGridViewer
          gridRef={gridRef}
          gridKey="allocation-agreements-index-grid"
          columnDefs={columnDefs}
          defaultColDef={allocationAgreementsIndexDefaultColDef}
          getRowId={getRowId}
          onRowClicked={onRowClicked}
          overlayNoRowsTemplate={t(
            'allocationAgreement:noAllocationAgreementsFound'
          )}
          queryData={queryData}
          dataKey="allocationAgreements"
          paginationOptions={paginationOptions}
          onPaginationChange={(newPagination) =>
            setPaginationOptions((prev) => ({ ...prev, ...newPagination }))
          }
          filterToolbarConfig={filterToolbarConfig}
          onClearFilters={resetGridFiltersState}
        />
      </BCBox>
    </>
  )
}
