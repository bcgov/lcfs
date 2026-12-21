import { describe, expect, test } from 'vite-plus/test'
import { reviewProgress } from '../submissionStatus'

describe('reviewProgress', () => {
  test("uses the action's own status before anything is submitted", () => {
    expect(reviewProgress({ currentStatus: { displayOrder: 30 } })).toBe(30)
    expect(reviewProgress(undefined)).toBe(0)
  })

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
