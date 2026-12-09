import React from 'react'
import Table from '@mui/material/Table'
import TableBody from '@mui/material/TableBody'
import TableCell from '@mui/material/TableCell'
import TableContainer from '@mui/material/TableContainer'
import TableHead from '@mui/material/TableHead'
import TableRow from '@mui/material/TableRow'
import Paper from '@mui/material/Paper'
import type { SupplyUnit, OverlapPeriod } from './types'

interface ExcelStyledTableProps {
  uniqueSupplyUnits: Record<string, SupplyUnit>
  overlapMap: Record<string, OverlapPeriod[]>
}

export const ExcelStyledTable = ({
  uniqueSupplyUnits,
  overlapMap
}: ExcelStyledTableProps) => {
  return (
    <TableContainer component={Paper} sx={{ maxHeight: 200, borderRadius: 0 }}>
      <Table
        size="small"
        stickyHeader
        sx={{
          '& .MuiTableCell-root': {
            fontSize: '0.71rem',
            p: 0,
            pl: 0.2,
            pr: 0.2
          }
        }}
      >
        <TableHead>
          <TableRow sx={{ backgroundColor: '#f4f4f4' }}>
            <TableCell
              sx={{
                border: '1px solid #d0d0d0',
                fontWeight: 'bold',
                backgroundColor: '#dfe6e9'
              }}
            >
              Serial #
            </TableCell>
            <TableCell
              sx={{
                border: '1px solid #d0d0d0',
                fontWeight: 'bold',
                backgroundColor: '#dfe6e9'
              }}
            >
              Periods
            </TableCell>
            <TableCell
              sx={{
                border: '1px solid #d0d0d0',
                fontWeight: 'bold',
                backgroundColor: '#dfe6e9'
              }}
            >
              Status
            </TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {Object.values(uniqueSupplyUnits).map((unit, index) => {
            const sortedRecords = [...unit.records].sort(
              (a, b) =>
                new Date(a.supplyFromDate).getTime() -
                new Date(b.supplyFromDate).getTime()
            )

            return (
              <React.Fragment key={index}>
                <TableRow
                  sx={{
                    backgroundColor: index % 2 === 0 ? '#ffffff' : '#f9f9f9',
                    '&:hover': { backgroundColor: '#e3f2fd' }
                  }}
                >
                  <TableCell
                    sx={{ border: '1px solid #d0d0d0', fontSize: '14px' }}
                  >
                    {unit.serialNum}
                  </TableCell>
                  <TableCell
                    sx={{ border: '1px solid #d0d0d0', fontSize: '14px' }}
                  >
                    {sortedRecords.map((record, idx) => (
                      <div
                        key={idx}
                        style={{
                          color: record.hasOverlap ? 'orange' : 'inherit',
                          fontWeight: record.hasOverlap ? 'bold' : 'normal'
                        }}
                      >
                        {record.supplyFromDate} → {record.supplyToDate}
                      </div>
                    ))}
                  </TableCell>
                  <TableCell
                    sx={{
                      border: '1px solid #d0d0d0',
                      fontSize: '14px',
                      color: unit.hasOverlap ? 'orange' : 'green'
                    }}
                  >
                    {unit.hasOverlap ? '⚠️ Period overlap' : '✓ No overlap'}
                  </TableCell>
                </TableRow>

                {/* Overlapping Period Details */}
                {unit.hasOverlap &&
                  sortedRecords
                    .filter((record) => record.hasOverlap)
                    .map((record, idx) => (
                      <TableRow
                        key={`detail-${idx}`}
                        sx={{
                          backgroundColor: '#fff3e0', // Light orange for warnings
                          '&:hover': { backgroundColor: '#ffe0b2' } // Darker on hover
                        }}
                      >
                        <TableCell
                          colSpan={4}
                          sx={{ border: '1px solid #d0d0d0', pl: 3 }}
                        >
                          <strong>Details for period:</strong>{' '}
                          {record.supplyFromDate} → {record.supplyToDate}
                          <br />
                          <strong style={{ color: 'orange' }}>
                            ⚠️ Overlaps with:
                          </strong>
                          <ul style={{ paddingLeft: 20, margin: '5px 0' }}>
                            {overlapMap[record.uniqueId].map((overlap, i) => (
                              <li key={i}>
                                Period: {overlap.supplyFromDate} →{' '}
                                {overlap.supplyToDate}
                              </li>
                            ))}
                          </ul>
                        </TableCell>
                      </TableRow>
                    ))}
              </React.Fragment>
            )
          })}
        </TableBody>
      </Table>
    </TableContainer>
  )
}
