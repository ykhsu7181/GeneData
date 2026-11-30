import test from 'node:test'
import assert from 'node:assert/strict'
import { getTopNavActiveGroup, normalizeTopNavPath, topNavItems } from '../src/config/topNavConfig.mjs'

test('top navigation exposes only the neutral home and retained tool', () => {
  assert.deepEqual(
    topNavItems.map((item) => [item.key, item.path]),
    [
      ['home', '/dashboard'],
      ['tools', '/tools/codonw']
    ]
  )
})

test('active group mapping contains no legacy scientific-object portal', () => {
  assert.equal(normalizeTopNavPath('/'), '/dashboard')
  assert.equal(getTopNavActiveGroup('/dashboard'), 'home')
  assert.equal(getTopNavActiveGroup('/tools/codonw'), 'tools')
  assert.equal(getTopNavActiveGroup('/accession-card'), null)
  assert.equal(getTopNavActiveGroup('/assembly'), null)
})
