# engagement-guard

Target scope gate, interception approval rules, a target noise governor and an evidence-bound
findings ledger for authorized engagements — ports the control and evidence features from
[ARTEX](https://github.com/BaaRai/ARTEX) onto Raphael's plugin surface. Nothing is active until
you configure it.

## Settings

Add settings under `plugins.entries.engagement-guard.settings` in `config.yaml`:

```yaml
plugins:
  entries:
    engagement-guard:
      settings:
        scope:
          allow: ["example.com", "*.example.com", "10.0.0.0/8"]
          deny: ["billing.example.com"]
        approval_rules:
          - argv: ["git", "push"]        # terminal only; single simple command, exact argv prefix
          - regex: "DROP\\s+TABLE"       # searched in the call's command/code text (or JSON args)
            tool: terminal               # optional: string or list of tool names
            action: block                # default "approve" (Raphael human-approval gate)
            message: "destructive SQL blocked"
        noise:
          profile: balanced              # quiet | balanced | aggressive
          # rate: 5.0                     # per-host requests/second (overrides profile)
          # burst: 10                     # per-host burst
          # backoff_s: 10.0               # 429/503 backoff base; doubles per hit, capped 120s
```

Restart the session (or reload plugins) after editing — settings are read when the plugin loads.
Bundled plugins are opt-in: enable it first with `raphael plugins enable engagement-guard` (which
adds it to `plugins.enabled`).

## What each gate does

- **Scope gate** — extracts targets from `terminal` commands (URLs, IPv4 literals, bare hostnames),
  `browser_exec` code (URLs and IPs only — Python attribute chains are not targets), and `url`/`urls`/
  `href`/`link`/`uri` arguments of any tool. A call with a target outside the allow list (or inside the
  deny list) is blocked before it runs. A bare domain entry (`example.com`) covers its subdomains;
  `*.example.com` covers subdomains only; CIDR entries match IP literals. An empty scope disables
  the gate.
- **Interception rules** — `regex` rules run against the command/code string (or JSON args) and
  return `approve` (normal human-approval gate, `rule_key` `engagement-guard:rule:<n>`) or `block`.
  `argv` rules match the terminal command only when it is one simple command whose parsed argv starts
  with the pattern; pipes, lists, redirections, background jobs and `$(...)` never match. A block
  rule wins over an approve rule.
- **Noise governor** — per-host token bucket (`quiet` 1/s burst 2, `balanced` 5/s burst 10,
  `aggressive` 20/s burst 40). When a call would exceed the bucket, the hook blocks it with a
  retry-after hint instead of sleeping, and a blocked call spends no token. A `429` or `503` in a
  tool result starts an exponential backoff window for the hosts in that call's args.

## Findings ledger (tools)

Five tools, called directly by the model, keep findings bound to the traffic that proves them:

- `finding_record` — store `title`, `target`, `evidence` (verbatim quote), optional `proof`
  (captured response/body, raw or base64 gzip/deflate), `summary`, `severity`, `cwe`. The finding
  is `verified` / `proof-bound` only when the quote appears verbatim in the proof; otherwise it is
  `unverified-claim`.
- `finding_verify` — re-check a finding against a new `proof` + `quote`; it upgrades to verified only
  when the quote appears verbatim (raw or decoded body), and never downgrades a verified finding.
- `finding_retest` — record `Still reproducible`, `Fixed` or `Cannot confirm` with an optional note
  and fixed version. `Fixed` moves status to `fixed`; original evidence and proof are preserved.
- `finding_list` — list findings, filtered by `all`, `open`, `fixed` or `verified`.
- `finding_report` — render the ledger as a markdown report or JSON.

State is JSON under `<raphael home>/engagement-guard/findings.json` (atomic replace).

## Known limits

- Governor state is per process (in memory): restarting resets buckets and backoff windows.
- Bare hostnames are only extracted from `terminal` commands; use URLs elsewhere.
- Target extraction is textual heuristic; a host assembled inside a script or resolved by a local
  resolver is not seen by the gate.
- The ledger is local JSON, not the ARTEX dual graph (asset/exploration graph with anchors) and has
  no traffic capture proxy: proof has to be supplied by the caller from a tool result or file.
