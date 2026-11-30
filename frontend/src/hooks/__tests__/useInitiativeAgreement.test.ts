import { waitFor } from '@testing-library/react'
import { describe, expect, vi, beforeEach, afterEach } from 'vite-plus/test'
import { useApiService } from '@/services/useApiService'
import axios from 'axios'
import { test } from '@/tests/utils/fixtures'
import {
  useInitiativeAgreement,
  useCreateUpdateInitiativeAgreement
} from '../useInitiativeAgreement'

vi.mock('@/services/useApiService')

describe('useInitiativeAgreement', () => {
  const mockGet = vi.fn()
  const mockClient = Object.assign(axios.create(), {
    get: mockGet,
    download: vi.fn()
  })

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(useApiService).mockReturnValue(mockClient)
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  test('should fetch initiative agreement successfully', async ({
    renderHook,
    query
  }) => {
    const mockData = {
      initiativeAgreementId: 123,
      transactionType: 'Compliance Report',
      status: 'active'
    }
    mockGet.mockResolvedValue({ data: mockData })

    const { result } = renderHook(() => useInitiativeAgreement(123), [query])

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(result.current.data).toEqual(mockData)
    expect(mockGet).toHaveBeenCalledWith('/initiative-agreements/123')
  })

  test('should attempt to fetch when ID is missing but fail', async ({
    renderHook,
    query
  }) => {
    mockGet.mockRejectedValue(new Error('Request failed'))
    const { result } = renderHook(() => useInitiativeAgreement(), [query])

    // Should attempt to call with undefined ID
    await waitFor(() => {
      expect(result.current.isLoading).toBe(false)
    })
    expect(mockGet).toHaveBeenCalledWith('/initiative-agreements/undefined')
  })

  test('should attempt to fetch when ID is undefined but fail', async ({
    renderHook,
    query
  }) => {
    mockGet.mockRejectedValue(new Error('Request failed'))
    const { result } = renderHook(
      () => useInitiativeAgreement(undefined),
      [query]
    )

    // Should attempt to call with undefined ID
    await waitFor(() => {
      expect(result.current.isLoading).toBe(false)
    })
    expect(mockGet).toHaveBeenCalledWith('/initiative-agreements/undefined')
  })

  test('should handle API errors', async ({ renderHook, query }) => {
    const errorMessage = 'Failed to fetch initiative agreement'
    mockGet.mockRejectedValue(new Error(errorMessage))

    const { result } = renderHook(
      () => useInitiativeAgreement(123, { retry: false }),
      [query]
    )

    await waitFor(() => {
      expect(result.current.isError).toBe(true)
    })

    expect(result.current.error).toEqual(new Error(errorMessage))
    expect(mockGet).toHaveBeenCalledWith('/initiative-agreements/123')
  })

  test('should pass through custom options', async ({ renderHook, query }) => {
    const mockData = { initiativeAgreementId: 123 }
    mockGet.mockResolvedValue({ data: mockData })

    const { result } = renderHook(
      () => useInitiativeAgreement(123, { staleTime: 5000 }),
      [query]
    )

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(result.current.data).toEqual(mockData)
  })
})

describe('useCreateUpdateInitiativeAgreement', () => {
  const mockPost = vi.fn()
  const mockPut = vi.fn()
  const mutationClient = Object.assign(axios.create(), {
    post: mockPost,
    put: mockPut,
    download: vi.fn()
  })

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(useApiService).mockReturnValue(mutationClient)
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  test('should create new initiative agreement when no ID provided', async ({
    renderHook,
    query
  }) => {
    const mockData = { message: 'Initiative agreement created successfully' }
    mockPost.mockResolvedValue({ data: mockData })

    const { result } = renderHook(
      () => useCreateUpdateInitiativeAgreement(),
      [query]
    )

    const testData = { transactionType: 'Compliance Report' }
    result.current.mutate({ data: testData })

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(mockPost).toHaveBeenCalledWith('/initiative-agreements/', testData)
    expect(result.current.data).toEqual({ data: mockData })
  })

  test('should update existing initiative agreement when ID provided', async ({
    renderHook,
    query
  }) => {
    const mockData = { message: 'Initiative agreement updated successfully' }
    mockPut.mockResolvedValue({ data: mockData })

    const { result } = renderHook(
      () => useCreateUpdateInitiativeAgreement(123),
      [query]
    )

    const testData = { transactionType: 'Compliance Report' }
    result.current.mutate({ data: testData })

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(mockPut).toHaveBeenCalledWith('/initiative-agreements/', {
      ...testData,
      initiativeAgreementId: 123
    })
    expect(result.current.data).toEqual({ data: mockData })
  })

  test('should handle API errors during creation', async ({
    renderHook,
    query
  }) => {
    const errorMessage = 'Failed to create initiative agreement'
    mockPost.mockRejectedValue(new Error(errorMessage))

    const { result } = renderHook(
      () => useCreateUpdateInitiativeAgreement(),
      [query]
    )

    const testData = { transactionType: 'Compliance Report' }
    result.current.mutate({ data: testData })

    await waitFor(() => {
      expect(result.current.isError).toBe(true)
    })

    expect(result.current.error).toEqual(new Error(errorMessage))
  })

  test('should handle API errors during update', async ({
    renderHook,
    query
  }) => {
    const errorMessage = 'Failed to update initiative agreement'
    mockPut.mockRejectedValue(new Error(errorMessage))

    const { result } = renderHook(
      () => useCreateUpdateInitiativeAgreement(123),
      [query]
    )

    const testData = { transactionType: 'Compliance Report' }
    result.current.mutate({ data: testData })

    await waitFor(() => {
      expect(result.current.isError).toBe(true)
    })

    expect(result.current.error).toEqual(new Error(errorMessage))
  })
})
