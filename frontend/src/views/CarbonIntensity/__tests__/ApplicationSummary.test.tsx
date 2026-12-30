import { test } from '@/tests/utils/fixtures'
import 'react'
import { afterEach, describe, expect, vi } from 'vite-plus/test'
import { cleanup, fireEvent, screen } from '@testing-library/react'

import { ApplicationSummary } from '@/views/CarbonIntensity/components/ApplicationSummary'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

const mockDownloadDocument = vi.fn()
vi.mock('@/hooks/useDocuments', () => ({
  useDownloadDocument: () => mockDownloadDocument
}))

vi.mock('@/components/Documents/DocumentPreviewButton', () => ({
  __esModule: true,
  default: () => (
    <button type="button" data-test="document-preview-button">
      Preview document
    </button>
  )
}))

vi.mock('@/components/Documents/DocumentScanStatus', () => ({
  __esModule: true,
  default: ({
    document,
    parentType,
    parentID
  }: {
    document: { scanStatus?: string }
    parentType: string
    parentID: string | number
  }) =>
    document.scanStatus ? (
      <span data-test="document-scan-status">
        {`${document.scanStatus} ${parentType} ${parentID}`}
      </span>
    ) : null
}))

vi.mock('@/components/Documents/DeletedItems', () => ({
  __esModule: true,
  CombinedDeletedItems: ({
    first,
    second
  }: {
    first: { parentType: string; parentID: string | number }
    second: { parentType: string; parentID: string | number }
  }) => (
    <div data-test="combined-deleted-items">
      {`${first.parentType}-${first.parentID} ${second.parentType}-${second.parentID}`}
    </div>
  ),
  default: ({
    parentType,
    parentID
  }: {
    parentType: string
    parentID: string | number
  }) => <div data-test={`deleted-items-${parentType}-${parentID}`} />
}))

vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: () => <div data-test="grid-stub" />
}))

vi.mock('@/views/CarbonIntensity/components/_step2Schema', () => ({
  ciApplicationPathwayChangelogColDefs: () => [],
  ciApplicationPathwaySummaryColDefs: () => []
}))

vi.mock('@/utils/formatters', () => ({
  formatDateWithTimezoneAbbr: (date: string) => `Formatted: ${date}`
}))

const baseApplication = {
  ciApplicationId: 99,
  documents: [],
  organization: {},
  pathways: []
}

describe('ApplicationSummary', () => {
  afterEach(cleanup)

  test('combines application and facility deleted items in one bin', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationSummary
        ciApplication={{
          ...baseApplication,
          fuelProductionFacilityId: 7,
          fuelProductionFacility: {
            fuelProductionFacilityId: 7,
            documents: []
          }
        }}
      />,
      [query, theme, localization, router]
    )

    expect(screen.getByTestId('combined-deleted-items')).toHaveTextContent(
      'ci_application-99 fuel_production_facility-7'
    )
    expect(
      screen.queryByTestId('deleted-items-ci_application-99')
    ).not.toBeInTheDocument()
  })

  test('shows the Pacific date an evening application was signed (#5792)', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationSummary
        ciApplication={{
          ...baseApplication,
          signatureDateTime: '2026-05-16T01:30:00Z'
        }}
      />,
      [query, theme, localization, router]
    )

    expect(screen.getByTestId('ci-summary-signing')).toHaveTextContent(
      '2026-05-15'
    )
  })

  test('displays the facility name and contacts separately from organization contacts', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationSummary
        ciApplication={{
          ...baseApplication,
          organization: {
            name: 'Example Producer',
            email: 'organization@example.com'
          },
          fuelProductionFacility: {
            fuelProductionFacilityId: 1,
            name: 'Example Facility',
            contactName: 'Facility Contact',
            contactEmail: 'facility@example.com'
          }
        }}
      />,
      [query, theme, localization, router]
    )

    expect(screen.getByTestId('ci-summary-facility-name')).toHaveTextContent(
      'Example Facility'
    )
    expect(
      screen.getByTestId('ci-summary-facility-contact-name')
    ).toHaveTextContent('Facility Contact')
    expect(
      screen.getByTestId('ci-summary-facility-contact-email')
    ).toHaveTextContent('facility@example.com')
    expect(screen.getByText('organization@example.com')).toBeInTheDocument()
  })

  test('shows the organization confirmation note only when requested (BCeID users)', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    const withAddress = {
      ...baseApplication,
      organization: {
        name: 'Fuel Producer Ltd.',
        orgAddress: {
          streetAddress: '697 Sarmiento',
          city: 'San Martin',
          provinceState: 'Santa Fe',
          country: 'Argentina'
        }
      }
    }
    const { unmount } = render(
      <ApplicationSummary
        ciApplication={withAddress}
        showOrgInfoConfirmation
      />,
      [query, theme, localization, router]
    )
    expect(
      screen.getByTestId('ci-summary-org-info-confirmation')
    ).toBeInTheDocument()
    unmount()

    render(<ApplicationSummary ciApplication={withAddress} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(screen.queryByTestId('ci-summary-org-info-confirmation')).toBeNull()
  })

  test('lists the facility process flow diagram alongside application documents', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationSummary
        ciApplication={{
          ...baseApplication,
          fuelProductionFacilityId: 4,
          fuelProductionFacility: {
            fuelProductionFacilityId: 4,
            name: 'Test facility',
            documents: [
              {
                documentId: 9,
                fileName: 'process-flow.pdf',
                fileSize: 2048,
                createDate: null,
                mimeType: 'application/pdf'
              }
            ]
          },
          documents: [
            {
              documentId: 1,
              fileName: 'tech.pdf',
              fileSize: 100,
              createDate: null
            }
          ]
        }}
      />,
      [query, theme, localization, router]
    )

    const card = screen.getByTestId('ci-summary-documents')
    expect(card).toHaveTextContent('tech.pdf')
    expect(
      screen.getByTestId('ci-summary-facility-documents-header')
    ).toHaveTextContent('carbonIntensity:summary.processFlowDiagramHeader')
    const facilityRow = screen.getByTestId('ci-summary-facility-document-row')
    expect(facilityRow).toHaveTextContent('process-flow.pdf')

    fireEvent.click(screen.getByText('process-flow.pdf'))
    expect(mockDownloadDocument).toHaveBeenCalledWith(9, 'process-flow.pdf')
  })

  test('locks a facility diagram that is waiting for macro approval', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    mockDownloadDocument.mockClear()
    render(
      <ApplicationSummary
        ciApplication={{
          ...baseApplication,
          fuelProductionFacilityId: 4,
          fuelProductionFacility: {
            fuelProductionFacilityId: 4,
            documents: [
              {
                documentId: 9,
                fileName: 'process-flow.xlsm',
                fileSize: 2048,
                createDate: null,
                scanStatus: 'pending_approval'
              }
            ]
          }
        }}
      />,
      [query, theme, localization, router]
    )

    const facilityRow = screen.getByTestId('ci-summary-facility-document-row')
    expect(facilityRow).toHaveTextContent(
      'pending_approval fuel_production_facility 4'
    )
    fireEvent.click(screen.getByText('process-flow.xlsm'))
    expect(mockDownloadDocument).not.toHaveBeenCalled()
  })

  test('omits the facility diagram section when the facility has no documents', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationSummary
        ciApplication={{
          ...baseApplication,
          fuelProductionFacilityId: 4,
          fuelProductionFacility: { fuelProductionFacilityId: 4, documents: [] }
        }}
      />,
      [query, theme, localization, router]
    )
    expect(
      screen.queryByTestId('ci-summary-facility-documents-header')
    ).toBeNull()
  })

  test('downloads an un-renamed document using its original file name', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationSummary
        ciApplication={{
          ...baseApplication,
          documents: [
            {
              documentId: 1,
              fileName: 'tech.pdf',
              fileSize: 100,
              createDate: null
            }
          ]
        }}
      />,
      [query, theme, localization, router]
    )

    fireEvent.click(screen.getByText('tech.pdf'))
    expect(mockDownloadDocument).toHaveBeenCalledWith(1, 'tech.pdf')
  })

  test('downloads a renamed document using its display name', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationSummary
        ciApplication={{
          ...baseApplication,
          documents: [
            {
              documentId: 2,
              fileName: 'tech.pdf',
              displayName: 'My Report.pdf',
              fileSize: 100,
              createDate: null
            }
          ]
        }}
      />,
      [query, theme, localization, router]
    )

    fireEvent.click(screen.getByText('My Report.pdf'))
    expect(mockDownloadDocument).toHaveBeenCalledWith(2, 'My Report.pdf')
  })

  test('displays the pathway description above the pathway content', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationSummary
        ciApplication={{
          ...baseApplication,
          pathwayDescription: 'Uses carbon capture and sequestration.'
        }}
      />,
      [query, theme, localization, router]
    )

    const description = screen.getByTestId('ci-summary-pathway-description')
    expect(description).toHaveTextContent(
      'carbonIntensity:step2.descriptionLabel'
    )
    expect(description).toHaveTextContent(
      'Uses carbon capture and sequestration.'
    )
    const pathwaysHeader = screen.getByText(
      'carbonIntensity:summary.pathwaysHeader'
    )
    expect(
      description.compareDocumentPosition(pathwaysHeader) &
        Node.DOCUMENT_POSITION_FOLLOWING
    ).toBeTruthy()
  })

  for (const pathwayDescription of [null, '', '   ']) {
    test(`does not display the pathway description when its value is ${JSON.stringify(pathwayDescription)}`, ({
      render,
      query,
      theme,
      localization,
      router
    }) => {
      render(
        <ApplicationSummary
          ciApplication={{ ...baseApplication, pathwayDescription }}
        />,
        [query, theme, localization, router]
      )

      expect(
        screen.queryByTestId('ci-summary-pathway-description')
      ).not.toBeInTheDocument()
    })
  }

  test('displays analyst assignment history with previous and new analysts', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationSummary
        ciApplication={{
          ...baseApplication,
          assignmentHistory: [
            {
              event: 'analyst_reassigned',
              changedAt: '2026-08-19T18:45:00Z',
              changedBy: 'Casey Reviewer',
              previousAnalyst: { fullName: 'Alex Analyst' },
              newAnalyst: { fullName: 'Sam Analyst' }
            },
            {
              event: 'analyst_assigned',
              changedAt: '2026-08-18T17:30:00Z',
              changedBy: 'Casey Reviewer',
              previousAnalyst: null,
              newAnalyst: { fullName: 'Alex Analyst' }
            }
          ]
        }}
      />,
      [query, theme, localization, router]
    )

    expect(screen.getByTestId('ci-summary-assignment-history')).toBeVisible()
    expect(screen.getByTestId('ci-assignment-history-divider')).toBeVisible()
    expect(
      screen.getAllByTestId('ci-summary-assignment-history-row')
    ).toHaveLength(2)
    expect(screen.getAllByText('Alex Analyst')).toHaveLength(2)
    expect(screen.getByText('Sam Analyst')).toBeVisible()
    expect(screen.getByText('carbonIntensity:summary.unassigned')).toBeVisible()
    expect(screen.getAllByText('Casey Reviewer')).toHaveLength(2)
    expect(screen.getByRole('list')).toBeVisible()
    expect(screen.getAllByRole('listitem')).toHaveLength(2)
    expect(
      screen.getAllByTestId('ci-summary-assignment-history-row')[0]
    ).toHaveTextContent('Formatted: 2026-08-19T18:45:00Z')
  })

  test('does not expose assignment history when it is omitted from the response', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(<ApplicationSummary ciApplication={baseApplication} />, [
      query,
      theme,
      localization,
      router
    ])

    expect(
      screen.queryByTestId('ci-summary-assignment-history')
    ).not.toBeInTheDocument()
  })
})
