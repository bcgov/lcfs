import { useRef } from 'react'
import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import {
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
  type MutateOptions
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
      (await client.get(apiRoutes.ciApplicationOptions))
        .data as CIApplicationOptions,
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
        await client.post(apiRoutes.getCIApplications, {
          page,
          size,
          sortOrders,
          filters
        })
      ).data as CIApplicationListResponse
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
        await client.get(
          apiRoutes.getCIApplication.replace(
            ':ciApplicationId',
            String(ciApplicationId ?? '')
          )
        )
      ).data as CIApplication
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
  const originatingCiApplicationId = ciApplicationId
  const mutation = useMutation({
    mutationFn: async ({
      ciApplicationId: mutationCiApplicationId,
      payload
    }: {
      ciApplicationId: number | string | undefined | null
      payload: CIApplicationStep4SavePayload
    }) => {
      return (
        await client.put(
          apiRoutes.updateCIApplicationStep4.replace(
            ':ciApplicationId',
            String(mutationCiApplicationId ?? '')
          ),
          payload
        )
      ).data
    },
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['ci-applications'] })
      queryClient.setQueryData(
        QUERY_KEYS.detail(variables.ciApplicationId),
        data
      )
    }
  })

  type PublicOptions = MutateOptions<
    Parameters<
      NonNullable<
        NonNullable<Parameters<typeof mutation.mutate>[1]>['onSuccess']
      >
    >[0],
    Error,
    CIApplicationStep4SavePayload,
    unknown
  >
  const adaptOptions = (options?: PublicOptions) =>
    options &&
    ({
      ...options,
      onSuccess:
        options.onSuccess &&
        ((data, variables, result, context) =>
          options.onSuccess?.(data, variables.payload, result, context)),
      onError:
        options.onError &&
        ((error, variables, result, context) =>
          options.onError?.(error, variables.payload, result, context)),
      onSettled:
        options.onSettled &&
        ((data, error, variables, result, context) =>
          options.onSettled?.(data, error, variables.payload, result, context))
    } satisfies Parameters<typeof mutation.mutate>[1])

  return {
    ...mutation,
    variables: mutation.variables?.payload,
    mutate: (payload: CIApplicationStep4SavePayload, options?: PublicOptions) =>
      mutation.mutate(
        { ciApplicationId: originatingCiApplicationId, payload },
        adaptOptions(options)
      ),
    mutateAsync: (
      payload: CIApplicationStep4SavePayload,
      options?: PublicOptions
    ) =>
      mutation.mutateAsync(
        { ciApplicationId: originatingCiApplicationId, payload },
        adaptOptions(options)
      )
  }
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
    }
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
