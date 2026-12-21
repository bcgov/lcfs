import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import Divider from '@mui/material/Divider'

import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import BCWidgetCard from '@/components/BCWidgetCard/BCWidgetCard'
import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'
import withRole from '@/utils/withRole'

import { AgreementEditForm } from './components/AgreementEditForm'
import InitiativeAgreementTabs from './components/InitiativeAgreementTabs'

// The new-agreement page. Save creates a Draft and opens its page.
const NewInitiativeAgreementBase = () => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const navigate = useNavigate()

  return (
    <BCBox>
      <InitiativeAgreementTabs />
      <BCTypography
        variant="h5"
        color="primary"
        data-test="new-initiative-agreement-title"
      >
        {t('initiativeAgreement:create.pageTitle')}
      </BCTypography>
      <Divider sx={{ mt: 2, mb: 3 }} />

      <BCWidgetCard
        title={t('initiativeAgreement:detail.agreementHeader')}
        color="nav"
        data-test="new-initiative-agreement-section"
        content={
          <BCBox p={1}>
            <AgreementEditForm
              onCancel={() => navigate(ROUTES.INITIATIVE_AGREEMENTS.LIST)}
              onSaved={(code, created) =>
                navigate(
                  ROUTES.INITIATIVE_AGREEMENTS.VIEW.replace(
                    ':initiativeAgreementId',
                    String(created.initiativeAgreementId)
                  ),
                  {
                    state: {
                      message: t('initiativeAgreement:create.created', {
                        code
                      }),
                      severity: 'success'
                    }
                  }
                )
              }
            />
          </BCBox>
        }
      />
    </BCBox>
  )
}

// Only roles that can create an agreement get the page.
export const NewInitiativeAgreement = withRole(
  NewInitiativeAgreementBase,
  [roles.ia_analyst, roles.ia_manager, roles.director],
  ROUTES.INITIATIVE_AGREEMENTS.LIST
)
NewInitiativeAgreement.displayName = 'NewInitiativeAgreement'
