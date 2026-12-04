import 'react'
import { fireEvent, screen } from '@testing-library/react'

import { describe, expect, vi, beforeEach } from 'vite-plus/test'

import { CreateAgreement } from '../CreateAgreement'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return { ...actual, useNavigate: () => mockNavigate }
})

vi.mock('@/components/Role', () => ({
  Role: ({ children }: { children: import('react').ReactNode }) => (
    <>{children}</>
  )
}))

vi.mock('@/hooks/useOrganizations', () => ({
  useOrganizationNames: () => ({
    data: [
      { organizationId: 7, name: 'Second Org' },
      { organizationId: 3, name: 'First Org' }
    ],
    isLoading: false
  })
}))

const mockCreate = vi.fn()
vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useCreateAgreement: () => ({ mutate: mockCreate, isPending: false })
}))

const openModal = () => fireEvent.click(screen.getByTestId('create-agreement'))

const pickFirstOrganization = () => {
  const input = screen.getByTestId('create-agreement-org')
  fireEvent.mouseDown(input)
  fireEvent.change(input, { target: { value: 'First' } })
  fireEvent.click(screen.getByText('First Org'))
}

describe('CreateAgreement', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  test('offers the control on the index page', ({ render, app }) => {
    render(<CreateAgreement />, app)

    expect(screen.getByTestId('create-agreement')).toBeInTheDocument()
  })

  test('will not create without a code', ({ render, app }) => {
    render(<CreateAgreement />, app)
    openModal()
    pickFirstOrganization()

    fireEvent.click(screen.getByText('initiativeAgreement:create.confirm'))

    expect(mockCreate).not.toHaveBeenCalled()
  })

  test('creates an agreement from a code alone, with no organization yet (#5186)', ({
    render,
    app
  }) => {
    render(<CreateAgreement />, app)
    openModal()
    // The organization is marked optional.
    expect(
      screen.getByText('initiativeAgreement:create.organizationLabel')
    ).toHaveTextContent('(optional)')
    fireEvent.change(screen.getByTestId('create-agreement-code'), {
      target: { value: 'IA-26NOORG' }
    })

    fireEvent.click(screen.getByText('initiativeAgreement:create.confirm'))

    expect(mockCreate).toHaveBeenCalledWith(
      expect.objectContaining({ organizationId: null, iaCode: 'IA-26NOORG' }),
      expect.anything()
    )
  })

  test('creates an agreement from the organization and code alone', ({
    render,
    app
  }) => {
    render(<CreateAgreement />, app)
    openModal()
    pickFirstOrganization()
    fireEvent.change(screen.getByTestId('create-agreement-code'), {
      target: { value: ' IA-26NEW1 ' }
    })

    fireEvent.click(screen.getByText('initiativeAgreement:create.confirm'))

    // The code is trimmed and the untouched optional fields go as nulls
    // rather than empty strings.
    expect(mockCreate).toHaveBeenCalledWith(
      {
        organizationId: 3,
        iaCode: 'IA-26NEW1',
        agreementType: 'Initiative Agreement',
        title: null,
        projectLocation: null,
        agreementStartDate: null,
        agreementEndDate: null
      },
      expect.anything()
    )
  })

  test('lands on the new agreement once it exists', ({ render, app }) => {
    mockCreate.mockImplementation((_payload, handlers) =>
      handlers.onSuccess({ initiativeAgreementId: 42, iaCode: 'IA-26NEW1' })
    )
    render(<CreateAgreement />, app)
    openModal()
    pickFirstOrganization()
    fireEvent.change(screen.getByTestId('create-agreement-code'), {
      target: { value: 'IA-26NEW1' }
    })

    fireEvent.click(screen.getByText('initiativeAgreement:create.confirm'))

    expect(mockNavigate).toHaveBeenCalledWith('42', expect.anything())
  })

  test('surfaces the reason the API refused', ({ render, app }) => {
    mockCreate.mockImplementation((_payload, handlers) =>
      handlers.onError({
        response: {
          data: { detail: "Agreement code 'IA-26DEV1' is already in use." }
        }
      })
    )
    render(<CreateAgreement />, app)
    openModal()
    pickFirstOrganization()
    fireEvent.change(screen.getByTestId('create-agreement-code'), {
      target: { value: 'IA-26DEV1' }
    })

    fireEvent.click(screen.getByText('initiativeAgreement:create.confirm'))

    expect(screen.getByTestId('create-agreement-error')).toHaveTextContent(
      'already in use'
    )
  })
})
