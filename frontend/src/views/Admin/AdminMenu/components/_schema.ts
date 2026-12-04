import type { TFunction } from 'i18next'
import type { ColDef, ValueGetterParams } from 'ag-grid-community'
import type { BCGridRow } from '@/components/BCDataGrid/types'

import {
  dateFormatter,
  phoneNumberFormatter,
  timezoneFormatter
} from '@/utils/formatters'
import {
  LoginStatusRenderer,
  RoleRenderer,
  StatusRenderer
} from '@/utils/grid/cellRenderers'
import { createCopyRowActionColumn } from '@/utils/grid/copyRowActionColumn'
import { roles } from '@/constants/roles'
import '@/hooks/useRole'
import { BCSelectFloatingFilter } from '@/components/BCDataGrid/components/Filters/BCSelectFloatingFilter'
import { BCDateFloatingFilter } from '@/components/BCDataGrid/components/Filters/BCDateFloatingFilter'
import { RoleSelectFloatingFilter } from './RoleSelectFloatingFilter'
import {
  COMPLIANCE_REPORT_STATUSES,
  TRANSACTION_STATUSES,
  TRANSACTION_TYPES,
  TRANSFER_STATUSES
} from '@/constants/statuses'

export type AdminUserGridRow = BCGridRow & {
  userProfileId: number | string
  firstName: string
  lastName: string
  isActive: boolean
  roles: { name: string }[]
  organization: { organizationId: number }
}
export type AdminActivityGridRow = BCGridRow & {
  actionTaken: string
  transactionType: string
  transactionId: string | number
  compliancePeriod: string | number
  createDate?: string
}
export type AdminUserLoginHistoryGridRow = BCGridRow & {
  userLoginHistoryId: number | string
  isLoginSuccessful: boolean
  createDate: string
}
export type AdminAuditLogGridRow = BCGridRow & {
  auditLogId: number
  createUser?: string | null
  tableName: string
  operation: string
  rowId: number | string
  changedFields?: string
  createDate: string
}

export const usersColumnDefs = (t: TFunction): ColDef<AdminUserGridRow>[] => [
  {
    colId: 'firstName',
    field: 'firstName',
    minWidth: 200,
    headerName: t('admin:userColLabels.userName'),
    valueGetter: (params: ValueGetterParams<AdminUserGridRow>) => {
      const row = params.data!
      return row.firstName + ' ' + row.lastName
    }
  },
  {
    colId: 'role',
    field: 'role',
    headerName: t('admin:userColLabels.role'),
    valueGetter: (params: ValueGetterParams<AdminUserGridRow>) => {
      const row = params.data!
      return row.isActive ? row.roles.map((role) => role.name).join(', ') : ''
    },
    sortable: false,
    suppressHeaderMenuButton: true,
    filterParams: {
      textMatcher: (filter: { filterText: string; value: string }) => {
        const filterTextArray = filter.filterText.split(',')
        const filterValueArray = filter.value.split(',')
        const existsInFilterText = filterTextArray.some((value) =>
          filterValueArray.includes(value.trim())
        )
        const existsInFilterValue = filterValueArray.some((value) =>
          filterTextArray.includes(value.trim())
        )
        return existsInFilterText || existsInFilterValue
      },
      suppressFilterButton: true
    },
    suppressFloatingFilterButton: true,
    floatingFilterComponent: RoleSelectFloatingFilter,
    floatingFilterComponentParams: {
      params: 'government_roles_only=true',
      valueKey: 'name',
      labelKey: 'name'
    },
    minWidth: 300,
    cellRenderer: RoleRenderer,
    cellClass: 'vertical-middle'
  },
  {
    colId: 'email',
    field: 'keycloakEmail',
    headerName: t('admin:userColLabels.email'),
    minWidth: 300
  },
  {
    colId: 'phone',
    field: 'phone',
    headerName: t('admin:userColLabels.phone'),
    valueFormatter: phoneNumberFormatter,
    filter: 'agTextColumnFilter',
    minWidth: 120
  },
  {
    colId: 'isActive',
    field: 'isActive',
    headerName: t('admin:userColLabels.status'),
    valueGetter: (params: ValueGetterParams<AdminUserGridRow>) =>
      params.data!.isActive,
    filterParams: {
      textMatcher: () => {
        return true
      }
    },
    cellRenderer: StatusRenderer,
    cellClass: 'vertical-middle',
    floatingFilterComponent: BCSelectFloatingFilter,
    floatingFilterComponentParams: {
      optionsQuery: () => ({
        data: [
          { id: 1, name: t('admin:userColLabels.active') },
          { id: 0, name: t('admin:userColLabels.inactive') }
        ],
        isLoading: false
      }),
      valueKey: 'name',
      labelKey: 'name'
    },
    minWidth: 120,
    suppressFloatingFilterButton: true
  },
  {
    colId: 'organizationId',
    field: 'organizationId',
    filter: 'agNumberColumnFilter',
    headerName: t('admin:OrgId'),
    valueGetter: (params: ValueGetterParams<AdminUserGridRow>) =>
      params.data!.organization.organizationId,
    hide: true
  },
  createCopyRowActionColumn(t, {
    copyValueGetters: {
      role: ({ data }: { data: AdminUserGridRow }) =>
        data.isActive
          ? data.roles
              .map((role) => role.name)
              .filter(
                (role) => role !== roles.government && role !== roles.supplier
              )
              .join(', ')
          : '',
      isActive: ({ data }: { data: AdminUserGridRow }) =>
        data.isActive
          ? t('admin:userColLabels.active')
          : t('admin:userColLabels.inactive')
    }
  })
]

const prefixMap: Record<string, string> = {
  Transfer: 'CT',
  AdminAdjustment: 'AA',
  InitiativeAgreement: 'IA',
  ComplianceReport: 'CR'
}

export const userActivityColDefs: ColDef<AdminActivityGridRow>[] = [
  {
    colId: 'actionTaken',
    field: 'actionTaken',
    headerName: 'Action taken',
    floatingFilterComponent: BCSelectFloatingFilter,
    floatingFilterComponentParams: {
      valueKey: 'action',
      labelKey: 'action',
      optionsQuery: () => {
        const allStatuses = [
          ...Object.values(TRANSFER_STATUSES)
            .filter((value) => value !== 'New' && value !== 'Draft')
            .map((value) => ({ action: value })),
          ...Object.values(TRANSACTION_STATUSES)
            .filter((value) => value !== 'New' && value !== 'Draft')
            .map((value) => ({ action: value })),
          ...[
            COMPLIANCE_REPORT_STATUSES.SUBMITTED,
            COMPLIANCE_REPORT_STATUSES.ANALYST_ADJUSTMENT,
            COMPLIANCE_REPORT_STATUSES.RECOMMENDED_BY_ANALYST,
            COMPLIANCE_REPORT_STATUSES.RECOMMENDED_BY_MANAGER,
            COMPLIANCE_REPORT_STATUSES.ASSESSED,
            COMPLIANCE_REPORT_STATUSES.EXEMPTED,
            COMPLIANCE_REPORT_STATUSES.REJECTED,
            COMPLIANCE_REPORT_STATUSES.SUPPLEMENTAL_REQUESTED,
            'Not recommended by analyst',
            'Not recommended by manager'
          ].map((value) => ({ action: value }))
        ]

        const deduplicatedStatuses = Array.from(
          new Set(allStatuses.map((item) => item.action))
        ).map((action) => ({ action }))

        return {
          data: deduplicatedStatuses,
          isLoading: false
        }
      }
    },
    suppressFloatingFilterButton: true
  },
  {
    colId: 'transactionType',
    field: 'transactionType',
    headerName: 'Transaction type',
    floatingFilterComponent: BCSelectFloatingFilter,
    floatingFilterComponentParams: {
      valueKey: 'value',
      labelKey: 'label',
      optionsQuery: () => ({
        data: [
          ...Object.values(TRANSACTION_TYPES).map((value) => ({
            label: value.replace(/([A-Z])/g, ' $1').trim(),
            value
          }))
        ],
        isLoading: false
      })
    },
    suppressFloatingFilterButton: true
  },
  {
    colId: 'transactionId',
    field: 'transactionId',
    headerName: 'Transaction ID',
    valueGetter: (params: ValueGetterParams<AdminActivityGridRow>) => {
      const data = params.data!
      const transactionType = data.transactionType
      const prefix = prefixMap[transactionType] || ''
      return `${prefix}${data.transactionId}`
    }
  },
  {
    colId: 'createDate',
    field: 'createDate',
    headerName: 'Date',
    valueFormatter: dateFormatter,
    floatingFilterComponent: BCDateFloatingFilter,
    suppressFloatingFilterButton: true
  },
  {
    colId: 'user',
    field: 'user',
    headerName: 'User',
    minWidth: 420,
    filter: 'agTextColumnFilter'
  }
]

export const userLoginHistoryColDefs = (
  t: TFunction
): ColDef<AdminUserLoginHistoryGridRow>[] => [
  {
    field: 'userLoginHistoryId',
    headerName: t('admin:userLoginHistoryColLabels.userLoginHistoryId'),
    cellDataType: 'number',
    filter: 'agNumberColumnFilter',
    filterParams: {
      filterOptions: ['startsWith'],
      buttons: ['clear']
    }
  },
  {
    field: 'keycloakEmail',
    headerName: t('admin:userLoginHistoryColLabels.keycloakEmail')
  },
  {
    field: 'externalUsername',
    headerName: t('admin:userLoginHistoryColLabels.externalUsername')
  },
  {
    field: 'isLoginSuccessful',
    headerName: t('admin:userLoginHistoryColLabels.isLoginSuccessful'),
    cellRenderer: LoginStatusRenderer,
    valueGetter: (params: ValueGetterParams<AdminUserLoginHistoryGridRow>) =>
      params.data!.isLoginSuccessful,
    filterParams: {
      textMatcher: () => {
        return true
      }
    },
    floatingFilterComponent: BCSelectFloatingFilter,
    floatingFilterComponentParams: {
      optionsQuery: () => ({
        data: [
          { id: 1, name: 'Success' },
          { id: 0, name: 'Failed' }
        ],
        isLoading: false
      }),
      valueKey: 'name',
      labelKey: 'name'
    },
    suppressFloatingFilterButton: true
  },
  {
    field: 'loginErrorMessage',
    headerName: t('admin:userLoginHistoryColLabels.loginErrorMessage')
  },
  {
    field: 'createDate',
    headerName: t('admin:userLoginHistoryColLabels.createDate'),
    cellDataType: 'dateString',
    valueFormatter: timezoneFormatter,
    floatingFilterComponent: BCDateFloatingFilter,
    suppressFloatingFilterButton: true
  }
]

export const defaultSortModel = [{ field: 'createDate', direction: 'desc' }]

export const auditLogColDefs = (
  t: TFunction
): ColDef<AdminAuditLogGridRow>[] => [
  {
    colId: 'createUser',
    field: 'createUser',
    headerName: t('admin:auditLogColLabels.userId'),
    minWidth: 150,
    sortable: true,
    filter: 'agTextColumnFilter'
  },
  {
    colId: 'tableName',
    field: 'tableName',
    headerName: t('admin:auditLogColLabels.tableName'),
    minWidth: 150,
    sortable: true,
    filter: 'agTextColumnFilter'
  },
  {
    colId: 'operation',
    field: 'operation',
    headerName: t('admin:auditLogColLabels.operation'),
    minWidth: 150,
    sortable: true,
    filter: 'agTextColumnFilter'
  },
  {
    colId: 'rowId',
    field: 'rowId',
    headerName: t('admin:auditLogColLabels.rowId'),
    minWidth: 100,
    sortable: true,
    cellDataType: 'number',
    filter: 'agNumberColumnFilter',
    filterParams: {
      filterOptions: ['startsWith'],
      buttons: ['clear']
    }
  },
  {
    colId: 'changedFields',
    field: 'changedFields',
    headerName: t('admin:auditLogColLabels.changedFields'),
    minWidth: 300,
    sortable: false,
    filter: false
  },
  {
    colId: 'createDate',
    field: 'createDate',
    cellDataType: 'dateString',
    headerName: t('admin:auditLogColLabels.createDate'),
    flex: 1,
    valueGetter: ({ data }: ValueGetterParams<AdminAuditLogGridRow>) =>
      data!.createDate || '',
    valueFormatter: timezoneFormatter,
    filter: 'agDateColumnFilter',
    filterParams: {
      filterOptions: ['equals', 'lessThan', 'greaterThan', 'inRange'],
      suppressAndOrCondition: true,
      buttons: ['clear']
    },
    floatingFilterComponent: BCDateFloatingFilter,
    suppressFloatingFilterButton: true
  }
]

export const defaultAuditLogSortModel = [
  { field: 'createDate', direction: 'desc' }
]
