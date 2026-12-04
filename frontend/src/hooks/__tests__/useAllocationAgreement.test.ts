import { waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'
import {
  useAllocationAgreementOptions,
  useGetAllocationAgreements,
  useGetAllAllocationAgreements,
  useGetAllocationAgreementsList,
  useGetAllocationAgreementsIndex,
  useSaveAllocationAgreement,
  useUpdateAllocationAgreement,
  useDeleteAllocationAgreement,
  useImportAllocationAgreement,
  useGetAllocationAgreementImportJobStatus
} from '@/hooks/useAllocationAgreement'
import { useApiService } from '@/services/useApiService'
import { test } from '@/tests/utils/fixtures'
import axios from 'axios'
import type { Filter, SortOrder } from '../types'
import { apiRoutes } from '@/constants/routes'

const createMockApiService = <TMethods extends object>(methods: TMethods) =>
  Object.assign(axios.create(), {
    download: async () => undefined,
    ...methods
  })

vi.mock('@/services/useApiService')

describe('useAllocationAgreementOptions', () => {
  const mockGet = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useApiService).mockReturnValue(
      createMockApiService({ get: mockGet })
    )
  })

  test('should fetch allocation agreement options successfully', async ({
    renderHook,
    query
  }) => {
    const mockData = { options: ['option1', 'option2'] }
    mockGet.mockResolvedValueOnce({ data: mockData })

    const { result } = renderHook(
      () => useAllocationAgreementOptions({ compliancePeriod: '2024' }),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data).toEqual(mockData)
    expect(mockGet).toHaveBeenCalledWith(
      expect.stringContaining('compliancePeriod=2024')
    )
  })

  test('should handle missing compliance period', ({ renderHook, query }) => {
    const { result } = renderHook(
      () => useAllocationAgreementOptions({}),
      [query]
    )

    expect(result.current.isLoading).toBe(false)
    expect(result.current.isError).toBe(false)
    expect(result.current.data).toBeUndefined()
    expect(mockGet).not.toHaveBeenCalled()
  })

  test('should not fetch when compliance period is missing', ({
    renderHook,
    query
  }) => {
    const { result } = renderHook(
      () => useAllocationAgreementOptions({ compliancePeriod: null }),
      [query]
    )

    expect(result.current.isLoading).toBe(false)
    expect(result.current.isError).toBe(false)
    expect(result.current.data).toBeUndefined()
    expect(mockGet).not.toHaveBeenCalled()
  })

  test('should handle fetch errors when compliance period is provided', async ({
    renderHook,
    query
  }) => {
    const mockError = new Error('API Error')
    mockGet.mockRejectedValue(mockError)

    const { result } = renderHook(
      () =>
        useAllocationAgreementOptions(
          { compliancePeriod: '2024' },
          { retry: false }
        ),
      [query]
    )

    await waitFor(() => expect(result.current.isError).toBe(true), {
      timeout: 2000
    })
    expect(result.current.error).toEqual(mockError)
  })

  test('should be disabled when enabled is false', ({ renderHook, query }) => {
    const { result } = renderHook(
      () =>
        useAllocationAgreementOptions(
          { compliancePeriod: '2024' },
          { enabled: false }
        ),
      [query]
    )

    expect(result.current.isLoading).toBe(false)
    expect(mockGet).not.toHaveBeenCalled()
  })
})

describe('useGetAllocationAgreements', () => {
  const mockPost = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useApiService).mockReturnValue(
      createMockApiService({ post: mockPost })
    )
  })

  test('should fetch allocation agreements successfully', async ({
    renderHook,
    query
  }) => {
    const mockData = { agreements: [], totalCount: 0 }
    mockPost.mockResolvedValueOnce({ data: mockData })

    const { result } = renderHook(
      () => useGetAllocationAgreements('123', { page: 1, size: 10 }),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data).toEqual(mockData)
    expect(mockPost).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        complianceReportId: '123',
        page: 1,
        size: 10
      })
    )
  })

  test('should handle missing compliance report ID', ({
    renderHook,
    query
  }) => {
    const { result } = renderHook(
      () => useGetAllocationAgreements(null, { page: 1, size: 10 }),
      [query]
    )

    expect(result.current.isLoading).toBe(false)
    expect(result.current.isError).toBe(false)
    expect(result.current.data).toBeUndefined()
    expect(mockPost).not.toHaveBeenCalled()
  })

  test('should not fetch when compliance report ID is missing', ({
    renderHook,
    query
  }) => {
    const { result } = renderHook(
      () => useGetAllocationAgreements(null, { page: 1, size: 10 }),
      [query]
    )

    expect(result.current.isLoading).toBe(false)
    expect(result.current.isError).toBe(false)
    expect(result.current.data).toBeUndefined()
    expect(mockPost).not.toHaveBeenCalled()
  })

  test('should handle fetch errors when compliance report ID is provided', async ({
    renderHook,
    query
  }) => {
    const mockError = new Error('API Error')
    mockPost.mockRejectedValue(mockError)

    const { result } = renderHook(
      () =>
        useGetAllocationAgreements(
          '123',
          { page: 1, size: 10 },
          { retry: false }
        ),
      [query]
    )

    await waitFor(() => expect(result.current.isError).toBe(true), {
      timeout: 2000
    })
    expect(result.current.error).toEqual(mockError)
  })
})

describe('useGetAllAllocationAgreements', () => {
  const mockPost = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useApiService).mockReturnValue(
      createMockApiService({ post: mockPost })
    )
  })

  test('should fetch all allocation agreements successfully', async ({
    renderHook,
    query
  }) => {
    const mockData = { agreements: [], totalCount: 0 }
    mockPost.mockResolvedValueOnce({ data: mockData })

    const { result } = renderHook(
      () => useGetAllAllocationAgreements('123', { page: 1, size: 10 }),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data).toEqual(mockData)
    expect(mockPost).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        complianceReportId: '123',
        page: 1,
        size: 10
      })
    )
  })

  test('should handle missing compliance report ID', ({
    renderHook,
    query
  }) => {
    const { result } = renderHook(
      () => useGetAllAllocationAgreements(null, { page: 1, size: 10 }),
      [query]
    )

    expect(result.current.isLoading).toBe(false)
    expect(result.current.isError).toBe(false)
    expect(result.current.data).toBeUndefined()
    expect(mockPost).not.toHaveBeenCalled()
  })

  test('should not fetch when compliance report ID is missing', ({
    renderHook,
    query
  }) => {
    const { result } = renderHook(
      () => useGetAllAllocationAgreements(null, { page: 1, size: 10 }),
      [query]
    )

    expect(result.current.isLoading).toBe(false)
    expect(result.current.isError).toBe(false)
    expect(result.current.data).toBeUndefined()
    expect(mockPost).not.toHaveBeenCalled()
  })
})

describe('useGetAllocationAgreementsList', () => {
  const mockPost = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useApiService).mockReturnValue(
      createMockApiService({ post: mockPost })
    )
  })

  test('should fetch allocation agreements list successfully', async ({
    renderHook,
    query
  }) => {
    const mockData = { agreements: [], totalCount: 0 }
    mockPost.mockResolvedValueOnce({ data: mockData })

    const { result } = renderHook(
      () =>
        useGetAllocationAgreementsList(
          { complianceReportId: '123' },
          { page: 1, size: 10 }
        ),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data).toEqual(mockData)
    expect(mockPost).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        complianceReportId: '123',
        changelog: false,
        page: 1,
        size: 10
      })
    )
  })

  test('should handle changelog parameter', async ({ renderHook, query }) => {
    const mockData = { agreements: [], totalCount: 0 }
    mockPost.mockResolvedValueOnce({ data: mockData })

    const { result } = renderHook(
      () =>
        useGetAllocationAgreementsList(
          { complianceReportId: '123', changelog: true },
          { page: 1, size: 10 }
        ),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data).toEqual(mockData)
    expect(mockPost).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        complianceReportId: '123',
        changelog: true,
        page: 1,
        size: 10
      })
    )
  })
})

describe('useSaveAllocationAgreement', () => {
  const mockPost = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useApiService).mockReturnValue(
      createMockApiService({ post: mockPost })
    )
  })

  test('should save allocation agreement successfully', async ({
    renderHook,
    query
  }) => {
    const mockData = { id: 1, success: true }
    mockPost.mockResolvedValueOnce({ data: mockData })

    const { result } = renderHook(
      () => useSaveAllocationAgreement({ complianceReportId: '123' }),
      [query]
    )

    const testData = { name: 'Test Agreement' }
    result.current.mutate(testData)

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(mockPost).toHaveBeenCalledWith(
      expect.any(String),
      expect.objectContaining({
        complianceReportId: '123',
        name: 'Test Agreement'
      })
    )
  })

  test('should handle missing compliance report ID', async ({
    renderHook,
    query
  }) => {
    const { result } = renderHook(
      () => useSaveAllocationAgreement({ complianceReportId: '' }),
      [query]
    )

    const testData = { name: 'Test Agreement' }
    result.current.mutate(testData)

    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error?.message).toBe(
      'Compliance report ID is required'
    )
  })

  test('should handle missing data', async ({ renderHook, query }) => {
    const { result } = renderHook(
      () => useSaveAllocationAgreement({ complianceReportId: '123' }),
      [query]
    )

    result.current.mutate(null)

    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error?.message).toBe(
      'Allocation agreement data is required'
    )
  })

  test('keeps unsaved quarterly edits after validation and retries with the selected category', async ({
    renderHook,
    query
  }) => {
    const validationError = {
      isAxiosError: true,
      response: {
        status: 422,
        data: {
          errors: [{ fields: ['fuelCategory'], message: 'field required' }]
        }
      }
    }
    const onError = vi.fn()
    mockPost.mockImplementation((url, data) => {
      if (url === apiRoutes.saveAllocationAgreements) {
        return data.fuelCategory
          ? Promise.resolve({ data: { ...data, allocationAgreementId: 1 } })
          : Promise.reject(validationError)
      }
      return Promise.resolve({ data: { allocationAgreements: [] } })
    })

    const { result } = renderHook(
      () => ({
        list: useGetAllocationAgreementsList({ complianceReportId: '123' }),
        save: useSaveAllocationAgreement(
          { complianceReportId: '123' },
          { onError }
        )
      }),
      [query]
    )
    await waitFor(() => expect(result.current.list.isSuccess).toBe(true))

    const row = { fuelType: 'Electricity', q1Quantity: 23 }
    result.current.save.mutate(row)
    await waitFor(() => expect(result.current.save.isError).toBe(true))

    expect(onError.mock.calls[0].slice(0, 2)).toEqual([validationError, row])
    expect(
      mockPost.mock.calls.filter(
        ([url]) => url === apiRoutes.getAllAllocationAgreements
      )
    ).toHaveLength(1)

    result.current.save.mutate({ ...row, fuelCategory: 'Diesel' })
    await waitFor(() => expect(result.current.save.isSuccess).toBe(true))
    expect(mockPost).toHaveBeenCalledWith(
      apiRoutes.saveAllocationAgreements,
      expect.objectContaining({ fuelCategory: 'Diesel', q1Quantity: 23 })
    )
  })
})

describe('useUpdateAllocationAgreement', () => {
  const mockPut = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useApiService).mockReturnValue(
      createMockApiService({ put: mockPut })
    )
  })

  test('should provide mutation function for update operations', ({
    renderHook,
    query
  }) => {
    const { result } = renderHook(
      () => useUpdateAllocationAgreement({ complianceReportId: '123' }),
      [query]
    )

    expect(result.current.mutate).toBeDefined()
    expect(typeof result.current.mutate).toBe('function')
    expect(result.current.isIdle).toBe(true)
  })

  test('should handle API errors in update operations', async ({
    renderHook,
    query
  }) => {
    const mockError = new Error('Update failed')
    mockPut.mockRejectedValueOnce(mockError)

    const { result } = renderHook(
      () => useUpdateAllocationAgreement({ complianceReportId: '123' }),
      [query]
    )

    const testData = { id: '1', name: 'Updated Agreement' }
    result.current.mutate(testData)

    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toEqual(mockError)
  })
})

describe('useDeleteAllocationAgreement', () => {
  const mockDelete = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useApiService).mockReturnValue(
      createMockApiService({ delete: mockDelete })
    )
  })

  test('should provide mutation function for delete operations', ({
    renderHook,
    query
  }) => {
    const { result } = renderHook(
      () => useDeleteAllocationAgreement({ complianceReportId: '123' }),
      [query]
    )

    expect(result.current.mutate).toBeDefined()
    expect(typeof result.current.mutate).toBe('function')
    expect(result.current.isIdle).toBe(true)
  })

  test('should handle API errors in delete operations', async ({
    renderHook,
    query
  }) => {
    const mockError = new Error('Delete failed')
    mockDelete.mockRejectedValueOnce(mockError)

    const { result } = renderHook(
      () => useDeleteAllocationAgreement({ complianceReportId: '123' }),
      [query]
    )

    result.current.mutate('agreement-id-123')

    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toEqual(mockError)
  })
})

describe('useImportAllocationAgreement', () => {
  const mockPost = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useApiService).mockReturnValue(
      createMockApiService({ post: mockPost })
    )
  })

  test('should provide mutation function for import operations', ({
    renderHook,
    query
  }) => {
    const { result } = renderHook(
      () => useImportAllocationAgreement('123'),
      [query]
    )

    expect(result.current.mutate).toBeDefined()
    expect(typeof result.current.mutate).toBe('function')
    expect(result.current.isIdle).toBe(true)
  })

  test('should handle API errors in import operations', async ({
    renderHook,
    query
  }) => {
    const mockError = new Error('Import failed')
    mockPost.mockRejectedValueOnce(mockError)

    const { result } = renderHook(
      () => useImportAllocationAgreement('123'),
      [query]
    )

    const file = new File(['test'], 'test.csv')
    result.current.mutate({ file, isOverwrite: false })

    await waitFor(() => expect(result.current.isError).toBe(true))
    expect(result.current.error).toEqual(mockError)
  })
})

describe('useGetAllocationAgreementImportJobStatus', () => {
  const mockGet = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useApiService).mockReturnValue(
      createMockApiService({ get: mockGet })
    )
  })

  test('should fetch job status successfully', async ({
    renderHook,
    query
  }) => {
    const mockData = { status: 'completed', progress: 100 }
    mockGet.mockResolvedValueOnce({ data: mockData })

    const { result } = renderHook(
      () => useGetAllocationAgreementImportJobStatus('job-123'),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data).toEqual(mockData)
    expect(mockGet).toHaveBeenCalledWith(expect.stringContaining('job-123'))
  })

  test('should not fetch when job ID is missing', ({ renderHook, query }) => {
    const { result } = renderHook(
      () => useGetAllocationAgreementImportJobStatus(null),
      [query]
    )

    expect(result.current.isLoading).toBe(false)
    expect(mockGet).not.toHaveBeenCalled()
  })

  test('should handle fetch errors when job ID is provided', async ({
    renderHook,
    query
  }) => {
    const mockError = new Error('API Error')
    mockGet.mockRejectedValue(mockError)

    const { result } = renderHook(
      () =>
        useGetAllocationAgreementImportJobStatus('job-123', { retry: false }),
      [query]
    )

    await waitFor(() => expect(result.current.isError).toBe(true), {
      timeout: 2000
    })
    expect(result.current.error).toEqual(mockError)
  })
})

describe('useGetAllocationAgreementsIndex', () => {
  const mockPost = vi.fn()

  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(useApiService).mockReturnValue(
      createMockApiService({ post: mockPost })
    )
  })

  test('posts paging, sorting, filters and the organization to the index endpoint', async ({
    renderHook,
    query
  }) => {
    const response = {
      allocationAgreements: [],
      pagination: { total: 0, page: 2, size: 25, totalPages: 0 }
    }
    mockPost.mockResolvedValueOnce({ data: response })
    const sortOrders: SortOrder[] = [
      { field: 'compliancePeriod', direction: 'desc' }
    ]
    const filters: Filter[] = [
      {
        field: 'status',
        filterType: 'text',
        type: 'equals',
        filter: 'Assessed'
      }
    ]

    const { result } = renderHook(
      () =>
        useGetAllocationAgreementsIndex({
          page: 2,
          size: 25,
          sortOrders,
          filters,
          organizationId: 7
        }),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data).toEqual(response)
    expect(mockPost).toHaveBeenCalledWith('/allocation-agreement/index', {
      page: 2,
      size: 25,
      sortOrders,
      filters,
      organizationId: 7
    })
  })

  test('defaults to the first page of 25 with no organization when cleared', async ({
    renderHook,
    query
  }) => {
    mockPost.mockResolvedValueOnce({ data: { allocationAgreements: [] } })

    const { result } = renderHook(
      () => useGetAllocationAgreementsIndex({ organizationId: null }),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(mockPost).toHaveBeenCalledWith('/allocation-agreement/index', {
      page: 1,
      size: 25,
      sortOrders: [],
      filters: [],
      organizationId: null
    })
  })
})
