import BCAlert from '@/components/BCAlert'
import BCBox from '@/components/BCBox'
import BCButton from '@/components/BCButton'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import BCTypography from '@/components/BCTypography'
import { DownloadButton } from '@/components/DownloadButton'
import { Role } from '@/components/Role'
import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'
import { useGetFuelCodes, useDownloadFuelCodes } from '@/hooks/useFuelCode'
import { LinkRenderer } from '@/utils/grid/cellRenderers'
import withRole from '@/utils/withRole'
import { faCirclePlus } from '@fortawesome/free-solid-svg-icons'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import Stack from '@mui/material/Stack'
import Grid2 from '@mui/material/Grid2'
import { useEffect, useMemo, useRef, useState } from 'react'
import type {
  GetRowIdParams,
  ICellRendererParams,
  ColDef
} from 'ag-grid-community'
import { useTranslation } from 'react-i18next'
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { fuelCodeColDefs, defaultSortModel } from './_schema'
import '@/constants/schedules'
import { FuelCodesTabs } from '@/views/CarbonIntensity/components/FuelCodesTabs'
import { ArchivedFuelCodes } from '@/views/FuelCodeBulletins/components/ArchivedFuelCodes'
import { CurrentFuelCodes } from '@/views/FuelCodeBulletins/components/CurrentFuelCodes'
import type {
  BCGridRef,
  BCPaginationOptions,
  BCGridRow,
  BCGridQueryData
} from '@/components/BCDataGrid/types'
import type { AlertSeverity } from '@/components/BCAlert/BCAlertRoot'

interface GridFilterModelEntry {
  filterType?: string
  type?: string
  filter?: unknown
  dateFrom?: string
  dateTo?: string
}

const convertToBackendFilters = (
  model: Record<string, GridFilterModelEntry> = {}
) =>
  Object.entries(model).map(([field, cfg]) => ({
    field,
    filterType: cfg.filterType || 'text',
    type: cfg.type,
    filter: cfg.filter,
    dateFrom: cfg.dateFrom,
    dateTo: cfg.dateTo
  }))

const initialPaginationOptions: BCPaginationOptions = {
  page: 1,
  size: 10,
  sortOrders: defaultSortModel,
  filters: []
}

const FuelCodesBase = () => {
  const gridRef = useRef<BCGridRef['current']>(null)

  const [isDownloading, setIsDownloading] = useState(false)

  const [alertMessage, setAlertMessage] = useState('')
  const [alertSeverity, setAlertSeverity] = useState<AlertSeverity>('info')
  const downloadButtonRef = useRef<HTMLButtonElement | null>(null)

  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>(initialPaginationOptions)

  const { t } = useTranslation(['common', 'fuelCode'])
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const tabType = searchParams.get('type')
  const isArchived = tabType === 'archived'
  const isCurrent = tabType === 'current'

  const queryData = useGetFuelCodes(
    { ...paginationOptions },
    {
      enabled: !isArchived && !isCurrent,
      ...{ cacheTime: 0 },
      staleTime: 0
    }
  )
  const gridQueryData: BCGridQueryData = {
    data: queryData.data,
    error: queryData.error,
    isError: queryData.isError,
    isLoading: queryData.isLoading
  }
  const { mutateAsync: downloadFuelCodes } = useDownloadFuelCodes()

  useEffect(() => {
    if (location.state?.message) {
      setAlertMessage(location.state.message)
      setAlertSeverity(location.state.severity || 'info')
    }
  }, [location.state])

  useEffect(() => {
    if (queryData.isError && queryData.error) {
      setAlertMessage(queryData.error.message || 'Failed to load fuel codes')
      setAlertSeverity('error')
    }
  }, [queryData.isError, queryData.error])

  const getRowId = (params: GetRowIdParams<BCGridRow>) => {
    return (params.data.fuelCodeId as string | number).toString()
  }

  const defaultColDef = useMemo<ColDef<BCGridRow>>(
    () => ({
      cellRenderer: LinkRenderer,
      cellRendererParams: {
        url: (data: ICellRendererParams<BCGridRow>) =>
          data.data!.fuelCodeId as string | number
      }
    }),
    []
  )

  const buildExportPayload = () => ({
    page: 1,
    size: 10000, // ignored by backend, but required by schema
    filters: convertToBackendFilters(
      gridRef.current?.api?.getFilterModel?.() || {}
    ),
    sortOrders: paginationOptions.sortOrders || []
  })

  const handleDownload = async () => {
    setIsDownloading(true)
    setAlertMessage('')
    try {
      await downloadFuelCodes({
        format: 'xlsx',
        body: buildExportPayload()
      })
      setIsDownloading(false)
    } catch (error) {
      console.error('Error downloading fuel code information:', error)
      setIsDownloading(false)
      setAlertMessage(t('fuelCode:fuelCodeDownloadFailMsg'))
      setAlertSeverity('error')
    } finally {
      setIsDownloading(false)
    }
  }

  return (
    <Grid2 className="fuel-code-container" mx={-1}>
      <FuelCodesTabs variant="internal" />

      {isArchived ? (
        <ArchivedFuelCodes />
      ) : isCurrent ? (
        <CurrentFuelCodes />
      ) : (
        <>
          <div>
            {alertMessage && (
              <BCAlert data-test="alert-box" severity={alertSeverity}>
                {alertMessage}
              </BCAlert>
            )}
          </div>
          <BCTypography variant="h5" color="primary" data-test="title">
            {t('fuelCode:fuelCodes')}
          </BCTypography>
          <Stack
            direction={{ md: 'column', lg: 'row' }}
            spacing={{ xs: 2, sm: 2, md: 3 }}
            useFlexGap
            flexWrap="wrap"
            mt={1}
            mb={2}
          >
            <Role roles={[roles.analyst]}>
              <BCButton
                variant="contained"
                size="small"
                color="primary"
                startIcon={
                  <FontAwesomeIcon icon={faCirclePlus} className="small-icon" />
                }
                data-test="new-fuel-code-btn"
                onClick={() => navigate(ROUTES.FUEL_CODES.ADD)}
              >
                <BCTypography variant="subtitle2">
                  {t('fuelCode:newFuelCodeBtn')}
                </BCTypography>
              </BCButton>
            </Role>
            <DownloadButton
              ref={downloadButtonRef}
              onDownload={handleDownload}
              isDownloading={isDownloading}
              label={t('fuelCode:fuelCodeDownloadBtn')}
              downloadLabel={`${t('fuelCode:fuelCodeDownloadingMsg')}...`}
              dataTest="fuel-code-download-btn"
            />
          </Stack>
          <BCBox component="div" sx={{ height: '100%', width: '100%' }}>
            <BCGridViewer
              gridRef={gridRef}
              gridKey="fuel-codes-grid"
              columnDefs={fuelCodeColDefs(t)}
              getRowId={getRowId}
              overlayNoRowsTemplate={t('fuelCode:noFuelCodesFound')}
              defaultColDef={defaultColDef}
              queryData={gridQueryData}
              dataKey="fuelCodes"
              paginationOptions={paginationOptions}
              onPaginationChange={(newPagination) =>
                setPaginationOptions((prev) => ({
                  ...prev,
                  ...newPagination
                }))
              }
            />
          </BCBox>
        </>
      )}
    </Grid2>
  )
}

export const FuelCodes = withRole(
  FuelCodesBase,
  [roles.government],
  ROUTES.DASHBOARD
)
FuelCodes.displayName = 'FuelCodes'
