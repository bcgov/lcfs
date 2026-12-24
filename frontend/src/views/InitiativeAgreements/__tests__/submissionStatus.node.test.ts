import { describe, expect, test } from 'vite-plus/test'
import { isPackageClosed, reviewProgress } from '../submissionStatus'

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
