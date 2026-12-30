import type { LCJFIPApplication, LCJFIPLetterType } from '@/hooks/useLCJFIP'

// Helpers for the letters section (#5284, #5285, #5286).

/** "JF-12", "jf12" and "12" all mean application 12. */
export const parseApplicationNumber = (value: string): number | null => {
  const digits = value.replace(/\D/g, '')
  return digits ? Number(digits) : null
}

export const lettersFor = (
  incentiveType: LCJFIPApplication['incentiveType']
): LCJFIPLetterType[] => {
  if (incentiveType === 'Cash') return ['Award', 'CashDisbursement']
  if (incentiveType === 'Credit') return ['Award', 'CreditDisbursement']
  return ['Award']
}
