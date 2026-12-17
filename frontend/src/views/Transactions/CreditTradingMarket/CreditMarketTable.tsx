import {
  useState,
  useRef,
  useCallback,
  useEffect,
  useMemo,
  forwardRef,
  useImperativeHandle
} from 'react'
import Box from '@mui/material/Box'
import '@/components/BCTypography'
import { BCGridViewer } from '@/components/BCDataGrid/BCGridViewer'
import { useTranslation } from 'react-i18next'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useCreditMarketListings } from '@/hooks/useOrganization'
import { creditMarketColDefs, defaultSortModel } from './_schema'
import type { CreditMarketListingData } from '@/hooks/useOrganization'
import type {
  BCGridRef,
  BCGridRow,
  BCPaginationOptions
} from '@/components/BCDataGrid/types'
import type {
  GetRowIdParams,
  RowClickedEvent,
  GridOptions
} from 'ag-grid-community'

export interface CreditMarketSelection {
  organizationId: number | string
  organizationName: string
}

export interface CreditMarketTableHandle {
  refreshListings: () => Promise<unknown>
}

interface CreditMarketTableProps {
  onRowSelect?: (row: CreditMarketSelection | null) => void
  selectedOrgId?: number | string | null
  gridRef?: BCGridRef
}

const initialPaginationOptions = {
  page: 1,
  size: 10,
  sortOrders: defaultSortModel,
  filters: []
}

export const CreditMarketTable = forwardRef<
  CreditMarketTableHandle,
  CreditMarketTableProps
>(
  (
    {
      onRowSelect,
      selectedOrgId = null,
      gridRef: externalGridRef
    }: CreditMarketTableProps = {},
    ref
  ) => {
    const { t } = useTranslation(['common', 'creditMarket'])
    const { data: currentUser } = useCurrentUser()
    const internalGridRef: BCGridRef = useRef(null)
    const gridRef = externalGridRef ?? internalGridRef

    const [paginationOptions, setPaginationOptions] = useState<
      BCPaginationOptions & { page: number; size: number }
    >(initialPaginationOptions)

    // Fetch real credit market listings
    const {
      data: creditMarketData,
      isLoading,
      isError,
      refetch: refetchListings,
      error
    } = useCreditMarketListings()

    // Transform and sort data - show current user's organization at top
    const sortedData = useMemo(() => {
      if (!creditMarketData) return []

      const userOrgId = currentUser?.organization?.organizationId

      // Transform API data to match frontend schema (no longer exclude current user's org)
      const transformedData = creditMarketData.map(
        (org: CreditMarketListingData) => ({
          id: org.organizationId,
          organizationName: org.organizationName,
          creditsToSell: org.creditsToSell,
          displayInCreditMarket: org.displayInCreditMarket,
          isSeller: org.creditMarketIsSeller,
          isBuyer: org.creditMarketIsBuyer,
          contactPerson: org.creditMarketContactName,
          email: org.creditMarketContactEmail,
          phone: org.creditMarketContactPhone
        })
      )

      // Sort with current user's organization at top, then alphabetically
      transformedData.sort((a, b) => {
        // If user has an organization, put it at the top
        if (userOrgId) {
          if (a.id === userOrgId) return -1 // a is user's org, put it first
          if (b.id === userOrgId) return 1 // b is user's org, put it first
        }
        // Otherwise, sort alphabetically
        return a.organizationName.localeCompare(b.organizationName)
      })

      return transformedData
    }, [creditMarketData, currentUser?.organization?.organizationId])

    const pagedData = useMemo(() => {
      const start = (paginationOptions.page - 1) * paginationOptions.size
      return sortedData.slice(start, start + paginationOptions.size)
    }, [paginationOptions.page, paginationOptions.size, sortedData])

    const getRowId = useCallback((params: GetRowIdParams<BCGridRow>) => {
      return `credit-market-${String(params.data.id)}`
    }, [])

    const selectionGridOptions = useMemo<GridOptions<BCGridRow> | undefined>(
      () =>
        onRowSelect
          ? {
              rowSelection: 'single',
              suppressRowClickSelection: false,
              rowMultiSelectWithClick: false
            }
          : undefined,
      [onRowSelect]
    )

    const handleRowClick = useCallback(
      (params: RowClickedEvent<BCGridRow>) => {
        if (!onRowSelect) return
        const data = params.data
        const clickedId = data?.id
        const organizationName = data?.organizationName
        if (
          (typeof clickedId !== 'string' && typeof clickedId !== 'number') ||
          typeof organizationName !== 'string' ||
          !clickedId
        )
          return

        if (selectedOrgId === clickedId) {
          if (params.api?.deselectAll) {
            params.api.deselectAll()
          }
          onRowSelect(null)
          return
        }

        if (params.api?.deselectAll) {
          params.api.deselectAll()
        }
        if (params.node?.setSelected) {
          params.node.setSelected(true)
        }
        onRowSelect({
          organizationId: clickedId,
          organizationName
        })
      },
      [onRowSelect, selectedOrgId]
    )

    useEffect(() => {
      if (!selectedOrgId && gridRef.current?.api?.deselectAll) {
        gridRef.current.api.deselectAll()
      }
    }, [gridRef, selectedOrgId])

    // Build query data structure for BCGridViewer
    const queryData = {
      data: {
        creditMarketListings: pagedData,
        pagination: {
          page: paginationOptions.page,
          size: paginationOptions.size,
          total: sortedData.length,
          totalPages: Math.ceil(sortedData.length / paginationOptions.size)
        }
      },
      isLoading,
      isError,
      error
    }

    useImperativeHandle(
      ref,
      () => ({
        refreshListings: () => refetchListings()
      }),
      [refetchListings]
    )

    return (
      <Box>
        <Box
          component="div"
          sx={{
            height: '100%',
            width: '100%',
            overflowX: 'auto',
            minWidth: '800px'
          }}
        >
          <BCGridViewer
            gridRef={gridRef}
            gridKey="credit-market-grid"
            gridOptions={selectionGridOptions}
            columnDefs={creditMarketColDefs((key, fallback) =>
              fallback === undefined ? t(key) : t(key, fallback)
            )}
            getRowId={getRowId}
            overlayNoRowsTemplate={t(
              'creditMarket:noListingsFound',
              'No credit market listings found'
            )}
            queryData={queryData}
            dataKey="creditMarketListings"
            paginationOptions={paginationOptions}
            onPaginationChange={(newPagination) =>
              setPaginationOptions((prev) => ({
                ...prev,
                ...newPagination
              }))
            }
            onRowClicked={onRowSelect ? handleRowClick : undefined}
          />
        </Box>
      </Box>
    )
  }
)

CreditMarketTable.displayName = 'CreditMarketTable'
