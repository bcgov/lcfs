import { waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, vi } from 'vite-plus/test'
import { useApiService } from '@/services/useApiService'
import { test } from '@/tests/utils/fixtures'
import {
  useAssignCIApplicationAnalyst,
  useCIApplicationOptions,
  useCIApprovalSummary,
  useCIApprovalSummaryPreview,
  useCIFacilityLocationSearch,
  useCreateCIApplication,
  useDeleteCIApplication,
  useDownloadCIApprovalSummaryPdf,
  useGetCIApplication,
  useGetCIApplications,
  useRecordCIDecision,
  useRequestCIApplicationPathwayChanges,
  useSubmitCIApplication,
  useUpdateCIApplicationRiskAssessment,
  useUpdateCIApplicationStep1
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
      // The Director's approval issues the approval summary (#4810).
      expect(mockInvalidateQueries).toHaveBeenCalledWith({
        queryKey: ['ci-application-approval-summary', '12']
      })
    })
  })

  describe('approval summary', () => {
    test('useCIApprovalSummary GETs the issued summary', async ({
      renderHook,
      query
    }) => {
      const summary = { reference: 'GD-000007', contentHtml: '<p>x</p>' }
      mockGet.mockResolvedValue({ data: summary })

      const { result } = renderHook(() => useCIApprovalSummary(12), [query])

      await waitFor(() => expect(result.current.isSuccess).toBe(true))
      expect(mockGet).toHaveBeenCalledWith(
        '/ci-applications/12/approval-summary'
      )
      expect(result.current.data).toEqual(summary)
    })

    test('useCIApprovalSummary resolves to null when none was issued', async ({
      renderHook,
      query
    }) => {
      mockGet.mockRejectedValue({ response: { status: 404 } })

      const { result } = renderHook(() => useCIApprovalSummary(12), [query])

      await waitFor(() => expect(result.current.isSuccess).toBe(true))
      expect(result.current.data).toBeNull()
    })

    test('useCIApprovalSummary surfaces other errors', async ({
      renderHook,
      query
    }) => {
      mockGet.mockRejectedValue({ response: { status: 500 } })

      const { result } = renderHook(
        () => useCIApprovalSummary(12, { retry: false }),
        [query]
      )

      await waitFor(() => expect(result.current.isError).toBe(true))
    })

    test('useDownloadCIApprovalSummaryPdf downloads the PDF', async ({
      renderHook,
      query
    }) => {
      const mockDownload = vi.fn().mockResolvedValue(undefined)
      vi.mocked(useApiService, { partial: true }).mockReturnValue({
        download: mockDownload
      })

      const { result } = renderHook(
        () => useDownloadCIApprovalSummaryPdf(12),
        [query]
      )
      await result.current.mutateAsync()

      expect(mockDownload).toHaveBeenCalledWith({
        url: '/ci-applications/12/approval-summary/pdf'
      })
    })

    test('useCIApprovalSummaryPreview only fetches when enabled', async ({
      renderHook,
      query
    }) => {
      mockGet.mockResolvedValue({ data: { contentHtml: '<p>preview</p>' } })

      const { result, rerender } = renderHook(
        ({ enabled }) => useCIApprovalSummaryPreview(12, { enabled }),
        [query],
        { initialProps: { enabled: false } }
      )
      expect(mockGet).not.toHaveBeenCalled()

      rerender({ enabled: true })

      await waitFor(() => expect(result.current.isSuccess).toBe(true))
      expect(mockGet).toHaveBeenCalledWith(
        '/ci-applications/12/approval-summary/preview'
      )
      expect(result.current.data).toEqual({ contentHtml: '<p>preview</p>' })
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
