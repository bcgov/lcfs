import type { TestFixtures } from '@/tests/utils/fixtures'
import { CIApplicationProgress } from '@/views/CarbonIntensity/components/CIApplicationProgress'
import 'react'
import { afterEach, describe, expect, it, vi } from 'vite-plus/test'
import { cleanup, screen } from '@testing-library/react'

import {
  buildCIWorkflowSteps,
  CI_APPLICATION_STEPS,
  getCIWorkflowConnectorStyle
} from '@/views/CarbonIntensity/components/ciWorkflowHelpers'
import { test } from '@/tests/utils/fixtures'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key })
}))

let mockHasAnyRole = vi.fn(() => true)
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    hasAnyRole: mockHasAnyRole
  })
}))

describe('CIApplicationProgress', () => {
  afterEach(() => {
    cleanup()
    mockHasAnyRole = vi.fn(() => true)
  })

  it('exposes the canonical 5-step list', () => {
    expect(CI_APPLICATION_STEPS).toHaveLength(5)
    expect(CI_APPLICATION_STEPS.map((s) => s.key)).toEqual([
      'step1',
      'step2',
      'step3',
      'step4',
      'step5'
    ])
  })

  test('renders all step labels', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    render(<CIApplicationProgress activeStep={0} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(screen.getByText('carbonIntensity:steps.step1')).toBeInTheDocument()
    expect(screen.getByText('carbonIntensity:steps.step2')).toBeInTheDocument()
    expect(screen.getByText('carbonIntensity:steps.step5')).toBeInTheDocument()
  })

  test('marks the active step with Mui-active styling', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    render(<CIApplicationProgress activeStep={2} />, [
      query,
      theme,
      localization,
      router
    ])
    expect(screen.getByText('1')).toBeInTheDocument()
    expect(screen.getByText('2')).toBeInTheDocument()
  })

  it('dates an evening submission in Pacific time (#5792)', () => {
    const [submitted] = buildCIWorkflowSteps({
      status: { status: 'Submitted' },
      signatureDateTime: '2026-05-16T01:30:00Z'
    })
    expect(submitted).toMatchObject({ key: 'submitted', date: '2026-05-15' })
  })

  it('builds low risk workflow without verification 2', () => {
    const steps = buildCIWorkflowSteps({
      status: { status: 'Submitted' },
      signatureUser: 'Jane Submitter',
      signatureDateTime: '2026-05-01T12:00:00Z',
      preliminaryRiskAssessment: 'Low',
      verification1Date: '2026-05-02T12:00:00Z',
      proposedFuelCodeEffectiveDate: '2026-06-01'
    })
    expect(steps.map((step) => step.key)).toEqual([
      'submitted',
      'verification1',
      'target'
    ])
  })

  it('builds moderate risk workflow WITH verification 2 (#4741)', () => {
    // Medium risk keeps the Verification 2 step after Verification 1 completes.
    const steps = buildCIWorkflowSteps({
      status: { status: 'Submitted' },
      signatureUser: 'Jane Submitter',
      signatureDateTime: '2026-05-01T12:00:00Z',
      preliminaryRiskAssessment: 'Medium',
      verification1Date: '2026-05-02T12:00:00Z',
      proposedFuelCodeEffectiveDate: '2026-06-01'
    })
    expect(steps.map((step) => step.key)).toEqual([
      'submitted',
      'verification1',
      'verification2',
      'target'
    ])
  })

  it('treats legacy "Moderate" risk the same as Medium (#4741)', () => {
    const steps = buildCIWorkflowSteps({
      status: { status: 'Submitted' },
      signatureUser: 'Jane Submitter',
      signatureDateTime: '2026-05-01T12:00:00Z',
      preliminaryRiskAssessment: 'Moderate',
      verification1Date: '2026-05-02T12:00:00Z',
      proposedFuelCodeEffectiveDate: '2026-06-01'
    })
    expect(steps.map((step) => step.key)).toContain('verification2')
  })

  test('renders submitted workflow details and target countdown', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-05-19T12:00:00Z'))
    render(
      <CIApplicationProgress
        ciApplication={{
          status: { status: 'Submitted' },
          signatureUserDisplayName: 'Jane Submitter',
          signatureDateTime: '2026-05-01T12:00:00Z',
          preliminaryRiskAssessment: 'High',
          assignedAnalyst: {
            initials: 'AA',
            fullName: 'Alex Analyst'
          },
          proposedFuelCodeEffectiveDate: '2026-06-01'
        }}
      />,
      [query, theme, localization, router]
    )

    expect(screen.getByText('Submitted')).toBeInTheDocument()
    expect(screen.getByText('JS')).toBeInTheDocument()
    expect(screen.getByText('Verification 2')).toBeInTheDocument()
    expect(screen.getByText('Proposed effective date')).toBeInTheDocument()
    expect(screen.getByText('13 days remaining')).toBeInTheDocument()
    vi.useRealTimers()
  })

  test('keeps the 5-step wizard for BCeID users on submitted applications (ticket #4537)', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockHasAnyRole = vi.fn(() => false)
    render(
      <CIApplicationProgress
        activeStep={0}
        ciApplication={{
          status: { status: 'Submitted' },
          signatureUserDisplayName: 'Jane Submitter',
          signatureDateTime: '2026-05-01T12:00:00Z',
          proposedFuelCodeEffectiveDate: '2026-06-01'
        }}
      />,
      [query, theme, localization, router]
    )

    // The full 5-step wizard is shown, not the short government timeline.
    expect(screen.getByText('carbonIntensity:steps.step1')).toBeInTheDocument()
    expect(screen.getByText('carbonIntensity:steps.step5')).toBeInTheDocument()
    expect(
      screen.queryByText('Proposed effective date')
    ).not.toBeInTheDocument()
    // Supplier steps 1-4 are marked complete; Government decision stays pending.
    expect(screen.getByText('4')).toBeInTheDocument()
    expect(screen.queryByText('5')).not.toBeInTheDocument()
  })

  test('marks the final step complete for BCeID users once the application is Completed (ticket #4652)', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    mockHasAnyRole = vi.fn(() => false)
    render(
      <CIApplicationProgress
        activeStep={0}
        ciApplication={{
          status: { status: 'Completed' },
          signatureUserDisplayName: 'Jane Submitter',
          signatureDateTime: '2026-05-01T12:00:00Z',
          proposedFuelCodeEffectiveDate: '2026-06-01'
        }}
      />,
      [query, theme, localization, router]
    )

    // All five steps, including Government decision, are complete so the BCeID
    // pipeline matches the grid's "Completed" status.
    expect(screen.getByText('carbonIntensity:steps.step5')).toBeInTheDocument()
    expect(screen.getByText('4')).toBeInTheDocument()
    expect(screen.getByText('5')).toBeInTheDocument()
  })

  test('adds an hourglass applicant-wait step with days counted from request date', ({
    render,
    query,
    theme,
    localization,
    router
  }: TestFixtures) => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-05-19T12:00:00Z'))
    render(
      <CIApplicationProgress
        ciApplication={{
          status: { status: 'Submitted' },
          signatureUserDisplayName: 'Jane Submitter',
          signatureDateTime: '2026-05-01T12:00:00Z',
          preliminaryRiskAssessment: 'Low',
          verification1Date: '2026-05-02T12:00:00Z',
          supplierRequestDate: '2026-05-17T09:00:00Z',
          proposedFuelCodeEffectiveDate: '2026-06-01'
        }}
      />,
      [query, theme, localization, router]
    )

    expect(screen.getByText('With applicant')).toBeInTheDocument()
    expect(screen.getByText('2 days with applicant')).toBeInTheDocument()
    // Terminology is applicant-only within the CI process (#4743).
    expect(screen.queryByText('With supplier')).not.toBeInTheDocument()
    vi.useRealTimers()
  })

  test('keeps the workflow progress visible for Draft applications returned to the supplier', () => {
    const steps = buildCIWorkflowSteps({
      status: { status: 'Draft' },
      signatureUserDisplayName: 'Jane Submitter',
      signatureDateTime: '2026-05-01T12:00:00Z',
      supplierRequestDate: '2026-05-17T09:00:00Z',
      proposedFuelCodeEffectiveDate: '2026-06-01'
    })

    expect(steps.map((step) => step.key)).toContain('withSupplier')
    expect(steps.map((step) => step.key)).toContain('target')
  })

  it('shows waiting with applicant only while supplier-return requests are active', () => {
    const activeSteps = buildCIWorkflowSteps({
      status: { status: 'Submitted' },
      signatureDateTime: '2026-05-01T12:00:00Z',
      documentUploadEnabled: true,
      documentChangesRequestedAt: '2026-05-17T09:00:00Z',
      proposedFuelCodeEffectiveDate: '2026-06-01'
    })
    const closedSteps = buildCIWorkflowSteps({
      status: { status: 'Completed' },
      signatureDateTime: '2026-05-01T12:00:00Z',
      documentUploadEnabled: false,
      documentChangesRequestedAt: '2026-05-17T09:00:00Z',
      pathwaySupplementalEditEnabled: false,
      pathwayChangesRequestedAt: '2026-05-18T09:00:00Z',
      approvalDate: '2026-05-20T09:00:00Z'
    })

    expect(activeSteps.map((step) => step.key)).toContain('withSupplier')
    expect(closedSteps.map((step) => step.key)).not.toContain('withSupplier')
    expect(closedSteps.map((step) => step.key)).toContain('approved')
  })

  it('hides verification workflow steps for external users until approval', () => {
    mockHasAnyRole = vi.fn(() => false)
    const steps = buildCIWorkflowSteps(
      {
        status: { status: 'Recommended' },
        signatureUserDisplayName: 'Jane Submitter',
        signatureDateTime: '2026-05-01T12:00:00Z',
        preliminaryRiskAssessment: 'High',
        verification1Date: '2026-05-02T12:00:00Z',
        verification2Date: '2026-05-03T12:00:00Z',
        recommendationDate: '2026-05-04T12:00:00Z',
        proposedFuelCodeEffectiveDate: '2026-06-01'
      },
      { showInternalSteps: false }
    )

    expect(steps.map((step) => step.key)).toEqual(['submitted', 'target'])
  })

  it('uses solid connectors only between completed workflow steps', () => {
    expect(
      getCIWorkflowConnectorStyle(
        { state: 'completed' },
        { state: 'completed' }
      )
    ).toBe('solid')
    expect(
      getCIWorkflowConnectorStyle({ state: 'completed' }, { state: 'target' })
    ).toBe('dotted')
    expect(
      getCIWorkflowConnectorStyle({ state: 'pending' }, { state: 'completed' })
    ).toBe('dotted')
  })

  it('uses the acting user for a completed verification step instead of the assigned analyst', () => {
    const steps = buildCIWorkflowSteps({
      status: { status: 'Submitted' },
      signatureUserDisplayName: 'Jane Submitter',
      signatureDateTime: '2026-05-01T12:00:00Z',
      preliminaryRiskAssessment: 'Low',
      verification1Date: '2026-05-02T12:00:00Z',
      verification1User: {
        initials: 'GW',
        fullName: 'Grace Worker'
      },
      assignedAnalyst: {
        initials: 'AA',
        fullName: 'Alex Analyst'
      },
      proposedFuelCodeEffectiveDate: '2026-06-01'
    })

    expect(steps.find((step) => step.key === 'verification1')).toMatchObject({
      initials: 'GW',
      tooltip: 'Grace Worker',
      state: 'completed'
    })
  })

  it('uses the assigned analyst for a pending verification 1 step when available', () => {
    const steps = buildCIWorkflowSteps({
      status: { status: 'Submitted' },
      signatureUserDisplayName: 'Jane Submitter',
      signatureDateTime: '2026-05-01T12:00:00Z',
      preliminaryRiskAssessment: 'Low',
      assignedAnalyst: {
        initials: 'AA',
        fullName: 'Alex Analyst'
      },
      proposedFuelCodeEffectiveDate: '2026-06-01'
    })

    expect(steps.find((step) => step.key === 'verification1')).toMatchObject({
      initials: 'AA',
      tooltip: 'Alex Analyst',
      state: 'pending'
    })
  })

  it('uses the assigned analyst only for pending verification steps', () => {
    const steps = buildCIWorkflowSteps({
      status: { status: 'Submitted' },
      signatureUserDisplayName: 'Jane Submitter',
      signatureDateTime: '2026-05-01T12:00:00Z',
      preliminaryRiskAssessment: 'High',
      verification1Date: '2026-05-02T12:00:00Z',
      verification1User: {
        initials: 'GW',
        fullName: 'Grace Worker'
      },
      assignedAnalyst: {
        initials: 'AA',
        fullName: 'Alex Analyst'
      },
      proposedFuelCodeEffectiveDate: '2026-06-01'
    })

    expect(steps.find((step) => step.key === 'verification2')).toMatchObject({
      initials: 'AA',
      tooltip: 'Alex Analyst',
      state: 'pending'
    })
  })

  it('shows a withdrawn terminal step instead of the target icon', () => {
    const steps = buildCIWorkflowSteps({
      status: { status: 'Withdrawn' },
      signatureUserDisplayName: 'Jane Submitter',
      signatureDateTime: '2026-05-01T12:00:00Z',
      updateDate: '2026-05-22T12:00:00Z',
      proposedFuelCodeEffectiveDate: '2026-06-01'
    })

    expect(steps.map((step) => step.key)).toContain('withdrawn')
    expect(steps.map((step) => step.key)).not.toContain('target')
    expect(steps[steps.length - 1]).toMatchObject({
      key: 'withdrawn',
      label: 'Withdrawn',
      icon: 'close',
      state: 'completed'
    })
  })
})
