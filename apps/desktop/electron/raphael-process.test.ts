import { describe, expect, it } from 'vitest'

import { commandLineIsRaphaelRuntime } from './raphael-process'

// HX003: process identity comes from a whole argv TOKEN, never an argv substring.
describe('commandLineIsRaphaelRuntime (HX003 token matching)', () => {
  it('matches a real Raphael gateway command line', () => {
    expect(commandLineIsRaphaelRuntime('raphael\0gateway\0run')).toBe(true)
    expect(commandLineIsRaphaelRuntime('raphael gateway run')).toBe(true)
    expect(commandLineIsRaphaelRuntime('raphael --profile work gateway run')).toBe(true)
  })

  it('matches a Raphael launched by an interpreter (basename of a path token)', () => {
    expect(commandLineIsRaphaelRuntime('/venv/bin/python\0/venv/bin/raphael\0gateway\0run')).toBe(true)
    expect(commandLineIsRaphaelRuntime('C:\\Raphael\\raphael.exe gateway run')).toBe(true)
  })

  // The bug this replaces: a bare `.includes('raphael')` matched any of these.
  it('does NOT match an unrelated process whose path merely contains "raphael"', () => {
    expect(commandLineIsRaphaelRuntime('vim /home/user/raphael-notes.txt')).toBe(false)
    expect(commandLineIsRaphaelRuntime('/opt/raphaelbrew/bin/tool --run')).toBe(false)
    expect(commandLineIsRaphaelRuntime('node /srv/raphael-dashboard/server.js')).toBe(false)
    expect(commandLineIsRaphaelRuntime('cat ~/.raphael/config.yaml')).toBe(false)
  })

  // G2 (#150283): the real unmanaged-gateway launch is `python -m raphael_cli.main … gateway
  // run`, which the executable-basename-only matcher REJECTED — so findRunningGatewayProfiles
  // missed a live gateway at first launch / profile repair. Mirror the canonical Python matcher
  // (gateway.status.looks_like_gateway_command_line): recognize the module entry point, by argv
  // TOKENS not a substring, carrying the gateway subcommand.
  it('matches a module-launched gateway (python -m raphael_cli.main … gateway run)', () => {
    expect(commandLineIsRaphaelRuntime('python\0-m\0raphael_cli.main\0-p\0x\0gateway\0run')).toBe(true)
    expect(commandLineIsRaphaelRuntime('python -m raphael_cli.main -p x gateway run')).toBe(true)
    expect(commandLineIsRaphaelRuntime('/venv/bin/python /venv/lib/raphael_cli/main.py gateway run')).toBe(true)
    expect(commandLineIsRaphaelRuntime('python -m raphael_cli.main --profile work gateway run')).toBe(true)
  })

  it('does NOT match a module entry without the gateway subcommand, nor an unrelated raphael-tool path', () => {
    // A raphael_cli.main invocation that is not a gateway (e.g. `chat`) is not a running gateway.
    expect(commandLineIsRaphaelRuntime('python -m raphael_cli.main chat')).toBe(false)
    // HX003: no substring; an unrelated tool whose path contains "raphael" is never a runtime.
    expect(commandLineIsRaphaelRuntime('/opt/raphael-tool/foo gateway run')).toBe(false)
    // `-p gateway` is a profile value, not a subcommand.
    expect(commandLineIsRaphaelRuntime('python -m raphael_cli.main -p gateway chat')).toBe(false)
  })
})
