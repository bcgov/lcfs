import type { ColDef } from 'ag-grid-community'
import type { TFunction } from 'i18next'
import {
  BCDateFloatingFilter,
  BCSelectFloatingFilter
} from '@/components/BCDataGrid/components'
import {
  useInitiativeAgreementAnalysts,
  useInitiativeAgreementStatuses
} from '@/hooks/useInitiativeAgreements'
import { DAAssignedAnalystCell } from './components/DAAssignedAnalystCell'
import { dateFormatter, numberFormatter } from '@/utils/formatters'
import { reviewStatusLabel } from './submissionStatus'
import {
  InitiativeAgreementStatusRenderer,
  LastCommentRenderer
} from './components/AgreementGridRenderers'

type InitiativeAgreementGridRow = {
  lifecycleStatus?: { status?: string }
  organization?: { name?: string }
  actionNumber?: number | string
  initiativeAgreementId?: number | string
  currentStatus?: { status?: string }
  submissionStatus?: string | null
  submissionSubStatus?: string | null
  assignedAnalyst?: { userProfileId?: number | string }
  lastComment?: { fullName?: string; comment?: string }
  creditAllocation?: number | null
  [key: string]: unknown
}

// Column definitions staged for the agreements index grid (#4833). Field
// names follow the camelCase wire format of the initiative_agreement model;
// the list endpoint arrives with the agreement-management API.

// Status chip colours are provisional until the PO confirms the status
// vocabulary (statuses are seed data on initiative_agreement_status).
export const TEXT_FILTER_PARAMS = {
  filterOptions: ['contains', 'startsWith', 'equals'],
  buttons: ['clear']
}

const DATE_FILTER_PARAMS = {
  filterOptions: ['inRange', 'equals', 'lessThan', 'greaterThan'],
  defaultOption: 'inRange',
  buttons: ['clear']
}

const DATE_FLOATING_FILTER_PARAMS = {
  initialFilterType: 'equals'
}

const NUMBER_FILTER_PARAMS = {
  // inRange is left out: the list endpoint takes a single filter value.
  filterOptions: [
    'equals',
    'notEqual',
    'greaterThan',
    'greaterThanOrEqual',
    'lessThan',
    'lessThanOrEqual'
  ],
  buttons: ['clear']
}

// Whole credits with thousands separators, right aligned; calculated by the
// list endpoint from the designated actions (#5339).
const creditCol = (
  field: ColDef<InitiativeAgreementGridRow>['field'],
  headerName: string
): ColDef<InitiativeAgreementGridRow> => ({
  field,
  headerName,
  type: 'numericColumn',
  valueFormatter: (params) => numberFormatter(params, false, 0),
  filter: 'agNumberColumnFilter',
  filterParams: NUMBER_FILTER_PARAMS,
  minWidth: 150
})

const dateCol = (
  field: ColDef<InitiativeAgreementGridRow>['field'],
  headerName: string
): ColDef<InitiativeAgreementGridRow> => ({
  field,
  headerName,
  valueFormatter: dateFormatter,
  filter: 'agDateColumnFilter',
  filterParams: DATE_FILTER_PARAMS,
  floatingFilterComponent: BCDateFloatingFilter,
  floatingFilterComponentParams: DATE_FLOATING_FILTER_PARAMS,
  suppressFloatingFilterButton: true,
  minWidth: 140
})

// A proponent's grid holds one organization, so the column would show
// the same value in every row and its filter would filter nothing (#4893).
export const proponentInitiativeAgreementColDefs = (
  t: TFunction
): ColDef<InitiativeAgreementGridRow>[] =>
  initiativeAgreementColDefs(t).filter(
    (colDef) => colDef.field !== 'organization.name'
  )

export const initiativeAgreementColDefs = (
  t: TFunction
): ColDef<InitiativeAgreementGridRow>[] => [
  {
    field: 'lifecycleStatus.status',
    headerName: t('initiativeAgreement:columns.status'),
    cellRenderer: InitiativeAgreementStatusRenderer,
    valueGetter: (params) => params.data?.lifecycleStatus?.status,
    minWidth: 140,
    sortable: false,
    floatingFilterComponent: BCSelectFloatingFilter,
    floatingFilterComponentParams: {
      valueKey: 'status',
      labelKey: 'status',
      optionsQuery: useInitiativeAgreementStatuses
    },
    suppressFloatingFilterButton: true
  },
  {
    field: 'organization.name',
    headerName: t('initiativeAgreement:columns.organization'),
    valueGetter: (params) => params.data?.organization?.name,
    minWidth: 200,
    filter: 'agTextColumnFilter',
    filterParams: TEXT_FILTER_PARAMS
  },
  {
    field: 'iaCode',
    headerName: t('initiativeAgreement:columns.iaName'),
    minWidth: 150,
    filter: 'agTextColumnFilter',
    filterParams: TEXT_FILTER_PARAMS
  },
  {
    field: 'lastComment',
    headerName: t('initiativeAgreement:columns.comments'),
    cellRenderer: LastCommentRenderer,
    sortable: false,
    filter: false,
    minWidth: 120
  },
  creditCol('awardedCredits', t('initiativeAgreement:columns.awardedCredits')),
  creditCol('totalCredits', t('initiativeAgreement:columns.totalCredits')),
  dateCol('agreementStartDate', t('initiativeAgreement:columns.startDate')),
  dateCol('agreementEndDate', t('initiativeAgreement:columns.endDate'))
]

// No sort column is shown by default; the list endpoint falls back to the
// most recently updated agreements first.
export const defaultSortModel: { field: string; direction: 'asc' | 'desc' }[] =
  []

// Column definitions for the designated actions grid on the agreement
// detail page (#4896). The ID renders as "DA{n}-IA{agreement}", matching
// the wireframe; the analyst column assigns inline for managers and
// directors and its floating filter sends the analyst's id.
// The module-wide tab (#5078) reuses the agreement grid's columns, with
// the ID read off each row's own agreement. The analyst column is shared
// too (#5197): the same cell, assignment mutation and server-side filter
// apply, since the endpoint serves the same row shape across agreements.
// Its rows come from many agreements, so the agreement's organization and
// code follow the ID (#5203).
const parentAgreementColDefs = (
  t: TFunction
): ColDef<InitiativeAgreementGridRow>[] => [
  {
    field: 'organization.name',
    headerName: t('initiativeAgreement:actions.columns.organization'),
    valueGetter: (params) => params.data?.organization?.name,
    minWidth: 180,
    filter: 'agTextColumnFilter',
    filterParams: TEXT_FILTER_PARAMS
  },
  {
    field: 'iaCode',
    headerName: t('initiativeAgreement:actions.columns.iaName'),
    minWidth: 130,
    filter: 'agTextColumnFilter',
    filterParams: TEXT_FILTER_PARAMS
  }
]

export const allDesignatedActionColDefs = (
  t: TFunction
): ColDef<InitiativeAgreementGridRow>[] =>
  designatedActionColDefs(t, null).flatMap((colDef) =>
    colDef.colId === 'actionNumber'
      ? [colDef, ...parentAgreementColDefs(t)]
      : [colDef]
  )

export const designatedActionColDefs = (
  t: TFunction,
  initiativeAgreementId: number | null
): ColDef<InitiativeAgreementGridRow>[] => [
  {
    colId: 'actionNumber',
    field: 'actionNumber',
    headerName: t('initiativeAgreement:actions.columns.id'),
    // On the agreement's own grid the agreement is fixed; on the module-
    // wide tab each row carries its own.
    valueGetter: (params) =>
      `DA${params.data?.actionNumber}-IA${
        initiativeAgreementId ?? params.data?.initiativeAgreementId
      }`,
    minWidth: 120,
    filter: false
  },
  {
    field: 'name',
    headerName: t('initiativeAgreement:actions.columns.name'),
    minWidth: 240,
    flex: 1,
    filter: 'agTextColumnFilter',
    filterParams: TEXT_FILTER_PARAMS,
    // During a change order IDIR sees how each action stands in it (#5555).
    valueGetter: ({ data }) =>
      data?.changeOrderState
        ? `${data?.name} (${t(
            `initiativeAgreement:changeOrder.state.${data.changeOrderState}`
          )})`
        : data?.name
  },
  {
    // Same source as the detail page's status chip, so the two can never
    // disagree (#4926). Sorting runs on the status's display_order server
    // side: workflow progression, not alphabet.
    colId: 'currentStatus',
    field: 'currentStatus',
    headerName: t('initiativeAgreement:actions.columns.status'),
    minWidth: 170,
    // The list endpoint filters on this same label.
    filter: 'agTextColumnFilter',
    filterParams: TEXT_FILTER_PARAMS,
    // Once evidence is submitted, the submission's status and, for IDIR,
    // its sub-status (#5755, #5757).
    valueGetter: ({ data }) => reviewStatusLabel(data)
  },
  {
    colId: 'assignedAnalyst',
    field: 'assignedAnalyst',
    headerName: t('initiativeAgreement:actions.columns.assignedAnalyst'),
    minWidth: 180,
    sortable: false,
    valueGetter: ({ data }) => data?.assignedAnalyst?.userProfileId ?? '',
    cellRenderer: DAAssignedAnalystCell,
    filter: 'agTextColumnFilter',
    floatingFilterComponent: BCSelectFloatingFilter,
    floatingFilterComponentParams: {
      optionsQuery: useInitiativeAgreementAnalysts,
      valueKey: 'userProfileId',
      labelKey: 'fullName'
    },
    suppressFloatingFilterButton: true
  },
  {
    field: 'lastComment',
    headerName: t('initiativeAgreement:actions.columns.lastComment'),
    minWidth: 140,
    sortable: false,
    filter: false,
    valueGetter: ({ data }) => data?.lastComment?.fullName || '',
    cellRenderer: LastCommentRenderer
  },
  {
    field: 'creditAllocation',
    headerName: t('initiativeAgreement:actions.columns.creditsToBeIssued'),
    minWidth: 200,
    filter: false,
    valueFormatter: ({ value }) =>
      value != null
        ? t('initiativeAgreement:actions.upToCredits', {
            count: value.toLocaleString()
          })
        : '',
    valueGetter: ({ data }) => data?.creditAllocation
  },
  {
    // The completion date from the agreement's schedule (#5203).
    ...dateCol(
      'specifiedDate',
      t('initiativeAgreement:actions.columns.dateForCompletion')
    ),
    minWidth: 160
  },
  {
    ...dateCol(
      'updateDate',
      t('initiativeAgreement:actions.columns.lastUpdated')
    )
  }
]
