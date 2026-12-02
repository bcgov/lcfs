import { describe, expect, test } from 'vite-plus/test'
import { INITIATIVE_AGREEMENT_OPEN_TO_NEW_ACTIONS } from '../statuses'

describe('initiative agreement action creation', () => {
  test.each([
    ['Draft', true],
    ['Change order draft', true],
    ['Underway', false],
    ['Completed', false],
    ['Terminated', false],
    ['Unknown', false]
  ] as const)('allows %s: %s', (status, allowed) => {
    expect(INITIATIVE_AGREEMENT_OPEN_TO_NEW_ACTIONS.includes(status)).toBe(
      allowed
    )
  })
})
