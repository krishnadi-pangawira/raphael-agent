import { describe, expect, it } from 'vitest'

import { $pendingPicks, clearPendingModelPick, notePendingModelPick } from './pending-model-pick'

const SID = 'local-session'

describe('pending model pick store', () => {
  it('records a queued pick per session and reports it', () => {
    notePendingModelPick(SID, { model: 'next-model', provider: 'custom' })

    expect($pendingPicks.get().get(SID)).toEqual({ model: 'next-model', provider: 'custom' })
  })

  it('a newer pick on the same session replaces the older one', () => {
    notePendingModelPick(SID, { model: 'first', provider: 'custom' })
    notePendingModelPick(SID, { model: 'second', provider: 'nous' })

    expect($pendingPicks.get().get(SID)?.model).toBe('second')
  })

  it('the pick landing, or its refusal, drops the tag', () => {
    notePendingModelPick(SID, { model: 'next-model', provider: 'custom' })

    clearPendingModelPick(SID)

    expect($pendingPicks.get().has(SID)).toBe(false)
  })

  it('a session with no queued pick never carries a tag, and clearing one is a no-op', () => {
    expect($pendingPicks.get().get('other-session')).toBeUndefined()

    const before = $pendingPicks.get()

    clearPendingModelPick('other-session')

    // Identity is kept on a no-op: subscribing surfaces do not re-render.
    expect($pendingPicks.get()).toBe(before)
  })

  it('two sessions queue independently', () => {
    notePendingModelPick('a', { model: 'model-a', provider: 'custom' })
    notePendingModelPick('b', { model: 'model-b', provider: 'nous' })

    clearPendingModelPick('a')

    expect($pendingPicks.get().has('a')).toBe(false)
    expect($pendingPicks.get().get('b')?.model).toBe('model-b')
  })
})