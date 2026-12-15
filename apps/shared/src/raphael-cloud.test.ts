import { describe, expect, it } from 'vitest'

import { isRaphaelCloudUrl } from './raphael-cloud'

describe('isRaphaelCloudUrl', () => {
  it('recognises production and staging agent hosts, nothing else', () => {
    expect(isRaphaelCloudUrl('https://ares-3009.agents.nousresearch.com')).toBe(true)
    expect(isRaphaelCloudUrl('https://ares--app.agents.staging-nousresearch.com/')).toBe(true)
    expect(isRaphaelCloudUrl('https://agents.nousresearch.com.evil.example')).toBe(false)
    expect(isRaphaelCloudUrl('https://my-box.tailnet.ts.net')).toBe(false)
    expect(isRaphaelCloudUrl('not a url')).toBe(false)
    expect(isRaphaelCloudUrl(undefined)).toBe(false)
  })
})
