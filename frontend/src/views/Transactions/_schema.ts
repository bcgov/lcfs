import type { ColDef, ValueFormatterParams } from 'ag-grid-community'
import {
  numberFormatter,
  currencyFormatter,
  dateFormatter,
  spacesFormatter,
  formatTransactionId,
  parseTransactionIdNumber
} from '@/utils/formatters'
import { TransactionStatusRenderer } from '@/utils/grid/cellRenderers'
import { BCSelectFloatingFilter } from '@/components/BCDataGrid/components/Filters/BCSelectFloatingFilter'
import { BCDateFloatingFilter } from '@/components/BCDataGrid/components/Filters/BCDateFloatingFilter'
import { useTransactionStatuses } from '@/hooks/useTransactions'
import type { BCGridRow } from '@/components/BCDataGrid/types'

const transactionTypeFormatter = (
  params: ValueFormatterParams<BCGridRow, unknown>
): string => {
  const transactionType =
    typeof params.data?.transactionType === 'string'
      ? params.data.transactionType
      : undefined
  const displayType =
    transactionType === 'StandaloneTransaction'
      ? 'Legacy Transaction'
      : transactionType
        ? spacesFormatter({ value: transactionType }) || ''
        : ''
  const suffix =
    typeof params.data?.description === 'string'
      ? params.data.description
      : undefined
  return suffix ? `${displayType} - ${suffix}` : displayType
}

export const transactionsColDefs = (
  t: (key: string) => string
): ColDef<BCGridRow>[] => [
  {
    colId: 'status',
    field: 'status',
    headerName: t('txn:txnColLabels.status'),
    cellRenderer: TransactionStatusRenderer,
    cellClass: 'vertical-middle',
    floatingFilterComponent: BCSelectFloatingFilter,
    floatingFilterComponentParams: {
      valueKey: 'status',
      labelKey: 'status',
      optionsQuery: useTransactionStatuses
    },
    filterParams: {
      textFormatter: (value: string) => value.toLowerCase(),
      textCustomComparator: (
        _filter: string,
        value: string,
        filterText: string
      ) => {
        // Split the filter text by comma and trim each value
        const filterValues = filterText
          .split(',')
          .map((text) => text.trim().toLowerCase())

        const cleanValue = value.toLowerCase()

        // Return true if the value matches any of the filter values
        return filterValues.some((filterValue) =>
          cleanValue.includes(filterValue)
        )
      },
      buttons: ['clear']
    },
    suppressFloatingFilterButton: true,
    minWidth: 150
  },
  {
    colId: 'transactionId',
    field: 'transactionId',
    headerName: t('txn:txnColLabels.txnId'),
    minWidth: 130,
    valueGetter: (params) => {
      const transactionType =
        typeof params.data?.transactionType === 'string'
          ? params.data.transactionType
          : undefined
      const transactionId =
        typeof params.data?.transactionId === 'string' ||
        typeof params.data?.transactionId === 'number'
          ? params.data.transactionId
          : undefined
      return formatTransactionId(transactionType, transactionId)
    },
    filterParams: {
      buttons: ['clear']
    },
    comparator: (valueA, valueB) => {
      const left =
        typeof valueA === 'string' || typeof valueA === 'number'
          ? valueA
          : undefined
      const right =
        typeof valueB === 'string' || typeof valueB === 'number'
          ? valueB
          : undefined
      return parseTransactionIdNumber(right) - parseTransactionIdNumber(left)
    }
  },
  {
    colId: 'compliancePeriod',
    field: 'compliancePeriod',
    headerName: t('txn:txnColLabels.compliancePeriod'),
    minWidth: 150,
    valueGetter: (params) => {
      return params.data?.compliancePeriod || 'N/A'
    },
    filter: true,
    filterParams: {
      filterOptions: ['startsWith'],
      buttons: ['clear']
    }
  },
  {
    colId: 'transactionType',
    field: 'transactionType',
    headerName: t('txn:txnColLabels.type'),
    valueFormatter: transactionTypeFormatter,
    filter: true, // Enable filtering
    filterParams: {
      textFormatter: (value: string) => value.replace(/\s+/g, '').toLowerCase(),
      textCustomComparator: (
        _filter: string,
        value: string,
        filterText: string
      ) => {
        // Remove spaces and convert both to lowercase for comparison
        const cleanFilterText = filterText.replace(/\s+/g, '').toLowerCase()
        const cleanValue = value.replace(/\s+/g, '').toLowerCase()
        return cleanValue.includes(cleanFilterText)
      },
      buttons: ['clear']
    },
    floatingFilterComponent: BCSelectFloatingFilter,
    floatingFilterComponentParams: {
      valueKey: 'type',
      labelKey: 'transactionType',
      optionsQuery: () => ({
        data: [
          { transactionType: 'Compliance Report', type: 'ComplianceReport' },
          { transactionType: 'Admin Adjustment', type: 'AdminAdjustment' },
          { transactionType: 'Transfer', type: 'Transfer' },
          {
            transactionType: 'Initiative Agreement',
            type: 'InitiativeAgreement'
          },
          {
            transactionType: 'Legacy Transaction',
            type: 'StandaloneTransaction'
          },
          { transactionType: 'Aggregator Issuance', type: 'AggregatorIssuance' }
        ],
        isLoading: false
      })
    },
    suppressFloatingFilterButton: true,
    minWidth: 470,
    flex: 2
  },
  {
    colId: 'fromOrganization',
    field: 'fromOrganization',
    headerName: t('txn:txnColLabels.organizationFrom'),
    minWidth: 300,
    flex: 2,
    valueGetter: (params) => {
      return (
        (typeof params.data?.fromOrganization === 'string'
          ? params.data.fromOrganization
          : null) || 'N/A'
      )
    },
    filterParams: {
      buttons: ['clear']
    }
  },
  {
    colId: 'toOrganization',
    field: 'toOrganization',
    headerName: t('txn:txnColLabels.organizationTo'),
    minWidth: 300,
    flex: 2,
    filterParams: {
      buttons: ['clear']
    }
  },
  {
    colId: 'quantity',
    field: 'quantity',
    headerName: t('txn:txnColLabels.quantity'),
    valueFormatter: numberFormatter,
    minWidth: 140,
    filter: 'agNumberColumnFilter',
    filterParams: {
      filterOptions: ['startsWith'],
      buttons: ['clear']
    }
  },
  {
    colId: 'pricePerUnit',
    field: 'pricePerUnit',
    headerName: t('txn:txnColLabels.pricePerUnit'),
    valueFormatter: (params) =>
      currencyFormatter({ value: params.value }) ?? '',
    minWidth: 190,
    valueGetter: (params) => {
      const value = params.data?.pricePerUnit
      return value !== null && value !== undefined ? value : 'N/A'
    },
    filter: 'agNumberColumnFilter',
    filterParams: {
      filterOptions: ['startsWith'],
      buttons: ['clear']
    }
  },
  {
    colId: 'updateDate',
    field: 'updateDate',
    headerName: t('txn:txnColLabels.updateDate'),
    valueFormatter: dateFormatter,
    minWidth: 250,
    filter: 'agDateColumnFilter',
    filterParams: {
      filterOptions: ['inRange', 'equals', 'lessThan', 'greaterThan'],
      defaultOption: 'inRange',
      comparator: (filterDate: Date, cellValue: string) => {
        const cellDate = new Date(cellValue).setHours(0, 0, 0, 0)
        const filterDateOnly = new Date(filterDate).setHours(0, 0, 0, 0)

        if (cellDate < filterDateOnly) {
          return -1 // Cell date is before the filter date
        } else if (cellDate > filterDateOnly) {
          return 1 // Cell date is after the filter date
        } else {
          return 0 // Dates are the same (ignoring time)
        }
      },
      browserDatePicker: true, // Uses the browser's date picker if available
      buttons: ['clear']
    },
    floatingFilterComponent: BCDateFloatingFilter,
    suppressFloatingFilterButton: true
  }
]

export const defaultSortModel = [{ field: 'updateDate', direction: 'desc' }]
