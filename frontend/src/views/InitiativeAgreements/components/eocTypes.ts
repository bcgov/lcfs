import type { EocInformationRequest } from '@/hooks/useInitiativeAgreements'
import type { Address } from '@/utils/constructAddress'

export interface EOCResponse {
  summaryOfWorkCompleted: string
  howEvidenceMeetsAgreementRequirements: string
  exceptionsLimitationsAndContext: string
}

export type EOCResponseField = keyof EOCResponse
export type EOCResponseMap = Record<string, Partial<EOCResponse>>

type EOCLegacyContent = Partial<EOCResponse> & {
  summary_of_work_completed?: string
  how_evidence_meets_agreement_requirements?: string
  exceptions_limitations_and_context?: string
}

export interface EOCRequirement {
  id?: number | string
  evidenceRequirementId?: number
  requirementNumber?: number | null
  title?: string | null
  description?: string | null
}

export type EOCResponseSection = EOCRequirement & { id: string }

export interface EOCSubmissionDocument {
  documentId: number
  fileName: string
  folderPath?: string[]
}

export interface EOCSubmission {
  id?: number
  submittedAt?: string | null
  requirements?: EOCRequirement[]
  evidenceResponses?: EOCResponseMap
  content?: EOCLegacyContent
  documents?: EOCSubmissionDocument[]
}

interface EOCApplicant {
  name?: string | null
  firstName?: string | null
  lastName?: string | null
  title?: string | null
  roleTitle?: string | null
  phone?: string | null
  email?: string | null
}

interface EOCOrganization {
  name?: string | null
  address?: Address | string | null
  orgAddress?: Address | string | null
  phone?: string | null
  email?: string | null
}

export interface EOCCurrentUser extends EOCApplicant {
  organization?: EOCOrganization | null
}

export interface EOCData extends EOCSubmission {
  status: string
  daStatus: string
  designatedActionId: number
  initiativeAgreementId: number
  actionNumber: number
  name: string
  iaCode?: string | null
  canEdit?: boolean
  siblingActionIds?: number[]
  submissions?: EOCSubmission[]
  actionLabel?: string
  submissionDate?: string | null
  createDate?: string | null
  applicant?: EOCApplicant | null
  submittedBy?: EOCApplicant | null
  organizationDetails?: EOCOrganization | null
  organization?: EOCOrganization | null
  organizationName?: string | null
  organizationAddress?: Address | string | null
  revisionRequest?: {
    eventType: string
    message: string
  } | null
  informationRequestAvailable?: boolean
  informationRequests?: EocInformationRequest[]
  submissionInformationRequests?: EOCInformationRequestsBySubmission
}

/** Requests for additional information (#5545), keyed by submission ID. */
export type EOCInformationRequestsBySubmission = Record<
  string,
  EocInformationRequest[]
>

export type EOCResponseChange = (field: EOCResponseField, value: string) => void
export type EOCSubmissionDownload = (
  submissionId: EOCSubmission['id'],
  document: EOCSubmissionDocument
) => Promise<void>
