import { render } from '@testing-library/react'
import { vi } from 'vite-plus/test'
import { roles } from '@/constants/roles'
import BCeIDNotificationSettings from '../BCeIDNotificationSettings'

// Mock the NotificationSettingsForm component
const mockNotificationSettingsForm = vi.fn()
vi.mock('../NotificationSettingsForm', () => ({
  default: (props: Record<string, unknown>) => {
    mockNotificationSettingsForm(props)
    return <div data-test="notification-settings-form-mock" />
  }
}))

// Mock the useCurrentUser hook with different scenarios
const mockUseCurrentUser = vi.fn()
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => mockUseCurrentUser()
}))

describe('BCeIDNotificationSettings', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders NotificationSettingsForm with currentUser email', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { email: 'test@example.com', roles: [{ name: roles.supplier }] }
    })

    render(<BCeIDNotificationSettings />)

    expect(mockNotificationSettingsForm).toHaveBeenCalledWith(
      expect.objectContaining({
        showEmailField: true,
        initialEmail: 'test@example.com',
        categories: expect.any(Object)
      })
    )
  })

  it('includes CI application notifications for CI Applicant users', () => {
    mockUseCurrentUser.mockReturnValue({
      data: {
        email: 'test@example.com',
        roles: [{ name: roles.supplier }, { name: roles.ci_applicant }]
      }
    })

    render(<BCeIDNotificationSettings />)

    const passedProps = mockNotificationSettingsForm.mock.calls[0][0]
    expect(passedProps.categories).toMatchObject({
      'bceid.categories.ciApplications': {
        title: 'bceid.categories.ciApplications.title',
        BCEID__CI_APPLICATION__GOVERNMENT_ACTION:
          'bceid.categories.ciApplications.governmentAction',
        BCEID__CI_APPLICATION__FUEL_CODE_APPROVED:
          'bceid.categories.ciApplications.fuelCodeApproved'
      }
    })
  })

  it('does not include CI application notifications for non-CI Applicant users', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { email: 'test@example.com', roles: [{ name: roles.supplier }] }
    })

    render(<BCeIDNotificationSettings />)

    const passedProps = mockNotificationSettingsForm.mock.calls[0][0]
    expect(
      passedProps.categories['bceid.categories.ciApplications']
    ).toBeUndefined()
  })

  it('renders NotificationSettingsForm with undefined email when currentUser has no email', () => {
    mockUseCurrentUser.mockReturnValue({
      data: {}
    })

    render(<BCeIDNotificationSettings />)

    expect(mockNotificationSettingsForm).toHaveBeenCalledWith(
      expect.objectContaining({
        showEmailField: true,
        initialEmail: undefined,
        categories: expect.any(Object)
      })
    )
  })

  it('renders NotificationSettingsForm with undefined email when no currentUser', () => {
    mockUseCurrentUser.mockReturnValue({
      data: null
    })

    render(<BCeIDNotificationSettings />)

    expect(mockNotificationSettingsForm).toHaveBeenCalledWith(
      expect.objectContaining({
        showEmailField: true,
        initialEmail: undefined,
        categories: expect.any(Object)
      })
    )
  })

  it('passes correct categories structure to NotificationSettingsForm', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { email: 'test@example.com' }
    })

    render(<BCeIDNotificationSettings />)

    const passedProps = mockNotificationSettingsForm.mock.calls[0][0]
    const expectedCategories = {
      'bceid.categories.transfers': {
        title: 'bceid.categories.transfers.title',
        BCEID__CREDIT_MARKET__CREDITS_LISTED_FOR_SALE:
          'bceid.categories.transfers.creditsListedForSale',
        PUBLIC__CREDIT_MARKET_MONTHLY_REPORT:
          'bceid.categories.transfers.creditMarketMonthlyReport',
        BCEID__TRANSFER__PARTNER_ACTIONS:
          'bceid.categories.transfers.partnerActions',
        BCEID__TRANSFER__DIRECTOR_DECISION:
          'bceid.categories.transfers.directorDecision'
      },
      'bceid.categories.initiativeAgreements': {
        title: 'bceid.categories.initiativeAgreements.title',
        BCEID__INITIATIVE_AGREEMENT__DIRECTOR_APPROVAL:
          'bceid.categories.initiativeAgreements.directorApproval'
      },
      'bceid.categories.complianceReports': {
        title: 'bceid.categories.complianceReports.title',
        BCEID__COMPLIANCE_REPORT__DIRECTOR_ASSESSMENT:
          'bceid.categories.complianceReports.directorAssessment'
      },
      'bceid.categories.governmentNotifications': {
        title: 'bceid.categories.governmentNotifications.title',
        BCEID__GOVERNMENT_NOTIFICATION:
          'bceid.categories.governmentNotifications.subscription'
      }
    }

    expect(passedProps.categories).toEqual(expectedCategories)
  })

  it('always passes showEmailField as true', () => {
    mockUseCurrentUser.mockReturnValue({
      data: { email: 'test@example.com' }
    })

    render(<BCeIDNotificationSettings />)

    expect(mockNotificationSettingsForm).toHaveBeenCalledWith(
      expect.objectContaining({
        showEmailField: true
      })
    )
  })
})
