---
title: "Github Ssh Access — Use when github.com:443 blocked, :22 open"
sidebar_label: "Github Ssh Access"
description: "Use when github.com:443 blocked, :22 open"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Github Ssh Access

Use when github.com:443 blocked, :22 open.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/github-ssh-access` |
| Path | `optional-skills/software-development/github-ssh-access` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `github`, `ssh`, `network-bypass` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to Use
Use when github.com HTTPS (port 443) is blocked but SSH (port 22) works. Configure git over SSH for GitHub remotes.

Always-on rules:
- Test both ports first: github.com:443 (blocked) vs github.com:22 (SSH handshake succeeds)
- Generate ed25519 key without passphrase: ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N "" -C "lwx@legion5"
- Register public key at github.com/settings/ssh/new (one-time web session required)
- Verify SSH: ssh -o ConnectTimeout=10 -o BatchMode=yes -T git@github.com
- Configure git insteadOf: git config --global url."git@github.com:".insteadOf "https://github.com/"
- SSH is for git only — web UI, API, and raw.githubusercontent.com remain blocked without VPN

Steps:
1. nc -zv -w 5 github.com 22  # confirm SSH port open
2. nc -zv -w 5 github.com 443  # confirm HTTPS blocked
3. mkdir -p ~/.ssh && chmod 700 ~/.ssh && ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -N "" -C "lwx@legion5"
4. Register ~/.ssh/id_ed25519.pub at github.com/settings/ssh/new (one-time, requires unblocked network)
5. ssh -o ConnectTimeout=10 -o BatchMode=yes -T git@github.com  # expect: "Hi &lt;user>! You've successfully authenticated"
6. git config --global url."git@github.com:".insteadOf "https://github.com/"
7. git clone git@github.com:&lt;user>/&lt;repo>.git

Pitfalls:
- SSH key registration requires GitHub web UI — one-time manual step, not automatable from terminal
- Outbound port 22 may be blocked on some networks — if 22 is blocked, SSH fallback also fails
- api.github.com:443 may work even when github.com:443 is blocked — usable for read-only API queries
- Only clone/pull/push work over SSH; issues, PRs, releases, settings still need web (blocked without VPN)
- A TUN proxy in fake-ip mode (clash-verge/mihomo) can accept TCP :22 and then kill the SSH banner: `kex_exchange_identification: Connection closed by remote host` from the fake IP (198.18.0.0/15). When HTTPS still works, push over HTTPS instead: `GIT_CONFIG_GLOBAL=/dev/null git -c credential.helper='!gh auth git-credential' push https://github.com/<owner>/<repo>.git <branch>` — `/dev/null` drops the global `url.git@github.com:.insteadOf https://github.com/` rewrite that would send the HTTPS URL back to SSH. The proxy's mixed port does not forward :22 (`Connection timed out during banner exchange` with `nc -X connect -x 127.0.0.1:7897`).

## References
- references/git-insteadof.md — git config insteadOf patterns for SSH fallback
