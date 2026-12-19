import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useLocation } from 'react-router-dom'
import Divider from '@mui/material/Divider'
import Stack from '@mui/material/Stack'

import BCAlert from '@/components/BCAlert'
import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import type { GetRowIdParams } from 'ag-grid-community'
import type { AlertSeverity } from '@/components/BCAlert/BCAlertRoot'
import { roles } from '@/constants/roles'
import withRole from '@/utils/withRole'
import { LinkRenderer } from '@/utils/grid/cellRenderers'
import { ROUTES } from '@/routes/routes'

import { useGetInitiativeAgreements } from '@/hooks/useInitiativeAgreements'
import type { InitiativeAgreementsQueryResponse } from '@/hooks/useInitiativeAgreements'
import {
  defaultSortModel,
  initiativeAgreementColDefs,
  proponentInitiativeAgreementColDefs
} from './_schema'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import {
  getSessionPagination,
  gridCacheKey,
  removeGridCache
} from '@/utils/grid/sessionGridCache'
import NewAgreementButton from './components/NewAgreementButton'
import InitiativeAgreementTabs from './components/InitiativeAgreementTabs'

export const AGREEMENTS_GRID_KEY = 'initiative-agreements-grid'

const initialPaginationOptions = {
  page: 1,
  size: 10,
  sortOrders: defaultSortModel,
  filters: []
}

const InitiativeAgreementsBase = () => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const location = useLocation()
  const gridRef = useRef(null)

  const [paginationOptions, setPaginationOptions] = useState(() =>
    getSessionPagination(AGREEMENTS_GRID_KEY, initialPaginationOptions)
  )
  const [alertMessage, setAlertMessage] = useState('')
  const [alertSeverity, setAlertSeverity] = useState<AlertSeverity>('info')

  const queryData = useGetInitiativeAgreements(paginationOptions)

  const { hasAnyRole } = useCurrentUser()
  const isProponent =
    hasAnyRole?.(roles.ia_proponent, roles.ia_signer) &&
    !hasAnyRole?.(roles.ia_analyst, roles.ia_manager, roles.director)
  const columnDefs = useMemo(
    () =>
      isProponent
        ? proponentInitiativeAgreementColDefs(t)
        : initiativeAgreementColDefs(t),
    [t, isProponent]
  )

  useEffect(() => {
    if (location.state?.message) {
      setAlertMessage(location.state.message)
      setAlertSeverity(location.state.severity || 'info')
    }
  }, [location.state])

  useEffect(() => {
    if (queryData.isError && queryData.error) {
      setAlertMessage(
        queryData.error.message || t('initiativeAgreement:loadFailMsg')
      )
      setAlertSeverity('error')
    }
  }, [queryData.isError, queryData.error, t])

  const getRowId = (params: GetRowIdParams) =>
    String(params.data?.initiativeAgreementId)

  const handleClearFilters = useCallback(() => {
    setPaginationOptions(initialPaginationOptions)
    removeGridCache(gridCacheKey(AGREEMENTS_GRID_KEY, 'filter'))
    removeGridCache(gridCacheKey(AGREEMENTS_GRID_KEY, 'pagination'))
  }, [])

  const defaultColDef = useMemo(
    () => ({
      cellRenderer: LinkRenderer,
      cellRendererParams: {
        // Relative to /initiative-agreements -> the agreement detail route
        url: (params: {
          data: InitiativeAgreementsQueryResponse['initiativeAgreements'][number]
        }) => `${params.data.initiativeAgreementId}`
      }
    }),
    []
  )

  return (
    <BCBox>
      <InitiativeAgreementTabs />
      {alertMessage && (
        <BCAlert data-test="alert-box" severity={alertSeverity}>
          {alertMessage}
        </BCAlert>
      )}
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        justifyContent="space-between"
        alignItems={{ xs: 'flex-start', sm: 'center' }}
        gap={2}
      >
        <BCTypography
          variant="h5"
          color="primary"
          data-test="initiative-agreements-title"
        >
          {t('InitiativeAgreements')}
        </BCTypography>
        <NewAgreementButton />
      </Stack>
      <Divider sx={{ mt: 2, mb: 3 }} />
      <BCBox component="div" sx={{ height: '100%', width: '100%' }}>
        <BCGridViewer
          gridRef={gridRef}
          gridKey={AGREEMENTS_GRID_KEY}
          columnDefs={columnDefs}
          getRowId={getRowId}
          overlayNoRowsTemplate={t('initiativeAgreement:noAgreementsFound')}
          defaultColDef={defaultColDef}
          queryData={{
            data: queryData.data,
            error: queryData.error,
            isError: queryData.isError,
            isLoading: queryData.isLoading
          }}
          dataKey="initiativeAgreements"
          paginationOptions={paginationOptions}
          onPaginationChange={(newPagination) =>
            setPaginationOptions((prev) => ({
              ...prev,
              ...newPagination
            }))
          }
          persistForLoginSession
          onClearFilters={handleClearFilters}
        />
      </BCBox>
    </BCBox>
  )
}

export const InitiativeAgreements = withRole(
  InitiativeAgreementsBase,
  [
    roles.ia_proponent,
    roles.ia_signer,
    roles.ia_analyst,
    roles.ia_manager,
    roles.director
  ],
  ROUTES.DASHBOARD
)
InitiativeAgreements.displayName = 'InitiativeAgreements'
