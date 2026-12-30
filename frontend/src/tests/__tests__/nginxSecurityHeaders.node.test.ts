import { describe, it, expect } from 'vite-plus/test'
import { globSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

// LCFS-SEC-024: the SPA is served by nginx, which only set X-Frame-Options.
// These assertions fail against the pre-fix nginx.conf and pass once the
// security headers below are added at the http level.
const __dirname = path.dirname(fileURLToPath(import.meta.url))
const nginxConfPath = path.resolve(__dirname, '../../../nginx.conf')
const nginxConf = readFileSync(nginxConfPath, 'utf-8')

const extractDirective = (name: string): string => {
  const match = nginxConf.match(
    new RegExp(`add_header\\s+${name}\\s+"([^"]+)"\\s+always;`)
  )
  expect(match, `expected ${name} header to be configured`).not.toBeNull()
  return match![1]
}

const cspSources = (directive: string): string[] => {
  const policy = extractDirective('Content-Security-Policy')
    .split(';')
    .map((part) => part.trim().split(/\s+/))
    .find(([name]) => name === directive)
  expect(policy, `expected the CSP to set ${directive}`).toBeDefined()
  return policy!.slice(1)
}

const isAllowed = (directive: string, origin: string): boolean =>
  cspSources(directive).some((source) =>
    source.startsWith('https://*.')
      ? origin.startsWith('https://') &&
        origin.endsWith(source.slice('https://*'.length))
      : origin === source
  )

describe('nginx security headers (LCFS-SEC-024)', () => {
  it('sets a Content-Security-Policy without unsafe-inline/unsafe-eval scripts', () => {
    const csp = extractDirective('Content-Security-Policy')

    expect(csp).toContain("script-src 'self'")
    expect(csp).not.toMatch(/script-src[^;]*unsafe-inline/)
    expect(csp).not.toMatch(/script-src[^;]*unsafe-eval/)
    expect(csp).toContain("frame-ancestors 'self'")
  })

  it('allows blob: frames and objects for the in-app PDF preview only', () => {
    const csp = extractDirective('Content-Security-Policy')

    expect(csp).toMatch(/frame-src[^;]*\sblob:/)
    // object-src stays limited to blob: so no other plugin content can load.
    expect(csp).toContain('object-src blob:;')
  })

  it('allows every external image the app loads', () => {
    const srcDir = path.resolve(__dirname, '../..')
    const origins = new Set(
      globSync('**/*.{ts,tsx}', { cwd: srcDir })
        .filter((file) => !/__tests__|\.test\.|^tests\//.test(file))
        .flatMap(
          (file) =>
            readFileSync(path.join(srcDir, file), 'utf-8').match(
              /https:\/\/[^\s'"`]+\.(?:png|svg|jpe?g|gif|webp)\b/g
            ) ?? []
        )
        // Leaflet's {s} stands for a tile server subdomain.
        .map((url) => url.replace('{s}', 'a').split('/').slice(0, 3).join('/'))
    )

    // Guards against the scan silently matching nothing.
    expect(origins).toContain('https://a.tile.openstreetmap.org')
    expect(
      [...origins].filter((origin) => !isAllowed('img-src', origin))
    ).toEqual([])
  })

  it('allows API calls and API-hosted background images in every environment', () => {
    for (const origin of [
      'https://lcfs-backend-pr-1.apps.silver.devops.gov.bc.ca',
      'https://lcfs-backend-dev.apps.silver.devops.gov.bc.ca',
      'https://lcfs-backend-test.apps.silver.devops.gov.bc.ca',
      'https://lcfs-backend-prod.apps.silver.devops.gov.bc.ca'
    ]) {
      expect(isAllowed('connect-src', origin), origin).toBe(true)
      expect(isAllowed('img-src', origin), origin).toBe(true)
    }
  })

  it('allows the Keycloak host of every environment to be called and framed', () => {
    for (const origin of [
      'https://loginproxy.gov.bc.ca',
      'https://test.loginproxy.gov.bc.ca',
      'https://dev.loginproxy.gov.bc.ca'
    ]) {
      expect(isAllowed('connect-src', origin), origin).toBe(true)
      expect(isAllowed('frame-src', origin), origin).toBe(true)
    }
  })

  it('does not allow unrelated government sites', () => {
    for (const directive of ['connect-src', 'frame-src', 'img-src']) {
      expect(isAllowed(directive, 'https://www2.gov.bc.ca'), directive).toBe(
        false
      )
    }
    expect(cspSources('form-action')).toEqual(["'self'"])
  })

  it('sets Strict-Transport-Security with a long max-age and includeSubDomains', () => {
    const hsts = extractDirective('Strict-Transport-Security')

    const maxAgeMatch = hsts.match(/max-age=(\d+)/)
    expect(maxAgeMatch).not.toBeNull()
    expect(Number(maxAgeMatch![1])).toBeGreaterThanOrEqual(31536000) // >= 1 year
    expect(hsts).toContain('includeSubDomains')
  })

  it('sets X-Content-Type-Options to nosniff', () => {
    expect(nginxConf).toMatch(
      /add_header\s+X-Content-Type-Options\s+nosniff\s+always;/
    )
  })

  it('sets a Referrer-Policy', () => {
    expect(nginxConf).toMatch(
      /add_header\s+Referrer-Policy\s+strict-origin-when-cross-origin\s+always;/
    )
  })

  it('sets a minimal Permissions-Policy disabling unused sensitive APIs', () => {
    const permissionsPolicy = extractDirective('Permissions-Policy')

    expect(permissionsPolicy).toContain('geolocation=()')
    expect(permissionsPolicy).toContain('camera=()')
    expect(permissionsPolicy).toContain('microphone=()')
  })

  it('still sends X-Frame-Options for defense in depth', () => {
    expect(nginxConf).toMatch(
      /add_header\s+X-Frame-Options\s+SAMEORIGIN\s+always;/
    )
  })
})
