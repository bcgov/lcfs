import { fireEvent, screen, waitFor } from '@testing-library/react'
import type { ComponentProps } from 'react'
import { describe, expect, vi, beforeEach } from 'vite-plus/test'

import { AgreementEditForm } from '../AgreementEditForm'
import { test } from '@/tests/utils/fixtures'
import type { ProviderValue, TestRender } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

// Global setup stubs BCFormText.
vi.unmock('@/components/BCForm/BCFormText')

const mockUpdate = vi.fn()
const mockUseUpdateAgreement = vi.fn()
const mockCreate = vi.fn()
vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useUpdateAgreement: (...args: unknown[]) => {
    mockUseUpdateAgreement(...args)
    return { mutate: mockUpdate, isPending: false }
  },
  useCreateAgreement: () => ({ mutate: mockCreate, isPending: false })
}))

const mockUseOrganizationNames = vi.fn()
vi.mock('@/hooks/useOrganizations', () => ({
  useOrganizationNames: (...args: unknown[]) => {
    mockUseOrganizationNames(...args)
    return {
      data: [
        { organizationId: 7, name: 'Second Org' },
        { organizationId: 3, name: 'First Org' }
      ],
      isLoading: false
    }
  }
}))

const agreement = {
  initiativeAgreementId: 7,
  iaCode: 'IA-26001',
  title: 'Seaweed harvest',
  projectLocation: 'Haida Gwaii',
  projectDescription: 'Harvesting pilot',
  agreementStartDate: '2026-01-01',
  agreementEndDate: '2026-12-31',
  organization: { organizationId: 3, name: 'LCFS Org 1' }
}

const field = (name: string) => screen.getByTestId(name)
const change = (name: string, value: string) =>
  fireEvent.change(field(name), { target: { value } })
const save = () => fireEvent.click(screen.getByTestId('save-agreement'))
const pickOrganization = (name: string) => {
  const input = field('agreement-organization-picker')
  fireEvent.mouseDown(input)
  fireEvent.change(input, { target: { value: name.split(' ')[0] } })
  fireEvent.click(screen.getByText(name))
}

describe('AgreementEditForm', () => {
  const onCancel = vi.fn()
  const onSaved = vi.fn()

  const renderForm = (
    render: TestRender,
    app: readonly ProviderValue[],
    props: Partial<ComponentProps<typeof AgreementEditForm>> = {}
  ) =>
    render(
      <AgreementEditForm
        agreement={agreement}
        onCancel={onCancel}
        onSaved={onSaved}
        {...props}
      />,
      app
    )

  beforeEach(() => {
    vi.clearAllMocks()
  })

  test('targets the agreement being edited', ({ render, app }) => {
    renderForm(render, app)
    expect(mockUseUpdateAgreement).toHaveBeenCalledWith(7)
  })

  test('opens with the current values and the organization shown read-only', ({
    render,
    app
  }) => {
    renderForm(render, app)

    expect(field('iaCode')).toHaveValue('IA-26001')
    expect(field('title')).toHaveValue('Seaweed harvest')
    expect(field('projectLocation')).toHaveValue('Haida Gwaii')
    expect(field('projectDescription')).toHaveValue('Harvesting pilot')
    expect(field('agreementStartDate')).toHaveValue('2026-01-01')
    expect(field('agreementEndDate')).toHaveValue('2026-12-31')
    expect(screen.getByTestId('agreement-organization')).toHaveTextContent(
      'LCFS Org 1'
    )
    // Once set, the organization stays: no picker, and no list is fetched.
    expect(
      screen.queryByTestId('agreement-organization-picker')
    ).not.toBeInTheDocument()
    expect(mockUseOrganizationNames).not.toHaveBeenCalled()
  })

  test('fills in an organization the agreement was saved without (#5186)', async ({
    render,
    app
  }) => {
    mockUpdate.mockImplementation((_payload, handlers) =>
      handlers.onSuccess(agreement)
    )
    renderForm(render, app, { agreement: { ...agreement, organization: null } })

    expect(
      screen.queryByTestId('agreement-organization')
    ).not.toBeInTheDocument()
    expect(
      screen.queryByText('initiativeAgreement:edit.organizationHint')
    ).not.toBeInTheDocument()
    expect(mockUseOrganizationNames).toHaveBeenCalledWith(null, {
      orgFilter: 'initiative_agreement_holder'
    })
    pickOrganization('First Org')
    save()

    await waitFor(() =>
      expect(onSaved).toHaveBeenCalledWith('IA-26001', agreement)
    )
    expect(mockUpdate).toHaveBeenCalledWith(
      expect.objectContaining({ organizationId: 3 }),
      expect.anything()
    )
  })

  test('leaves the organization unset when none is picked', async ({
    render,
    app
  }) => {
    renderForm(render, app, { agreement: { ...agreement, organization: null } })

    save()

    await waitFor(() => expect(mockUpdate).toHaveBeenCalled())
    expect(mockUpdate.mock.calls[0][0]).not.toHaveProperty('organizationId')
  })

  test('saves the edited agreement and reports the code', async ({
    render,
    app
  }) => {
    mockUpdate.mockImplementation((_payload, handlers) =>
      handlers.onSuccess(agreement)
    )
    renderForm(render, app)

    change('iaCode', '  IA-26001-R  ')
    change('title', 'Kelp harvest')
    save()

    await waitFor(() =>
      expect(onSaved).toHaveBeenCalledWith('IA-26001-R', agreement)
    )
    expect(mockUpdate).toHaveBeenCalledWith(
      {
        iaCode: 'IA-26001-R',
        title: 'Kelp harvest',
        projectLocation: 'Haida Gwaii',
        projectDescription: 'Harvesting pilot',
        agreementStartDate: '2026-01-01',
        agreementEndDate: '2026-12-31'
      },
      expect.anything()
    )
  })

  test('sends null for optional fields that were cleared', async ({
    render,
    app
  }) => {
    renderForm(render, app)

    change('title', '   ')
    change('projectLocation', '')
    save()

    await waitFor(() => expect(mockUpdate).toHaveBeenCalled())
    expect(mockUpdate).toHaveBeenCalledWith(
      expect.objectContaining({ title: null, projectLocation: null }),
      expect.anything()
    )
  })

  test('will not save without a code', async ({ render, app }) => {
    renderForm(render, app)

    change('iaCode', '   ')
    save()

    expect(
      await screen.findByText('initiativeAgreement:edit.codeRequired')
    ).toBeInTheDocument()
    expect(mockUpdate).not.toHaveBeenCalled()
  })

  test('will not save a code longer than the database allows', async ({
    render,
    app
  }) => {
    renderForm(render, app)

    change('iaCode', 'X'.repeat(51))
    save()

    expect(
      await screen.findByText('initiativeAgreement:edit.tooLong')
    ).toBeInTheDocument()
    expect(mockUpdate).not.toHaveBeenCalled()
  })

  test('will not save an end date before the start date', async ({
    render,
    app
  }) => {
    renderForm(render, app, {
      agreement: {
        ...agreement,
        agreementStartDate: '2026-09-01',
        agreementEndDate: '2026-08-01'
      }
    })

    save()

    expect(
      await screen.findByText('initiativeAgreement:edit.endBeforeStart')
    ).toBeInTheDocument()
    expect(mockUpdate).not.toHaveBeenCalled()
  })

  test('shows the reason the API refused and stays open', async ({
    render,
    app
  }) => {
    mockUpdate.mockImplementation((_payload, handlers) =>
      handlers.onError({
        response: { data: { detail: "Agreement code 'X' is already in use." } }
      })
    )
    renderForm(render, app)
    save()

    expect(await screen.findByTestId('edit-agreement-error')).toHaveTextContent(
      'already in use'
    )
    expect(onSaved).not.toHaveBeenCalled()
  })

  test('falls back to a generic message when the API gives no detail', async ({
    render,
    app
  }) => {
    mockUpdate.mockImplementation((_payload, handlers) => handlers.onError({}))
    renderForm(render, app)
    save()

    expect(await screen.findByTestId('edit-agreement-error')).toHaveTextContent(
      'initiativeAgreement:edit.failed'
    )
  })

  test('cancel leaves without saving', ({ render, app }) => {
    renderForm(render, app)

    change('title', 'Throwaway')
    fireEvent.click(screen.getByTestId('cancel-agreement-edit'))

    expect(onCancel).toHaveBeenCalledTimes(1)
    expect(mockUpdate).not.toHaveBeenCalled()
  })

  describe('creating a new agreement', () => {
    const renderCreate = (render: TestRender, app: readonly ProviderValue[]) =>
      render(<AgreementEditForm onCancel={onCancel} onSaved={onSaved} />, app)

    test('opens blank, with the organization required and no agreement type', ({
      render,
      app
    }) => {
      renderCreate(render, app)

      expect(screen.getByTestId('agreement-create-form')).toBeInTheDocument()
      expect(field('iaCode')).toHaveValue('')
      expect(field('title')).toHaveValue('')
      expect(field('projectLocation')).toHaveValue('')
      expect(field('projectDescription')).toHaveValue('')
      expect(field('agreementStartDate')).toHaveValue('')
      expect(field('agreementEndDate')).toHaveValue('')
      expect(screen.queryByTestId('agreementType')).not.toBeInTheDocument()
      expect(mockUseOrganizationNames).toHaveBeenCalledWith(null, {
        orgFilter: 'initiative_agreement_holder'
      })
      expect(
        screen.getByText('initiativeAgreement:create.organizationLabel', {
          exact: false
        })
      ).not.toHaveTextContent('(optional)')
    })

    test('will not create without an organization', async ({ render, app }) => {
      renderCreate(render, app)

      change('iaCode', 'IA-26NEW1')
      save()

      expect(
        await screen.findByText(
          'initiativeAgreement:create.organizationRequired'
        )
      ).toBeInTheDocument()
      expect(mockCreate).not.toHaveBeenCalled()
    })

    test('will not create without a code', async ({ render, app }) => {
      renderCreate(render, app)

      pickOrganization('First Org')
      save()

      expect(
        await screen.findByText('initiativeAgreement:edit.codeRequired')
      ).toBeInTheDocument()
      expect(mockCreate).not.toHaveBeenCalled()
    })

    test('creates the agreement and hands back what the API returned', async ({
      render,
      app
    }) => {
      const created = { initiativeAgreementId: 12, iaCode: 'IA-26NEW1' }
      mockCreate.mockImplementation((_payload, handlers) =>
        handlers.onSuccess(created)
      )
      renderCreate(render, app)

      pickOrganization('First Org')
      change('iaCode', '  IA-26NEW1  ')
      change('title', 'Sustainable Aviation Fuel Facility')
      change('projectLocation', 'Vancouver')
      change('projectDescription', 'Builds a renewable fuel facility.')
      change('agreementStartDate', '2026-06-19')
      change('agreementEndDate', '2027-05-03')
      save()

      await waitFor(() =>
        expect(onSaved).toHaveBeenCalledWith('IA-26NEW1', created)
      )
      expect(mockCreate).toHaveBeenCalledWith(
        {
          organizationId: 3,
          iaCode: 'IA-26NEW1',
          title: 'Sustainable Aviation Fuel Facility',
          projectLocation: 'Vancouver',
          projectDescription: 'Builds a renewable fuel facility.',
          agreementStartDate: '2026-06-19',
          agreementEndDate: '2027-05-03'
        },
        expect.anything()
      )
      expect(mockUpdate).not.toHaveBeenCalled()
    })

    test('sends null for the optional fields left blank', async ({
      render,
      app
    }) => {
      renderCreate(render, app)

      pickOrganization('First Org')
      change('iaCode', 'IA-26NEW2')
      save()

      await waitFor(() => expect(mockCreate).toHaveBeenCalled())
      expect(mockCreate).toHaveBeenCalledWith(
        {
          organizationId: 3,
          iaCode: 'IA-26NEW2',
          title: null,
          projectLocation: null,
          projectDescription: null,
          agreementStartDate: null,
          agreementEndDate: null
        },
        expect.anything()
      )
    })

    test('shows the reason the API refused and stays open', async ({
      render,
      app
    }) => {
      mockCreate.mockImplementation((_payload, handlers) =>
        handlers.onError({
          response: {
            data: { detail: "Agreement code 'IA-26NEW3' is already in use." }
          }
        })
      )
      renderCreate(render, app)

      pickOrganization('First Org')
      change('iaCode', 'IA-26NEW3')
      save()

      expect(
        await screen.findByTestId('create-agreement-error')
      ).toHaveTextContent('already in use')
      expect(onSaved).not.toHaveBeenCalled()
    })

    test('falls back to a generic message when the API gives no detail', async ({
      render,
      app
    }) => {
      mockCreate.mockImplementation((_payload, handlers) =>
        handlers.onError({})
      )
      renderCreate(render, app)

      pickOrganization('First Org')
      change('iaCode', 'IA-26NEW4')
      save()

      expect(
        await screen.findByTestId('create-agreement-error')
      ).toHaveTextContent('initiativeAgreement:create.failed')
    })

    test('cancel leaves without creating', ({ render, app }) => {
      renderCreate(render, app)

      change('iaCode', 'IA-26NEW5')
      fireEvent.click(screen.getByTestId('cancel-agreement-edit'))

      expect(onCancel).toHaveBeenCalledTimes(1)
      expect(mockCreate).not.toHaveBeenCalled()
    })
  })
})
