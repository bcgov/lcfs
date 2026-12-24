import 'react'
import { act, fireEvent, screen, waitFor } from '@testing-library/react'

import { describe, expect, vi, beforeEach } from 'vite-plus/test'

import { RequestInformationAction } from '../RequestInformationAction'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const mockRequest = vi.fn()
vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useRequestDesignatedActionInformation: () => ({
    mutate: mockRequest,
    isPending: false
  })
}))

const button = () => screen.getByTestId('workflow-request_information')

describe('RequestInformationAction', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockRequest.mockReset()
  })

  test('sends the request and says something changed', async ({
    render,
    app
  }) => {
    const onChanged = vi.fn()
    mockRequest.mockImplementation((_payload, { onSuccess }) => onSuccess())
    render(
      <RequestInformationAction
        designatedActionId="9"
        complete
        onChanged={onChanged}
      />,
      app
    )
    expect(
      screen.getByTestId('workflow-tip-request_information')
    ).toHaveAttribute(
      'aria-label',
      'initiativeAgreement:workflow.requestInformationTip'
    )

    fireEvent.click(button())

    await waitFor(() => expect(mockRequest).toHaveBeenCalledOnce())
    expect(onChanged).toHaveBeenCalledOnce()
  })

  test('waits for the Missing information save before requesting it', async ({
    render,
    app
  }) => {
    let finishSave: (() => void) | undefined
    const beforeRequest = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          finishSave = resolve
        })
    )
    render(
      <RequestInformationAction
        designatedActionId="9"
        complete
        beforeRequest={beforeRequest}
      />,
      app
    )

    fireEvent.click(button())

    expect(beforeRequest).toHaveBeenCalledOnce()
    expect(button()).toBeDisabled()
    expect(mockRequest).not.toHaveBeenCalled()

    await act(async () => finishSave?.())
    expect(mockRequest).toHaveBeenCalledOnce()
    expect(button()).toBeEnabled()
  })

  test('does not request information when its save fails', async ({
    render,
    app
  }) => {
    render(
      <RequestInformationAction
        designatedActionId="9"
        complete
        beforeRequest={vi.fn().mockRejectedValue(new Error('Save failed'))}
      />,
      app
    )

    fireEvent.click(button())

    await waitFor(() =>
      expect(screen.getByTestId('workflow-error')).toHaveTextContent(
        'Save failed'
      )
    )
    expect(mockRequest).not.toHaveBeenCalled()
  })

  test('is disabled, and says why, until every EOC says what is missing', ({
    render,
    app
  }) => {
    render(
      <RequestInformationAction designatedActionId="9" complete={false} />,
      app
    )

    expect(button()).toBeDisabled()
    expect(
      screen.getByTestId('workflow-tip-request_information')
    ).toHaveAttribute(
      'aria-label',
      'initiativeAgreement:workflow.blockedNoMissingInformation'
    )
  })

  test('surfaces the reason the API refused it', async ({ render, app }) => {
    mockRequest.mockImplementation((_payload, { onError }) =>
      onError({ response: { data: { detail: 'Already recommended' } } })
    )
    render(<RequestInformationAction designatedActionId="9" complete />, app)

    fireEvent.click(button())

    await waitFor(() =>
      expect(screen.getByTestId('workflow-error')).toHaveTextContent(
        'Already recommended'
      )
    )
  })
})
