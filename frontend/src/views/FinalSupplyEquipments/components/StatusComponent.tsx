import Alert from '@mui/material/Alert'
import CircularProgress from '@mui/material/CircularProgress'
import BCTypography from '@/components/BCTypography'
import BCButton from '@/components/BCButton'
import type { GeofencingStatus as GeofencingState } from './types'

// Geofencing Status component
export const GeofencingStatus = ({
  status
}: {
  status?: GeofencingState | string | null
}) => {
  if (status === 'loading') {
    return (
      <Alert
        severity="info"
        sx={{ mb: 2 }}
        icon={<CircularProgress size={24} />}
      >
        <BCTypography variant="subtitle1" fontWeight="bold">
          Geofencing in progress...
        </BCTypography>
        <BCTypography variant="body2">
          Checking each location to determine if it&apos;s inside BC&apos;s
          boundaries.
        </BCTypography>
      </Alert>
    )
  }

  if (status === 'error') {
    return (
      <Alert severity="error" sx={{ mb: 2 }}>
        <BCTypography variant="subtitle1" fontWeight="bold">
          Geofencing error
        </BCTypography>
        <BCTypography variant="body2">
          There was an error checking location boundaries. Using fallback
          method.
        </BCTypography>
      </Alert>
    )
  }

  return null
}

// Summary of overlapping periods
interface OverlapStats {
  total: number
  overlapping: number
  nonOverlapping: number
  bcOverlapping: number
  nonBcOverlapping: number
}

export const OverlapSummary = ({
  overlapStats
}: {
  overlapStats: OverlapStats
}) => {
  return (
    <Alert
      severity={overlapStats.overlapping > 0 ? 'warning' : 'success'}
      sx={{ mb: 2 }}
    >
      <BCTypography variant="subtitle1" fontWeight="bold" gutterBottom>
        {overlapStats.overlapping > 0
          ? 'Period overlaps detected'
          : 'No period overlaps'}
      </BCTypography>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: '8px'
        }}
      >
        <BCTypography variant="body2">
          <strong>Total supply units:</strong> {overlapStats.total}
        </BCTypography>
        <BCTypography variant="body2">
          <strong>Units with overlaps:</strong> {overlapStats.overlapping}
        </BCTypography>
        <BCTypography variant="body2">
          <strong>Units without overlaps:</strong> {overlapStats.nonOverlapping}
        </BCTypography>
        <BCTypography variant="body2">
          <strong>BC units with overlaps:</strong> {overlapStats.bcOverlapping}
        </BCTypography>
        <BCTypography variant="body2">
          <strong>Outside BC with overlaps:</strong>{' '}
          {overlapStats.nonBcOverlapping}
        </BCTypography>
      </div>
    </Alert>
  )
}

// Loading and error states
export const LoadingState = () => (
  <Alert severity="info" icon={<CircularProgress size={24} />} sx={{ mb: 2 }}>
    Loading map data...
  </Alert>
)

export const ErrorState = ({
  error,
  refetch,
  resetGeofencing
}: {
  error?: { message?: string } | null
  refetch?: () => void
  resetGeofencing: () => void
}) => (
  <div>
    <Alert severity="error" sx={{ mb: 2 }}>
      <BCTypography variant="subtitle1" fontWeight="bold">
        Error: {error?.message || 'Failed to load data'}
      </BCTypography>
      <BCTypography variant="body2">
        Please ensure the API provides location data with latitude, longitude,
        and date fields.
      </BCTypography>
    </Alert>
    <BCButton
      variant="outlined"
      color="dark"
      onClick={() => {
        refetch!()
        resetGeofencing()
      }}
      sx={{ mb: 2 }}
    >
      Refresh map data
    </BCButton>
  </div>
)

export const NoDataState = ({
  refetch,
  resetGeofencing
}: {
  refetch?: () => void
  resetGeofencing: () => void
}) => (
  <div>
    <Alert severity="warning" sx={{ mb: 2 }}>
      <BCTypography variant="subtitle1" fontWeight="bold">
        No location data found
      </BCTypography>
      <BCTypography variant="body2">
        API should return data with the following fields:
      </BCTypography>
      <ul style={{ marginLeft: 20 }}>
        <li>serialNbr (for ID creation)</li>
        <li>streetAddress, city, postalCode (for location name)</li>
        <li>latitude and longitude</li>
        <li>supplyFromDate and supplyToDate</li>
      </ul>
    </Alert>
    <BCButton
      variant="outlined"
      color="dark"
      onClick={() => {
        refetch!()
        resetGeofencing()
      }}
      sx={{ mb: 2 }}
    >
      Refresh map data
    </BCButton>
  </div>
)
