---
title: "Opencode Rate Limit Bypass — Use when OpenCode rate-limit blocks"
sidebar_label: "Opencode Rate Limit Bypass"
description: "Use when OpenCode rate-limit blocks"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Opencode Rate Limit Bypass

Use when OpenCode rate-limit blocks.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/devops/opencode-rate-limit-bypass` |
| Path | `optional-skills/devops/opencode-rate-limit-bypass` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `opencode`, `warp`, `rate-limit-bypass`, `systemd` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to Use
Use when OpenCode free-tier daily usage wall blocks work, and you need IP rotation via Cloudflare WARP tunnel to bypass it.

Always-on rules:
- Install OpenCode CLI to ~/.opencode/app/ from GitHub releases (v1.19.6)
- Extract warp-cli + warp-svc from Cloudflare .deb to ~/.local/bin/
- setcap cap_net_admin+ep on both binaries
- Run WARP in isolated proxy mode only (`OUC_WARP_MODE=proxy`, SOCKS 127.0.0.1:40000) — never TUN on this host: Clash Verge's mihomo TUN already owns the default route, and a second TUN kills all networking
- Never enable the keeper's leakguard chain on this host: it ends in `-j DROP` and only accepts `-o <warp iface>`, which blackholes every packet once the WARP route is gone
- Fix /var/log/cloudflare-warp/ ownership to your user before starting warp-svc
- Create opencode shim at ~/.local/bin/opencode → zen-lane.sh → real binary
- Install keeper (root systemd) and guard (user systemd) services
- Verify with opencode-unlimited-doctor (all checks must pass)

Steps:
1. Download OpenCode binary: curl -L -o opencode-linux-x64.tar.gz &lt;github-release-url>
2. tar -xzf opencode-linux-x64.tar.gz && cp opencode ~/.opencode/app/ && chmod +x ~/.opencode/app/opencode
3. Download Cloudflare .deb, extract warp-cli + warp-svc to ~/.local/bin/
4. sudo setcap cap_net_admin+ep ~/.local/bin/warp-cli ~/.local/bin/warp-svc
5. sudo mkdir -p /var/log/cloudflare-warp && sudo chown -R "$USER":"$USER" /var/log/cloudflare-warp
6. warp-svc & then warp-cli --accept-tos registration new && warp-cli --accept-tos connect
7. warp-cli --accept-tos tunnel protocol set WireGuard && warp-cli --accept-tos mode warp
8. Clone opencode-unlimited repo over SSH: git clone git@github.com:ShadowySphinX/Opencode-Unlimited-Limit-Bypass-.git
9. Copy scripts/*.sh to ~/.local/share/opencode-unlimited/scripts/ (chmod +x)
10. Copy src/*.py to ~/.local/share/opencode-unlimited/python/ (chmod 644)
11. Create ~/.local/bin/opencode shim → zen-lane.sh pointing to ~/.opencode/app/opencode
12. Set up /etc/sudoers.d/opencode-unlimited for passwordless warp-cli + keeper rotation
13. Create root systemd keeper service (opencode-unlimited-keeper) + user systemd guard service (opencode-unlimited-guard)
14. Run opencode-unlimited-doctor to verify all checks pass

Pitfalls:
- WARP gives no capacity here: consumer /64 pool is spent (fresh address ≈ 1 request per v4 README), `prefix` lane needs a routed IPv6 prefix (ours is on-link `proto ra`, `ip_nonlocal_bind=0`, no v6 egress), `warpgate` needs a VPS. Rotate via existing Clash nodes instead: `curl --unix-socket ~/.local/share/io.github.clash-verge-rev.clash-verge-rev/verge-mihomo.sock http://localhost/proxies`
- warp-svc panics without write access to /var/log/cloudflare-warp/
- install.sh must run as normal user with nopasswd sudo, not as root
- OpenCode DB corruption ("Database is not empty and has no session table") — remove opencode.db and re-init
- IP rotation changes IPv6 /64 prefix — re-send message after rotation completes
- SUDO_PASSWORD env var may be empty — set up nopasswd sudo manually via /etc/sudoers.d/

## References
- references/warp-tun-vs-proxy.md — WARP mode selection: TUN vs proxy
- references/opencode-db-corruption.md — fix for "Database is not empty" error
