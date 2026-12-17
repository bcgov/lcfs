import { Buffer } from 'buffer'
import { loadFeatureFlagOverrides } from '@/utils/featureFlagOverrides'

declare global {
  interface Window {
    Buffer: typeof Buffer
  }
}

if (!window.Buffer) window.Buffer = Buffer

const root = document.getElementById('root')

// Apply System Admin feature flag overrides before the app's modules load:
// route tables and other module-level code read flags as they are imported.
const start = async (container: HTMLElement) => {
  await loadFeatureFlagOverrides()
  const { renderApp } = await import('./root')
  renderApp(container)
}

if (root) {
  void start(root)
}
