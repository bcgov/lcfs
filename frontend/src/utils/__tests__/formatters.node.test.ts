import { describe, it, expect } from 'vite-plus/test'
import {
  cleanEmptyStringValues,
  formatNumberWithoutCommas,
  isNumeric,
  numberFormatter,
  calculateRowHeight,
  decimalFormatter,
  calculateTotalValue,
  currencyFormatter,
  dateFormatter,
  dateToLongString,
  phoneNumberFormatter,
  formatNumberWithCommas,
  spacesFormatter,
  timezoneFormatter,
  convertObjectKeys,
  formatTransactionId,
  parseTransactionIdNumber,
  formatNumberWithDecimals,
  formatDateWithTimezoneAbbr
} from '@/utils/formatters'
import { roles } from '@/constants/roles'
import dayjs from 'dayjs'
import localizedFormat from 'dayjs/plugin/localizedFormat'

dayjs.extend(localizedFormat)

describe('numberFormatter', () => {
  it('should format integers correctly', () => {
    expect(numberFormatter({ value: '1234' })).toEqual('1,234')
    expect(numberFormatter(5678)).toEqual('5,678')
  })

  it('should format floating-point numbers correctly', () => {
    expect(numberFormatter({ value: '1234.56789' })).toEqual('1,234.56789')
    expect(numberFormatter('5678.12345')).toEqual('5,678.12345')
  })

  it('should handle null and undefined values', () => {
    expect(numberFormatter(null)).toEqual('')
    expect(numberFormatter(undefined)).toEqual('')
    expect(numberFormatter({ value: null })).toEqual('')
    expect(numberFormatter({ value: undefined })).toEqual('')
  })

  it('should handle invalid numbers gracefully', () => {
    expect(numberFormatter({ value: 'abc' })).toEqual('abc')
    expect(numberFormatter('abc')).toEqual('abc')
  })

  it('should format zero correctly', () => {
    expect(numberFormatter({ value: '0' })).toEqual('0')
    expect(numberFormatter(0)).toEqual('0')
  })

  it('should handle large numbers correctly', () => {
    expect(numberFormatter({ value: '1234567890' })).toEqual('1,234,567,890')
    expect(numberFormatter(9876543210)).toEqual('9,876,543,210')
  })

  it('should handle negative numbers correctly', () => {
    expect(numberFormatter({ value: '-1234.56789' })).toEqual('-1,234.56789')
    expect(numberFormatter('-5678.12345')).toEqual('-5,678.12345')
  })

  it('should format numbers with up to 10 decimal places correctly', () => {
    expect(numberFormatter({ value: '1234.5678901234' })).toEqual(
      '1,234.5678901234'
    )
    expect(numberFormatter('5678.1234567890')).toEqual('5,678.123456789')
  })

  it('should format numbers with more than 10 decimal places by rounding', () => {
    expect(numberFormatter({ value: '1234.567890123456' })).toEqual(
      '1,234.5678901235'
    )
    expect(numberFormatter('5678.123456789012')).toEqual('5,678.123456789')
  })

  describe('useParentheses option', () => {
    it('should format negative numbers with parentheses when useParentheses is true', () => {
      expect(numberFormatter({ value: '-1234.56' }, true)).toEqual('(1,234.56)')
      expect(numberFormatter(-5678.12, true)).toEqual('(5,678.12)')
    })

    it('should format negative numbers with a minus sign when useParentheses is false', () => {
      expect(numberFormatter({ value: '-1234.56' }, false)).toEqual('-1,234.56')
      expect(numberFormatter(-5678.12, false)).toEqual('-5,678.12')
    })

    it('should format negative numbers with a minus sign by default', () => {
      expect(numberFormatter({ value: '-1234.56' })).toEqual('-1,234.56')
      expect(numberFormatter(-5678.12)).toEqual('-5,678.12')
    })

    it('should not affect positive numbers when useParentheses is true', () => {
      expect(numberFormatter({ value: '1234.56' }, true)).toEqual('1,234.56')
      expect(numberFormatter(5678.12, true)).toEqual('5,678.12')
    })

    it('should handle zero correctly with useParentheses option', () => {
      expect(numberFormatter({ value: '0' }, true)).toEqual('0')
      expect(numberFormatter(0, true)).toEqual('0')
    })

    it('should handle large negative numbers correctly with useParentheses option', () => {
      expect(numberFormatter({ value: '-1234567890.12' }, true)).toEqual(
        '(1,234,567,890.12)'
      )
      expect(numberFormatter(-9876543210.98, true)).toEqual(
        '(9,876,543,210.98)'
      )
    })
  })

  it('should honour a custom maxDecimals value', () => {
    expect(numberFormatter(1.23456, false, 2)).toEqual('1.23')
    expect(numberFormatter({ value: -1.239 }, true, 2)).toEqual('(1.24)')
  })
})

describe('currencyFormatter', () => {
  it('should format numbers as CAD currency', () => {
    expect(currencyFormatter(1234.56)).toEqual('$1,234.56')
    expect(currencyFormatter({ value: 7890 })).toEqual('$7,890.00')
  })

  it('should return original value for non-numeric strings', () => {
    expect(currencyFormatter('abc')).toEqual('abc')
  })

  it('should return undefined for null input', () => {
    expect(currencyFormatter(null)).toEqual(undefined)
  })

  it('should handle zero correctly', () => {
    expect(currencyFormatter(0)).toEqual('$0.00')
    expect(currencyFormatter({ value: 0 })).toEqual('$0.00')
  })

  it('should handle negative numbers correctly', () => {
    expect(currencyFormatter(-1234.56)).toEqual('-$1,234.56')
    expect(currencyFormatter({ value: -7890 })).toEqual('-$7,890.00')
  })

  it('should handle string numbers correctly', () => {
    expect(currencyFormatter('1234.56')).toEqual('$1,234.56')
    expect(currencyFormatter({ value: '7890' })).toEqual('$7,890.00')
  })

  it('should return original value for non-numeric strings', () => {
    expect(currencyFormatter('not a number')).toEqual('not a number')
  })

  it('should handle undefined input', () => {
    expect(currencyFormatter(undefined)).toEqual(undefined)
  })

  it('should return undefined for an empty object', () => {
    expect(currencyFormatter({})).toEqual(undefined)
  })

  it('should return undefined for objects without a value property', () => {
    expect(currencyFormatter({ amount: 100 })).toEqual(undefined)
  })

  it('should handle large numbers correctly', () => {
    expect(currencyFormatter(1234567890.12)).toEqual('$1,234,567,890.12')
  })

  it('should handle very small numbers correctly', () => {
    expect(currencyFormatter(0.0001)).toEqual('$0.00')
  })

  it('should format with custom maxDecimals', () => {
    expect(currencyFormatter(1234.56, false, 0)).toEqual('$1,235')
    expect(currencyFormatter(1234.56, false, 1)).toEqual('$1,234.6')
    expect(currencyFormatter(1234.56, false, 2)).toEqual('$1,234.56')
  })

  it('should format negative numbers with parentheses when useParentheses is true', () => {
    expect(currencyFormatter(-1234.56, true, 2)).toEqual('($1,234.56)')
    expect(currencyFormatter(-7890, true, 0)).toEqual('($7,890)')
  })

  it('should format negative numbers with minus sign when useParentheses is false', () => {
    expect(currencyFormatter(-1234.56, false, 2)).toEqual('-$1,234.56')
    expect(currencyFormatter(-7890, false, 0)).toEqual('-$7,890')
  })
})

describe('decimalFormatter', () => {
  it('should format numbers to two decimal places', () => {
    expect(decimalFormatter({ value: 1234 })).toEqual('1,234.00')
    expect(decimalFormatter({ value: 5678.9 })).toEqual('5,678.90')
  })

  it('should return original value if null', () => {
    expect(decimalFormatter({ value: null })).toEqual(null)
  })

  it('should format a raw number without a params object', () => {
    expect(decimalFormatter(1234)).toEqual('1,234.00')
  })

  it('should return undefined when the value is undefined', () => {
    expect(decimalFormatter({ value: undefined })).toEqual(undefined)
    expect(decimalFormatter(undefined)).toEqual(undefined)
  })
})

describe('dateFormatter', () => {
  it('should format params values to YYYY-MM-DD', () => {
    expect(dateFormatter({ value: '2023-10-05T14:48:00.000Z' })).toEqual(
      '2023-10-05'
    )
  })

  it('should format date strings to YYYY-MM-DD', () => {
    expect(dateFormatter('2023-10-05T14:48:00.000Z')).toEqual('2023-10-05')
  })

  it('should preserve date-only calendar values without timezone conversion', () => {
    expect(dateFormatter('2024-01-01')).toEqual('2024-01-01')
    expect(dateFormatter('2024-01-01T00:00:00-08:00')).toEqual('2024-01-01')
  })

  it('should return empty string if value is null', () => {
    expect(dateFormatter({ value: null })).toEqual('')
  })

  it('should return empty string for null or undefined params', () => {
    expect(dateFormatter(null)).toEqual('')
    expect(dateFormatter(undefined)).toEqual('')
  })
})

describe('phoneNumberFormatter', () => {
  it('should format phone numbers correctly', () => {
    expect(phoneNumberFormatter({ value: '1234567890' })).toEqual(
      '(123) 456-7890'
    )
  })

  it('should return empty string if value is null', () => {
    expect(phoneNumberFormatter({ value: null })).toEqual('')
  })

  it('should handle phone numbers with non-digit characters', () => {
    expect(phoneNumberFormatter({ value: '(123) 456-7890' })).toEqual(
      '(123) 456-7890'
    )
    expect(phoneNumberFormatter({ value: '123-456-7890' })).toEqual(
      '(123) 456-7890'
    )
    expect(phoneNumberFormatter({ value: '123.456.7890' })).toEqual(
      '(123) 456-7890'
    )
  })

  it('should return empty string for non-numeric strings', () => {
    expect(phoneNumberFormatter({ value: 'abcdefg' })).toEqual('')
  })

  it('should handle undefined input', () => {
    expect(phoneNumberFormatter({ value: undefined })).toEqual('')
  })

  it('should handle empty string input', () => {
    expect(phoneNumberFormatter({ value: '' })).toEqual('')
  })

  it('should handle objects without value property', () => {
    expect(phoneNumberFormatter({})).toEqual('')
  })

  it('should handle numeric input directly', () => {
    expect(phoneNumberFormatter({ value: 1234567890 })).toEqual(
      '(123) 456-7890'
    )
  })
})

describe('convertObjectKeys', () => {
  it('should convert camelCase keys to snake_case', () => {
    const input = {
      camelCaseKey: 'value',
      nestedObject: { anotherKey: 'value' }
    }
    const expected = {
      camel_case_key: 'value',
      nested_object: { another_key: 'value' }
    }
    expect(convertObjectKeys(input)).toEqual(expected)
  })

  it('should handle arrays correctly', () => {
    const input = [{ camelCaseKey: 'value' }]
    const expected = [{ camel_case_key: 'value' }]
    expect(convertObjectKeys(input)).toEqual(expected)
  })

  it('should return primitives and null unchanged', () => {
    expect(convertObjectKeys(null)).toEqual(null)
    expect(convertObjectKeys('already-a-string')).toEqual('already-a-string')
    expect(convertObjectKeys(42)).toEqual(42)
  })
})

describe('calculateTotalValue', () => {
  it('should calculate total value correctly', () => {
    expect(calculateTotalValue('10', '5')).toEqual(50)
    expect(calculateTotalValue('2.5', '4')).toEqual(10)
  })

  it('should return 0 for invalid inputs', () => {
    expect(calculateTotalValue('abc', '5')).toEqual(0)
    expect(calculateTotalValue('10', 'xyz')).toEqual(0)
  })

  it('should accept numeric inputs', () => {
    expect(calculateTotalValue(3, 2.5)).toEqual(7.5)
  })
})

describe('isNumeric', () => {
  it('should return true for numeric strings', () => {
    expect(isNumeric('123')).toEqual(true)
    expect(isNumeric('123.45')).toEqual(true)
  })

  it('should return false for non-numeric strings', () => {
    expect(isNumeric('abc')).toEqual(false)
    expect(isNumeric('123abc')).toEqual(false)
  })

  it('should return false for non-string values', () => {
    expect(isNumeric(123)).toEqual(false)
    expect(isNumeric(null)).toEqual(false)
    expect(isNumeric(undefined)).toEqual(false)
  })
})

describe('calculateRowHeight', () => {
  it('should calculate row height based on roles and width', () => {
    const rolesArray = [{ name: roles.administrator }, { name: roles.analyst }]
    expect(calculateRowHeight(100, rolesArray)).toEqual(84) // 42 * 2 rows
  })

  it('should handle a single role that fits within the width', () => {
    const rolesArray = [{ name: roles.transfers }]
    expect(calculateRowHeight(200, rolesArray)).toEqual(42) // 1 row
  })

  it('should handle multiple roles that fit within the width', () => {
    const rolesArray = [{ name: roles.transfers }, { name: roles.analyst }]
    expect(calculateRowHeight(200, rolesArray)).toEqual(42) // 1 row
  })

  it('should handle multiple roles that require multiple rows', () => {
    const rolesArray = [
      { name: roles.signing_authority },
      { name: roles.compliance_reporting },
      { name: roles.manage_users }
    ]
    expect(calculateRowHeight(200, rolesArray)).toEqual(126) // 42 * 3 rows
  })

  it('should handle roles with zero width', () => {
    const rolesArray = [{ name: roles.supplier }, { name: roles.government }]
    expect(calculateRowHeight(100, rolesArray)).toEqual(42) // 1 row
  })

  it('should handle an empty roles array', () => {
    const rolesArray: Array<{ name: string }> = []
    expect(calculateRowHeight(100, rolesArray)).toEqual(42) // 1 row (default)
  })

  it('should handle roles with undefined sizes', () => {
    const rolesArray = [{ name: 'Unknown Role' }]
    expect(calculateRowHeight(100, rolesArray)).toEqual(42) // 1 row (default)
  })

  it('should handle roles with mixed known and unknown sizes', () => {
    const rolesArray = [{ name: roles.administrator }, { name: 'Unknown Role' }]
    expect(calculateRowHeight(200, rolesArray)).toEqual(42) // 1 row
  })

  it('should handle roles that exactly fill the width', () => {
    const rolesArray = [
      { name: roles.signing_authority },
      { name: roles.director }
    ]
    expect(calculateRowHeight(219, rolesArray)).toEqual(42) // 1 row
  })
})

describe('timezoneFormatter', () => {
  it('should format date with timezone', () => {
    const date = new Date('2023-10-05T14:48:00.000Z')
    expect(timezoneFormatter({ value: date })).toEqual('2023-10-05 7:48 am PDT')
  })
})

describe('spacesFormatter', () => {
  it('should add spaces before capital letters', () => {
    expect(spacesFormatter({ value: 'CamelCaseString' })).toEqual(
      'Camel Case String'
    )
  })

  it('should return original value if null', () => {
    expect(spacesFormatter({ value: null })).toEqual(null)
  })

  it('should return undefined when value is undefined', () => {
    expect(spacesFormatter({ value: undefined })).toEqual(undefined)
  })
})

describe('cleanEmptyStringValues', () => {
  it('should remove keys with empty string values', () => {
    const input = { key1: 'value', key2: '', key3: null }
    const expected = { key1: 'value' }
    expect(cleanEmptyStringValues(input)).toEqual(expected)
  })

  it('should keep zero and false values', () => {
    expect(
      cleanEmptyStringValues({ amount: 0, flag: false, name: '' })
    ).toEqual({ amount: 0, flag: false })
  })
})

describe('formatNumberWithCommas', () => {
  it('should format numbers with commas', () => {
    expect(formatNumberWithCommas({ value: '1234567.89' })).toEqual(
      '1,234,567.89'
    )
  })

  it('should return 0 for null or undefined values', () => {
    expect(formatNumberWithCommas({ value: null })).toEqual(0)
  })

  it('should format integers without adding a decimal part', () => {
    expect(formatNumberWithCommas({ value: 1234567 })).toEqual('1,234,567')
  })

  it('should return 0 for empty string or zero', () => {
    expect(formatNumberWithCommas({ value: '' })).toEqual(0)
    expect(formatNumberWithCommas({ value: 0 })).toEqual(0)
  })
})

describe('formatNumberWithoutCommas', () => {
  it('should remove commas from numbers', () => {
    expect(formatNumberWithoutCommas('1,234,567.89')).toEqual(1234567.89)
  })

  it('should return undefined for invalid numbers', () => {
    expect(formatNumberWithoutCommas('abc')).toEqual(undefined)
  })

  it('should parse integers without a decimal part', () => {
    expect(formatNumberWithoutCommas('1,234,567')).toEqual(1234567)
  })

  it('should return undefined when the decimal part is invalid', () => {
    expect(formatNumberWithoutCommas('1,234.ab')).toEqual(undefined)
  })
})

describe('dateToLongString', () => {
  it('should format a date string to a long string format', () => {
    expect(dateToLongString('2024-01-01')).toBe('January 1, 2024')
    expect(dateToLongString('2025-12-31')).toBe('December 31, 2025')
  })

  it('should handle different valid date strings', () => {
    expect(dateToLongString('2023-02-28T10:00:00Z')).toBe('February 28, 2023')
  })

  it('should return an empty string for invalid or empty input', () => {
    expect(dateToLongString(null)).toBe('')
    expect(dateToLongString(undefined)).toBe('')
    expect(dateToLongString('')).toBe('')
    expect(dateToLongString('not a date')).toBe('Invalid Date')
  })
})

describe('formatTransactionId', () => {
  it('should prefix each transaction type with its own code', () => {
    expect(formatTransactionId('Transfer', 4825)).toBe('CT4825')
    expect(formatTransactionId('InitiativeAgreement', 3113)).toBe('IA3113')
    expect(formatTransactionId('AdminAdjustment', 70)).toBe('AA70')
    expect(formatTransactionId('ComplianceReport', 3798)).toBe('CR3798')
    expect(formatTransactionId('AggregatorIssuance', 12)).toBe('AG12')
  })

  it('should return the bare id for types without a user-facing prefix', () => {
    expect(formatTransactionId('StandaloneTransaction', 91)).toBe('91')
    expect(formatTransactionId('SomethingNew', 5)).toBe('5')
  })

  it('should handle missing type or id', () => {
    expect(formatTransactionId(null, 7)).toBe('7')
    expect(formatTransactionId(undefined, 7)).toBe('7')
    expect(formatTransactionId('Transfer', null)).toBe('CT')
  })
})

describe('parseTransactionIdNumber', () => {
  it('should strip the prefix and return the number', () => {
    expect(parseTransactionIdNumber('CT4825')).toBe(4825)
    expect(parseTransactionIdNumber('IA3113')).toBe(3113)
    expect(parseTransactionIdNumber('AA70')).toBe(70)
    expect(parseTransactionIdNumber('CR3798')).toBe(3798)
  })

  it('should handle ids with no prefix', () => {
    expect(parseTransactionIdNumber('91')).toBe(91)
    expect(parseTransactionIdNumber(91)).toBe(91)
  })

  it('should return 0 for unparseable input', () => {
    expect(parseTransactionIdNumber('')).toBe(0)
    expect(parseTransactionIdNumber('CT')).toBe(0)
    expect(parseTransactionIdNumber(null)).toBe(0)
    expect(parseTransactionIdNumber(undefined)).toBe(0)
  })

  it('should order mixed-prefix ids numerically, not lexically', () => {
    const sorted = ['CT9', 'IA100', 'AA70'].sort(
      (a, b) => parseTransactionIdNumber(a) - parseTransactionIdNumber(b)
    )
    expect(sorted).toEqual(['CT9', 'AA70', 'IA100'])
  })
})

describe('formatNumberWithDecimals', () => {
  it('should format numbers with two decimal places by default', () => {
    expect(formatNumberWithDecimals({ value: 1234.5 })).toEqual('1,234.50')
    expect(formatNumberWithDecimals({ value: '7890' })).toEqual('7,890.00')
  })

  it('should honour a custom decimal count', () => {
    expect(formatNumberWithDecimals({ value: 1234.56 }, 0)).toEqual('1,235')
    expect(formatNumberWithDecimals({ value: 1234.56 }, 1)).toEqual('1,234.6')
  })

  it('should return an empty string for empty or non-finite values', () => {
    expect(formatNumberWithDecimals({ value: null })).toEqual('')
    expect(formatNumberWithDecimals({ value: undefined })).toEqual('')
    expect(formatNumberWithDecimals({ value: '' })).toEqual('')
    expect(formatNumberWithDecimals({ value: 'abc' })).toEqual('')
    expect(formatNumberWithDecimals({ value: Infinity })).toEqual('')
  })

  it('should format zero', () => {
    expect(formatNumberWithDecimals({ value: 0 })).toEqual('0.00')
  })
})

describe('formatDateWithTimezoneAbbr', () => {
  it('should include a localized date/time and a timezone abbreviation', () => {
    const input = '2024-06-15T18:30:00.000Z'
    const result = formatDateWithTimezoneAbbr(input)
    expect(result).toContain(dayjs(input).format('LLL'))
    expect(result.length).toBeGreaterThan(dayjs(input).format('LLL').length)
  })

  it('should accept Date objects and numeric timestamps', () => {
    const date = new Date('2024-01-15T20:00:00.000Z')
    expect(formatDateWithTimezoneAbbr(date)).toContain(
      dayjs(date).format('LLL')
    )
    expect(formatDateWithTimezoneAbbr(date.getTime())).toContain(
      dayjs(date).format('LLL')
    )
  })
})
