import { describe, expect, it } from 'vitest'

import {
  normalizeRaphaelOpenString,
  pathFromRaphaelDeepLink,
  pathFromOpenDeepLink,
  resolveRaphaelOpenPath
} from './raphael-open-target'

describe('normalizeRaphaelOpenString', () => {
  it('accepts hash-router paths and strips a leading hash', () => {
    expect(normalizeRaphaelOpenString('/index-network/intent/1')).toBe('/index-network/intent/1')
    expect(normalizeRaphaelOpenString('#/index-network/intent/1')).toBe('/index-network/intent/1')
  })

  it('maps plugin-scoped raphael:// deep links to the same path', () => {
    expect(normalizeRaphaelOpenString('raphael://index-network/intent/1')).toBe('/index-network/intent/1')
    expect(normalizeRaphaelOpenString('raphael://index-network/intent/1?focus=true')).toBe(
      '/index-network/intent/1?focus=true'
    )
  })

  it('maps raphael://open/… deep links by stripping the open host', () => {
    expect(normalizeRaphaelOpenString('raphael://open/index-network/intent/1')).toBe('/index-network/intent/1')
    expect(normalizeRaphaelOpenString('raphael://open/settings/plugins')).toBe('/settings/plugins')
  })

  it('rejects reserved raphael kinds and unsafe paths', () => {
    expect(normalizeRaphaelOpenString('raphael://blueprint/morning-brief')).toBeNull()
    expect(normalizeRaphaelOpenString('raphael://plugin/install')).toBeNull()
    expect(normalizeRaphaelOpenString('https://example.com/x')).toBeNull()
    expect(normalizeRaphaelOpenString('/../etc/passwd')).toBeNull()
    expect(normalizeRaphaelOpenString('index-network')).toBeNull()
  })
})

describe('resolveRaphaelOpenPath', () => {
  it('merges structured path + params', () => {
    expect(resolveRaphaelOpenPath({ path: '/index-network/intent/1', params: { focus: 'true' } })).toBe(
      '/index-network/intent/1?focus=true'
    )
  })

  it('resolves href the same as a bare string', () => {
    expect(resolveRaphaelOpenPath({ href: 'raphael://index-network/intent/1' })).toBe('/index-network/intent/1')
  })
})

describe('pathFromRaphaelDeepLink', () => {
  it('builds the navigate path from a plugin-scoped deep-link payload', () => {
    expect(pathFromRaphaelDeepLink('index-network', 'intent/1')).toBe('/index-network/intent/1')
  })

  it('builds the navigate path from raphael://open/… payloads', () => {
    expect(pathFromOpenDeepLink('index-network/intent/1')).toBe('/index-network/intent/1')
    expect(pathFromRaphaelDeepLink('open', 'agent/42')).toBe('/agent/42')
  })

  it('ignores reserved kinds', () => {
    expect(pathFromRaphaelDeepLink('blueprint', 'morning-brief')).toBeNull()
    expect(pathFromRaphaelDeepLink('plugin', 'install')).toBeNull()
  })
})
