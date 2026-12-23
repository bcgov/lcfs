import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'

const packageJson = JSON.parse(
  await readFile(new URL('../package.json', import.meta.url))
)
const lock = JSON.parse(
  await readFile(new URL('../package-lock.json', import.meta.url))
)

function isAtLeast(version, minimum) {
  const parsedVersion = version.split('.').map(Number)
  const parsedMinimum = minimum.split('.').map(Number)

  for (let index = 0; index < parsedMinimum.length; index += 1) {
    if (parsedVersion[index] !== parsedMinimum[index]) {
      return parsedVersion[index] > parsedMinimum[index]
    }
  }

  return true
}

test('spreadsheet support uses the patched SheetJS vendor build', () => {
  assert.match(
    packageJson.dependencies.xlsx,
    /^https:\/\/cdn\.sheetjs\.com\/xlsx-/
  )
  assert.match(
    lock.packages['node_modules/xlsx'].resolved,
    /^https:\/\/cdn\.sheetjs\.com\/xlsx-/
  )
  const version = lock.packages['node_modules/xlsx'].version
  assert.ok(
    isAtLeast(version, '0.20.2'),
    `Expected SheetJS >= 0.20.2, received ${version}`
  )
})

test('rich text editor resolves Quill Next through the maintained React wrapper', () => {
  assert.ok(packageJson.dependencies['react-quill-new'])
  assert.equal(packageJson.dependencies['react-quill'], undefined)
  assert.match(packageJson.dependencies.quill, /^npm:quill-next@/)
  assert.ok(packageJson.dependencies['quill-next'])
  assert.equal(
    packageJson.overrides['react-quill-new'].quill,
    packageJson.dependencies.quill
  )
  for (const name of ['quill', 'quill-next']) {
    const { version, resolved } = lock.packages[`node_modules/${name}`]
    assert.ok(
      isAtLeast(version, '2.2.6'),
      `Expected ${name} >= 2.2.6, received ${version}`
    )
    assert.match(resolved, /\/quill-next\/-\/quill-next-[^/]+\.tgz$/)
  }
  assert.equal(lock.packages['node_modules/react-quill'], undefined)
  assert.equal(
    lock.packages['node_modules/react-quill-new/node_modules/quill'],
    undefined
  )
})

test('React Router resolves to a release patched for the high severity advisory', () => {
  const version = lock.packages['node_modules/react-router'].version
  assert.ok(
    isAtLeast(version, '7.18.5'),
    `Expected react-router >= 7.18.5, received ${version}`
  )
})

test('axios follow redirects resolve to the patched advisory release', () => {
  const followRedirects = lock.packages['node_modules/follow-redirects']

  assert.ok(
    followRedirects,
    'Expected node_modules/follow-redirects in lockfile'
  )
  assert.ok(
    isAtLeast(followRedirects.version, '1.16.2'),
    `Expected follow-redirects >= 1.16.2, received ${followRedirects.version}`
  )
})

test('Axios resolves to a release patched for fetch signal cleanup', () => {
  const version = lock.packages['node_modules/axios']?.version

  assert.ok(version, 'Expected node_modules/axios in lockfile')
  assert.ok(
    isAtLeast(version, '1.21.0'),
    `Expected Axios >= 1.21.0, received ${version}`
  )
})

test('the root minimatch override and resolution are patched', () => {
  const override = packageJson.overrides?.minimatch
  const minimatch = lock.packages['node_modules/minimatch']

  assert.equal(typeof override, 'string', 'Expected a root minimatch override')
  assert.ok(
    isAtLeast(override, '11.0.10'),
    `Expected root minimatch override >= 11.0.10, received ${override}`
  )
  assert.ok(minimatch, 'Expected node_modules/minimatch in lockfile')
  assert.ok(
    isAtLeast(minimatch.version, '11.0.10'),
    `Expected root minimatch resolution >= 11.0.10, received ${minimatch.version}`
  )
})

test('DOMPurify resolves to a release patched for the template bypass advisory', () => {
  const version = lock.packages['node_modules/dompurify']?.version

  assert.ok(version, 'Expected node_modules/dompurify in lockfile')
  assert.ok(
    isAtLeast(version, '3.5.0'),
    `Expected DOMPurify >= 3.5.0, received ${version}`
  )
})

test('PapaParse resolves to a release patched for quoted CSV denial of service', () => {
  const version = lock.packages['node_modules/papaparse']?.version

  assert.ok(version, 'Expected node_modules/papaparse in lockfile')
  assert.ok(
    isAtLeast(version, '5.7.1'),
    `Expected PapaParse >= 5.7.1, received ${version}`
  )
})
