import { test } from '@/tests/utils/fixtures'
import 'react'
import { afterEach, describe, expect, vi } from 'vite-plus/test'
import { fireEvent, screen, within } from '@testing-library/react'

import { sanitizeDocumentHtml } from '@/utils/sanitizeDocumentHtml'
import { ApprovalSummarySection } from '@/views/CarbonIntensity/components/ApprovalSummarySection'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key, options) => (options ? `${key} ${JSON.stringify(options)}` : key)
  })
}))

let mockSummaryQuery = { data: undefined, isLoading: true, isError: false }
const mockMutate = vi.fn()
let mockDownload = { mutate: mockMutate, isPending: false }

vi.mock('@/hooks/useCIApplication', () => ({
  useCIApprovalSummary: vi.fn(() => mockSummaryQuery),
  useDownloadCIApprovalSummaryPdf: vi.fn(() => mockDownload)
}))

const issued = {
  generatedDocumentId: 7,
  reference: 'GD-000007',
  version: 1,
  generatedAt: '2026-11-27T22:05:00Z',
  templateVersion: 'a'.repeat(64),
  contentHtml:
    '<section class="document-section"><h2>Approved fuel codes</h2>' +
    '<table class="data-table"><tbody><tr><td>BCLCF410.0</td></tr></tbody></table>' +
    '<script>window.hacked = true</script>' +
    '<p style="color:red" onclick="alert(1)">Approved text</p></section>'
}

describe('ApprovalSummarySection', () => {
  afterEach(() => {
    mockSummaryQuery = { data: undefined, isLoading: true, isError: false }
    mockDownload = { mutate: mockMutate, isPending: false }
    mockMutate.mockReset()
  })

  test('shows a spinner while loading', ({ render, theme, router }) => {
    render(<ApprovalSummarySection ciApplicationId={42} />, [theme, router])
    expect(screen.getByRole('progressbar')).toBeInTheDocument()
    expect(
      screen.getByText('carbonIntensity:approvalSummary.header')
    ).toBeInTheDocument()
  })

  test('says so when no summary was issued', ({ render, theme, router }) => {
    mockSummaryQuery = { data: null, isLoading: false, isError: false }
    render(<ApprovalSummarySection ciApplicationId={42} />, [theme, router])
    expect(
      screen.getByText('carbonIntensity:approvalSummary.notIssued')
    ).toBeInTheDocument()
    expect(
      screen.queryByTestId('ci-approval-summary-download')
    ).not.toBeInTheDocument()
  })

  test('shows an error when the summary cannot be loaded', ({
    render,
    theme,
    router
  }) => {
    mockSummaryQuery = { data: undefined, isLoading: false, isError: true }
    render(<ApprovalSummarySection ciApplicationId={42} />, [theme, router])
    expect(
      screen.getByText('carbonIntensity:approvalSummary.loadError')
    ).toBeInTheDocument()
  })

  test('renders the issued summary sanitized, with its document reference', ({
    render,
    theme,
    router
  }) => {
    mockSummaryQuery = { data: issued, isLoading: false, isError: false }
    render(<ApprovalSummarySection ciApplicationId={42} />, [theme, router])

    const content = screen.getByTestId('ci-approval-summary-content')
    expect(within(content).getByText('BCLCF410.0')).toBeInTheDocument()
    expect(within(content).getByText('Approved text')).toBeInTheDocument()
    expect(content.innerHTML).not.toContain('<script')
    expect(content.innerHTML).not.toContain('onclick')
    expect(content.innerHTML).not.toContain('style=')
    expect(window.hacked).toBeUndefined()

    const meta = screen.getByTestId('ci-approval-summary-meta')
    expect(meta.textContent).toContain(
      'carbonIntensity:approvalSummary.issuedMeta'
    )
    expect(meta.textContent).toContain('"reference":"GD-000007"')
    expect(meta.textContent).toMatch(/"date":"2026-11-27 [^"]+"/)
  })

  test('downloads the PDF and reports a failed download', ({
    render,
    theme,
    router
  }) => {
    mockSummaryQuery = { data: issued, isLoading: false, isError: false }
    mockMutate.mockImplementation((_vars, { onError }) => onError(new Error()))
    render(<ApprovalSummarySection ciApplicationId={42} />, [theme, router])

    fireEvent.click(screen.getByTestId('ci-approval-summary-download'))

    expect(mockMutate).toHaveBeenCalledTimes(1)
    expect(
      screen.getByText('carbonIntensity:approvalSummary.downloadError')
    ).toBeInTheDocument()
  })

  test('disables the button while the PDF is being prepared', ({
    render,
    theme,
    router
  }) => {
    mockSummaryQuery = { data: issued, isLoading: false, isError: false }
    mockDownload = { mutate: mockMutate, isPending: true }
    render(<ApprovalSummarySection ciApplicationId={42} />, [theme, router])

    const button = screen.getByTestId('ci-approval-summary-download')
    expect(button).toBeDisabled()
    expect(button.textContent).toContain(
      'carbonIntensity:approvalSummary.downloading'
    )
  })
})

describe('sanitizeDocumentHtml', () => {
  test('keeps document markup and drops active content', () => {
    const clean = sanitizeDocumentHtml(
      '<dl class="facts"><dt>Applicant</dt><dd>Example</dd></dl>' +
        '<iframe src="https://example.com"></iframe>' +
        '<a href="javascript:alert(1)">x</a><style>body{}</style>'
    )
    expect(clean).toContain('<dl class="facts"><dt>Applicant</dt>')
    expect(clean).not.toContain('iframe')
    expect(clean).not.toContain('javascript:')
    expect(clean).not.toContain('<style')
  })

  test('handles empty input', () => {
    expect(sanitizeDocumentHtml(null)).toBe('')
  })
})
