import * as XLSX from 'xlsx'

export type ExportValue =
  | string
  | number
  | boolean
  | null
  | undefined
  | ExportValue[]
  | {
      transportMode?: string
      transport_mode?: string
      mode?: string
      distance?: string | number | null
    }

export type PathwayExportColumn<
  TRow extends Record<string, unknown> = Record<string, unknown>
> = {
  field?: string
  headerName?: string
  hide?: boolean | null
  minWidth?: number
  valueGetter?: (params: {
    data: TRow
    colDef: PathwayExportColumn<TRow>
  }) => unknown
}

const stringifyTransportModeValue = (value: unknown): string => {
  if (value === null || value === undefined) return ''

  if (Array.isArray(value)) {
    return value
      .map((item) => stringifyTransportModeValue(item))
      .filter(Boolean)
      .join(', ')
  }

  if (typeof value === 'object') {
    const transport = value as {
      transportMode?: unknown
      transport_mode?: unknown
      mode?: unknown
      distance?: unknown
    }
    const transportMode =
      transport.transportMode ??
      transport.transport_mode ??
      transport.mode ??
      ''
    const distance = transport.distance

    if (transportMode) {
      return distance === null || distance === undefined || distance === ''
        ? String(transportMode)
        : `${transportMode} (${distance} km)`
    }

    return ''
  }

  return String(value)
}

const getExportCellValue = <TRow extends Record<string, unknown>>(
  row: TRow,
  colDef: PathwayExportColumn<TRow>
): string => {
  if (typeof colDef.valueGetter === 'function') {
    return stringifyTransportModeValue(
      colDef.valueGetter({ data: row, colDef }) ?? ''
    )
  }

  return stringifyTransportModeValue(
    colDef.field ? (row?.[colDef.field] ?? '') : ''
  )
}

const MAX_COLUMN_WIDTH = 80
const MIN_COLUMN_WIDTH = 14
const COLUMN_PADDING = 4
const EXCEL_CHARACTER_WIDTH_IN_PIXELS = 7
const EXCEL_CELL_PADDING_IN_PIXELS = 5

const minWidthFor = <TRow extends Record<string, unknown>>(
  colDef: PathwayExportColumn<TRow>
): number =>
  colDef.minWidth
    ? Math.ceil(
        (colDef.minWidth - EXCEL_CELL_PADDING_IN_PIXELS) /
          EXCEL_CHARACTER_WIDTH_IN_PIXELS
      )
    : 0

const columnWidthFor = <TRow extends Record<string, unknown>>(
  values: unknown[],
  colDef: PathwayExportColumn<TRow>
): number =>
  Math.min(
    Math.max(
      ...values.map((value) => String(value ?? '').length + COLUMN_PADDING),
      MIN_COLUMN_WIDTH,
      minWidthFor(colDef)
    ),
    MAX_COLUMN_WIDTH
  )

export const exportRowsToXlsx = <TRow extends Record<string, unknown>>({
  rows,
  columnDefs,
  fileName,
  sheetName
}: {
  rows: TRow[]
  columnDefs: PathwayExportColumn<TRow>[]
  fileName: string
  sheetName: string
}): void => {
  const exportColumns = columnDefs.filter(
    (colDef) => colDef.field && !colDef.hide
  )
  const headers = exportColumns.map(
    (colDef) => colDef.headerName || colDef.field
  )
  const dataRows = rows.map((row) =>
    exportColumns.map((colDef) => getExportCellValue(row, colDef))
  )
  const worksheet = XLSX.utils.aoa_to_sheet([headers, ...dataRows])

  worksheet['!cols'] = headers.map((header, index) => ({
    wch: columnWidthFor(
      [header, ...dataRows.map((row) => row[index])],
      exportColumns[index]
    )
  }))

  const workbook = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(workbook, worksheet, sheetName)
  XLSX.writeFile(workbook, fileName, { bookType: 'xlsx' })
}
