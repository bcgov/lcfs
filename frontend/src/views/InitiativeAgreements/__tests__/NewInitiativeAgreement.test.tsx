import 'react'
import { fireEvent, screen } from '@testing-library/react'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'

import { roles } from '@/constants/roles'
import { test } from '@/tests/utils/fixtures'
import { NewInitiativeAgreement } from '../NewInitiativeAgreement'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, values?: Record<string, unknown>) =>
      values ? `${key} ${JSON.stringify(values)}` : key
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

const mockNavigate = vi.fn()
vi.mock('react-router-dom', async (importOriginal) => ({
  ...(await importOriginal()),
  useNavigate: () => mockNavigate
}))

const formProps = vi.fn()
vi.mock('../components/AgreementEditForm', () => ({
  AgreementEditForm: (props: {
    onSaved: (code: string, created: { initiativeAgreementId: number }) => void
    onCancel: () => void
  }) => {
    formProps(props)
    return (
      <div data-test="agreement-form">
        <button
          type="button"
          data-test="mock-save"
          onClick={() =>
            props.onSaved('IA-26NEW1', { initiativeAgreementId: 12 })
          }
        />
        <button
          type="button"
          data-test="mock-cancel"
          onClick={props.onCancel}
        />
      </div>
    )
  }
}))

vi.mock('../components/InitiativeAgreementTabs', () => ({
  default: () => <div data-test="agreement-tabs" />
}))

describe('NewInitiativeAgreement', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockRoles = [roles.ia_analyst]
  })

  test('shows the blank input form under the module tabs', ({
    render,
    app
  }) => {
    render(<NewInitiativeAgreement />, app)

    expect(screen.getByTestId('agreement-tabs')).toBeInTheDocument()
    expect(
      screen.getByTestId('new-initiative-agreement-title')
    ).toHaveTextContent('initiativeAgreement:create.pageTitle')
    expect(screen.getByTestId('agreement-form')).toBeInTheDocument()
    expect(formProps.mock.calls[0][0].agreement).toBeUndefined()
  })

  test('goes to the new agreement once it is saved', ({ render, app }) => {
    render(<NewInitiativeAgreement />, app)

    fireEvent.click(screen.getByTestId('mock-save'))

    expect(mockNavigate).toHaveBeenCalledWith('/initiative-agreements/12', {
      state: {
        message: 'initiativeAgreement:create.created {"code":"IA-26NEW1"}',
        severity: 'success'
      }
    })
  })

  test('goes back to the index on cancel', ({ render, app }) => {
    render(<NewInitiativeAgreement />, app)

    fireEvent.click(screen.getByTestId('mock-cancel'))

    expect(mockNavigate).toHaveBeenCalledWith('/initiative-agreements')
  })

  test('is open to directors, who may also start an agreement', ({
    render,
    app
  }) => {
    mockRoles = [roles.director]
    render(<NewInitiativeAgreement />, app)

    expect(screen.getByTestId('agreement-form')).toBeInTheDocument()
  })

  test('is closed to a proponent', ({ render, app }) => {
    mockRoles = [roles.ia_proponent]
    render(<NewInitiativeAgreement />, app)

    expect(screen.queryByTestId('agreement-form')).not.toBeInTheDocument()
  })
})
