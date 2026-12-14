import { useRef } from 'react'
import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import {
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient
} from '@tanstack/react-query'
import type { PaginationParams, QueryOptions } from './types'
import type {
  CIApplication,
  CIApplicationListResponse,
  CIApplicationOptions,
  CIApplicationStep1SavePayload,
  CIApplicationStep3SavePayload,
  CIApplicationStep4SavePayload
} from '@/views/CarbonIntensity/ciApplication.types'
import type { ProposedFuelPathwaysSavePayload } from '@/views/CarbonIntensity/components/ProposedFuelPathwaysStep'
import type { DocumentMetadata } from '@/types/documents'

const QUERY_KEYS = {
  options: ['ci-application-options'],
  facilities: ['ci-application-facilities'],
  list: (pagination: unknown) => ['ci-applications', pagination],
  detail: (id: unknown) => ['ci-application', String(id)],
  approvalSummary: (id: unknown) => [
    'ci-application-approval-summary',
    String(id)
  ],
  approvalSummaryPreview: (id: unknown) => [
    'ci-application-approval-summary-preview',
    String(id)
  ],
  locationSearch: (params: {
    city?: string
    province?: string
    country?: string
  }) => ['ci-facility-location-search', params]
}

export type CIFuelProductionFacility = {
  fuelProductionFacilityId: number
  organizationId?: number | null
  name?: string | null
  city?: string | null
  provinceState?: string | null
  country?: string | null
  iso?: string | null
  nameplateCapacity?: number | null
  nameplateCapacityUnit?: string | null
  contactName?: string | null
  contactEmail?: string | null
  documents?: Array<DocumentMetadata & { mimeType?: string }>
}

type CIApplicationCacheRecord = Record<string, unknown> & {
  ciApplicationId?: number | string
  assignedAnalyst?: unknown
  preliminaryRiskAssessment?: unknown
  priorityScore?: number | null
}

type CIApplicationListCache = Record<string, unknown> & {
  ciApplications?: CIApplicationCacheRecord[]
}

const updateCIApplicationListCaches = (
  queryClient: QueryClient,
  updatedCIApplication: CIApplicationCacheRecord
) => {
  if (!updatedCIApplication?.ciApplicationId) return

  queryClient.setQueriesData<CIApplicationListCache>(
    { queryKey: ['ci-applications'] },
    (current: CIApplicationListCache | undefined) => {
      if (!current?.ciApplications) return current

      return {
        ...current,
        ciApplications: current.ciApplications.map((item) =>
          item.ciApplicationId === updatedCIApplication.ciApplicationId
            ? {
                ...item,
                assignedAnalyst:
                  updatedCIApplication.assignedAnalyst ?? item.assignedAnalyst,
                preliminaryRiskAssessment:
                  updatedCIApplication.preliminaryRiskAssessment ??
                  item.preliminaryRiskAssessment,
                priorityScore:
                  updatedCIApplication.priorityScore ?? item.priorityScore
              }
            : item
        )
      }
    }
  )
}

export const useCIApplicationOptions = (
  options: QueryOptions<CIApplicationOptions> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: QUERY_KEYS.options,
    queryFn: async () =>
      (await client.get<CIApplicationOptions>(apiRoutes.ciApplicationOptions))
        .data,
    staleTime: 60 * 60 * 1000, // 1 hour — lookup data
    gcTime: 60 * 60 * 1000,
    ...options
  })
}

export const useGetCIApplicationFacilities = (
  options: QueryOptions<CIFuelProductionFacility[]> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: QUERY_KEYS.facilities,
    queryFn: async () =>
      (await client.get(apiRoutes.ciApplicationFacilities))
        .data as CIFuelProductionFacility[],
    staleTime: 60 * 1000,
    ...options
  })
}

export const useCreateCIApplicationFacility = () => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: unknown) =>
      (await client.post(apiRoutes.createCIApplicationFacility, payload))
        .data as CIFuelProductionFacility,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.facilities })
    }
  })
}

export const useCIApplicationStatuses = (
  options: QueryOptions<CIApplicationOptions> = {}
) => {
  const result = useCIApplicationOptions(options)
  return {
    ...result,
    data: result.data?.statuses ?? []
  }
}

export type CIFacilityLocationSearchParams = {
  city?: string
  province?: string
  country?: string
}

/** CI Step 1 facility location typeahead. */
export const useCIFacilityLocationSearch = (
  params: CIFacilityLocationSearchParams,
  options: QueryOptions<string[]> = {}
) => {
  const client = useApiService()
  const { city, province, country } = params
  const searchTerm = city || province || country || ''

  return useQuery({
    queryKey: QUERY_KEYS.locationSearch({ city, province, country }),
    queryFn: async () => {
      const query = new URLSearchParams()
      if (city) query.set('city', city)
      else if (province) query.set('province', province)
      else if (country) query.set('country', country)
      const response = await client.get(
        `${apiRoutes.ciApplicationLocationSearch}${query.toString()}`
      )
      return (response.data ?? []) as string[]
    },
    enabled: searchTerm.length >= 1,
    staleTime: 30 * 1000,
    retry: false,
    refetchOnWindowFocus: false,
    ...options
  })
}

export const useGetCIApplications = (
  { page = 1, size = 10, sortOrders = [], filters = [] }: PaginationParams = {},
  options: QueryOptions<CIApplicationListResponse> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: QUERY_KEYS.list({ page, size, sortOrders, filters }),
    queryFn: async () => {
      return (
        await client.post<CIApplicationListResponse>(
          apiRoutes.getCIApplications,
          {
            page,
            size,
            sortOrders,
            filters
          }
        )
      ).data
    },
    staleTime: 60 * 1000,
    ...options
  })
}

export const useGetCIApplication = (
  ciApplicationId: number | string | undefined | null,
  options: QueryOptions<CIApplication> = {}
) => {
  const client = useApiService()
  return useQuery({
    enabled: !!ciApplicationId,
    queryKey: QUERY_KEYS.detail(ciApplicationId),
    queryFn: async () => {
      return (
        await client.get<CIApplication>(
          apiRoutes.getCIApplication.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          )
        )
      ).data
    },
    staleTime: 60 * 1000,
    // Reopened applications must pick up supplier resubmissions immediately.
    refetchOnMount: 'always',
    ...options
  })
}

export const useCreateCIApplication = () => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: CIApplicationStep1SavePayload) => {
      return (await client.post(apiRoutes.createCIApplication, payload)).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.facilities })
      if (data?.ciApplicationId) {
        queryClient.setQueryData(QUERY_KEYS.detail(data.ciApplicationId), data)
      }
    }
  })
}

export const useUpdateCIApplicationStep1 = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: CIApplicationStep1SavePayload) => {
      return (
        await client.put(
          apiRoutes.updateCIApplicationStep1.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          payload
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.facilities })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
    }
  })
}

export const useUpdateCIApplicationStep2 = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: ProposedFuelPathwaysSavePayload) => {
      return (
        await client.put(
          apiRoutes.updateCIApplicationStep2.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          payload
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
    }
  })
}

export const useUpdateCIApplicationStep3 = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: CIApplicationStep3SavePayload) => {
      return (
        await client.put(
          apiRoutes.updateCIApplicationStep3.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          payload
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
    }
  })
}

/**
 * Draft auto-save for the Step 4 consultant block (#4772). Distinct from
 * `useSubmitCIApplication`: this persists without transitioning the status,
 * so applicants no longer lose consultant details by leaving a draft.
 */
export const useUpdateCIApplicationStep4 = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: CIApplicationStep4SavePayload) => {
      return (
        await client.put(
          apiRoutes.updateCIApplicationStep4.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          payload
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
    }
  })
}

export const useSubmitCIApplication = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: unknown) => {
      return (
        await client.post(
          apiRoutes.submitCIApplication.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          payload
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
    }
  })
}

export const useRecordCIDecision = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: unknown) => {
      return (
        await client.post(
          apiRoutes.ciApplicationDecision.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          payload
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      // The Step 5 comment thread is invalidated by the shared
      // <Comments /> widget itself when it posts. Nothing to do here.
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
      // Director approval issues the approval summary (#4810).
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.approvalSummary(ciApplicationId)
      })
    }
  })
}

export type CIApprovalSummary = {
  generatedDocumentId: number
  reference: string
  version: number
  generatedAt: string
  templateVersion: string
  contentHtml: string
}

const approvalSummaryUrl = (
  route: string,
  ciApplicationId: number | string | undefined | null
) => route.replace(':ciApplicationId', String(ciApplicationId ?? ''))

const isNotFound = (error: unknown) =>
  (error as { response?: { status?: number } })?.response?.status === 404

/**
 * The approval summary issued when the Director approved the application
 * (#4810). Resolves to null when none was issued (the API answers 404).
 */
export const useCIApprovalSummary = (
  ciApplicationId: number | string | undefined | null,
  options: QueryOptions<CIApprovalSummary | null> = {}
) => {
  const client = useApiService()
  return useQuery<CIApprovalSummary | null>({
    enabled: !!ciApplicationId,
    queryKey: QUERY_KEYS.approvalSummary(ciApplicationId),
    queryFn: async () => {
      try {
        return (
          await client.get(
            approvalSummaryUrl(
              apiRoutes.ciApplicationApprovalSummary,
              ciApplicationId
            )
          )
        ).data
      } catch (error) {
        if (isNotFound(error)) return null
        throw error
      }
    },
    // An issued summary never changes.
    staleTime: Infinity,
    ...options
  })
}

/** Download the approval summary PDF (rendered once, then served as stored). */
export const useDownloadCIApprovalSummaryPdf = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  return useMutation({
    mutationFn: async () =>
      client.download({
        url: approvalSummaryUrl(
          apiRoutes.ciApplicationApprovalSummaryPdf,
          ciApplicationId
        )
      })
  })
}

/**
 * The approval summary as it would be issued if the Director approved now.
 * Only for Recommended applications; pass ``enabled`` to fetch on demand.
 */
export const useCIApprovalSummaryPreview = (
  ciApplicationId: number | string | undefined | null,
  options: QueryOptions<{ contentHtml: string }> = {}
) => {
  const client = useApiService()
  return useQuery<{ contentHtml: string }>({
    queryKey: QUERY_KEYS.approvalSummaryPreview(ciApplicationId),
    queryFn: async () =>
      (
        await client.get(
          approvalSummaryUrl(
            apiRoutes.ciApplicationApprovalSummaryPreview,
            ciApplicationId
          )
        )
      ).data,
    // Always reflect the application as it is when the preview opens.
    staleTime: 0,
    gcTime: 0,
    ...options,
    enabled: !!ciApplicationId && options.enabled !== false
  })
}

export const useGetCIApplicationAnalysts = (
  options: QueryOptions<unknown> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: ['ci-application-analysts'],
    queryFn: async () =>
      (await client.get(apiRoutes.ciApplicationAnalysts)).data,
    staleTime: 60 * 60 * 1000,
    ...options
  })
}

export const useAssignCIApplicationAnalyst = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (assignedAnalystId: unknown) => {
      return (
        await client.put(
          apiRoutes.assignCIApplicationAnalyst.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          { assignedAnalystId }
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
      updateCIApplicationListCaches(queryClient, data)
    }
  })
}

export const useUpdateCIApplicationRiskAssessment = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  const saveQueueRef = useRef<Promise<unknown>>(Promise.resolve())
  const url = apiRoutes.updateCIApplicationRiskAssessment.replace(
    ':ciApplicationId',
    String(ciApplicationId ?? '')
  )

  return useMutation({
    mutationFn: (payload: unknown) => {
      const request = saveQueueRef.current
        .catch(() => undefined)
        .then(async () => (await client.put(url, payload)).data)
      saveQueueRef.current = request.then(
        () => undefined,
        () => undefined
      )
      return request
    },
    onSuccess: (data) => {
      if (!data?.ciApplicationId) return
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
      updateCIApplicationListCaches(queryClient, data)
    }
  })
}

export const useCompleteCIApplicationVerification1 = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({
      preliminaryRiskAssessment,
      priorityScore
    }: Record<string, unknown>) => {
      return (
        await client.post(
          apiRoutes.completeCIApplicationVerification1.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          { preliminaryRiskAssessment, priorityScore }
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
    }
  })
}

export const useCompleteCIApplicationVerification2 = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({
      preliminaryRiskAssessment,
      priorityScore
    }: Record<string, unknown> = {}) => {
      return (
        await client.post(
          apiRoutes.completeCIApplicationVerification2.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          { preliminaryRiskAssessment, priorityScore }
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
    }
  })
}

export const useRecommendCIApplication = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () => {
      return (
        await client.post(
          apiRoutes.recommendCIApplication.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          {}
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
    }
  })
}

export const useRequestCIApplicationPathwayChanges = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () => {
      return (
        await client.post(
          apiRoutes.requestCIApplicationPathwayChanges.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          {}
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
    }
  })
}

export const useRequestCIApplicationDocumentation = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () => {
      return (
        await client.post(
          apiRoutes.requestCIApplicationDocumentation.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          ),
          {}
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
    }
  })
}

export const useGenerateCIApplicationFuelCodes = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () => {
      return (
        await client.post(
          apiRoutes.generateCIApplicationFuelCodes.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          )
        )
      ).data
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(QUERY_KEYS.detail(ciApplicationId), data)
      updateCIApplicationListCaches(queryClient, data)
    }
  })
}

export const useUpdateCIApplicationGeneratedFuelCode = (
  ciApplicationId: number | string | undefined | null
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({
      generatedFuelCodeId,
      payload
    }: {
      generatedFuelCodeId: string
      payload: unknown
    }) => {
      return (
        await client.put(
          apiRoutes.updateCIApplicationGeneratedFuelCode
            .replace(':ciApplicationId', String(ciApplicationId ?? ''))
            .replace(':generatedFuelCodeId', String(generatedFuelCodeId)),
          payload
        )
      ).data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.detail(ciApplicationId)
      })
    }
  })
}

// The Step 5 comment thread now uses the shared internal_comments
// framework — see <Comments entityType="ciApplication" /> in
// GovernmentDecisionStep. The legacy useGetCIComments / useAddCIComment
// hooks were removed when CI applications were migrated onto it.

export const useDeleteCIApplication = () => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (ciApplicationId: number | string | undefined | null) => {
      return (
        await client.delete(
          apiRoutes.deleteCIApplication.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          )
        )
      ).data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
    }
  })
}
