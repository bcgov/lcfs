import { test } from '@/tests/utils/fixtures'
import 'react'
import { afterEach, describe, expect, vi } from 'vite-plus/test'
import { cleanup, fireEvent, screen } from '@testing-library/react'

import type { BCGridViewerProps } from '@/components/BCDataGrid/types'
import { ApplicationSummary } from '@/views/CarbonIntensity/components/ApplicationSummary'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

vi.mock('@/hooks/useDocuments', () => ({
  useDownloadDocument: () => vi.fn()
}))

vi.mock('@/components/Documents/DeletedItems', () => ({
  __esModule: true,
  CombinedDeletedItems: () => null,
  default: () => null
}))

const mockGridViewer = vi.fn((_props: BCGridViewerProps) => (
  <div data-test="grid-stub" />
))

vi.mock('@/components/BCDataGrid/BCGridViewer', () => ({
  BCGridViewer: (props: BCGridViewerProps) => mockGridViewer(props)
}))

vi.mock(
  '@/views/CarbonIntensity/components/_step2Schema',
  async (importOriginal) => ({
    ...(await importOriginal<
      typeof import('@/views/CarbonIntensity/components/_step2Schema')
    >()),
    ciApplicationPathwayChangelogColDefs: () => [],
    ciApplicationPathwaySummaryColDefs: () => []
  })
)

const snapshot = (overrides: Record<string, unknown>) => ({
  pathway_group_uuid: 'pathway-group-1',
  feedstock: 'Canola',
  feedstock_transport_mode_details: [],
  finished_fuel_transport_mode_details: [],
  ...overrides
})

describe('ApplicationSummary pathway change log', () => {
  afterEach(cleanup)

  test('shows a co-processing and attribute only edit', ({
    render,
    query,
    theme,
    localization,
    router
  }) => {
    render(
      <ApplicationSummary
        ciApplication={{
          ciApplicationId: 99,
          documents: [],
          organization: {},
          pathways: [
            {
              pathwayId: 102,
              groupUuid: 'pathway-group-1',
              coProcessed: 'Yes - FCC',
              additionalAttributes: []
            }
          ],
          pathwayChangeLogs: [
            {
              actionType: 'UPDATE',
              pathwayGroupUuid: 'pathway-group-1',
              changedAt: '2026-02-01T00:00:00Z',
              changedBy: 'editor',
              changedFields: {
                co_processed: { old: 'No', new: 'Yes - FCC' },
                additional_attributes: { old: [], new: ['Winter mode'] }
              },
              beforeSnapshot: snapshot({
                pathway_id: 101,
                co_processed: 'No',
                additional_attributes: []
              }),
              afterSnapshot: snapshot({
                pathway_id: 102,
                co_processed: 'Yes - FCC',
                additional_attributes: ['Winter mode']
              })
            }
          ]
        }}
      />,
      [query, theme, localization, router]
    )

    fireEvent.click(
      screen.getByRole('checkbox', {
        name: 'carbonIntensity:summary.pathwayChangelogToggle'
      })
    )

    const changelogGrids = mockGridViewer.mock.calls
      .map(([props]) => props)
      .filter((props) => props.gridKey === 'ci-pathway-changelog-latest')
    expect(changelogGrids.length).toBeGreaterThan(0)
    const { queryData } = changelogGrids[changelogGrids.length - 1]
    const rows = (queryData as { data: { items: Record<string, unknown>[] } })
      .data.items

    expect(rows).toHaveLength(2)
    expect(rows[0]).toMatchObject({
      coProcessed: 'No',
      additionalAttributes: [],
      diff: ['coProcessed', 'additionalAttributes']
    })
    expect(rows[1]).toMatchObject({
      coProcessed: 'Yes - FCC',
      additionalAttributes: ['Winter mode'],
      diff: ['coProcessed', 'additionalAttributes']
    })
  })
})
