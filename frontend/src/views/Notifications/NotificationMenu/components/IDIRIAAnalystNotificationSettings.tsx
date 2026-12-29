import NotificationSettingsForm from './NotificationSettingsForm'

const IDIRIAAnalystNotificationSettings = () => {
  // Categories for IDIR IA Analyst (#5782)
  const categories = {
    'idirIaAnalyst.categories.initiativeAgreements': {
      title: 'idirIaAnalyst.categories.initiativeAgreements.title',
      IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_SUBMITTED:
        'idirIaAnalyst.categories.initiativeAgreements.eocSubmitted',
      IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_INFORMATION_SUBMITTED:
        'idirIaAnalyst.categories.initiativeAgreements.eocInformationSubmitted',
      IDIR_IA_ANALYST__INITIATIVE_AGREEMENT__SUBMISSION_RETURNED:
        'idirIaAnalyst.categories.initiativeAgreements.submissionReturned'
    }
  }

  return <NotificationSettingsForm categories={categories} />
}

export default IDIRIAAnalystNotificationSettings
