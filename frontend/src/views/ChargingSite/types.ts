export interface ChargingSiteRecord {
  id?: string
  chargingSiteId?: number | string
  siteName?: string
  siteCode?: string
  streetAddress?: string
  city?: string
  postalCode?: string
  latitude?: number | string
  longitude?: number | string
  status: { status?: string }
  version?: number
  allocatingOrganization?: { name?: string; organizationId?: number } | null
  allocatingOrganizationName?: string | null
  organizationId?: number | null
  currentStatus?: string
  validationStatus?: string
  modified?: boolean
  organization?: { name?: string }
  notes?: string
  createDate?: string
  createUser?: string
  updateDate?: string
  updateUser?: string
  documents?: Array<{
    documentId: number
    fileName: string
    createDate: string
    createUser: string
  }>
  history?: ChargingSiteRecord[]
  intendedUsers?: Array<{ endUserTypeId?: number; typeName?: string }>
  [key: string]: unknown
}

export interface ChargingSiteImportJobSummary {
  jobId?: string | number
  created: number
  progress: number
  status: string
  rejected: number
  skipped?: number
  errors: string[]
}

export interface ChargingSiteEquipmentResponse {
  equipments?: Array<{
    chargingEquipmentId: number
    status: { status: string }
    registrationNumber?: string | number
    version?: number
    complianceYears?: Array<string | number>
    serialNumber?: string
    manufacturer?: string
    model?: string
    levelOfEquipment?: { name?: string }
    ports?: string
    intendedUseTypes?: Array<{ type?: string }>
    intendedUses?: Array<{ type?: string }>
    intendedUserTypes?: Array<{ typeName?: string }>
    intendedUsers?: Array<{ typeName?: string }>
    latitude?: number | string
    longitude?: number | string
    notes?: string
    [key: string]: unknown
  }>
  pagination?: Record<string, unknown>
  status?: { status?: string }
  chargingSiteStatus?: string
  organizationId?: number | null
}
