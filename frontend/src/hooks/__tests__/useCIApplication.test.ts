import { act, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, vi } from 'vite-plus/test'
import { useApiService } from '@/services/useApiService'
import type { CIApplicationStep4SavePayload } from '@/views/CarbonIntensity/ciApplication.types'
import { test } from '@/tests/utils/fixtures'
import {
  useAssignCIApplicationAnalyst,
  useCIApplicationOptions,
  useCIFacilityLocationSearch,
  useCreateCIApplication,
  useDeleteCIApplication,
  useGetCIApplication,
  useGetCIApplications,
  useRecordCIDecision,
  useRequestCIApplicationPathwayChanges,
  useSubmitCIApplication,
  useUpdateCIApplicationRiskAssessment,
  useUpdateCIApplicationStep1,
  useUpdateCIApplicationStep4
} from '../useCIApplication'

vi.mock('@/services/useApiService')

const mockInvalidateQueries = vi.fn()
const mockSetQueryData = vi.fn()
const mockSetQueriesData = vi.fn()

vi.mock('@tanstack/react-query', async () => {
  const actual = await vi.importActual<typeof import('@tanstack/react-query')>(
    '@tanstack/react-query'
  )
  return {
    ...actual,
    useQueryClient: () => ({
      invalidateQueries: mockInvalidateQueries,
      setQueryData: mockSetQueryData,
      setQueriesData: mockSetQueriesData
    })
  }
})

describe('useCIApplication hooks', () => {
  const mockGet = vi.fn()
  const mockPost = vi.fn()
  const mockPut = vi.fn()
  const mockDelete = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(useApiService, { partial: true }).mockReturnValue({
      get: mockGet,
      post: mockPost,
      put: mockPut,
      delete: mockDelete
    })
  })

  afterEach(() => vi.clearAllMocks())

  // ------------------------------------------------------------------
  // useCIApplicationOptions
  // ------------------------------------------------------------------

  describe('useCIApplicationOptions', () => {
    test('GETs /ci-applications/table-options and returns data', async ({
      renderHook,
      query
    }) => {
      const data = { statuses: [], unitsOfMeasure: [] }
      mockGet.mockResolvedValue({ data })

      const { result } = renderHook(() => useCIApplicationOptions(), [query])

      await waitFor(() => expect(result.current.isSuccess).toBe(true))
      expect(result.current.data).toEqual(data)
      expect(mockGet).toHaveBeenCalledWith('/ci-applications/table-options')
    })

    test('surfaces errors', async ({ renderHook, query }) => {
      const err = new Error('boom')
      mockGet.mockRejectedValue(err)
      const { result } = renderHook(() => useCIApplicationOptions(), [query])
      await waitFor(() => expect(result.current.isError).toBe(true))
      expect(result.current.error).toBe(err)
    })
  })

  describe('useCIFacilityLocationSearch', () => {
    test('GETs /ci-applications/location-search with city param', async ({
      renderHook,
      query
    }) => {
      mockGet.mockResolvedValue({ data: ['Vancouver, BC, Canada'] })

      const { result } = renderHook(
        () => useCIFacilityLocationSearch({ city: 'Van' }),
        [query]
      )

      await waitFor(() => expect(result.current.isSuccess).toBe(true))
      expect(result.current.data).toEqual(['Vancouver, BC, Canada'])
      expect(mockGet).toHaveBeenCalledWith(
        '/ci-applications/location-search?city=Van'
      )
    })

    test('does not fetch when no search term is provided', async ({
      renderHook,
      query
    }) => {
      const { result } = renderHook(
        () => useCIFacilityLocationSearch({}),
        [query]
      )

      expect(result.current.fetchStatus).toBe('idle')
      expect(mockGet).not.toHaveBeenCalled()
    })
  })

  // ------------------------------------------------------------------
  // useGetCIApplications (paginated list)
  // ------------------------------------------------------------------

  describe('useGetCIApplications', () => {
    test('POSTs /ci-applications/list with default pagination', async ({
      renderHook,
      query
    }) => {
      const data = { ciApplications: [], pagination: { total: 0 } }
      mockPost.mockResolvedValue({ data })

      const { result } = renderHook(() => useGetCIApplications(), [query])
      await waitFor(() => expect(result.current.isSuccess).toBe(true))
      expect(mockPost).toHaveBeenCalledWith('/ci-applications/list', {
        page: 1,
        size: 10,
        sortOrders: [],
        filters: []
      })
    })

    test('passes through custom pagination', async ({ renderHook, query }) => {
      mockPost.mockResolvedValue({
        data: { ciApplications: [], pagination: {} }
      })
      const params = {
        page: 3,
        size: 25,
        sortOrders: [{ field: 'updateDate', direction: 'desc' }],
        filters: [{ field: 'facilityCountry', filter: 'Canada' }]
      }
      const { result } = renderHook(() => useGetCIApplications(params), [query])
      await waitFor(() => expect(result.current.isSuccess).toBe(true))
      expect(mockPost).toHaveBeenCalledWith('/ci-applications/list', params)
    })
  })

  // ------------------------------------------------------------------
  // useGetCIApplication (single)
  // ------------------------------------------------------------------

  describe('useGetCIApplication', () => {
    test('GETs /ci-applications/:id when id is provided', async ({
      renderHook,
      query
    }) => {
      const data = { ciApplicationId: 7 }
      mockGet.mockResolvedValue({ data })
      const { result } = renderHook(() => useGetCIApplication(7), [query])
      await waitFor(() => expect(result.current.isSuccess).toBe(true))
      expect(mockGet).toHaveBeenCalledWith('/ci-applications/7')
      expect(result.current.data).toEqual(data)
    })

    test('refreshes cached workflow flags when the detail page mounts', async ({
      renderHook,
      query
    }) => {
      const cached = { ciApplicationId: 7, documentUploadEnabled: true }
      const latest = { ciApplicationId: 7, documentUploadEnabled: false }
      query.client.setQueryData(['ci-application', '7'], cached)
      mockGet.mockResolvedValue({ data: latest })

      const { result } = renderHook(() => useGetCIApplication(7), [query])

      await waitFor(() => expect(result.current.data).toEqual(latest))
      expect(mockGet).toHaveBeenCalledWith('/ci-applications/7')
    })

    test('does not fetch when id is undefined', ({ renderHook, query }) => {
      const { result } = renderHook(
        () => useGetCIApplication(undefined),
        [query]
      )
      expect(result.current.fetchStatus).toBe('idle')
      expect(mockGet).not.toHaveBeenCalled()
    })

    test('does not fetch when id is null', ({ renderHook, query }) => {
      const { result } = renderHook(() => useGetCIApplication(null), [query])
      expect(result.current.fetchStatus).toBe('idle')
      expect(mockGet).not.toHaveBeenCalled()
    })
  })

  // ------------------------------------------------------------------
  // useCreateCIApplication
  // ------------------------------------------------------------------

  describe('useCreateCIApplication', () => {
    test('POSTs /ci-applications and primes detail cache on success', async ({
      renderHook,
      query
    }) => {
      const created = { ciApplicationId: 99, facilityCountry: 'Argentina' }
      mockPost.mockResolvedValue({ data: created })

      const { result } = renderHook(() => useCreateCIApplication(), [query])
      const payload = { facilityCountry: 'Argentina' }
      const out = await result.current.mutateAsync(payload)

      expect(mockPost).toHaveBeenCalledWith('/ci-applications', payload)
      expect(out).toEqual(created)
      expect(mockInvalidateQueries).toHaveBeenCalledWith({
        queryKey: ['ci-applications']
      })
      expect(mockSetQueryData).toHaveBeenCalledWith(
        ['ci-application', '99'],
        created
      )
    })

    test('propagates errors', async ({ renderHook, query }) => {
      mockPost.mockRejectedValue(new Error('api down'))
      const { result } = renderHook(() => useCreateCIApplication(), [query])
      await expect(result.current.mutateAsync({})).rejects.toThrow('api down')
    })
  })

  // ------------------------------------------------------------------
  // useUpdateCIApplicationStep1
  // ------------------------------------------------------------------

  describe('useUpdateCIApplicationStep1', () => {
    test('PUTs /ci-applications/:id/step1 and updates cache', async ({
      renderHook,
      query
    }) => {
      const updated = { ciApplicationId: 12, facilityCountry: 'Canada' }
      mockPut.mockResolvedValue({ data: updated })

      const { result } = renderHook(
        () => useUpdateCIApplicationStep1(12),
        [query]
      )
      const out = await result.current.mutateAsync({
        facilityCountry: 'Canada'
      })

      expect(mockPut).toHaveBeenCalledWith('/ci-applications/12/step1', {
        facilityCountry: 'Canada'
      })
      expect(out).toEqual(updated)
      expect(mockInvalidateQueries).toHaveBeenCalledWith({
        queryKey: ['ci-applications']
      })
      expect(mockSetQueryData).toHaveBeenCalledWith(
        ['ci-application', '12'],
        updated
      )
    })
  })

  describe('useUpdateCIApplicationStep4', () => {
    test('passes payload variables to per-call callbacks', async ({
      renderHook,
      query
    }) => {
      const payload = {
        consultantConsent: true,
        consultantName: 'Sam',
        consultantCompany: 'Company',
        consultantEmail: 'sam@example.com'
      }
      const response = { ciApplicationId: 101 }
      const error = new Error('save failed')
      const onSuccess = vi.fn()
      const onError = vi.fn()
      const onSettled = vi.fn()
      const { result } = renderHook(
        () => useUpdateCIApplicationStep4(101),
        [query]
      )
      mockPut
        .mockResolvedValueOnce({ data: response })
        .mockRejectedValueOnce(error)

      await act(async () => {
        await result.current.mutateAsync(payload, {
          onSuccess: (data, variables) => {
            const typedPayload: CIApplicationStep4SavePayload = variables
            onSuccess(data, typedPayload)
          },
          onSettled: (data, failure, variables) =>
            onSettled(data, failure, variables)
        })
      })
      await waitFor(() => expect(result.current.variables).toEqual(payload))
      const publicVariables: CIApplicationStep4SavePayload | undefined =
        result.current.variables
      expect(publicVariables).toEqual(payload)
      expect(onSuccess).toHaveBeenCalledWith(response, payload)
      expect(onSettled).toHaveBeenCalledWith(response, null, payload)

      act(() => {
        result.current.mutate(payload, {
          onError: (failure, variables) => {
            const typedPayload: CIApplicationStep4SavePayload = variables
            onError(failure, typedPayload)
          },
          onSettled: (data, failure, variables) =>
            onSettled(data, failure, variables)
        })
      })
      await waitFor(() => expect(onError).toHaveBeenCalledWith(error, payload))
      expect(onSettled).toHaveBeenLastCalledWith(undefined, error, payload)
    })

    test('keeps a pending autosave under its originating application after rerender', async ({
      renderHook,
      query
    }) => {
      const applicationA = 101
      const applicationB = 202
      const applicationBData = {
        ciApplicationId: applicationB,
        consultantName: 'B original'
      }
      const applicationAResponse = {
        ciApplicationId: applicationA,
        consultantName: 'A autosaved'
      }
      const cache = new Map<string, unknown>([
        [
          JSON.stringify(['ci-application', String(applicationB)]),
          applicationBData
        ]
      ])
      mockSetQueryData.mockImplementation((key, value) => {
        cache.set(JSON.stringify(key), value)
      })

      let resolveApplicationA:
        | ((value: { data: typeof applicationAResponse }) => void)
        | undefined
      mockPut.mockImplementation(
        () =>
          new Promise<{ data: typeof applicationAResponse }>((resolve) => {
            resolveApplicationA = resolve
          })
      )

      const payload = {
        consultantConsent: true,
        consultantName: 'A autosaved',
        consultantCompany: 'A company',
        consultantEmail: 'a@example.com'
      }
      let applicationId = applicationA
      const { result, rerender } = renderHook(
        () => useUpdateCIApplicationStep4(applicationId),
        [query]
      )

      const pendingSave = result.current.mutateAsync(payload)
      await waitFor(() => expect(mockPut).toHaveBeenCalled())

      applicationId = applicationB
      rerender()
      await act(async () => {
        resolveApplicationA?.({ data: applicationAResponse })
        await pendingSave
      })

      expect(mockPut).toHaveBeenCalledWith(
        '/ci-applications/101/step4',
        payload
      )
      expect(cache.get(JSON.stringify(['ci-application', '101']))).toEqual(
        applicationAResponse
      )
      expect(cache.get(JSON.stringify(['ci-application', '202']))).toBe(
        applicationBData
      )
      expect(mockSetQueryData).not.toHaveBeenCalledWith(
        ['ci-application', '202'],
        applicationAResponse
      )
    })
  })

  describe('useAssignCIApplicationAnalyst', () => {
    test('PUTs /ci-applications/:id/assign and updates detail and list caches', async ({
      renderHook,
      query
    }) => {
      const updated = {
        ciApplicationId: 12,
        assignedAnalyst: null,
        preliminaryRiskAssessment: 'Low',
        priorityScore: 120
      }
      mockPut.mockResolvedValue({ data: updated })

      const { result } = renderHook(
        () => useAssignCIApplicationAnalyst(12),
        [query]
      )
      const out = await result.current.mutateAsync(null)

      expect(mockPut).toHaveBeenCalledWith('/ci-applications/12/assign', {
        assignedAnalystId: null
      })
      expect(out).toEqual(updated)
      expect(mockInvalidateQueries).toHaveBeenCalledWith({
        queryKey: ['ci-applications']
      })
      expect(mockSetQueryData).toHaveBeenCalledWith(
        ['ci-application', '12'],
        updated
      )
      expect(mockSetQueriesData).toHaveBeenCalledWith(
        { queryKey: ['ci-applications'] },
        expect.any(Function)
      )
    })
  })

  // ------------------------------------------------------------------
  // useDeleteCIApplication
  // ------------------------------------------------------------------

  // ------------------------------------------------------------------
  // useSubmitCIApplication
  // ------------------------------------------------------------------

  describe('useSubmitCIApplication', () => {
    test('POSTs /ci-applications/:id/submit and updates cache', async ({
      renderHook,
      query
    }) => {
      const submitted = { ciApplicationId: 12, status: { status: 'Submitted' } }
      mockPost.mockResolvedValue({ data: submitted })

      const { result } = renderHook(() => useSubmitCIApplication(12), [query])
      const out = await result.current.mutateAsync({
        declarationInformationTrue: true,
        declarationResponse8Weeks: true,
        declarationSection206: true,
        consultantConsent: false,
        consultantName: null,
        consultantCompany: null,
        consultantEmail: null
      })

      expect(mockPost).toHaveBeenCalledWith(
        '/ci-applications/12/submit',
        expect.objectContaining({ declarationInformationTrue: true })
      )
      expect(out).toEqual(submitted)
      expect(mockSetQueryData).toHaveBeenCalledWith(
        ['ci-application', '12'],
        submitted
      )
    })
  })

  // ------------------------------------------------------------------
  // useRecordCIDecision
  // ------------------------------------------------------------------

  describe('useRecordCIDecision', () => {
    test('POSTs /ci-applications/:id/decision and invalidates the list cache', async ({
      renderHook,
      query
    }) => {
      const completed = { ciApplicationId: 12, status: { status: 'Completed' } }
      mockPost.mockResolvedValue({ data: completed })

      const { result } = renderHook(() => useRecordCIDecision(12), [query])
      const out = await result.current.mutateAsync({ status: 'Completed' })

      expect(mockPost).toHaveBeenCalledWith('/ci-applications/12/decision', {
        status: 'Completed'
      })
      expect(out).toEqual(completed)
      expect(mockInvalidateQueries).toHaveBeenCalledWith({
        queryKey: ['ci-applications']
      })
    })
  })

  describe('useUpdateCIApplicationRiskAssessment', () => {
    test('PUTs /ci-applications/:id/risk-assessment and updates caches', async ({
      renderHook,
      query
    }) => {
      const saved = {
        ciApplicationId: 12,
        preliminaryRiskAssessment: 'Low',
        priorityScore: 42
      }
      mockPut.mockResolvedValue({ data: saved })

      const { result } = renderHook(
        () => useUpdateCIApplicationRiskAssessment(12),
        [query]
      )
      const out = await result.current.mutateAsync({
        preliminaryRiskAssessment: 'Low',
        priorityScore: 42
      })

      expect(mockPut).toHaveBeenCalledWith(
        '/ci-applications/12/risk-assessment',
        { preliminaryRiskAssessment: 'Low', priorityScore: 42 }
      )
      expect(out).toEqual(saved)
      expect(mockSetQueryData).toHaveBeenCalledWith(
        ['ci-application', '12'],
        saved
      )
    })

    test('serializes PUTs so the latest autosave owns the final cache state', async ({
      renderHook,
      query
    }) => {
      const first = {
        ciApplicationId: 12,
        preliminaryRiskAssessment: 'Low',
        priorityScore: 10
      }
      const latest = {
        ciApplicationId: 12,
        preliminaryRiskAssessment: 'High',
        priorityScore: 20
      }
      let resolveFirst
      mockPut
        .mockImplementationOnce(
          () =>
            new Promise((resolve) => {
              resolveFirst = resolve
            })
        )
        .mockResolvedValueOnce({ data: latest })

      const { result } = renderHook(
        () => useUpdateCIApplicationRiskAssessment(12),
        [query]
      )

      result.current.mutate({
        preliminaryRiskAssessment: 'Low',
        priorityScore: 10
      })
      await waitFor(() => expect(mockPut).toHaveBeenCalledTimes(1))

      result.current.mutate({
        preliminaryRiskAssessment: 'High',
        priorityScore: 20
      })
      await Promise.resolve()

      resolveFirst!({ data: first })

      await waitFor(() => expect(mockPut).toHaveBeenCalledTimes(2))
      expect(mockPut).toHaveBeenLastCalledWith(
        '/ci-applications/12/risk-assessment',
        { preliminaryRiskAssessment: 'High', priorityScore: 20 }
      )
      expect(mockSetQueryData).toHaveBeenLastCalledWith(
        ['ci-application', '12'],
        latest
      )
      expect(mockSetQueryData).toHaveBeenCalledWith(
        ['ci-application', '12'],
        first
      )
    })

    test('continues with the latest queued autosave after an earlier PUT fails', async ({
      renderHook,
      query
    }) => {
      const latest = {
        ciApplicationId: 12,
        preliminaryRiskAssessment: 'High',
        priorityScore: 20
      }
      mockPut
        .mockRejectedValueOnce(new Error('temporary failure'))
        .mockResolvedValueOnce({ data: latest })

      const { result } = renderHook(
        () => useUpdateCIApplicationRiskAssessment(12),
        [query]
      )

      result.current.mutate({
        preliminaryRiskAssessment: 'Low',
        priorityScore: 10
      })
      result.current.mutate({
        preliminaryRiskAssessment: 'High',
        priorityScore: 20
      })

      await waitFor(() => expect(mockPut).toHaveBeenCalledTimes(2))
      await waitFor(() =>
        expect(mockSetQueryData).toHaveBeenLastCalledWith(
          ['ci-application', '12'],
          latest
        )
      )
    })
  })

  describe('useRequestCIApplicationPathwayChanges', () => {
    test('POSTs the supplemental pathway request and updates the detail cache', async ({
      renderHook,
      query
    }) => {
      const submitted = {
        ciApplicationId: 12,
        status: { status: 'Submitted' },
        pathwaySupplementalEditEnabled: true,
        pathwayChangesRequestedAt: '2026-06-10T10:00:00Z'
      }
      mockPost.mockResolvedValue({ data: submitted })

      const { result } = renderHook(
        () => useRequestCIApplicationPathwayChanges(12),
        [query]
      )
      const out = await result.current.mutateAsync()

      expect(mockPost).toHaveBeenCalledWith(
        '/ci-applications/12/request-pathway-changes',
        {}
      )
      expect(out).toEqual(submitted)
      expect(mockSetQueryData).toHaveBeenCalledWith(
        ['ci-application', '12'],
        submitted
      )
    })
  })

  // Step 5 comments now use the shared <Comments entityType="ciApplication" />
  // widget via the internal_comments framework — see useComments. The
  // legacy useGetCIComments / useAddCIComment hooks were removed along
  // with the /ci-applications/{id}/comments endpoints.

  describe('useDeleteCIApplication', () => {
    test('DELETEs /ci-applications/:id and invalidates the list cache', async ({
      renderHook,
      query
    }) => {
      mockDelete.mockResolvedValue({
        data: { message: 'CI application deleted.' }
      })
      const { result } = renderHook(() => useDeleteCIApplication(), [query])

      await result.current.mutateAsync(50)

      expect(mockDelete).toHaveBeenCalledWith('/ci-applications/50')
      expect(mockInvalidateQueries).toHaveBeenCalledWith({
        queryKey: ['ci-applications']
      })
    })
  })
})
