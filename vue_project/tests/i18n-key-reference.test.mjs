import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { extname, join, relative } from 'node:path'
import { runInNewContext } from 'node:vm'
import test from 'node:test'

const readLocale = (filename, variableName) => {
  const source = readFileSync(join(process.cwd(), 'src', 'i18n', 'locales', filename), 'utf8')
  const marker = `const ${variableName} =`
  const start = source.indexOf(marker) + marker.length
  const end = source.lastIndexOf(`export default ${variableName}`)
  return runInNewContext(`(${source.slice(start, end).trim()})`)
}

const walk = (directory) => readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
  const path = join(directory, entry.name)
  return entry.isDirectory() ? walk(path) : [path]
})

const hasKey = (locale, key) => key.split('.').every((part) => {
  if (!locale || !Object.prototype.hasOwnProperty.call(locale, part)) return false
  locale = locale[part]
  return true
})

test('all static vue-i18n references resolve to locale keys', () => {
  const locale = readLocale('zh-CN.js', 'zhCN')
  const sourceRoot = join(process.cwd(), 'src')
  const files = walk(sourceRoot).filter((file) => ['.vue', '.js'].includes(extname(file)) && !file.includes(`${join('i18n', 'locales')}`))
  const missing = []

  for (const file of files) {
    const source = readFileSync(file, 'utf8')
    for (const match of source.matchAll(/(?:\$t|\bt)\(\s*['"]([^'"]+)['"]/g)) {
      if (!hasKey(locale, match[1])) missing.push(`${relative(sourceRoot, file)}: ${match[1]}`)
    }
  }

  assert.deepEqual(missing, [])
})

test('Chinese and English locale structures remain aligned', () => {
  const keys = (value, prefix = '') => Object.entries(value).flatMap(([key, child]) => {
    const path = prefix ? `${prefix}.${key}` : key
    return child && typeof child === 'object' ? keys(child, path) : [path]
  })

  const zhKeys = keys(readLocale('zh-CN.js', 'zhCN')).sort()
  const enKeys = keys(readLocale('en-US.js', 'enUS')).sort()
  assert.deepEqual(enKeys, zhKeys)
})
