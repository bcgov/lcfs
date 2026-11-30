import BCTypography from '@/components/BCTypography'
import { useTranslation } from 'react-i18next'
import { ChargingSiteCard } from './components/ChargingSiteCard'
import { ChargingSiteDocument } from './components/ChargingSiteDocument'
import { ChargingSiteFSEGrid } from './components/ChargingSiteFSEGrid'
import { useGetChargingSiteById } from '@/hooks/useChargingSite'
import { useParams } from 'react-router-dom'
import { BCAlert2 } from '@/components/BCAlert'
import { useEffect, useRef, useState } from 'react'
import Loading from '@/components/Loading'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { govRoles } from '@/constants/roles'
import type { BCAlert2Handle } from '@/components/BCAlert/BCAlert2'
import type { ChargingSiteRecord } from './types'
import axios from 'axios'

export const ViewChargingSite = () => {
  const { t } = useTranslation('chargingSite')
  const alertRef = useRef<BCAlert2Handle | null>(null)
  const [historyMode, setHistoryMode] = useState(false)
  const { siteId } = useParams()
  const {
    data: currentUser,
    isLoading: isCurrentUserLoading,
    hasRoles,
    hasAnyRole
  } = useCurrentUser()
  const {
    data: chargingSiteData,
    isLoading,
    isError,
    error,
    refetch
  } = useGetChargingSiteById(siteId, { historyMode })
  const siteData = chargingSiteData as ChargingSiteRecord | undefined
  const errorMessage =
    (axios.isAxiosError(error) ? error.response?.data?.detail : undefined) ||
    (error instanceof Error ? error.message : undefined) ||
    t('error')
  useEffect(() => {
    if (isError) {
      alertRef.current?.triggerAlert?.({
        message: errorMessage,
        severity: 'error'
      })
    }
  }, [errorMessage, isError])

  if (isLoading || isCurrentUserLoading) {
    return <Loading />
  }
  const isIDIR = hasAnyRole(...govRoles)

  return isError ? (
    <BCAlert2 noFade ref={alertRef} />
  ) : (
    <div data-test="view-charging-site-fse">
      <BCAlert2 dismissible={true} ref={alertRef} data-test="alert-box" />
      <BCTypography variant="h5" color="primary">
        {isIDIR ? t('idirSitetitle') : t('viewTitle')}
      </BCTypography>
      <ChargingSiteCard
        data={siteData!}
        hasAnyRole={hasAnyRole}
        hasRoles={hasRoles}
        isIDIR={isIDIR}
        historyMode={historyMode}
        onHistoryModeChange={setHistoryMode}
        refetch={refetch}
        alertRef={alertRef}
      />
      <ChargingSiteDocument attachments={siteData?.documents} />
      <ChargingSiteFSEGrid
        hasAnyRole={hasAnyRole}
        hasRoles={hasRoles}
        historyMode={historyMode}
        isIDIR={isIDIR}
        currentUser={currentUser}
      />
    </div>
  )
}
