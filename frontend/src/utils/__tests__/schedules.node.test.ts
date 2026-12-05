import { describe, it, expect, vi, beforeEach } from 'vite-plus/test'
import type { GridErrors, GridWarnings } from '@/types/schema'
import {
  handleScheduleSave,
  handleScheduleDelete,
  type ScheduleGridApi,
  type ScheduleGridNode,
  type ScheduleGridParams,
  type ScheduleRow,
  type ScheduleSaveResponse,
  type ScheduleSaveParams
} from '../schedules'

// Mock uuid to predictable value
vi.mock('uuid', () => ({
  v4: () => 'mock-uuid'
}))

describe('handleScheduleSave', () => {
  const t = (key: string) => key // simple translator
  let alertRef: {
    current: {
      triggerAlert: (alert: {
        message: string
        severity: 'success' | 'warning' | 'error'
      }) => void
    }
  }
  let setErrors: (errors: GridErrors) => void
  let setWarnings: (warnings: GridWarnings) => void

  beforeEach(() => {
    alertRef = { current: { triggerAlert: vi.fn() } }
    setErrors = vi.fn()
    setWarnings = vi.fn()
  })

  it('returns success data when saveRow resolves', async () => {
    const saveRow = vi.fn().mockResolvedValue({ data: { foo: 'bar' } })
    const updated = { id: 1, foo: 'initial' }

    const result = await handleScheduleSave({
      labelPrefix: 'labels',
      idField: 'id',
      updatedData: updated,
      params: {},
      alertRef,
      setErrors,
      setWarnings,
      saveRow,
      t
    })

    expect(saveRow).toHaveBeenCalledWith(updated)
    expect(result.validationStatus).toBe('success')
    expect(result.modified).toBe(false)
    expect(alertRef.current.triggerAlert).toHaveBeenCalledWith({
      message: 'Row updated successfully.',
      severity: 'success'
    })
  })

  it('handles warnings and errors when saveRow rejects with ERR_BAD_REQUEST', async () => {
    const apiMock: ScheduleGridApi<ScheduleRow> = {
      forEachNode: (cb: (node: ScheduleGridNode<ScheduleRow>) => void) => {
        // Provide fake row node
        cb({ data: { fuelSupplyId: 99 }, updateData: vi.fn() })
      }
    }
    const params: ScheduleSaveParams<ScheduleRow> = {
      node: { data: { id: 'temp' } },
      api: apiMock
    }
    const errorResponse = {
      code: 'ERR_BAD_REQUEST',
      response: {
        data: {
          warnings: [{ id: 99, fields: ['baz'] }],
          errors: [{ fields: ['baz'], message: 'is invalid' }]
        }
      }
    }
    const saveRow = vi.fn().mockRejectedValue(errorResponse)

    const updated = { foo: 'bad' }

    const result = await handleScheduleSave({
      labelPrefix: 'labels',
      idField: 'id',
      updatedData: updated,
      params,
      alertRef,
      setErrors,
      setWarnings,
      saveRow,
      t
    })

    expect(result.validationStatus).toBe('warning')
    expect(setWarnings).toHaveBeenCalled()
    expect(alertRef.current.triggerAlert).toHaveBeenCalled()
  })

  it('keeps quarterly values and highlights a missing fuel category', async () => {
    const updated = { id: 'temp', q1Quantity: 23 }
    const result = await handleScheduleSave({
      labelPrefix: 'labels',
      idField: 'allocationAgreementId',
      updatedData: updated,
      params: { node: { data: updated } },
      alertRef,
      setErrors,
      setWarnings,
      saveRow: vi.fn().mockRejectedValue({
        code: 'ERR_BAD_REQUEST',
        response: {
          data: {
            errors: [{ fields: ['fuelCategory'], message: 'field required' }]
          }
        }
      }),
      t: () => 'Fuel category'
    })

    expect(result).toMatchObject({
      q1Quantity: 23,
      validationStatus: 'warning'
    })
    expect(setWarnings).toHaveBeenCalledWith({ temp: ['fuelCategory'] })
    expect(alertRef.current.triggerAlert).toHaveBeenCalledWith({
      message: 'Unable to save row: Fuel category field required',
      severity: 'warning'
    })
  })

  it('does not replace a corrected category or show an outdated validation error', async () => {
    const updated: ScheduleRow = {
      id: 'temp',
      fuelType: 'Electricity',
      q1Quantity: 23
    }
    const node = { data: updated }
    let rejectSave!: (reason?: unknown) => void
    const pendingSave = new Promise<ScheduleSaveResponse>(
      (_resolve, reject) => {
        rejectSave = reject
      }
    )
    let current = true
    const resultPromise = handleScheduleSave({
      labelPrefix: 'labels',
      idField: 'allocationAgreementId',
      updatedData: updated,
      params: { node },
      alertRef,
      setErrors,
      setWarnings,
      saveRow: () => pendingSave,
      t,
      isCurrent: () => current
    })

    node.data = { ...updated, fuelCategory: 'Diesel', q2Quantity: 17 }
    current = false
    rejectSave({
      code: 'ERR_BAD_REQUEST',
      response: {
        status: 422,
        data: {
          errors: [{ fields: ['fuelCategory'], message: 'field required' }]
        }
      }
    })

    expect(await resultPromise).toMatchObject({
      fuelCategory: 'Diesel',
      q1Quantity: 23,
      q2Quantity: 17
    })
    expect(setWarnings).not.toHaveBeenCalledWith({ temp: ['fuelCategory'] })
    expect(alertRef.current.triggerAlert).not.toHaveBeenCalled()
  })

  it('flags an unchanged missing category without discarding newer edits', async () => {
    const updated: ScheduleRow = { id: 'temp', q1Quantity: 23 }
    const node = {
      data: { ...updated, fuelCategory: null, quantity: 0 }
    }
    const result = await handleScheduleSave({
      labelPrefix: 'labels',
      idField: 'allocationAgreementId',
      updatedData: updated,
      params: { node },
      alertRef,
      setErrors,
      setWarnings,
      saveRow: vi.fn().mockRejectedValue({
        code: 'ERR_BAD_REQUEST',
        response: {
          status: 422,
          data: {
            errors: [{ fields: ['fuelCategory'], message: 'field required' }]
          }
        }
      }),
      t,
      isCurrent: () => false
    })

    expect(result).toMatchObject({
      quantity: 0,
      q1Quantity: 23,
      validationStatus: 'warning'
    })
    expect(setWarnings).toHaveBeenCalledWith({ temp: ['fuelCategory'] })
    expect(alertRef.current.triggerAlert).toHaveBeenCalled()
  })
})

describe('handleScheduleDelete', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('applies transaction and calls alert on successful delete', async () => {
    const alertRef = { current: { triggerAlert: vi.fn() } }
    const applyTransaction = vi.fn()
    const params: ScheduleGridParams<ScheduleRow> = {
      node: { data: { id: 5, some: 'data' }, updateData: vi.fn() },
      api: { applyTransaction, isRowDataEmpty: () => true }
    }

    const saveRow = vi.fn().mockResolvedValue({})
    const setRowData = vi.fn()
    const defaultRowData: ScheduleRow = { default: true }

    await handleScheduleDelete(
      params,
      'id',
      saveRow,
      alertRef,
      setRowData,
      defaultRowData
    )

    expect(applyTransaction).toHaveBeenCalled()
    expect(saveRow).toHaveBeenCalled()
    expect(alertRef.current.triggerAlert).toHaveBeenCalledWith({
      message: 'Row deleted successfully.',
      severity: 'success'
    })

    // Fast-forward the setTimeout
    vi.advanceTimersByTime(100)

    expect(setRowData).toHaveBeenCalledWith([
      {
        ...defaultRowData,
        id: 'mock-uuid'
      }
    ])
  })

  it('does not call setRowData when grid is not empty', async () => {
    const alertRef = { current: { triggerAlert: vi.fn() } }
    const applyTransaction = vi.fn()
    const params: ScheduleGridParams<ScheduleRow> = {
      node: { data: { id: 5, some: 'data' }, updateData: vi.fn() },
      api: { applyTransaction, isRowDataEmpty: () => false }
    }

    const saveRow = vi.fn().mockResolvedValue({})
    const setRowData = vi.fn()
    const defaultRowData: ScheduleRow = { default: true }

    await handleScheduleDelete(
      params,
      'id',
      saveRow,
      alertRef,
      setRowData,
      defaultRowData
    )

    // Fast-forward timers to ensure setTimeout doesn't run
    vi.advanceTimersByTime(100)

    expect(setRowData).not.toHaveBeenCalled()
  })
})
