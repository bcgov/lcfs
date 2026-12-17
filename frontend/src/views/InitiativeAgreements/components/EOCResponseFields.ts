import type { EOCResponseField } from './eocTypes'

export const EOC_RESPONSE_FIELDS: {
  key: EOCResponseField
  labelKey: string
}[] = [
  {
    key: 'summaryOfWorkCompleted',
    labelKey: 'initiativeAgreement:submission.summaryOfWorkCompleted'
  },
  {
    key: 'howEvidenceMeetsAgreementRequirements',
    labelKey: 'initiativeAgreement:submission.howEvidenceMeetsRequirements'
  },
  {
    key: 'exceptionsLimitationsAndContext',
    labelKey: 'initiativeAgreement:submission.exceptionsLimitationsContext'
  }
]
