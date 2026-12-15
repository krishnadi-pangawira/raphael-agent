---
title: "Enterprise Vpn Attack — Use when hunting enterprise vpn attack vulnerabilities on"
sidebar_label: "Enterprise Vpn Attack"
description: "Use when hunting enterprise vpn attack vulnerabilities on"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Enterprise Vpn Attack

Use when hunting enterprise vpn attack vulnerabilities on.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/enterprise-vpn-attack` |
| Path | `optional-skills/security/enterprise-vpn-attack` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `enterprise-vpn-attack` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to use this skill

Trigger when recon surfaces:
- `*.<client>.example/+CSCOE+/logon.html` or similar `+CSCOE+` paths → Cisco ASA / AnyConnect
- `intranet.*` / `vpn.*` / `connect.*` / `webvpn.*` / `wc.*` / `remote.*` subdomains
- Port 443 returning login pages with `Server: Apache` or banner like "AnyConnect", "FortiGate", "NetScaler", "GlobalProtect", "Pulse", "Ivanti"
- TCP 8443 / 4443 /...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
