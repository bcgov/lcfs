import { waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'
import { useApiService } from '@/services/useApiService'
import axios from 'axios'
import {
  type InitiativeAgreementProfile,
  useGetInitiativeAgreement,
  useGetInitiativeAgreements,
  useInitiativeAgreementStatuses,
  useUpdateAgreement,
  useRequestDesignatedActionInformation,
  useSubmissionReview,
  useAcceptChangeOrder,
  useCloseAgreement,
  useDiscardChangeOrder,
  useLifecycleHistory,
  useSetAgreementUnderway,
  useRecordVersions,
  useStartChangeOrder
} from '../useInitiativeAgreements'
import { test } from '@/tests/utils/fixtures'

vi.mock('@/services/useApiService')

describe('useInitiativeAgreements hooks', () => {
  const mockGet = vi.fn()
  const mockPost = vi.fn()
  const mockPut = vi.fn()
  const mockClient = Object.assign(axios.create(), {
    get: mockGet,
    post: mockPost,
    put: mockPut,
    download: vi.fn()
  })

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(useApiService).mockReturnValue(mockClient)
  })

  test('list hook POSTs the default pagination body', async ({
    renderHook,
    query
  }) => {
    const data = { initiativeAgreements: [], pagination: { total: 0 } }
    mockPost.mockResolvedValue({ data })

    const { result } = renderHook(() => useGetInitiativeAgreements(), [query])

    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    expect(result.current.data).toEqual(data)
    expect(mockPost).toHaveBeenCalledWith('/initiative-agreements/list', {
      page: 1,
      size: 10,
      sortOrders: [],
      filters: []
    })
  })

  test('list hook passes pagination options through', async ({
    renderHook,
    query
  }) => {
    const data = { initiativeAgreements: [], pagination: { total: 0 } }
    mockPost.mockResolvedValue({ data })
    const sortOrders = [{ field: 'updateDate', direction: 'desc' }]

    const { result } = renderHook(
      () => useGetInitiativeAgreements({ page: 2, size: 25, sortOrders }),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    expect(mockPost).toHaveBeenCalledWith('/initiative-agreements/list', {
      page: 2,
      size: 25,
      sortOrders,
      filters: []
    })
  })

  test('detail hook GETs the agreement profile by id', async ({
    renderHook,
    query
  }) => {
    const data: InitiativeAgreementProfile = {
      initiativeAgreementId: 5,
      packageEditable: false,
      changeOrder: null,
      changeOrderState: null,
      changeOrderActions: []
    }
    mockGet.mockResolvedValue({ data })

    const { result } = renderHook(() => useGetInitiativeAgreement(5), [query])

    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    expect(result.current.data).toEqual(data)
    expect(mockGet).toHaveBeenCalledWith('/initiative-agreements/5/profile')
  })

  test('statuses hook GETs the lifecycle statuses', async ({
    renderHook,
    query
  }) => {
    const data = [{ status: 'Underway' }]
    mockGet.mockResolvedValue({ data })

    const { result } = renderHook(
      () => useInitiativeAgreementStatuses(),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    expect(mockGet).toHaveBeenCalledWith('/initiative-agreements/statuses')
  })

  test('detail hook does not fire without an id', ({ renderHook, query }) => {
    const { result } = renderHook(
      () => useGetInitiativeAgreement(undefined),
      [query]
    )
    expect(result.current.fetchStatus).toBe('idle')
    expect(mockGet).not.toHaveBeenCalled()
  })

  test('update hook PUTs the edit to the agreement and refreshes the lists', async ({
    renderHook,
    query
  }) => {
    const data = { initiativeAgreementId: 5, title: 'Corrected' }
    mockPut.mockResolvedValue({ data })

    const { result } = renderHook(() => useUpdateAgreement(5), [query])
    const returned = await result.current.mutateAsync({ title: 'Corrected' })

    expect(mockPut).toHaveBeenCalledWith(
      '/initiative-agreements/agreements/5',
      {
        title: 'Corrected'
      }
    )
    expect(returned).toEqual(data)
  })

  test('approval refreshes cached agreement totals, transactions and balances', async ({
    renderHook,
    query
  }) => {
    const keys = [
      ['initiative-agreements', 'detail', '5'],
      ['transactions-list', 1],
      ['credit-ledger', 7],
      ['period-credit-ledger', 7, 2026],
      ['organization', 7],
      ['organization-balance', 7],
      ['current-org-balance']
    ]
    for (const key of keys) query.client.setQueryData(key, { previous: true })
    mockPut.mockResolvedValue({ data: { transactionId: 42 } })
    const { result } = renderHook(() => useSubmissionReview(8), [query])

    await result.current.mutateAsync({ action: 'approve' })

    expect(mockPut).toHaveBeenCalledWith(
      '/initiative-agreements/designated-actions/8/submission/review',
      { action: 'approve' }
    )
    for (const key of keys) {
      expect(query.client.getQueryState(key)?.isInvalidated).toBe(true)
    }
  })

  test('requesting information PUTs without a payload and refreshes the action', async ({
    renderHook,
    query
  }) => {
    const keys = [
      ['designated-actions', '5', {}],
      ['designated-action-history', '8']
    ]
    for (const key of keys) query.client.setQueryData(key, { previous: true })
    mockPut.mockResolvedValue({ data: {} })
    const { result } = renderHook(
      () => useRequestDesignatedActionInformation(8),
      [query]
    )

    await result.current.mutateAsync()

    expect(mockPut).toHaveBeenCalledWith(
      '/initiative-agreements/designated-actions/8/information-request'
    )
    for (const key of keys) {
      expect(query.client.getQueryState(key)?.isInvalidated).toBe(true)
    }
  })

  test('starting a change order POSTs to the agreement', async ({
    renderHook,
    query
  }) => {
    mockPost.mockResolvedValue({
      data: { changeOrder: { changeOrderNumber: 1 } }
    })
    const { result } = renderHook(() => useStartChangeOrder(5), [query])

    await result.current.mutateAsync()

    expect(mockPost).toHaveBeenCalledWith(
      '/initiative-agreements/agreements/5/change-order'
    )
  })

  test('acceptance PUTs the accepted date and refreshes the package', async ({
    renderHook,
    query
  }) => {
    const keys = [
      ['initiative-agreements', 'detail', '5'],
      ['designated-actions', '5', {}],
      ['evidence-requirements', '8'],
      ['initiative-agreement-notes', '5'],
      ['record-versions', 'designated-action', '8'],
      ['change-orders', '5']
    ]
    for (const key of keys) query.client.setQueryData(key, { previous: true })
    mockPut.mockResolvedValue({ data: {} })
    const { result } = renderHook(() => useAcceptChangeOrder(5), [query])

    await result.current.mutateAsync({ acceptedDate: '2025-11-03' })

    expect(mockPut).toHaveBeenCalledWith(
      '/initiative-agreements/agreements/5/change-order/accept',
      { acceptedDate: '2025-11-03' }
    )
    for (const key of keys) {
      expect(query.client.getQueryState(key)?.isInvalidated).toBe(true)
    }
  })

  test('status history GETs the changes of one agreement', async ({
    renderHook,
    query
  }) => {
    mockGet.mockResolvedValue({ data: [{ toStatus: 'Draft' }] })
    const { result } = renderHook(() => useLifecycleHistory(5), [query])

    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    expect(mockGet).toHaveBeenCalledWith(
      '/initiative-agreements/agreements/5/lifecycle-history'
    )
    expect(result.current.data).toEqual([{ toStatus: 'Draft' }])
  })

  // Each hook, reduced to a function that runs the step.
  const STEPS: Array<[string, () => () => Promise<unknown>]> = [
    ['starting', () => useStartChangeOrder(5).mutateAsync],
    [
      'accepting',
      () => {
        const { mutateAsync } = useAcceptChangeOrder(5)
        return () => mutateAsync({ acceptedDate: '2025-11-03' })
      }
    ],
    ['discarding', () => useDiscardChangeOrder(5).mutateAsync],
    ['setting underway', () => useSetAgreementUnderway(5).mutateAsync],
    [
      'completing',
      () => {
        const { mutateAsync } = useCloseAgreement(5)
        return () => mutateAsync({ action: 'complete' })
      }
    ],
    [
      'canceling',
      () => {
        const { mutateAsync } = useCloseAgreement(5)
        return () =>
          mutateAsync({ action: 'cancel', reason: 'The project ended.' })
      }
    ]
  ]
  test.for(STEPS)(
    '%s refreshes the status history (#5759)',
    async ([, useStep], { renderHook, query }) => {
      const key = ['agreement-lifecycle-history', '5']
      query.client.setQueryData(key, [])
      mockPost.mockResolvedValue({ data: {} })
      mockPut.mockResolvedValue({ data: {} })
      const { result } = renderHook(useStep, [query])

      await result.current()

      expect(query.client.getQueryState(key)?.isInvalidated).toBe(true)
    }
  )

  test("version history GETs one record's versions", async ({
    renderHook,
    query
  }) => {
    mockGet.mockResolvedValue({ data: [] })
    const { result } = renderHook(
      () => useRecordVersions('evidence-requirement', 12),
      [query]
    )

    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    expect(mockGet).toHaveBeenCalledWith(
      '/initiative-agreements/versions/evidence-requirement/12'
    )
  })
})
