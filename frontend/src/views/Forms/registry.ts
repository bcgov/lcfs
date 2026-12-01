import FuelSupplierDeclaration from './forms/FuelSupplierDeclaration'
import type { ComponentType } from 'react'

export interface FormMetadata {
  name?: string
  description?: string
  organization_name?: string
}

export interface FormComponentProps {
  formMeta: FormMetadata | null
  formSlug: string | undefined
  linkKey: string | undefined
}
// import ExemptionRequest      from './forms/ExemptionRequest'
// import FuelCodeApplication   from './forms/FuelCodeApplication'
// import CiApplication         from './forms/CiApplication'

// Slug -> component map. Add new forms here; slug must match the database value.
export const FORM_COMPONENTS: Record<
  string,
  ComponentType<FormComponentProps>
> = {
  'fuel-supplier-declaration': FuelSupplierDeclaration
  // 'exemption-request':    ExemptionRequest,
  // 'fuel-code-application': FuelCodeApplication,
  // 'ci-application':        CiApplication,
}
