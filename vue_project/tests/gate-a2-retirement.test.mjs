import assert from 'node:assert/strict'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { extname, join, relative } from 'node:path'
import test from 'node:test'

const read = (path) => readFileSync(join(process.cwd(), path), 'utf8')
const walk = (directory) => readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
  const path = join(directory, entry.name)
  return entry.isDirectory() ? walk(path) : [path]
})

test('router exposes only the neutral dashboard and retained CodonW tool', () => {
  const router = read('src/router/index.js')

  assert.match(router, /path:\s*'\/dashboard'/)
  assert.match(router, /path:\s*'\/tools\/codonw'/)
  assert.match(router, /path:\s*'\/:pathMatch\(\.\*\)\*'/)

  for (const retiredPath of [
    '/accession-card', '/accession-detail', '/accession-map', '/assembly',
    '/annotation', '/data-overview', '/raw-data', '/transcriptome',
    '/genome-card', '/core-variable-blocks', '/codon-card', '/admin'
  ]) {
    assert.doesNotMatch(router, new RegExp(`path:\\s*['"]${retiredPath.replaceAll('/', '\\/')}`))
  }
})

test('active frontend sources do not call retired backend APIs', () => {
  const sourceRoot = join(process.cwd(), 'src')
  const files = walk(sourceRoot).filter((file) => {
    if (!['.vue', '.js', '.mjs'].includes(extname(file))) return false
    return !file.includes(join('i18n', 'locales'))
  })
  const retiredApi = /\/(?:gd\/api\/)?(?:files\/(?:accessions|assemblies|query|data-files)|warehouse\/dashboard|admin\/)/
  const matches = files.flatMap((file) => {
    const source = readFileSync(file, 'utf8')
    return retiredApi.test(source) ? [relative(sourceRoot, file)] : []
  })

  assert.deepEqual(matches, [])
})

test('legacy pages, components, services, and navigation helpers are removed', () => {
  for (const path of [
    'src/views/AccessionCard.vue',
    'src/views/AssemblyPortalView.vue',
    'src/views/AnnotationView.vue',
    'src/views/DataOverviewView.vue',
    'src/views/GenomeBrowserView.vue',
    'src/views/AdminDashboard.vue',
    'src/services/dataOverview.js',
    'src/services/dashboard.js',
    'src/config/dashboardSearch.js',
    'src/utils/jbrowseNavigation.js'
  ]) {
    assert.equal(existsSync(join(process.cwd(), path)), false, `${path} should be removed`)
  }
})

test('transition landing page does not query or imitate the future DataAsset UI', () => {
  const dashboard = read('src/views/DashboardHomeView.vue')

  assert.doesNotMatch(dashboard, /axios|fetchDashboard|featured_accessions|DataAsset/)
  assert.match(dashboard, /page\.transition\.title/)
  assert.match(dashboard, /to="\/tools\/codonw"/)
})
