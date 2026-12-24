import { useCallback, useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import Stack from '@mui/material/Stack'
import List from '@mui/material/List'
import ListItemButton from '@mui/material/ListItemButton'
import BCWidgetCard from '@/components/BCWidgetCard/BCWidgetCard'
import BCTypography from '@/components/BCTypography'
import Loading from '@/components/Loading'
import withRole from '@/utils/withRole'
import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'
import { useDirectorReviewCounts } from '@/hooks/useDashboard'
import { FILTER_KEYS } from '@/constants/common'
import { presetAwaitingDirector } from '@/views/InitiativeAgreements/directorReview'
import {
  COMPLIANCE_REPORT_STATUSES,
  TRANSACTION_STATUSES,
  TRANSFER_STATUSES,
  FUEL_CODE_STATUSES
} from '@/constants/statuses'
import { CountDisplay } from '../../CountDisplay'
import { countDigits } from '../../countDigits'

interface FilterConfig {
  route: string
  gridKey: string
  filter: string
}

interface ReviewItem {
  key: string
  text: string
  count: number
  open: () => void
}

// Constants for filter configurations
const FILTER_CONFIGS: Record<string, FilterConfig> = {
  transfers: {
    route: ROUTES.TRANSACTIONS.LIST,
    gridKey: FILTER_KEYS.TRANSACTIONS_GRID,
    filter: JSON.stringify({
      transactionType: {
        filterType: 'text',
        type: 'equals',
        filter: 'Transfer'
      },
      status: {
        filterType: 'text',
        type: 'equals',
        filter: TRANSFER_STATUSES.RECOMMENDED
      }
    })
  },
  complianceReports: {
    route: ROUTES.REPORTS.LIST,
    gridKey: FILTER_KEYS.COMPLIANCE_REPORT_GRID,
    filter: JSON.stringify({
      status: {
        filterType: 'text',
        type: 'equals',
        filter: COMPLIANCE_REPORT_STATUSES.RECOMMENDED_BY_MANAGER
      }
    })
  },
  initiativeAgreements: {
    route: ROUTES.TRANSACTIONS.LIST,
    gridKey: FILTER_KEYS.TRANSACTIONS_GRID,
    filter: JSON.stringify({
      transactionType: {
        filterType: 'text',
        type: 'equals',
        filter: 'Initiative Agreement'
      },
      status: {
        filterType: 'text',
        type: 'equals',
        filter: TRANSACTION_STATUSES.RECOMMENDED
      }
    })
  },
  adminAdjustments: {
    route: ROUTES.TRANSACTIONS.LIST,
    gridKey: FILTER_KEYS.TRANSACTIONS_GRID,
    filter: JSON.stringify({
      transactionType: {
        filterType: 'text',
        type: 'equals',
        filter: 'Admin Adjustment'
      },
      status: {
        filterType: 'text',
        type: 'equals',
        filter: TRANSACTION_STATUSES.RECOMMENDED
      }
    })
  },
  fuelCodes: {
    route: ROUTES.FUEL_CODES.LIST,
    gridKey: FILTER_KEYS.FUEL_CODES_GRID,
    filter: JSON.stringify({
      status: {
        filterType: 'text',
        type: 'equals',
        filter: FUEL_CODE_STATUSES.RECOMMENDED
      }
    })
  }
}

const styles = {
  cardContent: {
    '& .MuiCardContent-root': {
      padding: '16px'
    }
  },
  list: {
    maxWidth: '100%',
    padding: 0,
    '& .MuiListItemButton-root': {
      padding: '2px 0'
    }
  },
  link: {
    textDecoration: 'underline',
    '&:hover': {
      color: 'info.main'
    }
  }
}

const DirectorReviewCard = () => {
  const { t } = useTranslation(['dashboard'])
  const navigate = useNavigate()
  const { data: rawCounts, isLoading } = useDirectorReviewCounts()

  const handleNavigation = useCallback(
    (config: FilterConfig) => {
      sessionStorage.setItem(config.gridKey, config.filter)
      navigate(config.route)
    },
    [navigate]
  )

  // One counter width for the whole list, so its links line up (#4911).
  const digits = countDigits(
    rawCounts?.transfers,
    rawCounts?.complianceReports,
    rawCounts?.initiativeAgreements,
    rawCounts?.designatedActions,
    rawCounts?.adminAdjustments,
    rawCounts?.fuelCodes
  )

  const renderLinkWithCount = useCallback(
    (text: string, count: number | null | undefined, onClick: () => void) => (
      <>
        <CountDisplay count={count} digits={digits} />
        <BCTypography
          variant="body2"
          color="link"
          sx={styles.link}
          onClick={onClick}
        >
          {text}
        </BCTypography>
      </>
    ),
    [digits]
  )

  const reviewItems = useMemo(
    (): ReviewItem[] => [
      {
        key: 'transfers',
        text: t('dashboard:directorReview.transfersForReview'),
        count: rawCounts?.transfers || 0,
        open: () => handleNavigation(FILTER_CONFIGS.transfers)
      },
      {
        key: 'complianceReports',
        text: t('dashboard:directorReview.complianceReportsForReview'),
        count: rawCounts?.complianceReports || 0,
        open: () => handleNavigation(FILTER_CONFIGS.complianceReports)
      },
      {
        key: 'initiativeAgreements',
        text: t('dashboard:directorReview.initiativeAgreementsForReview'),
        count: rawCounts?.initiativeAgreements || 0,
        open: () => handleNavigation(FILTER_CONFIGS.initiativeAgreements)
      },
      {
        key: 'designatedActions',
        text: t('dashboard:directorReview.designatedActionsForReview'),
        count: rawCounts?.designatedActions || 0,
        open: () => {
          presetAwaitingDirector()
          navigate(ROUTES.INITIATIVE_AGREEMENTS.ACTIONS_LIST)
        }
      },
      {
        key: 'adminAdjustments',
        text: t('dashboard:directorReview.adminAdjustmentsForReview'),
        count: rawCounts?.adminAdjustments || 0,
        open: () => handleNavigation(FILTER_CONFIGS.adminAdjustments)
      },
      {
        key: 'fuelCodes',
        text: t('dashboard:directorReview.fuelCodesForReview'),
        count: rawCounts?.fuelCodes || 0,
        open: () => handleNavigation(FILTER_CONFIGS.fuelCodes)
      }
    ],
    [t, rawCounts, handleNavigation, navigate]
  )

  if (isLoading) {
    return (
      <BCWidgetCard
        component="div"
        title={t('dashboard:directorReview.title')}
        sx={styles.cardContent}
        content={
          <Loading message={t('dashboard:directorReview.loadingMessage')} />
        }
      />
    )
  }

  return (
    <BCWidgetCard
      component="div"
      title={t('dashboard:directorReview.title')}
      sx={styles.cardContent}
      content={
        <Stack spacing={1}>
          <BCTypography variant="body2" sx={{ marginBottom: 0 }}>
            {t('dashboard:directorReview.thereAre')}
          </BCTypography>
          <List component="div" sx={styles.list}>
            {reviewItems.map(({ key, text, count, open }) => (
              <ListItemButton key={key} component="a" onClick={open}>
                {renderLinkWithCount(text, count, open)}
              </ListItemButton>
            ))}
          </List>
        </Stack>
      }
    />
  )
}

const AllowedRoles = [roles.director]
const DirectorReviewWidgetWithRole = withRole(DirectorReviewCard, AllowedRoles)

export default DirectorReviewWidgetWithRole
