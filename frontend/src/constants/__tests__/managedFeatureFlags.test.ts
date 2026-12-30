import { describe, expect, it } from 'vite-plus/test'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { ADMIN_MANAGED_FEATURE_FLAGS } from '../config'

// The backend only accepts overrides for the flags in ManagedFeatureFlag. A flag
// the admin page shows that the backend does not know would fail with a 422 on
// save, so the two lists must match.
const __dirname = path.dirname(fileURLToPath(import.meta.url))
const schemaPath = path.resolve(
  __dirname,
  '../../../../backend/lcfs/web/api/feature_flag/schema.py'
)

const backendManagedFlags = (): string[] => {
  const schema = readFileSync(schemaPath, 'utf-8')
  const enumBody = schema
    .split('class ManagedFeatureFlag')[1]
    .split('\nclass ')[0]
  return [...enumBody.matchAll(/^\s+[A-Z0-9_]+ = "([^"]+)"$/gm)]
    .map((match) => match[1])
    .sort()
}

describe('admin-managed feature flags', () => {
  it('match ManagedFeatureFlag in the backend', () => {
    expect([...ADMIN_MANAGED_FEATURE_FLAGS].sort()).toEqual(
      backendManagedFlags()
    )
  })
})
