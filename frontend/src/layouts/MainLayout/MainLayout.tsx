import { useEffect } from 'react'
import {
  Navigate,
  Outlet,
  useLocation,
  useMatches,
  useNavigate
} from 'react-router-dom'
import { ROUTES } from '@/routes/routes'
import { FEATURE_FLAGS, isFeatureEnabled } from '@/constants/config'
import Container from '@mui/material/Container'
import Stack from '@mui/material/Stack'
import BCTypography from '@/components/BCTypography'
import Footer from '@/components/Footer'
import { RequireAuth } from '@/components/RequireAuth'
import { Navbar } from './components/Navbar'
import DisclaimerBanner from '@/components/DisclaimerBanner'
import Crumb from '@/layouts/MainLayout/components/Crumb'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useTranslation } from 'react-i18next'
import BCBox from '@/components/BCBox'
import { useLoadingStore } from '@/stores/useLoadingStore'
import Loading from '@/components/Loading'
import { useAuthorization } from '@/contexts/AuthorizationContext'
import { useAuth } from '@/hooks/useAuth'
import {
  canAccessApplicationRoute,
  getApplicationLandingRoute
} from '@/routes/routeAccess'

type RouteTitleResolver = (args: {
  params: Record<string, string | undefined>
  location: ReturnType<typeof useLocation>
}) => string | undefined

type RouteHandle = {
  title?: string | RouteTitleResolver | null
}

type MatchWithHandle = ReturnType<typeof useMatches>[number] & {
  handle?: RouteHandle
  params?: Record<string, string | undefined>
}

export const MainLayout = () => {
  const { refreshToken } = useAuth()
  const loading = useLoadingStore((state) => state.loading)
  const navigate = useNavigate()
  const { forbidden } = useAuthorization()
  const { t } = useTranslation()
  const { data: currentUser, isLoading: currentUserLoading } = useCurrentUser()
  const isGovernmentRole =
    currentUser?.roles?.some(
      (role: { name?: string | null }) => role.name === t('gov')
    ) ?? false
  const matches = useMatches()
  const location = useLocation()
  const currentMatch = matches[matches.length - 1] as
    | MatchWithHandle
    | undefined
  const handleTitle = currentMatch?.handle?.title
  const resolvedTitle =
    typeof handleTitle === 'function'
      ? handleTitle({
          params: currentMatch?.params || {},
          location
        })
      : handleTitle
  const pageTitle = resolvedTitle || 'LCFS'
  const routePathname = currentMatch?.pathname ?? location.pathname

  useEffect(() => {
    // If "forbidden" is set, go to unauthorized page (unless we're already there)
    if (forbidden && window.location.pathname !== ROUTES.AUTH.UNAUTHORIZED) {
      navigate(ROUTES.AUTH.UNAUTHORIZED)
    }
  }, [forbidden, navigate])

  useEffect(() => {
    refreshToken(true)
  }, [location.pathname, refreshToken])

  // Route root visitors to the public dashboard when enabled, else to login.
  const showCreditMarketLoginPage = isFeatureEnabled(
    FEATURE_FLAGS.CREDIT_MARKET_LOGIN_PAGE
  )
  const unauthRedirect =
    location.pathname === ROUTES.DASHBOARD && showCreditMarketLoginPage
      ? ROUTES.PUBLIC_DASHBOARD
      : ROUTES.AUTH.LOGIN

  const routeAccessPending = currentUserLoading
  const routeIsAuthorized =
    !routeAccessPending &&
    currentUser != null &&
    canAccessApplicationRoute(routePathname, currentUser)
  const unauthorizedRedirect =
    currentUser && location.pathname === ROUTES.DASHBOARD
      ? getApplicationLandingRoute(currentUser, {
          initiativeAgreements: isFeatureEnabled(
            FEATURE_FLAGS.INITIATIVE_AGREEMENTS
          ),
          lcjfip: isFeatureEnabled(FEATURE_FLAGS.LCJFIP)
        })
      : ROUTES.AUTH.UNAUTHORIZED

  return (
    <RequireAuth redirectTo={unauthRedirect}>
      <BCBox display="flex" flexDirection="column" minHeight="100vh">
        <BCTypography variant="h1" className="visually-hidden">
          {pageTitle}
        </BCTypography>
        <Navbar />
        {!routeAccessPending && !routeIsAuthorized ? (
          <Navigate to={unauthorizedRedirect} replace />
        ) : null}
        <Container
          maxWidth="lg"
          sx={{
            paddingY: '1rem',
            paddingX: '40px',
            flexGrow: 1,
            '@media (max-width: 920px)': {
              marginTop: '2rem'
            }
          }}
          disableGutters
        >
          <Stack spacing={2}>
            <BCBox mt={-2} size={12}>
              <Crumb />
            </BCBox>
            <BCBox
              elevation={5}
              sx={{
                padding: '1rem 0rem',
                minHeight: 'auto'
              }}
            >
              {routeAccessPending ? (
                <Loading />
              ) : routeIsAuthorized ? (
                <Outlet />
              ) : null}
            </BCBox>
            <BCBox px={0} size={12}>
              <DisclaimerBanner
                messages={[
                  t('layout.disclaimer.part1'),
                  !isGovernmentRole ? t('layout.disclaimer.part2') : undefined
                ]}
              />
            </BCBox>
          </Stack>
        </Container>
        <Footer />
      </BCBox>
      {loading && <Loading fixed />}
    </RequireAuth>
  )
}
