type AdditionalAttributeRow = {
  additionalAttributeIds?: unknown
  additionalAttributes?: unknown
}

const toAttributeId = (value: unknown) => {
  const id =
    typeof value === 'object' && value !== null
      ? (value as { additionalAttributeId?: unknown }).additionalAttributeId
      : value
  return id === null || id === undefined || id === '' ? NaN : Number(id)
}

/**
 * The additional attribute IDs selected on a fuel code row.
 *
 * An explicit ID list wins, including an empty one left by clearing the cell.
 * Only a row that has no ID list yet (one loaded straight from the API) falls
 * back to the IDs of its saved `additionalAttributes`.
 */
export const getAdditionalAttributeIds = (row?: object | null): number[] => {
  const {
    additionalAttributeIds,
    additionalAttributes
  }: AdditionalAttributeRow = row ?? {}
  const source = Array.isArray(additionalAttributeIds)
    ? additionalAttributeIds
    : Array.isArray(additionalAttributes)
      ? additionalAttributes
      : []
  return (source as unknown[])
    .map(toAttributeId)
    .filter((id) => Number.isFinite(id))
}
