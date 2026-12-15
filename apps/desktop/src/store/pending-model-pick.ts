import { atom } from 'nanostores'

/** A model pick the gateway deferred to the session's next turn boundary. The composer
 *  pill renders it as queued: a mid-turn click reads as pending instead of dead, because
 *  the session's model — and therefore the pill — only moves when the owner applies the
 *  pick at the boundary.
 *
 *  Display-only state, keyed by runtime session id: shortcut: two owners holding the same
 *  runtime id (imports) would share the tag, which is cosmetic. Scope the key by owner if a
 *  surface ever needs to tell them apart. */
export interface PendingModelPick {
  model: string
  provider: string
}

const $pendingPicks = atom<ReadonlyMap<string, PendingModelPick>>(new Map())

/** Record the pick that is waiting for this session's next turn. */
export const notePendingModelPick = (sessionId: string, pick: PendingModelPick): void => {
  $pendingPicks.set(new Map($pendingPicks.get()).set(sessionId, pick))
}

/** Drop the tag: the pick landed, was refused, or a newer pick replaced it. */
export const clearPendingModelPick = (sessionId: string): void => {
  const current = $pendingPicks.get()

  if (!current.has(sessionId)) {
    return
  }

  const next = new Map(current)
  next.delete(sessionId)
  $pendingPicks.set(next)
}

export { $pendingPicks }