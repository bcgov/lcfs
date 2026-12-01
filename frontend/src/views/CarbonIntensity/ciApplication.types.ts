import type { CIFuelProductionFacility } from '@/hooks/useCIApplication'
import type { DocumentMetadata } from '@/types/documents'
import type { PathwayGridRow, PathwayOptions } from './components/_step2Schema'

export type CIApplicationPathway = Omit<PathwayGridRow, 'fuelCode'> & {
  pathwayId: number
  pathway_id?: number
  pathway_group_uuid?: string
  groupUuid?: string
  group_uuid?: string
  application_type_id?: number
  fuel_code_type_id?: number
  design_data?: boolean
  operating_data_from?: string
  operating_data_to?: string
  fuel_code_id?: number
  proposed_ci?: number | string | null
  fuel_type_id?: number
  feedstock_region?: string
  feedstock_transport_mode?: string
  feedstock_transport_mode_details?: PathwayGridRow['feedstockTransportMode']
  finished_fuel_transport_mode?: string
  finished_fuel_transport_mode_details?: PathwayGridRow['finishedFuelTransportMode']
  fuelCode?: {
    fuelCode?: string
    expirationDate?: string
    expiration_date?: string
  }
}

export type CIApplicationPathwayChange = {
  actionType?: string
  action_type?: string
  beforeSnapshot?: Partial<CIApplicationPathway>
  before_snapshot?: Partial<CIApplicationPathway>
  afterSnapshot?: Partial<CIApplicationPathway>
  after_snapshot?: Partial<CIApplicationPathway>
  changedFields?: Record<string, unknown>
  changed_fields?: Record<string, unknown>
  changedAt?: string
  changed_at?: string
  changedBy?: string
  changed_by?: string
  pathwayGroupUuid?: string
  pathway_group_uuid?: string
}
export type CIApplicationAssignment = {
  event?: string | null
  previousAnalyst?: { fullName?: string | null } | null
  newAnalyst?: { fullName?: string | null } | null
  changedAt: string
  changedBy?: string | null
}

export type CIApplication = {
  ciApplicationId?: number
  organization?: {
    name?: string
    email?: string
    phone?: string
    addressLine?: string
    addressLine1?: string
    cityProvinceCountry?: string
    orgAddress?: Record<string, unknown>
    address?: Record<string, unknown>
  } | null
  documents?: Array<DocumentMetadata & { documentCategory?: string | null }>
  assignmentHistory?: CIApplicationAssignment[] | null
  fuelProductionFacilityId?: number | null
  fuelProductionFacility?: CIFuelProductionFacility | null
  fuelProductionFacilityName?: string | null
  facilityName?: string | null
  facilityCity?: string | null
  facilityProvinceState?: string | null
  facilityCountry?: string | null
  facilityNameplateCapacity?: number | string | null
  facilityNameplateCapacityUnit?: string | null
  facilityContactName?: string | null
  facilityContactEmail?: string | null
  proposedFuelCodeEffectiveDate?: string | null
  pathways?: CIApplicationPathway[]
  pathwayChangeLogs?: CIApplicationPathwayChange[]
  pathway_change_logs?: CIApplicationPathwayChange[]
  pathwayDescription?: string | null
  supportingDocumentOther?: string | null
  consultantName?: string | null
  consultantCompany?: string | null
  consultantEmail?: string | null
  declarations?: Record<string, boolean | null | undefined>
  status?: { status?: string }
  generatedFuelCodes?: Array<
    Record<string, unknown> & { id: string; isValid?: boolean }
  >
  returnHistory?: Array<{ changedAt: string }>
  pathwaySupplementalEditEnabled?: boolean
  pathway_supplemental_edit_enabled?: boolean
  documentUploadEnabled?: boolean
  document_upload_enabled?: boolean
  optionsData?: PathwayOptions
  signatureUserDisplayName?: string | null
  signatureUser?: string | null
  signatureDateTime?: string | null
  [key: string]: unknown
}

export type CIApplicationStep1SavePayload = {
  fuelProductionFacilityId?: number | null
  facilityName?: string
  facilityCity?: string
  facilityProvinceState?: string
  facilityCountry?: string
  facilityNameplateCapacity?: number
  facilityNameplateCapacityUnit?: string | null
  facilityContactName?: string
  facilityContactEmail?: string
  proposedFuelCodeEffectiveDate?: string | null
}

export type CIApplicationStep3SavePayload = {
  supportingDocumentOther: string | null
}

export type CIApplicationStep4SavePayload = {
  consultantConsent: boolean
  consultantName: string | null
  consultantCompany: string | null
  consultantEmail: string | null
}

export type CIApplicationSavePayload =
  | CIApplicationStep1SavePayload
  | CIApplicationStep3SavePayload
  | CIApplicationStep4SavePayload

export type CIApplicationOptions = PathwayOptions & {
  statuses?: Array<{ status?: string; [key: string]: unknown }>
  unitsOfMeasure?: string[]
  [key: string]: unknown
}

export type CIApplicationListResponse = {
  ciApplications: Array<CIApplication & Record<string, unknown>>
  total: number
  page?: number
  size?: number
  [key: string]: unknown
}
