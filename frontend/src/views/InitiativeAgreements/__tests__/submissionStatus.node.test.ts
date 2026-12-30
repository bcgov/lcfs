import { describe, expect, test } from 'vite-plus/test'
import {
  isPackageClosed,
  reviewOpen,
  reviewProgress,
  reviewStatus,
  reviewStatusLabel,
  reviewSubStatus
} from '../submissionStatus'

describe('reviewProgress', () => {
  test('keeps an approval from before review moved to submissions', () => {
    expect(reviewProgress({ currentStatus: { status: 'Approved' } })).toBe(70)
    expect(reviewProgress(undefined)).toBe(0)
  })

  test.each(['Not started', 'Underway', 'Completed', 'Cancelled'])(
    'counts no progress for %s before anything is submitted',
    (status) => {
      expect(
        reviewProgress({ currentStatus: { status, displayOrder: 95 } })
      ).toBe(0)
    }
  )

  test.each([
    ['Submitted', null, 20],
    ['Submitted', 'Assigned', 20],
    ['Submitted', 'Under Review', 30],
    ['Submitted', 'Information requested', 30],
    ['Recommended by analyst', null, 50],
    ['Recommended by manager', null, 50],
    ['Approved', null, 70],
    ['Rejected', null, 50]
  ])('uses only the submission after that: %s, %s', (status, sub, progress) => {
    expect(
      reviewProgress({
        currentStatus: { status: 'Approved', displayOrder: 70 },
        submissionStatus: status,
        submissionSubStatus: sub
      })
    ).toBe(progress)
  })
})

describe('a submission whose package was canceled (#5758)', () => {
  const canceled = (submissionStatus: string | null, sub?: string) => ({
    currentStatus: { status: 'Cancelled', displayOrder: 100 },
    submissionStatus,
    submissionSubStatus: sub
  })

  test.each([
    [null, undefined],
    ['Submitted', undefined],
    ['Submitted', 'Under Review'],
    ['Recommended by analyst', undefined],
    ['Recommended by manager', undefined]
  ])('undecided reads Cancelled: %s, %s', (status, sub) => {
    const row = canceled(status, sub)
    expect(reviewStatus(row)).toBe('Cancelled')
    expect(reviewStatusLabel(row)).toBe('Cancelled')
    expect(reviewSubStatus(row)).toBeNull()
    expect(reviewOpen(row)).toBe(false)
    expect(reviewProgress(row)).toBe(0)
  })

  test.each([
    ['Approved', 70],
    ['Rejected', 50]
  ])('%s keeps its status', (status, progress) => {
    const row = canceled(status)
    expect(reviewStatus(row)).toBe(status)
    expect(reviewStatusLabel(row)).toBe(status)
    expect(reviewOpen(row)).toBe(false)
    expect(reviewProgress(row)).toBe(progress)
  })

  test('an open package still shows the submission', () => {
    const row = {
      currentStatus: { status: 'Underway' },
      submissionStatus: 'Submitted',
      submissionSubStatus: 'Under Review'
    }
    expect(reviewStatusLabel(row)).toBe('Submitted - Under Review')
    expect(reviewSubStatus(row)).toBe('Under Review')
    expect(reviewOpen(row)).toBe(true)
  })
})

describe('isPackageClosed', () => {
  test.each([
    ['Draft', false],
    ['Underway', false],
    ['Change order draft', false],
    ['Completed', true],
    ['Canceled', true],
    [undefined, false]
  ])('%s: %s', (status, closed) => {
    expect(isPackageClosed(status)).toBe(closed)
  })
})
