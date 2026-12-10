import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'

import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import { faCirclePlus } from '@fortawesome/free-solid-svg-icons'

import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import { Role } from '@/components/Role'
import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'

// Opens the new-agreement page from the index.
export const NewAgreementButton = () => {
  const { t } = useTranslation(['initiativeAgreement'])
  const navigate = useNavigate()

  return (
    <Role roles={[roles.ia_analyst, roles.ia_manager, roles.director]}>
      <BCButton
        type="button"
        variant="contained"
        color="primary"
        size="small"
        startIcon={
          <FontAwesomeIcon icon={faCirclePlus} className="small-icon" />
        }
        data-test="create-agreement"
        onClick={() => navigate(ROUTES.INITIATIVE_AGREEMENTS.NEW)}
      >
        <BCTypography variant="subtitle2">
          {t('initiativeAgreement:create.button')}
        </BCTypography>
      </BCButton>
    </Role>
  )
}

export default NewAgreementButton
