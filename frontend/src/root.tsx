import { KeycloakProvider } from '@/components/KeycloakProvider'
import { AuthorizationProvider } from '@/contexts/AuthorizationContext'
import { ErrorOverlay } from '@/components/ErrorOverlay/ErrorOverlay'
import theme from '@/themes'
import CssBaseline from '@mui/material/CssBaseline'
import ThemeProvider from '@mui/material/styles/ThemeProvider'
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider'
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFnsV3'
import { QueryClientProvider } from '@tanstack/react-query'
import { SnackbarProvider } from 'notistack'
import { createRoot } from 'react-dom/client'
import { queryClient } from './queryClient'
import App from './App'
import './i18n'

export const renderApp = (container: HTMLElement) => {
  createRoot(container).render(
    <main>
      <KeycloakProvider>
        <AuthorizationProvider>
          <QueryClientProvider client={queryClient}>
            <ThemeProvider theme={theme}>
              <LocalizationProvider dateAdapter={AdapterDateFns}>
                <SnackbarProvider>
                  <CssBaseline />
                  <ErrorOverlay />
                  <App />
                </SnackbarProvider>
              </LocalizationProvider>
            </ThemeProvider>
          </QueryClientProvider>
        </AuthorizationProvider>
      </KeycloakProvider>
    </main>
  )
}
