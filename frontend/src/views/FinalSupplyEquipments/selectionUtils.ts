export const getSelectionResult = (
  globalSelection: Set<number | string>
): Set<number | string> => new Set(globalSelection)

export const reconcileSelectionForData = (
  globalSelection: Set<number | string>,
  rows: Array<{
    chargingEquipmentId?: number | string
    complianceReportId?: number | string | null
    complianceReportGroupUuid?: string | null
    isActive?: boolean
  }>,
  complianceReportId: number,
  complianceReportGroupUuid?: string
): Set<number | string> => {
  const result = new Set(globalSelection)

  rows.forEach((row) => {
    const equipmentId = row.chargingEquipmentId
    if (typeof equipmentId !== 'number' && typeof equipmentId !== 'string') {
      return
    }

    const belongsToCurrentReport =
      Number(row.complianceReportId) === complianceReportId
    const belongsToCurrentGroup =
      Boolean(row.complianceReportGroupUuid) &&
      (!complianceReportGroupUuid ||
        row.complianceReportGroupUuid === complianceReportGroupUuid)

    if (row.isActive === false) {
      result.delete(equipmentId)
    } else if (belongsToCurrentReport || belongsToCurrentGroup) {
      result.add(equipmentId)
    } else if (
      typeof row.complianceReportId === 'number' ||
      typeof row.complianceReportId === 'string' ||
      typeof row.complianceReportGroupUuid === 'string'
    ) {
      result.delete(equipmentId)
    }
  })

  return result
}
