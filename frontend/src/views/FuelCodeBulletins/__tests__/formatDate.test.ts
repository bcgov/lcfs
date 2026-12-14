import { afterAll, beforeAll, describe, expect, it } from 'vite-plus/test'

// CI runs in UTC, where a date-only value parsed as UTC midnight formats to
// the same day. Pin a zone west of UTC, as in BC, before the module builds
// its Intl formatter, so a one-day shift would show here.
const originalTz = process.env.TZ
let formatDate: (value: string | null | undefined) => string

beforeAll(async () => {
  process.env.TZ = 'America/Vancouver'
  ;({ formatDate } = await import('../_schema'))
})

afterAll(() => {
  process.env.TZ = originalTz
})

describe('FuelCodeBulletins formatDate', () => {
  it('shows calendar dates on the day they hold, west of UTC', () => {
    expect(formatDate('2024-01-01')).toBe('January 1, 2024')
    expect(formatDate('2026-12-31')).toBe('December 31, 2026')
  })

  it('returns an empty string for missing values', () => {
    expect(formatDate(null)).toBe('')
    expect(formatDate(undefined)).toBe('')
    expect(formatDate('')).toBe('')
  })

  it('returns unparseable values unchanged', () => {
    expect(formatDate('not a date')).toBe('not a date')
  })
})
