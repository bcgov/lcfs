import 'react'
import { fireEvent, screen } from '@testing-library/react'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'

import { NewAgreementButton } from '../NewAgreementButton'
import { roles } from '@/constants/roles'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

// Stub Role to record who the button is offered to.
vi.mock('@/components/Role', () => ({
  Role: ({
    roles: allowed,
    children
  }: {
    roles: string[]
    children: React.ReactNode
  }) => (
    <div data-test="role-gate" data-roles={allowed.join(',')}>
      {children}
    </div>
  )
}))

const mockNavigate = vi.fn()
vi.mock('react-router-dom', async (importOriginal) => ({
  ...(await importOriginal()),
  useNavigate: () => mockNavigate
}))

describe('NewAgreementButton', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  test('is offered to IA analysts, IA managers and directors', ({
    render,
    app
  }) => {
    render(<NewAgreementButton />, app)

    const offeredTo = (
      screen.getByTestId('role-gate').dataset.roles ?? ''
    ).split(',')
    expect(offeredTo.sort()).toEqual(
      [roles.ia_analyst, roles.ia_manager, roles.director].sort()
    )
    expect(offeredTo).not.toContain(roles.ia_proponent)
  })

  test('opens the blank input page rather than a modal', ({ render, app }) => {
    render(<NewAgreementButton />, app)

    fireEvent.click(screen.getByTestId('create-agreement'))

    expect(mockNavigate).toHaveBeenCalledWith('/initiative-agreements/new')
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })
})
