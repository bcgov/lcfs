import BCTypography from '@/components/BCTypography'
import BCButton from '@/components/BCButton'
import BCBox from '@/components/BCBox'
import { ROUTES } from '@/routes/routes'
import {
  useNavigate,
  useLocation,
  useOutletContext,
  Outlet
} from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { govRoles } from '@/constants/roles'
import { useState, useMemo, useRef, useCallback, useEffect } from 'react'
import Box from '@mui/material/Box'
import Grid from '@mui/material/Grid'
import Stack from '@mui/material/Stack'
import { useOrganizationNames } from '@/hooks/useOrganizations'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import {
  indexChargingSitesColDefs,
  indexDefaultColDef
} from './components/_schema'
import { useGetAllChargingSites } from '@/hooks/useChargingSite'
import ChargingSitesMap from './components/ChargingSitesMap'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import type {
  BCGridQueryData,
  BCGridRow,
  BCPaginationOptions
} from '@/components/BCDataGrid/types'
import type { AgGridReact } from 'ag-grid-react'
import type { RowClickedEvent } from 'ag-grid-community'
import type { ChargingSiteRecord } from './types'
import type { HTMLAttributes } from 'react'
import type { FilterSelectConfig } from '@/components/FilterToolbar/FilterToolbar'
import type { FilterToolbarPill } from '@/components/FilterToolbar/filterUtils'

interface ChargingSiteOrganization {
  organizationId: number
  name: string
  orgType?: string
  org_type?: string
  orgTypes?: string[]
}

const isChargingSiteOrganization = (
  option: unknown
): option is ChargingSiteOrganization =>
  typeof option === 'object' && option !== null && 'organizationId' in option

interface OutletAlertContext {
  alertRef?: React.MutableRefObject<FloatingAlertHandle | null>
}

declare global {
  interface Window {
    navigateToFSEProcessing?: (siteId: string) => void
  }
}

const EXCLUDED_ORG_TYPES = new Set([
  'exempted_supplier',
  'fuel_producer',
  'initiative_agreement_holder'
])

export const ChargingSitesList = () => {
  const navigate = useNavigate()
  const location = useLocation()
  const outletContext = useOutletContext<OutletAlertContext>() || {}
  const alertRef = outletContext?.alertRef
  const { t } = useTranslation(['chargingSite'])
  const { data: currentUser, hasAnyRole } = useCurrentUser()
  const isIDIR = hasAnyRole(...govRoles)

  // Setup global navigation function for FSE processing
  useEffect(() => {
    if (isIDIR) {
      window.navigateToFSEProcessing = (siteId) => {
        navigate(
          ROUTES.CHARGING_SITES.EQUIPMENT_PROCESSING.replace(':siteId', siteId)
        )
      }
    }

    return () => {
      if (window.navigateToFSEProcessing) {
        delete window.navigateToFSEProcessing
      }
    }
  }, [navigate, isIDIR])
  const gridRef = useRef<
    (AgGridReact<BCGridRow> & { clearFilters?: () => void }) | null
  >(null)

  // Enhanced state management with caching
  const [selectedOrg, setSelectedOrg] = useState<{
    id: number | null
    label: string | null
  }>(() => {
    // Try to restore from sessionStorage on initial load
    const cached = sessionStorage.getItem('selectedOrganization')
    if (cached) {
      try {
        return JSON.parse(cached)
      } catch {
        return { id: null, label: null }
      }
    }
    return { id: null, label: null }
  })

  const [paginationOptions, setPaginationOptions] =
    useState<BCPaginationOptions>({
      page: 1,
      size: 10,
      sortOrders: [],
      filters: []
    })

  useEffect(() => {
    if (!alertRef?.current || !location.state?.message) {
      return
    }

    alertRef.current.triggerAlert({
      message: location.state.message,
      severity: location.state.severity || 'success'
    })

    navigate(location.pathname, { replace: true })
  }, [alertRef, location.pathname, location.state, navigate])

  const handleNewSite = () => {
    navigate(ROUTES.REPORTS.CHARGING_SITE.ADD)
  }

  const organizationId = currentUser?.organization?.organizationId
  const isOnNestedRoute =
    location.pathname !== ROUTES.REPORTS.CHARGING_SITE.INDEX

  const { data: orgNames = [], isLoading: orgLoading } =
    useOrganizationNames<ChargingSiteOrganization>(
      null,
      { orgFilter: 'all' },
      { enabled: isIDIR }
    )

  const filteredOrgNames = useMemo(
    () =>
      (orgNames || []).filter((org) => {
        // Multi-type orgs (#4565): include the org if any of its types is
        // not excluded; fall back to the legacy single type.
        const orgTypeKeys = (
          org?.orgTypes?.length ? org.orgTypes : [org?.orgType || org?.org_type]
        )
          .filter(Boolean)
          .map((key) => String(key).toLowerCase())
        return (
          orgTypeKeys.length === 0 ||
          orgTypeKeys.some((key) => !EXCLUDED_ORG_TYPES.has(key))
        )
      }),
    [orgNames]
  )

  useEffect(() => {
    if (!selectedOrg.id) return
    const stillAvailable = filteredOrgNames.some(
      (org) => org.organizationId === selectedOrg.id
    )
    if (!stillAvailable) {
      setSelectedOrg({ id: null, label: null })
      sessionStorage.removeItem('selectedOrganization')
    }
  }, [filteredOrgNames, selectedOrg.id])

  const renderOrganizationOption = useCallback(
    (
      props: HTMLAttributes<HTMLLIElement> & { key: string },
      option: unknown
    ) => {
      return (
        <li {...props}>
          <Box display="flex" flexDirection="column">
            <BCTypography variant="body2">
              {isChargingSiteOrganization(option) ? option.name : ''}
            </BCTypography>
          </Box>
        </li>
      )
    },
    []
  )

  const onRowClicked = (params: RowClickedEvent<BCGridRow>) => {
    navigate(
      ROUTES.REPORTS.CHARGING_SITE.VIEW.replace(
        ':siteId',
        String(params.data?.chargingSiteId)
      )
    )
  }

  const orgIdToName = useMemo(() => {
    try {
      return Object.fromEntries(
        (filteredOrgNames || []).map((o) => [o.organizationId, o.name])
      )
    } catch {
      return {}
    }
  }, [filteredOrgNames])

  const idirColumnDefs = useMemo(
    () => indexChargingSitesColDefs(isIDIR, orgIdToName),
    [isIDIR, orgIdToName]
  )

  const apiPaginationOptions = useMemo(() => {
    const otherFilters = (paginationOptions?.filters || []).filter(
      (filter) => filter?.field !== 'organizationId'
    )

    const orgFilters =
      isIDIR && selectedOrg.id
        ? [
            {
              field: 'organizationId',
              filterType: 'number',
              type: 'equals',
              filter: selectedOrg.id
            }
          ]
        : []

    return {
      ...paginationOptions,
      filters: [...orgFilters, ...otherFilters]
    }
  }, [isIDIR, paginationOptions, selectedOrg.id])

  const queryData = useGetAllChargingSites(
    apiPaginationOptions,
    isIDIR,
    organizationId,
    {
      enabled: true
    }
  )
  const queryPayload = queryData.data as
    | {
        chargingSites?: ChargingSiteRecord[]
        pagination?: BCPaginationOptions
        total_count?: number
        [key: string]: unknown
      }
    | undefined
  const siteRows = queryPayload?.chargingSites ?? []
  const gridQueryData: BCGridQueryData<BCGridRow> = {
    data: { ...queryPayload, chargingSites: siteRows },
    error: queryData.error,
    isError: queryData.isError,
    isLoading: queryData.isLoading
  }

  // Enhanced organization change handler with caching
  const handleOrganizationChange = useCallback(
    (_event: unknown, option: ChargingSiteOrganization | null) => {
      const id = option?.organizationId || null
      const label = option?.name || null
      const newSelectedOrg = { id, label }

      // Update state
      setSelectedOrg(newSelectedOrg)

      // Cache the selection in sessionStorage
      if (id && label) {
        sessionStorage.setItem(
          'selectedOrganization',
          JSON.stringify(newSelectedOrg)
        )
      } else {
        sessionStorage.removeItem('selectedOrganization')
      }

      // Reset pagination but preserve existing grid filters
      setPaginationOptions((prev) => ({
        ...prev,
        page: 1
      }))
    },
    []
  )

  const handleClearFilters = useCallback(() => {
    setPaginationOptions({ page: 1, size: 10, sortOrders: [], filters: [] })
    setSelectedOrg({ id: null, label: null })

    // Clear cached selection
    sessionStorage.removeItem('selectedOrganization')

    try {
      gridRef.current?.clearFilters?.()
    } catch {
      // no-op
    }
  }, [])

  // Find the selected organization object for the Autocomplete value
  const selectedOrgOption = useMemo(() => {
    if (!selectedOrg.id || !filteredOrgNames.length) return null
    return (
      filteredOrgNames.find((org) => org.organizationId === selectedOrg.id) ||
      null
    )
  }, [selectedOrg.id, filteredOrgNames])

  const filterToolbarConfig = useMemo(() => {
    if (!isIDIR) return null

    const selectFilters: FilterSelectConfig[] = [
      {
        id: 'organization',
        label: t('filtersLabel'),
        placeholder: t('selectOrgPlaceholder', 'Select organization'),
        value: selectedOrgOption,
        options: filteredOrgNames,
        onChange: (option: unknown) => {
          const selected = Array.isArray(option) ? option[0] : option
          handleOrganizationChange(
            null,
            isChargingSiteOrganization(selected) ? selected : null
          )
        },
        getOptionLabel: (option: unknown) =>
          isChargingSiteOrganization(option) ? option.name : '',
        renderOption: renderOrganizationOption,
        isLoading: orgLoading,
        width: 320,
        isOptionEqualToValue: (option: unknown, value: unknown) =>
          isChargingSiteOrganization(option) &&
          isChargingSiteOrganization(value) &&
          option.organizationId === value.organizationId
      }
    ]

    const additionalPills: FilterToolbarPill[] =
      selectedOrg.id && selectedOrg.label
        ? [
            {
              id: `organization-${selectedOrg.id}`,
              label: t('common:Organization', 'Organization'),
              value: selectedOrg.label,
              type: 'select',
              onRemove: () => handleOrganizationChange(null, null)
            }
          ]
        : []

    return {
      selectFilters,
      additionalPills
    }
  }, [
    filteredOrgNames,
    handleOrganizationChange,
    isIDIR,
    orgLoading,
    renderOrganizationOption,
    selectedOrg.id,
    selectedOrg.label,
    selectedOrgOption,
    t
  ])

  // Show nested route component when on nested route
  if (isOnNestedRoute) {
    return <Outlet />
  }

  return (
    <>
      <BCTypography variant="h5" color="primary">
        {isIDIR ? t('chargingSitesTitle') : t('mngTitle')}
      </BCTypography>
      <BCTypography variant="body2" color="text.secondary" my={2}>
        {isIDIR ? t('csDescription') : t('mngCSdescription')}
      </BCTypography>
      <Grid container spacing={2} alignItems="center">
        <Grid item xs={12} lg={7}>
          <Stack spacing={1} direction="row">
            {!isIDIR && (
              <BCButton
                id="new-site-button"
                variant="contained"
                size="small"
                color="primary"
                onClick={handleNewSite}
              >
                <BCTypography variant="subtitle2">
                  {t('newSiteBtn')}
                </BCTypography>
              </BCButton>
            )}
          </Stack>
        </Grid>
      </Grid>
      <BCBox component="div" sx={{ mt: 2, height: '100%', width: '100%' }}>
        <BCGridViewer
          gridRef={gridRef}
          gridKey="idir-charging-sites-grid"
          onRowClicked={onRowClicked}
          columnDefs={idirColumnDefs}
          defaultColDef={indexDefaultColDef}
          queryData={gridQueryData}
          dataKey="chargingSites"
          paginationOptions={paginationOptions}
          onPaginationChange={setPaginationOptions}
          getRowId={(p) =>
            String(
              p.data?.groupUuid ||
                p.data?.siteCode ||
                p.data?.chargingSiteId ||
                p.data?.id
            )
          }
          filterToolbarConfig={filterToolbarConfig || undefined}
          onClearFilters={handleClearFilters}
        />
      </BCBox>
      <ChargingSitesMap sites={siteRows} showLegend={false} height={500} />
    </>
  )
}
