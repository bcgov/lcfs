import React, { useEffect, useState } from 'react'
import { MapContainer, useMap, Marker, Popup, TileLayer } from 'react-leaflet'
import MarkerClusterGroup from '@/components/MarkerClusterGroup'
import { createPortal } from 'react-dom'
import L, { Control, DomEvent, DomUtil } from 'leaflet'
import Paper from '@mui/material/Paper'
import Chip from '@mui/material/Chip'
import IconButton from '@mui/material/IconButton'
import Dialog from '@mui/material/Dialog'
import DialogContent from '@mui/material/DialogContent'
import DialogTitle from '@mui/material/DialogTitle'
import Box from '@mui/material/Box'
import Slide from '@mui/material/Slide'
import useTheme from '@mui/material/styles/useTheme'
import useMediaQuery from '@mui/material/useMediaQuery'
import Link from '@mui/material/Link'
import FullscreenIcon from '@mui/icons-material/Fullscreen'
import FullscreenExitIcon from '@mui/icons-material/FullscreenExit'
import CloseIcon from '@mui/icons-material/Close'
import OpenInNewIcon from '@mui/icons-material/OpenInNew'
import BCTypography from '@/components/BCTypography'
import { fixLeafletIcons, markerIcons } from './utils'
import 'leaflet/dist/leaflet.css'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'
import { ROUTES } from '@/routes/routes'
import colors from '@/themes/base/colors'
import type { ReactNode, ComponentType, MouseEvent } from 'react'
import type { SlideProps } from '@mui/material/Slide'
import type { ControlPosition, LatLngExpression } from 'leaflet'
import type { ChargingSiteRecord } from '../types'

interface SiteMapProps {
  sites?: ChargingSiteRecord[] | ChargingSiteRecord
  showLegend?: boolean
  isFullscreen?: boolean
  height?: number | string
  width?: number | string
  showFullscreenButton?: boolean
}

interface SiteListProps extends Omit<SiteMapProps, 'sites'> {
  sites: ChargingSiteRecord[]
  isFullscreen: boolean
  showLegend: boolean
}

interface MapControlProps {
  position?: ControlPosition
  disableClickPropagation?: boolean
  children: ReactNode
}

// Fix Leaflet icon issue
fixLeafletIcons()

// Cluster styling (matching FSE map)
const CLUSTER_STYLES = `
  .charging-site-marker-cluster {
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 3px;
    font-weight: 600;
    font-family: 'BCSans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: white;
    background: #003366;
    border: 2px solid white;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    cursor: pointer;
    transition: all 0.15s ease;
  }
  .charging-site-marker-cluster:hover {
    transform: scale(1.05);
    background: #002147;
  }
  .cs-cluster-sm { width: 32px; height: 32px; font-size: 12px; }
  .cs-cluster-md { width: 40px; height: 40px; font-size: 13px; }
  .cs-cluster-lg { width: 48px; height: 48px; font-size: 14px; }
  .cs-cluster-xl { width: 56px; height: 56px; font-size: 15px; }
`

// Inject cluster styles
if (typeof document !== 'undefined') {
  const styleId = 'charging-site-cluster-styles'
  if (!document.getElementById(styleId)) {
    const style = document.createElement('style')
    style.id = styleId
    style.textContent = CLUSTER_STYLES
    document.head.appendChild(style)
  }
}

// Slide transition for the dialog
const Transition = React.forwardRef<HTMLElement, SlideProps>(
  function Transition(props, ref) {
    return <Slide direction="up" ref={ref} {...props} />
  }
)

// Custom Control component using React portals
const MapControl = ({
  position = 'topright',
  disableClickPropagation = false,
  children
}: MapControlProps) => {
  const [container, setContainer] = useState<HTMLElement | null>(null)
  const map = useMap()

  useEffect(() => {
    // Create a new map control
    const mapControl = new Control({ position })

    mapControl.onAdd = () => {
      const section = DomUtil.create('section')

      if (disableClickPropagation) {
        DomEvent.disableClickPropagation(section)
        DomEvent.disableScrollPropagation(section)
      }

      setContainer(section)
      return section
    }

    mapControl.onRemove = () => {
      setContainer(null)
    }

    // Add the control to the map
    map.addControl(mapControl)

    // Cleanup function
    return () => {
      map.removeControl(mapControl)
    }
  }, [map, position, disableClickPropagation])

  // Use createPortal to render React components inside the Leaflet control
  return container ? createPortal(children, container) : null
}

// Fullscreen toggle control
const FullscreenControl = ({
  onToggleFullscreen,
  isFullscreen
}: {
  onToggleFullscreen: () => void
  isFullscreen: boolean
}) => {
  return (
    <MapControl position="topleft" disableClickPropagation={true}>
      <Paper elevation={2} sx={{ display: 'flex' }}>
        <IconButton
          onClick={onToggleFullscreen}
          size="small"
          sx={{
            p: 1,
            backgroundColor: 'white',
            '&:hover': {
              backgroundColor: '#f5f5f5'
            }
          }}
          title={isFullscreen ? 'Exit Fullscreen' : 'Enter Fullscreen'}
        >
          {isFullscreen ? <FullscreenExitIcon /> : <FullscreenIcon />}
        </IconButton>
      </Paper>
    </MapControl>
  )
}

// Component to fit the map bounds when locations change
const MapBoundsHandler = ({ sites }: SiteListProps) => {
  const map = useMap()

  useEffect(() => {
    if (sites && sites.length > 0) {
      const validSites = sites.filter(
        (site) =>
          site.latitude != null &&
          site.longitude != null &&
          !isNaN(Number(site.latitude)) &&
          !isNaN(Number(site.longitude)) &&
          Math.abs(Number(site.latitude)) <= 90 &&
          Math.abs(Number(site.longitude)) <= 180
      )

      if (validSites.length === 1) {
        // Single site - center on it with reasonable zoom
        map.setView(
          [Number(validSites[0].latitude), Number(validSites[0].longitude)],
          10
        )
      } else if (validSites.length > 1) {
        // Multiple sites - fit bounds to show all
        const bounds: Array<[number, number]> = validSites.map((site) => [
          Number(site.latitude),
          Number(site.longitude)
        ])
        map.fitBounds(bounds, { padding: [50, 50] })
      }
    }
  }, [map, sites])

  // Trigger map resize when container changes
  useEffect(() => {
    const timer = setTimeout(() => {
      map.invalidateSize()
    }, 100)

    return () => clearTimeout(timer)
  }, [map])

  return null
}

// Legend component
const ChargingSitesLegend = ({ sites, isFullscreen }: SiteListProps) => {
  useTranslation(['chargingSite'])
  const validSites = sites.filter(
    (site) =>
      site.latitude != null &&
      site.longitude != null &&
      !isNaN(Number(site.latitude)) &&
      !isNaN(Number(site.longitude)) &&
      Math.abs(Number(site.latitude)) <= 90 &&
      Math.abs(Number(site.longitude)) <= 180
  )

  const invalidSites = sites.filter(
    (site) =>
      site.latitude == null ||
      site.longitude == null ||
      isNaN(Number(site.latitude)) ||
      isNaN(Number(site.longitude)) ||
      Math.abs(Number(site.latitude)) > 90 ||
      Math.abs(Number(site.longitude)) > 180
  )

  // Get unique statuses for legend
  const statusCounts = validSites.reduce<Record<string, number>>(
    (acc, site) => {
      const status = site.status?.status || 'Unknown'
      acc[status] = (acc[status] || 0) + 1
      return acc
    },
    {}
  )

  const getStatusColor = (status: string) => {
    switch (status?.toLowerCase()) {
      case 'validated':
        return colors.badgeColors.success.background // Green
      case 'draft':
        return colors.badgeColors.info.background // Blue
      case 'submitted':
        return colors.badgeColors.warning.background // Orange
      case 'decommissioned':
        return '#f44336' // Red
      default:
        return '#9e9e9e' // Grey
    }
  }

  return (
    <MapControl position="topright" disableClickPropagation={true}>
      <Paper
        elevation={3}
        sx={{
          p: 2,
          minWidth: isFullscreen ? 300 : 250,
          maxWidth: isFullscreen ? 400 : 350,
          maxHeight: isFullscreen ? '80vh' : '60vh',
          overflow: 'auto'
        }}
      >
        <BCTypography variant="h6" fontWeight="bold" gutterBottom>
          Charging sites
        </BCTypography>

        <BCTypography variant="caption" component="div" sx={{ mb: 2 }}>
          Total Sites: {sites.length}
          {validSites.length < sites.length && (
            <span style={{ color: '#f44336' }}>
              {' '}
              ({invalidSites.length} invalid coordinates)
            </span>
          )}
        </BCTypography>

        {Object.keys(statusCounts).length > 0 && (
          <>
            <BCTypography variant="caption" fontWeight="bold" gutterBottom>
              Status Distribution:
            </BCTypography>
            {Object.entries(statusCounts).map(([status, count]) => (
              <div
                key={status}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  marginBottom: '4px'
                }}
              >
                <div
                  style={{
                    width: '12px',
                    height: '12px',
                    backgroundColor: getStatusColor(status),
                    borderRadius: '50%',
                    marginRight: '8px'
                  }}
                />
                <BCTypography variant="caption" component="span">
                  {status}: {count}
                </BCTypography>
              </div>
            ))}
          </>
        )}

        {invalidSites.length > 0 && (
          <>
            <BCTypography
              variant="caption"
              fontWeight="bold"
              sx={{ mt: 2, color: '#f44336' }}
            >
              Sites with Invalid Coordinates:
            </BCTypography>
            {invalidSites.map((site, index) => (
              <BCTypography
                key={site.chargingSiteId || index}
                variant="caption"
                component="div"
                sx={{ color: '#f44336' }}
              >
                • {site.siteName}
              </BCTypography>
            ))}
          </>
        )}
      </Paper>
    </MapControl>
  )
}

// Individual marker component
const ChargingSiteMarker = ({
  site,
  isFullscreen
}: {
  site: ChargingSiteRecord
  isFullscreen: boolean
}) => {
  const { t } = useTranslation('chargingSite')
  const navigate = useNavigate()

  // Skip invalid coordinates
  if (
    site.latitude == null ||
    site.longitude == null ||
    isNaN(Number(site.latitude)) ||
    isNaN(Number(site.longitude)) ||
    Math.abs(Number(site.latitude)) > 90 ||
    Math.abs(Number(site.longitude)) > 180
  ) {
    return null
  }

  const position: LatLngExpression = [
    Number(site.latitude),
    Number(site.longitude)
  ]

  // Handle click to navigate to site page
  const handleOpenSiteInfo = (e: MouseEvent<HTMLButtonElement>) => {
    e.preventDefault()
    const sitePath = ROUTES.REPORTS.CHARGING_SITE.VIEW.replace(
      ':siteId',
      String(site.chargingSiteId)
    )
    navigate(sitePath)
  }

  // Determine marker color based on status
  const getMarkerIcon = (status?: string) => {
    switch (status?.toLowerCase()) {
      case 'validated':
        return markerIcons.green
      case 'draft':
      case 'updated':
        return markerIcons.default
      case 'submitted':
        return markerIcons.orange
      case 'decommissioned':
        return markerIcons.red
      default:
        return markerIcons.grey
    }
  }

  const getStatusColor = (status?: string) => {
    switch (status?.toLowerCase()) {
      case 'validated':
        return colors.badgeColors.success.background
      case 'updated':
      case 'draft':
        return colors.badgeColors.info.background
      case 'submitted':
        return colors.badgeColors.warning.background
      case 'decommissioned':
        return '#f44336'
      default:
        return '#9e9e9e'
    }
  }

  const googleMapsUrl = `https://www.google.com/maps?q=${site.latitude},${site.longitude}`

  const markerIcon = getMarkerIcon(site.status?.status)

  return (
    <Marker key={site.chargingSiteId} position={position} icon={markerIcon}>
      <Popup maxWidth={isFullscreen ? 350 : 250}>
        <div style={{ maxWidth: isFullscreen ? 300 : 200 }}>
          {/* Site Header with Status Chip */}
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'flex-start',
              gap: '8px',
              marginBottom: '12px'
            }}
          >
            <BCTypography
              variant="caption"
              fontWeight="bold"
              component="div"
              sx={{ flex: 1, minWidth: 0 }}
            >
              {site.siteName}
            </BCTypography>

            <Chip
              label={site.status?.status || 'Unknown'}
              size="small"
              sx={{
                backgroundColor: getStatusColor(site.status?.status),
                color: 'white',
                flexShrink: 0,
                fontSize: '0.65rem',
                height: '20px'
              }}
            />
          </div>

          {/* Organization */}
          <BCTypography variant="caption" component="div" sx={{ mb: 1 }}>
            <strong>{t('cardLabels.organization')}:</strong>{' '}
            {site.organization?.name || 'Unknown'}
          </BCTypography>

          {/* Site Code */}
          {site.siteCode && (
            <BCTypography variant="caption" component="div" sx={{ mb: 1 }}>
              <strong>{t('cardLabels.siteNum')}:</strong> {site.siteCode}
            </BCTypography>
          )}

          {/* Address */}
          <BCTypography variant="caption" component="div" sx={{ mb: 1 }}>
            <strong>{t('cardLabels.siteAddr')}:</strong> {site.streetAddress}
            {site.city && `, ${site.city}`}
            {site.postalCode && ` ${site.postalCode}`}
          </BCTypography>

          {/* Coordinates */}
          <BCTypography variant="caption" component="div" sx={{ mb: 2 }}>
            <strong>{t('cardLabels.coordinates')}:</strong>{' '}
            {Number(site.latitude).toFixed(6)},{' '}
            {Number(site.longitude).toFixed(6)}
          </BCTypography>

          {/* Intended Users */}
          {site.intendedUsers && site.intendedUsers.length > 0 && (
            <>
              <BCTypography
                variant="caption"
                fontWeight="bold"
                component="div"
                sx={{ mb: 1 }}
              >
                {t('cardLabels.intendedUserTypes')}:
              </BCTypography>
              {site.intendedUsers.map((user, index) => (
                <BCTypography
                  key={user.endUserTypeId || index}
                  variant="caption"
                  component="div"
                  sx={{ ml: 1 }}
                >
                  • {user.typeName}
                </BCTypography>
              ))}
            </>
          )}

          {/* Notes */}
          {site.notes && (
            <BCTypography
              variant="caption"
              component="div"
              sx={{ mt: 2, fontStyle: 'italic' }}
            >
              <strong>{t('cardLabels.notes')}:</strong> {site.notes}
            </BCTypography>
          )}

          {/* Dates */}
          {(site.createDate || site.updateDate) && (
            <BCTypography
              variant="caption"
              component="div"
              sx={{ mt: 2, color: '#666' }}
            >
              {site.createDate && (
                <>
                  {t('cardLabels.created')}:{' '}
                  {new Date(site.createDate).toLocaleDateString()}
                  {site.createUser && ` by ${site.createUser}`}
                  <br />
                </>
              )}
              {site.updateDate && (
                <>
                  {t('cardLabels.updated')}:{' '}
                  {new Date(site.updateDate).toLocaleDateString()}
                  {site.updateUser && ` by ${site.updateUser}`}
                </>
              )}
            </BCTypography>
          )}

          {/* Link to site info */}
          <Box
            sx={{
              mt: 2,
              pt: 2,
              borderTop: '1px solid #e0e0e0',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'flex-start',
              gap: 1
            }}
          >
            <Link
              component="button"
              variant="body2"
              onClick={handleOpenSiteInfo}
              sx={{
                cursor: 'pointer',
                textDecoration: 'none',
                color: 'primary.main',
                fontWeight: 600,
                fontSize: '0.75rem',
                '&:hover': {
                  textDecoration: 'underline'
                },
                '&:focus': {
                  outline: '2px solid',
                  outlineColor: 'primary.main',
                  outlineOffset: '2px',
                  borderRadius: '2px'
                }
              }}
              aria-label={`Open detailed information for ${site.siteName}`}
            >
              View full site info →
            </Link>
            <Link
              href={googleMapsUrl}
              target="_blank"
              rel="noopener noreferrer"
              sx={{ textDecoration: 'none', width: '100%' }}
              aria-label={`Open ${site.siteName} in Google Maps`}
            >
              <Chip
                label="Open in Google Maps"
                size="small"
                clickable
                icon={<OpenInNewIcon sx={{ fontSize: '14px !important' }} />}
                sx={{
                  backgroundColor: '#f6f8fcff',
                  color: 'white',
                  '&:hover': {
                    backgroundColor: '#aec7fcff'
                  }
                }}
              />
            </Link>
          </Box>
        </div>
      </Popup>
    </Marker>
  )
}

// Cluster icon function (matching FSE map style)
const createClusterIcon = (cluster: { getChildCount: () => number }) => {
  const count = cluster.getChildCount()
  let cls = 'cs-cluster-sm'
  let size = 32

  // Scale cluster size based on count
  if (count >= 50) {
    cls = 'cs-cluster-xl'
    size = 56
  } else if (count >= 20) {
    cls = 'cs-cluster-lg'
    size = 48
  } else if (count >= 5) {
    cls = 'cs-cluster-md'
    size = 40
  }

  return L.divIcon({
    html: `<div class="charging-site-marker-cluster ${cls}">${count}</div>`,
    className: '',
    iconSize: L.point(size, size, true)
  })
}

const TypedMarkerClusterGroup = MarkerClusterGroup as ComponentType<{
  children?: ReactNode
  chunkedLoading?: boolean
  iconCreateFunction?: (cluster: { getChildCount: () => number }) => L.DivIcon
  maxClusterRadius?: number
  spiderfyOnMaxZoom?: boolean
  showCoverageOnHover?: boolean
  zoomToBoundsOnClick?: boolean
  animate?: boolean
}>

// Map content component (extracted for reuse)
const MapContent = ({ sites, showLegend, isFullscreen }: SiteListProps) => {
  const sitesArray = sites

  return (
    <>
      <TileLayer
        attribution='Map data &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />

      <MapBoundsHandler
        sites={sitesArray}
        isFullscreen={isFullscreen}
        showLegend={showLegend}
      />

      {showLegend && (
        <ChargingSitesLegend
          sites={sitesArray}
          isFullscreen={isFullscreen}
          showLegend={showLegend}
        />
      )}

      {/* Render markers for all valid sites with clustering */}
      <TypedMarkerClusterGroup
        chunkedLoading
        iconCreateFunction={createClusterIcon}
        maxClusterRadius={50}
        spiderfyOnMaxZoom
        showCoverageOnHover={false}
        zoomToBoundsOnClick
        animate
      >
        {sitesArray.map((site, index) => (
          <ChargingSiteMarker
            key={site.chargingSiteId || `site-${index}`}
            site={site}
            isFullscreen={isFullscreen}
          />
        ))}
      </TypedMarkerClusterGroup>
    </>
  )
}

// Main charging sites map component
const ChargingSitesMap = ({
  sites = [],
  height = 600,
  width = '100%',
  showLegend = true,
  showFullscreenButton = true
}: SiteMapProps) => {
  const [isFullscreen, setIsFullscreen] = useState(false)
  const theme = useTheme()
  useMediaQuery(theme.breakpoints.down('sm'))

  // Ensure sites is always an array
  const sitesArray: ChargingSiteRecord[] = Array.isArray(sites)
    ? sites
    : sites
      ? [sites]
      : []

  // Default center (BC center)
  const defaultCenter: LatLngExpression = [53.7267, -127.6476]
  const defaultZoom = 6

  const handleToggleFullscreen = () => {
    setIsFullscreen(!isFullscreen)
  }

  const handleCloseFullscreen = () => {
    setIsFullscreen(false)
  }

  // Handle escape key
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && isFullscreen) {
        setIsFullscreen(false)
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [isFullscreen])

  if (sitesArray.length < 1) {
    return <></>
  }
  return (
    <>
      {/* Normal view */}
      <Paper
        elevation={3}
        sx={{ height, width, overflow: 'hidden', position: 'relative' }}
      >
        <MapContainer
          center={defaultCenter}
          zoom={defaultZoom}
          style={{ height: '100%', width: '100%' }}
        >
          <MapContent
            sites={sitesArray}
            showLegend={showLegend}
            isFullscreen={false}
          />

          {showFullscreenButton && (
            <FullscreenControl
              onToggleFullscreen={handleToggleFullscreen}
              isFullscreen={false}
            />
          )}
        </MapContainer>
      </Paper>

      {/* Floating dialog */}
      <Dialog
        open={isFullscreen}
        onClose={handleCloseFullscreen}
        maxWidth="lg"
        fullWidth
        TransitionComponent={Transition}
        BackdropProps={{
          sx: {
            backgroundColor: 'rgba(0, 0, 0, 0.3)' // Semi-transparent backdrop
          }
        }}
        PaperProps={{
          sx: {
            width: '90vw',
            height: '85vh',
            maxWidth: '1400px',
            maxHeight: '900px',
            margin: 'auto',
            backgroundColor: '#f5f5f5',
            backgroundImage: 'none',
            borderRadius: 2,
            boxShadow: 24
          }
        }}
      >
        <DialogTitle
          sx={{
            p: 2,
            backgroundColor: 'white',
            borderBottom: '1px solid #e0e0e0',
            borderRadius: '8px 8px 0 0',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}
        >
          <BCTypography variant="h6" component="div">
            Charging Sites Map - Expanded View
          </BCTypography>
          <IconButton
            onClick={handleCloseFullscreen}
            size="small"
            sx={{ color: 'grey.500' }}
          >
            <CloseIcon />
          </IconButton>
        </DialogTitle>

        <DialogContent sx={{ p: 0, height: 'calc(100% - 64px)' }}>
          <Box sx={{ height: '100%', width: '100%' }}>
            <MapContainer
              center={defaultCenter}
              zoom={defaultZoom}
              style={{ height: '100%', width: '100%' }}
            >
              <MapContent
                sites={sitesArray}
                showLegend={showLegend}
                isFullscreen={true}
              />

              <FullscreenControl
                onToggleFullscreen={handleCloseFullscreen}
                isFullscreen={true}
              />
            </MapContainer>
          </Box>
        </DialogContent>
      </Dialog>
    </>
  )
}

export default ChargingSitesMap
