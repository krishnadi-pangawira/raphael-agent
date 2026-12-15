// The Raphael home the desktop main process runs against, resolved once at boot.
// Resolving it here also registers it with the file-preview read guard, so the
// home's (and every profile's) credential stores are refused before any IPC
// read can be served.

import { resolveDesktopRaphaelHome } from './data-paths'
import { directoryExists } from './fs-probes'
import { setSensitiveRaphaelHome } from './hardening'
import { readWindowsUserEnvVar } from './windows-user-env'

export function resolveMainRaphaelHome(home: string): string {
  const raphaelHome = resolveDesktopRaphaelHome({
    home,
    directoryExists,
    readWindowsHome: (): string | null => readWindowsUserEnvVar('RAPHAEL_HOME')
  })

  setSensitiveRaphaelHome(raphaelHome)

  return raphaelHome
}
