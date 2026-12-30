import { test } from '@/tests/utils/fixtures'
import 'react'
import { afterEach, beforeEach, describe, expect, vi } from 'vite-plus/test'
import {
  act,
  cleanup,
  fireEvent,
  screen,
  waitFor
} from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { ApplicationInformationStep } from '@/views/CarbonIntensity/components/ApplicationInformationStep'
import {
  useCreateCIApplicationFacility,
  useGetCIApplicationFacilities
} from '@/hooks/useCIApplication'
import carbonIntensityEn from '@/assets/locales/en/carbonIntensity.json'
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

vi.mock('lodash', async (importOriginal) => {
  const actual = await importOriginal<typeof import('lodash')>()
  return {
    ...actual,
    debounce: <Args extends unknown[], Result>(
      fn: (...args: Args) => Result
    ) => {
      const wrapped = (...args: Args) => fn(...args)
      wrapped.cancel = vi.fn()
      return wrapped
    }
  }
})

const { createFacility, defaultFacilities } = vi.hoisted(() => ({
  createFacility: vi.fn(),
  defaultFacilities: [
    {
      fuelProductionFacilityId: 1,
      name: 'Test facility',
      city: '',
      provinceState: '',
      country: '',
      nameplateCapacity: null,
      nameplateCapacityUnit: '',
      contactName: '',
      contactEmail: '',
      documents: []
    },
    {
      fuelProductionFacilityId: 3,
      name: 'Filled facility',
      city: 'Mock City',
      provinceState: 'Mock Province',
      country: 'Mock Country',
      nameplateCapacity: 4200,
      nameplateCapacityUnit: 'kg',
      contactName: 'Pat Example',
      contactEmail: 'pat@example.com',
      documents: []
    }
  ]
}))

vi.mock('@/components/Documents/DocumentPreviewButton', () => ({
  __esModule: true,
  default: () => (
    <button type="button" data-test="document-preview-button">
      Preview document
    </button>
  )
}))

vi.mock('@/components/Documents/DocumentUploadDialog', () => ({
  default: ({
    open,
    close,
    parentID
  }: {
    open: boolean
    close: () => void
    parentID?: string | number
  }) =>
    open ? (
      <div data-test="facility-upload-dialog" data-parent-id={parentID}>
        <button type="button" onClick={close}>
          Close upload
        </button>
      </div>
    ) : null
}))

vi.mock('@/hooks/useCIApplication', () => ({
  useCreateCIApplicationFacility: vi.fn(() => ({
    mutate: createFacility,
    isPending: false
  })),
  useGetCIApplicationFacilities: vi.fn(() => ({
    data: defaultFacilities,
    isLoading: false,
    isError: false
  })),
  useCIFacilityLocationSearch: vi.fn(
    ({
      city,
      province,
      country
    }: { city?: string; province?: string; country?: string } = {}) => {
      if (city?.toLowerCase().includes('coquit')) {
        return { data: ['Coquitlam, British Columbia, Canada'] }
      }
      if (province?.toLowerCase().includes('alb')) {
        return { data: ['Alberta, Canada'] }
      }
      if (country?.toLowerCase().includes('can')) {
        return { data: ['Canada'] }
      }
      return { data: [] }
    }
  )
}))

const baseProps = {
  ciApplication: undefined,
  organization: {
    organizationId: 1,
    name: 'Fuel Producer Ltd.',
    addressLine: '697 Sarmiento, San Martin, Santa Fe, Argentina',
    email: 'Zimmerman@fuelproducerltd.ar',
    phone: '+54 9 11 1234-5678'
  },
  unitsOfMeasure: ['L', 'kg']
}

const selectUnit = async (
  user: ReturnType<typeof userEvent.setup>,
  unit = 'kg'
) => {
  await user.click(document.getElementById('facilityNameplateCapacityUnit')!)
  await user.click(await screen.findByRole('option', { name: unit }))
}

// New applications with existing org facilities start in select mode, so
// tests that work with the fields open the blank form via "Add new".
const openNewFacilityForm = () => {
  fireEvent.click(screen.getByTestId('ci-step1-add-facility'))
}

const selectFacility = async (
  user: ReturnType<typeof userEvent.setup>,
  name = 'Test facility'
) => {
  await user.click(document.getElementById('fuelProductionFacilityId')!)
  await user.click(await screen.findByRole('option', { name }))
}

const savedFacilityApplication = {
  ciApplicationId: 8,
  fuelProductionFacilityId: 1,
  fuelProductionFacility: {
    fuelProductionFacilityId: 1,
    name: 'Test facility',
    contactName: 'Pat Example',
    contactEmail: 'pat@example.com',
    documents: []
  },
  facilityCity: 'San Martin',
  facilityProvinceState: 'Santa Fe',
  facilityCountry: 'Argentina',
  facilityNameplateCapacity: 1500,
  facilityNameplateCapacityUnit: 'L',
  proposedFuelCodeEffectiveDate: '2026-06-01'
}

const fillContact = async (user: ReturnType<typeof userEvent.setup>) => {
  await user.type(
    document.getElementById('facilityContactName')!,
    'Pat Example'
  )
  await user.type(
    document.getElementById('facilityContactEmail')!,
    'pat@example.com'
  )
}

describe('ApplicationInformationStep', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    // 6:30 PM Pacific on May 15, when it is already May 16 in UTC
    vi.setSystemTime(new Date('2026-05-16T01:30:00Z'))
    createFacility.mockReset()
    vi.mocked(useCreateCIApplicationFacility, {
      partial: true
    }).mockReturnValue({
      mutate: createFacility,
      isPending: false
    })
    vi.mocked(useGetCIApplicationFacilities, { partial: true }).mockReturnValue(
      {
        data: defaultFacilities,
        isLoading: false,
        isError: false
      }
    )
  })
  afterEach(() => {
    cleanup()
    vi.useRealTimers()
  })

  test('preserves dirty form fields across document-only application refetches', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const application = {
      ciApplicationId: 99,
      facilityCity: 'Original city',
      facilityNameplateCapacity: 100,
      documents: []
    }
    const { rerender } = render(
      <ApplicationInformationStep {...baseProps} ciApplication={application} />,
      [query, theme, localization, router]
    )
    openNewFacilityForm()
    fireEvent.change(document.getElementById('facilityCity')!, {
      target: { value: 'Unsaved city' }
    })
    fireEvent.change(document.getElementById('facilityNameplateCapacity')!, {
      target: { value: '250' }
    })

    rerender(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={{
          ...application,
          documents: [
            {
              documentId: 7,
              fileName: 'uploaded.pdf',
              fileSize: 12,
              createDate: null
            }
          ]
        }}
      />
    )

    expect(document.getElementById('facilityCity')).toHaveValue('Unsaved city')
    expect(document.getElementById('facilityNameplateCapacity')).toHaveValue(
      '250'
    )

    rerender(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={{
          ...application,
          ciApplicationId: 100,
          facilityCity: 'Next city'
        }}
      />
    )
    // A different application resets the section to the default (select) mode.
    expect(screen.getByTestId('ci-step1-add-facility')).toBeInTheDocument()
    expect(document.getElementById('facilityCity')).toBeNull()
  })

  test('renders the organization summary block when provided', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(screen.getByText('Fuel Producer Ltd.')).toBeInTheDocument()
    expect(
      screen.getByText('697 Sarmiento, San Martin, Santa Fe, Argentina')
    ).toBeInTheDocument()
    expect(screen.getByText('Zimmerman@fuelproducerltd.ar')).toBeInTheDocument()
  })

  test('shows the organization confirmation note only for BCeID users', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const { unmount } = render(
      <ApplicationInformationStep {...baseProps} showOrgInfoConfirmation />,
      [query, theme, localization, router]
    )
    expect(
      screen.getByTestId('ci-step1-org-info-confirmation')
    ).toHaveTextContent('carbonIntensity:step1.orgInfoConfirmationPrefix')
    unmount()

    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(screen.queryByTestId('ci-step1-org-info-confirmation')).toBeNull()
  })

  test('renders all Step 1 form fields', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    openNewFacilityForm()
    expect(document.getElementById('facilityName')).toBeInTheDocument()
    expect(document.getElementById('facilityCity')).toBeInTheDocument()
    expect(document.getElementById('facilityProvinceState')).toBeInTheDocument()
    expect(document.getElementById('facilityCountry')).toBeInTheDocument()
    expect(
      document.getElementById('facilityNameplateCapacity')
    ).toBeInTheDocument()
    expect(
      document.getElementById('facilityNameplateCapacityUnit')
    ).toBeInTheDocument()
    expect(document.getElementById('facilityContactName')).toBeInTheDocument()
    expect(document.getElementById('facilityContactEmail')).toBeInTheDocument()
    expect(
      document.getElementById('proposedFuelCodeEffectiveDate')
    ).toBeInTheDocument()
    expect(
      screen.getByTestId('ci-step1-process-flow-upload')
    ).toBeInTheDocument()
    expect(document.getElementById('facilityName')).toBeRequired()
    expect(document.getElementById('facilityCity')).toBeRequired()
    expect(document.getElementById('facilityProvinceState')).toBeRequired()
    expect(document.getElementById('facilityCountry')).toBeRequired()
    expect(document.getElementById('facilityContactName')).toBeRequired()
    expect(document.getElementById('facilityContactEmail')).toBeRequired()
  })

  test('renders the Save & proceed button and no Delete button on add', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(screen.getByTestId('ci-step1-save-btn')).toBeInTheDocument()
    expect(screen.queryByTestId('ci-step1-delete-btn')).not.toBeInTheDocument()
  })

  test('renders the Delete button when editing an existing application AND onDelete is wired', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={{ ciApplicationId: 5, facilityCountry: 'Argentina' }}
        onDelete={vi.fn()}
      />,
      [query, theme, localization, router]
    )
    expect(screen.getByTestId('ci-step1-delete-btn')).toBeInTheDocument()
  })

  test('starts in select mode when the organization has facilities', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(
      document.getElementById('fuelProductionFacilityId')
    ).toBeInTheDocument()
    expect(screen.getByTestId('ci-step1-add-facility')).toBeInTheDocument()
    expect(document.getElementById('facilityName')).toBeNull()
    expect(screen.queryByTestId('ci-step1-facility-summary')).toBeNull()
  })

  test('starts in the blank form when the organization has no facilities', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    vi.mocked(useGetCIApplicationFacilities, { partial: true }).mockReturnValue(
      {
        data: [],
        isLoading: false,
        isError: false
      }
    )
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(document.getElementById('fuelProductionFacilityId')).toBeNull()
    expect(document.getElementById('facilityName')).toBeInTheDocument()
  })

  test('selecting a complete facility stays in select mode and saves its id', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} onSave={onSave} />, [
      query,
      theme,
      localization,
      router
    ])

    await selectFacility(user, 'Filled facility — Mock City')

    expect(document.getElementById('facilityName')).toBeNull()
    expect(screen.queryByTestId('ci-step1-facility-summary')).toBeNull()
    expect(
      document.getElementById('fuelProductionFacilityId')
    ).toHaveTextContent('Filled facility')

    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

    await waitFor(() => expect(onSave).toHaveBeenCalled())
    expect(onSave.mock.calls[0][0]).toMatchObject({
      fuelProductionFacilityId: 3,
      facilityName: 'Filled facility',
      facilityCity: 'Mock City',
      facilityNameplateCapacity: 4200,
      facilityNameplateCapacityUnit: 'kg',
      facilityContactName: 'Pat Example',
      facilityContactEmail: 'pat@example.com'
    })
  })

  test('selecting an incomplete facility opens the pre-filled form', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])

    await selectFacility(user, 'Test facility')

    await waitFor(() =>
      expect(document.getElementById('facilityName')).toBeInTheDocument()
    )
    expect(
      document.querySelector<HTMLInputElement>('#facilityName')!.value
    ).toBe('Test facility')
    expect(
      document.querySelector<HTMLInputElement>('#facilityCity')!.value
    ).toBe('')
    expect(screen.getByTestId('ci-step1-process-flow-upload')).toBeEnabled()
  })

  test('saved facility can be changed to another existing facility', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const user = userEvent.setup()
    const onSave = vi.fn()
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={savedFacilityApplication}
        onSave={onSave}
      />,
      [query, theme, localization, router]
    )

    await user.click(screen.getByTestId('ci-step1-change-facility'))
    await selectFacility(user, 'Filled facility — Mock City')
    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

    await waitFor(() => expect(onSave).toHaveBeenCalled())
    expect(onSave.mock.calls[0][0]).toMatchObject({
      fuelProductionFacilityId: 3,
      facilityName: 'Filled facility',
      facilityCity: 'Mock City'
    })
  })

  test('canceling a changed facility selection restores the saved facility', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const user = userEvent.setup()
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={savedFacilityApplication}
      />,
      [query, theme, localization, router]
    )

    await user.click(screen.getByTestId('ci-step1-change-facility'))
    await selectFacility(user, 'Filled facility — Mock City')
    await user.click(screen.getByTestId('ci-step1-cancel-facility-selection'))
    expect(screen.getByTestId('ci-step1-facility-summary')).toHaveTextContent(
      'San Martin, Santa Fe, Argentina'
    )
  })

  test('incomplete facility form can return to the facility selector', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])

    await selectFacility(user, 'Test facility')
    await user.click(screen.getByTestId('ci-step1-back-to-facility-selection'))
    expect(
      document.getElementById('fuelProductionFacilityId')
    ).toBeInTheDocument()
  })

  test('saving in select mode without a selection shows a facility error', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    render(<ApplicationInformationStep {...baseProps} onSave={onSave} />, [
      query,
      theme,
      localization,
      router
    ])

    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

    await waitFor(() =>
      expect(
        screen.getByText('carbonIntensity:step1.validation.facilityRequired')
      ).toBeInTheDocument()
    )
    expect(onSave).not.toHaveBeenCalled()
    expect(document.getElementById('facilityName')).toBeNull()
  })

  test('shows the saved facility as a summary with edit pencils and no upload button', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={savedFacilityApplication}
      />,
      [query, theme, localization, router]
    )

    const summary = screen.getByTestId('ci-step1-facility-summary')
    expect(summary).toHaveTextContent('Test facility')
    expect(summary).toHaveTextContent('San Martin, Santa Fe, Argentina')
    expect(summary).toHaveTextContent('1,500 L')
    expect(summary).toHaveTextContent('Pat Example')
    expect(summary).toHaveTextContent('pat@example.com')
    expect(screen.getByTestId('ci-step1-edit-facility')).toBeInTheDocument()
    expect(screen.getByTestId('ci-step1-add-facility')).toBeInTheDocument()
    expect(
      screen.queryByText('carbonIntensity:step1.processFlowDiagram')
    ).toBeNull()
    expect(document.getElementById('facilityCity')).toBeNull()
  })

  test('"Add new fuel production facility" clears the saved facility and opens a blank form', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const user = userEvent.setup()
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={savedFacilityApplication}
      />,
      [query, theme, localization, router]
    )

    await user.click(screen.getByTestId('ci-step1-add-facility'))

    await waitFor(() =>
      expect(
        document.querySelector<HTMLInputElement>('#facilityName')!.value
      ).toBe('')
    )
    expect(
      document.querySelector<HTMLInputElement>('#facilityCity')!.value
    ).toBe('')
    expect(
      document.querySelector<HTMLInputElement>('#facilityContactName')!.value
    ).toBe('')
    expect(screen.queryByTestId('ci-step1-facility-summary')).toBeNull()
  })

  test('returns to the summary after a successful save even if nothing changed', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn(async () => true)
    const user = userEvent.setup()
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={savedFacilityApplication}
        onSave={onSave}
      />,
      [query, theme, localization, router]
    )

    await user.click(screen.getByTestId('ci-step1-edit-facility'))
    await waitFor(() =>
      expect(document.getElementById('facilityName')).toBeInTheDocument()
    )

    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

    await waitFor(() => expect(onSave).toHaveBeenCalled())
    await waitFor(() =>
      expect(
        screen.getByTestId('ci-step1-facility-summary')
      ).toBeInTheDocument()
    )
    expect(document.getElementById('facilityName')).toBeNull()
  })

  test('stays in the form when the save fails', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn(async () => false)
    const user = userEvent.setup()
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={savedFacilityApplication}
        onSave={onSave}
      />,
      [query, theme, localization, router]
    )

    await user.click(screen.getByTestId('ci-step1-edit-facility'))
    await waitFor(() =>
      expect(document.getElementById('facilityName')).toBeInTheDocument()
    )

    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

    await waitFor(() => expect(onSave).toHaveBeenCalled())
    expect(document.getElementById('facilityName')).toBeInTheDocument()
    expect(screen.queryByTestId('ci-step1-facility-summary')).toBeNull()
  })

  describe('uploaded process flow diagram placement', () => {
    const withDocument = {
      ...savedFacilityApplication,
      fuelProductionFacility: {
        ...savedFacilityApplication.fuelProductionFacility,
        documents: [
          {
            documentId: 7,
            fileName: 'process-flow.pdf',
            fileSize: 12,
            createDate: null
          }
        ]
      }
    }
    const isBefore = (a: Node, b: Node) =>
      Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)

    test('summary lists the file directly above the Add new button with a replace pencil', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(
        <ApplicationInformationStep
          {...baseProps}
          ciApplication={withDocument}
        />,
        [query, theme, localization, router]
      )

      const docs = screen.getByTestId('ci-step1-facility-documents')
      expect(docs).toHaveTextContent('process-flow.pdf')
      expect(
        screen.getByTestId('ci-step1-process-flow-replace')
      ).toBeInTheDocument()
      const summary = screen.getByTestId('ci-step1-facility-summary')
      const addNew = screen.getByTestId('ci-step1-add-facility')
      expect(isBefore(summary, docs)).toBe(true)
      expect(isBefore(docs, addNew)).toBe(true)
    })

    test('form shows the file directly above the Upload button without a replace pencil', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      const user = userEvent.setup()
      render(
        <ApplicationInformationStep
          {...baseProps}
          ciApplication={withDocument}
        />,
        [query, theme, localization, router]
      )
      await user.click(screen.getByTestId('ci-step1-edit-facility'))

      const docs = await screen.findByTestId('ci-step1-facility-documents')
      const upload = screen.getByTestId('ci-step1-process-flow-upload')
      expect(docs).toHaveTextContent('process-flow.pdf')
      expect(screen.queryByTestId('ci-step1-process-flow-replace')).toBeNull()
      expect(isBefore(docs, upload)).toBe(true)
      expect(
        isBefore(document.getElementById('facilityContactEmail')!, docs)
      ).toBe(true)
    })
  })

  test('typing a new facility name saves without an existing facility id', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} onSave={onSave} />, [
      query,
      theme,
      localization,
      router
    ])
    openNewFacilityForm()

    await user.type(
      document.getElementById('facilityName')!,
      'New production facility'
    )
    await user.type(document.getElementById('facilityCity')!, 'New Town')
    await user.type(
      document.getElementById('facilityProvinceState')!,
      'New Province'
    )
    await user.type(document.getElementById('facilityCountry')!, 'New Country')
    await user.type(
      document.getElementById('facilityNameplateCapacity')!,
      '2000'
    )
    await selectUnit(user, 'L')
    await fillContact(user)

    expect(screen.getByTestId('ci-step1-process-flow-upload')).toBeEnabled()

    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

    await waitFor(() => expect(onSave).toHaveBeenCalled())
    expect(onSave.mock.calls[0][0]).toMatchObject({
      fuelProductionFacilityId: null,
      facilityName: 'New production facility',
      facilityCity: 'New Town',
      facilityProvinceState: 'New Province',
      facilityCountry: 'New Country',
      facilityNameplateCapacity: 2000,
      facilityNameplateCapacityUnit: 'L',
      facilityContactName: 'Pat Example',
      facilityContactEmail: 'pat@example.com'
    })
  }, 15000)

  test('creates a new facility on Upload without proceeding and reuses it on save', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    render(<ApplicationInformationStep {...baseProps} onSave={onSave} />, [
      query,
      theme,
      localization,
      router
    ])
    openNewFacilityForm()
    const facility = defaultFacilities[1]
    for (const [field, value] of Object.entries({
      facilityName: facility.name,
      facilityCity: facility.city,
      facilityProvinceState: facility.provinceState,
      facilityCountry: facility.country,
      facilityNameplateCapacity: facility.nameplateCapacity,
      facilityContactName: facility.contactName,
      facilityContactEmail: facility.contactEmail
    })) {
      fireEvent.change(document.getElementById(field)!, {
        target: { value: String(value) }
      })
    }
    await selectUnit(userEvent.setup())
    createFacility.mockImplementation((_payload, { onSuccess }) =>
      onSuccess({ ...facility, fuelProductionFacilityId: 99 })
    )

    fireEvent.click(screen.getByTestId('ci-step1-process-flow-upload'))
    await waitFor(() =>
      expect(screen.getByTestId('facility-upload-dialog')).toHaveAttribute(
        'data-parent-id',
        '99'
      )
    )
    expect(createFacility.mock.calls[0][0]).toEqual({
      name: facility.name,
      city: facility.city,
      provinceState: facility.provinceState,
      country: facility.country,
      nameplateCapacity: facility.nameplateCapacity,
      nameplateCapacityUnit: facility.nameplateCapacityUnit,
      contactName: facility.contactName,
      contactEmail: facility.contactEmail
    })
    expect(onSave).not.toHaveBeenCalled()
    expect(document.getElementById('facilityName')).toHaveValue(facility.name)

    fireEvent.click(screen.getByText('Close upload'))
    fireEvent.click(screen.getByTestId('ci-step1-process-flow-upload'))
    expect(createFacility).toHaveBeenCalledTimes(1)
    expect(screen.getByTestId('facility-upload-dialog')).toBeInTheDocument()
    fireEvent.click(screen.getByText('Close upload'))
    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))
    await waitFor(() => expect(onSave).toHaveBeenCalled())
    expect(onSave.mock.calls[0][0].fuelProductionFacilityId).toBe(99)
  })

  test('validates new facility details before opening Upload', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    openNewFacilityForm()
    fireEvent.click(screen.getByTestId('ci-step1-process-flow-upload'))
    await screen.findByText(
      'carbonIntensity:step1.validation.facilityNameRequired'
    )
    expect(createFacility).not.toHaveBeenCalled()
    expect(
      screen.queryByTestId('facility-upload-dialog')
    ).not.toBeInTheDocument()
  })

  test('shows a creation error and allows retry without losing new facility details', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    vi.mocked(useGetCIApplicationFacilities, { partial: true }).mockReturnValue(
      {
        data: [],
        isLoading: false
      }
    )
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={{
          ...savedFacilityApplication,
          fuelProductionFacilityId: null,
          fuelProductionFacility: null,
          facilityName: 'New facility',
          facilityContactName: 'Pat Example',
          facilityContactEmail: 'pat@example.com'
        }}
      />,
      [query, theme, localization, router]
    )
    createFacility.mockImplementationOnce((_payload, { onError }) =>
      onError(new Error('Creation failed'))
    )
    fireEvent.click(screen.getByTestId('ci-step1-process-flow-upload'))
    await screen.findByText('carbonIntensity:step1.facilityUploadFailed')
    expect(
      screen.queryByTestId('facility-upload-dialog')
    ).not.toBeInTheDocument()
    expect(document.getElementById('facilityName')).toHaveValue('New facility')
    expect(screen.getByTestId('ci-step1-process-flow-upload')).toBeEnabled()

    createFacility.mockImplementationOnce((_payload, { onSuccess }) =>
      onSuccess({ fuelProductionFacilityId: 99 })
    )
    fireEvent.click(screen.getByTestId('ci-step1-process-flow-upload'))
    await screen.findByTestId('facility-upload-dialog')
    expect(createFacility).toHaveBeenCalledTimes(2)
    expect(
      screen.queryByText('carbonIntensity:step1.facilityUploadFailed')
    ).not.toBeInTheDocument()
  })

  test('uploads to an existing facility without creating another', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={savedFacilityApplication}
      />,
      [query, theme, localization, router]
    )
    fireEvent.click(screen.getByTestId('ci-step1-edit-facility'))
    fireEvent.click(screen.getByTestId('ci-step1-process-flow-upload'))
    expect(screen.getByTestId('facility-upload-dialog')).toHaveAttribute(
      'data-parent-id',
      '1'
    )
    expect(createFacility).not.toHaveBeenCalled()
  })

  test('keeps the new facility form open when the facility list refreshes', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    vi.mocked(useGetCIApplicationFacilities, { partial: true }).mockReturnValue(
      {
        data: [],
        isLoading: false
      }
    )
    const application = {
      ...savedFacilityApplication,
      fuelProductionFacilityId: null,
      fuelProductionFacility: null,
      facilityName: 'New facility',
      facilityContactName: 'Pat Example',
      facilityContactEmail: 'pat@example.com'
    }
    const { rerender } = render(
      <ApplicationInformationStep {...baseProps} ciApplication={application} />,
      [query, theme, localization, router]
    )
    createFacility.mockImplementationOnce((_payload, { onSuccess }) =>
      onSuccess({ fuelProductionFacilityId: 99 })
    )
    fireEvent.click(screen.getByTestId('ci-step1-process-flow-upload'))
    await screen.findByTestId('facility-upload-dialog')
    vi.mocked(useGetCIApplicationFacilities, { partial: true }).mockReturnValue(
      {
        data: [{ ...defaultFacilities[1], fuelProductionFacilityId: 99 }],
        isLoading: false
      }
    )
    rerender(
      <ApplicationInformationStep {...baseProps} ciApplication={application} />
    )
    expect(document.getElementById('facilityName')).toHaveValue('New facility')
    expect(screen.getByTestId('facility-upload-dialog')).toHaveAttribute(
      'data-parent-id',
      '99'
    )
  })

  test('disables Upload and Save while creating a facility', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    vi.mocked(useCreateCIApplicationFacility, {
      partial: true
    }).mockReturnValue({
      mutate: createFacility,
      isPending: true
    })
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    openNewFacilityForm()
    expect(screen.getByTestId('ci-step1-process-flow-upload')).toBeDisabled()
    expect(screen.getByTestId('ci-step1-save-btn')).toBeDisabled()
  })

  test('blocks submission when required fields are missing', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} onSave={onSave} />, [
      query,
      theme,
      localization,
      router
    ])

    await selectFacility(user)
    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

    await waitFor(() => {
      expect(
        screen.getByText('carbonIntensity:step1.validation.countryRequired')
      ).toBeInTheDocument()
    })
    expect(onSave).not.toHaveBeenCalled()
  })

  test('blocks submission when city or province/state are missing', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} onSave={onSave} />, [
      query,
      theme,
      localization,
      router
    ])

    await selectFacility(user)
    await user.click(document.getElementById('facilityCountry')!)
    await user.type(document.getElementById('facilityCountry')!, 'Canada')
    await user.type(
      document.getElementById('facilityNameplateCapacity')!,
      '2500'
    )
    await selectUnit(user)

    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

    await waitFor(() => {
      expect(
        screen.getByText('carbonIntensity:step1.validation.cityRequired')
      ).toBeInTheDocument()
      expect(
        screen.getByText(
          'carbonIntensity:step1.validation.provinceStateRequired'
        )
      ).toBeInTheDocument()
    })
    expect(onSave).not.toHaveBeenCalled()
  })

  test('rejects non-positive capacity values', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} onSave={onSave} />, [
      query,
      theme,
      localization,
      router
    ])

    await selectFacility(user)
    await user.click(document.getElementById('facilityCountry')!)
    await user.type(document.getElementById('facilityCountry')!, 'Argentina')
    const capacity = document.getElementById('facilityNameplateCapacity')!
    await user.clear(capacity)
    await user.type(capacity, '0')

    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

    await waitFor(() => {
      expect(
        screen.getByText('carbonIntensity:step1.validation.capacityPositive')
      ).toBeInTheDocument()
    })
    expect(onSave).not.toHaveBeenCalled()
  })

  test('calls onSave with normalized payload when the form is valid', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} onSave={onSave} />, [
      query,
      theme,
      localization,
      router
    ])

    await selectFacility(user)
    await user.click(document.getElementById('facilityCity')!)
    await user.type(document.getElementById('facilityCity')!, 'Vancouver')
    await user.click(document.getElementById('facilityProvinceState')!)
    await user.type(document.getElementById('facilityProvinceState')!, 'BC')
    await user.click(document.getElementById('facilityCountry')!)
    await user.type(document.getElementById('facilityCountry')!, 'Canada')
    await user.type(
      document.getElementById('facilityNameplateCapacity')!,
      '2500'
    )
    await selectUnit(user)
    await fillContact(user)

    fireEvent.change(
      document.getElementById('proposedFuelCodeEffectiveDate')!,
      {
        target: { value: '2026-09-01' }
      }
    )

    fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

    await waitFor(() => expect(onSave).toHaveBeenCalled())
    const payload = onSave.mock.calls[0][0]
    expect(payload).toMatchObject({
      fuelProductionFacilityId: 1,
      facilityName: 'Test facility',
      facilityCity: 'Vancouver',
      facilityProvinceState: 'BC',
      facilityCountry: 'Canada',
      facilityNameplateCapacity: 2500,
      facilityNameplateCapacityUnit: 'kg',
      facilityContactName: 'Pat Example',
      facilityContactEmail: 'pat@example.com',
      proposedFuelCodeEffectiveDate: '2026-09-01'
    })
  })

  test('shows API suggestions and auto-populates on select', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    openNewFacilityForm()

    await user.click(document.getElementById('facilityCity')!)
    await user.type(document.getElementById('facilityCity')!, 'coquit')

    const option = await screen.findByRole('option', {
      name: 'Coquitlam, British Columbia, Canada'
    })
    await user.click(option)

    await waitFor(() => {
      expect(
        document.querySelector<HTMLInputElement>('#facilityCity')!.value
      ).toBe('Coquitlam')
      expect(
        document.querySelector<HTMLInputElement>('#facilityProvinceState')!
          .value
      ).toBe('British Columbia')
      expect(
        document.querySelector<HTMLInputElement>('#facilityCountry')!.value
      ).toBe('Canada')
    })
  })

  test('province autocomplete works without entering city first', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    openNewFacilityForm()

    await user.click(document.getElementById('facilityProvinceState')!)
    await user.type(document.getElementById('facilityProvinceState')!, 'alb')

    const option = await screen.findByRole('option', {
      name: 'Alberta, Canada'
    })
    await user.click(option)

    await waitFor(() => {
      expect(
        document.querySelector<HTMLInputElement>('#facilityCity')!.value
      ).toBe('')
      expect(
        document.querySelector<HTMLInputElement>('#facilityProvinceState')!
          .value
      ).toBe('Alberta')
      expect(
        document.querySelector<HTMLInputElement>('#facilityCountry')!.value
      ).toBe('Canada')
    })
  })

  test('country autocomplete works without entering city first', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const user = userEvent.setup()
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    openNewFacilityForm()

    await user.click(document.getElementById('facilityCountry')!)
    await user.type(document.getElementById('facilityCountry')!, 'can')

    const option = await screen.findByRole('option', { name: 'Canada' })
    await user.click(option)

    await waitFor(() => {
      expect(
        document.querySelector<HTMLInputElement>('#facilityCity')!.value
      ).toBe('')
      expect(
        document.querySelector<HTMLInputElement>('#facilityProvinceState')!
          .value
      ).toBe('')
      expect(
        document.querySelector<HTMLInputElement>('#facilityCountry')!.value
      ).toBe('Canada')
    })
  })

  test('disables browser autofill attributes on location fields', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<ApplicationInformationStep {...baseProps} />, [
      query,
      theme,
      localization,
      router
    ])
    openNewFacilityForm()
    expect(document.getElementById('facilityCity')).toHaveAttribute(
      'autocomplete',
      'lcfs-no-autofill-facilityCity'
    )
    expect(document.getElementById('facilityProvinceState')).toHaveAttribute(
      'autocomplete',
      'lcfs-no-autofill-facilityProvinceState'
    )
    expect(document.getElementById('facilityCountry')).toHaveAttribute(
      'autocomplete',
      'lcfs-no-autofill-facilityCountry'
    )
  })

  test('pre-populates fields from an existing application', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const application = {
      ...savedFacilityApplication,
      fuelProductionFacility: {
        ...savedFacilityApplication.fuelProductionFacility,
        city: 'Embedded City',
        provinceState: 'Embedded province',
        country: 'Embedded country',
        nameplateCapacity: 999,
        nameplateCapacityUnit: 'kg'
      }
    }
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={application}
        onDelete={vi.fn()}
      />,
      [query, theme, localization, router]
    )

    const summary = screen.getByTestId('ci-step1-facility-summary')
    expect(summary).toHaveTextContent('Test facility')
    expect(summary).toHaveTextContent(
      'Embedded City, Embedded province, Embedded country'
    )
    expect(summary).toHaveTextContent('999 kg')
    expect(summary).toHaveTextContent('pat@example.com')
    expect(
      document.querySelector<HTMLInputElement>(
        '#proposedFuelCodeEffectiveDate'
      )!.value
    ).toBe('2026-06-01')

    fireEvent.click(screen.getByTestId('ci-step1-edit-facility'))

    expect(
      document.querySelector<HTMLInputElement>('#facilityName')!.value
    ).toBe('Test facility')
    expect(
      document.querySelector<HTMLInputElement>('#facilityCity')!.value
    ).toBe('Embedded City')
    expect(
      document.querySelector<HTMLInputElement>('#facilityProvinceState')!.value
    ).toBe('Embedded province')
    expect(
      document.querySelector<HTMLInputElement>('#facilityCountry')!.value
    ).toBe('Embedded country')
    expect(
      document.querySelector<HTMLInputElement>('#facilityNameplateCapacity')!
        .value
    ).toBe('999')
    expect(
      document.querySelector<HTMLInputElement>('#facilityContactName')!.value
    ).toBe('Pat Example')
  })

  test('read-only viewers see the facility summary without edit, select or add controls', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={savedFacilityApplication}
        readOnly
      />,
      [query, theme, localization, router]
    )
    const summary = screen.getByTestId('ci-step1-facility-summary')
    expect(summary).toHaveTextContent('Test facility')
    expect(summary).toHaveTextContent('San Martin, Santa Fe, Argentina')
    expect(summary).toHaveTextContent('1,500 L')
    expect(screen.queryByTestId('ci-step1-edit-facility')).toBeNull()
    expect(screen.queryByTestId('ci-step1-add-facility')).toBeNull()
    expect(document.getElementById('fuelProductionFacilityId')).toBeNull()
    expect(document.getElementById('facilityName')).toBeNull()
    expect(screen.queryByTestId('ci-step1-org-info-confirmation')).toBeNull()
  })

  test('read-only view shows legacy facility columns even without a linked facility', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={{
          ciApplicationId: 3,
          facilityCity: 'Victoria',
          facilityProvinceState: 'British Columbia',
          facilityCountry: 'Canada',
          facilityNameplateCapacity: 100000,
          facilityNameplateCapacityUnit: 'L'
        }}
        readOnly
      />,
      [query, theme, localization, router]
    )
    const summary = screen.getByTestId('ci-step1-facility-summary')
    expect(summary).toHaveTextContent('Victoria, British Columbia, Canada')
    expect(summary).toHaveTextContent('100,000 L')
    expect(document.getElementById('facilityName')).toBeNull()
  })

  test('read-only view explains when no facility information exists', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationInformationStep
        {...baseProps}
        ciApplication={{ ciApplicationId: 3 }}
        readOnly
      />,
      [query, theme, localization, router]
    )
    expect(screen.getByTestId('ci-step1-facility-summary')).toHaveTextContent(
      'carbonIntensity:step1.noFacilityOnFile'
    )
  })

  test('disables the save button when readOnly is true', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<ApplicationInformationStep {...baseProps} readOnly />, [
      query,
      theme,
      localization,
      router
    ])
    expect(screen.getByTestId('ci-step1-save-btn')).toBeDisabled()
  })

  test('disables the save button while isSaving is true', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<ApplicationInformationStep {...baseProps} isSaving />, [
      query,
      theme,
      localization,
      router
    ])
    expect(screen.getByTestId('ci-step1-save-btn')).toBeDisabled()
  })

  describe('proposed effective date validation (#5792)', () => {
    const pastDateError = 'carbonIntensity:step1.validation.effectiveDatePast'
    const dateInput = () =>
      document.getElementById('proposedFuelCodeEffectiveDate')!

    test('shows an error on the field and does not save a typed past date', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      const onSave = vi.fn(async () => true)
      render(
        <ApplicationInformationStep
          {...baseProps}
          ciApplication={savedFacilityApplication}
          onSave={onSave}
        />,
        [query, theme, localization, router]
      )

      fireEvent.change(dateInput(), { target: { value: '2026-05-14' } })
      fireEvent.click(screen.getByTestId('ci-step1-save-btn'))

      expect(await screen.findByText(pastDateError)).toBeInTheDocument()
      expect(dateInput()).toHaveAccessibleDescription(pastDateError)
      expect(onSave).not.toHaveBeenCalled()
      // The facility has no error, so it is not opened for editing.
      expect(
        screen.getByTestId('ci-step1-facility-summary')
      ).toBeInTheDocument()
    })

    test('does not re-save a draft whose date has passed', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      const onSave = vi.fn(async () => true)
      render(
        <ApplicationInformationStep
          {...baseProps}
          ciApplication={{
            ...savedFacilityApplication,
            proposedFuelCodeEffectiveDate: '2026-05-01'
          }}
          onSave={onSave}
        />,
        [query, theme, localization, router]
      )

      fireEvent.click(screen.getByTestId('ci-step1-save-btn'))
      expect(await screen.findByText(pastDateError)).toBeInTheDocument()
      expect(onSave).not.toHaveBeenCalled()

      // The error moved focus to the date. fireEvent.change only sets a whole
      // date on a picker that is not focused.
      act(() => dateInput().blur())
      fireEvent.change(dateInput(), { target: { value: '2026-05-15' } })
      fireEvent.click(screen.getByTestId('ci-step1-save-btn'))
      await waitFor(() => expect(onSave).toHaveBeenCalled())
      expect(screen.queryByText(pastDateError)).not.toBeInTheDocument()
    })

    for (const [name, value] of [
      ["today's Pacific date", '2026-05-15'],
      ['a blank date', null]
    ] as const) {
      test(`saves ${name}`, async ({
        render,
        query,
        theme,
        localization,
        router
      }) => {
        const onSave = vi.fn(async () => true)
        render(
          <ApplicationInformationStep
            {...baseProps}
            ciApplication={{
              ...savedFacilityApplication,
              proposedFuelCodeEffectiveDate: value
            }}
            onSave={onSave}
          />,
          [query, theme, localization, router]
        )

        fireEvent.click(screen.getByTestId('ci-step1-save-btn'))
        await waitFor(() =>
          expect(onSave).toHaveBeenCalledWith(
            expect.objectContaining({ proposedFuelCodeEffectiveDate: value })
          )
        )
      })
    }

    test('does not hold up a facility document upload', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      vi.mocked(useGetCIApplicationFacilities, {
        partial: true
      }).mockReturnValue({ data: [], isLoading: false })
      createFacility.mockImplementationOnce((_payload, { onSuccess }) =>
        onSuccess({ fuelProductionFacilityId: 99 })
      )
      render(
        <ApplicationInformationStep
          {...baseProps}
          ciApplication={{
            ...savedFacilityApplication,
            fuelProductionFacilityId: null,
            fuelProductionFacility: null,
            facilityName: 'New facility',
            facilityContactName: 'Pat Example',
            facilityContactEmail: 'pat@example.com',
            proposedFuelCodeEffectiveDate: '2026-05-01'
          }}
        />,
        [query, theme, localization, router]
      )

      fireEvent.click(screen.getByTestId('ci-step1-process-flow-upload'))
      await screen.findByTestId('facility-upload-dialog')
      expect(createFacility).toHaveBeenCalledTimes(1)
    })
  })

  describe('proposed effective date notice (#5225)', () => {
    it('uses the approved wording for the proposed effective date field', () => {
      expect(
        `${carbonIntensityEn.step1.proposedFuelCodeEffective} ${carbonIntensityEn.step1.proposedFuelCodeEffectiveHelp}`
      ).toBe(
        'Proposed fuel code effective date (optional). The effective date cannot be earlier than the application date. If left blank, the date the Ministry receives the application will be used.'
      )
    })

    test('shows the notice above the effective date field and links it to the input', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(
        <ApplicationInformationStep {...baseProps} showEffectiveDateNotice />,
        [query, theme, localization, router]
      )

      const notice = screen.getByRole('note')
      expect(notice).toHaveTextContent(
        'carbonIntensity:step1.proposedFuelCodeEffectiveNotice'
      )
      const input = document.getElementById('proposedFuelCodeEffectiveDate')
      expect(
        notice.compareDocumentPosition(input!) &
          Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy()
      expect(input).toHaveAttribute('aria-describedby', notice.id)
      expect(input).toHaveAccessibleDescription(
        'carbonIntensity:step1.proposedFuelCodeEffectiveNotice'
      )
    })

    test('keeps the notice visible when the step is read-only', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(
        <ApplicationInformationStep
          {...baseProps}
          showEffectiveDateNotice
          readOnly
        />,
        [query, theme, localization, router]
      )
      expect(screen.getByRole('note')).toBeInTheDocument()
    })

    test('hides the notice unless requested', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(<ApplicationInformationStep {...baseProps} />, [
        query,
        theme,
        localization,
        router
      ])
      expect(screen.queryByRole('note')).not.toBeInTheDocument()
      expect(
        document.getElementById('proposedFuelCodeEffectiveDate')
      ).not.toHaveAttribute('aria-describedby')
    })

    it('uses the approved wording', () => {
      expect(carbonIntensityEn.step1.proposedFuelCodeEffectiveNotice).toBe(
        'Effective dates more than six months after the application date require additional supporting information to confirm that the information provided remains accurate and applicable at the requested effective date.'
      )
    })
  })
})
