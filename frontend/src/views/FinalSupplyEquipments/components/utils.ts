import L from 'leaflet'
import type { Icon } from 'leaflet'

// Leaflet's default icon
export const fixLeafletIcons = () => {
  delete (
    L.Icon.Default.prototype as L.Icon.Default & { _getIconUrl?: () => string }
  )._getIconUrl
  L.Icon.Default.mergeOptions({
    iconRetinaUrl:
      'https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon-2x.png',
    iconUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon.png',
    shadowUrl: 'https://unpkg.com/leaflet@1.7.1/dist/images/marker-shadow.png'
  })
}

/**
 * Creates a Leaflet marker icon with the specified color
 * Uses leaflet-color-markers library for consistent colored markers
 * @param {string} color - Marker color (red, orange, grey, blue, green, violet, etc.)
 * @returns {L.Icon} Leaflet icon instance
 */
export const createMarkerIcon = (color: string): Icon => {
  return new L.Icon({
    iconUrl: `https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-${color}.png`,
    shadowUrl:
      'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
    iconSize: [25, 41],
    iconAnchor: [12, 41],
    popupAnchor: [1, -34]
  })
}

/**
 * Pre-configured marker icons for different statuses and purposes
 * Color meanings:
 * - green: Validated equipment/sites
 * - blue: Submitted equipment/sites
 * - grey: Draft equipment/sites
 * - orange: Updated/Modified equipment/sites
 * - red: Decommissioned/Error/Out-of-bounds equipment/sites
 * - violet: Alternative site markers
 * @constant {Object<string, L.Icon>}
 */
export const markerIcons = {
  default: new L.Icon.Default(),
  red: createMarkerIcon('red'),
  orange: createMarkerIcon('orange'),
  grey: createMarkerIcon('grey'),
  blue: createMarkerIcon('blue'),
  green: createMarkerIcon('green'),
  violet: createMarkerIcon('violet')
}

const normalizeNumber = (value: unknown): number | null => {
  if (value === null || value === undefined || value === '') {
    return null
  }

  const num = Number(value)
  return Number.isFinite(num) ? num : null
}

// Check if date ranges overlap between two locations
export const datesOverlap = (
  start1: string,
  end1: string,
  start2: string,
  end2: string
): boolean => {
  const s1 = new Date(start1)
  const e1 = new Date(end1)
  const s2 = new Date(start2)
  const e2 = new Date(end2)

  return s1 <= e2 && s2 <= e1
}

// Transform API data to match the expected format
interface FinalSupplyEquipmentApiRecord {
  chargingEquipmentId?: string | number | null
  serialNumber?: string | number | null
  streetAddress?: string | null
  city?: string | null
  postalCode?: string | null
  latitude?: string | number | null
  longitude?: string | number | null
  supplyFromDate?: string | null
  supplyToDate?: string | null
  kwhUsage?: unknown
  powerOutput?: unknown
}

interface FinalSupplyEquipmentApiResponse {
  finalSupplyEquipments?: FinalSupplyEquipmentApiRecord[] | null
}

export interface SupplyLocation {
  id: string
  uniqueId: string
  name: string
  lat: number
  lng: number
  chargingEquipmentId: string | number
  serialNumber: string | number
  supplyFromDate: string
  supplyToDate: string
  kwhUsage: number | null
  powerOutput: number | null
}

export const transformApiData = (
  data: FinalSupplyEquipmentApiResponse | null | undefined
): SupplyLocation[] => {
  if (!data || !data.finalSupplyEquipments) return []

  return data.finalSupplyEquipments.map((row, index) => {
    // Create a combined ID from chargingEquipmentId and serialNumber
    const chargingEquipmentId = row.chargingEquipmentId || 'unknown'
    const serialNumber = row.serialNumber || 'unknown'
    const combinedId = `${chargingEquipmentId}_${serialNumber}`
    const kwhUsage = normalizeNumber(row.kwhUsage)
    const powerOutput = normalizeNumber(row.powerOutput)

    return {
      id: combinedId,
      uniqueId: `${combinedId}_${index}`,
      chargingEquipmentId,
      serialNumber,
      name:
        `${row.streetAddress || ''}, ${row.city || ''}, ${
          row.postalCode || ''
        }`.trim() || `Location ${index}`,
      lat: parseFloat(String(row.latitude ?? '')) || 0,
      lng: parseFloat(String(row.longitude ?? '')) || 0,
      supplyFromDate:
        row.supplyFromDate || new Date().toISOString().split('T')[0],
      supplyToDate: row.supplyToDate || new Date().toISOString().split('T')[0],
      kwhUsage,
      powerOutput
    }
  })
}

/**
 * Key identifying the map position a location sits at. Geofencing is a
 * property of the coordinates, not of the equipment, so this is also the key
 * geofencing results are stored under — keying them by equipment id let one
 * FSE inherit another's verdict when the same id appeared at two positions
 * (#4852).
 * @param {{lat: number, lng: number}} location
 * @returns {string} Coordinate key
 */
export const getCoordinateKey = (location: {
  lat: number
  lng: number
}): string => `${location.lat.toFixed(6)},${location.lng.toFixed(6)}`

// Group locations by their coordinates
export const groupLocationsByCoordinates = <
  T extends { lat: number; lng: number }
>(
  locations: T[]
): Record<string, T[]> => {
  const grouped: Record<string, T[]> = {}

  locations.forEach((location) => {
    const key = getCoordinateKey(location)

    if (!grouped[key]) {
      grouped[key] = []
    }

    grouped[key].push(location)
  })

  return grouped
}

// Find all overlapping periods for a given location, only considering same ID
interface OverlappingLocation {
  id: string
  uniqueId: string
  name: string
  supplyFromDate: string
  supplyToDate: string
}

export const findOverlappingPeriods = (
  currentLoc: OverlappingLocation,
  allLocations: OverlappingLocation[]
) => {
  const currentFseId = currentLoc.id.split('_')[0]
  const currentSerialNum = currentLoc.id.split('_')[1]

  return allLocations
    .filter((loc) => {
      const locFseId = loc.id.split('_')[0]
      const locSerialNum = loc.id.split('_')[1]

      // Only check for overlap if this is the same ID but different record
      return (
        currentLoc.uniqueId !== loc.uniqueId && // Different record
        currentFseId === locFseId && // Same FSE-ID number
        currentSerialNum === locSerialNum && // Same serial number
        datesOverlap(
          currentLoc.supplyFromDate,
          currentLoc.supplyToDate,
          loc.supplyFromDate,
          loc.supplyToDate
        )
      )
    })
    .map((loc) => ({
      id: loc.id,
      uniqueId: loc.uniqueId,
      name: loc.name,
      fseId: loc.id.split('_')[0],
      serialNum: loc.id.split('_')[1],
      supplyFromDate: loc.supplyFromDate,
      supplyToDate: loc.supplyToDate
    }))
}

/**
 * Sorts an array of strings containing a mix of alphabets and numbers.
 * - Strings with prefixed numbers appear first
 * - Followed by alphabetical sorting (case insensitive)
 * - Numbers within or after alphabets do not affect sorting priority
 *
 * @param {string[]} arr - Array of strings to sort
 * @returns {string[]} - Sorted array
 */
export const sortMixedStrings = (arr: string[]): string[] => {
  return arr.slice().sort((a, b) => {
    const aStartsWithNumber = /^\d/.test(a)
    const bStartsWithNumber = /^\d/.test(b)

    if (aStartsWithNumber && !bStartsWithNumber) {
      return -1
    }
    if (!aStartsWithNumber && bStartsWithNumber) {
      return 1
    }

    if (aStartsWithNumber && bStartsWithNumber) {
      const aNumPrefix = parseInt(a.match(/^\d+/)?.[0] ?? '0')
      const bNumPrefix = parseInt(b.match(/^\d+/)?.[0] ?? '0')

      if (aNumPrefix !== bNumPrefix) {
        return aNumPrefix - bNumPrefix
      }

      const aRemainder = a.replace(/^\d+/, '')
      const bRemainder = b.replace(/^\d+/, '')
      return aRemainder.localeCompare(bRemainder, undefined, {
        sensitivity: 'base'
      })
    }

    const aMatch = a.match(/^(.*?)(\d+)$/)
    const bMatch = b.match(/^(.*?)(\d+)$/)

    if (aMatch && bMatch && aMatch[1] === bMatch[1]) {
      return parseInt(aMatch[2]) - parseInt(bMatch[2])
    }

    // Default: case insensitive alphabetical sort
    return a.localeCompare(b, undefined, { sensitivity: 'base' })
  })
}
