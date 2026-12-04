import { useCurrentUser } from '@/hooks/useCurrentUser'
import { roles } from '@/constants/roles'
import NotificationSettingsForm from './NotificationSettingsForm'

const BCeIDNotificationSettings = () => {
  const { data: currentUser } = useCurrentUser()
  const userRoles =
    currentUser?.roles?.map((role: { name: string }) => role.name) || []
  const isCIApplicant = userRoles.includes(roles.ci_applicant)

  // Categories for BCeID users
  const categories = {
    'bceid.categories.governmentNotifications': {
      title: 'bceid.categories.governmentNotifications.title',
      BCEID__GOVERNMENT_NOTIFICATION:
        'bceid.categories.governmentNotifications.subscription'
    },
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
    ...(isCIApplicant && {
      'bceid.categories.ciApplications': {
        title: 'bceid.categories.ciApplications.title',
        BCEID__CI_APPLICATION__GOVERNMENT_ACTION:
          'bceid.categories.ciApplications.governmentAction',
        BCEID__CI_APPLICATION__FUEL_CODE_APPROVED:
          'bceid.categories.ciApplications.fuelCodeApproved'
      }
    })
  }

  return (
    <NotificationSettingsForm
      categories={categories}
      showEmailField
      initialEmail={currentUser?.email}
    />
  )
}

export default BCeIDNotificationSettings
