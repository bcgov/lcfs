import { describe, expect, it } from 'vite-plus/test'
import { renewableFuelColumns } from '../_schema'
import { SUMMARY } from '@/constants/common'
import type { RenewableFuelSummaryRow } from '@/types/schema'

const t = (key: string) => key

const getColumn = (
  columns: ReturnType<typeof renewableFuelColumns>,
  id: string
) => {
  const column = columns.find((candidate) => candidate.id === id)
  if (!column) {
    throw new Error(`Expected renewable fuel column "${id}" to exist`)
  }
  return column
}

const getCellConstraint = (
  column: ReturnType<typeof renewableFuelColumns>[number],
  rowIndex: number
) => {
  const constraint = column.cellConstraints?.[rowIndex]
  if (!constraint) {
    throw new Error(
      `Expected a cell constraint for column "${column.id}" at row ${rowIndex}`
    )
  }
  return constraint
}

const createBaseSummaryData = (): RenewableFuelSummaryRow[] => {
  const rows: RenewableFuelSummaryRow[] = Array.from(
    { length: 11 },
    (_, index) => ({
      line: index + 1,
      gasoline: 0,
      diesel: 0,
      jetFuel: 0
    })
  )

  rows[SUMMARY.LINE_1] = {
    ...rows[SUMMARY.LINE_1],
    gasoline: 2_000_000,
    diesel: 250_000,
    jetFuel: 0
  }

  rows[SUMMARY.LINE_2] = {
    ...rows[SUMMARY.LINE_2],
    gasoline: 1_000_000,
    diesel: 0,
    jetFuel: 0
  }

  rows[SUMMARY.LINE_4] = {
    ...rows[SUMMARY.LINE_4],
    gasoline: 150_000,
    diesel: 10_000,
    jetFuel: 0
  }

  rows[SUMMARY.LINE_6] = {
    ...rows[SUMMARY.LINE_6],
    maxGasoline: 7_500,
    maxDiesel: 0,
    maxJetFuel: 0
  }
  rows[SUMMARY.LINE_8] = {
    ...rows[SUMMARY.LINE_8],
    maxGasoline: 0,
    maxDiesel: 500,
    maxJetFuel: 0
  }

  return rows
}

describe('renewableFuelColumns retention and deferral', () => {
  it('uses backend caps instead of comparing displayed Lines 2 and 4', () => {
    const data = createBaseSummaryData()
    data[SUMMARY.LINE_2].diesel = 4_174_308
    data[SUMMARY.LINE_4].diesel = 13_516_538
    data[SUMMARY.LINE_6].maxDiesel = 675_827
    data[SUMMARY.LINE_8].maxDiesel = 0
    data[SUMMARY.LINE_6].maxGasoline = 0
    data[SUMMARY.LINE_8].maxGasoline = 123

    const columns = renewableFuelColumns(t, data, true, '2025')
    const diesel = getColumn(columns, 'diesel')
    const gasoline = getColumn(columns, 'gasoline')

    expect(diesel.editableCells).toContain(SUMMARY.LINE_6)
    expect(diesel.editableCells).not.toContain(SUMMARY.LINE_8)
    expect(getCellConstraint(diesel, SUMMARY.LINE_6).max).toBe(675_827)
    expect(gasoline.editableCells).toContain(SUMMARY.LINE_8)
    expect(gasoline.editableCells).not.toContain(SUMMARY.LINE_6)
    expect(getCellConstraint(gasoline, SUMMARY.LINE_8).max).toBe(123)
  })

  it('does not enable either line when both caps are zero', () => {
    const data = createBaseSummaryData()
    data[SUMMARY.LINE_6].maxGasoline = 0
    const gasoline = getColumn(
      renewableFuelColumns(t, data, true, '2025'),
      'gasoline'
    )
    expect(gasoline.editableCells).not.toContain(SUMMARY.LINE_6)
    expect(gasoline.editableCells).not.toContain(SUMMARY.LINE_8)
  })
})

describe('renewableFuelColumns line 7 behaviour', () => {
  it.each(['2023', '2024'])(
    'preserves the Jet Fuel column for compliance period %s',
    (year: string) => {
      const columns = renewableFuelColumns(
        t,
        createBaseSummaryData(),
        false,
        year
      )

      expect(columns.map((column) => column.id)).toContain('jetFuel')
    }
  )

  it('omits max constraint for line 7 when no previous caps exist', () => {
    const summaryData = createBaseSummaryData()

    summaryData[SUMMARY.LINE_6] = {
      ...summaryData[SUMMARY.LINE_6],
      gasoline: 0,
      diesel: 0,
      jetFuel: 0
    }

    summaryData[SUMMARY.LINE_7] = {
      ...summaryData[SUMMARY.LINE_7],
      gasoline: 0,
      diesel: 0,
      jetFuel: 0,
      maxGasoline: 10_000,
      maxDiesel: 500,
      maxJetFuel: 250
    }

    const columns = renewableFuelColumns(
      t,
      summaryData,
      true,
      '2025',
      false,
      false
    )

    const gasolineColumn = columns.find((column) => column.id === 'gasoline')!
    const dieselColumn = columns.find((column) => column.id === 'diesel')!
    const jetFuelColumn = columns.find((column) => column.id === 'jetFuel')!

    expect(gasolineColumn.editableCells!).toContain(SUMMARY.LINE_7)
    expect(gasolineColumn.cellConstraints![SUMMARY.LINE_7]).not.toHaveProperty(
      'max'
    )
    expect(gasolineColumn.cellConstraints![SUMMARY.LINE_7].min).toBe(0)

    expect(dieselColumn.editableCells!).toContain(SUMMARY.LINE_7)
    expect(dieselColumn.cellConstraints![SUMMARY.LINE_7]).not.toHaveProperty(
      'max'
    )
    expect(dieselColumn.cellConstraints![SUMMARY.LINE_7].min).toBe(0)

    expect(jetFuelColumn.cellConstraints![SUMMARY.LINE_7]).not.toHaveProperty(
      'max'
    )
    expect(jetFuelColumn.cellConstraints![SUMMARY.LINE_7].min).toBe(0)

    // Line 6 (retention): Only when there's excess (renewable > required)
    // Gasoline: renewable=1,000,000, required=150,000 -> excess=850,000
    // Max = min(excess, 5% of Line 4) = min(850,000, 7,500) = 7,500
    const expectedGasLine6Max = Math.round(
      0.05 * summaryData[SUMMARY.LINE_4].gasoline
    )
    expect(gasolineColumn.cellConstraints![SUMMARY.LINE_6].max).toBe(
      expectedGasLine6Max
    )

    // Diesel: renewable=0, required=10,000 -> deficiency (not excess)
    // Since there's no excess, Line 6 max should be 0
    expect(dieselColumn.cellConstraints![SUMMARY.LINE_6].max).toBe(0)

    // Line 8 (deferral): Only when there's deficiency (renewable < required)
    // Gasoline has excess (not deficiency), so Line 8 max should be 0
    expect(gasolineColumn.cellConstraints![SUMMARY.LINE_8].max).toBe(0)

    // Diesel: renewable=0, required=10,000 -> deficiency=10,000
    // Max = min(deficiency, 5% of Line 4) = min(10,000, 500) = 500
    const expectedDieselLine8Max = Math.round(
      0.05 * summaryData[SUMMARY.LINE_4].diesel
    )
    expect(dieselColumn.cellConstraints![SUMMARY.LINE_8].max).toBe(
      expectedDieselLine8Max
    )
  })

  it('locks line 7 editing and honours previous caps when prior year data exists', () => {
    const summaryData = createBaseSummaryData()

    summaryData[SUMMARY.LINE_6] = {
      ...summaryData[SUMMARY.LINE_6],
      gasoline: 7_500,
      diesel: 0,
      jetFuel: 0
    }

    summaryData[SUMMARY.LINE_7] = {
      ...summaryData[SUMMARY.LINE_7],
      gasoline: 5_000,
      diesel: 500,
      jetFuel: 0,
      maxGasoline: 5_000,
      maxDiesel: 500,
      maxJetFuel: 0
    }

    const columns = renewableFuelColumns(
      t,
      summaryData,
      true,
      '2026',
      true,
      false
    )

    const gasolineColumn = columns.find((column) => column.id === 'gasoline')!
    const dieselColumn = columns.find((column) => column.id === 'diesel')!

    expect(gasolineColumn.editableCells!).not.toContain(SUMMARY.LINE_7)
    expect(gasolineColumn.cellConstraints![SUMMARY.LINE_7].max).toBe(5_000)
    expect(gasolineColumn.cellConstraints![SUMMARY.LINE_7].min).toBe(0)

    // Line 6 (retention): Gasoline has excess (renewable=1,000,000 > required=150,000)
    // Max = min(excess, 5% of Line 4) = min(850,000, 7,500) = 7,500
    const expectedLine6Max = Math.round(
      0.05 * summaryData[SUMMARY.LINE_4].gasoline
    )
    expect(gasolineColumn.cellConstraints![SUMMARY.LINE_6].max).toBe(
      expectedLine6Max
    )

    // Line 8 (deferral): Gasoline has excess (not deficiency), so Line 8 max should be 0
    expect(gasolineColumn.cellConstraints![SUMMARY.LINE_8].max).toBe(0)

    expect(dieselColumn.cellConstraints![SUMMARY.LINE_7].max).toBe(500)
  })

  it('removes line 6 and 8 from editable cells when lines6And8Locked is true', () => {
    const summaryData = createBaseSummaryData()
    const columns = renewableFuelColumns(
      t,
      summaryData,
      true,
      '2025',
      false,
      true
    )

    const gasolineColumn = columns.find((column) => column.id === 'gasoline')!
    expect(gasolineColumn.editableCells!).not.toContain(SUMMARY.LINE_6)
    expect(gasolineColumn.editableCells!).not.toContain(SUMMARY.LINE_8)
  })
})
