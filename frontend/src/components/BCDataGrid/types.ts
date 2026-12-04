import type { AgGridReact } from 'ag-grid-react'
import type { UseQueryResult } from '@tanstack/react-query'
import type {
  CellEditingStoppedEvent,
  CellValueChangedEvent,
  ColDef,
  ColumnState,
  GetRowIdParams,
  GridOptions,
  RowDataTransaction
} from 'ag-grid-community'
import type { CSSProperties, MutableRefObject, ReactNode } from 'react'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import type { FilterSelectConfig } from '@/components/FilterToolbar/FilterToolbar'
import type { FilterToolbarPill } from '@/components/FilterToolbar/filterUtils'

export type BCGridRow = Record<string, unknown>

export interface BCPaginationFilter {
  field?: string
  type?: string
  filterType?: string
  filter?: unknown
  values?: unknown[]
  operator?: string
  [key: string]: unknown
}

export interface BCSortOrder {
  field?: string
  direction?: string
  [key: string]: unknown
}

export interface BCPaginationOptions {
  page?: number
  size?: number
  total?: number
  sortOrders?: BCSortOrder[]
  filters?: BCPaginationFilter[]
  [key: string]: unknown
}

export interface BCGridQueryData<TData extends BCGridRow = BCGridRow> {
  data?: {
    pagination?: BCPaginationOptions
    total_count?: number
    [key: string]: TData[] | BCPaginationOptions | number | undefined | unknown
  } | null
  error?: unknown
  isError?: boolean
  isLoading?: boolean
  [key: string]: unknown
}

export type BCGridQueryResult<TData extends BCGridRow = BCGridRow> = Pick<
  UseQueryResult<NonNullable<BCGridQueryData<TData>['data']>>,
  'data' | 'error' | 'isError' | 'isLoading'
>

export type BCGridRef<TData extends BCGridRow = BCGridRow> =
  MutableRefObject<AgGridReact<TData> | null>

export interface BCSaveButtonProps {
  enabled?: boolean
  text?: ReactNode
  confirmText?: ReactNode
  confirmLabel?: ReactNode
  onSave?: () => void | Promise<unknown>
  [key: string]: unknown
}

export interface BCGridBaseProps<
  TData extends BCGridRow = BCGridRow
> extends Omit<
  GridOptions<TData>,
  'autoSizeStrategy' | 'onCellEditingStopped' | 'onCellValueChanged'
> {
  autoSizeStrategy?: GridOptions<TData>['autoSizeStrategy'] | null
  autoHeight?: boolean
  className?: string
  containerStyle?: CSSProperties
  dataKey?: string
  enableMinWidthRelaxation?: boolean
  enableCellTextSelection?: boolean
  gridOptions?: GridOptions<TData>
  loading?: boolean
  onPaginationChange?: ((pagination: BCPaginationOptions) => void) | null
  onCellEditingStopped?:
    | ((params: CellEditingStoppedEvent<TData>) => void)
    | null
  onCellValueChanged?: ((params: CellValueChangedEvent<TData>) => void) | null
  paginationOptions?: BCPaginationOptions
  queryData?: BCGridQueryData<TData> | BCGridQueryResult<TData>
  suppressMovableColumns?: boolean
}

// Paste creates an edit context; AG Grid supplies additional event fields for
// interactive edits. Consumers can rely on the row, node, and API in both cases.
export type BCGridEditContext<TData extends BCGridRow = BCGridRow> = Pick<
  CellEditingStoppedEvent<TData>,
  'api' | 'node' | 'data'
> &
  Partial<Omit<CellEditingStoppedEvent<TData>, 'api' | 'node' | 'data'>>

export interface BCGridEditorProps<
  TData extends BCGridRow = BCGridRow
> extends Omit<
  GridOptions<TData>,
  'autoSizeStrategy' | 'onCellEditingStopped' | 'onCellValueChanged'
> {
  autoSizeStrategy?: GridOptions<TData>['autoSizeStrategy'] | null
  addMultiRow?: boolean
  alertRef?:
    | MutableRefObject<FloatingAlertHandle | null>
    | ((instance: FloatingAlertHandle | null) => void)
    | null
  columnDefs?: ColDef<TData>[]
  defaultColDef?: ColDef<TData>
  gridOptions?: GridOptions<TData>
  enablePaste?: boolean
  enableMinWidthRelaxation?: boolean
  getRowId?: (params: GetRowIdParams<TData>) => string
  gridRef?: BCGridRef<TData>
  handlePaste?: (event: ClipboardEvent, context?: unknown) => void
  loadingMessage?: string
  onAction?:
    | ((
        action: string,
        params?: unknown
      ) =>
        | RowDataTransaction<TData>
        | void
        | null
        | Promise<RowDataTransaction<TData> | void | null>)
    | null
  onAddRows?: (numRows: number) => TData[]
  onCellEditingStopped?:
    | ((params: BCGridEditContext<TData>) => void | Promise<unknown>)
    | null
  onCellValueChanged?: ((params: CellValueChangedEvent<TData>) => void) | null
  saveButtonProps?: BCSaveButtonProps
  showAddRowsButton?: boolean
  showMandatoryColumns?: boolean
}

export interface BCGridEditorPaginatedProps<
  TData extends BCGridRow = BCGridRow
> extends BCGridEditorProps<TData> {
  dataKey?: string
  enableCopyButton?: boolean
  enableExportButton?: boolean
  enableFloatingPagination?: boolean
  enablePageCaching?: boolean
  enableResetButton?: boolean
  exportName?: string
  gridKey?: string | null
  loading?: boolean
  onPaginationChange?: ((pagination: BCPaginationOptions) => void) | null
  paginationOptions?: BCPaginationOptions
  paginationPageSizeSelector?: number[]
  queryData?: BCGridQueryData<TData> | BCGridQueryResult<TData>
  suppressPagination?: boolean
}

export interface BCGridViewerProps<
  TData extends BCGridRow = BCGridRow
> extends BCGridBaseProps<TData> {
  alertRef?:
    | MutableRefObject<FloatingAlertHandle | null>
    | ((instance: FloatingAlertHandle | null) => void)
    | null
  columnDefs?: ColDef<TData>[]
  columnState?: ColumnState[]
  dataKey?: string
  defaultColDef?: ColDef<TData>
  enableCopyButton?: boolean
  enableExportButton?: boolean
  enableFloatingPagination?: boolean
  enablePageCaching?: boolean
  persistForLoginSession?: boolean
  enableResetButton?: boolean
  exportName?: string
  filterToolbarConfig?: {
    selectFilters?: FilterSelectConfig[]
    additionalPills?: FilterToolbarPill[]
  }
  gridKey?: string | null
  gridRef?: BCGridRef<TData>
  loading?: boolean
  onClearFilters?: () => void
  onColumnStateChange?: (columnState: ColumnState[]) => void
  paginationPageSizeSelector?: number[]
  suppressPagination?: boolean
  handleGridKey?: () => void
  defaultSortModel?: BCSortOrder[]
}
