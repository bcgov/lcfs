import NotificationSettingsForm from './NotificationSettingsForm'

const IDIRIAManagerNotificationSettings = () => {
  // Categories for IDIR IA Manager (#5782)
  const categories = {
    'idirIaManager.categories.initiativeAgreements': {
      title: 'idirIaManager.categories.initiativeAgreements.title',
      IDIR_IA_MANAGER__INITIATIVE_AGREEMENT__ANALYST_RECOMMENDATION:
        'idirIaManager.categories.initiativeAgreements.analystRecommendation',
      IDIR_IA_MANAGER__INITIATIVE_AGREEMENT__SUBMISSION_RETURNED:
        'idirIaManager.categories.initiativeAgreements.submissionReturned',
      IDIR_IA_MANAGER__INITIATIVE_AGREEMENT__EOC_INFORMATION_SUBMITTED:
        'idirIaManager.categories.initiativeAgreements.eocInformationSubmitted'
    }
  }

  return <NotificationSettingsForm categories={categories} />
}

export default IDIRIAManagerNotificationSettings
