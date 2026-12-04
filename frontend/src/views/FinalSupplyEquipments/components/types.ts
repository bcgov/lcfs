import type { ReactNode } from 'react'
import type { Icon } from 'leaflet'

export type GeofencingStatus = 'loading' | 'completed' | 'error' | 'idle'

export interface MapLocation {
  lat: number
  lng: number
  name?: string
  uniqueId: string
  id?: string
  supplyFromDate?: string
  supplyToDate?: string
}

export interface SupplyRecord {
  uniqueId: string
  supplyFromDate: string
  supplyToDate: string
  hasOverlap?: boolean
}

export interface SupplyUnit {
  serialNum: string | number
  hasOverlap: boolean
  records: SupplyRecord[]
}

export interface OverlapPeriod {
  supplyFromDate: string
  supplyToDate: string
}

export interface StatusConfiguration {
  color: string
  bg: string
  icon: typeof import('@mui/icons-material/Check').default
  labelKey: string
  markerColor: string
}

export type TranslationFunction = (key: string) => string
export type PopupContentGenerator = (
  key: string,
  locations: MapLocation[]
) => ReactNode
export type MarkerIconMap = Record<string, Icon>
