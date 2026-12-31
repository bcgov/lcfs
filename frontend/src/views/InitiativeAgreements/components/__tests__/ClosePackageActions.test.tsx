import { fireEvent, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'
import axe from 'axe-core'

import { test } from '@/tests/utils/fixtures'
import { ClosePackageActions } from '../ClosePackageActions'

const mockPut = vi.fn()
vi.mock('@/services/useApiService', () => ({
  useApiService: () => ({ put: mockPut })
}))

const agreement = {
  initiativeAgreementId: 5,
  iaCode: 'IA-26ORG1',
  lifecycleStatus: { status: 'Underway' },
  packageActions: ['complete', 'cancel']
}
const base = '/initiative-agreements/agreements/5'

const reason = () => screen.getByTestId('cancel-package-reason')
const confirm = () =>
  fireEvent.click(screen.getByTestId('close-package-confirm'))

const violations = async () => {
  const results = await axe.run(document.body, {
    rules: {
      'color-contrast': { enabled: false },
      region: { enabled: false },
      'page-has-heading-one': { enabled: false }
    }
  })
  return results.violations.map((violation) => violation.id)
}

describe('ClosePackageActions', () => {
  beforeEach(() => {
    mockPut.mockReset()
    mockPut.mockResolvedValue({ data: {} })
  })

  test.for([[undefined], [[]]])(
    'offers nothing when the API allows nothing',
    ([packageActions], { render, app }) => {
      render(
        <ClosePackageActions agreement={{ ...agreement, packageActions }} />,
        app
      )
      expect(
        screen.queryByTestId('close-package-actions')
      ).not.toBeInTheDocument()
    }
  )

  test('completes only after confirmation', async ({ render, app }) => {
    const onSuccess = vi.fn()
    render(
      <ClosePackageActions agreement={agreement} onSuccess={onSuccess} />,
      app
    )
    fireEvent.click(screen.getByTestId('complete-package-button'))

    expect(screen.getByRole('dialog')).toHaveAccessibleName(
      'Complete this initiative agreement?'
    )
    expect(
      screen.queryByTestId('cancel-package-reason')
    ).not.toBeInTheDocument()
    expect(mockPut).not.toHaveBeenCalled()

    confirm()
    await waitFor(() => expect(onSuccess).toHaveBeenCalledWith('complete'))
    expect(mockPut).toHaveBeenCalledTimes(1)
    expect(mockPut).toHaveBeenCalledWith(`${base}/complete`, undefined)
    await waitFor(() =>
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    )
  })

  test('cancels with a reason, trimmed', async ({ render, app }) => {
    const onSuccess = vi.fn()
    render(
      <ClosePackageActions agreement={agreement} onSuccess={onSuccess} />,
      app
    )
    fireEvent.click(screen.getByTestId('cancel-package-button'))
    expect(screen.getByRole('dialog')).toHaveAccessibleName(
      'Cancel this initiative agreement?'
    )
    fireEvent.change(reason(), { target: { value: '  Funding withdrawn. ' } })
    confirm()
    await waitFor(() => expect(onSuccess).toHaveBeenCalledWith('cancel'))
    expect(mockPut).toHaveBeenCalledWith(`${base}/cancel`, {
      reason: 'Funding withdrawn.'
    })
  })

  test('will not cancel without a reason', async ({ render, app }) => {
    render(<ClosePackageActions agreement={agreement} />, app)
    fireEvent.click(screen.getByTestId('cancel-package-button'))
    fireEvent.change(reason(), { target: { value: '   ' } })
    confirm()
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Enter a reason.'
    )
    expect(reason()).toHaveFocus()
    expect(reason()).toHaveAttribute('aria-invalid', 'true')
    expect(mockPut).not.toHaveBeenCalled()
  })

  test('going back changes nothing and forgets the reason', async ({
    render,
    app
  }) => {
    render(<ClosePackageActions agreement={agreement} />, app)
    fireEvent.click(screen.getByTestId('cancel-package-button'))
    fireEvent.change(reason(), { target: { value: 'Draft reason' } })
    fireEvent.click(screen.getByTestId('close-package-back'))
    await waitFor(() =>
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    )
    fireEvent.click(screen.getByTestId('cancel-package-button'))
    expect(reason()).toHaveValue('')
    expect(mockPut).not.toHaveBeenCalled()
  })

  test('keeps a refusal in the dialog', async ({ render, app }) => {
    const detail = 'Still open: designated action 2.'
    mockPut.mockRejectedValue({ response: { data: { detail } } })
    const onSuccess = vi.fn()
    render(
      <ClosePackageActions agreement={agreement} onSuccess={onSuccess} />,
      app
    )
    fireEvent.click(screen.getByTestId('complete-package-button'))
    confirm()
    expect(await screen.findByRole('alert')).toHaveTextContent(detail)
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    expect(onSuccess).not.toHaveBeenCalled()
  })

  test('works from the keyboard and has no accessibility violations', async ({
    render,
    app
  }) => {
    const user = userEvent.setup()
    render(<ClosePackageActions agreement={agreement} />, app)
    expect(await violations()).toEqual([])
    screen.getByTestId('cancel-package-button').focus()
    await user.keyboard('{Enter}')
    await waitFor(() => expect(reason()).toHaveFocus())
    expect(await violations()).toEqual([])
    confirm()
    await screen.findByRole('alert')
    expect(await violations()).toEqual([])
    await user.keyboard('{Escape}')
    await waitFor(() =>
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    )
    expect(mockPut).not.toHaveBeenCalled()
  })
})
