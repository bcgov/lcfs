import React from 'react'
import { fireEvent, screen } from '@testing-library/react'

import { describe, expect, vi, beforeEach } from 'vite-plus/test'

import { EditDesignatedAction } from '../EditDesignatedAction'
import { roles } from '@/constants/roles'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

// The global setup stubs FloatingAlert with an inert triggerAlert; expose a
// spy so the tests can assert what the user is told.
const mockTriggerAlert = vi.fn()
vi.mock('@/components/BCAlert', () => ({
  FloatingAlert: React.forwardRef(function FloatingAlertMock(_props, ref) {
    React.useImperativeHandle(ref, () => ({ triggerAlert: mockTriggerAlert }))
    return null
  })
}))

let mockRoles: string[] = [roles.ia_analyst]
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    data: { roles: mockRoles.map((name) => ({ name })) },
    hasRoles: (...names: string[]) => names.some((n) => mockRoles.includes(n)),
    hasAnyRole: (...names: string[]) => names.some((n) => mockRoles.includes(n))
  })
}))

const mockUpdate = vi.fn()
vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useUpdateDesignatedAction: () => ({ mutate: mockUpdate, isPending: false })
}))

const action = {
  designatedActionId: 9,
  name: 'Comission statoin',
  creditAllocation: 1000,
  specifiedDate: '2026-09-30'
}

const open = () => fireEvent.click(screen.getByTestId('edit-designated-action'))

describe('EditDesignatedAction', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockRoles = [roles.ia_analyst]
  })

  test('opens with the current values already filled in', ({ render, app }) => {
    render(<EditDesignatedAction action={action} />, app)
    open()

    expect(screen.getByTestId('edit-action-name')).toHaveValue(
      'Comission statoin'
    )
    expect(screen.getByTestId('edit-action-credits')).toHaveValue(1000)
    expect(screen.getByTestId('edit-action-date')).toHaveValue('2026-09-30')
  })

  test('saves a correction', ({ render, app }) => {
    render(<EditDesignatedAction action={action} />, app)
    open()

    fireEvent.change(screen.getByTestId('edit-action-name'), {
      target: { value: 'Commission station' }
    })
    fireEvent.change(screen.getByTestId('edit-action-credits'), {
      target: { value: '1850' }
    })
    fireEvent.click(screen.getByText('initiativeAgreement:actions.save'))

    expect(mockUpdate).toHaveBeenCalledWith(
      {
        name: 'Commission station',
        creditAllocation: 1850,
        specifiedDate: '2026-09-30'
      },
      expect.anything()
    )
  })

  test('clearing the date asks for it to be cleared, not left alone', ({
    render,
    app
  }) => {
    render(<EditDesignatedAction action={action} />, app)
    open()

    fireEvent.change(screen.getByTestId('edit-action-date'), {
      target: { value: '' }
    })
    fireEvent.click(screen.getByText('initiativeAgreement:actions.save'))

    expect(mockUpdate).toHaveBeenCalledWith(
      expect.objectContaining({ clearSpecifiedDate: true }),
      expect.anything()
    )
  })

  test('will not save a blank name', ({ render, app }) => {
    render(<EditDesignatedAction action={action} />, app)
    open()

    fireEvent.change(screen.getByTestId('edit-action-name'), {
      target: { value: '   ' }
    })
    fireEvent.click(screen.getByText('initiativeAgreement:actions.save'))

    expect(mockUpdate).not.toHaveBeenCalled()
  })

  test('tells the user the action was updated', ({ render, app }) => {
    mockUpdate.mockImplementation((_payload, handlers) => handlers.onSuccess())
    render(<EditDesignatedAction action={action} />, app)
    open()
    fireEvent.click(screen.getByText('initiativeAgreement:actions.save'))

    expect(mockTriggerAlert).toHaveBeenCalledWith({
      severity: 'success',
      message: 'initiativeAgreement:actions.editSuccess'
    })
  })

  test('surfaces the reason the API refused', ({ render, app }) => {
    mockUpdate.mockImplementation((_payload, handlers) =>
      handlers.onError({
        response: { data: { detail: 'Compliance units cannot be negative.' } }
      })
    )
    render(<EditDesignatedAction action={action} />, app)
    open()
    fireEvent.click(screen.getByText('initiativeAgreement:actions.save'))

    expect(screen.getByTestId('edit-action-error')).toHaveTextContent(
      'cannot be negative'
    )
    expect(mockTriggerAlert).not.toHaveBeenCalled()
  })

  test('is absent for a director', ({ render, app }) => {
    mockRoles = [roles.director]
    render(<EditDesignatedAction action={action} />, app)

    expect(
      screen.queryByTestId('edit-designated-action')
    ).not.toBeInTheDocument()
  })
})

describe('EditDesignatedAction in a change order (#5555)', () => {
  test('the Director may edit only inside a change order', ({
    render,
    app
  }) => {
    mockRoles = [roles.director]
    const { unmount } = render(
      <EditDesignatedAction action={action} inChangeOrder />,
      app
    )
    expect(screen.getByTestId('edit-designated-action')).toBeInTheDocument()
    unmount()

    render(<EditDesignatedAction action={action} />, app)
    expect(screen.queryByTestId('edit-designated-action')).toBeNull()
  })

  test('is not offered for an action being removed', ({ render, app }) => {
    mockRoles = [roles.ia_analyst]
    render(
      <EditDesignatedAction
        action={{ ...action, changeOrderState: 'removed' }}
        inChangeOrder
      />,
      app
    )
    expect(screen.queryByTestId('edit-designated-action')).toBeNull()
  })
})
