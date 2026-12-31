import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import { useQuery } from '@tanstack/react-query'
import type { QueryOptions } from './types'

export interface DirectorReviewCounts {
  transfers?: number
  complianceReports?: number
  initiativeAgreements?: number
  designatedActions?: number
  adminAdjustments?: number
  fuelCodes?: number
}

export interface TransactionCounts {
  transfers?: number
  initiativeAgreements?: number
  adminAdjustments?: number
}

export interface OrgTransactionCounts {
  transfers?: number
}

export interface OrgComplianceReportCounts {
  inProgress?: number
  awaitingGovReview?: number
}

export interface OrgFuelCodeCounts {
  draft?: number
  submitted?: number
}

export interface InitiativeAgreementCounts {
  underway?: number
}

export interface OrgInitiativeAgreementCounts {
  underway?: number
  completed?: number
}

export interface ComplianceReportCounts {
  pendingReviews?: number
}

export interface CIApplicationCounts {
  inProgress?: number
}

export const useDirectorReviewCounts = (
  options: QueryOptions<DirectorReviewCounts> = {}
) => {
  const client = useApiService()
  const path = apiRoutes.directorReviewCounts

  return useQuery<DirectorReviewCounts>({
    queryKey: ['director-review-counts'],
    queryFn: async () => {
      const response = await client.get(path)
      return response.data
    },
    ...options
  })
}

export const useTransactionCounts = (
  options: QueryOptions<TransactionCounts> = {}
) => {
  const client = useApiService()
  const path = apiRoutes.TransactionCounts

  return useQuery<TransactionCounts>({
    queryKey: ['transaction-counts'],
    queryFn: async () => {
      const response = await client.get(path)
      return response.data
    },
    ...options
  })
}

export const useOrgTransactionCounts = (
  options: QueryOptions<OrgTransactionCounts> = {}
) => {
  const client = useApiService()
  const path = apiRoutes.OrgTransactionCounts

  return useQuery<OrgTransactionCounts>({
    queryKey: ['org-transaction-counts'],
    queryFn: async () => {
      const response = await client.get(path)
      return response.data
    },
    ...options
  })
}

export const useOrgComplianceReportCounts = (
  options: QueryOptions<OrgComplianceReportCounts> = {}
) => {
  const client = useApiService()
  const path = apiRoutes.OrgComplianceReportCounts

  return useQuery<OrgComplianceReportCounts>({
    queryKey: ['org-compliance-report-counts'],
    queryFn: async () => {
      const response = await client.get(path)
      return response.data
    },
    ...options
  })
}

export const useComplianceReportCounts = () => {
  const client = useApiService()
  const path = apiRoutes.complianceReportCounts

  return useQuery<ComplianceReportCounts>({
    queryKey: ['compliance-report-counts'],
    queryFn: async () => {
      const response = await client.get(path)
      return response.data
    }
  })
}
export const useOrgFuelCodeCounts = (
  options: QueryOptions<OrgFuelCodeCounts> = {}
) => {
  const client = useApiService()
  const path = apiRoutes.orgFuelCodeCounts

  return useQuery<OrgFuelCodeCounts>({
    queryKey: ['org-fuel-code-counts'],
    queryFn: async () => {
      const response = await client.get(path)
      return response.data
    },
    ...options
  })
}

export const useInitiativeAgreementCounts = (
  options: QueryOptions<InitiativeAgreementCounts> = {}
) => {
  const client = useApiService()
  const path = apiRoutes.initiativeAgreementCounts

  return useQuery<InitiativeAgreementCounts>({
    queryKey: ['initiative-agreement-counts'],
    queryFn: async () => {
      const response = await client.get(path)
      return response.data
    },
    ...options
  })
}

/** BCeID card: the caller's organization's agreements by status (#4893). */
export const useOrgInitiativeAgreementCounts = (
  options: QueryOptions<OrgInitiativeAgreementCounts> = {}
) => {
  const client = useApiService()
  const path = apiRoutes.orgInitiativeAgreementCounts

  return useQuery<OrgInitiativeAgreementCounts>({
    queryKey: ['org-initiative-agreement-counts'],
    queryFn: async () => {
      const response = await client.get(path)
      return response.data
    },
    ...options
  })
}

export const useCIApplicationCounts = (
  options: QueryOptions<CIApplicationCounts> = {}
) => {
  const client = useApiService()
  const path = apiRoutes.ciApplicationCounts

  return useQuery<CIApplicationCounts>({
    queryKey: ['ci-application-counts'],
    queryFn: async () => {
      const response = await client.get(path)
      return response.data
    },
    ...options
  })
}
