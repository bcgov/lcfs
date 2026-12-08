import type { Column, GridApi, IRowNode } from 'ag-grid-community'

export interface CopyRowParams<TData = unknown> {
  api?: Pick<GridApi<TData>, 'getAllDisplayedColumns' | 'getCellValue'>
  node?: IRowNode<TData> | null
  data?: TData
  copyValueGetters?: Record<
    string,
    (params: {
      data: TData
      node: IRowNode<TData>
      column: Column<TData>
      api: Pick<GridApi<TData>, 'getAllDisplayedColumns' | 'getCellValue'>
    }) => unknown
  >
  excludedColumns?: string[]
}

export const getRowCopyText = <TData>(params: CopyRowParams<TData>) => {
  if (!params.api || !params.node) return ''

  const api = params.api
  const node = params.node

  return api
    .getAllDisplayedColumns()
    .filter(
      (column) =>
        column.getColId() !== 'copyRowAction' &&
        !params.excludedColumns?.includes(column.getColId())
    )
    .map((column) => {
      const colDef = column.getColDef()
      const copyValueGetter = params.copyValueGetters?.[column.getColId()]
      const value = copyValueGetter
        ? copyValueGetter({
            data: params.data as TData,
            node,
            column,
            api
          })
        : api.getCellValue({
            rowNode: node,
            colKey: column,
            useFormatter: true
          })
      const text = value == null ? '' : String(value).trim()
      const header = colDef.headerName || column.getColId()

      return text ? `${header}: ${text}` : null
    })
    .filter(Boolean)
    .join('\n')
}
