import { test } from '@/tests/utils/fixtures'
import 'react'
import type { TestFixtures } from '@/tests/utils/fixtures'
import { afterEach, beforeEach, describe, expect, vi } from 'vite-plus/test'
import { cleanup, fireEvent, screen, waitFor } from '@testing-library/react'

import { ProposedFuelPathwaysStep } from '@/views/CarbonIntensity/components/ProposedFuelPathwaysStep'
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

// BCGridEditor pulls in AG Grid which is heavy and not relevant to this
// component's contract. Stub it out so we can drive its callbacks
// directly from the test.
interface StubRow {
  id?: string | number
  pathwayId?: number
  feedstock?: string
}
interface GridStubProps {
  rowData?: StubRow[]
  gridRef?: {
    current: {
      api: {
        forEachNode: (callback: (node: { data: StubRow }) => void) => void
        applyTransaction: ReturnType<typeof vi.fn>
        refreshCells: ReturnType<typeof vi.fn>
      }
    } | null
  }
  onAction: (
    action: string,
    params: { data: StubRow; node: { rowIndex: number } }
  ) => void
}
const gridProps = vi.fn<(props: GridStubProps) => void>()
vi.mock('@/components/BCDataGrid/BCGridEditor', () => ({
  BCGridEditor: (props: GridStubProps) => {
    gridProps(props)
    if (props.gridRef) {
      props.gridRef.current = {
        api: {
          forEachNode: (cb) =>
            (props.rowData || []).forEach((data) => cb({ data })),
          applyTransaction: vi.fn(),
          refreshCells: vi.fn()
        }
      }
    }
    return (
      <div data-test="grid-stub">
        {(props.rowData || []).map((data) => (
          <button
            key={data.id}
            type="button"
            data-test={`stub-delete-${data.pathwayId}`}
            onClick={() =>
              props.onAction('delete', { data, node: { rowIndex: 0 } })
            }
          >
            delete
          </button>
        ))}
      </div>
    )
  }
}))

const optionsData = {
  pathwayApplicationTypes: [
    { pathwayApplicationTypeId: 1, type: 'New' },
    { pathwayApplicationTypeId: 2, type: 'Renewal' }
  ],
  pathwayFuelCodeTypes: [
    { pathwayFuelCodeTypeId: 1, type: '1-year provisional' },
    { pathwayFuelCodeTypeId: 2, type: '3-year' }
  ],
  fuelTypes: [{ fuelTypeId: 1, fuelType: 'Biodiesel' }],
  transportModes: ['Truck', 'Rail'],
  fuelCodes: [
    {
      fuelCodeId: 42,
      fuelCode: 'C-BCLCF100.4',
      carbonIntensity: 23.23,
      fuelTypeId: 1,
      fuelType: 'Biodiesel',
      feedstock: 'Corn',
      feedstockLocation: 'Ontario'
    }
  ]
}

const baseCi = {
  ciApplicationId: 99,
  pathways: [],
  pathwayDescription: ''
}

describe('ProposedFuelPathwaysStep', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })
  afterEach(cleanup)

  test('keeps unsaved grid rows and description on document-only refetches', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const application = {
      ...baseCi,
      pathways: [{ pathwayId: 1, feedstock: 'Original feedstock' }],
      pathwayDescription: 'Saved description'
    }
    const { rerender } = render(
      <ProposedFuelPathwaysStep
        ciApplication={application}
        optionsData={optionsData}
      />,
      [query, theme, localization, router]
    )
    const rows = gridProps.mock.lastCall![0].rowData!
    rows[0].feedstock = 'Unsaved feedstock'
    fireEvent.change(screen.getByTestId('pathwayDescription'), {
      target: { value: 'Unsaved description' }
    })

    rerender(
      <ProposedFuelPathwaysStep
        ciApplication={{
          ...application,
          pathways: application.pathways.map((row) => ({ ...row })),
          documents: [
            {
              documentId: 7,
              fileName: 'document.pdf',
              fileSize: 0,
              createDate: null
            }
          ]
        }}
        optionsData={optionsData}
      />
    )

    expect(gridProps.mock.lastCall![0].rowData).toBe(rows)
    expect(gridProps.mock.lastCall![0].rowData![0].feedstock).toBe(
      'Unsaved feedstock'
    )
    expect(screen.getByTestId('pathwayDescription')).toHaveValue(
      'Unsaved description'
    )

    rerender(
      <ProposedFuelPathwaysStep
        ciApplication={{ ...baseCi, ciApplicationId: 100 }}
        optionsData={optionsData}
      />
    )
    expect(screen.getByTestId('pathwayDescription')).toHaveValue('')
    expect(gridProps.mock.lastCall![0].rowData![0].pathwayId).toBeNull()
  })

  test('renders the grid, description, and action buttons', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ProposedFuelPathwaysStep
        ciApplication={baseCi}
        optionsData={optionsData}
        onSave={vi.fn()}
        onDelete={vi.fn()}
      />,
      [query, theme, localization, router]
    )
    expect(screen.getByTestId('grid-stub')).toBeInTheDocument()
    expect(screen.getByTestId('pathwayDescription')).toBeInTheDocument()
    expect(screen.getByTestId('ci-step2-save-btn')).toBeInTheDocument()
    expect(screen.getByTestId('ci-step2-delete-btn')).toBeInTheDocument()
  })

  test('blocks save and surfaces validation errors when rows are incomplete', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    render(
      <ProposedFuelPathwaysStep
        ciApplication={baseCi}
        optionsData={optionsData}
        onSave={onSave}
      />,
      [query, theme, localization, router]
    )
    fireEvent.click(screen.getByTestId('ci-step2-save-btn'))
    await waitFor(() => expect(onSave).not.toHaveBeenCalled())
  })

  test('submits a valid payload when all required fields are present', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn().mockResolvedValue(undefined)
    const ciWithCompleteRow = {
      ...baseCi,
      pathways: [
        {
          pathwayId: 1,
          applicationTypeId: 1,
          fuelCodeTypeId: 1,
          dataTypes: ['Operational'],
          operatingDataFrom: '2025-01-01',
          operatingDataTo: '2025-12-31',
          fuelCodeId: null,
          proposedCi: 5.61,
          fuelTypeId: 1,
          feedstock: 'Canola',
          feedstockRegion: 'Saskatchewan',
          feedstockTransportMode: [{ transportMode: 'Truck', distance: 100 }],
          coproducts: null,
          finishedFuelTransportMode: [{ transportMode: 'Rail', distance: 200 }]
        }
      ],
      pathwayDescription: 'Uses CCS'
    }
    render(
      <ProposedFuelPathwaysStep
        ciApplication={ciWithCompleteRow}
        optionsData={optionsData}
        onSave={onSave}
      />,
      [query, theme, localization, router]
    )

    fireEvent.click(screen.getByTestId('ci-step2-save-btn'))
    await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1))
    const payload = onSave.mock.calls[0][0]
    expect(payload.pathways).toHaveLength(1)
    expect(payload.pathways[0].applicationTypeId).toBe(1)
    expect(payload.pathwayDescription).toBe('Uses CCS')
  })

  test('rejects a Renewal row that is missing the fuel code iteration', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    const renewalMissingFuelCode = {
      ...baseCi,
      pathways: [
        {
          pathwayId: 2,
          applicationTypeId: 2,
          fuelCodeTypeId: 1,
          dataTypes: ['Operational'],
          operatingDataFrom: '2025-01-01',
          operatingDataTo: '2025-12-31',
          fuelCodeId: null,
          proposedCi: 23.23,
          fuelTypeId: 1,
          feedstock: 'Corn',
          feedstockRegion: 'Ontario',
          feedstockTransportMode: [{ transportMode: 'Truck', distance: 50 }],
          coproducts: null,
          finishedFuelTransportMode: [{ transportMode: 'Rail', distance: 75 }]
        }
      ]
    }
    render(
      <ProposedFuelPathwaysStep
        ciApplication={renewalMissingFuelCode}
        optionsData={optionsData}
        onSave={onSave}
      />,
      [query, theme, localization, router]
    )
    fireEvent.click(screen.getByTestId('ci-step2-save-btn'))
    await waitFor(() => expect(onSave).not.toHaveBeenCalled())
  })

  test('shows the operating date range message when operational dates are missing', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    const onValidationError = vi.fn()
    const operationalMissingDates = {
      ...baseCi,
      pathways: [
        {
          pathwayId: 3,
          applicationTypeId: 1,
          fuelCodeTypeId: 1,
          dataTypes: ['Operational'],
          operatingDataFrom: '',
          operatingDataTo: '',
          fuelCodeId: null,
          proposedCi: 5.61,
          fuelTypeId: 1,
          feedstock: 'Canola',
          feedstockRegion: 'Saskatchewan',
          feedstockTransportMode: 'Truck',
          feedstockTransportDistance: 100,
          coproducts: null,
          finishedFuelTransportMode: 'Rail',
          finishedFuelTransportDistance: 200
        }
      ]
    }
    render(
      <ProposedFuelPathwaysStep
        ciApplication={operationalMissingDates}
        optionsData={optionsData}
        onSave={onSave}
        onValidationError={onValidationError}
      />,
      [query, theme, localization, router]
    )
    fireEvent.click(screen.getByTestId('ci-step2-save-btn'))
    await waitFor(() => {
      expect(onSave).not.toHaveBeenCalled()
      expect(onValidationError).toHaveBeenCalledWith(
        'carbonIntensity:step2.validation.operatingDateRangeRequired'
      )
    })
  })
  test('shows the full-year message for partial Operational dates on a 3-year fuel code', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    const onValidationError = vi.fn()
    const partialYear = {
      ...baseCi,
      pathways: [
        {
          pathwayId: 4,
          applicationTypeId: 1,
          fuelCodeTypeId: 2,
          dataTypes: ['Operational', 'Design'],
          operatingDataFrom: '2025-01-01',
          operatingDataTo: '2025-06-30',
          fuelCodeId: null,
          proposedCi: 5.61,
          fuelTypeId: 1,
          feedstock: 'Canola',
          feedstockRegion: 'Saskatchewan',
          feedstockTransportMode: [{ transportMode: 'Truck', distance: 100 }],
          coproducts: null,
          finishedFuelTransportMode: [{ transportMode: 'Rail', distance: 200 }]
        }
      ]
    }
    render(
      <ProposedFuelPathwaysStep
        ciApplication={partialYear}
        optionsData={optionsData}
        onSave={onSave}
        onValidationError={onValidationError}
      />,
      [query, theme, localization, router]
    )
    fireEvent.click(screen.getByTestId('ci-step2-save-btn'))
    await waitFor(() => {
      expect(onSave).not.toHaveBeenCalled()
      expect(onValidationError).toHaveBeenCalledWith(
        'carbonIntensity:step2.validation.operationalFullYearRequired'
      )
    })
  })

  test('saves a Design-only row without operating dates', async ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const onSave = vi.fn()
    const designOnly = {
      ...baseCi,
      pathways: [
        {
          pathwayId: 5,
          applicationTypeId: 1,
          fuelCodeTypeId: 2,
          dataTypes: ['Design'],
          operatingDataFrom: '',
          operatingDataTo: '',
          fuelCodeId: null,
          proposedCi: 5.61,
          fuelTypeId: 1,
          feedstock: 'Canola',
          feedstockRegion: 'Saskatchewan',
          feedstockTransportMode: [{ transportMode: 'Truck', distance: 100 }],
          coproducts: null,
          finishedFuelTransportMode: [{ transportMode: 'Rail', distance: 200 }]
        }
      ]
    }
    render(
      <ProposedFuelPathwaysStep
        ciApplication={designOnly}
        optionsData={optionsData}
        onSave={onSave}
      />,
      [query, theme, localization, router]
    )
    fireEvent.click(screen.getByTestId('ci-step2-save-btn'))
    await waitFor(() => expect(onSave).toHaveBeenCalled())
    expect(onSave.mock.calls[0][0].pathways[0]).toMatchObject({
      dataTypes: ['Design'],
      operatingDataFrom: null,
      operatingDataTo: null
    })
  })
  describe('row delete confirmation', () => {
    const completeRow = {
      pathwayId: 7,
      applicationTypeId: 1,
      fuelCodeTypeId: 1,
      dataTypes: ['Operational'],
      operatingDataFrom: '2025-01-01',
      operatingDataTo: '2025-12-31',
      fuelCodeId: null,
      proposedCi: 5.61,
      fuelTypeId: 1,
      feedstock: 'Canola',
      feedstockRegion: 'Saskatchewan',
      feedstockTransportMode: [{ transportMode: 'Truck', distance: 100 }],
      coproducts: null,
      finishedFuelTransportMode: [{ transportMode: 'Rail', distance: 200 }]
    }
    const ciWithRow = { ...baseCi, pathways: [completeRow] }

    const renderStep = (
      render: TestFixtures['render'],
      query: TestFixtures['query'],
      theme: TestFixtures['theme'],
      localization: TestFixtures['localization'],
      router: TestFixtures['router']
    ) =>
      render(
        <ProposedFuelPathwaysStep
          ciApplication={ciWithRow}
          optionsData={optionsData}
          onSave={vi.fn()}
        />,
        [query, theme, localization, router]
      )

    test('shows a confirmation modal instead of deleting immediately', ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      renderStep(render, query, theme, localization, router)
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()

      fireEvent.click(screen.getByTestId('stub-delete-7'))

      expect(screen.getByRole('dialog')).toBeInTheDocument()
      expect(
        screen.getByText('carbonIntensity:step2.deleteRowConfirmText')
      ).toBeInTheDocument()
      expect(
        screen.getByRole('button', { name: 'common:deleteBtn' })
      ).toHaveTextContent('common:deleteBtn')
      expect(
        screen.getByRole('button', { name: 'common:cancelBtn' })
      ).toHaveTextContent('common:cancelBtn')
      // Row is still present while the modal is open
      expect(screen.getByTestId('stub-delete-7')).toBeInTheDocument()
    })

    test('cancel closes the modal and keeps the row', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      renderStep(render, query, theme, localization, router)
      fireEvent.click(screen.getByTestId('stub-delete-7'))
      fireEvent.click(screen.getByRole('button', { name: 'common:cancelBtn' }))

      await waitFor(() =>
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
      )
      expect(screen.getByTestId('stub-delete-7')).toBeInTheDocument()
    })

    test('confirming removes the row and closes the modal', async ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      renderStep(render, query, theme, localization, router)
      fireEvent.click(screen.getByTestId('stub-delete-7'))
      fireEvent.click(screen.getByRole('button', { name: 'common:deleteBtn' }))

      await waitFor(() =>
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
      )
      expect(screen.queryByTestId('stub-delete-7')).not.toBeInTheDocument()
    })
  })
})
