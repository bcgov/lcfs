/**
 * @file helpers.ts
 * @description Helper functions for FSE data transformation and formatting
 */
import { STATUS_CONFIG, CHARGING_LEVELS } from './constants'
import { markerIcons } from './utils'

type ApiValue = string | number | null | undefined
interface EquipmentApiRecord {
  [key: string]: unknown
  chargingEquipmentId?: ApiValue
  charging_equipment_id?: ApiValue
  chargingSiteId?: ApiValue
  charging_site_id?: ApiValue
  siteLatitude?: ApiValue
  site_latitude?: ApiValue
  siteLongitude?: ApiValue
  site_longitude?: ApiValue
  siteName?: string
  site_name?: string
  chargingSiteName?: string
  organizationName?: string
  organization_name?: string
  organization?: { name?: string }
  registrationNumber?: ApiValue
  registration_number?: ApiValue
  equipmentNumber?: ApiValue
  serialNumber?: ApiValue
  serial_number?: ApiValue
  manufacturer?: ApiValue
  model?: ApiValue
  levelOfEquipmentName?: string
  levelOfEquipment?: string
  level_of_equipment?: string
  ports?: ApiValue
  status?: string | { status?: string } | null
  intendedUses?: unknown[]
  intended_uses?: unknown[]
  intendedUsers?: unknown[]
  intended_users?: unknown[]
  capacityKw?: ApiValue
  capacity_kw?: ApiValue
  maxPowerKw?: ApiValue
  max_power_kw?: ApiValue
  latitude?: ApiValue
  longitude?: ApiValue
  streetAddress?: string
  street_address?: string
  address?: string
  siteAddress?: string
  site_address?: string
  city?: string
  town?: string
  locality?: string
  siteCity?: string
  site_city?: string
  province?: string
  provinceState?: string
  state?: string
  siteProvince?: string
  site_province?: string
  postalCode?: string
  postal_code?: string
  sitePostalCode?: string
  site_postal_code?: string
  finalSupplyEquipments?: EquipmentApiRecord[] | null
}

export interface EquipmentLocation {
  id?: ApiValue
  siteId?: ApiValue
  siteName?: string
  organization?: string
  lat: number
  lng: number
  siteLat: number | null
  siteLng: number | null
  regNumber?: ApiValue
  serial?: ApiValue
  manufacturer?: ApiValue
  model?: ApiValue
  level?: ApiValue
  ports?: ApiValue
  status: unknown
  intendedUses: unknown[]
  intendedUsers: unknown[]
  streetAddress?: string | null
  city?: string | null
  province?: string | null
  postalCode?: string | null
  capacityKw?: ApiValue
}

interface ChargingSiteLocation {
  siteId?: ApiValue
  siteName?: string
  organization?: string
  lat: number
  lng: number
  streetAddress?: string | null
  city?: string | null
  province?: string | null
  postalCode?: string | null
  status: unknown
  isEmpty: true
}

interface GroupedSite {
  key: string | number
  items: EquipmentLocation[]
  siteName?: string
  siteId?: ApiValue
  organization?: string
  streetAddress?: string | null
  city?: string | null
  province?: string | null
  postalCode?: string | null
  lat?: number
  lng?: number
  siteLat?: number | null
  siteLng?: number | null
  isEmpty?: boolean
  status?: unknown
  totalCapacity?: number
}

/**
 * Transforms API response into normalized equipment objects
 */
export const transformData = (
  data:
    | { finalSupplyEquipments?: EquipmentApiRecord[] | null }
    | null
    | undefined
): EquipmentLocation[] => {
  if (!data?.finalSupplyEquipments) return []

  const normalizeAddressField = (item: EquipmentApiRecord): string | null =>
    item.streetAddress ||
    item.street_address ||
    item.address ||
    item.siteAddress ||
    item.site_address ||
    null

  const normalizeCityField = (item: EquipmentApiRecord): string | null =>
    item.city ||
    item.town ||
    item.locality ||
    item.siteCity ||
    item.site_city ||
    null

  const normalizeProvinceField = (item: EquipmentApiRecord): string | null =>
    item.province ||
    item.provinceState ||
    item.state ||
    item.siteProvince ||
    item.site_province ||
    null

  const normalizePostalField = (item: EquipmentApiRecord): string | null =>
    item.postalCode ||
    item.postal_code ||
    item.sitePostalCode ||
    item.site_postal_code ||
    null

  return data.finalSupplyEquipments
    .map((item): EquipmentLocation => ({
      id: item.chargingEquipmentId || item.charging_equipment_id,
      siteId: item.chargingSiteId || item.charging_site_id,
      siteName: item.siteName || item.site_name || item.chargingSiteName,
      organization: item.organizationName || item.organization_name,
      lat: parseFloat(String(item.latitude ?? '')) || 0,
      lng: parseFloat(String(item.longitude ?? '')) || 0,
      siteLat:
        parseFloat(String(item.siteLatitude || item.site_latitude || '')) ||
        null,
      siteLng:
        parseFloat(String(item.siteLongitude || item.site_longitude || '')) ||
        null,
      regNumber:
        item.registrationNumber ||
        item.registration_number ||
        item.equipmentNumber,
      serial: item.serialNumber || item.serial_number,
      manufacturer: item.manufacturer,
      model: item.model,
      level:
        item.levelOfEquipmentName ||
        item.levelOfEquipment ||
        item.level_of_equipment,
      ports: item.ports,
      status: item.status || 'Draft',
      intendedUses: item.intendedUses || item.intended_uses || [],
      intendedUsers: item.intendedUsers || item.intended_users || [],
      streetAddress: normalizeAddressField(item),
      city: normalizeCityField(item),
      province: normalizeProvinceField(item),
      postalCode: normalizePostalField(item),
      capacityKw:
        item.capacityKw ||
        item.capacity_kw ||
        item.maxPowerKw ||
        item.max_power_kw ||
        null
    }))
    .filter(
      (loc) =>
        loc.lat !== 0 &&
        loc.lng !== 0 &&
        !isNaN(loc.lat) &&
        !isNaN(loc.lng) &&
        Math.abs(loc.lat) <= 90 &&
        Math.abs(loc.lng) <= 180
    )
}

/**
 * Transform charging sites data to normalized format
 */
export const transformChargingSites = (
  sites: EquipmentApiRecord[] | null | undefined
): ChargingSiteLocation[] => {
  if (!sites || !Array.isArray(sites)) return []

  return sites
    .map((site): ChargingSiteLocation => {
      const lat = parseFloat(String(site.latitude ?? ''))
      const lng = parseFloat(String(site.longitude ?? ''))

      return {
        siteId: site.chargingSiteId || site.charging_site_id,
        siteName: site.siteName || site.site_name,
        organization:
          site.organization && typeof site.organization === 'object'
            ? site.organization.name || site.organizationName
            : site.organizationName,
        lat: isNaN(lat) ? 0 : lat,
        lng: isNaN(lng) ? 0 : lng,
        streetAddress: site.streetAddress || site.street_address,
        city: site.city,
        province: 'BC', // Default to BC for Canadian sites
        postalCode: site.postalCode || site.postal_code,
        status:
          (typeof site.status === 'object' && site.status !== null
            ? site.status.status || site.status
            : site.status) || 'Draft',
        isEmpty: true as const // Mark as empty site (no equipment)
      }
    })
    .filter(
      (site) =>
        site.lat !== 0 &&
        site.lng !== 0 &&
        !isNaN(site.lat) &&
        !isNaN(site.lng) &&
        Math.abs(site.lat) <= 90 &&
        Math.abs(site.lng) <= 180
    )
}

/**
 * Groups equipment by charging site and calculates site-level aggregates
 * Also includes empty charging sites (sites with no equipment)
 */
export const groupBySite = (
  locations: EquipmentLocation[],
  allChargingSites: ChargingSiteLocation[] = []
): Record<string, GroupedSite> => {
  const grouped: Record<string, GroupedSite> = {}

  // First, add all charging sites (including empty ones)
  allChargingSites.forEach((site) => {
    const key = site.siteId || `${site.lat.toFixed(5)},${site.lng.toFixed(5)}`
    if (!grouped[key]) {
      grouped[key] = {
        key,
        items: [],
        siteName: site.siteName,
        siteId: site.siteId,
        organization: site.organization,
        streetAddress: site.streetAddress,
        city: site.city,
        province: site.province,
        postalCode: site.postalCode,
        lat: site.lat,
        lng: site.lng,
        siteLat: site.lat,
        siteLng: site.lng,
        isEmpty: true,
        status: site.status || 'Draft'
      }
    }
  })

  // Then add equipment to their respective sites
  locations.forEach((loc) => {
    const key = loc.siteId || `${loc.lat.toFixed(5)},${loc.lng.toFixed(5)}`
    if (!grouped[key]) {
      grouped[key] = {
        key,
        items: [],
        siteName: loc.siteName,
        siteId: loc.siteId,
        organization: loc.organization,
        streetAddress: loc.streetAddress,
        city: loc.city,
        province: loc.province,
        postalCode: loc.postalCode,
        siteLat: loc.siteLat,
        siteLng: loc.siteLng
      }
    }
    const group = grouped[key]
    group.items.push(loc)
    group.isEmpty = false // Site has equipment

    // Backfill missing data from equipment
    if (!group.siteLat && loc.siteLat) group.siteLat = loc.siteLat
    if (!group.siteLng && loc.siteLng) group.siteLng = loc.siteLng
    if (!group.streetAddress && loc.streetAddress)
      group.streetAddress = loc.streetAddress
    if (!group.city && loc.city) group.city = loc.city
    if (!group.province && loc.province) group.province = loc.province
    if (!group.postalCode && loc.postalCode) group.postalCode = loc.postalCode
  })

  Object.values(grouped).forEach((group) => {
    // Use site coordinates if available, otherwise fall back to first equipment
    const fallback = group.items[0] || {
      lat: group.lat || 0,
      lng: group.lng || 0
    }
    group.lat = group.siteLat || group.lat || fallback.lat
    group.lng = group.siteLng || group.lng || fallback.lng

    // Calculate total capacity
    group.totalCapacity = group.items.reduce((sum, item) => {
      const value = Number(item.capacityKw)
      return !Number.isNaN(value) && value > 0 ? sum + value : sum
    }, 0)

    // Determine site status
    if (group.isEmpty || group.items.length === 0) {
      // Empty site - use the site's own status if available
      group.status = group.status || 'Draft'
    } else {
      // Site has equipment - determine status from equipment
      const statusCounts = group.items.reduce<Record<string, number>>(
        (acc, item) => {
          const status = String(item.status || 'Draft')
          acc[status] = (acc[status] || 0) + 1
          return acc
        },
        {}
      )

      const statuses = Object.keys(statusCounts)
      if (statuses.length === 0) {
        group.status = 'Draft'
      } else if (statuses.length === 1) {
        group.status = statuses[0]
      } else {
        // Mixed statuses: use most common
        group.status = Object.entries(statusCounts).sort(
          (a, b) => b[1] - a[1]
        )[0][0]
      }
    }
  })

  return grouped
}

/**
 * Builds formatted address string
 */
export const buildAddressLine = (
  data:
    | {
        streetAddress?: unknown
        city?: unknown
        province?: unknown
        postalCode?: unknown
      }
    | null
    | undefined
): string | null => {
  if (!data) return null
  const parts = [
    data.streetAddress,
    [data.city, data.province].filter(Boolean).join(', '),
    data.postalCode
  ]
    .map((part) => part && String(part).trim())
    .filter(Boolean)
  return parts.length ? parts.join(', ') : null
}

/**
 * Formats coordinates for display
 */
export const formatCoordinates = (
  lat: number,
  lng: number,
  precision = 6
): string => `${lat.toFixed(precision)}, ${lng.toFixed(precision)}`

/**
 * Gets charging level display info
 */
export const getLevelInfo = (level: string | null | undefined) => {
  if (!level) return { short: '—', full: 'Unknown' }
  const lower = level.toLowerCase()
  for (const [key, value] of Object.entries(CHARGING_LEVELS)) {
    if (key.toString().toLowerCase() === lower) return value
  }
  return { short: level, full: level }
}

/**
 * Gets marker icon based on status
 */
export const getMarkerIconForStatus = (
  status: string | undefined
): (typeof markerIcons)[keyof typeof markerIcons] => {
  const statusConfigs: Record<
    string,
    (typeof STATUS_CONFIG)[keyof typeof STATUS_CONFIG]
  > = STATUS_CONFIG
  const config = statusConfigs[status ?? ''] || STATUS_CONFIG.Draft
  return markerIcons[config.markerColor] || markerIcons.grey
}

/**
 * Generates URL for site details
 */
export const getSiteUrl = (
  siteId: string | number | null | undefined
): string | null => {
  if (!siteId) return null
  return `/compliance-reporting/charging-sites/${siteId}`
}

/**
 * Generates URL for equipment details
 */
export const getEquipmentUrl = (
  equipmentId: string | number | null | undefined
): string | null => {
  if (!equipmentId) return null
  return `/compliance-reporting/fse/${equipmentId}/edit`
}
