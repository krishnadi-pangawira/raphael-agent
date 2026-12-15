import { vi } from 'vitest'

import type { RaphaelApiRequest } from '@/global'

/** Install a fake `window.raphaelDesktop.api`, the preload bridge every REST helper sends through. */
export function installRestBridge(answer: (request: RaphaelApiRequest) => object) {
  const api = vi.fn(async (request: RaphaelApiRequest) => answer(request))

  Object.defineProperty(window, 'raphaelDesktop', { configurable: true, value: { api } })

  return api
}
