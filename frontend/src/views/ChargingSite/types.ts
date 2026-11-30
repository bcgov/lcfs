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
