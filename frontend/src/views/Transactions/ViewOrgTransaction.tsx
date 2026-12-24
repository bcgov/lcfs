import { useState, useEffect, useMemo, useRef } from 'react'
import { useParams, useLocation, useMatch } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAdminAdjustment } from '@/hooks/useAdminAdjustment'
import { useInitiativeAgreement } from '@/hooks/useInitiativeAgreement'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import { OrgTransactionDetails } from '@/views/Transactions/components'
import Loading from '@/components/Loading'
import { FloatingAlert } from '@/components/BCAlert'
import { isAxiosError } from 'axios'
import BCTypography from '@/components/BCTypography'
import {
  ADMIN_ADJUSTMENT,
  INITIATIVE_AGREEMENT
} from '@/views/Transactions/constants'

export const ViewOrgTransaction = () => {
  const { t } = useTranslation([
    'common',
    'adminadjustment',
    'initiativeagreement',
    'transaction'
  ])
  const alertRef = useRef<FloatingAlertHandle | null>(null)

  // Get transaction ID from URL parameters
  const { transactionId } = useParams()

  const location = useLocation()
  const routePathname = useMatch('*')?.pathname ?? location.pathname
  const [transactionType, setTransactionType] = useState<
    typeof ADMIN_ADJUSTMENT | typeof INITIATIVE_AGREEMENT | null
  >(null)

  // Effect to determine transaction type from URL
  useEffect(() => {
    const path = routePathname.toLowerCase()

    // Determine the transaction type based on URL path
    if (path.includes('org-admin-adjustment')) {
      setTransactionType(ADMIN_ADJUSTMENT)
    } else if (path.includes('org-initiative-agreement')) {
      setTransactionType(INITIATIVE_AGREEMENT)
    }
  }, [routePathname])

  // Choose the appropriate data hook based on transaction type
  const transactionDataHook =
    transactionType === ADMIN_ADJUSTMENT
      ? useAdminAdjustment
      : useInitiativeAgreement

  // Fetch transaction data
  const {
    data: transactionData,
    isLoading: isTransactionDataLoading,
    isError: isLoadingError,
    error
  } = transactionDataHook(transactionId, {
    enabled: !!transactionId && !!transactionType,
    retry: false,
    staleTime: 0,
    cacheTime: 0,
    keepPreviousData: false
  })

  useEffect(() => {
    if (isLoadingError) {
      const responseDetail = isAxiosError<{ detail?: string }>(error)
        ? error.response?.data?.detail
        : undefined
      alertRef.current?.triggerAlert({
        message: responseDetail || error.message,
        severity: 'error'
      })
    }
  }, [isLoadingError, error])

  // Memoized function to render transaction details based on data fetch status and type
  const renderTransactionDetails = useMemo(() => {
    if (isTransactionDataLoading) {
      return <Loading message={t('txn:loadingText')} />
    }

    if (isLoadingError) {
      return (
        <>
          <FloatingAlert ref={alertRef} data-test="alert-box" delay={10000} />
          <BCTypography color="error">
            {t(`${transactionType}:actionMsgs.errorRetrieval`)}
          </BCTypography>
        </>
      )
    }

    if (!transactionData || !transactionType) {
      return null
    }

    return (
      <OrgTransactionDetails
        transactionType={transactionType}
        transactionData={transactionData}
      />
    )
  }, [
    transactionType,
    isTransactionDataLoading,
    isLoadingError,
    transactionData,
    t
  ])

  return (
    <>
      {/* Render transaction details based on current state */}
      {renderTransactionDetails}
    </>
  )
}

export default ViewOrgTransaction
