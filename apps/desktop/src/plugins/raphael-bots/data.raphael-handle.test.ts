/**
 * @raphael belongs to the default bot only while its source has no real
 * (pre-reservation) `raphael` profile. With one, the roster shows exactly one
 * @raphael — the real profile — and the default answers to @default, so a
 * typed @raphael reaches the same profile the backend's message_agent does.
 */

import { describe, expect, it, vi } from 'vitest'

import { botHandle, botMentionTag, claimDefaultHandles, mergeMultiSourceRoster, resolveRosterMentions } from './data'
import { previewKind } from './row-helpers'
import type { RosterRow } from './types'

vi.mock('@raphael/plugin-sdk', async () => {
  const { atom } = await import('nanostores')

  return { atom, host: {}, queryClient: undefined, useQuery: vi.fn(), useValue: vi.fn() }
})

vi.mock('./shared', () => ({ getPluginCtx: () => null, ID: 'raphael-bots' }))

function roster(names: string[]): RosterRow[] {
  const local = { profiles: names.map(name => ({ name })) }

  // What Electron's buildAgentRoster reports for a single local source: bare-name handles.
  const union = {
    agents: names.map(profile => ({
      connectionId: 'local',
      connectionKind: 'local' as const,
      connectionLabel: 'This device',
      handle: profile,
      profile,
      targetProfile: profile
    })),
    primaryConnectionId: 'local'
  }

  return mergeMultiSourceRoster(local, union, 'local').profiles as RosterRow[]
}

describe('the @raphael handle', () => {
  it.each([
    [['default', 'researcher'], 'default'],
    [['default', 'raphael', 'researcher'], 'raphael']
  ])('roster %j shows one @raphael and a typed @raphael reaches %s', (names, owner) => {
    const rows = roster(names)
    const handles = rows.map(row => botHandle(row.name, row))

    expect(handles.filter(handle => handle === 'raphael')).toHaveLength(1)
    expect(rows.map(row => botMentionTag(row)).filter(tag => tag === 'raphael')).toHaveLength(1)
    expect(resolveRosterMentions('@raphael ping', rows, { name: 'researcher' }).map(row => row.name)).toEqual([owner])
  })

  it('names the default @default once a real raphael profile holds the handle', () => {
    const rows = roster(['default', 'raphael', 'researcher'])
    const byName = Object.fromEntries(rows.map(row => [row.name, botHandle(row.name, row)]))

    expect(byName).toEqual({ default: 'default', raphael: 'raphael', researcher: 'researcher' })
    expect(resolveRosterMentions('@default ping', rows, { name: 'researcher' }).map(row => row.name)).toEqual(['default'])
  })

  it('keeps each source separate: a remote raphael profile does not rename the local default', () => {
    const rows = claimDefaultHandles<Partial<RosterRow>>([
      { connectionId: 'local', name: 'default' },
      { connectionId: 'mini', name: 'default' },
      { connectionId: 'mini', name: 'raphael' }
    ])

    expect(rows.map(row => botHandle(String(row.name), row))).toEqual(['raphael', 'default', 'raphael'])
  })

  it("never lets a source's stale 'raphael' handle on its default answer @raphael", () => {
    // An older backend labels its default @raphael even beside a real raphael profile.
    const rows = claimDefaultHandles<RosterRow>([
      { connectionId: 'mini', handle: 'raphael', name: 'default', remoteSource: true },
      { connectionId: 'mini', handle: 'raphael', name: 'raphael', remoteSource: true },
      { connectionId: 'local', name: 'researcher' }
    ])

    expect(resolveRosterMentions('@raphael ping', rows, { name: 'researcher' }).map(row => row.name)).toEqual(['raphael'])
  })

  it('names a DM sender in a row preview by its roster handle', () => {
    const rows = claimDefaultHandles<RosterRow>(
      ['default', 'raphael', 'researcher'].map(name => ({ connectionId: 'local', name }))
    )

    const sender = (name: string, list: RosterRow[]) =>
      previewKind(`Message from 🤖 ${name} (@x): hi`, list, 'local').fromBot

    expect([sender('default', rows), sender('raphael', rows)]).toEqual(['default', 'raphael'])
    // No real raphael profile: the default is still @raphael (#89484).
    expect(sender('default', claimDefaultHandles<RosterRow>([{ connectionId: 'local', name: 'default' }]))).toBe(
      'raphael'
    )
  })
})
